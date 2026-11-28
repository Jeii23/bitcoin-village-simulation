"""Scoped offline enforcement for all simulator verification."""
import os
import sys

EVIDENCE = '/home/jeii/feina/bvs-paper01-evidence'
BANK = EVIDENCE + '/stage-minus1a/r4-dev-bank'
RESTRICTED = BANK + '/restricted'
DENIED = []
ACTIVE = True


def _inside(path, root):
    return path == root or path.startswith(root + '/')


def _absolute(path):
    if isinstance(path, int):
        try:
            path = os.readlink(f'/proc/self/fd/{path}')
        except OSError:
            return ''
    return os.path.realpath(os.fsdecode(path)) if isinstance(path, (str, bytes)) else ''


def _audit(event, args):
    if not ACTIVE:
        return
    reason = None
    if event.startswith(('subprocess.', 'socket.')) or event in {
            'os.system', 'os.exec', 'os.posix_spawn', 'os.fork', 'os.forkpty', 'os.spawn'}:
        reason = 'offline_execution'
    elif event == 'open':
        path, _, flags = args
        absolute = _absolute(path)
        write_flags = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
        if _inside(absolute, RESTRICTED):
            reason = 'restricted_open'
        elif _inside(absolute, EVIDENCE) and flags & write_flags:
            reason = 'evidence_write'
    elif event in {'os.remove', 'os.rename', 'os.rmdir', 'os.mkdir', 'os.chmod', 'os.chown',
                   'os.link', 'os.symlink', 'os.utime', 'os.truncate', 'os.setxattr', 'os.removexattr'}:
        if any(_inside(_absolute(path), EVIDENCE) for path in args[:2] if isinstance(path, (str, bytes))):
            reason = 'evidence_mutation'
    if reason:
        DENIED.append((event, reason))
        raise PermissionError(reason)


sys.addaudithook(_audit)
