"""C6: locked, fail-closed replay and final recovery; no dispatch or repair."""
import fcntl
import os
import stat
from .common import (Refused, STOP_REASONS, OPEN_TAG, SEAL_TAG, RECOVERY_TAG,
                     MANIFEST_TAG, QUOTE_REASONS, SIGNING_REASONS, enc, decode, digest, integer, is_hash)
from . import derive_signing
from .clock import validate_open, ClockGuard
from .journal import SIZES, MAX_FRAME, FAILURE_TYPES, read_all, read_frames, frame, write_all
from .store import identity, payload_name
from .ledger import Model, token, clock_record, signing_terminal

PREFIX = ('journal', 'journal/dispatch.log', 'journal/failure.reserve',
          'private', 'sanitized', 'private/open.json')


def creation_prefix(entries, files):
    names = set(entries)
    if names != set(PREFIX[:len(names)]):
        return False
    if any(any(files.get('journal/' + n, b'')) or len(files.get('journal/' + n, b'')) > size
           for n, size in SIZES.items()):
        return False
    return True


def result_for(model, files, damage=None):
    states = {}
    for seq, b in model.intents.items():
        if b['kind'] == 'signing':
            state = model.signing_terminal.get(seq, {}).get('state', 'INCOMPLETE')
        else:
            state = model.outcomes.get(seq, {}).get('state', 'DERIVED_UNRESOLVED')
        states[seq] = state
    def rows(values):
        return [[key, model.terminals[ref]['state'] if terminal else states[ref],
                 None if terminal else ref] for key, ref, terminal in values]
    result = dict(counters=dict(model.counters),
        keys=rows([v for k, v in sorted(model.keys.items())]),
        slots=rows([v for k, v in sorted(model.slots.items())]),
        attempts=[[seq, b['kind'], states[seq]] for seq, b in sorted(model.intents.items())],
        seals=[[kind, key, data[1]] for (kind, key), data in sorted(model.seals.items())],
        orphans=sorted(name for name in files if not name.startswith('journal/') and name not in model.payloads),
        damage=damage)
    if model.profile:
        result.update(model._profile_result())
    return result


def _same(expected, body):
    actual = {k: v for k, v in body.items() if k != 'seq'}
    if expected != actual:
        raise Refused('INTEGRITY_FAILURE')


def _payload(body, files, expected_name):
    name = body['name']
    if name != expected_name or name not in files:
        raise Refused('INTEGRITY_FAILURE')
    data = files[name]
    if (not integer(body['size']) or not is_hash(body['sha256']) or len(data) > 262144
        or len(data) != body['size'] or digest(data) != body['sha256']):
        raise Refused('INTEGRITY_FAILURE')
    return data


