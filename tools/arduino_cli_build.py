#!/usr/bin/env python3
"""Build the sketches with the Arduino CLI, the way an Arduino IDE user builds them.

    tools/arduino_cli_build.py --setup                 # install core + libraries (pinned profile)
    tools/arduino_cli_build.py                         # build every target, pinned profile
    tools/arduino_cli_build.py --profile latest --setup
    tools/arduino_cli_build.py --profile latest        # newest core and libraries
    tools/arduino_cli_build.py --profile core3 --setup # Arduino core 3.3
    tools/arduino_cli_build.py -t neopixel -t candle   # some targets only
    tools/arduino_cli_build.py --library DMXNow        # one library's examples, and sketches using it
    tools/arduino_cli_build.py --markdown              # table as Markdown
    tools/arduino_cli_build.py --prune                 # delete each build folder once it has built

Targets and profiles are in tools/arduino_cli.json: each target is a sketch folder on the Arduino
board entry (FQBN) its default board is written for, with the board menu options the getting-started
guides name. Profiles:
  pinned  the core and library versions PlatformIO uses (platformio.ini [esp32]: core 4.0); must pass.
  core3   Arduino core 3.3 (platformio-core3.ini), still supported, same libraries; must pass.
  latest  the newest core and libraries, as a new Arduino IDE user gets them today.

What it checks that the PlatformIO matrix does not: the Arduino builder (.ino preprocessing,
library discovery by header name, the flat library layout as a ZIP install gives it), the real board
entries (pins, board macros, default partition scheme and size limit), and the core and library
versions an IDE user installs. The four libraries of this project come from libs/ as they are
(--library), which is what a ZIP install gives; the third-party libraries come from Library Manager.

Each profile has its own Arduino CLI data and sketchbook directories under $DMX_ARDUINO_CLI_DIR
(default ~/.cache/dmx-gadgets/arduino-cli/<profile>), shared by all checkouts and worktrees; an
existing Arduino IDE installation is neither used nor changed. Downloads are shared between
profiles. Build folders: .arduino/build/<profile>/<target> (incremental across runs; --prune deletes
each one after a successful build, for small disks).
Logs: logs/arduino-cli/<profile>/<target>.log (or --log-dir).

Targets build one after another (the Arduino CLI uses all cores for one sketch; --jobs limits
that). Setup steps download files; a step that fails is tried again, five times in all over about 4
minutes, since the servers sometimes answer "503 Service Unavailable" for a moment. Exit status is
non-zero if a target failed or a setup step failed.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "tools", "arduino_cli.json")
BASE = os.environ.get("DMX_ARDUINO_CLI_DIR") or os.path.expanduser("~/.cache/dmx-gadgets/arduino-cli")
WARN_PCT = 90
WLED_SLOT = 1536 * 1024   # app partition of WLED's 4 MB layout: gadgets should fit, to be installed from WLED
SETUP_RETRY_WAITS = (15, 30, 60, 120)  # seconds before each new try of a setup step


def load_config():
    with open(CONFIG) as f:
        return json.load(f)


def profile_config_file(cfg, profile):
    """Write the profile's arduino-cli.yaml (directories, Boards Manager URL) and return its path."""
    pdir = os.path.join(BASE, profile)
    os.makedirs(pdir, exist_ok=True)
    path = os.path.join(pdir, "arduino-cli.yaml")
    text = (
        "board_manager:\n"
        "  additional_urls:\n"
        f"    - {cfg['board_manager_url']}\n"
        "directories:\n"
        f"  data: {os.path.join(pdir, 'data')}\n"
        f"  user: {os.path.join(pdir, 'user')}\n"
        f"  downloads: {os.path.join(BASE, 'downloads')}\n"
        "build_cache:\n"
        f"  path: {os.path.join(pdir, 'build-cache')}\n"
        "library:\n"
        "  enable_unsafe_install: false\n"
        "updater:\n"
        "  enable_notification: false\n"
    )
    old = open(path).read() if os.path.exists(path) else None
    if old != text:
        with open(path, "w") as f:
            f.write(text)
    return path


def cli(conf, *args, capture=True):
    cmd = ["arduino-cli", "--config-file", conf, *args]
    if capture:
        return subprocess.run(cmd, capture_output=True, text=True)
    return subprocess.run(cmd)


