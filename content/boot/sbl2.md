# SBL2 (Qualcomm Secondary Bootloader 2)

`SBL2` is loaded and authenticated by [SBL1](./sbl1.md) from the [`SBL2` partition](../windows_partitions/README.md) (sectors `0x9000`–`0x9BB7`). It runs on the **Krait processor** (**ARMv7-A** code) from the MM IMEM. It initialises the SDRAM, then loads TrustZone, the RPM firmware and [SBL3](./sbl3.md). See [Boot](./README.md) for the overall chain.

This page is reverse-engineered from a dump of the `SBL2` partition of the Lumia 520. Nothing has been tested on a phone. The function and variable names come from an SBL2 image of the related MSM8960 that still has its symbols (`SBL2_AAAAANAZA.elf`). They were transferred by matching the code of the two images. The few functions with no counterpart, such as Nokia additions, keep their `sub_` address name.

## Loading the image in IDA

As for [SBL1](./sbl1.md#loading-the-image-in-ida), the raw `SBL2.img` must be wrapped in a minimal ELF. The code must be loaded as **ARM (ARMv7-A)** at **`0x2E000000`**, which is also the entry point.

To convert between a code address and a file offset:

> **file offset = address − `0x2E000000` + `0x28`**

## Image layout

| Segment | File range | Load range | Content |
|---------|-----------|------------|---------|
| `.header` | `0x0`–`0x28` | — | 40-byte boot image header |
| `.text` | `0x28`–`0x1B58C` | `0x2E000000`–`0x2E01B564` | Code and data (`0x1B564` bytes) |
| `.signature` | `0x1B58C`–`0x1B68C` | `0x2E01B564` | Signature (`0x100` bytes) |
| `.certificates` | `0x1B68C`–`0x1CE8C` | `0x2E01B664` | Certificate chain (`0x1800` bytes) |
| padding | `0x1CE8C`–`0x177000` | — | `0x00` fill |

### Boot image header (`0x0`)

| Offset | Value | Meaning |
|-------:|-------|---------|
| 0x00 | `0x00000016` | Image id |
| 0x04 | `0x00000003` | Header version |
| 0x08 | `0x00000000` | Image source |
| 0x0C | `0x2E000000` | Image destination / load address |
| 0x10 | `0x0001CE64` | Image size (code + signature + certificates) |
| 0x14 | `0x0001B564` | Code size |
| 0x18 | `0x2E01B564` | Signature pointer |
| 0x1C | `0x00000100` | Signature size |
| 0x20 | `0x2E01B664` | Certificate chain pointer |
| 0x24 | `0x00001800` | Certificate chain size |

At run time SBL2 also uses the rest of the MM IMEM (`0x2E000000`–`0x2E030000`):

| Address | Size | Content |
|---------|------|---------|
| `0x2E01B560` | `0x4CA0` | `.bss` (zeroed at start) |
| `0x2E02D5C0` | `0x400` | Copy of the boot log of SBL1 (`sbl2_copy_sbl1_boot_log`) |
| `0x2E02D9C0` | `0x40` | Boot log context |
| `0x2E02DA00` | `0x600` | Boot log buffer (same format as [SBL1](./sbl1.md#boot-log)) |
| `0x2E02FF54` | `0xAC` | CPU registers saved at start |
| `0x2E030000` | | Top of the stack |

## Start-up

[SBL1](./sbl1.md#hand-off-to-sbl2) releases the first Krait core, which starts at `start` (`0x2E000000`):

1. Saves the registers of every ARM mode at the top of the stack. This is the region dumped as `CPU_REG.BIN` by the [download mode of SBL3](./sbl3.md#memory-regions).
2. Initialises the Krait core (`kr_sysini`: caches, branch prediction, etc.).
3. Calls the main control `sbl2_main_ctl` (`0x2E013348`), with the address of the shared data block of SBL1 (`0x43C00`) in `r0`.

The main control:

1. Initialises the boot log and records `"SBL2, Start"`.
2. Enables the instruction cache, except after a [crash](#after-a-crash), initialises the data and zeroes the `.bss`.
3. Copies the shared data of SBL1 (`sbl2_retrieve_shared_info_from_sbl1`, `0x2E0134A0`).
4. Protects its own memory, `0x2E000000` + `0x30000`, against being overwritten by a loaded image.
5. Runs the boot configuration `sbl2_config_table` (`0x2E01A0D8`).

### Boot configuration

SBL2 loads three images, in this order. Each one is found by the type GUID of its [partition](../windows_partitions/README.md), and its load address comes from its own header. Each entry of `sbl2_config_table` also names a list of procedures to run before and after loading the image (`load_tz_pre_procs`, `load_rpm_post_procs`, etc.):

| Image | Type | Partition type GUID | What SBL2 does with it |
|-------|-----:|---------------------|------------------------|
| [TrustZone](./tz.md) | 7 | `A053AA7F-40B8-4B1C-BA08-2F68AC71A4F4` (`TZ`) | Runs it immediately (`tz_exec_func`), with the caches and the MMU off. TrustZone returns to SBL2 once it is initialised |
| [RPM firmware](./rpm.md) | 10 | `098DF793-D712-413D-9D4E-89D711772228` (`RPM`) | Stores its entry point in the mailbox of SBL1 (`0x43C38`, `boot_init_rpm_entry_addr`). It is [started later](#jump-to-sbl3) |
| SBL3 | 6 | `05E044DF-92F1-4325-B69E-374A82E97D6E` (`SBL3`) | [Jumps](#jump-to-sbl3) to it |

### Init procedures (`load_tz_pre_procs`, `0x2E01A07C`)

They run before TrustZone is loaded:

| Function | Role |
|----------|------|
| `sub_2E009BC0` | Select the type GUIDs of the partitions to load. A Nokia addition, listed twice: the MSM8960 list doesn't have it |
| `boot_save_reset_register_log` (`0x2E0099C4`) | Save the reset register log: the 104 bytes just below the stack base of the PBL |
| `boot_shared_imem_init` (`0x2E009FD8`) | Initialise the IMEM area shared by the boot stages: if `0x2A03F008` doesn't contain the magic `0xC1F8DB40`, fill `0x2A03F000` with `0xFF` (200 bytes) and write the magic |
| `sbl2_hw_init` (`0x2E0131D8`) | Clocks |
| `sbl2_init_modules` (`0x2E013318`) | Register the authentication and hash modules |
| `boot_flash_init` (`0x2E008740`) | Bring up the eMMC |
| `boot_share_flash_data` (`0x2E009FD4`) | Nothing (empty function) |
| `boot_config_data_table_init` (`0x2E007C2C`) | Load the [configuration data table](#configuration-data-table-cdt) |
| `sbl2_ddr_set_params` (`0x2E012FE8`) | Read the SDRAM parameters from this table |
| `sbl2_hw_init_secondary` (`0x2E013228`) | [Initialise the SDRAM](#sdram-initialisation) |
| `sbl2_ddr_save_params` (`0x2E012EE0`) | Save the SDRAM training data (not used on the Lumia 520) |
| `sbl2_boot_core_cache_mmu_init` (`0x2E012AA4`) | Enable the caches and the MMU (`boot_cache_mmu_init`) |
| `sbl2_copy_sbl1_boot_log` (`0x2E012EA8`) | Copy the boot log of SBL1 to `0x2E02D5C0` (`boot_log_copy`) |

### Jump to SBL3

Once SBL3 is loaded and authenticated, its exit procedures (`load_sbl3_post_procs`, `0x2E01A0CC`) run:

1. `sbl2_update_shared_data` (`0x2E013654`) adds the size and the partitions of the SDRAM to the shared data.
2. `sbl2_boot_logger_deinit` (`0x2E012E60`) closes the boot log (`"SBL2, End"`).

Then `sbl3_jump_func` (`0x2E0137A0`) disables the caches and the MMU, writes the magic `BRPM` to `0x43C34` so that the ARM7 [starts the RPM firmware](./sbl1.md#hand-off-to-sbl2), and jumps to SBL3 with the shared data in `r0`.

## SDRAM initialisation

### Configuration data table (CDT)

The CDT (magic `CDT`) contains the platform id (block 0) and the SDRAM parameters (block 1). SBL2 looks for it in this order:

1. The partition with the type GUID `A19F205F-CCD8-4B6D-8F1E-2D9BC24CFFB1`.
2. An I2C EEPROM (`AT24C128BN`).
3. The default table built in SBL2, `config_data_table` (`0x2E01A218`).

The Lumia 520 [doesn't have](../windows_partitions/README.md) the first partition. Whether it has the EEPROM is not known; otherwise it uses the built-in table:

| Parameter | Value in the built-in table |
|-----------|-------|
| Platform id (block 0) | `02 03 01 00 00`: format version 2, platform type 3 (`FLUID`, a Qualcomm reference device), hardware version 1.0, subtype 0 |
| SDRAM type | 2 (LPDDR2) |
| Chip select 0 | 14 row bits, 10 column bits, 8 banks, 32-bit bus: **512 MB** |
| Chip select 1 | Not used |

The 512 MB match the memory of the Lumia 520. The platform type is not a Nokia one, so this block is probably the unchanged Qualcomm default. The meaning of the platform id and of the SDRAM types comes from the Qualcomm boot sources of the later MSM8909.

### Initialisation

`sbl2_hw_init_secondary` configures the SDRAM controller (`ddr_initialize_device`, `0x2E00ABC0`, frequency parameter `400000`, probably 400 MHz in kHz). The image also contains read/write, self refresh and deep power down tests of the SDRAM (`"Testing DDR …"`), but they are disabled.

SBL2 can also store training data in a partition with the type GUID `20A0C19C-286A-42FA-9CE7-F64C3226A794`. This is only done for the SDRAM type 4 (PC DDR3), and the Lumia 520 doesn't have this partition.

## Image authentication

`boot_sbl_auth_image` (`0x2E0099E4`) works like the [authentication of SBL3](./sbl3.md#image-authentication): the images are checked **only if secure boot is enabled** (`boot_pbl_is_auth_enabled`, `0x2E009790`), with the certificate chain, the image type in the certificate (7, 10 or 6), the signature and the anti-rollback version. The versions are compared with the [same fuses](./sbl3.md#anti-rollback) as in SBL3, but SBL2 never blows them.

## After a crash

`boot_dload_is_dload_mode_set` (`0x2E008180`) detects the cookie `0xE47B337D`, `0xCE14091A` at `0x2A03F000`, which requests the [download mode of SBL3](./sbl3.md#download-mode) to dump the RAM. SBL2 doesn't clear it. If secure boot is **disabled**, SBL2 also preserves the state of the phone:

- The RPM firmware is neither loaded nor started (`rpm_load_cancel`), which keeps the content of its memory.
- The content of the L2 cache is copied to the SDRAM, at the address found at `0x2A03F014` (`boot_dump_l2_cache`, see [Shared IMEM area](#shared-imem-area)).

### Shared IMEM area

The names come from the Qualcomm boot sources of the later MSM8909, where the order of the fields is different. They were matched by what the code does with each word, so they are **not confirmed**:

| Address | Probable name | Usage |
|---------|---------------|-------|
| `0x2A03F000`, `0x2A03F004` | Download mode cookie | `0xE47B337D`, `0xCE14091A` |
| `0x2A03F008` | `shared_imem_magic` | `0xC1F8DB40` when the area is initialised |
| `0x2A03F00C` | `uefi_ram_dump_magic` | 1 = the UEFI handles the crash dump: SBL3 [ignores the download mode request](./sbl3.md#download-mode) and continues to boot |
| `0x2A03F010` | `etb_buf_addr` | Address of the trace buffer dump, set by the OS. Also used by a debug script which measures the boot time: SBL3 [loops forever](./sbl3.md#exit-procedures-0x8ff4b0f0) if it contains a magic (`0xD1C2B3A3` in the sources) |
| `0x2A03F014` | `l2_cache_dump_buff_ptr` | Where to copy the L2 cache |

## Error handling

Fatal errors (for example an image that can't be loaded or authenticated) end in `boot_error_handler` (`0x2E0083E4`), which saves the source file, the line and the error code, and calls the registered callbacks. It then forces the PBL into **EDL mode**: `boot_dload_transition_pbl_forced_dload` (`0x2E0081B4`) writes the same cookie as [SBL1](./sbl1.md#error-handling) (`0x322A4F99`, `0xC67E4350`, `0x77777777`) to `0x43E50` and resets the phone.

This is different from SBL3, which enters its own download mode.

## microSD card

Like [SBL1](./sbl1.md#booting-from-a-microsd-card), SBL2 can only access the eMMC: the slot table (`sdcc_bsp_slot_config`, `0x2E01B150`) only enables slot 0.

## Battery charging

**No battery charging code was found in SBL2.** The image has no reference to the SSBI command registers of the PMIC (`0x00500000`, see [Physical Memory Mapping](../memory/README.md)), and no PMIC or charger function or string.

The weak battery check is done earlier, [by SBL1](./sbl1.md#battery-charging).

> [!NOTE]
> Whether the PMIC can keep charging by itself while SBL2 runs is **not confirmed**. A phone stuck in SBL2 should not be expected to recharge.

## See also

- [Boot](./README.md) — the overall boot chain.
- [SBL1](./sbl1.md) — the previous stage, which loads SBL2.
- [SBL3](./sbl3.md) — the next stage, which generates the vibration at start-up.
- [TZ (TrustZone)](./tz.md) — loaded and run by SBL2; stays resident in the secure world.
- [Physical Memory Mapping](../memory/README.md) — MM IMEM, System IMEM, SDRAM.
- [eMMC partitions](../windows_partitions/README.md) — the `SBL2`, `BACKUP_SBL2` and `HACK` partitions.
