#!/usr/bin/env python3
"""arm9 engine work: the extra autoload block (code of asm/*.s, then relocated strings) and the patches that use it.

    code = Arm9(decompressed arm9)
    code.string(0x0206xxxx, b"text")   put a NUL-ended string in the block and point every pointer to the old one at it
    code.finish()                      the decompressed arm9 with the block appended

The block is a third autoload entry: crt0 copies it to BASE (the end of .bss) at boot and the main arena starts
after it, so nothing else can own that RAM. Notes: docs/re/text-engine.md."""
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASM = ["vwf.s", "log.s", "preview.s", "keys.s", "banner.s"]
RAM = 0x02000000
BASE = 0x02134320  # end of .bss in the dump = its main arena start
PARAMS = 0xBA0  # module params: autoload list start, end, autoload data start, .bss start, .bss end
LIST = 0x6CEC0  # the dump's autoload list, at the end of the image
ARENA_LO = 0x4F0B4  # literal in OS_GetInitArenaLo
NOP = 0xE1A00000

STRCPY = 0x02059ADC

# address: (the dump's word, what replaces it: a word, or ("bl"|"b", label or address))
PATCHES = {
    # every glyph advances by its own width: the width of one, of a string, and drawing one
    0x02001F48: (0xE3A0100C, ("b", "glyph_width")),
    0x020023DC: (0xE92D43F8, ("b", "string_width")),
    0x02001DDC: (0xE92D4FF0, ("b", "draw_string")),
    # messages the build split over pages: the log and the read flags (asm/log.s)
    0x0200AF88: (0xEB0028F9, ("bl", "log_page")),
    0x0200AFA4: (0xEB00389E, ("bl", "page_read")),
    0x02015448: (0xEBFFFC7E, ("bl", "log_seek")),
    0x020154C4: (0xEBFFFC5F, ("bl", "log_present")),
    # message characters: ASCII is typed twice as fast
    0x02017FC8: (0xEBFFC01D, ("bl", "char_width")),
    # message preview: single bytes stay single bytes (were padded to two)
    0x02015B94: (0xE2844002, 0xE2844001),
    0x02015BFC: (0xE2844002, 0xE2844001),
    0x02015C70: (0xE2844002, 0xE2844001),
    0x02015CD8: (0xE2844002, 0xE2844001),
    0x02015D7C: (0xE7C71004, ("bl", "preview_put")),
    0x02015D80: (0xE2840001, NOP),
    0x02015D84: (0xE2844002, NOP),
    0x02015D88: (0xE7C72000, NOP),
    0x02015D94: (0xE28DD0A0, ("bl", "preview_end")),  # and it ends after a whole word (asm/preview.s)
    # strings centred by byte length: sound room list (2), its track numbers and the monitor (2), side-story subject
    0x02037CE4: (0xEB008775, ("bl", "six_pixels")),
    0x02037D40: (0xEB00875E, ("bl", "six_pixels")),
    0x02037E54: (0xEB008719, ("bl", "six_pixels")),
    0x02038154: (0xEB008659, ("bl", "six_pixels")),
    0x02038158: (0xE3A0100D, 0xE3A0100C),  # was 6.5 px a byte
    0x020381A4: (0xEB008645, ("bl", "six_pixels")),
    0x020381A8: (0xE3A0100D, 0xE3A0100C),
    0x0203A1E4: (0xEB007E35, ("bl", "six_pixels")),
    0x0203A1E8: (0xE3A0100D, 0xE3A0100C),
    # pop-up window: as wide as its widest line, the last one included
    0x0200897C: (0xE2890C01, ("b", "last_line")),
    # logic diagram: frames and lists sized in 12 px cells, two bytes each
    0x020249E0: (0xEB00D436, ("bl", "frame_bytes")),
    0x020207C0: (0xEB00E4BE, ("bl", "cell_bytes")),
    0x02026644: (0xEB00CD1D, ("bl", "cell_bytes")),
    # given name before surname: save slot, side-story subject, name confirmation
    0x0202D2A0: (0xE1A02008, 0xE2882020),  # add r2, r8, #0x20
    0x0202D2A4: (0xE2883020, 0xE1A03008),  # mov r3, r8
    0x0203A1C0: (0xE28D205C, 0xE28D203C),
    0x0203A1C4: (0xE28D303C, 0xE28D305C),
    0x0202E450: (0xE3A00008, 0xE3A00009),
    0x0202E470: (0xE3A00009, 0xE3A00008),
    # the names of a new game were written byte by byte: copy the default-name strings (arm9:6b100 and 6b114) instead
    0x02015E5C: (0xE3A02043, 0xE59F0040),  # ldr r0, =020c18d4 (surname)
    0x02015E60: (0xE3E0306A, 0xE59F1010),  # ldr r1, [02015e78]
    0x02015E64: (0xE59F0040, ("bl", STRCPY)),
    0x02015E68: (0xE2831002, 0xE59F0038),  # ldr r0, =020c18f4 (given name)
    0x02015E6C: (0xE5C03320, 0xE59F1008),  # ldr r1, [02015e7c]
    0x02015E70: (0xE5C01321, ("bl", STRCPY)),
    0x02015E74: (0xE243100B, 0xE8BD8008),  # pop {r3, pc}
    0x02015E78: (0xE5C01322, 0x0206B100),
    0x02015E7C: (0xE5C02323, 0x0206B114),
    # keyword word, reading and note getters: an unknown id (f500 in the opening and episode 0) left the caller's stack
    # buffer as it was, which now holds text. Start with an empty string; the table is never empty, so its check can go.
    0x0201E45C: (0xE3520000, 0xE5C13000),  # strb r3, [r1]
    0x0201E460: (0xD8BD8008, 0xE1A00000),
    0x0201E578: (0xE3520000, 0xE5C13000),
    0x0201E57C: (0xD8BD8008, 0xE1A00000),
    0x0201E5E4: (0xE3520000, 0xE5C13000),
    0x0201E5E8: (0xD8BD8008, 0xE1A00000),
    # name entry: 8 cells of 11 px (were 5 of 18), whatever length the caller asks for
    0x0202B6C4: (0xE3500000, 0xE3A00008),  # mov r0, #8
    0x0202B6C8: (0xDA000001, 0xE59F1028),  # ldr r1, [pc, #0x28]: the name-entry block
    0x0202B6CC: (0xE3500010, 0xE1C100B6),  # strh r0, [r1, #6]
    0x0202B6D0: (0xBA000004, 0xE3A00001),  # mov r0, #1
    0x0202B6D4: (0xE59F001C, 0xE12FFF1E),  # bx lr
    0x02028514: (0xE0910140, 0xE09100C0),  # touched cell = x / 11: asr #1 and its multiplier
    0x02029178: (0x38E38E39, 0x2E8BA2E9),
    0x0202A200: (0xE2882007, 0xE2882003),  # cursor under a letter instead of a kanji
    0x0202A28C: (0xE2888012, 0xE288800B),
    0x0202B108: (0xE2888012, 0xE288800B),  # the same cells behind the three pop-ups
    0x0202B2A8: (0xE2855012, 0xE285500B),
    0x0202B428: (0xE2888012, 0xE288800B),
    # "default" copied the string over the cells: right for double bytes only
    0x02027D74: (0xEB00C758, ("bl", "name_cells")),
    0x02027D78: (0xE59F0018, NOP),
    0x02027D7C: (0xEB00C74F, NOP),
    0x02027D84: (0xE1A000A0, NOP),
    # name entry opens on the letters page
    0x020293FC: (0xE5C13002, 0xE3A02002),  # mov r2, #2
    0x0202941C: (0xE5C13002, 0xE5C12002),  # strb r2, [r1, #2]
    0x0202AA14: (0xEBFF74E7, ("bl", "key_draw")),  # its letters in the middle of the cursor (asm/keys.s)
    # the F.O.A.F. File banner shows its whole text, not 30 letters (asm/banner.s)
    0x0200A3E4: (0xEB013DB5, ("bl", "banner_keep")),
    0x0200A318: (0xEBFFF6C8, ("bl", "banner_draw")),
}


