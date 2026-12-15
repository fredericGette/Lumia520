# First pass over a UEFI module (PE32 / TE, ARM) open in IDA.
# Paste as `code` of mcp__ida__execute_python. Set OUT_DIR first (the session scratchpad) or the
# decompilation is skipped. Prints: image facts, functions named from their __FUNCTION__ strings,
# GUIDs referenced by the code (with known names), UTF-16 strings (variable names, paths),
# path / app strings, debug-print gate, and writes every function's Hex-Rays output to
# OUT_DIR/<module>_all.c.
import idautils, idc, ida_bytes, ida_funcs, ida_segment, ida_nalt, uuid, re, os

OUT_DIR = globals().get("OUT_DIR")  # e.g. r"C:\Users\...\scratchpad"

KNOWN = {
    # EDK2 / UEFI spec
    "964E5B21-6459-11D2-8E39-00A0C969723B": "EFI_BLOCK_IO_PROTOCOL",
    "964E5B22-6459-11D2-8E39-00A0C969723B": "EFI_SIMPLE_FILE_SYSTEM_PROTOCOL",
    "CE345171-BA0B-11D2-8E4F-00A0C969723B": "EFI_DISK_IO_PROTOCOL",
    "09576E91-6D3F-11D2-8E39-00A0C969723B": "EFI_DEVICE_PATH_PROTOCOL",
    "09576E92-6D3F-11D2-8E39-00A0C969723B": "EFI_FILE_INFO_ID",
    "09576E93-6D3F-11D2-8E39-00A0C969723B": "EFI_FILE_SYSTEM_INFO_ID",
    "5B1B31A1-9562-11D2-8E3F-00A0C969723B": "EFI_LOADED_IMAGE_PROTOCOL",
    "56EC3091-954C-11D2-8E3F-00A0C969723B": "EFI_LOAD_FILE_PROTOCOL",
    "220E73B6-6BDB-4413-8405-B974B108619A": "EFI_FIRMWARE_VOLUME2_PROTOCOL",
    "8F644FA9-E850-4DB1-9CE2-0B44698E8DA4": "EFI_FIRMWARE_VOLUME_BLOCK_PROTOCOL",
    "9042A9DE-23DC-4A38-96FB-7ADED080516A": "EFI_GRAPHICS_OUTPUT_PROTOCOL",
    "387477C1-69C7-11D2-8E39-00A0C969723B": "EFI_SIMPLE_TEXT_INPUT_PROTOCOL",
    "387477C2-69C7-11D2-8E39-00A0C969723B": "EFI_SIMPLE_TEXT_OUTPUT_PROTOCOL",
    "03C4E603-AC28-11D3-9A2D-0090273FC14D": "EFI_PXE_BASE_CODE_PROTOCOL",
    "7739F24C-93D7-11D4-9A3A-0090273FC14D": "gEfiHobListGuid",
    "13FA7698-C831-49C7-87EA-8F43FCC25196": "gEfiEventVirtualAddressChangeGuid",
    "27ABF055-B1B8-4C26-8048-748F37BAA2DF": "gEfiEventExitBootServicesGuid",
    "8BE4DF61-93CA-11D2-AA0D-00E098032B8C": "EFI_GLOBAL_VARIABLE",
    "D719B2CB-3D3A-4596-A3BC-DAD00E67656F": "EFI_IMAGE_SECURITY_DATABASE",
    "EB9D2D30-2D88-11D3-9A16-0090273FC14D": "ACPI 1.0 table GUID",
    "8868E871-E4F1-11D3-BC22-0080C73C8881": "ACPI 2.0 table GUID",
    "EB9D2D31-2D88-11D3-9A16-0090273FC14D": "SMBIOS table GUID",
    "32D2963A-FE5D-4F30-B633-6E5DC55803CC": "EFI_USBFN_IO_PROTOCOL",
    "F2FD1544-9794-4A2C-992E-E5BBCF20E394": "SMBIOS3 table GUID",
    # Lumia 520 / Nokia / Qualcomm, found in the documented modules
    "4E6F6B69-6147-5549-4447-656E65726963": "NokiaGUIDGeneric (vendor GUID of the Nokia variables)",
    "6357E21C-F8D6-438A-8B8D-AF0C1D94EEBB": "NokiaSecurityServices protocol (= SecurityServicesDxe file GUID)",
    "CC7FD9F4-0E3C-43AD-B705-56625A625DE8": "vendor GUID of NokiaFlashAppFlashingStatusFlag",
    "A0C1E541-73CE-467F-88EC-D44F9234504A": "vendor GUID of MMOSBootFlag",
    "840CB643-8198-428A-A8B3-A072CE57CDB9": "Charger protocol (installed by ChargerDxe)",
    "61740CC4-916F-4471-B0DC-00C6F43A7FC6": "ADC protocol ? (AdcDxe ?)",
    "22D38D3D-E8B6-4F8F-9C26-BCEB07D6CB68": "VREG protocol ? (PmicDxe ?)",
    "21BFB78B-02EA-4AB7-9940-B58A2AD65829": "PMIC charger protocol ?",
    "EF6FD01D-8861-4132-834E-DECC0FF1AAFA": "RPMB protocol ?",
    "F9085B9D-9304-40FB-8FE0-4AEE3B1A784B": "Variable flush protocol ?",
    "D9E0B333-B2CF-4BB0-9B56-AA06BB0ED6FC": "Memory Info HOB GUID",
    "F352021D-9593-4432-BF04-67B9F3B76008": "DisplayPowerState protocol (mobilestartup.efi)",
    "BDE900DD-190A-4C7D-9663-16BA8ED88B55": "SimpleWinphoneIo protocol (mobilestartup.efi)",
    "E52500C3-4BF4-41A5-9692-6DF73DBFB9FE": "CheckSig protocol (mobilestartup.efi)",
}


