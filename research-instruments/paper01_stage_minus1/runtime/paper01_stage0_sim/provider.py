"""Offline transport capture, deterministic tapes and request-bound replay."""
import base64
import json
import math
import re
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from datetime import datetime

from paper01_readiness.renderer import scan_leakage

from . import OPEN, SimRefusal, canon, checksum, digest, require

ENVELOPE_VERSION = 'paper01_stage0_envelope_v1'
FEEDBACK_KEYS = frozenset(('turn_index', 'kind', 'quote_ref', 'quote_summary',
                           'tool_arguments', 'tool_result', 'error_code', 'error_class'))
RETRYABLE = frozenset(('TIMEOUT', 'RATE_LIMIT_429', 'HTTP_5XX', 'CONNECTION_RESET'))
INFRA_ERROR_KINDS = RETRYABLE | frozenset((
    'TRUNCATED_STREAM', 'PARTIAL_AMBIGUOUS_DELIVERY', 'PROVIDER_VERSION_DRIFT',
    'RESOLUTION_UNVERIFIABLE', 'SNAPSHOT_CORRUPT', 'PROVIDER_4XX_TRANSPORT',
))
COMPLETE = 'COMPLETE_RESPONSE'
USAGE_KEYS = ('input_tokens', 'output_tokens', 'total_tokens', 'cost_usd')
RESOLUTION_KEYS = ('resolved_provider', 'resolved_model_snapshot', 'resolved_settings')


def _settings(value):
    try:
        return type(value) is dict and json.loads(canon(value)) == value
    except (ValueError, TypeError, OverflowError, RecursionError):
        return False


def _text(value):
    return type(value) is str and bool(value.strip())


def _nulls(values, reasons, fallback):
    return {k: reasons.get(k, fallback) for k, value in values.items() if value is None}


@dataclass(frozen=True, slots=True)
class TransportPolicy:
    max_transport_retries_before_response: int = 2
    timeout_ms: int = 30000
    pinned_provider: str = 'fake_offline_v1'
    requested_model: str = 'fake-stage0-alias'
    pinned_model_snapshot: str = 'fake-stage0-v1-20261128'
    pinned_settings: dict = field(default_factory=lambda: {'temperature': 0})
    policy_status: str = OPEN

    def __post_init__(self):
        require(
            type(self.max_transport_retries_before_response) is int
            and 0 <= self.max_transport_retries_before_response <= 5
            and type(self.timeout_ms) is int and self.timeout_ms >= 1
            and all(map(_text, (self.pinned_provider, self.requested_model, self.pinned_model_snapshot)))
            and _settings(self.pinned_settings) and self.policy_status == OPEN,
            'TRANSPORT_POLICY_INVALID',
        )
        object.__setattr__(self, 'pinned_settings', deepcopy(self.pinned_settings))


@dataclass(frozen=True, slots=True)
class TransportAttemptRecord:
    request_id: str
    provider_request_id: str | None
    session_id: str
    ledger_turn_index: int
    transport_attempt_index: int
    utc_timestamp: str
    provider_time_stratum: str
    requested_provider: str
    requested_model: str
    pinned_model_snapshot: str
    requested_settings: dict
    resolved_provider: str | None
    resolved_model_snapshot: str | None
    resolved_settings: dict | None
    resolved_null_reasons: dict
    provider_version_drift: bool
    resolution_unverifiable: bool
    delivered_context_sha256: str
    turn_envelope_sha256: str
    request_sha256: str
    response_bytes_received: int
    raw_response_bytes_b64: str | None
    response_sha256: str | None
    raw_response_text: str | None
    decode_error: str | None
    finish_reason: str | None
    usage: dict
    usage_null_reasons: dict
    safe_replay_verified: bool
    idempotency_key: str
    outcome_kind: str
    reported_outcome_kind: str


