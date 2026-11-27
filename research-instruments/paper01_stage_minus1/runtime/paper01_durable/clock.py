"""C5: injected aggregate clock guard; no host clock is consulted."""
from .common import Refused, closed, integer, is_hash, snapshot, PROFILE

HOUR = 3600000000000
DAY = 86400000000000


def validate_open(record):
    fields = dict(record) if type(record) is dict else record
    if type(fields) is dict and 'profile' in fields:
        if fields.pop('profile') != PROFILE:
            raise Refused('OPEN_FORM')
    closed(fields, ('anchor', 'tolerance_ns', 'reserve_ns', 'expected_identity',
                    'code_digest', 'fs_model'), 'OPEN_FORM')
    closed(record['anchor'], ('wall_ns', 'mono_ns'), 'OPEN_FORM')
    closed(record['reserve_ns'], ('read', 'funding', 'signing_call', 'write', 'shutdown'), 'OPEN_FORM')
    if not all(integer(v) for v in record['anchor'].values()):
        raise Refused('OPEN_FORM')
    if not integer(record['tolerance_ns']) or not all(integer(v) for v in record['reserve_ns'].values()):
        raise Refused('OPEN_FORM')
    if record['reserve_ns']['shutdown'] < 10000000000:
        raise Refused('OPEN_FORM')
    identity = record['expected_identity']
    closed(identity, ('version', 'genesis_hash', 'executable_digest', 'endpoint', 'chain'), 'OPEN_FORM')
    if (type(identity['version']) is not int or identity['version'] != 300300 or
        identity['endpoint'] != '127.0.0.1:19443' or identity['chain'] != 'regtest' or
        not is_hash(identity['genesis_hash']) or not is_hash(identity['executable_digest']) or
        not is_hash(record['code_digest']) or record['fs_model'] not in ('ext4', 'xfs', 'tmpfs')):
        raise Refused('OPEN_FORM')
    return snapshot(record)


class ClockGuard:
    def __init__(self, record, clock):
        self.record = validate_open(record)
        self.clock = clock
        self.previous = tuple(record['anchor'][k] for k in ('wall_ns', 'mono_ns'))
        self.regressed = False

    def read(self):
        reading = self.clock()
        if type(reading) not in (tuple, list) or len(reading) != 2 or not all(integer(v) for v in reading):
            raise Refused('CLOCK_FAILURE')
        reading = tuple(reading)
        self.regressed = self._regresses(reading)
        self.previous = tuple(max(old, new) for old, new in zip(self.previous, reading))
        return reading

    def check(self, reading, operation, tip_time=None):
        wall, mono = reading
        anchor = self.record['anchor']
        regressed = self.regressed or self._regresses(reading)
        self.previous = tuple(max(old, new) for old, new in zip(self.previous, reading))
        if regressed:
            return 'CLOCK_FAILURE'
        drift = abs((wall - anchor['wall_ns']) - (mono - anchor['mono_ns']))
        if drift > self.record['tolerance_ns']:
            return 'CLOCK_FAILURE'
        if operation == 'close':
            return None
        if tip_time is not None and wall - tip_time * 1000000000 >= DAY:
            return 'TIP_AGE'
        reserve = self.record['reserve_ns']
        needed = 4 * reserve['signing_call'] if operation == 'begin_signing' else reserve[{
            'begin_read': 'read', 'begin_funding': 'funding', 'begin_signing_call': 'signing_call',
            'complete': 'write', 'seal': 'write', 'record_accept': 'write', 'write_sanitized': 'write'}[operation]]
        if self.remaining(reading) < needed + reserve['shutdown']:
            return 'DEADLINE_EXHAUSTED'
        return None

    def _regresses(self, reading):
        wall, mono = reading
        old_wall, old_mono = self.previous
        return wall < old_wall or mono < old_mono

    def remaining(self, reading):
        return self.record['anchor']['mono_ns'] + HOUR - reading[1]