def replay(model, body, files, last_seq, open_record):
    """Validate a frame against the preceding semantic state before applying it."""
    kind = body['type']
    content = None
    pending_terminal = getattr(model, 'pending_terminal', None)
    pending_eligibility = getattr(model, 'pending_eligibility', None)
    owed_frame = pending_terminal is not None or pending_eligibility is not None
    failed_append = kind == 'STOP' and body['reason'] in ('JOURNAL_FAILURE', 'STORE_IDENTITY')
    if owed_frame and kind not in ('TERMINAL', 'RECOVERY') and not failed_append:
        raise Refused('INTEGRITY_FAILURE')
    pending_stop = getattr(model, 'pending_stop', None)
    if pending_stop is not None and (kind not in ('STOP', 'RECOVERY') and not (kind == 'TERMINAL' and owed_frame)):
        raise Refused('INTEGRITY_FAILURE')
    if getattr(model, 'manifest_write', None) is not None and kind not in ('CLOSE', 'RECOVERY'):
        raise Refused('INTEGRITY_FAILURE')
    if kind == 'OPEN':
        if model.state != 'CREATING' or body['seq'] != 0:
            raise Refused('INTEGRITY_FAILURE')
        raw = files.get('private/open.json')
        if raw is None or digest(raw) != body['open_sha256']:
            raise Refused('INTEGRITY_FAILURE')
        record = decode(OPEN_TAG, raw)
        guarded = clock_record(record)
        content = validate_open(guarded)
        if guarded is not record:
            content['profile'] = record['profile']
        if (not integer(body['e_device']) or not integer(body['e_inode']) or not integer(body['block_size'], 4096)
            or type(body['attestation']) is not dict or set(body['attestation']) != set(SIZES)
            or any(not integer(body['attestation'][k], n) for k, n in SIZES.items())):
            raise Refused('INTEGRITY_FAILURE')
        model.state = 'OPEN'
        model.guard = ClockGuard(guarded, None)
        if guarded is not record:
            model.guard.record = content
    else:
        if model.state == 'CREATING':
            raise Refused('INTEGRITY_FAILURE')
        if model.state == 'CLOSED':
            raise Refused('INTEGRITY_FAILURE')
        if model.state == 'RECOVERED':
            raise Refused('INTEGRITY_FAILURE')
        if model.state == 'STOPPED' and kind not in ('OUTCOME', 'TERMINAL', 'WRITE', 'RECOVERY', 'CLOSE'):
            raise Refused('INTEGRITY_FAILURE')
    if kind in ('ACCEPT', 'STOP') and (('observation' if kind == 'ACCEPT' else 'evidence_ref') in body) != model.profile:
        raise Refused('INTEGRITY_FAILURE')
    if kind in ('GATE', 'OBSERVATION', 'ELIGIBILITY', 'EVIDENCE'):
        if kind in ('GATE', 'EVIDENCE') and body['name'] is not None:
            content = _payload(body, files, 'private/%s-%d.json' % ('gate' if kind == 'GATE' else 'ev', body['seq']))
        _same(model._new_frame(body, content), body)
    if kind == 'SEAL':
        if (body['kind'], body['key']) in model.seals:
            raise Refused('INTEGRITY_FAILURE')
        raw = _payload(body, files, 'private/seal-%d.json' % body['seq'])
        content = model._seal_content(body['kind'], body['key'], decode(SEAL_TAG, raw))
    elif kind == 'INTENT':
        k = body['kind']
        if k == 'read':
            expected = model._read(body['context'], body['slot'], body['method'], body['input_hash'])
        elif k == 'mutation':
            expected = model._mutation(body['context'], body['slot'], body['method'], body['input_hash'])
        elif k == 'funding':
            expected = model._funding(body['key'], body['d_outcome_seq'])
        elif k == 'signing':
            expected = model._signing(body['slot'], body['input_hash'])
        elif k == 'signing_call':
            expected = model._call(body['parent'], body['index'], body['method'], body['input_hash'])
        else:
            raise Refused('INTEGRITY_FAILURE')
        for field in ('wall_ns', 'mono_ns', 'remaining_ns'):
            if not integer(body[field]):
                raise Refused('INTEGRITY_FAILURE')
            expected[field] = body[field]
        if body['remaining_ns'] != open_record['anchor']['mono_ns'] + 3600000000000 - body['mono_ns']:
            raise Refused('INTEGRITY_FAILURE')
        if model.guard.check((body['wall_ns'], body['mono_ns']), 'begin_signing_call' if k == 'mutation' else 'begin_' + k,
                             model._tip(body['context'], body['slot'])) is not None:
            raise Refused('INTEGRITY_FAILURE')
        _same(expected, body)
    elif kind == 'OUTCOME':
        payload = None
        if body['name'] is not None:
            payload = _payload(body, files, 'private/out-%d.json' % body['seq'])
        elif body['size'] is not None:
            if not integer(body['size']) or not is_hash(body['sha256']):
                raise Refused('INTEGRITY_FAILURE')
            # Validate form without inventing refused payload bytes.
            payload = b''

        elif body['sha256'] is not None:
            raise Refused('INTEGRITY_FAILURE')
        intent = model.intents.get(body['attempt'])
        profiled = model.profile and intent is not None and intent['kind'] in ('read', 'funding') and intent['context'] not in ('preparation', 'validation')
        signing = intent is not None and model._signing_derived(intent)
        if signing and body['name'] is None:
            payload = None
        declared = (None, None, None, None) if profiled or signing else tuple(body[k] for k in ('state', 'output_hash', 'selected_set', 'reason'))
        expected = model._outcome(body['attempt'], declared[0], payload, *declared[1:])
        content = payload if body['name'] is not None else None
        if body['name'] is None and body['size'] is not None:
            expected.update(size=body['size'], sha256=body['sha256'])  # validated metadata, no stored bytes
        expected['name'] = body['name']
        for field in ('wall_ns', 'mono_ns'):
            if not integer(body[field]):
                raise Refused('INTEGRITY_FAILURE')
            expected[field] = body[field]
        _same(expected, body)
        intent = model.intents[body['attempt']]
        stop = model.guard.check((body['wall_ns'], body['mono_ns']), 'complete',
                                 model._tip(intent['context'], intent['slot']))
        if model.state == 'OPEN':
            if body['name'] is None and body['size'] is not None and body['size'] <= 262144:
                model.pending_stop = ('FS_ERROR', 'STORE_IDENTITY', 'OVERWRITE_ATTEMPT')
            elif stop is not None:
                model.pending_stop = (stop, 'ALLOCATION_MODEL') if body['name'] is not None else (stop,)
        if signing and model.state == 'OPEN' and not (
                body['name'] is None and body['size'] is not None and body['size'] <= 262144):
            owed = derive_signing.signing_stop(intent, body['seq'], derive_signing.decision(model, intent, content))
            if owed is not None:
                model.pending_stop = (owed[0], 'ALLOCATION_MODEL') if body['name'] is not None else (owed[0],)
                model.owed_quote = owed
        if intent['kind'] == 'signing_call' and (body['state'] != 'OK' or intent['index'] == 4):
            model.pending_terminal = body['seq']
    elif kind == 'TERMINAL':
        if pending_eligibility is not None:
            _same(pending_eligibility, body)
            model.pending_eligibility = None
        elif body['state'] in ('SIGNED', 'SIGNING_FAILED'):
            if body['ref'] != pending_terminal:
                raise Refused('INTEGRITY_FAILURE')
            slot = model.slots.get(body['key'])
            if slot is None or slot[2] or slot[1] in model.signing_terminal:
                raise Refused('INTEGRITY_FAILURE')
            outcome = next((o for o in model.outcomes.values() if o['seq'] == body['ref']), None)
            call = model.intents.get(outcome['attempt']) if outcome is not None else None
            if call is None or call['kind'] != 'signing_call' or call['parent'] != slot[1]:
                raise Refused('INTEGRITY_FAILURE')
            if outcome['state'] == 'OK' and call['index'] != 4:
                raise Refused('INTEGRITY_FAILURE')
            _same(signing_terminal(body['key'], outcome['state'], body['ref']), body)
            model.pending_terminal = None
        else:
            if model.state != 'OPEN' or pending_terminal is not None or pending_stop is not None:
                raise Refused('INTEGRITY_FAILURE')
            d = None
            key = body['key']
            if type(key) is dict and key['submitted_set'] == 'X_D':
                auto = dict(key, mode='automatic', submitted_set=None)
                row = model.keys.get(token(auto))
                if row is not None and not row[2] and row[1] in model.outcomes:
                    d = model.outcomes[row[1]]['seq']
            if body['state'] == 'ALIASED':
                expected = model._funding(key, d)
            else:
                expected = model._terminal(key, body['state'], body['reason'], None if body['state'] == 'INCOMPLETE' else d)
            _same(expected, body)
    elif kind == 'ACCEPT':
        _same(model._accept(body['key'], body['triple'], body['outcome'], body['normalized_psbt_sha256'],
                            body['observed_digest'], body['generation'], body.get('observation')), body)
    elif kind == 'WRITE':
        if body['purpose'] == 'manifest':
            raw = _payload(body, files, 'manifest.json')
            if model.in_flight() or raw != enc(MANIFEST_TAG, model.manifest(last_seq)):
                raise Refused('INTEGRITY_FAILURE')
            model.manifest_write = body['seq']
        elif body['purpose'] == 'sanitized':
            _payload(body, files, 'sanitized/s-%d.json' % body['seq'])
        else:
            raise Refused('INTEGRITY_FAILURE')
    elif kind == 'STOP':
        if pending_stop is not None and body['reason'] not in pending_stop and not (owed_frame and failed_append):
            raise Refused('INTEGRITY_FAILURE')
        if (model.state != 'OPEN' or body['reason'] not in STOP_REASONS
            or body['last_dispatch_seq'] != last_seq['dispatch.log'] or body['evidence_sha256'] is not None):
            raise Refused('INTEGRITY_FAILURE')
        if not model.signing_profile and body['reason'] in SIGNING_REASONS:
            raise Refused('INTEGRITY_FAILURE')
        if body['reason'] in QUOTE_REASONS | SIGNING_REASONS:
            expected = getattr(model, 'owed_quote', None)
            if body['reason'] == 'READINESS_FAILURE' and pending_stop is None:
                detail = model._readiness_evidence(body)
                expected = ('READINESS_FAILURE', detail, body.get('evidence_ref')) if detail is not None else None
            if expected != (body['reason'], body['detail'], body.get('evidence_ref')):
                raise Refused('INTEGRITY_FAILURE')
        elif body['detail'] != body['reason'] or body.get('evidence_ref') is not None:
            raise Refused('INTEGRITY_FAILURE')
        model.state = 'STOPPED'
        model.pending_stop = None
        model.owed_quote = None
        if owed_frame:
            model.pending_terminal = None
            model.pending_eligibility = None
    elif kind == 'CLOSE':
        manifest = model.payloads.get('manifest.json')
        if (model.in_flight() or manifest is None or getattr(model, 'manifest_write', None) != last_seq['dispatch.log']
            or body['manifest_sha256'] != manifest[1]
            or body['funding'] != model.counters['funding'] or body['signing'] != model.counters['signing']
            or body['last_dispatch_seq'] != last_seq['dispatch.log'] or body['last_failure_seq'] != last_seq['failure.reserve']):
            raise Refused('INTEGRITY_FAILURE')
        model.state = 'CLOSED'
        model.manifest_write = None  # the pending WRITE/CLOSE obligation is discharged
    elif kind == 'RECOVERY':
        result = result_for(model, files)
        if body['result_sha256'] != digest(enc(RECOVERY_TAG, result)) or body['counts'] != counts_for(result):
            raise Refused('INTEGRITY_FAILURE')
        model.state = 'RECOVERED'
    model._apply(body, content)
    if model.profile and model.state == 'OPEN' and kind in ('EVIDENCE', 'OBSERVATION', 'OUTCOME', 'TERMINAL'):
        quote = model._quote_owed(body)
        if quote is not None and (kind != 'OUTCOME' or body['name'] is not None):
            model.pending_stop = (quote[0], 'ALLOCATION_MODEL') if kind == 'OUTCOME' and body['name'] is not None else (quote[0],)
            model.owed_quote = quote
    return content if kind == 'OPEN' else open_record


