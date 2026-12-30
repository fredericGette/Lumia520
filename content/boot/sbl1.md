# SBL1 (Qualcomm Secondary Bootloader 1)

`SBL1` is the first bootloader loaded from the eMMC. The [**PBL**](./pbl.md) (Primary Bootloader, in the Boot ROM) reads the [`SBL1` partition](../windows_partitions/README.md) (sectors `0x8000`–`0x8BB7`), authenticates it, copies its code into the **System IMEM** and runs it. SBL1 in turn brings up the clocks and the eMMC, then loads, authenticates and starts [`SBL2`](./sbl2.md).

Like the PBL, SBL1 runs on the **ARM7 processor** (the Krait cores and the SDRAM are not up yet — the SDRAM is initialised later by SBL2), so the image is **ARMv4T** code executing from IMEM. See [Boot](./README.md) for the overall chain and [Physical Memory Mapping](../memory/README.md#internal-memories) for the IMEM layout.

This page is reverse-engineered from the `SBL1` partition of the Lumia 520 FFU. The function and variable names come from an SBL1 image of the related MSM8960 that still has its symbols (`SBL1_AAAAANAZA.elf`, built from the Qualcomm `8064` boot_images tree). They were transferred by matching the code of the two images. Functions Nokia rewrote were matched by their callers and callees. The few functions with no counterpart keep their `sub_` address name.

## Loading the image in IDA

A raw `SBL1.img` gives IDA no processor, load address or entry point, so it defaults to x86 at address `0` and nothing disassembles. The image must be loaded as **ARM (ARMv4T)** at **`0x2A000000`**. The simplest route is to wrap the code segment in a minimal ELF (as was done for the [emergency programmer](./programmer.md)) and let IDA pick up the architecture and base from the program header.

To convert between a code address and a file offset:

> **file offset = address − `0x2A000000` + `0x2850`**

## Image layout

The file is a standard Qualcomm MSM8x30 boot image: an 80-byte header, the code+data blob, an RSA-2048 signature and a certificate chain, padded out to the partition size (`0xBB8` sectors = `0x177000` bytes).

| Segment | File range | Load range | Content |
|---------|-----------|------------|---------|
| `.header` | `0x2800`–`0x2850` | — | 80-byte boot image header |
| `.text` | `0x2850`–`0x16B80` | `0x2A000000`–`0x2A014330` | Code and read-only data (`0x14330` bytes) |
| `.signature` | `0x16B80`–`0x16C80` | `0x2A014330` | RSA-2048 signature (`0x100` bytes) |
| `.certificates` | `0x16C80`–`0x18480` | `0x2A014430` | Certificate chain (`0x1800` bytes) |
| padding | `0x18480`–`0x177000` | — | `0xFF` fill |

> [!NOTE]
> The preamble before the header (`0x0`–`0x2800`) contains four identical 12-byte blocks at offsets `0`, `0x800`, `0x1000` and `0x1800`: the code word `0x844BDCD1`, the magic `0x73D71034` and a third word `0x7D0B435A`. Everything else is `0xFF` padding, including the `0x800` bytes at `0x2000`. The header the PBL parses is the one at `0x2800`.

At run time the image also uses RAM outside the loaded range: the `.bss` (`0x2A0142BC`–`0x2A0199FC`, zeroed by `boot_ram_init`; it starts `0x74` bytes before the end of `.text`, over the hand-off stub and the exception table, which have already been copied out by then), a boot-log buffer (`0x2A01FBC0`–`0x2A020000`) and an IMEM area shared with later stages around `0x2A03F000`. The stack for every ARM mode is set to `0x2C000`. This is an absolute address in the **RPM code RAM** (`0x20000`–`0x44000`, 48 KB above its base), not in System IMEM. SBL1 also uses the same RAM for its [hand-off stub and mailbox](#hand-off-to-sbl2).

### Boot image header (`0x2800`)

| Offset | Value | Meaning |
|-------:|-------|---------|
| 0x00 | `0x844BDCD1` | Code word |
| 0x04 | `0x73D71034` | Magic |
| 0x08 | `0xFFFFFFFF` | Image id (unused here) |
| 0x0C | `0xFFFFFFFF` | Unknown / reserved |
| 0x10 | `0xFFFFFFFF` | Unknown / reserved |
| 0x14 | `0x00002850` | Image source offset in the file |
| 0x18 | `0x2A000000` | Image destination / load address |
| 0x1C | `0x00015C30` | Image size (code + signature + certificates) |
| 0x20 | `0x00014330` | Code size |
| 0x24 | `0x2A014330` | Signature pointer |
| 0x28 | `0x00000100` | Signature size (256 bytes, RSA-2048) |
| 0x2C | `0x2A014430` | Certificate chain pointer |
| 0x30 | `0x00001800` | Certificate chain size |
| 0x34 | `0x00000001` | Unknown |
| 0x38 | `0x00000001` | Unknown |
| 0x3C–0x4F | `0xFF`… | Unused |

### Certificate chain

The chain is the same Nokia bootloader attestation family as the programmer. The leaf certificate carries the signed attributes:

| Attribute | Value |
|-----------|-------|
| `SW_ID` | `0000000000000000` |
| `HW_ID` | `007D00E100000000` |
| `DEBUG` | `0000000000000000` |
| `OEM_ID` | `0000` |
| `SW_SIZE` | `00014330` (= the code size) |
| `MODEL_ID` | `0000` |
| `SHA256` | `0001` |

- **Leaf** — `CN=Bootloader attestation for user 009B2DDB`.
- **Root** — `CN=Nokia Windows Bootloader Trustroot CA 000004CF KCI, O=Nokia`. The SHA-256 of this certificate is the **RKH** (Root Key Hash) the PBL verifies; it is the same RKH the [emergency programmer](./programmer.md) must match before it can be uploaded.

## Start-up

`start` (`0x2A000000`, the entry point):

1. Sets the stack pointer for each ARM mode (SVC, FIQ, IRQ, Abort, Undefined, System) to `0x2C000` (in the RPM code RAM), with interrupts masked.
2. Branches to `sbl1_main_ctl`.

`sbl1_main_ctl` (`0x2A00F52C`) is the SBL1 main control:

1. Initialises the boot logger (`boot_log_init`) and records the start time (`"SBL1, Start"`).
2. **Scatter-loads** itself. `boot_scatterload_region` copies two regions out of the image: `sbl1_scatterload_data` (`0x2A013C10`) copies the exception handler table to `0x43FE0`, and `sbl1_rpm_scatterload_data` (`0x2A013C04`) copies the [hand-off stub](#hand-off-to-sbl2) to `0x43E00`. Then `boot_ram_init` uses `boot_ram_init_data` (`0x2A013BF0`) to set up the `RW` data (`0x6D0` bytes at `0x2A013BEC`, already in place) and to zero the `.bss` (`0x5740` bytes from `0x2A0142BC`).
3. Copies the 104-byte shared data handed over by the PBL and builds the **shared-data** block passed down the boot chain (`sbl1_retrieve_shared_info_from_pbl`, `0x2A00F6B8`). This also initialises the Qualcomm authentication certificates (`boot_auth_init_qd_certs`) and the PBL interface (`boot_pbl_interface_init`).
4. Adds the IMEM region `0x2A000000`+`0x20000` to the clobber-protection whitelist (`boot_clobber_add_global_protection_region`), so later copies can't overwrite running code.
5. Runs the **SBL1 boot config** `sbl1_config_table` (`0x2A013C58`) through `boot_config_process_bl` (`0x2A003314`, image type `0x15`). This calls `boot_config_process_entry`, which runs the procedure lists with `boot_do_procedures` and loads and authenticates the image (`boot_load_header_and_image`, `boot_auth_image`).

### Boot configuration and procedure lists

The config entry at `0x2A013C58` names two ordered procedure lists that the loader runs before and after loading SBL2:

**Init procedures** (`load_sbl2_pre_procs`, `0x2A013C30`):

| Function | Role |
|----------|------|
| `sub_2A004A6C` | Copy flash shared-device info from the PBL and build the partition descriptors (see [Embedded partition type GUIDs](#embedded-partition-type-guids)). A Nokia addition: the MSM8960 list doesn't have it. |
| `sbl1_hw_init` (`0x2A00F408`) | Early hardware init (clears a few MM/clock registers) |
| `boot_flash_init` (`0x2A003BA8`) | Bring up the flash / eMMC target (`boot_flash_target_init`) |
| `sbl1_hw_pre_boot_krait` (`0x2A00F470`) | PMIC / SSBI register programming, then prepare the first Krait core (see [Hand-off to SBL2](#hand-off-to-sbl2)) |

**Exit procedures** (`load_sbl2_post_procs`, `0x2A013C44`):

| Function | Role |
|----------|------|
| `sbl1_copy_data_for_sbl2` (`0x2A00F3AC`) | Fill the hand-off block read by SBL2 |
| `sbl1_dead_battery_charge` (`0x2A00F3F0`) | Battery / charger check (`hsu_boot_do_charge_source_detection`), see [Battery charging](#battery-charging) |
| `sbl1_boot_logger_deinit` (`0x2A00F360`) | Flush the boot log (`"SBL1, End"`) |
| `rpm_wait_and_jump` (`0x43E00`) | Start SBL2 on the Krait, then wait to start the RPM firmware (see [Hand-off to SBL2](#hand-off-to-sbl2)). Never returns. |

Between the two lists the loader reads the next image (`"SBL2 Image Loaded"`) through the flash stack and authenticates it.

## Battery charging

**SBL1 can charge the battery, but only a weak one, and only enough to continue booting.** The check is the exit procedure `sbl1_dead_battery_charge` → `hsu_boot_do_charge_source_detection` (`0x2A008708`), which runs once SBL2 is loaded. Nokia rewrote these functions; the names come from the MSM8960 functions in the same place and with mostly the same callees (`hsu_boot_is_battery_present`, `hsu_boot_is_usb_charger_present`, `hsu_boot_is_dc_charger_present`, `pm_boot_chg_*`…). It drives the charger of the PMIC over SSBI.

| Situation | Action |
|-----------|--------|
| No battery | Wait until a battery is inserted, then shut down |
| Battery OK (threshold set to 3.6 V) | Continue booting, without starting a charge |
| Weak battery, no charger | Shut down |
| Weak battery, USB charger | Charge or continue booting, depending on the USB port type (see below) |
| Weak battery, DC charger | Charge (`hsu_boot_do_battery_charging`, `0x2A00864C`) |

With a **USB charger**, `hsu_boot_detect_charge_source` (`0x2A008A70`) starts the USB stack (`hsu_boot_start_stack`) and checks the port type:

- **It returns 0** (the port type is 7, or the USB stack fails to start; type 8 means "detect the port type now", through `qhsusb_fd_chg_detect_charger_type`): SBL1 lowers the weak battery threshold to 3.4 V, sets the charge current to 325 mA and the USB input limit to 500 mA, then enables the charger (`pm_boot_chg_set_mode(1)`). It polls every 500 ms until the battery is no longer weak, disables the charger (`pm_boot_chg_set_mode(0)`) and continues booting. If the cable is unplugged, it shuts down.
- **Otherwise**: SBL1 continues booting without entering this loop, even with a weak battery.

With a **DC charger**, the threshold (3.4 V) and the charge current (325 mA) are the same. SBL1 shuts down if the charger or the battery is removed.

> [!NOTE]
> This is read from the code, not tested on a phone. Whether the PMIC can charge by itself when SBL1 doesn't enable the charger is **not confirmed**. A phone stuck in SBL1 should not be expected to recharge.

No charging code was found in [SBL2](./sbl2.md#battery-charging).

## Boot log

SBL1 keeps a Qualcomm **boot-timing trace** in IMEM: a small circular text buffer in which each boot milestone is recorded with a microsecond timestamp. It is not `printf`-style debug output — it is a structured timing log, meant to be read out later (by a following stage, a crash dump, or a JTAG debugger) to measure how long each stage took.

It uses two regions in IMEM (the `.bootlog` area):

| Address | Size | Content |
|---------|------|---------|
| `0x2A01FBC0` | `0x40` | Logger state/context (buffer start, current write pointer, size, "initialised" flag) |
| `0x2A01FC00` | `0x400` | The circular text buffer (1 KB) |

At init (`boot_log_init` → `boot_log_init_ram`) a self-describing header is written into the buffer:

```
 - Format: Log Type - Time(microsec) - Message
Log type: B - since boot(excluding boot rom).  D - delta
```

Each entry is then one CRLF-terminated line: a **1-char log type**, `" - "`, an **8-digit microsecond timestamp** (space-padded), `" - "`, the **message**, CRLF. There are two types:

- **`B`** (`boot_log_message`) — absolute time since boot, e.g. `"SBL1, Start"`, `"Image Load, Start"`.
- **`D`** (`boot_log_delta_time` / `boot_log_stop_timer`) — a delta since the matching start marker, e.g. `"sbl1_hw_init, Delta"`, `"SBL2 Image Loaded, Delta"`.

The timestamp comes from `boot_get_time()`, which scales the ~32.768 kHz slow-clock ticks by 30.5 to get microseconds. Entries are appended through `boot_log_ram_put_string` (a `memcpy` into the buffer that advances the write pointer); when the buffer fills, the write pointer wraps back to the start and an ` OVERFLOW` marker is written, so it is a lossy ring.

Besides living in IMEM, the log can be streamed out with `boot_log_jtag_dump_buffer` → `boot_jtag_term_putc`, which emits characters one at a time over the **ARM CP14 debug comms channel (DCC)** to an attached JTAG debugger — but only when a debug-enable bit is set, so on a production phone nothing is streamed and the log simply persists in IMEM.

The sequence of markers SBL1 writes mirrors the [start-up](#start-up) flow:

```
SBL1, Start
scatterload_region && ram_init, Start / Delta
sbl1_hw_init, Start / Delta
boot_flash_init, Start / Delta
Image Load, Start
SBL2 Image Loaded, Delta
SBL1, End / Delta
```

## eMMC / flash stack

SBL1 carries a full eMMC read path used to locate and load SBL2:

- **SDCC driver** (`sdcc_*`) — controller init, CID/CSD/EXT_CSD decode, `sdcc_mmc_switch`, physical-partition access (user, boot1/2, RPMB, GPP) and `sdcc_handle_read`. See the SDCC controller region in the [memory map](../memory/README.md#0x12000000--0x13000000).
- **Hotplug / block layer** (`hotplug_*`, `blockdev_*`) — enumerates the eMMC, parses its partition table and exposes partitions by name (`/hdev/sdc1`…).
- **Partition parsers** — both **GPT** (`gpt_check_header` validates the `EFI PART` signature and the header/entry CRC-32) and **MBR** are supported; GPT is tried first.
- **boot_flash** translation layer (`boot_flash_trans_sdcc_*`, `boot_flash_dev_*`) with **clobber protection** (`boot_clobber_check_*`) guarding every read destination against the running image and the whitelisted ranges.

### Booting from a microSD card

**SBL1 can't load SBL2 from the microSD card**, wherever SBL1 itself was loaded from. Its block layer is generic, and `blockdev_sd_driver_init` (`0x2A002A7C`) registers four slots, `/hdev/sdc1` (slot 0, eMMC) to `/hdev/sdc4`, the microSD card being `/hdev/sdc3` (slot 2, controller `0x12180000`). But:

- **Only slot 0 is enabled.** The slot table `sdcc_bsp_slot_config` (`0x2A014148`) contains `0x21` for slot 0 and 0 for the others. `hotplug_init` resets each device (`blockdev_reset` → `blockdev_sd_reset`, `0x2A002D94`), which fails when `sdcc_slot_has_support` (`0x2A0126B4`) doesn't find the slot enabled: the device is never opened and its partitions are never read.
- **Only embedded devices are searched.** `get_hotplug_dev_handle` (`0x2A005D18`) passes 0 as 2nd parameter to the `hotplug_open_device_by_*` functions, so `hotplug_iter_goto_next_device` (`0x2A007AF8`) skips the devices which are not *embedded*. This flag comes from bit 0 of the same table. (The 1st parameter is 1 when `boot_pbl_get_flash_type()` returns 4 or 5, and 0 otherwise.)

The **PBL** itself can load SBL1 from the microSD card (SDC3): when a [download cookie](./pbl.md#download-cookies) asks for it (including the forced-download cookie written by SBL1's error handler), and as a [fallback](./pbl.md#error-handling) after a failure to boot from the eMMC. The boot option fuse of the Lumia 520 is not known, so whether the card is also tried *before* the eMMC at a normal boot is not confirmed. The SBL1 on the card would still have to be signed by Nokia.

The [emergency programmer](./programmer.md#no-access-to-the-microsd-card) is limited to the eMMC in the same way.

### Embedded partition type GUIDs

Each image SBL1 loads is resolved from a 20-byte **descriptor** (`image_partition_id`, `0x2A014004`). `get_hotplug_dev_handle` picks the lookup path from it, then takes the **first** partition in the hotplug list that matches:

- **MBR mode**: bytes 1–`0x13` are all zero. Byte 0 is the **MBR partition type** (`hotplug_open_device_by_partition_type`).
- **GUID mode**: otherwise. Bytes 0–`0x0F` are the 16-byte **GPT type GUID**, compared with `memcmp(…, 0x10)` (`hotplug_open_device_by_gpt_partition_type`). Bytes `0x10`–`0x13` are ignored.

`sub_2A004A6C` builds the GUID descriptors by copying 20 bytes from the GUID constants at `0x2A013D14` (`SBL2`) and `0x2A013D24` (`SSD`). These are packed back to back, so the last 4 bytes of each descriptor are whatever follows the GUID (the start of the `SSD` GUID, or `51 00 00 00`). Only the first 16 bytes are used.

The first init procedure (`sub_2A004A6C`) fills the `SBL2` and `SSD` descriptors, choosing the source by a flag in the PBL flash-shared-data block (`+0x40`, secure vs. non-secure boot):

| Descriptor | Secure boot | Non-secure boot |
|------------|-------------|-----------------|
| `SBL2` | type GUID `8C6B52AD-8A9E-4398-AD09-AE916E53AE2D` | MBR type `0x51` |
| `SSD` (Qualcomm Secure Software Download) | type GUID `2C86E742-745E-4FDD-BFD8-B6A7AC638772` | MBR type `0x42` |

So **with secure boot enabled — the retail case — SBL1 finds `SBL2` by its type GUID**, and with secure boot off it finds it by the MBR type instead. These are the type GUIDs of the `SBL2` and `SSD` partitions in [eMMC partitions](../windows_partitions/README.md).

#### How the WPInternals `HACK` partition works

The unlock's `HACK` partition and its 512-byte payload are part of the unlock tool rather than of SBL1 itself, so they are documented in the [wpi README](https://github.com/fredericGette/wpi#the-hack-partition). In short: the tool flashes a small shellcode into the 1-sector `HACK` partition, whose 40-byte header passes SBL1's loader check (`boot_load_header_and_image`, `0x2A004210`) and whose shellcode clears `GlobalIsSecurityEnabled` (`0x2A014388`) before returning to SBL1's read path.

## Hand-off to SBL2

SBL1 doesn't jump to SBL2: the two run on **different processors**. SBL1 starts the first Krait core, which executes SBL2, while the ARM7 waits until SBL2 tells it to start the **RPM firmware**.

1. **Prepare the Krait** — the init procedure `sbl1_hw_pre_boot_krait` writes the SBL2 load address `0x2E000000` to `0x2010004` (the start address of the Krait, very likely the register `APCS_START_ADDR`), then runs a power-up sequence on `0x2088004` (the control register of the first core, very likely `CPU0_APCS_CPU_PWR_CTL`). The last value written, `0x20`, seems to keep the core in reset: SBL2 is not loaded yet. The register names come from an MSM8960 / MSM8930 start-up file left in the Qualcomm boot sources of the later MSM8909. It gives no address, but does the same thing: it writes the start address, then `0x109`, `0x101`, `0x121`, `0x20` and `0x80` to the control register.
2. **Load SBL2** — SBL1 loads and authenticates SBL2 at `0x2E000000`.
3. **Prepare the mailbox** — the exit procedure `sbl1_copy_data_for_sbl2` clears the two mailbox words and stores their addresses in the shared data block at `0x43C00`, which SBL2 reads when it starts.
4. **Start the Krait and wait** — the last exit procedure is the stub `rpm_wait_and_jump` (`0x43E00`), executed by the ARM7:
   1. It writes `0`, then `0x80` to `0x2088004`. This releases the Krait core, which starts executing **SBL2**.
   2. It spins on `0x43C34` until it reads the magic **`BRPM`** (`0x4D505242`).
   3. It reads the entry point of the **RPM firmware** from `0x43C38`, copies it to `0x43C3C` and branches to it (with `r0 = 0x43C00`).

Both mailbox words are written by SBL2:

| Address | Content | Written by (SBL2) |
|---------|---------|-------------------|
| `0x43C34` | Magic `BRPM` | `sub_2E009608`, which logs `"Signal SBL1 to Jump to RPM FW"`. Called by `sub_2E0137A0` just before SBL2 jumps to the next image. |
| `0x43C38` | Entry point of the RPM firmware | `sub_2E008E5C`, run after SBL2 has loaded the RPM image |

The stub is in the RPM code RAM, outside of the IMEM used by the rest of SBL1. At startup SBL1 copies it from `0x2A0142C8` to `0x43E00` (`sbl1_rpm_scatterload_data`), and an exception handler table from `0x2A014310` to `0x43FE0` (`sbl1_scatterload_data`).

## Error handling

Fatal checks throughout the image funnel into `boot_error_handler` (`0x2A0037FC`, reached directly or through `boot_err_fatal`) that logs a source file and line number (all paths are `E:\Perforce\salmarko_8227_blue_engine_integration\boot_images\core\boot\secboot3\…`), runs any registered error callbacks, and — if a flash boot is in progress — forces the PBL back into **EDL / forced download mode** (`boot_dload_transition_pbl_forced_dload`, writing the `0x322A4F99 / 0xC67E4350 / 0x77777777` cookie) before hanging. This is how a corrupt or failed boot chain drops the phone into the download mode the [emergency programmer](./programmer.md) uses.

## See also

- [SBL2](./sbl2.md) — the next stage, loaded by SBL1.
- [Boot](./README.md) — the overall boot chain (PBL → SBL1 → SBL2 → SBL3 → UEFI → MainOS) and EDL mode.
- [Emergency programmer](./programmer.md) — the loader pushed over USB in EDL mode; shares the boot-image header format and the Nokia RKH.
- [eMMC partitions](../windows_partitions/README.md) — the `SBL1`, `SBL2`, `SSD` and `BACKUP_*` partitions.
- [Unlock the bootloader](../unlock_bootloader/Readme.md) — the unlock procedure. The `HACK` partition payload is detailed in the [wpi README](https://github.com/fredericGette/wpi#the-hack-partition).
- [Physical Memory Mapping](../memory/README.md) — IMEM, RPM code RAM, clock controller and SDCC register regions.
