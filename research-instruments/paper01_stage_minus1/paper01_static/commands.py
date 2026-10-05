"""One audited entry point for tests, conformance, development evidence and acceptance."""
import argparse
import io
import json
from pathlib import Path
import sys
import unittest

from . import acceptance
from .public import canonical_json


def flatten(suite):
    for item in suite:
        if isinstance(item,unittest.TestSuite):yield from flatten(item)
        else:yield item


def interpreter_comparison():
    candidate=json.loads((acceptance.REPOSITORY/acceptance.INSTRUMENT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())
    expected=candidate['interpreter'];observed=acceptance.interpreter_identity()
    differences={k:{'expected':expected.get(k),'observed':observed.get(k)} for k in sorted(set(expected)|set(observed)) if expected.get(k)!=observed.get(k)}
    return {'status':'mismatch' if differences else 'match','differing_fields':differences}


def tests(reverse=False,order_child=False,cache_child=False,collect=False,identity=None):
    from tests import support
    support.ORDER_CHILD=order_child;support.CACHE_CHILD=cache_child;support.COLLECT=collect
    suite=unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parents[1]/'tests'),top_level_dir=str(Path(__file__).resolve().parents[1]))
    items=list(flatten(suite))
    if reverse:items.reverse()
    modules={}
    class Result(unittest.TextTestResult):
        def startTest(self,test):
            modules.setdefault(test.__class__.__module__,{'tests':0,'failures':0,'errors':0,'skipped':0})['tests']+=1
            super().startTest(test)
        def addFailure(self,test,err):
            modules[test.__class__.__module__]['failures']+=1;super().addFailure(test,err)
        def addError(self,test,err):
            modules[test.__class__.__module__]['errors']+=1;super().addError(test,err)
        def addSkip(self,test,reason):
            modules[test.__class__.__module__]['skipped']+=1;super().addSkip(test,reason)
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,resultclass=Result).run(unittest.TestSuite(items))
    summary={'order':'reverse' if reverse else 'default','tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'modules':modules,'pass':result.wasSuccessful() and not result.skipped,'interpreter_identity':identity if identity is not None else interpreter_comparison()}
    print(canonical_json(summary),end='')
    if not result.wasSuccessful():print(stream.getvalue(),file=sys.stderr)
    return summary


def main(argv=None):
    args=list(sys.argv[1:] if argv is None else argv)
    if not args:raise ValueError('explicit registered command required')
    acceptance.assert_startup_controls();acceptance.assert_bytecode_controls()
    if sys.path!=acceptance.worker_roots():raise acceptance.IntegrityFailure('command path mismatch')
    acceptance.loaded_modules()
    command=args.pop(0)
    identity=None
    if command in {'tests','conformance','evidence'}:
        identity=interpreter_comparison()
        print(canonical_json({'command':command,'interpreter_identity':identity}),end='',file=sys.stderr)
        if command=='evidence' and identity['status']!='match':raise acceptance.IntegrityFailure('evidence interpreter identity mismatch: '+canonical_json(identity))
    if command=='tests':
        parser=argparse.ArgumentParser();parser.add_argument('--reverse',action='store_true');parser.add_argument('--order-child',action='store_true');parser.add_argument('--cache-child',action='store_true');parser.add_argument('--evidence-destination',type=Path)
        opts=parser.parse_args(args)
        from .evidence import source_hashes, persist_test_run
        from tests import support
        if opts.evidence_destination is not None:
            if not opts.evidence_destination.is_absolute():raise PermissionError('explicit absolute evidence destination required')
            opts.evidence_destination=opts.evidence_destination.resolve()
            if opts.evidence_destination==acceptance.REPOSITORY or acceptance.REPOSITORY in opts.evidence_destination.parents:raise PermissionError('test evidence destination must be outside repository')
        before=source_hashes();support.ARTIFACTS.clear()
        summary=tests(opts.reverse,opts.order_child,opts.cache_child,collect=True,identity=identity)
        status=0 if summary['pass'] else 1
        acceptance.assert_startup_controls();acceptance.assert_bytecode_controls();acceptance.loaded_modules()
        if status==0 and not (opts.order_child or opts.cache_child):
            if opts.evidence_destination is None:persist_test_run(summary,support.ARTIFACTS,before)
            else:persist_test_run(summary,support.ARTIFACTS,before,store=opts.evidence_destination)
        support.COLLECT=False
    elif command=='conformance':
        if args:raise ValueError('conformance has no ambient output destination')
        from .conformance import report
        result=report();print(canonical_json(result),end='');status=0 if result['case_count']==25 and result['mismatch_count']==0 else 1
    elif command=='evidence':
        parser=argparse.ArgumentParser();mode=parser.add_mutually_exclusive_group(required=True)
        mode.add_argument('--pre-freeze-development',action='store_true');mode.add_argument('--frozen-reproduction',action='store_true')
        parser.add_argument('--freeze-record',type=Path);parser.add_argument('--destination',type=Path)
        opts=parser.parse_args(args)
        from .evidence import generate, reproduce
        if opts.frozen_reproduction:
            if opts.freeze_record is None or opts.destination is None:parser.error('frozen reproduction requires --freeze-record and --destination')
            reproduce(opts.freeze_record,opts.destination)
        else:
            if opts.freeze_record is not None or opts.destination is not None:parser.error('external reproduction arguments require --frozen-reproduction')
            generate(pre_freeze_development=True)
        status=0
    elif command=='startup-controls':
        if args:raise ValueError('startup-controls has no arguments')
        from .evidence import startup_snapshot
        print(canonical_json(startup_snapshot()),end='');status=0
    elif command=='acceptance':status=acceptance.main(args)
    else:raise ValueError('unregistered command: '+command)
    acceptance.assert_startup_controls();acceptance.assert_bytecode_controls();acceptance.loaded_modules()
    return status