def recovery_room(end, frame_size):
    return SIZES['failure.reserve'] - end - frame_size >= 2 * MAX_FRAME


def counts_for(result):
    return dict(attempts_unresolved=sum(r[2] == 'DERIVED_UNRESOLVED' for r in result['attempts']),
                signing_incomplete=sum(r[1:] == ['signing', 'INCOMPLETE'] for r in result['attempts']),
                orphans=len(result['orphans']))


def recover(path, fs=os):
    """Return status/result/digest/appended, retaining all bytes on any damage."""
    descriptors = {}
    files, entries = {}, {}
    model = Model()
    model._model_init()
    model.state = 'CREATING'
    damage = None
    try:
        root = fs.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        descriptors[''] = root
        try:
            fcntl.flock(root, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise Refused('LOCK_BUSY') from error
        root_identity = identity(fs.fstat(root))
        if root_identity[2:] != (os.getuid(), 0o700):
            raise Refused('STORE_IDENTITY')
        def visit(parent):
            for leaf in sorted(fs.listdir(descriptors[parent])):
                name = parent + '/' + leaf if parent else leaf
                info = fs.stat(leaf, dir_fd=descriptors[parent], follow_symlinks=False)
                entries[name] = info
                if stat.S_ISDIR(info.st_mode):
                    if parent or name not in ('journal', 'private', 'sanitized'):
                        raise Refused('INTEGRITY_FAILURE')
                    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
                        raise Refused('INTEGRITY_FAILURE')
                    descriptors[name] = fs.open(leaf, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=descriptors[parent])
                    visit(name)
                else:
                    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600:
                        raise Refused('INTEGRITY_FAILURE')
                    if not (payload_name(name) or name in ('journal/dispatch.log', 'journal/failure.reserve')):
                        raise Refused('INTEGRITY_FAILURE')
                    fd = fs.open(leaf, os.O_RDWR | os.O_NOFOLLOW, dir_fd=descriptors[parent])
                    descriptors[name] = fd
                    files[name] = read_all(fs, fd)
        try:
            visit('')
        except (OSError, Refused):
            return dict(status='INTEGRITY_FAILURE', damage=None)
        parsed, ends, hashes = {}, {}, {}
        for name, size in SIZES.items():
            raw = files.get('journal/' + name, b'')
            rows, end, bad = read_frames(raw)
            parsed[name], ends[name] = rows, end
            hashes[name] = rows[-1][2] if rows else bytes(32)
            if bad is not None and damage is None:
                damage = dict(file=name, offset=bad)
        has_open = bool(parsed['dispatch.log']) and parsed['dispatch.log'][0][1]['type'] == 'OPEN'
        if not has_open and damage is None:
            if creation_prefix(entries, files):
                return dict(status='OPEN_INCOMPLETE')
            return dict(status='INTEGRITY_FAILURE', damage=None)
        if has_open:
            for name, size in SIZES.items():
                if len(files.get('journal/' + name, b'')) != size:
                    damage = dict(file=name, offset=None)
                    break
            if set(entries) - set(PREFIX) - set(files) or not set(PREFIX) <= set(entries):
                damage = damage or dict(file='dispatch.log', offset=None)
        if damage is not None:
            return dict(status='INTEGRITY_FAILURE', damage=damage)
        rows = []
        seen = set()
        for name in SIZES:
            for offset, body, hashed in parsed[name]:
                if body['seq'] in seen or ((body['type'] in FAILURE_TYPES) != (name == 'failure.reserve')):
                    return dict(status='INTEGRITY_FAILURE', damage=dict(file=name, offset=offset))
                seen.add(body['seq'])
                rows.append((body['seq'], name, offset, body, hashed))
        last_seq = {n: None for n in SIZES}
        last_hash = {n: bytes(32) for n in SIZES}
        open_record = None
        last_recovery = None
        for seq, name, offset, body, hashed in sorted(rows):
            try:
                if body['type'] == 'STOP' and body['last_dispatch_hash'] != last_hash['dispatch.log'].hex():
                    raise Refused('INTEGRITY_FAILURE')
                open_record = replay(model, body, files, last_seq, open_record)
            except (Refused, KeyError, TypeError, ValueError) as error:
                # Malformed fields are integrity evidence, never a repaired state.
                return dict(status='INTEGRITY_FAILURE', damage=dict(file=name, offset=offset))
            last_seq[name], last_hash[name] = seq, hashed
            if body['type'] == 'RECOVERY':
                last_recovery = body['result_sha256']
        result = result_for(model, files)
        result_sha256 = digest(enc(RECOVERY_TAG, result))
        report = dict(status='CLOSED' if model.state == 'CLOSED' else 'RECOVERED',
                      result=result, result_sha256=result_sha256, appended=None)
        if model.state != 'CLOSED' and last_recovery != result_sha256:
            seq = max(seen) + 1
            body = dict(type='RECOVERY', seq=seq, result_sha256=result_sha256, counts=counts_for(result))
            raw = frame(body, hashes['failure.reserve'])
            end = ends['failure.reserve']
            if recovery_room(end, len(raw)):
                fd = descriptors['journal/failure.reserve']
                def recheck():
                    if (identity(fs.fstat(root)) != root_identity or fs.fstat(fd).st_nlink != 1
                        or identity(fs.fstat(descriptors['journal'])) != identity(entries['journal'])
                        or identity(fs.stat('journal', dir_fd=root, follow_symlinks=False)) != identity(entries['journal'])
                        or fs.fstat(fd).st_uid != os.getuid()
                        or stat.S_IMODE(fs.fstat(fd).st_mode) != 0o600):
                        raise Refused('STORE_IDENTITY')
                recheck()
                fs.lseek(fd, end, os.SEEK_SET)
                if fs.read(fd, len(raw)) != bytes(len(raw)):
                    raise Refused('INTEGRITY_FAILURE')
                fs.lseek(fd, end, os.SEEK_SET)
                try:
                    write_all(fs, fd, raw, recheck)
                    fs.fsync(fd)
                except OSError as error:
                    raise Refused('JOURNAL_FAILURE') from error
                report['appended'] = dict(file='failure.reserve', offset=end, body=body, hex=raw.hex())
        return report
    except OSError as error:
        raise Refused('FS_ERROR') from error
    finally:
        for fd in reversed(list(descriptors.values())):
            fs.close(fd)
