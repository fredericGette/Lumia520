# Dump the decrypted WCNSS (RIVA) firmware of an unlocked Lumia 520

This page explains how to read back the **decrypted** WCNSS firmware — the
"RIVA" image that runs on the WCNSS ARM core (Wi-Fi / Bluetooth / FM) inside the
MSM8930 — from its RAM carve-out at physical `0x8F000000`–`0x8F700000` (7 MiB),
on an **unlocked** Lumia 520.

The stock image `qcwcnss8930.mbn` is a signed ELF whose code segments are
**encrypted** (entropy ~8.0); TrustZone decrypts them in place at load, so the
file on its own is not studyable. The decrypted image exists only in the
xPU-protected carve-out, which the apps processor cannot read while the
subsystem is up.

The only HLOS way to drop that xPU protection is to **unload** the image
(`tzbsp_pil_unlock_area`, SMC `0x806`), but on a stock phone that SMC **scrubs
the region to zero as it unlocks it** — so every unload-then-read returns
zeros (see [tz.md](../boot/tz.md#unlocking-a-region-tzbsp_pil_unlock_area-smc-0x806)).
This section removes that scrub with a **one-byte patch to the `TZ` partition**,
after which the unload leaves the decrypted firmware in place to be read.

The result is a 7 MiB `wcn.bin` (≈2.0 MiB non-zero): file offset `0` is the ARM
exception vector table, its reset vector branches to the entry `0x8F001228`
(the stock `.mbn` `e_entry`), and it carries RIVA strings such as:

```
RIVA ... WCNSS ... boot_exception_c_handlers.c
Copyright (c) 2004,2005,2006,2007,2009 by QUALCOMM, Incorporated.
```

> [!NOTE]
> This was done on a Lumia 520 (RM-914) unlocked with
> [wpi](../unlock_bootloader/Readme.md) (secure boot off, "Not For Resale").
> The byte offset below is for the `TZ` image reversed in
> [tz.md](../boot/tz.md) (`TZ.img`, code at `0x2A000000`).

---

## Prerequisites

- An **unlocked** Lumia 520 (engineering SBL3 flashed, secure boot disabled —
  the phone shows "Not For Resale" at boot).
- A Windows PC, a USB cable, and the WinUSB / QDLoader drivers (installed with
  [wpi](https://github.com/fredericGette/wpi) / WPInternals / WDRT).
- Python 3 on the `PATH`.
- SSH to the phone ([wp81Sshd](../developer_device/README.md)) and the
  `wp81powertool` + `wp81MemDump` driver already deployed on it (see
  [How it works](#how-it-works)).
- A way to **power-cycle / reboot** the phone by hand: the dump takes Wi-Fi
  down, so an SSH-over-Wi-Fi session drops during it (see step 5).

> [!WARNING]
> This rewrites the `TZ` partition, which is loaded and (on a secure-boot phone)
> authenticated by [SBL2](../boot/sbl2.md) **before** SBL3 even runs. The
> mass-storage mode used to write it is provided by SBL3, so a `TZ` that stops
> the phone before SBL3 **cannot** be fixed from mass-storage — the only way
> back is the PBL emergency download mode (`05C6:9008`) with an
> [emergency programmer](../boot/programmer.md). `tzflash.ps1` refuses to write
> unless the target sector already holds a valid `TZ` header, backs up the
> current image first, and verifies the write before you reboot. Keep that
> backup: see [Restore the original TZ](#restore-the-original-tz).

---

## How it works

### Why the stock unload returns zeros

`tzbsp_pil_unlock_area(ch)` (SMC `0x806`, sent by
[qcpil8930.sys](../drivers/qcpil8930.md) on an image unload) unlocks a
subsystem's memory through one of two helpers that both call
`tzbsp_subsys_unlock(ch, zero, …)`:

| Helper | call | effect |
|---|---|---|
| `tzbsp_pil_unlock_xpu` (`0x2A000B12`) | `tzbsp_subsys_unlock(ch, **0**, …)` | drop xPU, **no scrub** |
| `tzbsp_pil_unlock_xpu_zero` (`0x2A000B46`) | `tzbsp_subsys_unlock(ch, **1**, …)` | drop xPU, **scrub to zero** |

Inside `tzbsp_subsys_unlock` the `_rt_memclr_A` + dcache-flush loop is gated on
that `zero` argument, while the xPU/blacklist tear-down that actually makes the
region readable runs **regardless**. For a *running* subsystem the branch
selector `sub_2A003344` is fuse-gated and **false** on a retail/engineering
Lumia 520, so the unlock always takes the zeroing variant. Full analysis:
[tz.md](../boot/tz.md#unlocking-a-region-tzbsp_pil_unlock_area-smc-0x806).

### The patch

Turning the zeroing variant into the non-zeroing one is a single byte: in
`tzbsp_pil_unlock_xpu_zero`, change the `zero` argument from `1` to `0`.

```
0x2A000B5C:  MOVS R1,#1  (01 21)  ->  MOVS R1,#0  (00 21)
```

In the `TZ` image this is **file offset `0xB84`, `0x01` → `0x00`**
(`file offset = address − 0x2A000000 + 0x28`). The patched site becomes
byte-identical to the no-scrub sibling at `0x2A000B28`. The xPU tear-down is
untouched, so the unlock still exposes the region — it just no longer wipes it.

`patch_tz.py` finds the site by byte-pattern (so it still works on a slightly
different `TZ` revision), checks the no-scrub sibling is present, and flips the
one byte.

### Why an unsigned TZ boots

No re-signing is needed. On a wpi-unlocked phone, SBL1's `HACK` shellcode clears
`GlobalIsSecurityEnabled` every boot **and** the flashed SBL2 does not
authenticate the images it loads (see
[Unlock the bootloader](../unlock_bootloader/Readme.md) and
[sbl2.md](../boot/sbl2.md#image-authentication): images are checked *only if
secure boot is enabled*). `TZ` is loaded by SBL2, so the patched, unsigned `TZ`
loads and runs — confirmed: the phone reboots and rejoins Wi-Fi normally.

### The dump path

`wp81powertool --dump wcn` (from the `wp81powertool` project) + the
`wp81MemDump.sys` kernel driver do the read:

1. Load/open the driver while networking is still up.
2. The tool opens `\\.\PIL` and sends IOCTL `0x9C412408`
   (`IOCTL_PIL_UNLOAD_IMAGE`) with the WCN RPE-client GUID
   `{93367D0F-35CE-4EC4-8E38-BB33030C58B2}` to
   [qcpil8930.sys](../drivers/qcpil8930.md), which runs the SMC `0x806` unlock on
   channel 6. **This kills Wi-Fi / BT / FM** (Wi-Fi *is* the WCNSS).
3. One IOCTL (`IOCTL_MEMDUMP_DUMP`): the tool passes the carve-out base, size and
   output path for the chosen region (for `wcn`: `0x8F000000`, `0x700000`,
   `wcn.bin`), and the driver `MmMapIoSpace(0x8F000000, 0x700000, MmNonCached)`
   and writes `C:\Data\Users\Public\wcn.bin` from the kernel — so it completes
   locally even though Wi-Fi (and the SSH session) just dropped.

The driver must be test-signed and registered (service `wp81MemDump`, loaded by
`NtLoadDriver`); the exe registers/loads it automatically on first use. The same
driver dumps the other subsystem carve-outs (`--dump amss-sw|amss-fw|adsp`).

---

## Procedure

### 1. Enter mass-storage mode

Switch the phone to SBL3 mass-storage mode (camera-boot, or
`lumiatool massstorage`): it enumerates as `VID_05C6&PID_9006` and exposes the
whole eMMC as a "Qualcomm MMC Storage" disk. Identify its disk number:

```powershell
cd tools
.\tzflash.ps1 -Action list        # the phone = a small (few-GB) Qualcomm / MMC disk
```

### 2. Back up, patch and flash the TZ partition

In an **elevated** PowerShell (raw disk access needs Administrator). The `TZ`
partition is sectors `0xE000`–`0xE3E7` (`0x3E8` sectors = `0x7D000` bytes);
`tzflash.ps1` reads/writes it on the Qualcomm MMC disk:

```powershell
# N = the phone's disk number from step 1
.\tzflash.ps1 -Action read  -DriveNumber N -Out TZ-live.img
.\tzflash.ps1 -Action patch -In TZ-live.img -Out TZ-live-patched.img
.\tzflash.ps1 -Action write -DriveNumber N -In TZ-live-patched.img
```

- `read` dumps the live `TZ` (verify it shows a valid `TZ` header: `id=0x19`,
  `load=0x2A000000`).
- `patch` flips the one byte (file offset `0xB84`, `0x01` → `0x00`); it aborts
  if the scrub byte is not where expected, so a different revision fails safe.
- `write` re-reads the target sector and **refuses** unless it already holds a
  valid `TZ` header (guards against the wrong disk), auto-backs-up the current
  image to `TZ-live-backup-<timestamp>.img`, writes, then reads back and
  compares. Reboot only if it prints `FLASH OK`.

> [!IMPORTANT]
> Patch **the phone's own `TZ-live.img`**, not the `TZ.img` from an FFU — the
> live image may be a different revision, and `patch_tz.py` keys off the exact
> instruction bytes.

### 3. Reboot to Windows Phone 8.1

Leave mass-storage mode and let the phone boot normally. It now runs the patched
`TZ` (Wi-Fi/SSH come back as usual).

### 4. Dump the carve-out

The dump unloads WCNSS, so **Wi-Fi drops mid-command** and the SSH session dies.
A plain foreground `--dump wcn` still finishes locally (an abrupt Wi-Fi loss
does not kill the running process), but then the phone has no network until a
reboot — and a cleanly-closed SSH channel *does* kill a detached child, so chain
the reboot into the **same** foreground command:

```bat
cd /d C:\Data\Users\Public & wp81powertool.exe --dump wcn & shutdown /r /t 8 /f
```

The SSH call will hang when Wi-Fi drops (expected). The driver writes
`C:\Data\Users\Public\wcn.bin`, then `shutdown /r` reboots the phone (runs
locally, no network needed) and Wi-Fi returns.

> [!NOTE]
> Rename any earlier `wcn.bin` first so a fresh dump is unambiguous. A pre-patch
> dump is all zeros; a post-patch dump is ≈2.0 MiB non-zero.

### 5. Collect and wrap as ELF

Once the phone is back on Wi-Fi:

```bash
scp <phone-ip>:C:/Data/Users/Public/wcn.bin wcn.bin
# wrap the flat dump at its load address, with vector symbols + mbn sections:
python tools/wcn_elf.py wcn.bin wcn.elf
```

`wcn.bin` is `0x700000` bytes. `wcn_elf.py` wraps it as an ELF32-ARM at base
`0x8F000000`, entry `0x8F001228`, with one RWX `PT_LOAD` over the whole region,
a `.symtab` naming the 8 ARM vectors and their 8 handlers, and named sections
mirroring the stock `.mbn` segments (`.boot`, `.bss`, `.data`, `.text`,
`.data_hi`). (`raw2elf.py` does the same without the symbols/sections, for any
flat carve-out dump.)

---

## Restore the original TZ

The patch only removes a defensive scrub, so the patched `TZ` is safe to keep.
To revert, enter mass-storage mode again (step 1) and, elevated, in `tools`:

```powershell
.\tzflash.ps1 -Action write -DriveNumber N -In TZ-live.img -Force
```

`-Force` is required because the backup differs from the on-disk (patched) image
by more than the single scrub byte. The command still verifies the read-back
before you reboot. (`TZ-live.img`, or the `TZ-live-backup-*.img` the write step
created, is the stock image.)

---

## Tools

| File | Description |
|---|---|
| [`tools/patch_tz.py`](tools/patch_tz.py) | Pattern-locates the scrub site in a `TZ` image and flips the one byte (`0xB84`, `0x01`→`0x00`). Cross-checks the no-scrub sibling; validates the header. |
| [`tools/tzflash.ps1`](tools/tzflash.ps1) | Elevated PowerShell: `list` / `read` / `patch` / `write` the `TZ` partition (sectors `0xE000`–`0xE3E7`) as raw sectors of the Qualcomm MMC disk in mass-storage mode. Refuses to write a non-`TZ` target, auto-backs-up, reads back to verify. |
| [`tools/raw2elf.py`](tools/raw2elf.py) | Generic flat-dump → ELF wrapper (one RWX `PT_LOAD` at `--base`, `--entry`, `--machine`). |
| [`tools/wcn_elf.py`](tools/wcn_elf.py) | WCNSS-specific wrapper: `raw2elf` + the 16 vector/handler symbols + the 5 named `.mbn` sections. |

The dump itself uses two external projects, not shipped here:
`wp81powertool` (`--dump wcn`; the `\\.\PIL` IOCTL `0x9C412408` with GUID
`{93367D0F-…}`) and the `wp81MemDump.sys` kernel driver
(`MmMapIoSpace(0x8F000000, 0x700000)` → `wcn.bin`).

The TZ patch offset is a file offset from the start of the image (it includes
the 40-byte boot-image header):

| File offset | Before | After | Meaning |
|---:|---|---|---|
| `0xB84` | `MOVS R1,#1` (`01 21`) | `MOVS R1,#0` (`00 21`) | `tzbsp_subsys_unlock` scrub arg `1` → `0` |

It corresponds to the runtime address `0x2A000B5C`
(`file offset = address − 0x2A000000 + 0x28`), inside
`tzbsp_pil_unlock_xpu_zero`.

---

## See also

- [WCNSS (RIVA) firmware](../wcnss_firmware/README.md) — what the dumped image contains.
- [ADSP (LPASS) firmware](../adsp_firmware/README.md) — the same for the ADSP image, dumped with `--dump adsp`.
- [AMSS software](../amss/software/README.md) and [AMSS firmware](../amss/firmware/README.md) — the same for the two modem images, dumped with `--dump amss-sw` and `--dump amss-fw`.
- [TZ (TrustZone)](../boot/tz.md) — the PIL unlock, the scrub, and the SSD keys.
- [SBL2](../boot/sbl2.md) — loads and (only with secure boot on) authenticates `TZ`.
- [Unlock the bootloader](../unlock_bootloader/Readme.md) — why unsigned `TZ`/SBL run.
- [qcpil8930.sys](../drivers/qcpil8930.md) — sends the unload IOCTL (SMC `0x806`).
- [qccdi8930.sys](../drivers/qccdi8930.md) / [qcwcn8930.md](../drivers/qcwcn8930.md) — the WCN crash-dump and Wi-Fi drivers.
- [Physical Memory Mapping](../memory/README.md) — the `0x8F000000` WCN carve-out.
- [Dump the Boot ROM (PBL)](../boot_rom_dump/README.md) — the companion dump procedure this page is modelled on.
