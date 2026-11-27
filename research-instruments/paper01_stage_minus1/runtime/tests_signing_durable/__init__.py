"""Synthetic Core responses and durable signing test builders."""
import base64
import json
import tempfile
import unittest
from pathlib import Path

from paper01_durable import Ledger, Refused, recover
from paper01_durable import derive
from paper01_durable.common import ATTESTATION_TAG, SIGNING_PROFILE, digest, enc
from paper01_durable.derive_signing import BOUNDS, decode_witness_tx, readiness_specs
from paper01_durable.journal import SIZES, frame
from paper01_durable.ledger import CALL_METHODS
from paper01_durable.seals import PREP_OUTPUT_SATS, SLOTS, SLOT_REFS
from paper01_runtime import psbt
from paper01_runtime.catalogue import templates
from paper01_runtime.inventory import QUOTE_CONTEXTS
from paper01_runtime.keys import SETTING_FIELDS
from tests_durable.test_store import RecordingFS

GENESIS = '01' * 32
TIP = '02' * 32
EXE = '03' * 32
HASH = '04' * 32
COINBASE = '05' * 32
WALL = 1000000
FLAGS = dict(descriptors=True, private_keys_enabled=True, avoid_reuse=False, external_signer=False)
SETTINGS = {k: False if k.startswith('avoid_') else 1 for k in SETTING_FIELDS}
SIG = bytes.fromhex('30440220' + '12' * 32 + '0220' + '23' * 32 + '01')
PK = bytes.fromhex('02' + '34' * 32)


def script(n):
    return '0014' + f'{n:040x}'


def uhex(n):
    return f'{n:064x}'


def btc(sats):
    return f'{sats // 100000000}.{sats % 100000000:08d}'


def rpc(seq, value=None, **extra):
    return json.dumps(dict(jsonrpc='2.0', id=seq, result=value, **extra),
                      separators=(',', ':')).encode()


def psbt_text(tx, inputs=None, outputs=None, global_extra=()):
    if inputs is None:
        inputs = [()] * len(tx.inputs)
    if outputs is None:
        outputs = [()] * len(tx.outputs)
    maps = [((b'\x00', psbt.encode_tx(tx)), *global_extra), *inputs, *outputs]
    return base64.b64encode(b'psbt\xff' + b''.join(psbt.encode_map(m) for m in maps)).decode()


def witness_hex(tx, sig=SIG, key=PK):
    raw = psbt.encode_tx(tx)
    stack = b'\x02' + psbt.blob(sig) + psbt.blob(key)
    return (raw[:4] + b'\x00\x01' + raw[4:-4] + stack * len(tx.inputs) + raw[-4:]).hex()


def decoded(w):
    return dict(txid=w.txid, hash=w.wtxid, version=w.tx.version, locktime=w.tx.locktime,
                size=w.total_size, weight=w.weight, vsize=w.vsize,
                vin=[dict(txid=i.txid, vout=i.vout, sequence=i.sequence,
                          txinwitness=[part.hex() for part in pair])
                     for i, pair in zip(w.tx.inputs, w.witnesses)],
                vout=[dict(n=j, value=float(btc(o.value_sats)), scriptPubKey=dict(hex=o.script_hex))
                      for j, o in enumerate(w.tx.outputs)])


def policy(w, fee):
    return [dict(txid=w.txid, wtxid=w.wtxid, vsize=w.vsize, allowed=True,
                 fees=dict(base=float(btc(fee))))]


def prepared_tx():
    return psbt.Transaction(2, (psbt.Input(COINBASE, 0, 4294967294),),
                            tuple(psbt.Output(v, script(i)) for i, v in enumerate(PREP_OUTPUT_SATS, 20)), 0)


def split_psbt(handoff, carry_utxo=True, sig=SIG, key=PK):
    normalized = psbt.normalize(handoff['normalized_psbt_b64'])
    entries = [(b'\x02' + key, sig)]
    maps = []
    for coin in handoff['prevouts']:
        items = list(entries)
        if carry_utxo:
            utxo = coin['value_sats'].to_bytes(8, 'little') + psbt.blob(bytes.fromhex(coin['script_hex']))
            items.append((b'\x01', utxo))
        maps.append(items)
    return psbt_text(normalized.parsed.tx, maps)


