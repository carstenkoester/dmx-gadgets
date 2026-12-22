#!/usr/bin/env python3
"""Build the PlatformIO matrix with N parallel workers and print a pass/fail table.

    tools/build_matrix.py                 # all default_envs, 2 workers
    tools/build_matrix.py -j 3            # 3 workers
    tools/build_matrix.py -e neopixel-dmxnow -e candle-sacn
    tools/build_matrix.py --all           # every firmware env, including platformio_local.ini's
    tools/build_matrix.py --markdown      # table as Markdown
    tools/build_matrix.py --flash-warn 90 # list envs above 90% of the app partition (default 97)
    tools/build_matrix.py -c platformio-core3.ini   # the same envs on Arduino core 3.3
    tools/build_matrix.py --prune         # delete each env's build folder once it has built

The default list is platformio.ini's default_envs plus every env (from platformio.ini or
platformio_local.ini) that sets `custom_matrix = yes`. Envs with `platform = native` hold the
unit tests (tools/native_tests.py) and are never part of the matrix.

One log per env goes to logs/matrix/<env>.log (logs/matrix-core3/ with -c platformio-core3.ini; or
--log-dir, or $DMX_MATRIX_LOG_DIR). For a failed env the table shows the
first compiler/linker error. Exit status is non-zero if any env failed.

Parallel envs are safe: each has its own .pio/build/<env> and .pio/libdeps/<env>, and
ccache handles concurrent access. Exception: PlatformIO converts a sketch's .ino to a
temporary .ino.cpp *inside the sketch folder* and deletes it after the build, so two envs of
the same sketch must not build at the same time (one deletes the other's file: "fatal error:
sketches/<s>/<s>.ino.cpp: No such file or directory"). A per-sketch lock serializes them, and
the queue is interleaved so the workers usually build different sketches.
On a slow 4-core box PlatformIO's single-threaded dependency scan dominates once ccache
is warm, so 2 workers help.

The first env builds alone: it installs the platform and the toolchain if they are missing or
another version, and two envs doing that at the same time break each other's installation
("xtensa-esp32-elf-g++: command not found"). A build that fails only because two builds restored
the same file in pioarduino's core package at the same moment is repeated, and the table says so.

Each built env keeps its build folder (.pio/build/<env>, tens of MB; .pio/build-core3/<env> with
-c platformio-core3.ini). --prune deletes it after a successful build, for small disks: the next
build of that env starts over, from ccache if it is set up.

Do not edit platformio.ini while a matrix runs: PlatformIO deletes .pio/build when the
project config checksum changes, which breaks the envs that are building at that moment
("opening dependency file ... .d: No such file or directory", ".sconsign*.tmp").
"""
import argparse
import configparser
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGDIR = os.environ.get("DMX_MATRIX_LOG_DIR") or os.path.join(ROOT, "logs", "matrix")
PROJECT_CONF = "platformio.ini"  # -c: another entry config, e.g. platformio-core3.ini
PRUNE_DIR = None  # --prune: the project's build_dir; each env's folder in it goes after a good build


def read_config():
    """PROJECT_CONF plus its extra_configs, recursively and in PlatformIO's order."""
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    parsed = []

    def read(path):
        if path in parsed:
            return
        parsed.append(path)
        cp.read(path)
        extra = cp.get("platformio", "extra_configs", fallback="")
        for f in [f.strip() for f in re.split(r"[,\n]", extra) if f.strip()]:
            read(os.path.join(ROOT, f))

    read(os.path.join(ROOT, PROJECT_CONF))
    return cp


def env_lists():
    """(all firmware envs, default envs); native test envs are left out."""
    cp = read_config()
    all_envs = [s[4:] for s in cp.sections()
                if s.startswith("env:") and cp.get(s, "platform", fallback="").strip() != "native"]
    default = cp.get("platformio", "default_envs", fallback="")
    default_envs = [e.strip() for e in re.split(r"[,\n]", default) if e.strip()]
    default_envs += [e for e in all_envs if e not in default_envs
                     and cp.get("env:" + e, "custom_matrix", fallback="").lower() in ("yes", "true", "1")]
    return all_envs, default_envs or all_envs


