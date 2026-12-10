#!/usr/bin/env python3
"""Patch the engineering SBL3 to add a Boot ROM (0x0-0x20000) dump region.

SBL3's download mode writes one .BIN per entry of its "memory debug" region list
to the microSD card (boot_ram_dumps_to_sd_card -> boot_process_sd_dumps). The
region list is built by dload_mem_debug_target_init() from a static table plus a
few hardcoded dload_debug_add_region() calls.

The static table cannot express address 0x0 because its loop terminates on
`entry.addr == 0`.  However one of the hardcoded regions is an expendable
172-byte "CPU register" snapshot:

    dload_debug_add_region(1, 0x2E02FF54, 0xAC, "CPU registers", "CPU_REG.BIN")

This script rewrites that call into the Boot ROM region:

    dload_debug_add_region(1, 0x0, 0x20000, "Boot ROM", "BOOTROM.BIN")

boot_process_sd_dumps() already special-cases base == 0 (it byte-copies the first
512 bytes from address 0 and then direct-writes the rest), so dumping 0x0 works.

Offsets are relative to the file image (after the 40-byte header):
    file offset = runtime address - 0x8FF00000 + 0x28
and are for Engineering-SBL3-Lumia-520.bin (collins_engine_8227_integration).

The image is also padded to a 512-byte boundary so it can be raw-written to the
SBL3 partition (sector 0xA000) through the mass-storage interface.

Usage:
    python patch_bootrom.py [--force] <input.bin> <output.bin>

The script refuses (exit code 1, no output file) if the bytes at the patch
offsets are neither the expected original bytes nor the already-patched ones
(wrong SBL3 build), or if the wpi unlock patch is missing at 0x27BD8 (it would
be reverted by flashing the result). --force skips the wpi check only.

<input.bin> is either the engineering SBL3 .bin, or (preferred) a 2 MiB dump of
the current SBL3 partition obtained with `lumiatool read`, so that the wpi
unlock patch (boot_pbl_is_auth_enabled -> always 0, at offset 0x27BD8) is kept.
"""
import struct
import sys
import hashlib

# wpi unlock: boot_pbl_is_auth_enabled() -> MOV R0,#0 (the stock code is LDRB R0,[R0])
WPI_OFFSET = 0x27BD8
WPI_PATCHED = struct.pack("<I", 0xE3A00000)

PATCHES = [
    # (file offset, expected bytes, replacement, description)
    # 1. size argument of the CPU_REG add_region call: 0xAC (172) -> 0x20000 (128 KiB)
    (0x2AC5C, bytes.fromhex("ac20a0e3"), struct.pack("<I", 0xE3A02802),
     "MOV R2,#0xAC -> #0x20000  (region size)"),
    # 2. address argument (literal pool): 0x2E02FF54 -> 0x0
    (0x2ADA8, struct.pack("<I", 0x2E02FF54), struct.pack("<I", 0x00000000),
     "literal 0x2E02FF54 -> 0x0  (region address)"),
    # 3. filename string: "CPU_REG.BIN" -> "BOOTROM.BIN" (both 11 chars)
    (0x2AD8C, b"CPU_REG.BIN\x00", b"BOOTROM.BIN\x00",
     "filename CPU_REG.BIN -> BOOTROM.BIN"),
    # 4. description string: "CPU registers" -> "Boot ROM"
    (0x2AD98, b"CPU registers\x00\x00\x00", b"Boot ROM\x00" + b"\x00" * 7,
     "description CPU registers -> Boot ROM"),
]


def main():
    args = sys.argv[1:]
    force = "--force" in args
    args = [a for a in args if a != "--force"]
    if len(args) != 2:
        print(__doc__)
        sys.exit(1)

    inp, outp = args
    data = bytearray(open(inp, "rb").read())

    # Check everything before changing anything.
    already = 0
    for off, before, after, desc in PATCHES:
        if off + len(before) > len(data):
            print("ERROR: input too short (offset 0x%X)" % off)
            sys.exit(1)
        actual = bytes(data[off:off + len(before)])
        if actual == after:
            already += 1
        elif actual != before:
            print("ERROR: at 0x%06X expected %s, found %s -- wrong SBL3 build?"
                  % (off, before.hex(), actual.hex()))
            print("       Nothing written. Do NOT flash this image.")
            sys.exit(1)

    if data[WPI_OFFSET:WPI_OFFSET + 4] != WPI_PATCHED:
        print("%s: the wpi unlock patch is missing at 0x%X (found %s, expected %s)."
              % ("WARNING" if force else "ERROR", WPI_OFFSET,
                 bytes(data[WPI_OFFSET:WPI_OFFSET + 4]).hex(), WPI_PATCHED.hex()))
        print("       Patch the phone's current SBL3 (lumiatool read), not a fresh"
              " Engineering-SBL3-Lumia-520.bin.")
        if not force:
            print("       Nothing written. Use --force to ignore.")
            sys.exit(1)

    if already == len(PATCHES):
        print("input is already patched; output will be identical (apart from padding)")
    elif already:
        print("NOTE: %d of %d patches were already applied" % (already, len(PATCHES)))

    for off, before, after, desc in PATCHES:
        actual = bytes(data[off:off + len(before)])
        data[off:off + len(before)] = after
        print("[patch] 0x%06X %-38s : %s -> %s" % (off, desc, actual.hex(), after.hex()))

    if len(data) % 512:
        pad = 512 - (len(data) % 512)
        data += b"\xFF" * pad
        print("padded %d byte(s) to a 512-byte boundary (total %d bytes)" % (pad, len(data)))

    open(outp, "wb").write(bytes(data))
    print("wrote %s (%d bytes)" % (outp, len(data)))
    print("sha1: %s" % hashlib.sha1(bytes(data)).hexdigest())


if __name__ == "__main__":
    main()
