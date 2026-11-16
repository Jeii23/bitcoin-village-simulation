"""Child used only by SIGKILL tests; all persistence goes to its supplied /tmp store."""
import os
import sys
from pathlib import Path
from tests_durable.test_store import fresh, RecordingFS


def pause():
    print('CUT', flush=True)
    sys.stdin.readline()
    raise AssertionError('kill cut resumed')


def main():
    root, cut = Path(sys.argv[1]), sys.argv[2]
    fs = RecordingFS()
    if cut == 'open_prefix':
        def hook(operation, name):
            if operation == 'fsync' and name == '/journal':
                pause()
        fs.hook = hook
    store, clock = fresh(root, fs)
    try:
        if cut in ('intent', 'payload', 'frame', 'outcome'):
            attempt = store.begin_read('preparation', None, 'decodepsbt', '1'*64)
            if cut == 'intent':
                pause()
            def hook(operation, name):
                if cut == 'payload' and operation == 'fsync' and name == '/private':
                    pause()
                if cut == 'frame' and operation == 'write' and name.endswith('dispatch.log'):
                    fd = store.fds['dispatch.log']
                    os.write(fd, b'P9J1\x00')
                    pause()
            fs.hook = hook
            store.complete(attempt, 'OK', b'answer')
            pause()
        if cut == 'signing':
            store.seal('preparation_psbt', 'preparation', {'normalized_psbt_sha256': 'a'*64})
            parent = store.begin_signing('preparation', 'a'*64)
            call = store.begin_signing_call(parent, 1, 'walletprocesspsbt', 'a'*64)
            store.complete(call, 'OK', b'signed', 'b'*64)
            pause()
        if cut in ('manifest', 'manifest_frame', 'write', 'close_frame', 'closed'):
            def hook(operation, name):
                if cut == 'manifest' and operation == 'fsync' and name == '':
                    pause()
                if operation == 'write' and ((cut == 'manifest_frame' and name.endswith('dispatch.log')) or (cut == 'close_frame' and name.endswith('failure.reserve'))):
                    fd = store.fds['dispatch.log' if cut == 'manifest_frame' else 'failure.reserve']
                    os.write(fd, b'P9J1\x00')
                    pause()
                if cut == 'write' and operation == 'fsync' and name.endswith('dispatch.log'):
                    # The bytes exist and this test's filesystem accepts fsync.
                    os.fsync(store.fds['dispatch.log'])
                    pause()
            fs.hook = hook
            store.close()
            pause()
    finally:
        store.release()