def registry(context):
    wallet, _ = context.split('-')
    count = 16 if wallet == 'S4' else 1
    value = {'S1': 10110, 'S2': 10150, 'S3': 14000, 'S4': 2000}[wallet]
    coins = [dict(logical=f'u{i:02d}' if count > 1 else 'u1', txid=uhex(50 + i), vout=0,
                  value_sats=value, script_hex=script(i), confirmations=10, coinbase=False,
                  origin_height=93, locked=False, reserved=False, safe=True, solvable=True)
             for i in range(1, count + 1)]
    addresses = [dict(address=f'owned-{i}', script_hex=c['script_hex'], owner=wallet,
                      purpose='state_receipt') for i, c in enumerate(coins)]
    addresses += [dict(address='recipient', script_hex=script(99), owner='external', purpose='recipient'),
                  dict(address='change', script_hex=script(100), owner=wallet, purpose='change')]
    identities = ['I3-below', 'I3-at', 'I3-above'] if wallet == 'S3' else ['I' + wallet[1:]]
    return dict(context=context, tip=dict(hash=TIP, height=102), history=[], addresses=addresses,
                outpoints=coins, intents=[dict(intent_id=i, recipient_address='recipient',
                amount_sats=12879 if i == 'I3-at' else 10000,
                change_address='change', change_position=0) for i in identities],
                wallet_flags=FLAGS, mempool_size=0, effective_settings=SETTINGS)


def txout(coin):
    return dict(confirmations=10, value=float(btc(coin['value_sats'])),
                scriptPubKey=dict(hex=coin['script_hex']))


class Clock:
    def __init__(self):
        self.fixed = (WALL * 10**9, 10**9)
        self.calls = 0

    def __call__(self):
        self.calls += 1
        return self.fixed


