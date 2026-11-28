"""Pinned, allowlisted access to the R4 development archive."""
from contextlib import contextmanager
from fractions import Fraction as F
import json
import os
from pathlib import Path
import stat

from paper01_bank.bank_spec import DEVELOPMENT_BANK_SPEC
from paper01_bank.metrics_report import FRAME
from paper01_readiness.report import R4_DIR
from paper01_stage0_sim.cache import R4_MANIFEST_SHA256
from paper01_static.public import PublicExport

from . import GOVERNANCE, canon, checksum, digest, require
from .d10_evaluator import DEVELOPMENT, evaluate_d10_acceptance, points
from .preflight import AnalyticalP2WPKHFunder
from .recipes import CONTROL, INFEASIBLE, OWN, SETTINGS, SMALL, LARGE, STRESSED

NAMES = tuple(f'DEV-{i:02}' for i in range(1,11))
ALLOWLIST = frozenset(('manifest.json', 'sanitized/report.json', 'sanitized/report.framed',
    *(f'public/{name}.json' for name in NAMES),
    *(f'catalogues/{name}_{s}.json' for name in NAMES for s in SETTINGS)))
R4_FAILURES = frozenset(('1d','1e','2d','2e','2g','3b','3e','3f','4a','5d'))
R4_LEGACY = frozenset(('2f','4f_baseline','4g','5d_signing'))
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC


class _StrictR4Reader:
    """Authenticate the manifest before opening the fixed payload directories."""

    def __init__(self, r4_dir):
        self.root = Path(os.path.abspath(r4_dir))
        require('restricted' not in self.root.parts, 'R4_PATH_NOT_ALLOWED')
        self.verified = set()
        raw, identity = self._payload('manifest.json')
        require(digest(raw) == R4_MANIFEST_SHA256, 'R4_MANIFEST_DIGEST_MISMATCH')
        self.manifest = json.loads(raw)['files']
        require(ALLOWLIST - {'manifest.json'} <= self.manifest.keys(), 'R4_MANIFEST_INCOMPLETE')
        self.before = self._snapshot()
        require(identity == self.before['manifest.json'], 'R4_MANIFEST_CHANGED')

    @contextmanager
    def _directory(self, *subdirs):
        descriptor = os.open('/', DIR_FLAGS)
        try:
            for part in (*self.root.parts[1:], *subdirs):
                next_descriptor = os.open(part, DIR_FLAGS, dir_fd=descriptor)
                os.close(descriptor)
                descriptor = next_descriptor
            yield descriptor
        finally:
            os.close(descriptor)

    @staticmethod
    def _identity(info):
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, 'R4_PATH_ALIAS')
        return info.st_mode, info.st_size, info.st_mtime_ns, info.st_dev, info.st_ino

    def _stat(self, name):
        parts = name.split('/')
        with self._directory(*parts[:-1]) as parent:
            return self._identity(os.stat(parts[-1], dir_fd=parent, follow_symlinks=False))

    def _snapshot(self):
        result = {name: self._stat(name) for name in sorted(ALLOWLIST)}
        require(len({row[3:] for row in result.values()}) == len(result), 'R4_PATH_ALIAS')
        return result

    def _payload(self, name):
        require(name in ALLOWLIST, 'R4_PATH_NOT_ALLOWED')
        parts = name.split('/')
        with self._directory(*parts[:-1]) as parent:
            fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK,
                         dir_fd=parent)
            with os.fdopen(fd, 'rb') as infile:
                before = self._identity(os.fstat(infile.fileno()))
                data = infile.read(before[1] + 1)
                require(self._identity(os.fstat(infile.fileno())) == before, 'R4_PAYLOAD_CHANGED')
        require(len(data) == before[1], 'R4_PAYLOAD_SIZE_MISMATCH')
        return data, before

    def read(self, name):
        data, identity = self._payload(name)
        require(self.before[name] == identity, 'R4_PAYLOAD_CHANGED')
        if name == 'manifest.json':
            require(digest(data) == R4_MANIFEST_SHA256, 'R4_MANIFEST_DIGEST_MISMATCH')
        else:
            require(self.manifest[name] == dict(bytes=len(data), sha256=digest(data)),
                    'R4_PAYLOAD_DIGEST_MISMATCH', name)
        self.verified.add(name)
        return data

    def verify_unchanged(self):
        require(self._snapshot() == self.before, 'R4_ALLOWLIST_CHANGED')
        self.read('manifest.json')
        return dict(snapshot_entries=len(self.before), files_verified=len(self.verified),
                    manifest_sha256_before=R4_MANIFEST_SHA256, manifest_sha256_after=R4_MANIFEST_SHA256,
                    mtimes_unchanged=True, sizes_unchanged=True)