def env_sketches():
    """env -> custom_sketch, own or inherited with `extends` (envs without one share the key "")."""
    cp = read_config()

    def sketch(section):
        queue, seen = [section], set()
        while queue:
            s = queue.pop(0)
            if s in seen or not cp.has_section(s):
                continue
            seen.add(s)
            if cp.has_option(s, "custom_sketch"):
                return cp.get(s, "custom_sketch").strip()
            queue += [x.strip() for x in re.split(r"[,\n]", cp.get(s, "extends", fallback="")) if x.strip()]
        return ""

    return {s[4:]: sketch(s) for s in cp.sections() if s.startswith("env:")}


# pioarduino ends every build by moving a backup of a file in the shared core package back
# (component_manager.py, restore_pioarduino_build_py), without locking: when two builds do that at
# the same moment, one fails here, after its firmware has compiled and linked.
# https://github.com/pioarduino/platform-espressif32/issues/597. Releases after 61.04.00 / 55.03.313
# should no longer do this for builds without lib_ignore, LTO or picolibc: remove the retry then.
RESTORE_RACE = re.compile(r"\[checkprogsize\] .*pioarduino-build\.py\.\w+: No such file or directory")
SKETCH_LOCKS = defaultdict(threading.Lock)
SKETCH_OF = {}


def interleave(envs):
    """Reorder so consecutive envs come from different sketches where possible."""
    groups = defaultdict(list)
    for e in envs:
        groups[SKETCH_OF.get(e, "")].append(e)
    out = []
    while any(groups.values()):
        for k in list(groups):
            if groups[k]:
                out.append(groups[k].pop(0))
    return out


def first_error(log: str) -> str:
    for pat in (r"error: .*", r"Error: .*", r"undefined reference to .*"):
        m = re.search(r"^(\S*?:\d+:\d+: )?" + pat, log, re.M)
        if m:
            line = m.group(0).replace(ROOT + "/", "")
            return line[:160]
    return "(no error line found; see log)"


def build(env: str):
    with SKETCH_LOCKS[SKETCH_OF.get(env, "")]:
        t0 = time.monotonic()
        log = ""
        for attempt in (1, 2, 3):
            p = subprocess.run(["pio", "run", "-c", PROJECT_CONF, "-e", env], cwd=ROOT, capture_output=True, text=True)
            out = p.stdout + p.stderr
            log += out
            if p.returncode == 0 or attempt == 3 or not RESTORE_RACE.search(out):
                break
            log += f"\n=== build_matrix.py: pioarduino's restore race, not a build error; attempt {attempt + 1} ===\n\n"
        dt = time.monotonic() - t0
    with open(os.path.join(LOGDIR, f"{env}.log"), "w") as f:
        f.write(log)
    flash = re.search(r"Flash: .*?\(used (\d+) bytes from (\d+) bytes\)", log)
    ram = re.search(r"RAM: .*?\(used (\d+) bytes from (\d+) bytes\)", log)
    result = {
        "env": env,
        "ok": p.returncode == 0,
        "secs": dt,
        "flash": int(flash.group(1)) if flash else None,
        "flash_max": int(flash.group(2)) if flash else None,
        "ram": int(ram.group(1)) if ram else None,
        "error": first_error(out) if p.returncode else
                 f"passed on attempt {attempt} (pioarduino restore race)" if attempt > 1 else "",
    }
    if PRUNE_DIR and p.returncode == 0:
        shutil.rmtree(os.path.join(PRUNE_DIR, env), ignore_errors=True)
    return result


