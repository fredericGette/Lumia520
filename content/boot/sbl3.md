# SBL3 (Qualcomm Secondary Bootloader 3)

`SBL3` is loaded by [SBL2](./sbl2.md) from the [`SBL3` partition](../windows_partitions/README.md) (sectors `0xA000`–`0xAFFF`). It runs from the SDRAM, on the **Krait processor** (**ARMv7-A** code), and loads the UEFI. See [Boot](./README.md) for the overall chain.

This page is reverse-engineered from a dump of the `SBL3` partition of the Lumia 520 (the retail version). The differences of the "engineering" version are in [a dedicated section](#engineering-version). Nothing has been tested on a phone. The function and variable names come from an SBL3 image of the related MSM8960 that still has its symbols (`SBL3_AAAAANAZA.elf`). They were transferred by matching the code of the two images. The few functions with no counterpart, such as Nokia additions, keep their `sub_` address name.

## Loading the image in IDA

As for [SBL1](./sbl1.md#loading-the-image-in-ida), the raw `SBL3.img` must be wrapped in a minimal ELF. The code must be loaded as **ARM (ARMv7-A)** at **`0x8FF00000`**, which is also the entry point.

To convert between a code address and a file offset:

> **file offset = address − `0x8FF00000` + `0x28`**

## Image layout

The [40-byte header](./sbl2.md#boot-image-header-0x0) has the same format as the one of SBL2, with the image id `0x18`.

| Segment | File range | Load range | Content |
|---------|-----------|------------|---------|
| `.header` | `0x0`–`0x28` | — | 40-byte boot image header |
| `.text` | `0x28`–`0x52E30` | `0x8FF00000`–`0x8FF52E08` | Code and data (`0x52E08` bytes) |
| `.signature` | `0x52E30`–`0x52F30` | `0x8FF52E08` | Signature (`0x100` bytes) |
| `.certificates` | `0x52F30`–`0x54730` | `0x8FF52F08` | Certificate chain (`0x1800` bytes) |
| padding | `0x54730`–`0x200000` | — | `0x00` fill |

The `.text` holds the code and read-only data (up to `0x8FF4A6B4`, then padding up to `0x8FF4B000`), followed by the `RW` data (`0x8FF4B000`, `0x7DE8` bytes). These bounds, and the ones of the `.bss`, come from `sbl3_ram_init_data` (`0x8FF4B004`). The last `0x20` bytes of `.text` (`0x8FF52DE8`–`0x8FF52E08`) are past the end of the `RW` data. They hold the addresses of the exception handlers, which `sbl3_main_ctl` copies to `0x2E000020` (`boot_scatterload_region`, table `sbl3_scatterload_data` at `0x8FF4B018`) before the `.bss` is zeroed over them. SBL1 [does the same](./sbl1.md#start-up) with its exception handler table.

At run time SBL3 also uses:

| Address | Size | Content |
|---------|------|---------|
| `0x8FF52DE8` | `0x33B74` | `.bss` (zeroed at start) |
| `0x8FF8695C` | `0x4000` | `etb_buffer`: copy of the trace buffer, for the [RAM dump](#memory-regions) |
| `0x8FF8A95C` | `0x20` | `err_log`: source file, line and code of the last [fatal error](#error-handling) |
| `0x8FFFD9C0` | `0x40` | Boot log context |
| `0x8FFFDA00` | `0x600` | Boot log buffer (same format as [SBL1](./sbl1.md#boot-log)) |
| `0x90000000` | | Top of the stack of every ARM mode |
| `0x2E028000` | `0x5004` | MMU page tables: `mmu_l1_pagetable` (`0x4000` bytes), then `mmu_l2_pagetable` (`0x1000` bytes) |
| `0x8F700000` | `0xFA58` | Buffers of the [download mode](#download-mode) (`packet_data`, `params_buf`, the HDLC buffers and the USB controller lists), zeroed on entry to that mode |
| `0x8F702000` | `0x2000` | Content of the `SSD` partition |

In IDA, the `.text` is split into `SBL3_CODE` and `SBL3_RAM_RW`, and these areas are segments named as in the MSM8960 image: `SBL3_RAM_ZI` (the `.bss`), `SBL3_RAMDUMP_DATA`, `SBL3_ERR_DATA`, `SBL3_LOG_META_INFO_SECTION`, `SBL3_LOG_BUF_SECTION`, `SBL3_STACK`, `SBL3_PAGE_TABLE_SECTION` and `SBL3_DLOAD_RAM_ZI`. The MSM8960 download area is `0x2FB2C` bytes; here it ends after the USB controller data, because the [mass storage](#mass-storage-mode) buffers that follow are missing.

## Start-up

`_main` (`0x8FF00000`, the entry point) sets the stack pointers and calls the main control `sbl3_main_ctl` (`0x8FF3B65C`), with the shared data block of SBL2 in `r0`:

1. Initialises the boot log and records `"SBL3, Start"`.
2. Enables the instruction cache, copies the exception handler table (`boot_scatterload_region`, see [Image layout](#image-layout)), then sets up the `RW` data and zeroes the `.bss` (`boot_ram_init` with `sbl3_ram_init_data`). The scatter-load step isn't in the MSM8960 image.
3. Copies the shared data of SBL2 into `bl_shared_data` (`sbl3_retrieve_shared_info_from_sbl2`, `0x8FF3B7A8`). The copies are `sbl3_sbl1_shared_data`, `sbl3_pbl_shared_data`, `sbl3_pbl_flash_shared_data` and `sbl3_pbl_fn_tbl`, at the start of the `.bss`.
4. Protects its own memory, `0x8FF00000` + `0x100000`, against being overwritten by a loaded image (`boot_clobber_add_global_protection_region`).
5. Runs the boot configuration `sbl3_config_table` (`0x8FF4B124`) through `boot_config_process_bl`.

The boot configuration has a single entry: load the image type `9` (**APPSBL**, here the UEFI), authenticate it and jump to it. The generic loader `boot_config_process_entry` (`0x8FF26154`) runs the init procedures, loads and authenticates the image, runs the exit procedures, then jumps.

### Init procedures (`0x8FF4B0A8`)

The list is `load_appsbl_pre_procs`:

| Function | Role |
|----------|------|
| `sub_8FF286C0` | Select the partitions to load: type GUIDs of `UEFI` and `SSD`. A Nokia addition: the MSM8960 list doesn't have it |
| `boot_cache_mmu_re_enable` | Enable the caches and the MMU |
| `boot_cache_set_memory_barrier` (`0x8FF25D9C`) | Allocate SMEM item 8 (`SMEM_MEMORY_BARRIER_LOCATION`) and use it as the memory barrier location |
| `boot_smem_debug_init` | SMEM debug initialisation |
| `sbl3_hw_init` (`0x8FF3B3E4`) | Initialise the DAL (Qualcomm driver framework) |
| `sbl3_init_modules` (`0x8FF3B61C`) | Register the authentication, download and hash modules |
| `boot_flash_init` (`0x8FF26AC4`) | Bring up the eMMC |
| `boot_dload_check` (`0x8FF264D0`) | Enter the [download mode](#download-mode) if requested |
| `boot_smem_init` (`0x8FF28898`) | Initialise the shared memory (SMEM) |
| `sbl3_hw_init_secondary` (`0x8FF3B470`) | Clocks and PMIC |
| `sub_8FF28BCC` | PMIC configuration (details unknown). A Nokia addition |
| `sub_8FF40A68` | [Vibration](#vibration-at-start-up). A Nokia addition |
| `boot_smem_store_pon_status` (`0x8FF288E8`) | Save the power-on reason of the PMIC in SMEM item 403 (`SMEM_POWER_ON_STATUS_INFO`) |
| `sbl3_hw_platform` (`0x8FF3B5A4`) | Pass the configuration data block to the platform information driver |
| `boot_share_flash_data` | Does nothing (empty function) |
| `boot_populate_ram_partition_table` (`0x8FF279DC`) | Write the RAM partition table in SMEM item 402 (`SMEM_USABLE_RAM_PARTITION_TABLE`) |
| `boot_load_ssd_partition` (`0x8FF274D4`) | Read the first `0x2000` bytes of the `SSD` partition to `0x8F702000` |

The MSM8960 list also stores the battery, key and DDR information in SMEM (`boot_smem_store_battinfo`, `sbl3_boot_checkkey`, `boot_smem_store_keyinfo`, `boot_smem_store_ddrinfo`). These procedures aren't in the Lumia 520 image.

### Exit procedures (`0x8FF4B0F0`)

The list is `load_appsbl_post_procs`. It runs once the UEFI is loaded and authenticated:

| Function | Role |
|----------|------|
| `boot_smem_init_0` (`0x8FF3B354`, misnamed: the MSM8960 symbols give it this name too) | `"sbl3_efs_handle_cookies"`: process the "FS cookie" (FSC) partitions of the modem file system: `57B90A16-…` (standalone modem), `5CB43A64-…` (Fusion, a separate modem chip) and `EF506FD9-…` (second Fusion modem). None of them is in the [partition table](../windows_partitions/README.md) of the Lumia 520 |
| `sbl3_wait_rpm_boot` (`0x8FF3B974`) | Does nothing but log: the wait function is empty |
| `sbl3_rollback_version_update` (`0x8FF3B8A4`) | See [Anti-rollback](#anti-rollback) |
| `sbl3_hw_deinit` (`0x8FF3B3B4`) | Only checks its parameter |
| `sbl3_qfprom_test` (`0x8FF3B7A0`) | Fuse (QFPROM) test (`boot_qfprom_test`, `0x8FF27F10`), disabled in this image |
| `sbl3_signal_tz_sbl_done` (`0x8FF3B958`) | [TrustZone](./tz.md) call `0x403002` = `tzbsp_milestone_set`: tells TrustZone that the SBL stages are done |
| `sbl3_boot_logger_deinit` (`0x8FF3B26C`) | Close the boot log (`"SBL3, End"`). Loops forever if the word at `0x2A03F010` contains a debug magic (used to measure the boot time, see [Shared IMEM area](./sbl2.md#shared-imem-area)) |

### Jump to the UEFI

`appsbl_jump_func` (`0x8FF2527C`) disables the caches and the MMU, writes 4 to `0x04B00054` and calls the entry point of the UEFI with `r0` = 0. The load address comes from the header of the UEFI image, it isn't hardcoded in SBL3.

## Image authentication

`boot_sbl_auth_image` (`0x8FF2847C`) authenticates the UEFI **only if secure boot is enabled**, a flag received from the previous stages (`boot_pbl_is_auth_enabled`, `0x8FF27930`). Otherwise every image is accepted. When enabled, it checks:

1. The certificate chain of the image, against the root hash found by the PBL (`secboot_verify_x509_chain`).
2. The software id of the certificate, which must be `9` (APPSBL).
3. The signature of the header and code (`secboot_verify_code_signature`).
4. The version (anti-rollback, `boot_rollback_verify_version`).

Any failure goes to the [error handler](#error-handling).

### Anti-rollback

The minimum version of the images is stored in fuses, as a number of blown bits. This is enabled by bit 0 of `0x00700440`, and only with secure boot:

| Fuses | Images |
|-------|--------|
| `0x00700440` bits 1–20 | Types 5, 6, 7 and 10 (SBL stages, TrustZone and RPM) |
| `0x00700440` bits 21–31 and `0x00700444` | Type 9 (UEFI) |

An image older than the fuses is rejected. If the images are **newer**, `boot_rollback_blow_version` (`0x8FF28148`) asks [TrustZone](./tz.md) to blow the fuses (call `0x2006004` = `tzbsp_qfprom_rollback_write_row`), then resets the phone. Going back to an older version is then impossible. Whether these fuses are enabled on the Lumia 520 is **not confirmed**.

## Download mode

SBL3 has its own download mode, mainly used to dump the RAM after a crash. It is entered through `sbl_dload_entry` (`0x8FF3BA90`):

- **On request**: `boot_dload_check` finds the cookie `0xE47B337D`, `0xCE14091A` at `0x2A03F000` (System IMEM, which survives a warm reset). The cookie is cleared, so the next reset boots normally. The request is ignored if the word at `0x2A03F00C` is 1, which probably means that the UEFI handles the crash dump (see [Shared IMEM area](./sbl2.md#shared-imem-area)).
- **On a fatal error** in SBL3 (see [Error handling](#error-handling)).

On the first entry (`dload_entry_count`), it zeroes the [download buffers](#image-layout) (`boot_ram_init` with `sbl3_dload_ram_init_data`, `0x8FF4B094`), then runs `sbl3_pre_dload_procs` (`0x8FF4B110`): `boot_init_for_dload`, `sbl3_clk_regime_apps_init`, `sbl3_clk_regime_ram_dump_init` and `boot_ram_dumps_to_sd_card`. So it first tries to dump the RAM to the microSD card, then waits for commands over USB.

### RAM dump to the microSD card

`boot_ram_dumps_to_sd_card` (`0x8FF27F74`) mounts the FAT file system of the microSD card as `/mmc1/`. Unlike [SBL1](./sbl1.md#booting-from-a-microsd-card), SBL3 enables the slot of the card (slot 2 of `sdcc_bsp_slot_config`, `0x8FF4D09C`).

| File | Usage |
|------|-------|
| `rdcookie.txt` | The dump is done only if this file exists |
| `errfile.txt` | Created during the dump, deleted if it succeeds |
| `rtcookie.txt` | If it exists, the phone is reset after the dump |
| `*.BIN`, `load.cmm` | The dump: one file per [memory region](#memory-regions), and a script for a JTAG debugger |

> [!NOTE]
> With **secure boot enabled**, the list of regions isn't initialised before this dump, so no memory should be written to the card.

### USB protocol

The phone enumerates as `VID_05C6&PID_9008` (`QHSUSB_DLOAD`), like the PBL in EDL mode. It speaks the same Qualcomm **DLOAD** protocol, with HDLC framing and CRC-16. `dload_process_incoming_packets` (`0x8FF2AD20`) handles these commands:

| Code | Meaning |
|-----:|---------|
| `0x01` | Write to memory (`write_cmd`, `0x8FF40EB4`) |
| `0x04` | Erase (`erase_cmd`, `0x8FF2C2F8`, not analysed) |
| `0x05` | **Go**: authenticates the uploaded image (`boot_dload_auth_flash_prog`), then jumps to it |
| `0x06`, `0x0B` | No-op, only acknowledged |
| `0x07` | Parameter request, answered with `0x08` |
| `0x0A`, `0x0E` | Reset the phone |
| `0x0C` | Software version, answered with `0x0D` and `8960A-BAAAANAZA-40000000` |
| `0x0F` | Write to memory, 32-bit address (`write_32bit_cmd`, `0x8FF40D84`) |
| `0x10` | List of the memory regions, answered with `0x11` |
| `0x12` | Read memory, answered with `0x13` |
| `0x14` | Read memory, unframed, answered with `0x15` |
| `0x3A` | Answered with `0x3A` |

The reads are limited to the memory regions below. Unlike the dump to the microSD card, **no secure boot check was found for the reads over USB**.

### Memory regions

| Address | Size | File |
|---------|------|------|
| `0x80000000` | SDRAM size | `EBICS0.BIN`, `EBI1CS1.BIN` |
| `0x2A000000` | `0x3F000` | `IMEM_A.BIN` |
| `0x2A03F000` | `0x1000` | `IMEM_C.BIN` |
| `0x2E000000` | `0x20000` | `MM_IMEM.BIN` |
| `0x00020000` | `0x24000` | `CODERAM.BIN` (RPM code RAM) |
| `0x00108000` | `0x5FFF` | `RPM_MSG.BIN` (RPM message RAM) |
| `0x12000000` | `0x2C000` | `SPS_RAM.BIN` |
| `0x12040000` | `0x4000` | `SPS_BUFF.BIN` |
| `0x12800000` | `0x8000` | `SPS_PIPE.BIN` |
| `0x09000000` | `0x8000` | `MDSP_A.BIN` (modem) |
| `0x09200000` | `0x8000` | `MDSP_B.BIN` (modem) |
| `0x09400000` | `0xF800` | `MDSP_C.BIN` (modem) |
| `0x28400000` | `0x20000` | `LPASS.BIN` (audio) |
| `0x0006206C` | 4 | `RPM_WDT.BIN` |
| `0x0208A044` | 4 | `APP_WDT.BIN` |
| `0x01A01000` | `0x1000` | `ETB_REG.BIN` (trace buffer registers) |
| `0x2E02FF54` | `0xAC` | `CPU_REG.BIN` |
| Copy of `0x00902F84` | 4 | `RST_STAT.BIN` (reset status) |
| | 4 | `PMIC_PON.BIN` (power-on reason), `PMIC_WD.BIN` (watchdog status) |

The content of the trace buffer is also dumped (`ETB.BIN`).

### Mass storage mode

No mass storage function or string was found in this image. This mode is provided by the ["engineering" SBL3](#usb-mass-storage).

## Error handling

Fatal errors end in `boot_error_handler` (`0x8FF2678C`), which saves the source file, the line and the error code, calls the registered callbacks and enters the [download mode](#download-mode).

SBL3 also contains the code that forces the PBL into EDL mode (`boot_dload_transition_pbl_forced_dload`, same cookie at `0x43E50` as SBL1). `sbl_dload_entry` calls it when `edload_flag` (`0x8FF4B03C`) is 1. This flag is 0 in the image, and no code that sets it was found.

The phone is reset by `boot_hw_reset` (`0x8FF27154`): it triggers the watchdog (`0x0200A000`), then clears `0x00800820` (PS_HOLD).

## Vibration at start-up

**The quick vibration felt when the phone starts almost certainly comes from SBL3.** It is done by `sub_8FF40A68` (a Nokia addition, with no MSM8960 counterpart), one of the [init procedures](#init-procedures-0x8ff4b0a8) that run before the next image is loaded:

1. Writes `VIBRA` to the boot log.
2. Calls `sub_8FF397B4(2000)`: most likely the voltage of the vibrator in mV (2.0 V).
3. Waits 130 ms (`0x1FBD0` µs, `sub_8FF40D60`).
4. Calls `sub_8FF397B4(0)` to stop.

The vibration is **skipped** when:

- `pm_wdog_status_get` (`0x8FF39818`) reports a non-zero PMIC watchdog status (probably a watchdog reset), or
- the power-on reason returned by the PMIC (`pm_get_power_on_status`, `0x8FF39028`) is 2 or 16. The meaning of these values is unknown.

[SBL1](./sbl1.md) never writes the vibrator register of the PMIC (`0x4A`, see [qcpmic8930.sys](../drivers/qcpmic8930.md#ioctl-0x801dxxxx--vibrator)), and [SBL2](./sbl2.md) doesn't access the PMIC at all.

> [!TIP]
> If the phone vibrates, SBL1 and SBL2 worked and SBL3 has started, even if the screen stays black. The opposite is not always true, because the vibration can be skipped.

The NOKIA logo that appears at about the same time is not drawn by SBL3, which has no display code. It's drawn by `BdsDxe` in the UEFI, see [Boot logo](./uefi.md#boot-logo).

> [!NOTE]
> The calls were not traced down to the PMIC register `0x4A`.

## Engineering version

The "engineering" SBL3 (`Engineering-SBL3-Lumia-520.bin`) is the one that can be flashed during the [bootloader unlock](../unlock_bootloader/Readme.md). It is an **older build of nearly the same code**, plus the USB mass storage and a serial log. The boot chain and the [authentication of the UEFI](#image-authentication) are the same. Of about 2,080 functions, 2,058 can be paired and 1,996 of them are identical.

| | Engineering | Retail |
|---|---|---|
| Signing certificate valid from | 2013-03-14 | 2014-03-28 |
| Source tree | `collins_engine_8227_integration` | `salmarko_8227_blue_engine_integration` |
| Code size | `0x53E58` | `0x52E08` |
| `.bss` | `0x8FF53E38`, `0x33A24` bytes | `0x8FF52DE8`, `0x33B74` bytes |
| Init procedures | `0x8FF4C09C` | `0x8FF4B0A8` |
| USB id in download mode | `05C6:9006` | `05C6:9008` |

The load address, the software and hardware ids and the parent certificate (Nokia) are the same. The file has no padding.

In this section, the addresses of functions are the ones of the engineering version, unless stated otherwise. Its names come from the retail version, and from the MSM8960 image for the mass storage code, which the retail version doesn't have.

### USB mass storage

The mass storage has no trigger of its own: it is started with the [download mode](#download-mode), which is entered in the same way in both versions. `qhsusb_fd_hdlc_init` (`0x8FF3B464`) calls `qhsusb_fd_ms_init` (`0x8FF3B8E8`), which adds a second USB interface (class `08`, subclass `06`, protocol `50`: SCSI, bulk-only) next to the DLOAD one.

It exposes a single disk, named `Qualcomm` `MMC Storage`: the **whole eMMC** (`/hdev/sdc1` is the first of the list of devices). Checked in [QEMU](./qemu/README.md#connect-the-phone-to-the-pc-by-usb): the size and the content are the ones of the eMMC image.

| Descriptor | Value |
|------------|-------|
| Device | `05C6:9006`, `Qualcomm CDMA Technologies MSM`, `QHSUSB_DLOAD`, serial number `1234567890ABCDEF` (the same for all the phones ?) |
| Interface 0 | DLOAD: class `FF`, subclass `FF`, protocol `FF`, bulk endpoints `0x81` and `0x01` |
| Interface 20 | Mass storage: class `08`, subclass `06`, protocol `50`, bulk endpoints `0x82` and `0x02` |

There are only 2 interfaces, so the number 20 is invalid. Linux logs a warning (`config 1 has an invalid interface number: 20 but max is 1`), but accepts it.

`handle_scsi_command` (`0x8FF33510`) handles these SCSI commands. The other ones are acknowledged without doing anything:

| Code | Command |
|-----:|---------|
| `0x03` | REQUEST SENSE |
| `0x12` | INQUIRY |
| `0x15` | MODE SELECT |
| `0x1A` | MODE SENSE |
| `0x23` | READ FORMAT CAPACITIES |
| `0x25` | READ CAPACITY |
| `0x28` | READ (`qhsusb_fd_ms_hotplug_dev_read`, `0x8FF3B868`) |
| `0x2A` | WRITE (`qhsusb_fd_ms_hotplug_dev_write`, `0x8FF3B8A8`) |

> [!WARNING]
> No secure boot check or write protection was found in the read and write handlers. A wrong write from the PC can brick the phone.

#### Limit of 64 KB per read

**A READ of more than 64 KB breaks the mass storage until SBL3 restarts.** The data buffer (`0x8F70FAEC`) is 64 KB long, and it's followed by the status sent at the end of each command (CSW, `0x8F71FAEC`). A larger read overwrites the signature of this status with data of the disk, and SBL3 never writes it again. The data of the read itself is correct, but the PC rejects its status, and the one of all the next commands.

The writes don't have this problem (checked up to 128 KB).

This was found by running this SBL3 in [QEMU](./qemu/README.md), **not on a phone**.

#### Use with Linux

Linux reads up to 120 KB at once, so it gets I/O errors as soon as it reads the partitions. Before connecting the phone, limit the transfers to 32 KB (the setting is lost at reboot):

```sh
sudo modprobe usb-storage
echo 05c6:9006:m | sudo tee /sys/module/usb_storage/parameters/quirks
```

> [!WARNING]
> Linux can also **modify the phone as soon as it's connected**: a desktop mounts the FAT partitions, and trying to mount `MainOS` and `Data` was enough to write 16 MB to them. Turn off the automatic mounting first. With GNOME:
> ```sh
> gsettings set org.gnome.desktop.media-handling automount false
> gsettings set org.gnome.desktop.media-handling automount-open false
> ```

#### USB reset

After a USB reset of a configured phone, SBL3 enables its endpoints again but doesn't queue a new receive buffer: the mass storage doesn't answer anymore (seen in QEMU). If the disk is lost after a disconnection, restart the phone in this mode.

### Serial boot log

The boot log is sent to the UART of GSBI5 (`0x16440000`, apparently GPIO 22–25), whereas the retail version only logs to the RAM. It is set up by an additional init procedure, `sub_8FF278DC`.

### Other differences

| Item | Engineering | Retail |
|------|-------------|--------|
| Parameter of the [vibration](#vibration-at-start-up) (probably mV) | 3000 | 2000 |
| Type GUIDs of `UEFI` and `SSD` | Hardcoded | Set by `sub_8FF286C0` (retail address), depending on a flash flag from the PBL |
| Memory zeroed on entry to the download mode (`0x8F700000`) | `0x2FB1C` bytes (includes the mass storage buffers `ms_rx_buffer`, `ms_tx_buffer`, `cbw` and `csw`) | `0xFA58` bytes |
| Exception handler table (`0x20` bytes past the end of the `RW` data, see [Image layout](#image-layout)) | Present in the file at `0x8FF53E38`, but never copied: `sbl3_main_ctl` has no scatter-load step | Copied to `0x2E000020` by `boot_scatterload_region` |
| Memory check before the download mode | The result of the first check is ignored | Any failure is fatal |
| USB shutdown | Can wait forever | Gives up after 500 polls |
| Fuse (QFPROM) test | Basic | Additional TrustZone test (but the test is disabled) |
| PLL setup field | `0x4800` | `0xBF00` |

> [!NOTE]
> The changes in the PMIC code and in the bus permission tables were not analysed.

## See also

- [Boot](./README.md) — the overall boot chain.
- [SBL2](./sbl2.md) — the previous stage, which loads SBL3.
- [UEFI](./uefi.md) — the next stage, loaded by SBL3.
- [TZ (TrustZone)](./tz.md) — the secure monitor SBL3 calls for milestones and fuse blowing.
- [Emergency programmer](./programmer.md) — the program uploaded over USB in EDL mode.
- [Unlock the bootloader](../unlock_bootloader/Readme.md) — the "engineering" SBL3.
- [Dump the Boot ROM](../boot_rom_dump/README.md) — patches the engineering SBL3 to add the Boot ROM to the [memory regions](#memory-regions) of the microSD dump.
- [Physical Memory Mapping](../memory/README.md)
- [hwnvibradime.sys](../drivers/hwnvibradime.md) — the vibrator driver used once Windows is running.
