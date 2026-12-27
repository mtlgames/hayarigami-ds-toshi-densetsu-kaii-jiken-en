"""The DS menu title: English in every language slot, right checksum, icon untouched. Skips when rom/ is absent."""
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest
from ndspy import _common

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build

pytestmark = pytest.mark.skipif(not build.ROM.exists(), reason="no dump in rom/")


def crc(banner):
    return struct.unpack_from("<H", banner, 2)[0], _common.crc16(banner[0x20:0x840])


def test_menu_title():
    old = ndspy.rom.NintendoDSRom(build.ROM.read_bytes()).iconBanner
    assert crc(old)[0] == crc(old)[1]  # the checksum rule holds for the dump
    new = build.english_banner(old)
    assert crc(new)[0] == crc(new)[1]
    assert len(new) == len(old) and new[:2] == old[:2] and new[4:0x240] == old[4:0x240] and new[0x840:] == old[0x840:]
    for slot in range(6):
        text = new[0x240 + slot * 0x100:0x340 + slot * 0x100].decode("utf-16-le").rstrip("\0")
        assert text == build.MENU_TITLE
    assert build.MENU_TITLE.isascii() and build.MENU_TITLE.count("\n") <= 2
