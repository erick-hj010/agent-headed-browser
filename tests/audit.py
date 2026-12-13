import argparse
import collections
import dis
import sys
import threading
import types
import unittest
from pathlib import Path


def executable(code):
    for instruction in dis.get_instructions(code):
        if instruction.starts_line and instruction.opname != 'RESUME':
            yield instruction.starts_line
    for item in code.co_consts:
        if isinstance(item, types.CodeType):
            yield from executable(item)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--reproduce', action='store_true')
    args = parser.parse_args()
    observed = set()
    target = str(Path(__file__).resolve().parents[1] / 'scripts/launch.py')

    def trace(frame, event, arg):
        if frame.f_code.co_filename != target:
            return None
        if event == 'line':
            observed.add(frame.f_lineno)
        return trace

    sys.settrace(trace)
    threading.settrace(trace)
    try:
        suite = unittest.defaultTestLoader.discover(str(Path(__file__).parent))
        if args.reproduce:
            selected = unittest.TestSuite()
            for module in suite:
                for group in module:
                    for test in group:
                        method = getattr(type(test), test._testMethodName)
                        if getattr(method, '__unittest_expecting_failure__', False):
                            method.__unittest_expecting_failure__ = False
                            selected.addTest(test)
            suite = selected
        result = unittest.TextTestRunner().run(suite)
    finally:
        sys.settrace(None)
        threading.settrace(None)

    from support import CODE
    lines = set(executable(CODE))
    print('launch.py line starts:', len(lines & observed), '/', len(lines), 'missing:', sorted(lines - observed))
    print('ordinary passes:', result.testsRun - sum(map(len, [result.failures, result.errors,
          result.skipped, result.expectedFailures, result.unexpectedSuccesses])))
    print('expected by module:', dict(collections.Counter(
        test.__class__.__module__ for test, detail in result.expectedFailures)))
    for test, detail in result.expectedFailures:
        print(test.id(), detail.strip().splitlines()[-1][:100])
    return int(not result.wasSuccessful())


if __name__ == '__main__':
    sys.exit(main())
