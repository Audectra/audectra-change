"""Runs every test of the repository: the engine's and the reference
checks between the plugin's files. Arguments narrow the run to test names
matching a pattern, as unittest's -k does. The tests run in several
processes side by side, since most of them wait for git and the engine."""

import os
import re
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TESTS = Path(__file__).resolve().parent
WORKERS = min(10, os.cpu_count() or 1)


def test_ids(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from test_ids(item)
        else:
            yield item.id()


def run_part(ids):
    """The exit code, how many tests ran, and what the process printed."""
    done = subprocess.run([sys.executable, "-m", "unittest", *ids], cwd=TESTS, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    ran = re.search(r"^Ran (\d+) tests? in", done.stdout, re.MULTILINE)
    return done.returncode, int(ran.group(1)) if ran else 0, done.stdout


def main(patterns):
    loader = unittest.TestLoader()
    loader.testNamePatterns = [f"*{pattern}*" for pattern in patterns] or None
    ids = list(test_ids(loader.discover(str(TESTS), pattern="test_*.py", top_level_dir=str(TESTS))))
    if not ids:
        print("no test matches")
        return 1
    # More parts than workers, so one slow part does not hold up the end.
    parts = [part for start in range(WORKERS * 3) if (part := ids[start::WORKERS * 3])]
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(run_part, parts))
    failed = [output for code, _, output in results if code]
    for output in failed:
        print(output)
    ran = sum(count for _, count, _ in results)
    # A test found and not run must not pass for one that did.
    passed = not failed and ran == len(ids)
    print(f"Ran {ran} of {len(ids)} tests: {'OK' if passed else 'FAILED'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
