#!/usr/bin/env python3
"""Verify that a BOOTROM.BIN dump is the genuine Qualcomm PBL (Boot ROM).

Checks:
  1. the file is 128 KiB (0x20000) and not all-zero,
  2. the first 8 exception vectors are ARM `B <offset>` branches,
  3. the Qualcomm PBL banner strings are present.

Usage:
    python verify_bootrom.py <BOOTROM.BIN>
"""
import struct
import sys


def decode_arm_branch(w):
    """Return a description if w is an ARM B/BL, else None."""
    if (w >> 25) & 0x7 == 5:  # B / BL
        link = (w >> 24) & 1
        off = w & 0xFFFFFF
        if off & 0x800000:
            off -= 0x1000000
        return ("BL" if link else "B") + " %+d" % (off * 4 + 8)
    return None


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    data = open(sys.argv[1], "rb").read()

    print("size: %d bytes" % len(data))
    if len(data) != 0x20000:
        print("WARNING: expected 0x20000 (128 KiB), got 0x%X" % len(data))

    zero = sum(1 for b in data if b == 0)
    print("zero bytes: %d (%.1f%%)" % (zero, 100.0 * zero / len(data)))
    if zero == len(data):
        print("FAIL: dump is all zero")
        sys.exit(1)

    print("\n=== exception vectors (reset .. FIQ) ===")
    names = ["Reset", "Undef", "SWI", "PrefetchAbort", "DataAbort", "Reserved", "IRQ", "FIQ"]
    ok = True
    for i in range(8):
        w = struct.unpack_from("<I", data, i * 4)[0]
        d = decode_arm_branch(w)
        print("  %-14s 0x%02x: %s" % (names[i], i * 4, d if d else "0x%08x (not a branch!)"))
        if d is None:
            ok = False
    if not ok:
        print("FAIL: not all vectors are ARM branches")
        sys.exit(1)

    print("\n=== PBL banner strings ===")
    banners = [
        b"BOOT ROM VERSION",
        b"QHSUSB VERSION",
        b"QUALCOMM COPYRIGHT",
        b"pbl_auth.c",
        b"pbl_loader.c",
    ]
    all_found = True
    for b in banners:
        found = data.find(b) >= 0
        print("  %-24s : %s" % (b.decode(), "found" if found else "MISSING"))
        all_found = all_found and found
    if all_found:
        print("\nOK: this is the Qualcomm PBL (Boot ROM).")
    else:
        print("\nFAIL: banner strings missing -- not a clean PBL dump.")
        sys.exit(1)


if __name__ == "__main__":
    main()
