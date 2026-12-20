#!/usr/bin/env python3
"""
wcn_elf.py - wrap the decrypted WCNSS/RIVA RAM dump as an ELF, with:
  * one RWX PT_LOAD over the whole carve-out (so every byte is addressable),
  * named section headers mirroring the 5 loadable segments of the stock
    qcwcnss8930.mbn,
  * a real .symtab symbolising the 8-entry ARM vector table and the 8 handlers
    it branches to.

Nothing is IDA-specific; IDA just reads the sections and symbols on load.

  in : WCNSS-riva-decrypted.bin (flat dump of phys 0x8F000000..0x8F700000)
  out: WCNSS-riva-decrypted.elf
"""
import struct, sys

BASE  = 0x8F000000
ENTRY = 0x8F001228
EM_ARM = 40
DUMP = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\frede\Documents\Boot\WCNSS-riva-decrypted.bin"
OUT  = sys.argv[2] if len(sys.argv) > 2 else r"C:\Users\frede\Documents\Boot\WCNSS-riva-decrypted.elf"

# flags
SHF_WRITE, SHF_ALLOC, SHF_EXEC = 1, 2, 4
SHT_PROGBITS, SHT_SYMTAB, SHT_STRTAB = 1, 2, 3
STB_GLOBAL, STT_FUNC = 1, 2

# Sections mirroring the mbn PT_LOAD segments (vaddr, size, name, flags).
# From qcwcnss8930.mbn program headers (PH2,PH3,PH4,PH5,PH1), ordered by address.
# Sizes use p_memsz; the RAM dump backs the whole range with real bytes.
SEGMENTS = [
    (0x8F000000, 0x002654, ".boot",    SHF_ALLOC | SHF_EXEC),           # mbn PH2: vectors + early code + entry
    (0x8F010000, 0x007000, ".bss",     SHF_ALLOC | SHF_WRITE),          # mbn PH3: zero-init in mbn (filesz 0)
    (0x8F017000, 0x001000, ".data",    SHF_ALLOC | SHF_WRITE),          # mbn PH4
    (0x8F018000, 0x428BF0, ".text",    SHF_ALLOC | SHF_EXEC),           # mbn PH5: main code/data
    (0x8F441000, 0x0021A0, ".data_hi", SHF_ALLOC | SHF_WRITE),          # mbn PH1
]

# ARM vector table (addr, vector-symbol, handler-addr, handler-symbol); from
# decoding the 8 branches at 0x8F000000.
VECTORS = [
    (0x8F000000, "vec_reset",    0x8F001228, "reset"),
    (0x8F000004, "vec_undef",    0x8F001074, "undef_handler"),
    (0x8F000008, "vec_svc",      0x8F001098, "svc_handler"),
    (0x8F00000C, "vec_pabort",   0x8F0010BC, "pabort_handler"),
    (0x8F000010, "vec_dabort",   0x8F00101C, "dabort_handler"),
    (0x8F000014, "vec_reserved", 0x8F0010E0, "reserved_handler"),
    (0x8F000018, "vec_irq",      0x8F001014, "irq_handler"),
    (0x8F00001C, "vec_fiq",      0x8F001018, "fiq_handler"),
]

