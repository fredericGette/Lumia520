# NokiaUefiHotkeyApp.efi (Nokia camera key handler)

`NokiaUefiHotkeyApp` is a small Nokia application that reads one key at each boot. If it's the **camera key**, it writes the [download mode cookie](../boot/sbl3.md#download-mode) in IMEM and resets the phone, which is how "camera during boot" leads to the [mass storage mode](../windows_keys/README.md). Otherwise it returns and the boot goes on.

It's **not in the [DXE volume](../boot/uefi.md#dxe-volume)**: it's a file of the EFIESP partition, `\Nokia\Security\NokiaUefiHotkeyApp.efi` (`C:\EFIESP\Nokia\Security\` under Windows). `BdsDxe` starts it, before [NokiaBootMgrApp](./nokiabootmgrapp.md).

This page is reverse-engineered from the copy found on a Lumia 520 (19,448 bytes) and from `64_BdsDxe.efi`. Nothing has been tested on a phone. A `?` marks a guess.

## Image

| Field | Value |
|-------|-------|
| Format | PE32, machine `0x1C2` (code in ARM mode), subsystem 10 (EFI application) |
| Image base / size | `0x0` / `0x3B80` |
| Entry point | `0x286C` (`_ModuleEntryPoint`) |
| Build | EDK2, `Msm8930\RELEASE_RVCT41`, `c:\build_c\8227_secure_boot_integration\src\uefi\edk2\…\NokiaPkg\NokiaUefiHotkeyApp` |
| Authenticode signature | `0x3B80`, `0x1078` bytes, "Nokia Windows Phone UEFI Application Signing Authority" issued by "**PreProd** - Nokia Software Signing CA" (valid 2012-08-22 → 2016-08-22), time stamp 2012-09-19. The SHA-256 of the file matches the signature |

| Section | Address | Size |
|---------|---------|------|
| `.text` | `0x240` | `0x3564` |
| `.data` | `0x37A4` | `0x1DC` |
| `.reloc` | `0x3980` | `0x120` |
| `.debug` | `0x3AA0` | `0xE0` (path of `NokiaUefiHotkeyApp.dll`) |

The modules of the DXE volume are signed under the production "Nokia Software Signing CA", and come from another build tree (`e:\build_e\…`). Whether a phone with secure boot enforced accepts this pre-production signature hasn't been checked ?

### Functions

The binary has no symbols and no `__FUNCTION__` strings.

| Address | Role |
|---------|------|
| `0x286C` | Entry point: library constructors (`0x1D34`), main (`0x1FE4` → `0x26C0`), destructors |
| `0x26C0` | Logs "NokiaUefiHotkeyApp started.", calls `0x16FC` |
| `0x16FC` | [Reads the key](#main-flow) |
| `0x1AA4` | [Enters the mass storage mode](#mass-storage-mode) |
| `0x16B0` | [Log gate](#log) |
| `0x1608` | Log function |

## Who starts it

The Nokia boot sequence of `BdsDxe` (`0x120FC`, "NokiaBootLib: starting Nokia boot sequence"):

1. Starts `fs2:\Nokia\Security\NokiaUefiHotkeyApp.efi` ("Attempting to start:  Nokia Hotkey Handler"). If that returns `EFI_INVALID_PARAMETER`, tries the same path on `fs1:`. Any other error is only logged ("Nokia Hotkey Handler not available or failed."): the file is optional.
2. Loads the TrustZone application ("Nokia TrustZone ISSW", `\Nokia\Security\issw_ape_MSM_v1.mbn` is one of the places it looks in).
3. Starts [`fv1:NokiaBootMgrApp`](./nokiabootmgrapp.md). If it returns −99, starts `fv1:NokiaFlashApp`.

## Main flow

No protocol is located: the application only uses `gST->ConIn` (`EFI_SIMPLE_TEXT_INPUT_PROTOCOL`, whose keys come from `ButtonsDxe`).

1. `ReadKeyStroke`, **once**. There is no wait: the key must already be in the buffer.
2. `Reset` of the console input, which drops any other key.
3. Then:

| Result | Action | Return value |
|--------|--------|--------------|
| No key (`EFI_NOT_READY`) | "No keystroke data available." | 0 |
| Other error | "Error while reading key strokes" | the error |
| `UnicodeChar` = `0x0D` (`CHAR_CARRIAGE_RETURN`) | [Mass storage mode](#mass-storage-mode) | doesn't return |
| Any other key | Nothing | 0 |

`ButtonsDxe` sends `0x0D` for the [camera key pressed alone](../boot/uefi.md#open-questions). The volume keys (`SCAN_UP`, `SCAN_DOWN`) do nothing here.

## Mass storage mode

`0x1AA4` writes two words in System IMEM, then calls `ResetSystem(EfiResetCold)`:

| Address | Value |
|---------|-------|
| `0x2A03F000` | `0xE47B337D` |
| `0x2A03F004` | `0xCE14091A` |

It's the same cookie as the [`NOKM` command and the `M` flag of NokiaBootMgrApp](./nokiabootmgrapp.md#mass-storage-mode), with one difference: there is **no security check** here (`NokiaBootMgrApp` asks the NokiaSecurityServices protocol first).

The application contains no mass storage code. The cookie requests the [download mode of SBL3](../boot/sbl3.md#download-mode), and only the [engineering SBL3](../boot/sbl3.md#usb-mass-storage) adds the mass storage to it. This agrees with the key working only on a phone with an [unlocked bootloader](../unlock_bootloader/Readme.md).

The address, the two values and an enable byte (`0x355C`, set to 1) are build settings stored in `.text`. With the byte at 0, the function would only return `EFI_UNSUPPORTED`.

## Log

Unlike the modules of the DXE volume documented so far, the log gate can be open: the messages are printed unless the IMEM word `0x2A03F658` is `0x534B4950` (`"PIKS"`). They go to a serial port (UARTDM at `0x16440000`, the entry of the "MSM8960" table).

The level mask (`0x800FEF8F`) lets only two of the messages quoted above through: the read error and "CHAR_CARRIAGE_RETURN detected, entering mass storage mode." The others use the INFO level (`0x40`), which is masked.

## Open questions

- Whether `BdsDxe` refuses this file (PreProd certificate) when secure boot is enforced.
- Whether the serial port is wired to test points on the Lumia 520.

## See also

- [NokiaBootMgrApp](./nokiabootmgrapp.md) — started just after, writes the same cookie on request.
- [SBL3](../boot/sbl3.md#download-mode) — reads the cookie after the reset.
- [UEFI](../boot/uefi.md) — `BdsDxe`, `ButtonsDxe` and the other modules.
- [Key combinations](../windows_keys/README.md)