def guid_at(ea):
    b = ida_bytes.get_bytes(ea, 16)
    return str(uuid.UUID(bytes_le=b)).upper() if b and len(b) == 16 else None


def looks_like_guid(ea):
    b = ida_bytes.get_bytes(ea, 16)
    if not b or b.count(0) > 6 or b.count(0xFF) > 4:
        return False
    for x in range(ea, ea + 16):  # no code, string or literal-pool pointer inside the 16 bytes
        fl = ida_bytes.get_flags(x)
        head = ida_bytes.get_item_head(x)
        hf = ida_bytes.get_flags(head)
        if ida_bytes.is_code(hf) or ida_bytes.is_strlit(hf) or ida_bytes.is_off0(hf):
            return False
    if any(list(idautils.DataRefsTo(ea + d)) for d in (4, 8, 12)):  # a GUID is referenced as a whole
        return False
    if any(32 <= c < 127 for c in b[:4]) and all(32 <= c < 127 for c in b[:8]):  # ASCII text
        return guid_at(ea) in KNOWN
    return True


def code_refs_to(ea):
    return [r for r in idautils.DataRefsTo(ea) if ida_funcs.get_func(r)]


def run(db):
    print("== image")
    for s in idautils.Segments():
        seg = ida_segment.getseg(s)
        print(f"  {ida_segment.get_segm_name(seg):8} 0x{s:X}-0x{idc.get_segm_end(s):X}")
    print(f"  entry 0x{idc.get_inf_attr(idc.INF_START_IP):X}, {len(list(idautils.Functions()))} functions,"
          f" input {ida_nalt.get_root_filename()}")

    strs = list(idautils.Strings())

    print("== functions named by __FUNCTION__ strings (identifier strings used as %a argument)")
    ident = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{3,63}$")
    for s in strs:
        t = str(s)
        if ident.match(t):
            fns = sorted({ida_funcs.get_func(r).start_ea for r in code_refs_to(s.ea)})
            if fns:
                print(f"  {t:45} <- " + ", ".join(f"{idc.get_func_name(f)} (0x{f:X})" for f in fns))

    print("== GUIDs referenced by code")
    seen = set()
    for s in idautils.Segments():
        name = ida_segment.get_segm_name(ida_segment.getseg(s))
        if name in ("HEADER", "GAP", ".reloc", ".debug"):
            continue
        for ea in range(s, idc.get_segm_end(s) - 15, 4):
            refs = code_refs_to(ea)
            if not refs or not looks_like_guid(ea):
                continue
            g = guid_at(ea)
            if g in seen:
                continue
            seen.add(g)
            users = sorted({idc.get_func_name(r) for r in refs})[:5]
            print(f"  0x{ea:X} {g}  {KNOWN.get(g, '?'):45} used by {', '.join(users)}")

    print("== UTF-16 strings (variable names, paths)")
    for s in idautils.Segments():
        ea, end = s, idc.get_segm_end(s)
        while ea < end - 8:
            b = ida_bytes.get_bytes(ea, 2)
            if b and 0x20 <= b[0] < 0x7F and b[1] == 0:
                t = idc.get_strlit_contents(ea, -1, idc.STRTYPE_C_16)
                if t and len(t) >= 4 and all(32 <= c < 127 for c in t):
                    print(f"  0x{ea:X} L\"{t.decode()}\"  refs: "
                          + ", ".join(idc.get_func_name(r) for r in code_refs_to(ea)[:4]))
                    ea += 2 * len(t) + 2
                    continue
            ea += 2

    print("== paths, applications, build path")
    for s in strs:
        t = str(s)
        if re.search(r"^(fs|fv|blk)\d+:|\.efi|\.txt|\\edk2\\[A-Za-z]+Pkg\\", t, re.I) and "Library" not in t:
            print(f"  0x{s.ea:X} {t[:160]!r}")

    if OUT_DIR:
        import ida_hexrays
        path = os.path.join(OUT_DIR, os.path.splitext(ida_nalt.get_root_filename())[0] + "_all.c")
        with open(path, "w", encoding="utf-8") as f:
            for fe in idautils.Functions():
                try:
                    c = str(ida_hexrays.decompile(fe))
                except Exception as e:
                    c = f"// decompile failed: {e}"
                f.write(f"\n// ===== {idc.get_func_name(fe)} @ {fe:x} size {ida_funcs.get_func(fe).size():x}\n{c}\n")
        print(f"== decompilation written to {path}")
