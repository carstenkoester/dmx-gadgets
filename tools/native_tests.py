#!/usr/bin/env python3
"""Run the libraries' native unit tests (env:native) for every libs/<lib>/test/ folder.

    tools/native_tests.py [LIB ...] [-v]

PlatformIO has one test_dir per project, so this runs `pio test -e native` once per
library with PLATFORMIO_TEST_DIR pointing at that library's test/ folder. Exit status is
non-zero if any library's tests fail. Libraries without a test/ folder are skipped.
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("libs", nargs="*", help="library folder names under libs/ (default: all)")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()
    libs = args.libs or sorted(os.listdir(os.path.join(ROOT, "libs")))
    failed, ran = [], 0
    for lib in libs:
        tdir = os.path.join(ROOT, "libs", lib, "test")
        if not os.path.isdir(tdir):
            print(f"-- {lib}: no test/ folder, skipped")
            continue
        ran += 1
        print(f"== {lib}", flush=True)
        env = dict(os.environ, PLATFORMIO_TEST_DIR=tdir)
        cmd = ["pio", "test", "-e", "native"] + (["-v"] if args.verbose else [])
        r = subprocess.run(cmd, cwd=ROOT, env=env)
        if r.returncode != 0:
            failed.append(lib)
    print(f"\n{ran - len(failed)}/{ran} libraries passed" + (f"; FAILED: {', '.join(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