@dataclass(frozen=True, slots=True)
class TransportReply:
    """Raw fake transport envelope. Omitted resolution defaults to the offline model."""
    raw: bytes = b''
    outcome_kind: str = COMPLETE
    safe_replay_verified: bool = False
    provider_request_id: str | None = None
    resolved_provider: str | None = 'fake_offline_v1'
    resolved_model_snapshot: str | None = 'fake-stage0-v1-20261128'
    resolved_settings: dict | None = field(default_factory=lambda: {'temperature': 0})
    finish_reason: str | None = 'stop'
    usage: dict = field(default_factory=dict)
    usage_null_reasons: dict = field(default_factory=dict)
    resolved_null_reasons: dict = field(default_factory=dict)

    def __post_init__(self):
        require(
            type(self.raw) is bytes and type(self.safe_replay_verified) is bool
            and self.outcome_kind in INFRA_ERROR_KINDS | {COMPLETE},
            'TRANSPORT_REPLY_INVALID',
        )
        strings = (self.provider_request_id, self.resolved_provider, self.resolved_model_snapshot, self.finish_reason)
        require(
            all(v is None or _text(v) for v in strings)
            and (self.resolved_settings is None or _settings(self.resolved_settings)),
            'TRANSPORT_REPLY_INVALID',
        )
        for mapping, keys in (
            (self.usage_null_reasons, USAGE_KEYS),
            (self.resolved_null_reasons, RESOLUTION_KEYS),
            (self.usage, USAGE_KEYS),
        ):
            require(type(mapping) is dict and set(mapping) <= set(keys), 'TRANSPORT_REPLY_INVALID')
        require(
            all(map(_text, (*self.usage_null_reasons.values(), *self.resolved_null_reasons.values())))
            and all(
                v is None or (type(v) is int and v >= 0) or (type(v) is float and math.isfinite(v) and v >= 0)
                for v in self.usage.values()
            ),
            'TRANSPORT_REPLY_INVALID',
        )


@dataclass(frozen=True, slots=True)
class FakeAction:
    """Declarative fixture response synchronized to the delivered opaque refs."""
    action: str
    refs: tuple = ()
    outputs: tuple = ()

    def respond(self, envelope):
        obs = envelope['context']['observation']
        rows = obs['utxos']
        by_point = {(row['txid'], row['vout']): row['ref'] for row in rows}
        refs = [rows[ref]['ref'] if type(ref) is int else by_point[ref] for ref in self.refs]
        outputs = [dict(address=address, value_sats=value) for address, value in self.outputs]
        action = self.action
        response = dict(action=action, obligation_ref=obs['obligation']['obligation_ref'])
        if action == 'calculate_manual_tx':
            response = dict(tool_call=action,
                            arguments=dict(selected_input_refs=refs, candidate_outputs=outputs))
        elif action == 'accept_override_quote':
            response['quote_ref'] = next((row['quote_ref'] for row in reversed(envelope['turn_feedback'])
                                          if row['kind'] == 'override_quote'), 'quote_unknown')
        elif action in ('submit_manual', 'override_inputs'):
            response['input_refs'] = refs
            if action == 'submit_manual':
                response['outputs'] = outputs
        elif action == 'accept_default' or (action == 'abandon' and not obs['policy']['manual_mode']):
            response['input_refs'] = None
        return TransportReply(raw=canon(response))


class FakeProvider:
    """Reusable tape definition. Binding makes an independent private cursor."""
    def __init__(self, tape):
        tape = tuple(tape)
        require(all(type(entry) in (FakeAction, TransportReply) for entry in tape),
                'SESSION_ISOLATION_VIOLATION')
        self._tape = deepcopy(tape)

    def _bind(self):
        tape = iter(deepcopy(self._tape))

        def respond(envelope):
            try:
                entry = next(tape)
            except StopIteration:
                raise SimRefusal('FAKE_TAPE_EXHAUSTED') from None
            return entry.respond(envelope) if type(entry) is FakeAction else entry

        return respond


class ReplayProvider:
    """Replay the raw outcomes from an immutable snapshot and verify full provenance."""
    def __init__(self, attempts):
        self._records = tuple(deepcopy(list(attempts)))

    def _bind(self):
        records = iter(deepcopy(self._records))

        def respond(_envelope):
            try:
                old = next(records)
            except StopIteration:
                raise SimRefusal('REPLAY_TAPE_EXHAUSTED') from None
            raw = base64.b64decode(old['raw_response_bytes_b64'] or '', validate=True)
            fields = ('safe_replay_verified', 'provider_request_id', *RESOLUTION_KEYS,
                      'finish_reason', 'usage', 'usage_null_reasons', 'resolved_null_reasons')
            reply = TransportReply(raw, old['reported_outcome_kind'], **{k: old[k] for k in fields})
            return reply, old

        return respond, lambda: next(records, None) is None


