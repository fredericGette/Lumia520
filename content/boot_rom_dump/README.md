# Dump the Boot ROM (PBL) of an unlocked Lumia 520

This page explains how to dump the **PBL** (Primary Boot Loader) — the on-SoC
**Boot ROM** at physical `0x00000000`, the trust root of the MSM8227 / MSM8930
family — to a microSD card, on an **unlocked** Lumia 520.

The Boot ROM is **not** stored in the eMMC and cannot be read from a partition:
it is masked into the SoC. It is dumped by adding a `0x0` region to the SBL3
"RAM dump" region list, flashing that patched SBL3, and triggering SBL3's
download mode, which writes one `.BIN` file per region to the microSD card.

The result is a 128 KiB `BOOTROM.BIN` whose first bytes are the ARM exception
vector table, followed by the PBL code. Its banner strings are:

```
QUALCOMM COPYRIGHT 2011
BOOT ROM VERSION: 2.0
QHSUSB VERSION: 02.02.07
```

> [!NOTE]
> This was done on a Lumia 520 (RM-914) unlocked with [wpi](../unlock_bootloader/Readme.md)
> (secure boot off, "Not For Resale"), running the *engineering* SBL3
> (`Engineering-SBL3-Lumia-520.bin`). The exact byte offsets below are for that
> build (`collins_engine_8227_integration`).

---

## Prerequisites

- An **unlocked** Lumia 520: engineering SBL3 flashed, secure boot disabled
  (the phone shows "Not For Resale" at boot).
