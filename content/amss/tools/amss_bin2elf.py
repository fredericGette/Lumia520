"""Rebuild a loadable Hexagon ELF from a modem carve-out dump.

usage: amss_bin2elf.py dump.bin base_hex stock.mbn out.elf

Program headers (plaintext) come from the stock .mbn, bytes come from the dump,
so writable data holds run-time values. RAM used outside the .mbn segments
(heap, padding) is added as RW segments at virtual = physical.
"""
import re, struct, sys
PAGE = 0x1000
dump = open(sys.argv[1], 'rb').read(); base = int(sys.argv[2], 16)
mbn = open(sys.argv[3], 'rb').read(); top = base + len(dump)
eh = struct.unpack_from('<16sHHIIIIIHHHHHH', mbn)
assert eh[0][:5] == b'\x7fELF\x01' and eh[2] == 164, 'not a Hexagon ELF32'
segs = []
for i in range(eh[10]):
    t, off, va, pa, fsz, msz, fl, al = struct.unpack_from('<8I', mbn, eh[5] + i * eh[9])
    if t != 1 or not msz or (fl >> 24) & 7 == 2:   # skip empty and hash segments
        continue
    assert base <= pa and pa + msz <= top, 'segment outside of the dump'
    segs.append((va, pa, msz, fl & 7, 'mbn'))
# Non-zero RAM outside the segments, by page-aligned runs
rest = bytearray(dump)
for va, pa, n, _, _ in segs:
    rest[pa - base:pa - base + n] = bytes(n)
print('non-zero bytes outside the .mbn segments:', len(rest) - rest.count(0))
used = sorted((pa - base, pa - base + n) for _, pa, n, _, _ in segs)
gaps, pos = [], 0
for a, b in used + [(len(dump), len(dump))]:
    if a > pos: gaps.append((pos, a))
    pos = max(pos, b)
for a, b in gaps:
    g = rest[a:b]
    if g.count(0) == len(g): continue
    first = len(g) - len(g.lstrip(b'\0')); last = len(g.rstrip(b'\0'))
    s = max(a, (a + first) & ~(PAGE - 1)); e = min(b, (a + last + PAGE - 1) & ~(PAGE - 1))
    segs.append((base + s, base + s, e - s, 6, 'extra nz=%d' % (e - s - dump[s:e].count(0))))
segs.sort()
for x, y in zip(segs, segs[1:]):
    assert x[0] + x[2] <= y[0], 'virtual overlap %08X %08X' % (x[0], y[0])
out = bytearray(struct.pack('<16sHHIIIIIHHHHHH', eh[0], 2, 164, 1, eh[4], 52, 0, eh[7], 52, 32, len(segs), 40, 0, 0))
body = bytearray(); hdr = PAGE
assert 52 + 32 * len(segs) <= hdr
for va, pa, n, fl, tag in segs:
    body += bytes((va - hdr - len(body)) % PAGE)   # offset congruent to va
    out += struct.pack('<8I', 1, hdr + len(body), va, pa, n, n, fl, PAGE)
    body += dump[pa - base:pa - base + n]
    print('va %08X pa %08X size %07X %s%s%s %s' % (va, pa, n, 'R' if fl&4 else '-', 'W' if fl&2 else '-', 'X' if fl&1 else '-', tag))
out += bytes(hdr - len(out)); out += body
open(sys.argv[4], 'xb').write(out)
print('entry %08X, %d bytes -> %s' % (eh[4], len(out), sys.argv[4]))