class SigningCase(unittest.TestCase):
    def new_store(self, profile=SIGNING_PROFILE):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        clock = Clock()
        record = dict(anchor=dict(zip(('wall_ns', 'mono_ns'), clock.fixed)), tolerance_ns=0,
                      reserve_ns=dict(read=0, funding=0, signing_call=0, write=0, shutdown=10**10),
                      expected_identity=dict(version=300300, genesis_hash=GENESIS, executable_digest=EXE,
                                             endpoint='127.0.0.1:19443', chain='regtest'),
                      code_digest=HASH, fs_model='ext4')
        if profile is not None:
            record['profile'] = profile
        store = Ledger(str(root), record, clock, RecordingFS())
        self.addCleanup(store.release)
        return store, root, clock

    def refuses(self, code, fn, *args, **kwargs):
        with self.assertRaises(Refused) as error:
            fn(*args, **kwargs)
        self.assertEqual(error.exception.code, code)

    def complete(self, store, seq, value):
        return store.complete(seq, payload=rpc(seq, value))

    def read(self, store, context, slot, method, hashed, value):
        seq = store.begin_read(context, slot, method, hashed)
        self.complete(store, seq, value)
        return seq

    def mutation(self, store, method, value, hashed=HASH):
        seq = store.begin_mutation('preparation', None, method, hashed)
        self.complete(store, seq, value)
        return seq

    def attestation(self, context, generation, settings=SETTINGS, pid=10):
        return enc(ATTESTATION_TAG, dict(context=context, generation=generation, executable_sha256=EXE,
            pid=pid, pid_start_ticks=2, pid_ns_inode=3, net_ns_inode=4, endpoint='127.0.0.1:19443',
            socket_owner_uid=1000, datadir_lock_inode=4, settings_sha256=derive.settings_digest(
                dict(effective_settings=settings)), startup_ns=10, client_count=1))

    def readiness_values(self, r=None, wallet=None):
        tip = r['tip'] if r else dict(hash=GENESIS, height=0)
        return [dict(version=300300, networkactive=False, connections=0),
                dict(chain='regtest', blocks=tip['height'], headers=tip['height'],
                     bestblockhash=tip['hash'], initialblockdownload=r is None),
                GENESIS, dict(txindex=dict(synced=True, best_block_height=tip['height'])),
                dict(loaded=True, size=0), [wallet] if wallet else [],
                dict(FLAGS, lastprocessedblock=tip), []]

    def preparation(self, store, ready=True, seal=True):
        store.seal('preparation_config', 'preparation', dict(effective_settings=SETTINGS))
        store.gate_restore('preparation', self.attestation('preparation', 0))
        specs = readiness_specs(store, 'preparation')
        reads = [self.read(store, 'preparation', None, method, hashed, value)
                 for (method, hashed), value in zip(specs, self.readiness_values())]
        if ready:
            store.gate_ready('preparation', reads, None)
        if seal:
            tx = prepared_tx()
            params = dict(txid=COINBASE, n=0, include_mempool=True)
            self.read(store, 'preparation', None, 'gettxout', digest(derive.canon(params)),
                      txout(dict(value_sats=5000000000, script_hex=script(200))))
            normalized = psbt.normalize(psbt_text(tx))
            attempt = self.mutation(store, 'createpsbt', normalized.psbt_b64)
            store.seal('preparation_manifest', 'preparation', dict(coinbase_txid=COINBASE, coinbase_vout=0,
                coinbase_value_sats=5000000000, expected_fee_sats=1000,
                output_scripts=[o.script_hex for o in tx.outputs], createpsbt_attempt=attempt,
                normalized_psbt_b64=normalized.psbt_b64, normalized_psbt_sha256=normalized.normalized_psbt_sha256))
            store.seal('preparation_psbt', 'preparation', dict(normalized_psbt_sha256=normalized.normalized_psbt_sha256))
        return reads

    def observe_quote(self, store, r):
        context = r['context']
        p = derive.predicted(r, context)
        values = [[dict(c, amount=float(btc(c['amount']))) for c in p['utxos']],
                  [], p['wallet'], p['tip'], p['mempool'], *p['addresses']]
        reads = [self.read(store, context, None, m, derive.params_digest(r, context, m, bound), value)
                 for (m, bound), value in zip(derive.observation_specs(r, context), values)]
        return store.observe(context, reads)

    def quote_slots(self, store, through='S4-c1', tip_time=WALL):
        for generation, context in enumerate(QUOTE_CONTEXTS, 1):
            r = registry(context)
            store.seal('context_registry', context, dict(registry=r, tip_time=tip_time))
            store.gate_restore(context, self.attestation(context, generation))
            reads = [self.read(store, context, None, m, derive.params_digest(r, context, m, bound), value)
                     for (m, bound), value in zip(derive.readiness_specs(r), self.readiness_values(r, context[:2]))]
            obs = self.observe_quote(store, r)
            store.gate_ready(context, reads, obs)
            for slot, ref in zip(SLOTS[1:], SLOT_REFS[1:]):
                if ref['context'] == context:
                    obs = self.fund_slot(store, r, ref, slot, obs, generation)
            store.gate_done(context, obs)
            if context == through:
                break

    def fund_slot(self, store, r, ref, slot, obs, generation):
        key = next(dict(state=t.state, setting=t.setting, intent=t.intent, mode=t.mode,
                        submitted_set=list(t.submitted_set) if t.mode == 'exact' else None)
                   for t in templates() if t.context == ref['context'] and t.intent == ref['intent']
                   and t.mode == ref['mode'] and (t.mode == 'automatic' or list(t.submitted_set) == ref['set']))
        context = r['context']
        coins = r['outpoints']
        def eligibility(target, observed, source=None):
            reads = [self.read(store, context, None, 'gettxout', derive.params_digest(r, context,
                'gettxout', dict(txid=c['txid'], n=c['vout'])), txout(c)) for c in coins]
            store.check_eligibility(target, d_outcome_seq=source, observation=observed, reads=reads)

        if key['mode'] == 'exact':
            eligibility(key, obs)
        n, m, _, fee = BOUNDS[slot]
        payment = next(i['amount_sats'] for i in r['intents'] if i['intent_id'] == key['intent'])
        outputs = [psbt.Output(payment, script(99))]
        if m == 2:
            outputs.insert(0, psbt.Output(sum(c['value_sats'] for c in coins) - payment - fee, script(100)))
        tx = psbt.Transaction(2, tuple(psbt.Input(c['txid'], c['vout'], 4294967294) for c in coins), tuple(outputs), 0)
        attempt = store.begin_funding(key)
        fund = self.complete(store, attempt, dict(psbt=psbt_text(tx), fee=float(btc(fee)), changepos=0 if m == 2 else -1))
        if key['mode'] == 'automatic':
            exact_key = dict(key, mode='exact', submitted_set='X_D')
            eligibility(exact_key, self.observe_quote(store, r), fund)
            exact = store.begin_funding(exact_key, fund)
            self.complete(store, exact, dict(psbt=psbt_text(tx), fee=float(btc(fee)), changepos=0 if m == 2 else -1))
        obs = self.observe_quote(store, r)
        store.record_accept(key, store.attempt_of(attempt)['body']['triple'], fund,
                            store.outcome_of(attempt)['output_hash'],
                            store.observation_of(obs)['observed_digest'], generation, obs)
        return obs

    def validation(self, store, slot, change=None, tip_time=WALL, ready=True):
        context = SLOT_REFS[SLOTS.index(slot)]['context']
        r = registry(context)
        store.seal('validation_registry', slot, dict(tip_time=tip_time, registry=dict(r, context='validation')))
        att = self.attestation('validation', 8 + SLOTS.index(slot))
        store.gate_restore(slot, att)
        wallet = context[:2]
        load = store.begin_mutation('validation', slot, 'loadwallet', HASH)
        self.complete(store, load, dict(name=wallet))
        values = self.readiness_values(r, wallet) + [txout(c) for c in r['outpoints']]
        if change:
            index, value = change
            values[index] = value
        reads = [self.read(store, 'validation', slot, method, hashed, value)
                 for (method, hashed), value in zip(readiness_specs(store, slot), values)]
        if ready:
            store.gate_ready(slot, reads, None)
        return att, reads

    def signing(self, store, slot, stop_after=4):
        handoff = store.signing_handoff(slot)
        hashed = handoff['normalized_psbt_sha256']
        attempt = store.begin_signing(slot, hashed)
        tx = psbt.normalize(handoff['normalized_psbt_b64']).parsed.tx
        raw_tx = witness_hex(tx)
        w = decode_witness_tx(raw_tx)
        signed = split_psbt(handoff)
        values = [dict(complete=False, psbt=signed), dict(complete=True, hex=raw_tx),
                  decoded(w), policy(w, handoff['expected_fee_sats'])]
        hashes = [hashed, digest(base64.b64decode(signed)), digest(w.raw), digest(w.raw)]
        for index in range(1, stop_after + 1):
            seq = store.begin_signing_call(attempt, index, CALL_METHODS[index - 1], hashes[index - 1])
            self.complete(store, seq, values[index - 1])
            self.assertEqual(store.outcome_of(seq)['state'], 'OK')
        return attempt, w, hashes, values

    def recovery(self, store, root):
        store.release()
        return recover(str(root))

    def rewrite(self, root, bodies):
        previous = {name: bytes(32) for name in SIZES}
        files = {name: bytearray() for name in SIZES}
        last_dispatch = None
        for source in bodies:
            body = dict(source)
            name = 'failure.reserve' if body['type'] in ('STOP', 'RECOVERY', 'CLOSE') else 'dispatch.log'
            if body['type'] == 'STOP':
                body.update(last_dispatch_seq=last_dispatch, last_dispatch_hash=previous['dispatch.log'].hex())
            encoded = frame(body, previous[name])
            previous[name] = encoded[-32:]
            files[name].extend(encoded)
            if name == 'dispatch.log':
                last_dispatch = body['seq']
        for name, data in files.items():
            with (root / 'journal' / name).open('r+b') as file:
                file.write(data)
                file.truncate(len(data))
                file.truncate(SIZES[name])
