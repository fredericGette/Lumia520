# NokiaBootMgrApp.efi (Nokia UEFI boot manager)

`NokiaBootMgrApp` is the Nokia application of the [UEFI](../boot/uefi.md) that decides, at each boot, between continuing to Windows, starting the flashing mode (`NokiaFlashApp`), starting the phone info application (`NokiaPhoneInfoApp`), entering the mass storage mode, booting the MMOS, or powering off. It also opens a short USB window (VID `0x0421`, PID `0x066E`, "NOKIA BOOTMGR") where a PC tool can send it `NOK…` commands.

It's file #68 of the [DXE volume](../boot/uefi.md#dxe-volume): GUID `B8BA4690-F513-409E-B153-1A77398DE0AD`, type APPLICATION, name `NokiaBootMgrApp`. It's started by `BdsDxe`, just after [NokiaUefiHotkeyApp](./nokiauefihotkeyapp.md#who-starts-it). The log string gives its version: **"UEFI Nokia Boot Manager App version 1.16"**.

This page is reverse-engineered from the PE32 section of that file (`68_NokiaBootMgrApp.efi`, 265,816 bytes). Nothing has been tested on a phone. A `?` marks a guess.

## Image

| Field | Value |
|-------|-------|
| Format | PE32, machine `0x1C2` (code in ARM mode), subsystem 10 (EFI application) |
| Image base / size | `0x0` / `0x406E0` (relocated by the DXE core) |
| Entry point | `0xA6DC` (`_ModuleEntryPoint`) |
| Build | EDK2, `RELEASE_RVCT41`, `e:\build_e\subtask\67db9b52_98\src\uefi\edk2\NokiaPkg\NokiaBootMgrApp\NokiaBootMgrApp.c` |
| Authenticode signature | `0x406E0`, `0x778` bytes, "Nokia Windows Phone UEFI Application Signing Authority" issued by "Nokia Software Signing CA" (valid 2012-08-28 → 2017-08-23) |

| Section | Address | Size |
|---------|---------|------|
| `.text` | `0x240` | `0xBED0` |
| `.data` | `0xC110` | `0x341F0` |
| `.reloc` | `0x40300` | `0x320` |
| `.debug` | `0x40620` | `0xC0` (path of `NokiaBootMgrApp.dll`) |

The binary has no symbols. The names used below come from the `%a` (`__FUNCTION__`) arguments of its log strings.

> [!NOTE]
> The log function never prints anything: its "is this level enabled" check (`sub_28C8`) always returns 0. All the messages quoted on this page are in the binary but are not displayed by a retail phone.

### Functions

| Address | Name | Role |
|---------|------|------|
| `0xA6DC` | `_ModuleEntryPoint` | Library constructors (`sub_608C`), main, destructors |
| `0x7B30` | `UefiNokiaBootManagerMain` | [Main](#main-flow) |
| `0x5058` | `IsEmergencyBoot` | [Emergency boot detection](#emergency-boot) |
| `0x57F8` | `PerformActionFromFileOrFromUEFIVariable` | [Start flag](#start-flag) |
| `0x533C` | `IsSecureOperationAllowed` | [Security check](#security-check) of the mass storage mode |
| `0x45F0` | — | [Mass storage mode](#mass-storage-mode): writes the IMEM cookie and resets |
| `0x75F4` | `StartImageFromFile` | `LoadImage` + `StartImage` of a file (`fv1:NokiaFlashApp`, `fv1:NokiaPhoneInfoApp`) |
| `0x7068` | `StartCharging` | [Charging](#charging) |
| `0xA738` | `continue_charging` | Charging watchdog timer |
| `0xAAC4` | `stop_charging` | Closes the charging watchdog timer |
| `0xAB70` | `timer_callback_charging_watchdog` | Reads the battery status every 8 s |
| `0x23E4` | `ChargerEventHandler` | Event of the charger protocol |
| `0x65A0` | `RefreshWdCallBack` | [Watchdog](#watchdog) refresh |
| `0x6E78` | `SetMMOS` | Sets the `MMOSBootFlag` variable |
| `0x2B00` | `DoRPMBOperation` | [RPMB key provisioning](#rpmb-provisioning) |
| `0x554C` / `0xB14` | `IssueXfer` / `AbortXfer` | Queue / abort a USB transfer |
| `0x39B4` | — | `EfiOpen` of the EDK2 `EfiFileLib`: opens a path like `fs2:\file` or `fv1:Name` |

## Protocols and GUIDs

| GUID | Name | Usage |
|------|------|-------|
| `32D2963A-FE5D-4F30-B633-6E5DC55803CC` | `EFI_USBFN_IO_PROTOCOL` (from `UsbfnDxe`) | [USB function](#usb-interface) |
| `964E5B21-6459-11D2-8E39-00A0C969723B` | `EFI_BLOCK_IO_PROTOCOL` | Reads the GPT of the eMMC |
| `964E5B22-6459-11D2-8E39-00A0C969723B` | `EFI_SIMPLE_FILE_SYSTEM_PROTOCOL` | `fsN:` paths |
| `220E73B6-6BDB-4413-8405-B974B108619A` | `EFI_FIRMWARE_VOLUME2_PROTOCOL` | `fvN:` paths |
| `840CB643-8198-428A-A8B3-A072CE57CDB9` | Charger protocol ("Charger Protocol" in the logs), installed by [ChargerDxe](./chargerdxe.md#charger-protocol) | `+0x00` get status, `+0x04` start charging |
| `21BFB78B-02EA-4AB7-9940-B58A2AD65829` | PMIC charger protocol ("PMIC Charger Protocol", `PmicDxe`?, see [ChargerDxe](./chargerdxe.md#pmic-charger-protocol)) | `+0x0C` get battery status (state of charge, rated capacity, current, status) |
| `6357E21C-F8D6-438A-8B8D-AF0C1D94EEBB` | NokiaSecurityServices protocol, same GUID as the `SecurityServicesDxe` file | `+0x14` RDC status, `+0x1C` final config (secure FFU), `+0x30` provision the UEFI secure boot keys |
| `EF6FD01D-8861-4132-834E-DECC0FF1AAFA` | RPMB protocol ? | `+0x0C` is the key provisioned, `+0x10` program the key |
| `F9085B9D-9304-40FB-8FE0-4AEE3B1A784B` | Variable flush protocol ? | `+0x04` `FlushVariableServices` |
| `D9E0B333-B2CF-4BB0-9B56-AA06BB0ED6FC` | HOB GUID ("Memory Info") | Base of the SDRAM, for the TrustZone buffer |
| `4E6F6B69-6147-5549-4447-656E65726963` | `"ikoNGaIUDGeneric"` ("NokiaGUIDGeneric"), vendor GUID | `NokiaUefiStartFlag`, `ManufacturingState` |
| `CC7FD9F4-0E3C-43AD-B705-56625A625DE8` | Vendor GUID | `NokiaFlashAppFlashingStatusFlag` |
| `A0C1E541-73CE-467F-88EC-D44F9234504A` | Vendor GUID | `MMOSBootFlag` |

The other GUIDs (device path, load file, firmware volume block, file info, HOB list, PXE base code, virtual address change, exit boot services, GOP) are used by the EDK2 libraries linked in.

## Main flow

`UefiNokiaBootManagerMain` (`0x7B30`):

1. Creates a periodic timer (30 s) that [feeds the watchdog](#watchdog).
2. [`IsEmergencyBoot`](#emergency-boot). If true: starts [charging](#charging), sets the watchdog to 5 minutes, starts `fv1:NokiaFlashApp`, then **resets** the phone when it returns.
3. [`PerformActionFromFileOrFromUEFIVariable`](#start-flag). Some flags end the application here.
4. Opens the [USB interface](#usb-interface) and runs its main loop until a timeout or a command ends it.
5. At the end, does what the exit code (`dword_C308`) asks:

| Exit code | Set by | Action |
|----------:|--------|--------|
| 1 (initial value) | timeout, flags `A` and `Y` | Returns to `BdsDxe`: the boot continues (to Windows) |
| 2 | emergency boot, flags `S` and `M`, flashing failed, `NOKS`, `NOKR` | `ResetSystem(EfiResetCold)` |
| 3 | flag `Z`, `NOKZ` | `ResetSystem(EfiResetShutdown)`: power off |
| 4 | `NOKA`, `NOKY` | Returns to `BdsDxe`, like 1 |

Before returning, it stops the refresh timer and sets the watchdog to 5 minutes (`SetWatchdogTimer(300)`) for the next stage. The application always returns `1`.

## Emergency boot

`IsEmergencyBoot` (`0x5058`) looks for the eMMC among the `EFI_BLOCK_IO_PROTOCOL` handles: the one whose `Media->MediaId` is `0x636D6D65` (`"emmc"`) and which is not removable. It reads the first `0x4400` bytes (LBA 0–33: protective MBR, GPT header and the 128 partition entries) and keeps them for [`NOKT`](#nokt--gpt-query).

If the GPT header (`"EFI PART"` at offset 512) says that the **last usable LBA is lower than `0x5000`** (20,480 sectors, 10 MB), it's an emergency boot: "Disk size in GPT less than 10 MB assuming emergency flash case". This is probably the small GPT written by an [emergency flash](../boot/programmer.md), which holds only the boot partitions ?. The application then goes straight to `NokiaFlashApp`, so the full image can be flashed.

## Start flag

`PerformActionFromFileOrFromUEFIVariable` (`0x57F8`) reads a one-character boot mode from two places:

| Source | Details |
|--------|---------|
| File `fs2:\nokia_uefi_start_flag.txt` | First byte. Default `'?'`. After reading, the file is rewritten with `'N'`. `fs2:` is the third file system found by the `EfiFileLib`: the **EFIESP** partition, where Windows writes this file (`C:\efiesp\nokia_uefi_start_flag.txt`, see [npetsec.dll](../libraries/npetsec.md#npetsec_rebootdevice)) |
| UEFI variable `NokiaUefiStartFlag` (NokiaGUIDGeneric GUID, 4 bytes) | If missing or not `'N'`, it's reset to `'N'` (attributes 7) and the variables are flushed |

Both are one-shot: the next boot reads `'N'`. Then:

1. If the variable `NokiaFlashAppFlashingStatusFlag` (GUID `CC7FD9F4-…`, 4 bytes) is not 0: "Previous flashing has failed, boot to NokiaFlashApp". Charging, `NokiaFlashApp`, reset.
2. Otherwise the character, from the file **or** the variable, in this order:

| Flag | Action |
|------|--------|
| `D` | Starts charging and **disables the timeout** of the USB loop: the phone stays in the boot manager, waiting for commands |
| `M` | [Mass storage mode](#mass-storage-mode) if [allowed](#security-check), else reset |
| `S` | Flashing mode: charging, watchdog 5 min, `fv1:NokiaFlashApp`, then reset |
| `P` | Charging, `fv1:NokiaPhoneInfoApp`, then the USB loop with a timeout of 180 s |
| `A` | Ends the application at once: Windows boots |
| `Z` | Power off (after the USB loop) |
| `Y` | Sets `MMOSBootFlag` = 1, then ends the application: Windows boots the [MMOS](../windows_partitions/README.md) ? |
| other (`N`, `?`) | Nothing, goes on to the USB loop |

[npetsec.dll](../libraries/npetsec.md#npetsec_rebootdevice) writes `'N'`, `'S'`, `'Y'` and `'Z'`. `NOKW` writes any of them over USB.

## USB interface

The application uses `EFI_USBFN_IO_PROTOCOL` directly, with its own descriptors:

| Descriptor | Value |
|------------|-------|
| Device | USB 2.00, class 0, max packet 64, **VID `0x0421` (Nokia), PID `0x066E`**, bcdDevice `0x0011`, 1 configuration |
| Configuration | 1 interface, bus powered, 500 mA |
| Interface | Class `FF`/`FF`/`FF` (vendor), 2 endpoints |
| Endpoints | `0x81` bulk IN, `0x01` bulk OUT, 512 bytes |
| Strings | 1 = `NOKIA`, 2 = `NOKIA BOOTMGR`, 3 = `UEFI BOOTMGR` |
| String `0xEE` | `MSFT100`, vendor code `0xAA` (Microsoft OS descriptor) |
| Compatible ID (`wIndex` 4) | `WINUSB` |
| Extended properties (`wIndex` 5) | `DeviceInterfaceGUID` = `{7eaff726-34cc-4204-b09d-f95471b873cf}` |

The device interface GUID is the same as the one of the [NCSd interface](../drivers/genericusbfnclass.md#ncsd-instance) used under Windows, so a PC tool finds the phone with the same WinUSB GUID in Windows and in the boot manager. The maximum bulk transfer is `0x241000` bytes (2,363,392).

### Main loop

It handles the `EFI_USBFN_MESSAGE` events of `EventHandler`: attach, detach, reset, suspend, resume, speed, setup packets (standard requests and the Microsoft OS descriptor requests) and bulk transfers.

The loop ends when the elapsed time, in tenths of a second, reaches the timeout:

| Situation | Timeout |
|-----------|---------|
| Start | 0.5 s |
| USB cable attached | 6 s |
| Port type is `EfiUsbDedicatedChargingPort` (wall charger) | 0: ends at once |
| After `NokiaPhoneInfoApp` | 180 s |
| Flag `D`, `NOKD`, `NOKZ` | None. After `NOKZ`, the loop ends when the cable is removed |

So, without a USB cable or with a wall charger, the phone continues to Windows after about half a second.

### Messages

A request is one bulk OUT transfer that starts with `NOK` and a letter. The reply is sent on the bulk IN endpoint in the same buffer: the first 4 bytes are the request ones, unless the message is unknown: then the reply is `NOKU` (4 bytes). The multi-byte values of the replies are **big-endian**.

| Message | Action | Reply length |
|---------|--------|-------------:|
| [`NOKI`](#noki-nokd-noka-nokr-nokz) | Hello | 4 |
| [`NOKV`](#nokv--phone-info-request) | Version and info | 25 |
| [`NOKT`](#nokt--gpt-query) | Returns the GPT | `0x4408` |
| [`NOKC`](#nokc--charge-status) | Charge status | 10 |
| [`NOKD`](#noki-nokd-noka-nokr-nokz) | Disables the timeout, starts charging | 4 |
| [`NOKW`](#nokw--write-the-start-flag-file) | Writes the start flag file | 4 |
| [`NOKS`](#noks-nokp--start-an-application) | Starts `NokiaFlashApp`, then resets | — |
| [`NOKP`](#noks-nokp--start-an-application) | Starts `NokiaPhoneInfoApp`, then back to the loop | — |
| [`NOKM`](#nokm--mass-storage-mode) | Mass storage mode | — (or `NOKU`) |
| [`NOKY`](#noky--boot-the-mmos) | Sets `MMOSBootFlag`, continues the boot | — |
| [`NOKA`](#noki-nokd-noka-nokr-nokz) | Ends the boot manager: Windows boots | — |
| [`NOKR`](#noki-nokd-noka-nokr-nokz) | Cold reset | — |
| [`NOKZ`](#noki-nokd-noka-nokr-nokz) | Power off when the cable is removed | 4 |
| [`NOKB`](#nokb--rpmb-provisioning) | Provisions the RPMB key | 9 |
| [`NOKXBK`](#nokxbk--provision-the-uefi-secure-boot-keys) | Provisions the UEFI secure boot keys | 11 |
| [`NOKXBR`](#nokxbr--read-manufacturingstate) | Reads `ManufacturingState` | 510 |
| [`NOKXBW`](#nokxbw--write-manufacturingstate) | Writes `ManufacturingState` | 10 |
| [`NOKXBU`](#nokxbu--flush-the-variables) | Flushes the UEFI variables | 10 |

#### NOKI, NOKD, NOKA, NOKR, NOKZ

No parameter.

- `NOKI`: replies `NOKI`.
- `NOKD`: starts [charging](#charging) and disables the timeout. Replies `NOKD`.
- `NOKA`: exit code 4, no reply.
- `NOKR`: exit code 2 (`EfiResetCold`), no reply.
- `NOKZ`: exit code 3 (`EfiResetShutdown`). Replies `NOKZ`, then waits for the cable to be removed.

#### NOKV – phone info request

Fixed reply:

| Offset | Size | Value | Meaning |
|-------:|-----:|-------|---------|
| 0 | 4 | `NOKV` | |
| 4 | 1 | `0x00` | Application type ? |
| 5 | 2 | `01 01` | Protocol version 1.1 ? |
| 7 | 2 | `01 10` | Implementation version 1.16 (the version of the log) |
| 9 | 1 | `0x02` | Number of sub-blocks |
| 10 | 1 | `0x01` | Sub-block 1: id |
| 11 | 2 | `0x0004` | Size |
| 13 | 4 | `0x00241000` | Maximum bulk transfer size |
| 17 | 1 | `0x04` | Sub-block 2: id |
| 18 | 2 | `0x0004` | Size |
| 20 | 4 | `01 0F 01 1C` | ? |

#### NOKT – GPT query

| Offset | Size | Meaning |
|-------:|-----:|---------|
| 0 | 4 | `NOKT` |
| 4 | 4 | Status of the eMMC read done by [`IsEmergencyBoot`](#emergency-boot) |
| 8 | `0x4400` | The first 34 sectors of the eMMC (zeros if not read) |

#### NOKC – charge status

Starts [charging](#charging) (if not done yet), waits 100 ms, then reads the battery status from the PMIC charger protocol.

| Offset | Size | Meaning |
|-------:|-----:|---------|
| 0 | 4 | `NOKC` |
| 4 | 1 | 0 = OK, 1 = the protocol is missing or failed |
| 5 | 1 | State of charge (%) |
| 6 | 4 | Charge current |

#### NOKW – write the start flag file

| Offset | Size | Meaning |
|-------:|-----:|---------|
| 0 | 4 | `NOKW` |
| 4 | 1 | Character written to `fs2:\nokia_uefi_start_flag.txt` (file created if needed) |

The character is used at the [next boot](#start-flag). Replies `NOKW`.

#### NOKS, NOKP – start an application

Both abort the transfers and free the USB buffers.

- `NOKS`: stops the watchdog refresh, sets the watchdog to 5 minutes, starts `fv1:NokiaFlashApp`. When it returns: exit code 2, reset.
- `NOKP`: starts `fv1:NokiaPhoneInfoApp`. When it returns: "Entering back to NokiaBootMgr app", the USB interface is opened again with a timeout of 180 s.

#### NOKM – mass storage mode

If [`IsSecureOperationAllowed`](#security-check) returns false, replies `NOKU`. Otherwise stops the USB and enters the [mass storage mode](#mass-storage-mode) (no reply).

#### NOKY – boot the MMOS

Sets the variable `MMOSBootFlag` (GUID `A0C1E541-…`, 4 bytes, value 1, attributes 7), then exit code 4: the boot continues, and the Windows boot manager is expected to start the MMOS ? No reply.

#### NOKB – RPMB provisioning

| Offset | Size | Meaning |
|-------:|-----:|---------|
| 0 | 4 | `NOKB` |
| 4 | 1 | Option. Bit 7 set: do nothing, reply OK |

Reply:

| Offset | Size | Meaning |
|-------:|-----:|---------|
| 4 | 4 | Result of [`DoRPMBOperation`](#rpmb-provisioning): 0 = OK, `0xA1` = TrustZone init failed, `0xA2` = provisioning failed |
| 8 | 1 | 1 = the key was already provisioned |

#### NOKXBK – provision the UEFI secure boot keys

| Offset | Size | Meaning |
|-------:|-----:|---------|
| 0 | 6 | `NOKXBK` |
| 6 | 1 | Option. Bit 7 set: do nothing, reply OK |
| 7 | 1 | Key selection, passed to the NokiaSecurityServices function `+0x30` ("Activating UEFI security") |

Reply:

| Offset | Size | Meaning |
|-------:|-----:|---------|
| 6 | 4 | Status (EFI status). `0x80000013` is changed to 0 |
| 10 | 1 | 1 if the status was `0x80000013` (keys already provisioned ?) |

#### NOKXBR – read ManufacturingState

Reads the variable `ManufacturingState` (NokiaGUIDGeneric GUID, 500 bytes). The same 500-byte variable is read and written under Windows by [npetsec.dll](../libraries/npetsec.md#uefi-variables).

| Offset | Size | Meaning |
|-------:|-----:|---------|
| 0 | 6 | `NOKXBR` |
| 6 | 4 | Status: 0, or `0xA3` if `GetVariable` failed |
| 10 | 500 | Value (zeros on error) |

#### NOKXBW – write ManufacturingState

| Offset | Size | Meaning |
|-------:|-----:|---------|
| 0 | 6 | `NOKXBW` |
| 6 | 500 | New value |

Written with attributes 7 (non volatile, boot service and runtime access), then the variables are flushed. The reply puts the status (0 or `0xA3`) at offset 6 (4 bytes).

#### NOKXBU – flush the variables

Calls `FlushVariableServices`. The reply puts its status at offset 6 (4 bytes).

## Mass storage mode

`sub_45F0` writes the cookie `0xE47B337D`, `0xCE14091A` at `0x2A03F000` (System IMEM) and calls `ResetSystem(EfiResetCold)`. It's the cookie of the [download mode of SBL3](../boot/sbl3.md#download-mode), which [SBL2](../boot/sbl2.md#after-a-crash) also checks. The mass storage function itself is in SBL3, not in the UEFI. The retail SBL3 that was analysed [has no mass storage code](../boot/sbl3.md#mass-storage-mode), only the [engineering one](../boot/sbl3.md#usb-mass-storage) has it.

### Security check

`IsSecureOperationAllowed` (`0x533C`) asks the NokiaSecurityServices protocol:

1. Final configuration (`+0x1C`). If bit 1 ("Secure ffu status") is clear: allowed.
2. Otherwise, the RDC status (`+0x14`): allowed only if it's 1. RDC is probably the Nokia "R&D certificate" that unlocks R&D operations on a production phone ?

It's used by the flag `M` and by `NOKM`.

## Charging

`StartCharging` (`0x7068`) is called before every long operation (emergency boot, flags `D`, `S`, `P`, flashing failed, `NOKD`, `NOKC`):

1. Locates the charger protocol and registers `ChargerEventHandler`.
2. Locates the PMIC charger protocol and reads the battery status.
3. Rated capacity 0: "Assuming battery not connected", nothing more.
4. State of charge ≥ 20 %: "No charging needed".
5. Otherwise starts charging, to 100 %: [ChargerDxe](./chargerdxe.md#startcharging) `StartCharging(This, 500 mA, 100 %, &Token)`. `ChargerEventHandler` runs when ChargerDxe signals the token; a status other than 0 or 1 is a [charger error](./chargerdxe.md#completion-token).

Then `continue_charging` (`0xA738`), if the state of charge is lower than 20 %, creates an 8-second periodic timer that reads the battery status, and `stop_charging` closes it before an application is started.

## Watchdog

The UEFI watchdog (`SetWatchdogTimer`) is fed by `RefreshWdCallBack`: every 30 s it's set again to 60 s. Before starting `NokiaFlashApp`, and when the application exits, the periodic timer is stopped and the watchdog is set to **5 minutes**.

## RPMB provisioning

`DoRPMBOperation` (`0x2B00`), for [`NOKB`](#nokb--rpmb-provisioning):

1. Gets the base of the SDRAM from the "Memory Info" HOB and uses a `0x40000`-byte buffer at **base + 20 MB** for the TrustZone commands (`ScmCmdInit`).
2. Asks the RPMB protocol (`+0x0C`) whether the key is already provisioned. If it is: "RPMB is already provisioned", done.
3. `ScmCmdGetKeyProvisionPkt`: a TrustZone call that returns a 512-byte key provisioning packet.
4. `RPMBProgProvisionKey`: the RPMB protocol (`+0x10`) writes it to the eMMC.
5. `ScmCmdLockKeyProvision`: a second TrustZone call that locks the provisioning.

The TrustZone calls use the legacy Qualcomm SCM interface: `SMC #0` with `R0` = 1 and `R2` = the address of a command buffer, repeated while `R0` is positive. The command id in the buffer is `0x3F401`, the handler `tzbsp_tzos_smc` of [TZ](../boot/tz.md#registered-handlers), which forwards the request to the secure OS. The request is `{1, 0x10000, 8}` (get the packet) or `{1, 0x10003, 8}` (lock). The application that handles it is probably the [Nokia TrustZone application](../boot/uefi.md#trustzone-application) ?

The file `RPMBProvisionNoPrompt` (#65) of the DXE volume does the same without a USB command.

## Open questions

- How the Windows boot manager uses `MMOSBootFlag`. [mobilestartup.efi](./mobilestartup.md#ffu-flashing-mode) reads it, but the MMOS itself is probably started by `mmosloader.efi` (not analysed).
- The second sub-block of the `NOKV` reply (`01 0F 01 1C`).
- The meaning of the NokiaSecurityServices status `0x80000013` returned by `NOKXBK`.
- Which PC tool sends these messages (`thor2` ?).

## See also

- [UEFI](../boot/uefi.md) — the firmware volume and the other modules.
- [SBL3](../boot/sbl3.md#download-mode) — the download / mass storage mode entered by `NOKM`.
- [npetsec.dll](../libraries/npetsec.md#npetsec_rebootdevice) — writes the start flag from Windows.
- [ChargerDxe](./chargerdxe.md) — the Charger protocol used for charging.
- [NokiaUefiHotkeyApp](./nokiauefihotkeyapp.md) — camera key at power-on, writes the same cookie as `NOKM`.
- [mobilestartup.efi](./mobilestartup.md) — the next stage that charges the battery.
- [genericusbfnclass.sys](../drivers/genericusbfnclass.md#ncsd-instance) — the Windows USB interface with the same WinUSB GUID.
- [eMMC partitions](../windows_partitions/README.md) — EFIESP, MMOS.