def setup(cfg, profile, conf) -> int:
    prof = cfg["profiles"][profile]
    core = prof["core"]
    steps = [["core", "update-index"], ["core", "install", core]]
    if "@" not in core:
        steps.append(["core", "upgrade", core])
    steps.append(["lib", "update-index"])
    for lib in prof["libraries"]:
        steps.append(["lib", "install", lib])
    if any("@" not in lib for lib in prof["libraries"]):
        steps.append(["lib", "upgrade"])
    for step in steps:
        name = f"arduino-cli {' '.join(step)}"
        for wait in (*SETUP_RETRY_WAITS, None):
            print(f"$ {name}", file=sys.stderr, flush=True)
            if cli(conf, *step, capture=False).returncode == 0:
                break
            if wait is None:
                print(f"setup failed: {name}", file=sys.stderr)
                return 1
            print(f"setup step failed, trying again in {wait} s: {name}", file=sys.stderr, flush=True)
            time.sleep(wait)
    return 0


def installed_versions(conf):
    """'esp32:esp32 3.3.13', 'NimBLE-Arduino 2.6.0', ... for the report."""
    out = []
    p = cli(conf, "core", "list", "--json")
    if p.returncode == 0:
        data = json.loads(p.stdout or "{}")
        for plat in data.get("platforms", []):
            out.append(f"{plat.get('id')} {plat.get('installed_version')}")
    p = cli(conf, "lib", "list", "--json")
    if p.returncode == 0:
        data = json.loads(p.stdout or "{}")
        libs = data.get("installed_libraries", [])
        out += sorted(f"{lib['library']['name']} {lib['library'].get('version', '?')}" for lib in libs)
    return out


def first_error(log: str) -> str:
    for pat in (r"error: .*", r"Error: .*", r"undefined reference to .*", r"Sketch too big.*",
                r"text section exceeds available space.*"):
        m = re.search(r"^(\S*?:\d+:\d+: )?" + pat, log, re.M)
        if m:
            line = m.group(0).replace(ROOT + "/", "")
            return line[:160]
    return "(no error line found; see log)"


def build(cfg, conf, profile, target, logdir, jobs, prune=False):
    name = target["name"]
    if target.get("skip"):
        return {"name": name, "result": "SKIP", "secs": 0, "flash": None, "flash_max": None,
                "ram": None, "error": target["skip"]}
    build_path = os.path.join(ROOT, ".arduino", "build", profile, name)
    cmd = ["compile", "--fqbn", target["fqbn"], "--build-path", build_path, "--json"]
    for lib in cfg["project_libraries"]:
        cmd += ["--library", os.path.join(ROOT, lib)]
    if jobs:
        cmd += ["--jobs", str(jobs)]
    cmd.append(os.path.join(ROOT, target["sketch"]))
    t0 = time.monotonic()
    p = cli(conf, *cmd)
    dt = time.monotonic() - t0
    res = {}
    for stream in (p.stdout, p.stderr):  # the JSON result is on stderr when the CLI itself fails
        try:
            res = json.loads(stream)
            break
        except json.JSONDecodeError:
            pass
    log = (f"$ arduino-cli {' '.join(cmd)}\n\n" + res.get("compiler_out", "") + res.get("compiler_err", "")
           + (p.stdout + p.stderr if not res else "") + (res.get("error", "") or ""))
    used = (res.get("builder_result") or {}).get("used_libraries") or []
    if used:
        log += "\nLibraries used (library discovery):\n" + "".join(
            f"  {lib.get('name')} {lib.get('version', '')} {lib.get('install_dir', '')}\n" for lib in used)
    with open(os.path.join(logdir, f"{name}.log"), "w") as f:
        f.write(log)
    ok = p.returncode == 0 and res.get("success", False)
    if ok and prune:
        shutil.rmtree(build_path, ignore_errors=True)
    sizes = {s.get("name"): s for s in (res.get("builder_result") or {}).get("executable_sections_size") or []}
    text = sizes.get("text", {})
    data = sizes.get("data", {})
    flash, flash_max = text.get("size"), text.get("max_size")
    return {
        "name": name,
        "result": "PASS" if ok else "FAIL",
        "secs": dt,
        "flash": flash,
        "flash_max": flash_max,
        "ram": data.get("size"),
        "error": "" if ok else (first_error(log) if res.get("compiler_err") or not res.get("error")
                                else res["error"].replace(ROOT + "/", "")[:160]),
    }


