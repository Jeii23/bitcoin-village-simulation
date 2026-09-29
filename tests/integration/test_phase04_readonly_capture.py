"""Disposable Docker proof of the Phase 4 observer's real mount and RPC boundary."""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import os
import stat
import subprocess
import uuid
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/phase04_readonly_capture.py"
SPEC = importlib.util.spec_from_file_location("phase04_readonly_capture_integration", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
capture = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(capture)
IMAGE = "bitcoin-village-gateway:phase04-amd64"
IMAGE_DIGEST = "sha256:ecd0ce864c5302eec166c5960ef8162e245943a86982b54f30c4be437e049c1d"


def docker(*args: str, input_bytes: bytes | None = None, check: bool = True) -> subprocess.CompletedProcess[bytes]:
    result = subprocess.run(("docker", *args), input=input_bytes,
                            capture_output=True, timeout=180, check=False)
    if check and result.returncode:
        raise AssertionError(f"disposable Docker operation failed: {args[0]}")
    return result


def write_private(path: Path, raw: bytes, mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    path.write_bytes(raw)
    path.chmod(mode)


def fixture_data() -> dict[str, object]:
    scenario = "closed_supply_150m_v1"
    actor_names = ["p4w_" + format(index, "032x") for index in range(15)]
    technical = capture._wallet_name(scenario, "technical_mining_v1")
    government = capture._wallet_name(scenario, "government_treasury_v1")
    outputs = []
    addresses = []
    for index in range(61):
        amount = (14_000_000 if index == 0 else
                  18_000_000 if index == 60 else 2_000_000)
        txid = format(index + 1, "064x")
        address = f"bcrt1qsynthetic{index:02d}"
        script = "0014" + format(index + 1, "040x")
        outputs.append({"txid": txid, "vout": 0, "value_sats": amount,
                        "script_pub_key": script,
                        "classification": ("government_economic_v1" if index == 0
                                           else "direct_actor_economic_v1")})
        if index:
            addresses.append({"actor_ordinal": (index - 1) // 4,
                              "wallet_ordinal": 0, "logical_slot": index - 1,
                              "address": address, "txid": txid, "vout": 0,
                              "value_sats": amount, "script": script})
    manifest = {
        "schema_version": "bootstrap-manifest-content-v1", "scenario_id": scenario,
        "best_block_hash": "b" * 64,
        "technical_mining_destination": {"address": "bcrt1qtechnical"},
        "technical_change_destination": {"address": "bcrt1qchange"},
        "government_destination": {"address": "bcrt1qsynthetic00"},
        "utxos": outputs, "supply": {"total_economic_supply_sats": 150_000_000,
                                      "government_economic_sats": 14_000_000,
                                      "actor_economic_sats": 136_000_000,
                                      "temporary_test_economic_sats": 0},
    }
    manifest_hash = "sha256:" + hashlib.sha256(capture.canonical(manifest)).hexdigest()
    phase3 = {"schema_version": "bootstrap-manifest-envelope-v1",
              "manifest": manifest, "manifest_hash": manifest_hash}
    adoption = {"schema_version": "actor-wallet-adoption-manifest-v1",
                "phase3_manifest_hash": manifest_hash,
                "gateway_image_digest": IMAGE_DIGEST,
                "source_tree_oid": "a" * 40, "scenario_id": scenario}
    phase4 = {"schema_version": "actor-wallet-adoption-manifest-envelope-v1",
              "manifest": adoption,
              "manifest_hash": "sha256:" + hashlib.sha256(capture.canonical(adoption)).hexdigest()}
    return {"phase3": phase3, "phase4": phase4, "addresses": addresses,
            "actor_names": actor_names, "technical": technical,
            "government": government, "rpc_user": "synthetic_user",
            "rpc_password": "synthetic_password", "host_uid": os.geteuid(),
            "host_gid": os.getegid()}


WRITER = r'''
import json,os,signal,sqlite3,sys,time
from pathlib import Path
from bitcoin_village.bitcoin_gateway.wallet_repository import ActorWalletRepository
data=json.loads(Path('/fixture/config.json').read_text())
root=Path('/var/lib/bitcoin-gateway')
phase4=root/'phase-04'
phase4.mkdir(mode=0o700,exist_ok=True)
for path,value in ((root/'bootstrap-manifest.json',data['phase3']),
                   (phase4/'actor-wallet-adoption-manifest-v1.json',data['phase4'])):
    path.write_bytes(json.dumps(value,sort_keys=True,separators=(',',':')).encode()+b'\n')
(root/'bootstrap-journal.json').write_bytes(b'["synthetic-sealed"]\n')
db=phase4/'actor-wallets-v1.sqlite3'
conn=sqlite3.connect(db,isolation_level=None)
conn.execute('PRAGMA journal_mode=WAL')
conn.execute('PRAGMA wal_autocheckpoint=0')
ActorWalletRepository._create_schema(conn)
columns=[row[1] for row in conn.execute('PRAGMA table_info(actor_wallet_meta)')]
values={name:'identity' for name in columns}
values.update(singleton=1,schema_version='actor-wallet-repository-v1',
              scenario_id=data['phase3']['manifest']['scenario_id'],
              phase3_manifest_hash=data['phase3']['manifest_hash'],
              gateway_image_digest=data['phase4']['manifest']['gateway_image_digest'],
              source_tree_oid=data['phase4']['manifest']['source_tree_oid'],
              adoption_state='ADOPTED',next_repository_sequence=1,
              terminal_fingerprint='rt_sha256:'+'a'*64)
conn.execute('INSERT INTO actor_wallet_meta VALUES ('+','.join('?' for _ in columns)+')',
             [values[name] for name in columns])
for ordinal,name in enumerate(data['actor_names']):
    conn.execute('INSERT INTO actor_principals VALUES (?,?,?,?)',
                 (ordinal,'synthetic_actor_'+str(ordinal),'synthetic_fingerprint_'+str(ordinal),'ADOPTED'))
    conn.execute('INSERT INTO actor_wallets VALUES (?,?,?,?,?,?)',
                 (ordinal,0,'synthetic_handle_'+str(ordinal),name,'ACTIVE','synthetic_descriptor_fp'))
for item in data['addresses']:
    index=item['logical_slot']
    conn.execute('INSERT INTO actor_addresses VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                 (item['actor_ordinal'],0,'bootstrap','bootstrap',index,
                  'address_handle_'+str(index),item['address'],item['script'],
                  'wpkh(synthetic_xpub_'+str(index)+')',0,0,None,None,None))
    conn.execute('INSERT INTO actor_bootstrap_outpoints VALUES (?,?,?,?,?,?,?,?)',
                 (item['actor_ordinal'],0,'address_handle_'+str(index),item['txid'],0,
                  item['value_sats'],item['script'],index))
for path in (root,phase4,db,Path(str(db)+'-wal'),Path(str(db)+'-shm'),
             root/'bootstrap-manifest.json',root/'bootstrap-journal.json',
             phase4/'actor-wallet-adoption-manifest-v1.json'):
    os.chown(path,data['host_uid'],data['host_gid'])
    os.chmod(path,0o700 if path.is_dir() else 0o600)
print('fixture-ready',flush=True)
def close_cleanly(*_):
    conn.close()
    sys.exit(0)
signal.signal(signal.SIGTERM,close_cleanly)
while True: time.sleep(30)
'''


MOCK_CORE = r'''
import base64,json
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
data=json.loads(Path('/fixture/config.json').read_text())
outputs={row['txid']:row for row in data['phase3']['manifest']['utxos']}
names=data['actor_names']+[data['technical'],data['government']]
auth='Basic '+base64.b64encode((data['rpc_user']+':'+data['rpc_password']).encode()).decode()
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_POST(self):
        size=int(self.headers.get('Content-Length','0'))
        request=json.loads(self.rfile.read(size))
        method=request['method']; params=request.get('params',[])
        with open('/rpc-log/methods','a') as output: output.write(method+'\n')
        if self.headers.get('Authorization') != auth:
            self.send_error(403); return
        wallet=self.path.removeprefix('/wallet/') if self.path.startswith('/wallet/') else None
        if method=='getblockchaininfo': value={'chain':'regtest','blocks':102,'bestblockhash':'b'*64}
        elif method=='getmempoolinfo': value={'size':0}
        elif method=='listwallets': value=names
        elif method=='listwalletdir': value={'wallets':[{'name':name} for name in names]}
        elif method=='getwalletinfo': value={'walletname':wallet,'descriptors':True,'private_keys_enabled':True,
                                             'unlocked_until':0,'format':'sqlite','txcount':1}
        elif method=='listdescriptors': value={'wallet_name':wallet,'descriptors':[{'desc':'wpkh(synthetic_xpub)'}]}
        elif method=='getbalances': value={'mine':{'trusted':1.0}}
        elif method=='listunspent':
            owned=[]
            if wallet==data['government']:
                owned=[data['phase3']['manifest']['utxos'][0]]
            elif wallet in data['actor_names']:
                ordinal=data['actor_names'].index(wallet)
                owned=[outputs[item['txid']] for item in data['addresses']
                       if item['actor_ordinal']==ordinal]
            value=[{'txid':row['txid'],'vout':row['vout'],
                    'amount':row['value_sats']/100000000,
                    'scriptPubKey':row['script_pub_key']} for row in owned]
        elif method=='listlockunspent': value=[]
        elif method=='listtransactions': value=[]
        elif method=='getaddressinfo': value={'address':params[0],'ismine':True,'desc':'wpkh(synthetic_xpub)'}
        elif method=='gettxout':
            row=outputs.get(params[0]); value=None if row is None else {
                'value':row['value_sats']/100000000,'confirmations':1,
                'scriptPubKey':{'hex':row['script_pub_key']}}
        else: value=None
        raw=json.dumps({'jsonrpc':'2.0','id':request['id'],'result':value,'error':None},
                       separators=(',',':')).encode()
        self.send_response(200); self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)
HTTPServer(('0.0.0.0',18443),Handler).serve_forever()
'''


def volume_hashes(volume: str) -> dict[str, str]:
    code = ("import hashlib,json; from pathlib import Path; "
            "r=Path('/var/lib/bitcoin-gateway'); "
            "names=['bootstrap-manifest.json','bootstrap-journal.json',"
            "'phase-04/actor-wallet-adoption-manifest-v1.json',"
            "'phase-04/actor-wallets-v1.sqlite3',"
            "'phase-04/actor-wallets-v1.sqlite3-wal',"
            "'phase-04/actor-wallets-v1.sqlite3-shm']; "
            "print(json.dumps({n:hashlib.sha256((r/n).read_bytes()).hexdigest() "
            "for n in names if (r/n).exists()},"
            "sort_keys=True))")
    raw = docker("run", "--rm", "--read-only", "--network", "none",
                 "--user", f"{os.geteuid()}:{os.getegid()}",
                 "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                 "--mount", f"type=volume,src={volume},dst=/var/lib/bitcoin-gateway,readonly",
                 "--entrypoint", "python", IMAGE, "-c", code).stdout
    return json.loads(raw)


def committed_fixture_row_is_wal_only(volume: str) -> bool:
    code = ("from pathlib import Path; "
            "p=Path('/var/lib/bitcoin-gateway/phase-04/actor-wallets-v1.sqlite3'); "
            "marker=b'wpkh(synthetic_xpub_0)'; "
            "print(marker in Path(str(p)+'-wal').read_bytes() and marker not in p.read_bytes())")
    result = docker("run", "--rm", "--read-only", "--network", "none",
                    "--user", f"{os.geteuid()}:{os.getegid()}",
                    "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                    "--mount", f"type=volume,src={volume},dst=/var/lib/bitcoin-gateway,readonly",
                    "--entrypoint", "python", IMAGE, "-c", code)
    return result.stdout == b"True\n"


@pytest.fixture
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    project = "bvs-p4-test-capture-" + uuid.uuid4().hex[:8]
    volume, network = project + "_bitcoin_gateway_state", project + "_bitcoin_rpc"
    host = tmp_path / "host"
    output_dir = tmp_path / "captures"
    output_dir.mkdir(mode=0o700)
    log_dir = tmp_path / "rpc-log"
    log_dir.mkdir(mode=0o700)
    config = fixture_data()
    config_path = tmp_path / "config.json"
    config_path.write_bytes(capture.canonical(config))
    writer_path, mock_path = tmp_path / "writer.py", tmp_path / "mock_core.py"
    writer_path.write_text(WRITER)
    mock_path.write_text(MOCK_CORE)
    for path in (writer_path, mock_path, config_path):
        path.chmod(0o644)
    build = host / ".tools/phase-04/state/build.json"
    write_private(build, capture.canonical({"gateway_image_digest": IMAGE_DIGEST}))
    archive = host / ".tools/phase-04/build-output/gateway-a.oci.tar"
    archive.parent.mkdir(parents=True, mode=0o700)
    archive.symlink_to(ROOT / ".tools/phase-04/build-output/gateway-a.oci.tar")
    private = host / ".tools/phase-04/private"
    private.mkdir(mode=0o700)
    project_dir = private / project
    project_dir.mkdir(mode=0o700)
    write_private(project_dir / "actor-capability-bundle-v1.json", capture.canonical({
        "schema_version": "actor-capability-bundle-v1",
        "actors": [{"capability_token": "synthetic-token-" + str(i)} for i in range(15)],
    }))
    credential_lines = (
        ("BITCOIN_CORE_RPC_USER", config["rpc_user"]),
        ("BITCOIN_CORE_RPC_PASSWORD", config["rpc_password"]),
    )
    write_private(host / "secrets/bitcoin-gateway.env",
                  ("".join(f"{key}={value}\n" for key, value in credential_lines)).encode())
    monkeypatch.setattr(capture, "ROOT", host)
    docker("volume", "create", "--label", f"com.docker.compose.project={project}",
           "--label", "com.docker.compose.volume=bitcoin_gateway_state", volume)
    docker("network", "create", "--internal", "--label",
           f"com.docker.compose.project={project}", "--label",
           "com.docker.compose.network=bitcoin_rpc", network)
    writer_name, server_name = project + "-writer", project + "-core"
    try:
        docker("run", "--detach", "--name", writer_name, "--user", "0:0",
               "--network", "none", "--mount",
               f"type=volume,src={volume},dst=/var/lib/bitcoin-gateway",
               "--mount", f"type=bind,src={config_path},dst=/fixture/config.json,readonly",
               "--mount", f"type=bind,src={writer_path},dst=/fixture/writer.py,readonly",
               "--entrypoint", "python", IMAGE, "/fixture/writer.py")
        for _ in range(30):
            if "fixture-ready" in docker("logs", writer_name).stdout.decode():
                break
            import time
            time.sleep(0.1)
        else:
            write_private(tmp_path / "writer-diagnostic.log",
                          docker("logs", writer_name).stdout
                          + docker("logs", writer_name).stderr)
            raise AssertionError("disposable WAL fixture did not start")
        docker("run", "--detach", "--name", server_name, "--read-only",
               "--user", f"{os.geteuid()}:{os.getegid()}",
               "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
               "--network", network, "--network-alias", "bitcoin-core",
               "--mount", f"type=bind,src={config_path},dst=/fixture/config.json,readonly",
               "--mount", f"type=bind,src={mock_path},dst=/fixture/mock_core.py,readonly",
               "--mount", f"type=bind,src={log_dir},dst=/rpc-log",
               "--entrypoint", "python", IMAGE, "/fixture/mock_core.py")
        yield project, volume, output_dir, log_dir
    finally:
        docker("rm", "--force", server_name, check=False)
        docker("rm", "--force", writer_name, check=False)
        docker("network", "rm", network, check=False)
        docker("volume", "rm", volume, check=False)


def test_live_disposable_capture_is_identical_private_and_non_mutating(isolated, monkeypatch, capsys):
    project, volume, output_dir, log_dir = isolated
    original_docker = capture._docker
    run_arguments = []
    def recording_docker(arguments, *, input_bytes=None, timeout=600):
        if arguments[0] == "run":
            run_arguments.append(arguments)
        return original_docker(arguments, input_bytes=input_bytes, timeout=timeout)
    monkeypatch.setattr(capture, "_docker", recording_docker)
    before = volume_hashes(volume)
    assert committed_fixture_row_is_wal_only(volume)
    first, second = output_dir / "first.json", output_dir / "second.json"
    capture.host_capture(project, first)
    after = volume_hashes(volume)
    assert before == after  # Independent test-side authoritative byte check.
    capture.host_capture(project, second)
    assert first.read_bytes() == second.read_bytes()
    assert stat.S_IMODE(first.stat().st_mode) == 0o600
    assert stat.S_IMODE(output_dir.stat().st_mode) == 0o700
    record = json.loads(first.read_bytes())
    assert record["phase4"]["tables"]["actor_addresses"]["rows"] == 60
    assert record["phase4"]["tables"]["actor_bootstrap_outpoints"]["rows"] == 60
    assert record["core"]["economic_sats"] == 150_000_000
    assert "synthetic_xpub" not in first.read_text()
    assert "synthetic_password" not in first.read_text()
    assert "synthetic-token" not in first.read_text()
    for forbidden in ("first.json", "second.json", "timestamp", "mtime",
                      "container_id", "hostname", "synthetic_actor", "logical_slot"):
        assert forbidden not in first.read_text()
    assert run_arguments
    assert all("--read-only" in args and "--cap-drop=ALL" in args
               and "--security-opt=no-new-privileges" in args
               and any("dst=/var/lib/bitcoin-gateway,readonly" in word for word in args)
               and any("dst=/run/secrets/bitcoin-gateway.env,readonly" in word
                       for word in args)
               and not any("phase-04-private" in word for word in args)
               for args in run_arguments)
    methods = log_dir.joinpath("methods").read_text().splitlines()
    assert methods and set(methods) <= capture.RPC_ALLOWLIST
    assert not set(methods) & {"lockunspent", "createwallet", "sendrawtransaction"}
    # Only this test-side writer changes the protected row; the later capture
    # itself must leave the independently hashed fixture unchanged again.
    change = ("import sqlite3; "
              "p='/var/lib/bitcoin-gateway/phase-04/actor-wallets-v1.sqlite3'; "
              "c=sqlite3.connect(p); "
              "c.execute(\"UPDATE actor_addresses SET public_descriptor='changed-test-descriptor' "
              "WHERE address_index=0\"); c.commit(); c.close()")
    docker("run", "--rm", "--network", "none",
           "--user", f"{os.geteuid()}:{os.getegid()}",
           "--mount", f"type=volume,src={volume},dst=/var/lib/bitcoin-gateway",
           "--entrypoint", "python", IMAGE, "-c", change)
    changed_before = volume_hashes(volume)
    third = output_dir / "changed.json"
    capture.host_capture(project, third)
    assert first.read_bytes() != third.read_bytes()
    assert changed_before == volume_hashes(volume)
    captured = capsys.readouterr()
    assert captured.out == captured.err == ""


def test_clean_checkpointed_disposable_capture_is_repeatable_and_readonly(isolated):
    project, volume, output_dir, _ = isolated
    docker("stop", project + "-writer")
    before = volume_hashes(volume)
    assert "phase-04/actor-wallets-v1.sqlite3" in before
    assert "phase-04/actor-wallets-v1.sqlite3-wal" not in before
    assert "phase-04/actor-wallets-v1.sqlite3-shm" not in before
    first, second = output_dir / "main-only-first.json", output_dir / "main-only-second.json"
    capture.host_capture(project, first)
    assert volume_hashes(volume) == before
    capture.host_capture(project, second)
    assert volume_hashes(volume) == before
    assert first.read_bytes() == second.read_bytes()
    record = json.loads(first.read_bytes())
    assert set(record["phase4"]["tables"]) == set(capture.TABLES)
    assert {name: value["rows"] for name, value in record["phase4"]["tables"].items()} == {
        "actor_wallet_meta": 1, "actor_principals": 15, "actor_wallets": 15,
        "actor_addresses": 60, "actor_bootstrap_outpoints": 60,
        "utxo_reservations": 0, "reserved_outpoints": 0,
        "actor_wallet_operations": 0, "actor_wallet_audit": 0,
    }
    assert "_db_sha256" not in first.read_text()
    assert before["phase-04/actor-wallets-v1.sqlite3"] not in first.read_text()
    assert stat.S_IMODE(first.stat().st_mode) == 0o600
    assert stat.S_IMODE(output_dir.stat().st_mode) == 0o700


def test_readonly_volume_rejects_writes_and_missing_wal(isolated):
    project, volume, output_dir, _ = isolated
    code = ("import sqlite3; from pathlib import Path; "
            "p=Path('/var/lib/bitcoin-gateway/phase-04/actor-wallets-v1.sqlite3'); "
            "c=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True); "
            "c.execute('PRAGMA query_only=ON'); "
            "queries=['CREATE TABLE forbidden(x)',"
            "'INSERT INTO actor_wallet_audit VALUES (999,\"forbidden\",NULL,\"x\")',"
            "'UPDATE actor_wallet_meta SET adoption_state=\"ADOPTED\"',"
            "'DELETE FROM actor_wallet_meta']; "
            "exec('for q in queries:\\n try: c.execute(q)\\n except sqlite3.OperationalError: pass\\n else: raise AssertionError(\"write allowed\")'); "
            "files=[str(p)+'-wal',str(p)+'-shm',"
            "'/var/lib/bitcoin-gateway/bootstrap-manifest.json',"
            "'/var/lib/bitcoin-gateway/phase-04/actor-wallet-adoption-manifest-v1.json']; "
            "exec('for f in files:\\n try: open(f,\"r+b\").write(b\"x\")\\n except OSError: pass\\n else: raise AssertionError(\"file write allowed\")')")
    attempt = docker("run", "--rm", "--read-only", "--network", "none",
                     "--user", f"{os.geteuid()}:{os.getegid()}",
                     "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                     "--mount", f"type=volume,src={volume},dst=/var/lib/bitcoin-gateway,readonly",
                     "--entrypoint", "python", IMAGE, "-c", code, check=False)
    assert attempt.returncode == 0
    assert not attempt.stdout and not attempt.stderr
    before = volume_hashes(volume)
    capture.host_capture(project, output_dir / "valid.json")
    assert before == volume_hashes(volume)
    db = "/var/lib/bitcoin-gateway/phase-04/actor-wallets-v1.sqlite3"
    docker("run", "--rm", "--user", "0:0", "--network", "none",
           "--mount", f"type=volume,src={volume},dst=/var/lib/bitcoin-gateway",
           "--entrypoint", "python", IMAGE, "-c",
           f"from pathlib import Path; Path('{db}-wal').chmod(0)")
    with pytest.raises(capture.CaptureError):
        capture.host_capture(project, output_dir / "inaccessible.json")
    assert not (output_dir / "inaccessible.json").exists()
    docker("run", "--rm", "--user", "0:0", "--network", "none",
           "--mount", f"type=volume,src={volume},dst=/var/lib/bitcoin-gateway",
           "--entrypoint", "python", IMAGE, "-c",
           f"from pathlib import Path; Path('{db}-wal').chmod(0o600)")
    docker("run", "--rm", "--user", "0:0", "--network", "none",
           "--mount", f"type=volume,src={volume},dst=/var/lib/bitcoin-gateway",
           "--entrypoint", "python", IMAGE, "-c",
           f"from pathlib import Path; p=Path('{db}-wal'); p.write_bytes(p.read_bytes()[:-1])")
    with pytest.raises(capture.CaptureError):
        capture.host_capture(project, output_dir / "partial.json")
    assert not (output_dir / "partial.json").exists()
    docker("run", "--rm", "--user", "0:0", "--network", "none",
           "--mount", f"type=volume,src={volume},dst=/var/lib/bitcoin-gateway",
           "--entrypoint", "python", IMAGE, "-c",
           f"from pathlib import Path; Path('{db}-shm').unlink()")
    with pytest.raises(capture.CaptureError):
        capture.host_capture(project, output_dir / "incomplete.json")
    assert not (output_dir / "incomplete.json").exists()
    docker("run", "--rm", "--user", "0:0", "--network", "none",
           "--mount", f"type=volume,src={volume},dst=/var/lib/bitcoin-gateway",
           "--entrypoint", "python", IMAGE, "-c",
           f"from pathlib import Path; p=Path('{db}'); "
           "Path(str(p)+'-shm').write_bytes(bytes(32768)); Path(str(p)+'-shm').chmod(0o600); "
           "Path(str(p)+'-wal').unlink()")
    with pytest.raises(capture.CaptureError):
        capture.host_capture(project, output_dir / "missing-wal.json")
    assert not (output_dir / "missing-wal.json").exists()