def _read_archive(reader):
    report = json.loads(reader.read('sanitized/report.json'))
    require(reader.read('sanitized/report.framed') == FRAME + canon(report), 'R4_FRAME_MISMATCH')
    require(set(report['states']) == set(NAMES), 'R4_STATE_IDS_MISMATCH')
    for name, row in report['states'].items():
        public = PublicExport.from_mapping(json.loads(reader.read(f'public/{name}.json')))
        require(public.digest == row['prehistory_sha256'], 'R4_PUBLIC_DIGEST_MISMATCH')
        for setting in SETTINGS:
            cell = row['cells'][setting]
            cat = json.loads(reader.read(f'catalogues/{name}_{setting}.json'))
            require(checksum(cat) == cell['catalogue_sha256'], 'R4_CATALOGUE_DIGEST_MISMATCH')
            cell['catalogue'] = cat
    return report


R4_STRATA = (CONTROL, SMALL, SMALL, OWN, SMALL, LARGE, STRESSED, LARGE, LARGE, INFEASIBLE)


def _adapt_report(report):
    states = {}
    for name, stratum in zip(NAMES, R4_STRATA):
        recipe = DEVELOPMENT_BANK_SPEC[name]
        c, l2, _ = recipe.prospective
        prospective = [c, l2, 'absent' if stratum in (CONTROL,INFEASIBLE) else 'present',
                       'no_feasible_subset' if c is None else 'feasible']
        subtype = {'DEV-01': 'singleton_exact', 'DEV-10': 'below_payment'}.get(name)
        states[name] = dict(state_id=name, split='development', stratum=stratum, batch_id='r4_dev',
                            utxo_count=len(recipe.live), amount=recipe.amount, seen=recipe.seen,
                            prospective=prospective, control_subtype=subtype)
        row = report['states'][name]
        for cell in row['cells'].values():
            # R4 retained these proposals and liquidity components in separate views.
            for arm in ('D','P'):
                liq = cell['liquidity'][arm]
                if liq is not None:
                    liq.update(fee_sats=cell['proposals'][arm]['fee_sats'],
                               lockup=liq['unspent_input_sats'] < recipe.amount)
            cell['retention'].update(split='development', prospective=prospective)
    registration = dict(GOVERNANCE, states=states, r4_manifest_sha256=R4_MANIFEST_SHA256)
    report['r4_manifest_sha256'] = R4_MANIFEST_SHA256
    return dict(registration, registry_sha256=checksum(registration))


