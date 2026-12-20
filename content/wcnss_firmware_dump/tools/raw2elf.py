#!/usr/bin/env python3
"""
raw2elf.py - wrap a flat raw memory dump in a minimal ELF so IDA (or any ELF
tool) loads it at the right address, with the right processor and entry point.

Unlike mbn2elf.py (which parses a Qualcomm boot-image header), this takes a
*raw RAM dump* whose file offset 0 corresponds to --base, and emits one RWX
PT_LOAD segment covering the whole file at that virtual address. That is the
faithful representation of a dumped carve-out: file offset N == address base+N.

Built for the decrypted WCNSS/RIVA dump (Documents\\Boot\\WCNSS-riva-decrypted.bin):
the region 0x8F000000-0x8F700000 is identity-mapped, offset 0 holds the ARM
reset vector (B 0x8F001228), and 0x8F001228 is the firmware entry (matches the
stock qcwcnss8930.mbn e_entry).

Usage:
    python raw2elf.py in.bin out.elf --base 0x8F000000 --entry 0x8F001228
    python raw2elf.py in.bin out.elf --base 0x8F000000            # entry = base
"""
import sys, struct, argparse

EM_ARM = 40
PT_LOAD = 1
PF_X, PF_W, PF_R = 1, 2, 4
SHT_NULL, SHT_PROGBITS, SHT_STRTAB = 0, 1, 3
SHF_WRITE, SHF_ALLOC, SHF_EXECINSTR = 1, 2, 4

def build(data, base, entry, machine, flags):
    DATA_OFF = 0x1000                      # p_offset, page-aligned (base%0x1000==0)
    size = len(data)

    shstr = b"\x00.text\x00.shstrtab\x00"
    name_text = shstr.index(b".text")
    name_sh   = shstr.index(b".shstrtab")

    # file plan: [ehdr 52][phdr 32] pad..0x1000 [data] [shstrtab] [shdrs]
    shstr_off = DATA_OFF + size
    shoff     = shstr_off + len(shstr)
    shoff    = (shoff + 3) & ~3             # 4-byte align the section header table

    EHSIZE, PHENTSIZE, SHENTSIZE = 52, 32, 40
    SHNUM, SHSTRNDX = 3, 2

    # ELF header
    e = b"\x7fELF"
    e += bytes([1, 1, 1, 0]) + b"\x00"*8   # 32-bit, LE, v1, SysV ABI, pad
    e += struct.pack("<HHIIIIIHHHHHH",
        2,              # e_type = ET_EXEC
        machine,        # e_machine
        1,              # e_version
        entry,          # e_entry
        EHSIZE,         # e_phoff (phdr right after ehdr)
        shoff,          # e_shoff
        flags,          # e_flags
        EHSIZE, PHENTSIZE, 1,          # e_ehsize, e_phentsize, e_phnum
        SHENTSIZE, SHNUM, SHSTRNDX)    # e_shentsize, e_shnum, e_shstrndx
    assert len(e) == EHSIZE

    # program header: one RWX PT_LOAD covering the whole dump
    ph = struct.pack("<IIIIIIII",
        PT_LOAD, DATA_OFF, base, base, size, size,
        PF_R | PF_W | PF_X, 0x1000)
    assert len(ph) == PHENTSIZE

    # section headers
    sh_null = struct.pack("<IIIIIIIIII", 0,0,0,0,0,0,0,0,0,0)
    sh_text = struct.pack("<IIIIIIIIII",
        name_text, SHT_PROGBITS, SHF_ALLOC | SHF_EXECINSTR | SHF_WRITE,
        base, DATA_OFF, size, 0, 0, 4, 0)
    sh_str = struct.pack("<IIIIIIIIII",
        name_sh, SHT_STRTAB, 0, 0, shstr_off, len(shstr), 0, 0, 1, 0)

    out = bytearray(shoff + 3*SHENTSIZE)
    out[0:EHSIZE] = e
    out[EHSIZE:EHSIZE+PHENTSIZE] = ph
    out[DATA_OFF:DATA_OFF+size] = data
    out[shstr_off:shstr_off+len(shstr)] = shstr
    p = shoff
    for s in (sh_null, sh_text, sh_str):
        out[p:p+SHENTSIZE] = s; p += SHENTSIZE
    return bytes(out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("infile"); ap.add_argument("outfile")
    ap.add_argument("--base",  type=lambda x: int(x,0), required=True)
    ap.add_argument("--entry", type=lambda x: int(x,0), default=None)
    ap.add_argument("--machine", type=lambda x: int(x,0), default=EM_ARM)
    ap.add_argument("--flags", type=lambda x: int(x,0), default=0x05000000)  # EABI v5
    a = ap.parse_args()
    data = open(a.infile, "rb").read()
    entry = a.base if a.entry is None else a.entry
    if not (a.base <= entry < a.base + len(data)):
        print("WARNING: entry 0x%X outside [0x%X, 0x%X)" % (entry, a.base, a.base+len(data)))
    elf = build(data, a.base, entry, a.machine, a.flags)
    open(a.outfile, "wb").write(elf)
    print("wrote %s  (%d bytes)" % (a.outfile, len(elf)))
    print("  machine=%d  base=0x%08X  entry=0x%08X  one RWX PT_LOAD size=0x%X"
          % (a.machine, a.base, entry, len(data)))

if __name__ == "__main__":
    main()
