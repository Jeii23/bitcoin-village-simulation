"""Linux process, listener, lock, and filesystem measurements."""
import hashlib
import os
from pathlib import Path
import re
import stat

from paper01_durable.common import ATTESTATION_TAG, digest, enc
from paper01_durable.derive import ATT_FIELDS

from .http_transport import LiveRefusal

EXPECTED_EXE_SHA256 = '30d4fa871a5447be1f57f195c3fd021c6fa44f920693aa4650e61769326edca8'
GENESIS_HASH = '0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206'
ENDPOINT = '127.0.0.1:19443'
STARTUP_LIMIT_NS = 120_000_000_000


def file_sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_binary(path):
    path = Path(path)
    try:
        if stat.S_ISREG(path.lstat().st_mode) and os.access(path, os.X_OK):
            resolved = path.resolve(strict=True)
            hashed = file_sha256(resolved)
            if hashed == EXPECTED_EXE_SHA256:
                return resolved, hashed
    except OSError:
        pass
    raise LiveRefusal('BINARY_HASH')


def detect_fs_model(path):
    path = Path(path).resolve()
    match = Path('/')
    filesystem = None
    for line in Path('/proc/mounts').read_text().splitlines():
        _, mount, fs, *_ = line.split()
        mount = Path(re.sub(r'\\([0-7]{3})', lambda m: chr(int(m[1], 8)), mount))
        if path.is_relative_to(mount) and mount.is_relative_to(match):
            match, filesystem = mount, fs
    if filesystem in ('ext4', 'xfs', 'tmpfs'):
        return filesystem
    raise LiveRefusal('FS_MODEL')


def _listeners(proc):
    for table in ('tcp', 'tcp6'):
        for row in (proc / 'net' / table).read_text().splitlines()[1:]:
            fields = row.split()
            if fields[3] == '0A':
                yield table, fields[1].upper(), int(fields[7]), int(fields[9])


def port_has_listener(port=19443):
    try:
        return any(int(addr.rsplit(':', 1)[1], 16) == port
                   for _, addr, _, _ in _listeners(Path('/proc/self')))
    except OSError:
        raise LiveRefusal('SOCKET_BOUNDARY') from None


def _stat_fields(proc):
    raw = (proc / 'stat').read_text()
    return raw[raw.rfind(')') + 1:].split()


def verify_live_process(pid, datadir, expected_exe_sha256, expected_start_ticks=None):
    proc = Path('/proc') / str(pid)
    exe = proc / 'exe'
    try:
        fields = _stat_fields(proc)
        ticks = int(fields[19])
        pid_ns = (proc / 'ns/pid').stat().st_ino
        net_ns = (proc / 'ns/net').stat().st_ino
    except OSError:
        raise LiveRefusal('PROCESS_GONE') from None
    if expected_start_ticks is not None and ticks != expected_start_ticks:
        raise LiveRefusal('PID_REUSE')
    try:
        exe.resolve(strict=True)
        actual_hash = file_sha256(exe)
    except OSError:
        raise LiveRefusal('EXE_MISMATCH') from None
    if actual_hash != expected_exe_sha256:
        raise LiveRefusal('EXE_MISMATCH')

    try:
        lock = (Path(datadir) / 'regtest' / '.lock').lstat()
    except OSError:
        raise LiveRefusal('LOCK_MISMATCH') from None
    if not stat.S_ISREG(lock.st_mode) or lock.st_ino <= 0:
        raise LiveRefusal('LOCK_MISMATCH')
    sockets = set()
    owns_lock = False
    try:
        for fd in (proc / 'fd').iterdir():
            try:
                target = os.readlink(fd)
                if target.startswith('socket:['):
                    sockets.add(int(target[8:-1]))
                else:
                    info = fd.stat()
                    if (info.st_dev, info.st_ino) == (lock.st_dev, lock.st_ino):
                        fdinfo = (proc / 'fdinfo' / fd.name).read_text()
                        owns_lock |= any(line.split()[2:6] == ['POSIX', 'ADVISORY', 'WRITE', str(pid)]
                                         for line in fdinfo.splitlines() if line.startswith('lock:'))
            except FileNotFoundError:
                continue
        target = ('tcp', '0100007F:4BF3')
        listeners = [(table, addr, uid, ino) for table, addr, uid, ino in _listeners(proc)
                     if ino in sockets or (table, addr) == target]
        rss = next((int(row.split()[1]) * 1024 for row in (proc / 'status').read_text().splitlines()
                    if row.startswith('VmRSS:')), 0)
        cpu = int(fields[11]) + int(fields[12])
        if int(_stat_fields(proc)[19]) != ticks:
            raise LiveRefusal('PID_REUSE')
    except OSError:
        raise LiveRefusal('PROCESS_GONE') from None
    if not owns_lock:
        raise LiveRefusal('LOCK_MISMATCH')
    if (len(listeners) != 1 or listeners[0][:2] != target
            or listeners[0][2] != os.getuid() or listeners[0][3] not in sockets):
        raise LiveRefusal('SOCKET_BOUNDARY')
    return dict(pid=pid, executable_sha256=actual_hash, pid_start_ticks=ticks,
                pid_ns_inode=pid_ns, net_ns_inode=net_ns, endpoint=ENDPOINT,
                socket_owner_uid=listeners[0][2], datadir_lock_inode=lock.st_ino,
                rss_bytes=rss, cpu_ticks=cpu)


def build_attestation_bytes(identity_dict, context, generation, effective_settings, startup_ns):
    if type(startup_ns) is not int or not 0 <= startup_ns <= STARTUP_LIMIT_NS:
        raise LiveRefusal('STARTUP_TIMEOUT')
    obj = dict(identity_dict, context=context, generation=generation, endpoint=ENDPOINT,
               settings_sha256=digest(enc(ATTESTATION_TAG, effective_settings)),
               startup_ns=startup_ns, client_count=1)
    return enc(ATTESTATION_TAG, {field: obj[field] for field in ATT_FIELDS})
