"""SIGKILL barrier worker; runs recorded calls with a scripted fake dispatcher."""
import copy
import sys
from pathlib import Path
from paper01_durable import Refused, recover
from tests_profile.helpers import fixture, HISTORIES, fresh, steps_for, store_data, call


def pause():
    print('CUT', flush=True)
    sys.stdin.readline()
    raise AssertionError('kill barrier resumed')


def main():
    root, ident = Path(sys.argv[1]), sys.argv[2]
    row = next(r for r in fixture('cuts')['rows'] if r['id'] == ident)
    desc = row['store']
    h = HISTORIES[desc['base']]
    rows, _ = store_data(desc)
    last = rows[-1]['body']['seq']
    recovery_cut = rows[-1]['body']['type'] == 'RECOVERY'
    target = last - 1 if recovery_cut else last
    store, clock, payloads = fresh(root, h)
    original = store._append
    def append(fields, content=None, owner=None):
        if ident in ('K23', 'K24') and fields['type'] == 'TERMINAL' and store.seq == last:
            store._stop(rows[-1]['body']['reason'])
            raise Refused(rows[-1]['body']['reason'])
        if ident == 'K09' and fields['type'] == 'STOP':
            fields = dict(fields, reason='ALLOCATION_MODEL', detail='ALLOCATION_MODEL', evidence_ref=None)
        if store.seq > target:
            if recovery_cut:
                store.release()
                recover(str(root))
            pause()
        result = original(fields, content, owner)
        if store.seq == target + 1 and not desc['extra_files']:
            if recovery_cut:
                store.release()
                recover(str(root))
            pause()
        return result
    store._append = append
    try:
        for step in steps_for(h):
            expect = step['expect']
            try:
                call(store, clock, step, payloads)
            except Refused as error:
                wanted = expect.get('refused', expect.get('payload_write_fails'))
                if error.code != wanted:
                    raise
        raise AssertionError('recorded steps ended before cut')
    finally:
        store.release()


if __name__ == '__main__':
    main()
