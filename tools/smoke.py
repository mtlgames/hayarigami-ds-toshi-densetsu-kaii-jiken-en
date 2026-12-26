"""smoke.py: cold-boot the build to the title screen; exits with emu.py --smoke's own code.

    python -X utf8 tools/smoke.py

emu.py starts the emulator with the stdin it was given itself, and a harness can hand it an invalid one: Windows then
refuses to start anything (WinError 6). This runs the same command with an empty stdin."""
import os
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "emu.py"), "build/hayarigami_en.nds",
                             "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"],
                            cwd=ROOT, stdin=subprocess.DEVNULL).returncode)
