# PlatformIO pre-script: refuse to upload unless an environment variable allows it.
#
# For envs that target hardware which must not be flashed by accident (e.g. a DMXNow
# transmitter in use). The env sets `custom_upload_guard = <VARNAME>`; uploading then requires
# <VARNAME>=yes in the environment, e.g.
#     DMX_FLASH_TRANSMITTER=yes pio run -e dmxnow-transmitter -t upload
# Building is never blocked. Set custom_upload_guard in platformio_local.ini for your own boards.
import os

Import("env")  # noqa: F821  (provided by SCons)

var = env.GetProjectOption("custom_upload_guard", "")  # noqa: F821
targets = set(COMMAND_LINE_TARGETS)  # noqa: F821
if var and targets & {"upload", "uploadfs", "erase", "upload_monitor"}:
    if os.environ.get(var) != "yes":
        raise SystemExit(f"upload_guard: refusing to upload env '{env['PIOENV']}': "  # noqa: F821
                         f"set {var}=yes to confirm")
