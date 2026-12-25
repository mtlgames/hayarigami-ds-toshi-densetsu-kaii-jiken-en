"""LZ10 compressor that reproduces the dump's own blobs byte for byte.

Greedy longest match of 3..18 bytes, the farthest one of that length, distance 2..4096 (2: VRAM-safe), no end
padding. ndspy.lz10.compress picks other matches, so use this one to write and ndspy.lz10.decompress to read."""


def compress(raw):
    raw = bytes(raw)
    n = len(raw)
    out = bytearray(b"\x10" + n.to_bytes(3, "little"))
    find = raw.find
    p = 0
    while p < n:
        flags_at = len(out)
        out.append(0)
        for bit in range(8):
            if p >= n:
                break
            limit = min(18, n - p)
            at = find(raw[p:p + 3], max(0, p - 4096), p + 1) if limit >= 3 else -1
            if at < 0:
                out.append(raw[p])
                p += 1
                continue
            length = 3
            while length < limit:
                if raw[at + length] == raw[p + length]:  # the farthest match grows in place
                    length += 1
                    continue
                later = find(raw[p:p + length + 1], at + 1, p + length - 1)
                if later < 0:
                    break
                at, length = later, length + 1
            out[flags_at] |= 0x80 >> bit
            disp = p - at - 1
            out.append((length - 3) << 4 | disp >> 8)
            out.append(disp & 0xFF)
            p += length
    return bytes(out)