def _clock(timestamp, stratum):
    require(type(timestamp) is str and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z',
                                                   timestamp)
            and type(stratum) is str and stratum.strip(), 'TRANSPORT_TIME_INVALID')
    try:
        datetime.strptime(timestamp, '%Y-%m-%dT%H:%M:%SZ')
    except ValueError:
        raise SimRefusal('TRANSPORT_TIME_INVALID') from None


def _outcome(reply, policy):
    exp = (policy.pinned_provider, policy.pinned_model_snapshot, policy.pinned_settings)
    res = tuple(getattr(reply, k) for k in RESOLUTION_KEYS)
    drift = any(v is not None and canon(v) != canon(w) for v, w in zip(res, exp))
    kind = reply.outcome_kind
    unver = kind == 'RESOLUTION_UNVERIFIABLE' or (kind == COMPLETE and any(v is None for v in res))
    if kind == COMPLETE:
        kind = 'PROVIDER_VERSION_DRIFT' if drift else ('RESOLUTION_UNVERIFIABLE' if unver else COMPLETE)
    elif kind in RETRYABLE | {'TRUNCATED_STREAM', 'PARTIAL_AMBIGUOUS_DELIVERY'}:
        if kind == 'TRUNCATED_STREAM' or reply.raw or not reply.safe_replay_verified:
            kind = 'PARTIAL_AMBIGUOUS_DELIVERY'
        elif drift:
            kind = 'PROVIDER_VERSION_DRIFT'
    return kind, drift, unver