- A Windows PC, an USB cable, and a FAT32 **microSD card** in the phone slot.
- The WinUSB / QDLoader drivers (installed with [wpi](https://github.com/fredericGette/wpi)
  / WPInternals / WDRT).
- Python 3 on the `PATH` (`python` or the `py` launcher). The .NET Framework C#
  compiler (`csc.exe`, part of Windows) only if you rebuild `lumiatool.exe`.
- SSH to the phone ([wp81Sshd](../developer_device/README.md)) to collect the
  dump — or an SD card reader on the PC.
- At least ~600 MiB free on the microSD card: the dump also writes the whole
  SDRAM (`EBICS0.BIN`, ~512 MiB), which takes a few minutes.

> [!WARNING]
> This rewrites SBL3, and the mass-storage mode used to write it is itself
> provided by SBL3. If a wrong image is flashed and the phone no longer reaches
> SBL3, the only way back is the PBL emergency download mode (`05C6:9008`) with
> an [emergency programmer](../boot/programmer.md). The tools refuse to patch an
> SBL3 build they don't recognise, and verify the write before you reboot. Keep
> `SBL3-backup.bin`: see [Restore the original SBL3](#restore-the-original-sbl3).

---

## How it works

SBL3 has its own **download mode** ([sbl3.md](../boot/sbl3.md#download-mode)).
On this phone, holding the camera key at power-on enters it (tested: with
`rdcookie.txt` and `rtcookie.txt` on the card, the engineering SBL3 dumps the
memory regions). SBL3 itself reads no key: it only checks the download cookie in
System IMEM. The key is read by
[NokiaUefiHotkeyApp](../uefi_modules/nokiauefihotkeyapp.md), started by the UEFI:
it writes this cookie, then resets the phone. So the key needs a working UEFI. On entry it runs
`boot_ram_dumps_to_sd_card`, which — **only if secure boot is disabled** —
initialises the "memory debug" region list and writes one `.BIN` per region to
`/mmc1/` (the microSD card).

The region list is built by `dload_mem_debug_target_init()` from two sources:

1. A **static table** (`0x8FF43B58`, 16-byte entries `{addr, size, desc, name}`),
   ending with an all-zero terminator. Its loop is:

   ```c
   for (j = 0; ; ++j) {
       if (table[j].addr == 0) break;   // <- addr 0 is the sentinel
       dload_debug_add_region(1, table[j].addr, table[j].size, table[j].desc, table[j].name);
   }
   ```

   Because `addr == 0` is the terminator, the table **cannot** express a `0x0`
   region — this is exactly why the stock region list starts at `0x20000`.

2. A few **hardcoded** `dload_debug_add_region()` calls, including an expendable
   172-byte "CPU register" snapshot:

   ```c
   dload_debug_add_region(1, 0x2E02FF54, 0xAC, "CPU registers", "CPU_REG.BIN");
   ```

`boot_process_sd_dumps()` already special-cases `base == 0`: it byte-copies the
first 512 bytes from address 0 into a buffer, then direct-writes the rest. So the
dump path **can** read `0x0`; the only missing piece was a `0x0` region in the
list.

**The patch** therefore replaces the hardcoded `CPU_REG` region with the Boot
ROM region:

```c
dload_debug_add_region(1, 0x0, 0x20000, "Boot ROM", "BOOTROM.BIN");
```

`patch_bootrom.py` performs this replacement (25 bytes changed) and pads the
image to a 512-byte boundary. The SBL3 image signature is invalidated, but that
is irrelevant on an unlocked phone: the wpi unlock rewrites
`boot_pbl_is_auth_enabled()` to always return 0 (`MOV R0,#0` at file offset
`0x27BD8`), so the image is not authenticated and the SD dump is allowed.

> [!IMPORTANT]
> The wpi unlock **already modifies** the engineering SBL3 on the phone (it
> patches `boot_pbl_is_auth_enabled` to `MOV R0,#0`). So always patch **the
> phone's current SBL3** (backed up with `lumiatool read`), not a fresh copy of
> `Engineering-SBL3-Lumia-520.bin`, or you will revert that patch.
> `patch_bootrom.py` refuses an input without it (`--force` overrides).

---

## Procedure

### 1. Build the tool (optional)

A prebuilt `tools\lumiatool.exe` is included. To rebuild it from source, in the
`tools` folder (it opens the "Qualcomm MMC Storage" disk exposed by
mass-storage mode and reads/writes raw sectors):

```bat
cd tools
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /unsafe /platform:anycpu /out:lumiatool.exe lumiatool.cs
```

`lumiatool.exe` commands:

| Command | Action |
|---|---|
| `lumiatool find` | Wait for the "Qualcomm MMC Storage" disk (mass-storage mode) |
| `lumiatool read <out.bin>` | Read the whole SBL3 partition (sector `0xA000`, 2 MiB) |
| `lumiatool write <in.bin>` | Write an image to the SBL3 partition (sector `0xA000`) |
| `lumiatool massstorage` | From Windows Phone (USB connected): send `NOKR`, wait for the bootloader (`066E`), then send `NOKM` to switch to mass-storage mode |
| `lumiatool nokm` / `nokr` | Send a single USB `NOKM` / `NOKR` command (not needed; the camera key is simpler) |

### 2. Enter mass-storage mode

Power the phone off, then **hold the `camera` button while powering on** (black
screen). With an unlocked bootloader this boots into SBL3 download / mass-storage
mode: the phone enumerates as `VID_05C6&PID_9006` and exposes the whole eMMC as a
"Qualcomm MMC Storage" disk. Confirm with `lumiatool find`. (With a Linux PC, first
[limit the size of the transfers and turn off the automatic mounting](../boot/sbl3.md#use-with-linux).)

> [!NOTE]
> Download mode first tries the SD-card dump. If `rdcookie.txt` and
> `rtcookie.txt` are still on the card from an earlier run, the phone dumps
> ~512 MiB and then **resets**, so it never stays in mass-storage mode. Delete
> them (or remove the card) before this step.

### 3. Back up, patch and flash SBL3

Run the following in an **elevated** PowerShell (raw disk access requires
Administrator — it cannot be done from a low-integrity sandbox):

```powershell
cd tools
powershell -ExecutionPolicy Bypass -File flash_sbl3.ps1
```

`flash_sbl3.ps1` backs up the current SBL3 to `SBL3-backup.bin` (an existing
backup is kept, so a second run still starts from the original), patches it with
`patch_bootrom.py` into `SBL3-patched.bin`, writes it to sector `0xA000`, and
reads the whole partition back to check it is identical. It stops at the first
failure; nothing is written if the backup or the patch fails. Log:
`flash_sbl3.log`. Reboot only if it ends with `FLASH OK`.

### 4. Reboot to Windows Phone 8.1

Force a restart (hold `volume down` + `power` ~10 s, until it vibrates) so the
phone boots the patched SBL3 normally.

### 5. Prepare the microSD card

Over SSH, create the two cookie files at the root of the SD card (`D:\`):

```bat
echo rdcookie > D:\rdcookie.txt
echo rtcookie > D:\rtcookie.txt
```

- `rdcookie.txt` — the dump is done **only** if this file exists.
- `rtcookie.txt` — the phone resets **after** the dump.

### 6. Trigger the dump

Camera-boot again (power off, hold `camera`, power on). On entry the patched SBL3
dumps every region to `D:\` — including `BOOTROM.BIN` — then resets (because of
`rtcookie.txt`).

### 7. Collect and verify

Once the phone is back on the start screen, download the dump:

```bat
scp <phone-ip>:D:/BOOTROM.BIN .
python verify_bootrom.py BOOTROM.BIN
```

`BOOTROM.BIN` is 131 072 bytes (`0x20000`). The dump also contains one file per
region (`CODERAM.BIN`, `IMEM_A.BIN`, …), a `load.cmm` script for a JTAG
debugger, and a large `EBICS0.BIN` (the whole SDRAM at `0x80000000`, ~512 MiB).

Then delete `D:\rdcookie.txt` and `D:\rtcookie.txt` (and the dump files), or
the next camera boot will dump again instead of staying in mass-storage mode.

---

## Restore the original SBL3

The patched SBL3 is otherwise identical (it only loses the 172-byte `CPU_REG.BIN`
from future dumps), so it can stay on the phone. To go back, enter mass-storage
mode again (step 2) and, in an elevated prompt in the `tools` folder:

```bat
lumiatool write SBL3-backup.bin
lumiatool read SBL3-verify.bin
```

and check that `SBL3-verify.bin` is identical to `SBL3-backup.bin` (e.g.
`fc /b SBL3-verify.bin SBL3-backup.bin`) before rebooting.

---

## Tools

| File | Description |
|---|---|
| [`tools/lumiatool.cs`](tools/lumiatool.cs) | C# source of the raw-disk / NOKx helper (WinUSB + SetupAPI + raw `ReadFile`/`WriteFile`). Compile with `csc.exe`. |
| [`tools/lumiatool.exe`](tools/lumiatool.exe) | Prebuilt `lumiatool.cs`. |
| [`tools/patch_bootrom.py`](tools/patch_bootrom.py) | Python script that turns an SBL3 image into a "BOOTROM" one (replaces the `CPU_REG` region with `{0x0, 0x20000, BOOTROM.BIN}`). Refuses unknown builds and inputs without the wpi patch. |
| [`tools/flash_sbl3.ps1`](tools/flash_sbl3.ps1) | Elevated PowerShell that backs up, patches, flashes and verifies SBL3 in one go. |
| [`tools/verify_bootrom.py`](tools/verify_bootrom.py) | Python script that checks a dump is the genuine PBL (ARM vectors + banner strings). |

The patch offsets are file offsets, counted from the start of the file (so they
include the 40-byte image header):

| File offset | Before | After | Meaning |
|---:|---|---|---|
| `0x2AC5C` | `MOV R2,#0xAC` (`ac20a0e3`) | `MOV R2,#0x20000` (`0228a0e3`) | region size 172 → 128 KiB |
| `0x2ADA8` | `0x2E02FF54` | `0x00000000` | region address (literal pool) → `0x0` |
| `0x2AD8C` | `"CPU_REG.BIN"` | `"BOOTROM.BIN"` | output filename |
| `0x2AD98` | `"CPU registers"` | `"Boot ROM"` | region description |

They correspond to the runtime addresses `0x8FF2AC34`, `0x8FF2AD80`,
`0x8FF2AD64` and `0x8FF2AD70` (`file offset = address − 0x8FF00000 + 0x28`).
The literal pool entry at `0x2ADA8` holds the only copy of `0x2E02FF54` in the
image, and its only reference is the `LDR R1,[PC,#0x150]` of this call (file
offset `0x2AC50`), so zeroing it changes nothing else.

> [!NOTE]
> These are addresses of the **engineering** build. `sbl3.md` gives the
> addresses of the retail build, except in its "Engineering version" section.

---

## See also

- [Boot](../boot/README.md) — the boot chain (PBL → SBL1 → SBL2 → SBL3 → UEFI).
- [SBL3](../boot/sbl3.md) — its download mode and the region list.
- [Physical Memory Mapping](../memory/README.md) — `0x0` = Boot ROM.
- [Unlock the bootloader](../unlock_bootloader/Readme.md) — how the phone is unlocked (engineering SBL3 + HACK partition).