def letters():
    """The name entry's letters page: 8 rows of 10 three-byte keys, one byte a letter, capitals first."""
    empty = "\u3000".encode("cp932") + b"\0"
    rows = ["ABCDEFGHIJ", "KLMNOPQRST", "UVWXYZ", "abcdefghij", "klmnopqrst", "uvwxyz", "1234567890", "-'."]
    return b"".join(b"".join(c.encode() + b"\0\0" for c in row) + empty * (10 - len(row)) for row in rows)


# address: (first bytes in the dump, what replaces them)
DATA = {
    0x02068BE4: ("１".encode("cp932"), letters()),
    0x0206AC40: ("＊".encode("cp932"), b"*\0"),  # an empty name cell
    0x0206B11C: (b"\x81\x40\0\0", b" \0"),  # between the names in their confirmation
    0x0206B888: (b"%s%s\0", b"%s %s\0"),  # a side story's subject when it is the player
}


def assemble(names=tuple(ASM)):
    """The hook code at BASE and its label addresses."""
    import keystone
    source = "\n".join((ROOT / "asm" / name).read_text(encoding="utf-8") for name in names)
    lines = [line.split("@")[0].strip() for line in source.splitlines()]
    labels = [line[:-1] for line in lines if line.endswith(":")] + \
             [line.split(":")[0] for line in lines if ": .word" in line]
    # keystone has no symbol table: read each label's address back from a .word list after the code
    lines += [f".word {label}" for label in labels]
    ks = keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM)
    blob = bytes(ks.asm("\n".join(line for line in lines if line), BASE)[0])
    size = len(blob) - 4 * len(labels)
    where = dict(zip(labels, struct.unpack_from(f"<{len(labels)}I", blob, size)))
    return blob[:size], where