def _verify_reproduction(result):
    clauses = result['sub_clauses']

    def diagnostic(clause, key):
        return clauses[clause]['diagnostics'][key]

    observations = (
        diagnostic('1b','unresolved') == 0,
        diagnostic('1c','controls_passed') == diagnostic('1c','controls_expected') == 4,
        diagnostic('3a','nonnegative') == diagnostic('3a','jointly_funded') == 18,
        diagnostic('3b','shares') == dict.fromkeys(SETTINGS,F(3,4)),
        len(diagnostic('3b','common_ids')) == 6,
        diagnostic('3c','means') == dict(c10=F(11,8), c1=F(9,8)),
        diagnostic('3c','loo_min') == dict(c10=F(8,7), c1=F(1)),
        clauses['3d']['status'] == 'PASS',
        diagnostic('3h','sensitivity') == F(4,9),
        diagnostic('3h','changed_ids') == ['DEV-04','DEV-05','DEV-08','DEV-09'],
        diagnostic('4e','funded') == diagnostic('4e','matched') == 18,
        clauses['4f']['status'] == 'PASS',
        diagnostic('5a','conserved') == diagnostic('5a','jointly_funded') == 18,
        diagnostic('5b','max_excess') == 255,
        diagnostic('5d','clean_mean') == F(8,7),
        diagnostic('5d','surplus_mean') == F(4,3),
        diagnostic('5d','clean_to_surplus_ratio') == F(6,7),
        {k: len(v) for k,v in diagnostic('5d','separating_ids').items()} == dict(c10=3,c1=1),
        len(diagnostic('5d','common_ids')) == 1,
    )
    require(all(observations), 'R4_ARCHIVE_REPRODUCTION_MISMATCH',
            [i+1 for i, passed in enumerate(observations) if not passed])
    require(set(result['failing_sub_clauses']) == R4_FAILURES, 'R4_SUBSTANTIVE_FAIL_SET_MISMATCH',
            result['failing_sub_clauses'])
    require(set(result['not_evaluable']) == R4_LEGACY, 'R4_LEGACY_SCHEMA_SET_MISMATCH')


def audit_r4_against_a3_d10(r4_dir=R4_DIR):
    reader = _StrictR4Reader(r4_dir)
    try:
        report = _read_archive(reader)
        registry = _adapt_report(report)
        result = evaluate_d10_acceptance(report, registry=registry, evaluation_mode=DEVELOPMENT)
        _verify_reproduction(result)
        signing = {name: report['execution']['chains'][name]['signing_dispatches'] for name in NAMES}
    finally:
        integrity = reader.verify_unchanged()
    return dict(result, integrity=integrity, r4_manifest_sha256=R4_MANIFEST_SHA256,
                archived_prep_signings=signing,
                a3_section5_sensitivity_comparator=F(3,9),
                observed_sensitivity=F(4,9),
                a3_section5_erratum='The R4 archive reproduces 4/9 for 3h. A3 §5 reports 3/9.')


def verify_funder_against_r4_catalogues(r4_dir=R4_DIR):
    reader = _StrictR4Reader(r4_dir)
    matched = 0
    try:
        report = _read_archive(reader)
        by_cell = {}
        for name, row in report['states'].items():
            for setting, cell in row['cells'].items():
                cat = cell['catalogue']
                coin_values = {tuple(b['outpoint']): b['value_sats'] for b in cat['bit_order']}
                funder = AnalyticalP2WPKHFunder(DEVELOPMENT_BANK_SPEC[name].amount, coin_values)
                by_cell[name,setting] = len(cat['exact'])
                for mask, quote in cat['exact'].items():
                    index = int(mask)
                    require(0 < index < 1 << len(coin_values), 'R4_CATALOGUE_MASK')
                    selected = points([b['outpoint'] for i,b in enumerate(cat['bit_order'])
                                       if index & (1 << i)])
                    require(selected == points(quote['submitted_set']), 'R4_CATALOGUE_OUTPOINTS')
                    analytical = funder(selected)
                    require(all(analytical[k] == quote[k] for k in ('disposition','fee_sats','change_sats')),
                            'R4_FUNDER_PARITY_MISMATCH', (name,setting,mask))
                    matched += 1
        require(matched == 288, 'R4_FUNDER_ROW_COUNT', matched)
    finally:
        integrity = reader.verify_unchanged()
    return dict(GOVERNANCE, verdict_scope=DEVELOPMENT, matched=matched, total=288,
                cells={f'{n}_{s}': count for (n,s), count in by_cell.items()}, integrity=integrity)
