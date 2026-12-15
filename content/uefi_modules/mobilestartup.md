# mobilestartup.efi (Windows Phone startup application)

`mobilestartup.efi` is the Microsoft boot application that runs **before Windows at each boot**. It charges the battery when it's too low to boot, can keep the phone in a [charging mode](#off-mode-charging) without starting Windows, starts the FFU flashing mode on request, repairs the partition table and prepares some UEFI variables.

It's **not in the [DXE volume](../boot/uefi.md#dxe-volume)** and it's not a Nokia module: it's a file of the EFIESP partition, `\Windows\System32\Boot\mobilestartup.efi`, started by the Windows boot manager (`\efi\boot\bootarm.efi`).

This page is reverse-engineered from the copy found on a Lumia 520 with an unlocked bootloader (814,160 bytes). That copy is [**patched**](#patched-copy). The function names come from the Microsoft symbols. The charging part has been [tested on that phone](#tests); the rest has not. A `?` marks a guess.

## Image

| Field | Value |
|-------|-------|
| Format | PE32, machine `0x1C4` (Thumb-2), subsystem 16 (Windows boot application), original name `mobilestartup.dll` |
| Image base / size | `0x400000` / `0xFC000` |
| Entry point | `0x402980` (`MobileStartupMain`) |
| Link date | 2016-05-06 |
| Authenticode signature | `0xC2C00`, `0x4050` bytes, "Windows Phone" issued by "Microsoft Windows Phone Production PCA 2012". **Doesn't match this copy** |

| Section | Address | Size |
|---------|---------|------|
| `.text` | `0x401000` | `0x9DF63` |
| `PAGE` | `0x49F000` | `0x1090` |
| `.rdata` | `0x4A1000` | `0x1542A` |
| `.data` | `0x4B7000` | `0x35FCC` |
| `.pdata` / `.rsrc` / `.reloc` | `0x4ED000` / `0x4F3000` / `0x4F8000` | `0x5D18` / `0x4030` / `0x3480` |

Most of the code is the Windows boot library (`Bl…`, `Bcd…`, `Efi…`, kernel debugger, BitLocker, code integrity), shared with the boot manager and `winload.efi`. Only the phone part is described here.

### Functions

| Address | Name | Role |
|---------|------|------|
| `0x402980` | `MobileStartupMain` | [Main](#main-flow) |
| `0x46B3B8` | `StartCharge` | [Charging decision](#charging-decision) |
| `0x46D69C` | `Charge` | [Charging loop](#charging-loop) |
| `0x46D55C` | `ChargeBattery` | Calls `StartCharging` of [ChargerDxe](./chargerdxe.md#startcharging) |
| `0x46D32C` | `__CompletionFunction` | Event of the completion token |
| `0x46EDB0` | `GetUsbConnectedToCharger` | [Port type → current](#charge-current) |
| `0x46C828` | `InitGraphicsSubsystem` | Table of the [pictures](#screen) |
| `0x4689CC` | `StartBootOrderCleanUtility` | [Boot options clean-up](#other-steps) |
| `0x468BD0` | `DeviceUniqueId` | [Device id](#other-steps) |
| `0x469018` | `StartFFULoader` | [FFU flashing mode](#ffu-flashing-mode) |
| `0x471EDC` | `EfiStartFlash` | FFU command loop |
| `0x46F634` | `StartIULoader` | [Partition table](#partition-table), update mode |
| `0x46FF40` | `StartMassStorage` | [USB mass storage](#usb-mass-storage) |
| `0x469694` / `0x469620` | `BfGetScenario` / `BfSetScenario` | Read / write the scenario of [`bootflow`](#bootflow) |
| `0x469768` / `0x469700` | `BfGetGlobal` / `BfSetGlobal` | Read / **clear** a flag of `bootflow` |
| `0x468DA8` | `ApplyBootDebugPolicy` | [Patched](#patched-copy): returns 0 |
| `0x471CF8` | `ManageSecureBootPolicyInternal` | [Patched](#patched-copy): returns 0 |

## Who starts it

The BCD (`\efi\Microsoft\Boot\BCD`) of the boot manager, read with `bcdedit /enum all /v`:

| Element | Value |
|---------|-------|
| `bootsequence` | 1. `mobilestartup.efi` ("Mobile Startup App", `{01de5a27-8705-40db-bad6-96fa5187d4a6}`)<br>2. `mmosloader.efi` ("MMOS Loader") |
| `persistbootsequence` | Yes: the sequence runs at each boot |
| `default` | `winload.efi`, Windows itself |
| `customactions` | Key scan code `0x48` → `ffuloader.efi`, `0x50` → `resetphone.efi` (the [volume keys](../windows_keys/README.md) ?) |

The `recoverysequence` of `mobilestartup.efi` is the Windows Update OS (`C:\PROGRAMS\UpdateOS\UpdateOS.wim`), see [scenario 2](#bootflow).

## Main flow

`MobileStartupMain`:

1. Initialises the boot library.
2. `StartCharge`: [charging](#charging-decision). This can last hours, power off or reset the phone.
3. `StartBootOrderCleanUtility`.
4. If the scenario is 0 and the variable `OsNonStandardBoot` is not 0, sets it to 0.
5. Reads the variable that starts the [USB mass storage](#usb-mass-storage) ([patched](#patched-copy)).
6. `DeviceUniqueId`. If it fails, the phone is **reset**.
7. `ApplyBootDebugPolicy` (patched, does nothing).
8. `StartFFULoader`: [FFU flashing mode](#ffu-flashing-mode) if requested.
9. `StartIULoader`: [partition table](#partition-table). In the update scenario, sets the flag `0x20` in the return arguments, which probably makes the boot manager run the recovery sequence ?
10. `ManageSecureBootPolicyInternal` (patched, does nothing).
11. Returns to the boot manager, which goes on with `mmosloader.efi`, then Windows.

## BCD settings

All in the global settings, `{7ea2e1ac-2e61-4728-aaa3-896d9d0a9f0e}`:

| Element | bcdedit name | Use |
|---------|--------------|-----|
| `0x25000510` | `chargethreshold` | State of charge (%) needed to boot, 5 on the phone examined. 255 = skip all the charging code. If it's missing, the charging code is skipped too |
| `0x26000512` | `offmodecharging` | Allows the [off-mode charging](#off-mode-charging). `No` by default on the phone examined |
| `0x25000AAA` | `bootflow` | [State kept between boots](#bootflow) |
| `0x26000203` | — | "ForceFFU": no charging, [FFU flashing mode](#ffu-flashing-mode) |
| `0x26000202` | — | With `0x26000203`: skip the flashing mode once (the element is deleted) |

### bootflow

`bootflow` is a 32-bit value written by Windows and by this application:

| Bits | Meaning |
|------|---------|
| 0–10 | Scenario: 0 = normal, 1 = FFU flashing mode, 2 = Windows update (Update OS), 3 and 4 = ? |
| 11–21 | Context of the scenario. For scenario 1: 4 = flash from the SD card |
| 22 (`0x400000`) | `BootFlowBatteryChargingMode`: off-mode charging allowed **for this boot** |
| 23 (`0x800000`) | With ForceFFU: skip the flashing mode once, then cleared |
| 24 (`0x1000000`) | In scenario 2: signal the event group `B7972C36-8A4C-4A56-8B02-1159B52D4BFB` (`PowerOnSdSlot`: turn on the SD card slot) |

Bit 22 is cleared each time `StartCharge` ends, so it's used by one boot only. It stays set when the phone is powered off from the charging loop.

Who sets bit 22 under Windows is not known. It's set after a power off with the **power key**, and not after `shutdown /s` (see [Tests](#tests)). In `C:\Windows\System32`, only `bcdedit.exe` and `spsreng.dll` hold the constant `0x25000AAA`.

## Charging

### Charging decision

`StartCharge`:

1. Opens the [log](#charge-log), initialises the display and locates the [Charger protocol](./chargerdxe.md#charger-protocol). If anything fails, the boot goes on without charging.
2. Skips everything if ForceFFU is set or the threshold is 255.
3. Reads the battery. If the read fails with "device not ready" or "I/O error", goes to threshold charging. With another error: picture "unknown", 8 s, power off.
4. **State of charge below the threshold**: [charging loop](#charging-loop), mode 1 (threshold charging). The phone can't boot before the threshold is reached.
5. Scenario 2 (update): the threshold is raised by 8 points and checked again.
6. Other scenario than 0: end.
7. `bootflow` bit 22 clear: "Off-mode charging is NOT enabled for this boot.", end.
8. `offmodecharging` is No: "Off-mode charging is NOT enabled on this device.", end.
9. Charging loop, mode 2 (**off-mode charging**), target 100 %.
10. After the off-mode charging loop, if the state of charge is at or above the threshold, starts charging to 100 % again without waiting: the battery goes on charging while Windows boots.

### Off-mode charging

This is the "charge without starting Windows" mode. Microsoft wrote it, Nokia left it off. To turn it on, from an administrator shell on the phone:

```
bcdedit /set {globalsettings} offmodecharging Yes
```

Three conditions are needed at power-on:

| Condition | Otherwise |
|-----------|-----------|
| `offmodecharging` = Yes | Windows boots |
| `bootflow` bit 22 set: the phone was powered off with the power key | Windows boots |
| A charger is connected | "No source connected. Exit Off Charging Mode", Windows boots |

> [!NOTE]
> Plugging a charger in a phone that is off turns it on. With this setting, the phone then stays in the charging mode until someone holds the power key: Windows isn't running, so the phone isn't reachable.

### Charging loop

`Charge(target, mode)` calls `StartCharging(This, MaxCurrent, target, &Token)` of [ChargerDxe](./chargerdxe.md#startcharging), then loops. The battery is read every second, which also runs the [charging steps of ChargerDxe](./chargerdxe.md#getstatus).

| Event | Threshold charging (1) | Off-mode charging (2) |
|-------|------------------------|-----------------------|
| State of charge ≥ threshold | Ends, Windows boots | — |
| State of charge < threshold | Goes on | Ends |
| No charger at the start | Picture for 5 s, power off | Windows boots |
| Power key held more than 2 s | Only turns the screen on | Ends, Windows boots |
| Power key pressed | Turns the screen on | Same |

Then the status given by the [completion token](./chargerdxe.md#completion-token):

| Status | Meaning | Action |
|-------:|---------|--------|
| 1 | Success | Mode 1: ends. Mode 2: "Off charging success. Loop.", **stays in the mode** if a USB charger is still connected, else powers off |
| 2, 5 | Overheating, timeout | Pauses for 300 s, then starts charging again |
| 3, 4 | Voltage, current out of range | Logged only |
| 6, 7, 8, 9, 10, 12, 13 | Aborted, device error, extreme cold, charging not supported, no battery, source voltage invalid, source current invalid | Picture "unknown", 8 s, power off |
| 11 | Source not detected (charger unplugged) | Powers off |
| 14, 15 | Request of the driver | Powers off, resets |

`ChargerDxe` only documents the statuses 1, 2, 6, 10 and 11, plus the battery status of the PMIC.

### Charge current

`MaxCurrent` starts at 500 mA. The application then opens `EFI_USBFN_IO_PROTOCOL` and reads the port type (`DetectPort`):

| Port type | `MaxCurrent` |
|-----------|-------------:|
| 1 standard (PC), 4 invalid dedicated charger | 500 mA |
| 2 charging downstream, 3 dedicated charger (wall charger) | 1500 mA |
| 5 (not in the UEFI specification ?) | 900 mA |
| Other, or no port detected | 500 mA |

When it changes, charging is restarted with the new value. It's an input limit: the battery current is still limited by the [temperature table of ChargerDxe](./chargerdxe.md#temperature-tables) (875 mA at most).

On a PC port (types 1, 2, 5), the phone enumerates as a HID device without function, VID `0x045E`, PID `0x062A` (1 interrupt IN endpoint `0x82`, 64 bytes), probably only to be allowed to draw current ?

### Screen

Pictures are in `\Windows\System32\boot\ui` (compressed `.bmpx` files). Two pictures alternate every second, and the screen turns off after 10 s without a key. On the Lumia 520, the DisplayPowerState protocol (`F352021D-9593-4432-BF04-67B9F3B76008`) is missing from the UEFI: the screen is only cleared, not powered off.

| Screen number | File | Used for |
|--------------:|------|----------|
| 2 × n | `boot.battery.<n>.bmpx`, n = 0–11 | Off-mode charging |
| 2 × n + 1 | `boot.battery.pluggedin.<n>.bmpx` | Off-mode charging |
| 24, 25 | `boot.battery.1.red.bmpx`, `boot.battery.pluggedin.1.red.bmpx` | Threshold charging |
| 26 | `boot.battery.unknown.bmpx` | Error |

In off-mode charging, n = state of charge / 10 + 1 (0 when the battery is at 0 %). For example 66 % alternates the screens 14 and 15. At 100 %, only the screen 23 is used.

### Charge log

`\Windows\System32\CHARGELOG.txt` on the EFIESP partition (`C:\EFIESP\Windows\System32\CHARGELOG.txt` under Windows), UTF-16, 102,400 bytes. Each boot adds a block starting with `-!-!-!-`. The bitmap lines ("Charge bitmap cache miss for screen 16") show how far the charge went, because each picture is loaded once per session.

If the file `\Windows\System32\boot\UEFIChargingLogToDisplay.txt` exists on the EFIESP partition, the messages are also displayed on the screen.

### Tests

On a Lumia 520, 2026-12-15, `offmodecharging` = Yes, wall charger:

| Power off | Result |
|-----------|--------|
| `shutdown /s /t 0` (SSH) | Windows boots. Log: "Off-mode charging is NOT enabled for this boot." |
| Power key | Battery picture, Windows not started. 66 % → 70 % or more in 10 min 24 s in a single session, no watchdog reset. A short press shows the picture, a long press boots Windows |
| Power key | From 73 %, one session of 1 h 08. Windows then reports 100 % (4039 mV, 30 °C) |

Not tested: staying plugged in long after the end of the charge, unplugging the charger in this mode, changing the battery after the power off.

Before that, with `offmodecharging` = No, the log shows a threshold charging from 2 % to 5 %.

## FFU flashing mode

`StartFFULoader` starts the flashing mode when one of these is true:

- scenario 1 (it's set back to 0 first);
- ForceFFU (BCD `0x26000203`), unless it's skipped once by `0x26000202` or `bootflow` bit 23;
- `MMOSBootFlag` is not 0 **and** a handle has the protocol `75CF4C87-0339-47A3-B45D-4C4684657D63` (a boot image already in memory ?). The variable is then set to 0.

It displays `boot.ffuloader.bmpx`, and takes the image from:

| Source | Details |
|--------|---------|
| USB (default) | `SimpleWinphoneIo` driver (protocol `BDE900DD-190A-4C7D-9663-16BA8ED88B55`) on top of `EFI_USBFN_IO_PROTOCOL` |
| SD card (context 4) | `\Flash.ffu` on the removable media, log written to `\Flash.ffu.log` |
| Protocol `75CF4C87-…` | Runs the command 18 alone |

USB descriptors: VID `0x045E`, PID `0x062A`, class `FF`/`FF`/`FF`, bulk OUT `0x01` and bulk IN `0x82`, `MSFT100` and `WINUSB` descriptors, `DeviceInterfaceGUID` `{82809dd0-51f5-11e1-b86c-0800200c9a66}`. A USB 3.0 descriptor set exists too.

Each command is one byte (`CHostConnector::HandleOpcode`):

| Command | Action |
|--------:|--------|
| 1 | Returns the device information (platform name, …) |
| 2, 20 | Flashes a signed FFU (20 = "fast flash") |
| 7 | Ends the session |
| 8 | Aborts |
| 9 | `CFileFlasher`: receives a file ? |
| 10 | Ends the session and resets the phone |
| 16 | Receives a WIM image and boots it (sets scenario 1 first, so the next boot comes back here) |
| 17 | Returns a 16-byte id: hash of the `DeviceID` variable |
| 18 | `ExternalWimFlasher`: boots the WIM of the protocol `75CF4C87-…` ? |
| 19 | Changes the boot mode (protocol `BE464946-9787-4FEB-BD71-14C1C52D69D1`), then resets |

The FFU must start with a `SignedImage ` header and pass the signature check, then each block is compared with the hash table. If the variable `ANTI_THEFT_ENABLED` (GUID `1A597235-6378-4910-9F8B-720FEE9357A3`) exists, the manifest must have `AntiTheftVersion` ≥ 1.1. After a flash, the phone is reset.

It's the Microsoft flashing mode. The Nokia one is `NokiaFlashApp`, started by [NokiaBootMgrApp](./nokiabootmgrapp.md#start-flag).

## Partition table

`StartIULoader` checks the GPT of the eMMC **at each boot** (`RepairTables`):

| Primary GPT | Backup GPT | Action |
|-------------|------------|--------|
| Valid | not read | Updates the last usable LBA and the backup LBA from the size of the disk. If the last partition is named `DATA`, extends it to the end of the disk. Writes only if something changed |
| Invalid | Valid | Rebuilds the primary GPT from the backup |
| Invalid | Invalid | Error |

In the update scenario (2), it also turns on the SD card slot if `bootflow` bit 24 is set, and rewrites the backup GPT from the primary one.

## USB mass storage

`StartMassStorage` exposes the first block device (the whole eMMC ?) as a USB disk, then resets the phone:

- VID `0x045E`, PID `0x9006`, class `08`/`06`/`50` (SCSI, bulk-only), endpoints `0x01` and `0x82`.
- Pictures `boot.ums.waiting.bmpx`, `boot.ums.connected.bmpx`, `boot.ums.disconnected.bmpx`. They are missing from the phone examined, so the screen stays black ?
- It gives up after 120 s without a connection. The option `APPTIMEOUT=<s>` limits the whole session.

It's not the mass storage of the [engineering SBL3](../boot/sbl3.md#usb-mass-storage), which the [camera key](./nokiauefihotkeyapp.md) starts. Here it runs in the UEFI, and the request is a UEFI variable, see below.

## Patched copy

The header checksum of this copy is right, but its SHA-256 is **not the one in the Microsoft signature**: the file was modified after it was signed. What was found:

| Address | Change |
|---------|--------|
| `0x4B1228` | Name of the variable that starts the mass storage: `Heathcliff74MSM`, the pseudonym of the author of [WPinternals](https://github.com/ReneLergner/WPinternals). The original name is unknown |
| `0x402ABC` | When the variable is not 0, jumps to `0x468DAC` |
| `0x468DA8` | `ApplyBootDebugPolicy` returns 0. Its body is replaced by the code at `0x468DAC`: deletes the variable, flushes the variables (protocol `F9085B9D-…`), then calls `StartMassStorage` |
| `0x471CF8` | `ManageSecureBootPolicyInternal` returns 0: the secure boot policy of the file is never applied |

So WPinternals probably installed this copy when it [unlocked the bootloader](../unlock_bootloader/Readme.md), to have its own mass storage mode and to keep the secure boot policy unchanged ? An original file was not available for a comparison: there may be other changes. The charging code shows no sign of a change, but that isn't proven.

## UEFI variables

| Variable | GUID | Use |
|----------|------|-----|
| `OsNonStandardBoot` | `F6A8718B-1707-4AC8-A1A3-17EA975FAAE7` | Set to 0 in a normal boot |
| `Heathcliff74MSM` | `A0C1E541-73CE-467F-88EC-D44F9234504A` | Starts the mass storage ([patched](#patched-copy)), deleted first |
| `MMOSBootFlag` | `A0C1E541-73CE-467F-88EC-D44F9234504A` | 4 bytes. Set by [NokiaBootMgrApp](./nokiabootmgrapp.md#noky--boot-the-mmos). Used for the [flashing mode](#ffu-flashing-mode). If its attributes are not 7, it's written again as 0 with attributes 7 |
| `DeviceID`, `CopyOfDeviceID`, `DeviceIDVersion` | `77FA9ABD-0359-4D32-BD60-28F4E78F784B` | 32, 8 and 4 bytes, see below |
| `ANTI_THEFT_ENABLED` | `1A597235-6378-4910-9F8B-720FEE9357A3` | Read before an FFU flash |
| `PPI`, `UIPPI` | `882F8C2B-9646-435F-8DE5-F208FF80C1BD` | Request to clear the TPM, written before an FFU flash |

### Other steps

- **Device id** (`DeviceUniqueId`): if `DeviceID` or `CopyOfDeviceID` is missing or has a wrong size, makes a new one. `DeviceID` is 32 random bytes (`EFI_RNG_PROTOCOL`). `CopyOfDeviceID` is the first 8 bytes of the SHA-256 of `MicrosoftDeviceGuidSALT` + `DeviceID`.
- **Boot options clean-up** (`StartBootOrderCleanUtility`): if `\Windows\System32\boot\FirstBootPostFlash.Done` doesn't exist on the EFIESP partition, deletes the variables `BootOrder` and `Boot00…` (attributes 7), then creates the file. So it runs once after a flash.

## Protocols and GUIDs

| GUID | Name | Usage |
|------|------|-------|
| `840CB643-8198-428A-A8B3-A072CE57CDB9` | Charger protocol, from [ChargerDxe](./chargerdxe.md#charger-protocol) | `+0x00` status, `+0x04` start charging, `+0x08` revision. With the revision `0x10002`, uses `+0x0C` instead of `+0x00` (also gives the voltages, the temperature and the USB current). `ChargerDxe` has `0x10001` |
| `32D2963A-FE5D-4F30-B633-6E5DC55803CC` | `EFI_USBFN_IO_PROTOCOL` | Port type, charging enumeration, flashing, mass storage |
| `F352021D-9593-4432-BF04-67B9F3B76008` | DisplayPowerState protocol | `+0x04` screen on (2) / off (1). Missing on the Lumia 520 |
| `BDE900DD-190A-4C7D-9663-16BA8ED88B55` | SimpleWinphoneIo protocol | Installed by this application for the USB flashing |
| `E52500C3-4BF4-41A5-9692-6DF73DBFB9FE` | CheckSig protocol | Installed by this application to check the FFU signature. `NokiaFlashApp` holds the same GUID |
| `75CF4C87-0339-47A3-B45D-4C4684657D63` | ? | Boot image in memory ? |
| `BE464946-9787-4FEB-BD71-14C1C52D69D1` | Boot mode management protocol ? | FFU command 19 |
| `F9085B9D-9304-40FB-8FE0-4AEE3B1A784B` | Variable flush protocol ? | `+0x04`, used by the [patch](#patched-copy) |

## Open questions

- Which part of Windows sets the bit 22 of `bootflow` at a power off.
- Whether a battery pulled out without a power off leaves the bit clear (then Windows boots on a charger).
- Whether the application turns off the 5-minute [watchdog](./nokiabootmgrapp.md#watchdog) left by `NokiaBootMgrApp`. In the tests it never fired in 1 h 08.
- The scenarios 3 and 4.
- The exact list of the changes made by the patch.

## See also

- [ChargerDxe](./chargerdxe.md) — does the charging.
- [NokiaBootMgrApp](./nokiabootmgrapp.md) — runs before, charges only below 20 % and only for its own modes.
- [NokiaUefiHotkeyApp](./nokiauefihotkeyapp.md) — the other application of the EFIESP partition.
- [UEFI](../boot/uefi.md) — the firmware volume and the boot flow.
- [Key combinations](../windows_keys/README.md)
- [Windows partitions](../windows_partitions/README.md) — EFIESP, MMOS.
