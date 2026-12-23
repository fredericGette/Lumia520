"""Rebuild a loadable Hexagon ELF from an ADSP carve-out dump.

usage: adsp_bin2elf.py adsp-lpass.bin qcadsp8930.mbn out.elf

The program headers (plaintext) come from the stock .mbn; the bytes come from
the dump, so data/BSS hold their run-time values. The RAM after the BSS (heap)
is added as a RW segment. Bytes past DEFAULT_PHYSPOOL (0x1200000) are Windows
memory, not ADSP, and are left out.
"""
import struct, sys

BASE, POOL, PAGE = 0x8DA00000, 0x1200000, 0x1000
dump = open(sys.argv[1], 'rb').read()
mbn = open(sys.argv[2], 'rb').read()
up = lambda x: (x + PAGE - 1) & ~(PAGE - 1)

eh = struct.unpack_from('<16sHHIIIIIHHHHHH', mbn)
assert eh[0][:5] == b'\x7fELF\x01' and eh[2] == 164, 'not a Hexagon ELF32'
segs = []
for i in range(eh[10]):
    t, off, va, pa, fsz, msz, fl, al = struct.unpack_from('<8I', mbn, eh[5] + i * eh[9])
    # PT_LOAD inside the image, minus the hash segment (Qualcomm type bits 24-26 = 2)
    if t == 1 and BASE <= pa < BASE + POOL and (fl >> 24) & 7 != 2:
        segs.append((va, pa, up(msz), fl & 7))
delta = segs[0][0] - segs[0][1]
assert all(va - pa == delta for va, pa, _, _ in segs)
end = max(pa + n for _, pa, n, _ in segs)
segs.append((end + delta, end, BASE + POOL - end, 6))

covered = bytearray(dump[:POOL])
for _, pa, n, _ in segs:
    covered[pa - BASE:pa - BASE + n] = bytes(n)
print('non-zero bytes of the pool left outside the segments:', POOL - covered.count(0))

entry = eh[4] + delta
out = bytearray(struct.pack('<16sHHIIIIIHHHHHH', eh[0], 2, 164, 1, entry, 52, 0, eh[7],
                            52, 32, len(segs), 40, 0, 0))
off = PAGE
for va, pa, n, fl in segs:
    out += struct.pack('<8I', 1, off, va, pa, n, n, fl, PAGE)
    print('va %08X pa %08X size %07X flags %d' % (va, pa, n, fl))
    off += n
out += bytes(PAGE - len(out))
for _, pa, n, _ in segs:
    out += dump[pa - BASE:pa - BASE + n]
open(sys.argv[3], 'wb').write(out)
print('entry %08X, %d bytes -> %s' % (entry, len(out), sys.argv[3]))
