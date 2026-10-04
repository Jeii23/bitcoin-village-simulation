"""Launch the authoritative commands with an owned, empty cache directory.

The launcher's -X prefix is below /dev/null, a non-directory: no cache file
can exist there. With -B this also forbids writes. Before importing instrument
code the child receives a fresh TemporaryDirectory prefix for every module,
including the standard library. The launcher imports only the standard library.
"""
import os
from pathlib import Path
import subprocess
import sys
import sysconfig
import tempfile

FLAGS=('-s','-S','-B','-P')
ENV={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONHASHSEED':'0','PYTHONDONTWRITEBYTECODE':'1','PYTHONNOUSERSITE':'1'}


def main():
    expected={'no_site':1,'no_user_site':1,'safe_path':1,'dont_write_bytecode':1,'hash_randomization':0}
    if any(getattr(sys.flags,k)!=v for k,v in expected.items()) or dict(os.environ)!=ENV:
        raise RuntimeError('launcher startup controls/environment mismatch')
    if sys.pycache_prefix!='/dev/null/paper01-bootstrap' or sys._xoptions.get('pycache_prefix')!=sys.pycache_prefix or not Path('/dev/null').is_char_device():
        raise RuntimeError('launcher requires non-directory cache root below /dev/null')
    if any((getattr(m,'__file__',None) or '').endswith(('.pyc','.pyo')) for m in sys.modules.values()):
        raise RuntimeError('launcher loaded bytecode module')
    root=Path(__file__).resolve().parent
    stdlib=Path(sysconfig.get_path('stdlib')).resolve()
    code='import sys;sys.path[:]=%r;from paper01_static.commands import main;raise SystemExit(main())'%[str(stdlib),str(stdlib/'lib-dynload'),str(root)]
    with tempfile.TemporaryDirectory() as cache:
        result=subprocess.run([sys.executable,*FLAGS,'-X','pycache_prefix='+cache,'-c',code,*sys.argv[1:]],env=ENV)
        if any(Path(cache).iterdir()):raise RuntimeError('command populated cache directory')
        return result.returncode


if __name__=='__main__':raise SystemExit(main())