def main() -> int:
    cfg = load_config()
    names = [t["name"] for t in cfg["targets"]]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", choices=sorted(cfg["profiles"]), default="pinned")
    ap.add_argument("--setup", action="store_true",
                    help="install or update the profile's core and libraries (network), then build")
    ap.add_argument("--setup-only", action="store_true", help="--setup, without building")
    ap.add_argument("-t", "--target", action="append", help="target to build (repeatable)")
    ap.add_argument("--library", choices=sorted(cfg["library_targets"]),
                    help="build the targets that check this library (library_targets in the JSON file)")
    ap.add_argument("-j", "--jobs", type=int, default=0, help="parallel compile jobs per sketch (0 = all cores)")
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--log-dir", help="per-target logs go here (default logs/arduino-cli/<profile>)")
    ap.add_argument("--prune", action="store_true",
                    help="delete each target's build folder after a successful build (saves disk space)")
    args = ap.parse_args()

    if not shutil.which("arduino-cli"):
        print("arduino-cli not found on PATH (https://arduino.github.io/arduino-cli/latest/installation/)",
              file=sys.stderr)
        return 2
    targets = (args.target or []) + (cfg["library_targets"][args.library] if args.library else []) or names
    unknown = [t for t in targets if t not in names]
    if unknown:
        print(f"unknown target(s): {', '.join(unknown)}; known: {', '.join(names)}", file=sys.stderr)
        return 2

    conf = profile_config_file(cfg, args.profile)
    if args.setup or args.setup_only:
        if setup(cfg, args.profile, conf):
            return 1
        if args.setup_only:
            return 0
    versions = installed_versions(conf)
    if not any(v.startswith("esp32:esp32 ") for v in versions):
        print(f"profile '{args.profile}' has no ESP32 core installed: run with --setup first", file=sys.stderr)
        return 2

    logdir = os.path.abspath(args.log_dir or os.path.join(ROOT, "logs", "arduino-cli", args.profile))
    os.makedirs(logdir, exist_ok=True)
    by_name = {t["name"]: t for t in cfg["targets"]}
    t0 = time.monotonic()
    rows = []
    for i, name in enumerate(targets, 1):
        r = build(cfg, conf, args.profile, by_name[name], logdir, args.jobs, args.prune)
        rows.append(r)
        print(f"[{i:2d}/{len(targets)}] {r['result']} {name} ({r['secs']:.0f} s)", file=sys.stderr, flush=True)
    total = time.monotonic() - t0

    hdr = ("target", "board", "result", "time", "flash", "RAM", "note / first error")
    out = []
    warned = 0
    for r in rows:
        note = r["error"]
        flash = "-"
        if r["flash"] and r["flash_max"]:
            pct = 100 * r["flash"] / r["flash_max"]
            flash = f"{r['flash']/1024:.0f} KiB ({pct:.0f}%)"
            if pct >= WARN_PCT and r["result"] == "PASS":
                warned += 1
                note = f"warning: {pct:.1f}% of the app partition"
            elif r["flash"] > WLED_SLOT:
                note = "warning: too large for boards with WLED's partitions (1536 KiB)"
        ram = f"{r['ram']/1024:.0f} KiB" if r["ram"] else "-"
        board = by_name[r["name"]]["fqbn"].removeprefix("esp32:esp32:")
        out.append((r["name"], board, r["result"], f"{r['secs']:.0f} s", flash, ram, note))
    print(f"Arduino CLI build, profile '{args.profile}': " + ", ".join(versions))
    print()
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
    npass = sum(r["result"] == "PASS" for r in rows)
    nfail = sum(r["result"] == "FAIL" for r in rows)
    nskip = len(rows) - npass - nfail
    print(f"\n{npass} passed, {nfail} failed, {nskip} skipped, {warned} above {WARN_PCT}% of the app partition;"
          f" wall time {total/60:.1f} min")
    return 0 if nfail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