def main() -> int:
    global LOGDIR, PROJECT_CONF, PRUNE_DIR
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-e", "--env", action="append", help="env to build (repeatable)")
    ap.add_argument("--all", action="store_true", help="all envs, not just default_envs")
    ap.add_argument("-j", "--jobs", type=int, default=2)
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--flash-warn", type=float, default=97, metavar="PERCENT",
                    help="list envs whose firmware fills more than PERCENT of the app partition (default 97)")
    ap.add_argument("--log-dir", help=f"per-env logs go here (default {os.path.relpath(LOGDIR, ROOT)})")
    ap.add_argument("-c", "--project-conf", default=PROJECT_CONF, metavar="FILE",
                    help="entry config, relative to the project (default platformio.ini; "
                         "platformio-core3.ini builds on Arduino core 3.3)")
    ap.add_argument("--prune", action="store_true",
                    help="delete each env's build folder after a successful build (saves disk space)")
    args = ap.parse_args()
    PROJECT_CONF = args.project_conf
    if not os.path.isfile(os.path.join(ROOT, PROJECT_CONF)):
        print(f"no such config: {PROJECT_CONF}", file=sys.stderr)
        return 2
    if PROJECT_CONF != "platformio.ini" and not os.environ.get("DMX_MATRIX_LOG_DIR"):
        LOGDIR += "-" + os.path.splitext(PROJECT_CONF)[0].replace("platformio-", "")

    all_envs, default_envs = env_lists()
    if args.prune:
        PRUNE_DIR = os.path.join(ROOT, read_config().get("platformio", "build_dir", fallback=".pio/build"))
    envs = args.env or (all_envs if args.all else default_envs)
    unknown = [e for e in envs if e not in all_envs]
    if unknown:
        print(f"unknown env(s): {', '.join(unknown)}", file=sys.stderr)
        return 2
    if args.log_dir:
        LOGDIR = os.path.abspath(args.log_dir)
    os.makedirs(LOGDIR, exist_ok=True)

    SKETCH_OF.update(env_sketches())
    t0 = time.monotonic()
    results = {}

    def done(r):
        results[r["env"]] = r
        print(f"[{len(results):2d}/{len(envs)}] {'PASS' if r['ok'] else 'FAIL'} {r['env']} ({r['secs']:.0f} s)",
              file=sys.stderr, flush=True)

    first, *rest = interleave(envs)
    done(build(first))  # alone: it may have to install the platform and toolchain
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for fut in as_completed([pool.submit(build, e) for e in rest]):
            done(fut.result())
    total = time.monotonic() - t0

    rows = [results[e] for e in envs]
    hdr = ("env", "result", "time", "flash", "RAM", "first error / note")
    out = []
    for r in rows:
        flash = f"{r['flash']/1024:.0f} KiB ({100*r['flash']/r['flash_max']:.0f}%)" if r["flash"] else "-"
        ram = f"{r['ram']/1024:.0f} KiB" if r["ram"] else "-"
        out.append((r["env"], "PASS" if r["ok"] else "FAIL", f"{r['secs']:.0f} s", flash, ram, r["error"]))
    if args.markdown:
        print("| " + " | ".join(hdr) + " |")
        print("|" + "---|" * len(hdr))
        for row in out:
            print("| " + " | ".join(c.replace("|", "\\|") for c in row) + " |")
    else:
        w = [max(len(str(x[i])) for x in out + [hdr]) for i in range(len(hdr) - 1)]
        print("  ".join(h.ljust(w[i]) for i, h in enumerate(hdr[:-1])) + "  " + hdr[-1])
        for row in out:
            print("  ".join(str(c).ljust(w[i]) for i, c in enumerate(row[:-1])) + "  " + row[-1])
    npass = sum(r["ok"] for r in rows)
    print(f"\n{npass}/{len(rows)} passed, {len(rows) - npass} failed, wall time {total/60:.1f} min, {args.jobs} workers")
    full = [(r["env"], 100 * r["flash"] / r["flash_max"]) for r in rows
            if r["flash"] and r["flash_max"] and 100 * r["flash"] / r["flash_max"] > args.flash_warn]
    if full:
        print(f"Warning: above {args.flash_warn:g}% of the app partition: "
              + ", ".join(f"{e} ({p:.1f}%)" for e, p in full))
    return 0 if npass == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
