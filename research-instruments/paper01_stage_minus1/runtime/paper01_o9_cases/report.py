"""Coverage and atomic evidence publication."""
import base64
from collections import Counter
import ctypes
import errno
import json
import os
from pathlib import Path
import shutil
import tempfile

from paper01_durable.common import digest
from paper01_durable.derive import canon
from paper01_live.core_process import owned_path, private_file, sync_dir
from paper01_signing.boundary import check_report

from .fixtures import PROSPECTIVE_CELL_INVENTORY
from .harness import MAX_STORAGE, O9CaseRefusal, Session, milliseconds, require
from .suites import BOUNDARIES, Suite

TAG = 'paper01_o9_cases14_v1'
FRAME = TAG.encode() + b'\0'
AXES = ('d_vs_xd_parity', 'unconfirmed_shared_ancestry', 'consolidation_c10_vs_c1',
		'keyed_change_position_0_vs_1', 'quote_side_effects', 'transient_failures',
		'concurrent_identical_key_coalescing')


def code_inventory():
	return sorted([p.name, digest(p.read_bytes())] for p in Path(__file__).parent.glob('*.py'))


def assembly(core, suite, failure, hashes):
	observed = suite.records
	expected = set(PROSPECTIVE_CELL_INVENTORY)
	records = list(observed.values())
	missing, extra = sorted(expected - observed.keys()), sorted(observed.keys() - expected)
	counts = Counter(r['case_id'] for r in records)
	counts['C05'] = len(suite.parity)
	cells = lambda *cases: [r['cell_id'] for r in records if r['case_id'] in cases]
	parity = suite.parity
	confirmed = [p for p in parity if not p['unconfirmed']]
	ancestry = [p for p in parity if p['unconfirmed']]
	parity_cells = [p[k] for p in parity for k in ('automatic','exact')]
	clean = all(r['clean_shutdown'] and r['pre_auth_attested'] and r['stop_attested']
				and r['returncode'] == 0 for r in core.launches)
	frozen = bool(core.snapshots) and core.frozen_unchanged()
	broadcasts = sum(r['method'] == 'sendrawtransaction' and r['role'] != 'PREP' for r in core.trace)
	effects = bool(suite.effects) and all(r['equal'] and not r['getnewaddress_calls']
										  for r in suite.effects)
	positions = all(r['change_position'] == (r['sanitized_request']['options']['changePosition']
					if r['change_address'] else None) and
					r['change_address'] in (None, r['registered_change_address'])
					for c in parity_cells for r in [observed[c]])
	cache = all(observed[c]['invariant_passed'] for c in cells('C11','X6')) and (
		len(suite.key_checks) == 20 and all(r['passed'] for r in suite.key_checks))
	labels = suite.label_checks
	settings_distinct = len(labels) == 2 and all(labels[0][k] != labels[1][k]
												for k in ('selection_keys','inputs'))
	axes = (
		dict(cells=parity_cells, pairs=parity),
		dict(cells=cells('C10'), topologies=suite.ancestors),
		dict(cells=cells('C01','C02','C03','C04','C06','C07','C08','C10','C11','C12','C13'),
			 discriminator_passed=settings_distinct, labels=labels,
			 not_applicable={'C14': 'manual builder', 'S1': 'asymmetric c1-exact/c10-surplus'}),
		dict(cells=parity_cells, invariant_passed=positions),
		dict(contexts=suite.effects, all_projected_equal=effects, lockUnspents_false=True),
		dict(cells=cells('X6'), faults=suite.fault_checks),
		dict(cells=[c for c in cells('C11') if '-overlap-' in c],
			 flights=suite.cache_checks, invalidations=suite.key_checks),
	)
	science = scientific_summary(suite, records, confirmed, ancestry)
	integrity = (not failure and not missing and not extra and len(counts) == 15 and
				 clean and frozen and not broadcasts and effects and positions and cache
				 and all(p['distinct_dispatches'] for p in parity)
				 and (len(confirmed), len(ancestry)) == (52,16))
	return dict(tag=TAG, code_digest=digest(canon(hashes)), code_files=hashes,
		integrity_passed=bool(integrity), scientific_passed=bool(
			integrity and settings_distinct and not science['failed_cells'] and
			science['confirmed_d_xd_parity_all_matched'] and science['unconfirmed_d_xd_parity_all_matched']),
		scientific_summary=science, binary_sha256=core.binary_sha256, fs_model=core.fs_model,
		records=records, matrix_coverage=dict(zip(AXES, axes, strict=True)),
		inventory=dict(count=len(expected), observed=len(records), missing=missing, extra=extra,
					   case_counts=dict(counts)),
		execution=dict(error=failure, launches=core.launches, restores=core.restores,
			frozen_snapshots=core.snapshots, frozen_unchanged=frozen, rpc_trace=core.trace,
			validation=suite.validation, validation_broadcasts=broadcasts,
			daemon_launches=len(core.launches), core_funding_dispatches=core.funding,
			signing_dispatches=core.signing, peak_working_bytes=core.peak,
			elapsed_ms=milliseconds(core.started), timings_ms=suite.timings,
			scope='Non-root loopback with host PID/network namespaces. Kernel isolation and caps unexercised.'))


