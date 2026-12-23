# PlatformIO pre-script: build a sketch folder as the project source dir.
#
# Every env in the umbrella platformio.ini sets `custom_sketch`: a folder name under
# sketches/ (e.g. `neopixel`), or a path relative to the project dir if it contains a '/'
# (e.g. `libs/DMXNow/examples/DMXNow-Transmitter`). Pointing PROJECT_SRC_DIR at that folder keeps each
# sketch an Arduino-IDE style folder while PlatformIO still does its .ino -> .cpp
# conversion (which only looks at the top level of the source dir).
import os

Import("env")  # noqa: F821  (provided by SCons)

sketch = env.GetProjectOption("custom_sketch", "")  # noqa: F821
if sketch:
    base = env.subst("$PROJECT_DIR")  # noqa: F821
    path = os.path.join(base, sketch) if "/" in sketch else os.path.join(base, "sketches", sketch)
    if not os.path.isdir(path):
        raise SystemExit(f"select_sketch.py: custom_sketch '{sketch}' not found at {path}")
    env.Replace(PROJECT_SRC_DIR=path)  # noqa: F821
