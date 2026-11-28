"""Install the R7 offline guard before loading any study code."""
import os
import sys
from threading import local

EVIDENCE = '/home/jeii/feina/bvs-paper01-evidence'
BANK = EVIDENCE + '/stage-minus1a/r4-dev-bank'
RESTRICTED = BANK + '/restricted'
ACTIVE = True
DENIED = []

PROCESS_EVENTS = frozenset(('subprocess.Popen', 'os.system', 'os.posix_spawn',
                            'os.posix_spawnp', 'os.fork', 'os.forkpty'))
READ_EVENTS = frozenset(('os.listdir','os.scandir','os.stat','os.lstat','os.walk'))
MUTATION_EVENTS = frozenset(('os.remove','os.unlink','os.rename','os.replace','os.link',
    'os.symlink','os.mkdir','os.rmdir','os.chmod','os.utime','os.truncate'))
WRITE_FLAGS = (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
               | getattr(os, 'O_TMPFILE', 0) & ~os.O_DIRECTORY)
_resolving = local()


def _inside(path, root):
    return path == root or path.startswith(root + '/')


def _absolute(path, dir_fd=None):
    if type(path) is int:
        try:
            return os.readlink(f'/proc/self/fd/{path}')
        except OSError:
            return ''
    if path is None:
        path = '.'
    path = os.fsdecode(path)
    if dir_fd not in (None, -1) and not os.path.isabs(path):
        path = os.path.join(_absolute(dir_fd), path)
    return os.path.abspath(path)


def _deny(event, reason):
    DENIED.append((event,reason))
    raise PermissionError(reason)


def _check_path(event, path, *, write=False, dir_fd=None):
    absolute = _absolute(path,dir_fd)
    boundary = EVIDENCE if write else RESTRICTED
    if not _inside(absolute,boundary) and not getattr(_resolving,'active',False):
        _resolving.active = True
        try:
            absolute = os.path.realpath(absolute)
        finally:
            _resolving.active = False
    if _inside(absolute,boundary):
        _deny(event,'evidence_mutation' if write else 'restricted_evidence')


def _audit(event,args):
    if not ACTIVE:
        return
    if event in PROCESS_EVENTS or event.startswith(('os.exec','socket.')):
        _deny(event,'offline_execution')
    if event == 'open':
        path, _, flags = args
        _check_path(event,path,write=bool(flags & WRITE_FLAGS))
    elif event in READ_EVENTS:
        _check_path(event,args[0] if args else None)
    elif event in MUTATION_EVENTS:
        if event in ('os.rename','os.replace','os.link'):
            _check_path(event,args[0],write=True,dir_fd=args[2])
            _check_path(event,args[1],write=True,dir_fd=args[3])
        elif event == 'os.symlink':
            _check_path(event,args[0],write=True,dir_fd=args[2])
            _check_path(event,args[1],write=True,dir_fd=args[2])
        else:
            fd_index = {'os.remove':1,'os.unlink':1,'os.rmdir':1,'os.mkdir':2,
                        'os.chmod':2,'os.utime':3}.get(event)
            fd = args[fd_index] if fd_index is not None else None
            _check_path(event,args[0],write=True,dir_fd=fd)


sys.addaudithook(_audit)

# CPython does not emit stat audit events or expose os.open's dir_fd to hooks.
# Check those calls at the Python boundary as well.
_os_stat, _os_lstat, _os_open = os.stat, os.lstat, os.open


def _stat(path, *, dir_fd=None, follow_symlinks=True):
    if ACTIVE:
        _check_path('os.stat',path,dir_fd=dir_fd)
    return _os_stat(path,dir_fd=dir_fd,follow_symlinks=follow_symlinks)


def _lstat(path, *, dir_fd=None):
    if ACTIVE:
        _check_path('os.lstat',path,dir_fd=dir_fd)
    return _os_lstat(path,dir_fd=dir_fd)


def _open(path, flags, mode=0o777, *, dir_fd=None):
    if ACTIVE and dir_fd is not None:
        _check_path('open',path,dir_fd=dir_fd,write=bool(flags & WRITE_FLAGS))
    return _os_open(path,flags,mode,dir_fd=dir_fd)


os.stat, os.lstat, os.open = _stat, _lstat, _open