def branch(kind, source, target):
    return (0xEB000000 if kind == "bl" else 0xEA000000) | ((target - source - 8) >> 2 & 0xFFFFFF)


class Arm9:
    def __init__(self, raw):
        self.raw = bytearray(raw)
        self.block, self.labels = assemble()
        self.block = bytearray(self.block)
        for address, (old, new) in PATCHES.items():
            word = struct.unpack_from("<I", self.raw, address - RAM)[0]
            if word != old:
                raise ValueError(f"{address:08x} holds {word:08x}, expected {old:08x}")
            if isinstance(new, tuple):
                new = branch(new[0], address, self.labels.get(new[1], new[1]))
            struct.pack_into("<I", self.raw, address - RAM, new)
        for address, (old, new) in DATA.items():
            at = address - RAM
            if self.raw[at:at + len(old)] != old:
                raise ValueError(f"{address:08x} does not hold the dump's data")
            self.raw[at:at + len(new)] = new

    def pointers(self, address):
        """Offsets of every aligned word of the dump's image that equals an address."""
        want, out, at = struct.pack("<I", address), [], -1
        while (at := self.raw.find(want, at + 1)) >= 0:
            if at % 4 == 0:
                out.append(at)
        return out

    def append(self, data):
        self.block += bytes(-len(self.block) % 4)
        address = BASE + len(self.block)
        self.block += data
        return address

    def string(self, address, data):
        slots = self.pointers(address)
        if not slots:
            raise ValueError(f"no pointer to {address:08x}: the string can only be rewritten in place")
        new = self.append(data + b"\0")
        for at in slots:
            struct.pack_into("<I", self.raw, at, new)
        return new

    def finish(self):
        block = bytes(self.block) + bytes(-len(self.block) % 32)
        start, end = struct.unpack_from("<II", self.raw, PARAMS)
        if (start, end) != (RAM + LIST, RAM + len(self.raw)):
            raise ValueError("the autoload list is not at the end of the image")
        entries = bytes(self.raw[LIST:]) + struct.pack("<3I", BASE, len(block), 0)
        out = self.raw[:LIST] + block + entries
        struct.pack_into("<II", out, PARAMS, start + len(block), start + len(block) + len(entries))
        if struct.unpack_from("<I", out, ARENA_LO)[0] != BASE:
            raise ValueError("arena start literal moved")
        struct.pack_into("<I", out, ARENA_LO, BASE + len(block))
        return bytes(out)


if __name__ == "__main__":
    code, where = assemble()
    print(len(code), "bytes")
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    names = {v: k for k, v in where.items()}
    for ins in md.disasm(code, BASE):
        if ins.address in names:
            print(f"{names[ins.address]}:")
        print(f"  {ins.address:08x} {ins.mnemonic} {ins.op_str}")
