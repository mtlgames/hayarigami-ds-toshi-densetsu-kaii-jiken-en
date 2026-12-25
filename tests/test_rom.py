"""The dump in rom/ is the supported one: right game code and the hash in rom.sha1. Skips when rom/ is absent."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom

ROM = ROOT / "rom" / "hayarigami.nds"


@pytest.mark.skipif(not ROM.exists(), reason="no dump in rom/")
def test_dump_is_supported():
    with open(ROM, "rb") as f:
        assert f.read(0x10)[0x0C:0x10] == b"C4IJ"
    check_rom.check()
