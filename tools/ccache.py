# PlatformIO pre-script: compile through ccache when it is installed.
#
# PlatformIO's own build_cache_dir only helps when the *same* env is rebuilt (its key
# includes the env's output path). ccache keys on compiler input and flags instead, so the
# Arduino core and library objects that every env in the matrix shares are compiled once.
#
# Must be a *pre* script that prefixes the compile command templates: the library,
# framework and sketch builders run in SCons environments cloned before post-scripts run,
# and the platform script sets CC/CXX after pre-scripts, so wrapping $CC/$CXX does not work.
# Linking is left alone (ccache cannot cache it).
#
# Paths are made relative to the project (base_dir) and the working directory is not
# hashed, so env-specific build directories do not cause misses. DMX_NO_CCACHE=1 disables.
import os
import shutil

Import("env")  # noqa: F821  (provided by SCons)

if shutil.which("ccache") and os.environ.get("DMX_NO_CCACHE") != "1":
    env["ENV"]["CCACHE_BASEDIR"] = env.subst("$PROJECT_DIR")  # noqa: F821
    env["ENV"]["CCACHE_NOHASHDIR"] = "1"  # noqa: F821
    env["ENV"]["CCACHE_DIR"] = os.environ.get(  # noqa: F821
        "CCACHE_DIR", os.path.join(os.path.expanduser("~"), ".cache", "ccache"))
    for com in ("CCCOM", "CXXCOM", "ASPPCOM"):
        if com in env and not str(env[com]).startswith("ccache "):  # noqa: F821
            env[com] = "ccache " + env[com]  # noqa: F821
