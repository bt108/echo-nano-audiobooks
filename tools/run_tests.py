#!/usr/bin/env python3
"""Run unittest modules in parallel.

Usage: tools/run_tests.py [--jobs N] [-p PATTERN]

Each matching tests/test_*.py module runs in its own Python process using
unittest discover, then results are printed in completion order. Exit status is
non-zero if any module fails.
"""
import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"


def run_module(path: Path) -> tuple[str, int, str, float]:
    started = time.monotonic()
    command = [
        sys.executable,
        "-m",
        "unittest",
        "discover",
        "-s",
        str(TESTS),
        "-p",
        path.name,
        "-v",
    ]
    result = subprocess.run(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    return path.name, result.returncode, result.stdout, time.monotonic() - started


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--jobs",
        "-j",
        type=int,
        default=os.cpu_count() or 1,
        help="parallel module processes (default: CPU count)",
    )
    parser.add_argument(
        "-p",
        "--pattern",
        default="test_*.py",
        help="test module filename pattern (default: test_*.py)",
    )
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be at least 1")

    modules = sorted(path for path in TESTS.glob(args.pattern) if path.is_file())
    if not modules:
        print(f"no test modules match {args.pattern!r} in {TESTS}", file=sys.stderr)
        return 2

    failures: list[str] = []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = {pool.submit(run_module, path): path for path in modules}
        for future in as_completed(futures):
            name, returncode, output, elapsed = future.result()
            print(f"=== {name} ({elapsed:.1f}s) ===", flush=True)
            print(output, end="", flush=True)
            if returncode:
                failures.append(name)

    print(
        f"=== {len(modules) - len(failures)}/{len(modules)} modules passed ===",
        flush=True,
    )
    if failures:
        print("failed modules: " + ", ".join(sorted(failures)), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