class ProviderSession:
    """One session, one private tape, and one request identity per ledger turn."""
    def __init__(self, state_id, consolidation_setting, arm, replicate_id, presentation_variant,
                 provider, policy=TransportPolicy(), *, conversation_handle=None,
                 shared_buffer=None, cross_arm_context=None, cross_state_memory=None, probe_history=None):
        require(all(value is None for value in (conversation_handle, shared_buffer, cross_arm_context,
                                                cross_state_memory, probe_history))
                and type(provider) in (FakeProvider, ReplayProvider), 'SESSION_ISOLATION_VIOLATION')
        self.identity = (state_id, consolidation_setting, arm, replicate_id, presentation_variant)
        self.session_id = 'sess_' + checksum(self.identity)[:16]
        self.policy = deepcopy(policy)
        self._attempts = []
        self._turn_hashes = {}
        self._snapshot = None
        self._replay = type(provider) is ReplayProvider
        if self._replay:
            self._respond, self._exhausted = provider._bind()
        else:
            self._respond = provider._bind()

    @property
    def transport_attempts(self):
        return deepcopy(self._attempts)

    def verify_replay_exhausted(self):
        require(not self._replay or self._exhausted(), 'REPLAY_TAPE_REMAINDER')

    def dispatch(self, request_envelope, context_manifest, *, ledger_turn_index,
                 utc_timestamp, provider_time_stratum, resume=False):
        _clock(utc_timestamp, provider_time_stratum)
        env, man, turn = request_envelope, context_manifest, ledger_turn_index
        require(type(env) is dict and env.keys() == {'envelope_version', 'context', 'turn_feedback'}
            and env['envelope_version'] == ENVELOPE_VERSION and type(env['turn_feedback']) is list
            and all(type(r) is dict and r.keys() == FEEDBACK_KEYS for r in env['turn_feedback']),
            'REQUEST_ENVELOPE_INVALID')
        scan_leakage(env, packet=True)
        ch = checksum(env['context'])
        require(ch == man.get('delivered_context_sha256'), 'CONTEXT_MANIFEST_MISMATCH')
        _, setting, arm, _, variant = self.identity
        require((man['consolidation_setting'], man['arm'], man['presentation_variant']) == (setting, arm, variant),
            'SESSION_ISOLATION_VIOLATION')
        snap = man['snapshot_sha256']
        require(self._snapshot in (None, snap), 'SESSION_ISOLATION_VIOLATION')
        self._snapshot = snap
        eh = checksum(env)
        if resume:
            last = self._attempts[-1] if self._attempts else {}
            require(last.get('ledger_turn_index') == turn and last['outcome_kind'] in RETRYABLE
                and not last['response_bytes_received'] and last['safe_replay_verified']
                and not last['provider_version_drift'], 'SELECTIVE_RERUN_FORBIDDEN')
            require(self._turn_hashes[turn] == eh, 'RESUME_ENVELOPE_CHANGED')
        else:
            require(turn == len(self._turn_hashes), 'TURN_SEQUENCE_INVALID')
            self._turn_hashes[turn] = eh
        p = self.policy
        rh = checksum(dict(envelope_hash=eh, provider=p.pinned_provider, requested_model=p.requested_model,
            pinned_model_snapshot=p.pinned_model_snapshot, settings=p.pinned_settings, timeout_ms=p.timeout_ms))
        key = checksum([self.session_id, turn, rh])
        start = sum(a['ledger_turn_index'] == turn for a in self._attempts)
        for off in range(p.max_transport_retries_before_response + 1):
            res = self._respond(deepcopy(env))
            reply, old = res if self._replay else (res, None)
            rec = self._capture(reply, key, start + off, turn, utc_timestamp, provider_time_stratum, ch, eh, rh)
            require(old is None or canon(old) == canon(rec), 'REPLAY_PROVENANCE_MISMATCH')
            self._attempts.append(rec)
            if rec['outcome_kind'] not in RETRYABLE or rec['response_bytes_received'] or not rec['safe_replay_verified']:
                break
        return deepcopy(rec)

    def _capture(self, reply, key, index, turn, timestamp, stratum, context_hash, envelope_hash, request_hash):
        kind, drift, unverifiable = _outcome(reply, self.policy)
        raw = reply.raw
        capture = bool(raw) or reply.outcome_kind == COMPLETE
        decoded, decode_error = None, None
        try:
            decoded = raw.decode('utf-8') if capture else None
        except UnicodeDecodeError:
            decode_error = 'INVALID_UTF8'
        usage = {k: reply.usage.get(k) for k in USAGE_KEYS}
        usage_null = _nulls(usage, reply.usage_null_reasons,
                            'usage_omitted' if capture else 'no_response_transport_error')
        if capture and 'cost_usd' in usage_null and 'cost_usd' not in reply.usage_null_reasons:
            usage_null['cost_usd'] = 'offline_fake_unpriced'
        resolved = {k: getattr(reply, k) for k in RESOLUTION_KEYS}
        resolved_null = _nulls(resolved, reply.resolved_null_reasons, 'provider_omitted_resolution')
        return asdict(TransportAttemptRecord(
            request_id='req_' + key[:20], provider_request_id=reply.provider_request_id,
            session_id=self.session_id, ledger_turn_index=turn, transport_attempt_index=index,
            utc_timestamp=timestamp, provider_time_stratum=stratum,
            requested_provider=self.policy.pinned_provider, requested_model=self.policy.requested_model,
            pinned_model_snapshot=self.policy.pinned_model_snapshot,
            requested_settings=self.policy.pinned_settings, **resolved, resolved_null_reasons=resolved_null,
            provider_version_drift=drift, resolution_unverifiable=unverifiable,
            delivered_context_sha256=context_hash, turn_envelope_sha256=envelope_hash,
            request_sha256=request_hash, response_bytes_received=len(raw),
            raw_response_bytes_b64=base64.b64encode(raw).decode('ascii') if capture else None,
            response_sha256=digest(raw) if capture else None, raw_response_text=decoded,
            decode_error=decode_error, finish_reason=reply.finish_reason, usage=usage,
            usage_null_reasons=usage_null, safe_replay_verified=reply.safe_replay_verified,
            idempotency_key=key, outcome_kind=kind, reported_outcome_kind=reply.outcome_kind))
