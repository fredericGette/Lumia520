#!/usr/bin/env python3
"""
patch_tz.py - disable the PIL "unlock + scrub" in a Lumia 520 TZ image.

tzbsp_pil_unlock_area() (SMC 0x806, sent by qcpil8930 on an image *unload*
and by qccdi8930 before a crash dump) zeroes a running subsystem's memory
before it drops the XPU protection, so the decrypted modem/ADSP/WCNSS image
is never handed back to the apps processor.

The zeroing is selected by a single argument:

    tzbsp_pil_unlock_xpu       (sub_2A000B12) -> tzbsp_subsys_unlock(ch, 0, ...)   no scrub
    tzbsp_pil_unlock_xpu_zero  (sub_2A000B46) -> tzbsp_subsys_unlock(ch, 1, ...)   scrub

In tzbsp_subsys_unlock() the memclr + dcache-flush loop is guarded by that
argument (`... && a2 != 0`); the XPU/blacklist tear-down that actually makes
the region readable runs regardless. On a retail/engineering Lumia 520 the
fuse-gated selector (sub_2A003344) is always false, so a running (state 3)
subsystem always takes the *_zero* variant.

So the whole fix is to turn the one scrub call into a no-scrub call:

    tzbsp_pil_unlock_xpu_zero, at 0x2A000B5C:
        MOVS R1, #1   (01 21)   ->   MOVS R1, #0   (00 21)

i.e. one byte. The XPU tear-down is untouched, so the unlock still makes the
region accessible - it just no longer wipes it first.

This script finds the site by pattern instead of a hard offset, so it also
works if the image is a slightly different revision than the one reversed.
No re-signing is needed: on a wpi-unlocked phone SBL1's HACK shellcode clears
GlobalIsSecurityEnabled and the flashed SBL2 does not authenticate TZ.

Usage:
    python patch_tz.py TZ.img TZ-patched.img
"""
import sys, hashlib, struct

# tzbsp_pil_unlock_xpu_zero, Thumb-2, starting at the BGE target loc_2A000B5C:
#   01 21      MOVS R1, #1      <-- the scrub selector (byte to flip)
#   28 46      MOV  R0, R5
#   02 f0      BL   tzbsp_subsys_unlock  (BL opcode high half; low half varies)
# The no-scrub sibling tzbsp_pil_unlock_xpu has 00 21 28 46 02 f0 at the
# equivalent spot, so match on the surrounding bytes and require the 01.
SCRUB_SITE = bytes.fromhex("01212846")      # MOVS R1,#1 ; MOV R0,R5
NOSCRUB    = bytes.fromhex("00212846")      # MOVS R1,#0 ; MOV R0,R5  (sanity sibling)

LOAD = 0x2A000000
HDR  = 0x28
# documented absolute addresses, used only to cross-check the pattern hit
ADDR_ZERO = 0x2A000B5C
ADDR_NOSCRUB = 0x2A000B28

def addr2off(a):
    return a - LOAD + HDR

def main():
    if len(sys.argv) != 3:
        print(__doc__); sys.exit(1)
    src, dst = sys.argv[1], sys.argv[2]
    data = bytearray(open(src, "rb").read())

    # header sanity
    img_id = struct.unpack_from("<I", data, 0x00)[0]
    load   = struct.unpack_from("<I", data, 0x0C)[0]
    if img_id != 0x19 or load != LOAD:
        print("WARNING: header not the expected TZ (id=0x%X load=0x%X)" % (img_id, load))

    # locate the scrub site
    hits = [i for i in range(len(data) - 4) if data[i:i+4] == SCRUB_SITE]
    exp  = addr2off(ADDR_ZERO)
    if exp in hits:
        off = exp
    elif len(hits) == 1:
        off = hits[0]
        print("note: scrub site at file 0x%X (addr 0x%X), not the documented 0x%X"
              % (off, off - HDR + LOAD, ADDR_ZERO))
    else:
        print("ERROR: expected exactly one scrub site %s; found %d at %s"
              % (SCRUB_SITE.hex(), len(hits), [hex(h) for h in hits]))
        sys.exit(2)

    # cross-check the no-scrub sibling is present too (confirms this is the
    # unlock pair and not a coincidental byte match)
    sib = addr2off(ADDR_NOSCRUB)
    if data[sib:sib+4] != NOSCRUB:
        found = [hex(i - HDR + LOAD) for i in range(len(data)-4) if data[i:i+4] == NOSCRUB]
        print("WARNING: no-scrub sibling not at 0x%X; NOSCRUB bytes seen at %s"
              % (ADDR_NOSCRUB, found))

    print("patch @ file 0x%X (addr 0x%X): %s -> %s"
          % (off, off - HDR + LOAD, data[off:off+4].hex(), NOSCRUB.hex()))
    data[off] = 0x00  # 01 -> 00 : MOVS R1,#1 -> MOVS R1,#0

    open(dst, "wb").write(data)
    print("wrote", dst, "(%d bytes)" % len(data))
    print("src  sha1:", hashlib.sha1(open(src, "rb").read()).hexdigest())
    print("dst  sha1:", hashlib.sha1(bytes(data)).hexdigest())
    # the patched scrub site must now byte-for-byte equal the no-scrub site
    assert data[off:off+4] == NOSCRUB, "post-patch mismatch"
    print("OK: scrub site now identical to the no-scrub variant")

if __name__ == "__main__":
    main()
