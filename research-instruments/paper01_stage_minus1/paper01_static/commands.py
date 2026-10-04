"""One audited entry point for tests, conformance, development evidence and acceptance."""
import argparse
import io
from pathlib import Path
import sys
import unittest

from . import acceptance
from .public import canonical_json


def flatten(suite):
    for item in suite:
        if isinstance(item,unittest.TestSuite):yield from flatten(item)
        else:yield item


def tests(reverse=False,order_child=False,cache_child=False,collect=False):
    from tests import support
    support.ORDER_CHILD=order_child;support.CACHE_CHILD=cache_child;support.COLLECT=collect
    suite=unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parents[1]/'tests'),top_level_dir=str(Path(__file__).resolve().parents[1]))
    items=list(flatten(suite))
    if reverse:items.reverse()
    modules={}
    class Result(unittest.TextTestResult):
        def startTest(self,test):
            modules.setdefault(test.__class__.__module__,{'tests':0,'failures':0,'errors':0})['tests']+=1
            super().startTest(test)
        def addFailure(self,test,err):
            modules[test.__class__.__module__]['failures']+=1;super().addFailure(test,err)
        def addError(self,test,err):
            modules[test.__class__.__module__]['errors']+=1;super().addError(test,err)
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,resultclass=Result).run(unittest.TestSuite(items))
    summary={'order':'reverse' if reverse else 'default','tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'modules':modules,'pass':result.wasSuccessful()}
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
    if command=='tests':
        parser=argparse.ArgumentParser();parser.add_argument('--reverse',action='store_true');parser.add_argument('--order-child',action='store_true');parser.add_argument('--cache-child',action='store_true')
        opts=parser.parse_args(args)
        from .evidence import source_hashes, persist_test_run
        from tests import support
        before=source_hashes();support.ARTIFACTS.clear()
        summary=tests(opts.reverse,opts.order_child,opts.cache_child,collect=True)
        status=0 if summary['pass'] else 1
        acceptance.assert_startup_controls();acceptance.assert_bytecode_controls();acceptance.loaded_modules()
        if status==0 and not (opts.order_child or opts.cache_child):persist_test_run(summary,support.ARTIFACTS,before)
        support.COLLECT=False
    elif command=='conformance':
        if args:raise ValueError('conformance has no ambient output destination')
        from .conformance import report
        result=report();print(canonical_json(result),end='');status=0 if result['case_count']==25 and result['mismatch_count']==0 else 1
    elif command=='evidence':
        if args:raise ValueError('evidence destination is preregistered')
        from .evidence import generate
        generate();status=0
    elif command=='acceptance':status=acceptance.main(args)
    else:raise ValueError('unregistered command: '+command)
    acceptance.assert_startup_controls();acceptance.assert_bytecode_controls();acceptance.loaded_modules()
    return status