def scientific_summary(suite, records, confirmed, ancestry):
	confirmed_diff = [p for p in confirmed if not p['matched']]
	ancestry_diff = [p for p in ancestry if not p['matched']]
	failed = [r['cell_id'] for r in records if not r['invariant_passed']]
	exact = suite.records.get('C14-exact-110')
	boundaries, findings = [], []
	for pair in confirmed:
		if not pair['pair'].startswith('C03-'):
			continue
		d, x = (suite.records[pair[k]] for k in ('automatic','exact'))
		amount = d['sanitized_request']['amount_sats']
		category, remainder = BOUNDARIES[amount]
		boundaries.append(dict(cells=[d['cell_id'],x['cell_id']], amount_sats=amount,
			setting=d['setting'], position=d['sanitized_request']['options']['changePosition'],
			boundary=category, boundary_kind='live_output_transition' if category == 'min_viable_change'
			else 'modeled_or_algorithm_threshold', post_change_fee_remainder_sats=remainder,
			no_change_selection_excess_sats=13890-amount,
			**{prefix+k: r[k] for prefix,r in [('d_',d),('xd_',x)]
			   for k in ('fee_sats','change_sats','selection_algorithm')}))
	if boundaries:
		findings.append('C03 dust and change cost are modeled or algorithm thresholds. The 980-sat change boundary is live.')
	if confirmed_diff or ancestry_diff:
		findings.append('Automatic and preset funding diverged structurally.')
	if exact and exact['disposition'] != 'MANUAL_OK':
		findings.append('C14 positive manual transaction did not satisfy the signed size contract.')
	return dict(confirmed_d_xd_parity_all_matched=bool(confirmed) and not confirmed_diff,
				unconfirmed_d_xd_parity_all_matched=bool(ancestry) and not ancestry_diff,
				confirmed_parity_divergences=confirmed_diff, unconfirmed_parity_divergences=ancestry_diff,
				c03_boundary_summary=boundaries, c08_core_vs_adapter_table=suite.raw_probes,
				c14_exact_vsize_result=exact, c14_negative_rejections=sum(
					r['case_id']=='C14' and r is not exact and r['disposition']=='MANUAL_REJECTED'
					for r in records), failed_cells=failed, scientific_findings=findings)


def scan(core, framed):
	check_report(framed, core.passwords)
	passwords = [s.encode() for s in core.passwords]
	for path in core.raw_dir.glob('*.json'):
		raw = path.read_bytes()
		value = json.loads(raw)
		response = base64.b64decode(value['raw_response_b64'] or '', validate=True)
		require(not any(password in raw or password in response for password in passwords),
				'RAW_DISCLOSURE')
		require(path.stem == digest(raw) and value['response_sha256'] ==
				(digest(response) if value['raw_response_b64'] is not None else None), 'RAW_HASH')


def file_inventory(directory):
	return {str(p.relative_to(directory)): dict(sha256=digest(raw), bytes=len(raw))
			for p in directory.glob('*/*') if p.is_file() for raw in [p.read_bytes()]}


def verify_export(directory, code_digest):
	manifest = json.loads((directory / 'manifest.json').read_bytes())
	require(manifest == dict(code_digest=code_digest, files=file_inventory(directory)), 'MANIFEST')
	for path in (directory, *directory.rglob('*')):
		require(not path.is_symlink() and path.stat().st_mode & 0o777 ==
				(0o700 if path.is_dir() else 0o600), 'EXPORT_MODE')
	return manifest


def publish(source, destination, report, framed):
	with tempfile.TemporaryDirectory(dir=destination.parent, prefix='.r3-export-') as parent:
		stage = Path(parent) / 'bundle'
		stage.mkdir(mode=0o700)
		(stage / 'sanitized').mkdir(mode=0o700)
		private_file(stage / 'sanitized/report.json', framed[len(FRAME):])
		private_file(stage / 'sanitized/report.framed', framed)
		raw = stage / 'raw'
		raw.mkdir(mode=0o700)
		for path in source.glob('*.json'):
			private_file(raw / path.name, path.read_bytes())
		files = file_inventory(stage)
		private_file(stage / 'manifest.json', canon(dict(code_digest=report['code_digest'], files=files)))
		for directory in (raw, stage / 'sanitized', stage):
			sync_dir(directory)
		verify_export(stage, report['code_digest'])
		# Linux renameat2 publishes in one step and will never replace an existing directory.
		rename = ctypes.CDLL(None, use_errno=True).renameat2
		if rename(-100, os.fsencode(stage), -100, os.fsencode(destination), 1):
			error = ctypes.get_errno()
			if error == errno.EEXIST:
				raise O9CaseRefusal('EXPORT_EXISTS')
			raise OSError(error, os.strerror(error))
		sync_dir(destination.parent)
	verify_export(destination, report['code_digest'])


def run_o9_14cases(bitcoind_path, *, export_dir=None, work_root=None, deadline_seconds=3600,
				   storage_cap_bytes=MAX_STORAGE):
	destination = owned_path(export_dir) if export_dir is not None else None
	if destination:
		require(not os.path.lexists(destination), 'EXPORT_EXISTS')
	core = Session(bitcoind_path, work_root, deadline_seconds, storage_cap_bytes)
	suite = Suite(core)
	hashes = code_inventory()
	failure = None
	try:
		try:
			suite.execute()
		except Exception as exc:
			failure = exc
			try:
				core.stop()
			except Exception:
				pass
		report = assembly(core, suite, None if failure is None else type(failure).__name__, hashes)
		report['disclosure_scan_clean'] = True
		framed = FRAME + canon(report)
		scan(core, framed)
		if failure is not None:
			target = (destination or core.root).with_suffix('.incomplete')
			publish(core.raw_dir, target, report, framed)
			failure.add_note(f'Partial evidence: {target}')
			raise failure
		if destination:
			publish(core.raw_dir, destination, report, framed)
		return report
	finally:
		core.cleanup()