def main():
    data = open(DUMP, "rb").read()
    DATA_OFF = 0x1000
    size = len(data)
    def off_of(vaddr): return DATA_OFF + (vaddr - BASE)

    # --- build symbols (all FUNC/GLOBAL, inside .boot = section index 1) ---
    BOOT_SHNDX = 1
    syms = []          # (name, value, shndx)
    for addr, vname, haddr, hname in VECTORS:
        syms.append((vname, addr, BOOT_SHNDX))
    seen = set()
    for addr, vname, haddr, hname in VECTORS:
        if haddr not in seen:          # handlers may repeat; keep unique by addr
            syms.append((hname, haddr, BOOT_SHNDX)); seen.add(haddr)

    # .strtab (symbol names) and the symbol table
    strtab = b"\x00"
    def add_str(s):
        nonlocal strtab
        o = len(strtab); strtab += s.encode() + b"\x00"; return o
    symtab = struct.pack("<IIIBBH", 0,0,0,0,0,0)   # null symbol
    for name, value, shndx in syms:
        no = add_str(name)
        symtab += struct.pack("<IIIBBH", no, value, 0, (STB_GLOBAL<<4)|STT_FUNC, 0, shndx)

    # --- section header string table ---
    SECNAMES = [""] + [s[2] for s in SEGMENTS] + [".symtab", ".strtab", ".shstrtab"]
    shstr = b"\x00"; nameoff = {}
    for nm in SECNAMES[1:]:
        nameoff[nm] = len(shstr); shstr += nm.encode() + b"\x00"

    # --- file layout after the data blob ---
    pos = DATA_OFF + size
    strtab_off = pos;            pos += len(strtab)
    symtab_off = (pos + 3) & ~3; pos = symtab_off + len(symtab)
    shstr_off  = pos;            pos += len(shstr)
    shoff      = (pos + 3) & ~3

    # section indices
    idx = {nm: i for i, nm in enumerate(SECNAMES)}
    SYMTAB_I, STRTAB_I, SHSTR_I = idx[".symtab"], idx[".strtab"], idx[".shstrtab"]

    EHSIZE, PHENTSIZE, SHENTSIZE = 52, 32, 40
    SHNUM = len(SECNAMES)

    eh = b"\x7fELF" + bytes([1,1,1,0]) + b"\x00"*8
    eh += struct.pack("<HHIIIIIHHHHHH",
        2, EM_ARM, 1, ENTRY, EHSIZE, shoff, 0x05000000,
        EHSIZE, PHENTSIZE, 1, SHENTSIZE, SHNUM, SHSTR_I)

    ph = struct.pack("<IIIIIIII", 1, DATA_OFF, BASE, BASE, size, size, 7, 0x1000)

    # --- section headers ---
    def shdr(name, typ, flags, addr, off, sz, link=0, info=0, align=4, entsize=0):
        return struct.pack("<IIIIIIIIII",
            nameoff.get(name,0), typ, flags, addr, off, sz, link, info, align, entsize)

    shdrs = [struct.pack("<IIIIIIIIII", *([0]*10))]        # [0] NULL
    for vaddr, sz, nm, fl in SEGMENTS:                     # [1..5] mbn segments
        shdrs.append(shdr(nm, SHT_PROGBITS, fl, vaddr, off_of(vaddr), sz))
    shdrs.append(shdr(".symtab", SHT_SYMTAB, 0, 0, symtab_off, len(symtab),
                      link=STRTAB_I, info=1, align=4, entsize=16))   # info=1: 1 local (null)
    shdrs.append(shdr(".strtab", SHT_STRTAB, 0, 0, strtab_off, len(strtab), align=1))
    shdrs.append(shdr(".shstrtab", SHT_STRTAB, 0, 0, shstr_off, len(shstr), align=1))
    assert len(shdrs) == SHNUM

    out = bytearray(shoff + SHNUM * SHENTSIZE)
    out[0:EHSIZE] = eh
    out[EHSIZE:EHSIZE+PHENTSIZE] = ph
    out[DATA_OFF:DATA_OFF+size] = data
    out[strtab_off:strtab_off+len(strtab)] = strtab
    out[symtab_off:symtab_off+len(symtab)] = symtab
    out[shstr_off:shstr_off+len(shstr)] = shstr
    p = shoff
    for s in shdrs:
        out[p:p+SHENTSIZE] = s; p += SHENTSIZE
    open(OUT, "wb").write(out)

    print("wrote %s (%d bytes)" % (OUT, len(out)))
    print("  base=0x%08X entry=0x%08X machine=ARM  PT_LOAD size=0x%X" % (BASE, ENTRY, size))
    print("  sections:")
    for vaddr, sz, nm, fl in SEGMENTS:
        print("    %-9s 0x%08X-0x%08X  %s" % (nm, vaddr, vaddr+sz,
              ("X" if fl & SHF_EXEC else "-") + ("W" if fl & SHF_WRITE else "-")))
    print("  %d symbols (8 vectors + %d handlers)" % (len(syms), len(syms)-8))

if __name__ == "__main__":
    main()
