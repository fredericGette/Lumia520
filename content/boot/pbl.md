# PBL (Qualcomm Primary Bootloader, Boot ROM)

The `PBL` is the first code executed after power-on. It is masked in the **Boot ROM** of the SoC (128 KiB at `0x00000000`) and is not stored in the eMMC: it can't be updated, and it is the trust root of the boot chain. It runs on the **ARM7TDMI** (the RPM processor), reads the fuses, finds the [`SBL1`](./sbl1.md) image on the boot device, authenticates it when secure boot is enabled, copies it into the **System IMEM** and jumps to it. When it can't do that, it enters the **Emergency Download mode** (EDL, USB `05C6:9008`), in which a host can push an [emergency programmer](./programmer.md).

See [Boot](./README.md) for the overall chain and [Physical Memory Mapping](../memory/README.md) for the addresses.

This page is reverse-engineered from a dump of the Boot ROM of a Lumia 520 (see [Dump the Boot ROM](../boot_rom_dump/README.md)). The image has no symbols. Its banner strings are:

```
QUALCOMM COPYRIGHT 2011
BOOT ROM VERSION: 2.0
QHSUSB VERSION: 02.02.07
```

The image still contains the names of its source files, used by the error handler (`pbl_mc.c`, `pbl_hw_init.c`, `pbl_flash.c`, `pbl_flash_sdcc.c`, `pbl_flash_spi.c`, `pbl_spi_driver.c`, `pbl_loader.c`, `pbl_auth.c`, `pbl_auth\secboot.c`, `pbl_auth\secboot_x509.c`, `pbl_auth\secboot_rsa_math.c`, `pbl_pmic.c`, `pbl_timer.c`, `pbl_dload.c`, `dload.c`, `dloadmgr.c`, `dloadusb.c`, `pbl_error_handler.c`, `qhsusb\src\dci\qhsusb_dci.c`). The function names used on this page are descriptive names chosen from these file names and from what the code does: they are not symbols, so the address is always given.

## Loading the image in IDA

The dump (`PBL.BIN`, `0x20000` bytes) is a raw image: it must be loaded as **ARM (ARMv4T, little-endian)** at address **`0x00000000`**, with the entry point at `0` (the reset vector, ARM mode). `bin2elf_pbl.py` wraps it in a minimal ELF (one `PT_LOAD` segment at `0`) so that IDA picks up the processor, the base and the entry point by itself. The file offset is the address.

## Memory used

The PBL has no RAM of its own: it uses the **RPM code RAM** (`0x20000`–`0x44000`), which will later receive the RPM firmware.

| Address | Content |
|---------|---------|
| `0x20000`–`0x20004` | Number of entries in the error log |
| `0x20004` | `20` (value written by the fatal error handler) |
| `0x20008`–`0x201E8` | Error log: 20 entries of 24 bytes (see [Error handling](#error-handling)) |
| `0x201E8`–`0x20240` | Flash shared data, given to SBL1 (boot device, sector size, read functions) |
| `0x20240`–`0x202A8` | [Hand-off block](#hand-off-to-sbl1) given to SBL1 |
| `0x202A8`–`0x202D8` | Main state of the PBL (boot option, IMEM range, download cookie, entry point of SBL1…) |
| `0x202D8`–`0x20328` | Copy of the 80-byte [header of SBL1](#image-header) |
| `0x20328`–`0x20338` | Error callbacks registered by SBL1, with their magic `0x4C2F0736` / `0x614883E2` |
| `0x20384`–`0x203B8` | Load whitelist: up to 5 `{start, end}` ranges |
| `0x203BC`–`0x2063C` | SDCC driver state |
| `0x20640`–`0x20660` | OEM root key hash read from the fuses |
| `0x20660`–`0x206B0` | Authentication state (secure boot flag, root key hash pointer, hardware ID, anti-rollback version…) |
| `0x26BF8`–`0x273F8` | EDL: receive buffer (2048 bytes) |
| `0x273F8`– | EDL: transmit buffer |
| up to `0x2E000` | Stack of every ARM mode (SP = `0x2E000`) |
| `0x43E50`–`0x43E5C` | [Download cookie](#download-cookies) (written by the later stages) |
| `0x43F18`–`0x43FE0` | Last fatal error: parameter, error code, line, then the source file name and the banner |
| `0x43FE0`–`0x44000` | Exception vector redirection table (see [Reset and exception vectors](#reset-and-exception-vectors)) |

Only two areas can receive a loaded image (the whitelist filled by `pbl_mc.c` at `0xBCE0`, checked by `0x64C4` before each load):

| Start | End | Region |
|-------|-----|--------|
| `0x2E000` | `0x43E4F` | RPM code RAM above the PBL stack, up to the download cookie |
| `0x2A000000` | `0x2A03FFFF` | System IMEM |

## Reset and exception vectors

The ROM starts with the ARM vector table. Only the reset vector (`0x0`) branches to the PBL code. The 7 other vectors (`0x18C`–`0x1FC`) load an address from a table in RAM, at **`0x43FE4`–`0x43FFC`**, and branch to it. The PBL fills this table with its own handlers at start (`0xBD84` copies 32 bytes from `0x124C0`). [SBL1](./sbl1.md#hand-off-to-sbl2) then replaces them with its own handlers, and the [RPM firmware](./rpm.md#start-up) with its own vectors.

The reset handler (`0x20`):

1. Saves `R0`–`R2` in the banked registers of the FIQ mode.
2. Sets bit 4 of 5 clock registers (`0x902BA4` `TLMM_CLK_CTL`, `0x902BA0` `TLMM_HCLK_CTL`, `0x902B80` `SEC_CTRL_CLK_CTL`, `0x90214C` `SFAB_AXI_S3_FCLK_CTL`, `0x902280` `IMEM0_ACLK_CTL`) and bit 1 of `0x63008` (`RPM_TIMERS_CLK_OFF_CTL`), and clears `0x62068` (`RPM_WDOG_UNMASKED_INT_EN`) and `0x62064` (`RPM_WDOG_FREEZE`): the RPM watchdog.
3. Reads bit 0 of the fuse register `0x706034` (`BOOT_CONFIG`). If it is **0**, it jumps to `0x20000` (the start of the RPM code RAM) without running the PBL. On a production phone this bit is 1 (the same register holds the [boot option](#boot-options)).
4. Sets the stack of every mode to `0x2E000`, clears the registers and jumps to the C entry (`0x8ED0`).

The C entry checks for what seems to be a **warm boot of the RPM**: if bit 7 or bit 8 of `0x0020002C` (`MPM_LOW_POWER_STATUS`, a register of the MPM at `0x00200000`, not the RPM code RAM) is set, it skips the whole boot, re-initialises a few clocks and jumps to the address stored at `0x43FE0`. At that point the RPM firmware has written `0x20000` there (its own reset vector), so the RPM restarts its firmware without reloading anything. Otherwise it installs the exception handlers and runs the main control.

## Main control

`pbl_main_ctl` (`0x6720`, `pbl_mc.c`):

1. Halts (infinite loop) if bit 0 of `0x702080` (`FEC_ESR`, fuse error correction status) is set, keeps only the 9 low bits of `0x7060C8` (`CAPT_SEC_GPIO`) and enables a set of clocks (`0x8228`).
2. Initialises its RAM (`0x9328`: copies the initial data, clears the `.bss`).
3. Runs the 12 procedures of the table at `0x10CE0`, one after the other, with the main state (`0x202A8`) as parameter. A procedure that returns an error ends in the [fatal error handler](#error-handling).
4. Checks that an image was loaded (`+0x10` = 1) and jumps to its entry point (`+0x14`), with `R0` = the [hand-off block](#hand-off-to-sbl1) `0x20240`.

| # | Function | Source file | Role |
|---|----------|-------------|------|
| 0 | `0xBB80` | `pbl_mc.c` | Initialise the main state: version 20, IMEM range `0x2A000000`–`0x2A03FFFC` |
| 2 | `0x8208` | | Configure the TLMM pad `0x8016C0` (= `0x104`) and write 1 to `0x800820` |
| 4 | `0x8800` | `pbl_hw_init.c` | Clock speed: 20 or, if the fuse bits `0x706020[15:14]` are 1, 65 (start PLL8, `PLL8_MODE` at `0x903140`, and switch the clocks to it) |
| 6 | `0x61BC` | `pbl_auth.c` | Read the [security fuses](#authentication): secure boot, root key hash, anti-rollback version, hardware ID |
| 8 | `0x8D38` | `pbl_pmic.c` | Start the SSBI link to the PMIC and read the power-on reason (see [PMIC](#pmic)) |
| 10 | `0x7EA0` | `pbl_dload.c` | Read and clear the [download cookie](#download-cookies) at `0x43E50` |
| 12 | `0x8594` | `pbl_hw_init.c` | Choose the [boot option](#boot-options) |
| 14 | `0x6EF8` | `pbl_flash.c` | Initialise the boot device and [find SBL1](#finding-sbl1) |
| 16 | `0xBCE0` | `pbl_mc.c` | Fill the load whitelist |
| 18 | `0x8B24` | `pbl_loader.c` | Read and check the [header](#image-header), load the image |
| 20 | `0x5F4C` | `pbl_auth.c` | [Authenticate](#authentication) the image |
| 22 | `0x9248` | `pbl_mc.c` | Fill the [hand-off block](#hand-off-to-sbl1) |

(The odd entries of the table are empty.)

## Timer

`pbl_timer.c` uses a free-running up-counter at `0x62000`, clocked at **4.8 MHz**:

| Register | Use in the PBL |
|----------|----------------|
| `0x62004` | Current count |
| `0x62008` | Control. Bit 0 = enable. Bit 1 is preserved |
| `0x6200C` | Writing 0 clears the count |

The delay function (`0xC0F8`) takes a time in **microseconds**. It stops the counter, clears it, waits until it reads 0, starts it again, then polls it until the target count. The target is `µs × 0x4CD / 256` (4.8 ticks per µs), except for five usual values which are constants (1, 5, 10, 1000 and 5000 µs → `4`, `0x18`, `0x30`, `0x12C0` and `0x5DC0`). A delay of `0x35531C` µs (about 3.5 s) or more is a fatal error.

The initialisation (`0xBA28`) also stops what seems to be a second timer of the same type (control register `0x62048`).

## Fuses

The PBL reads its configuration from the security controller (`0x700000`, see the [memory map](../memory/README.md#0x00100000--0x01000000)): the registers at `0x706000` are the fuse values seen by the hardware, those at `0x704000` the QFPROM rows after error correction (`QFPROM_CORR_*`; the raw rows, `QFPROM_RAW_*`, are at `0x700000`). The names come from the MSM8930 register list (`hwio.cmm`, see [Physical Memory Mapping](../memory/README.md)), which does not describe the bits: the meanings below come from how the PBL uses each bit.

| Register | Name | Bits | Use in the PBL |
|----------|------|------|----------------|
| `0x706020` | `FEATURE_CONFIG7` | 15:14 | 1 = boot at speed 65 instead of 20 (`0x863C`) |
| `0x706020` | `FEATURE_CONFIG7` | 13 | Configure an extra clock before the charger detection (`0x83DC`) |
| `0x706024` | `OEM_CONFIG0` | 0 | 1 = **no fallback and no EDL** after a fatal error: clear the RAM and halt |
| `0x706024` | `OEM_CONFIG0` | 1 | 1 = EDL stops after 90 s without a command |
| `0x706024` | `OEM_CONFIG0` | 2 | 1 = the charging loop of the PMIC stops after 90 s |
| `0x706024` | `OEM_CONFIG0` | 3 | With `0x70600C` bit 22: the fatal error handler writes PMIC registers before halting |
| `0x70600C` | `FEATURE_CONFIG2` | 22 | 1 = a PMIC is handled by the PBL (`pbl_pmic.c` runs) |
| `0x706028` | `OEM_CONFIG1` | 24, 28 | Where the low word of the hardware ID comes from (`0x7040B8`, `QFPROM_CORR_PTE_ROW0_LSB`, or `0x7060E4`) |
| `0x706034` | `BOOT_CONFIG` | 0 | 0 = jump to `0x20000` without running the PBL |
| `0x706034` | `BOOT_CONFIG` | 7:2 | **Boot option**, 1–16 (see [Boot options](#boot-options)). Very likely `BOOT_CONFIG[5:0]`, which can also be set by [pins](#boot-configuration-pins) |
| `0x706038` | `SECURE_BOOT1` | 3:0 | Index of the root key hash in the ROM table (0–12) |
| `0x706038` | `SECURE_BOOT1` | 4 | 1 = the root key hash is read from the fuses (`0x7042D8`–`0x704309`, `QFPROM_CORR_OEM_PK_HASH`) |
| `0x706038` | `SECURE_BOOT1` | 5 | 1 = **secure boot**: images are authenticated |
| `0x7060E0` | `JTAG_ID` | 27:0 | High word of the hardware ID (MSM id) |
| `0x7060E4` | `OEM_ID` | | Low word of the hardware ID |
| `0x7041E8` | `QFPROM_CORR_ANTI_REPLAY_LSB` | 1:0 | Anti-rollback version: number of bits set (0–2) |
| `0x7043F0` | `QFPROM_CORR_USB_VID_PID_LSB` | 31:16, 15:0 | Two 16-bit values, used by the charger detection and given to SBL1 (USB VID and PID, from the name) |
| `0x702080` | `FEC_ESR` | 0 | 1 = halt at start |

## Boot options

`0x8594` sets the boot option (`+0x04` of the main state). A [download cookie](#download-cookies) takes precedence; otherwise the value comes from the bits `0x706034[7:2]` (0 or more than 16 is a fatal error), set by the fuses and probably also by the [boot configuration pins](#boot-configuration-pins). `pbl_flash_init` (`0x6EF8`) then tries the devices in this order:

| Option | Devices tried |
|--------|---------------|
| 0 | Fatal error, so the [fallback](#error-handling): SD card on SDC3, then **EDL** (unless fuse `0x706024` bit 0 is set) |
| 1 | SD card on SDC3, then SDC1 |
| 2 | SD card on SDC3, then SDC2 |
| 3 | SDC1 |
| 4 | SDC2 |
| 5, 9, 16 | SPI flash, on 3 different ports (`pbl_flash_spi.c`): GSBI1, GSBI5 and GSBI9 according to the [Qualcomm sources](#error-codes) (which option uses which port was not checked) |
| 13 | None: **EDL** directly |
| 14 | SDC1, 4-bit bus |
| 15 | SDC2, 4-bit bus |
| 256 | SD card on SDC3, then **EDL** (download cookie 2) |
| 257 | SD card on SDC3 only (download cookie 3, and [fallback](#error-handling) after an error) |
| 6–8, 10–12 | Fatal error |

The SDCC controllers come from a table at `0x11620` (17 register addresses per controller, with its clock registers):

| Index | Controller | Address | On the Lumia 520 |
|-------|-----------|---------|------------------|
| 0 | SDC1 | `0x12400000` | eMMC |
| 1 | SDC2 | `0x12140000` | not used |
| 2 | SDC3 | `0x12180000` | microSD card |
| 3 | SDC4 | `0x121C0000` | not used |

On SDC1/SDC2, the PBL first initialises the card as an MMC (`0x7740`), with an 8-bit bus for options 1–4, then as an SD card (`0x78E4`) if this fails. On SDC3 it only tries an SD card.

> [!NOTE]
> The boot option of the Lumia 520 is not known (it boots from the eMMC on SDC1, so it is 1, 3 or 14), nor whether it is set by fuses or by [pins](#boot-configuration-pins). But whatever its value, the PBL **reads the microSD card** when the download cookie 2 or 3 is set, or after a failure to boot from the boot device. It still authenticates the SBL1 it finds there, so it must be signed by Nokia.

### Boot configuration pins

The boot option can also be set by GPIOs. This section comes from the **MSM8960** reference design (Qualcomm `80-N1622-41` Rev. D, sheet 5), not from the Lumia 520: the GPIO numbers were not checked on the MSM8227/MSM8930, and the wiring of the Lumia 520 is not known.

The pins have an internal pull-down: they read 0 unless a 10 kΩ pull-up is fitted. After the boot, they are used as RF control outputs. The last column is the choice made on the Qualcomm test platform (MTP8960).

| Signal | MSM8960 GPIO | Pull-up on the MTP8960 |
|--------|-------------:|------------------------|
| `BOOT_CONFIG[0]` | 118 | fitted (1) |
| `BOOT_CONFIG[1]` | 117 | fitted (1) |
| `BOOT_CONFIG[2]` | 116 | not fitted (0) |
| `BOOT_CONFIG[3]` | 115 | not fitted (0) |
| `BOOT_CONFIG[4]` | 114 | not fitted (0) |
| `BOOT_CONFIG[5]` | 113 | not fitted (0) |
| `BOOT_CONFIG[6]` | 112 | fitted (1) |
| `BOOT_FROM_ROM` | 119 | not fitted |
| `WDOG_DISABLE` | 111 | not fitted |

The schematic gives these values of `BOOT_CONFIG[5:0]`:

| Value | Boot device |
|------:|-------------|
| 0 | SDC3, then high-speed USB |
| 1 | SDC3, then SDC1 |
| 2 | SDC3, then SDC2 |
| 3 | SDC1 (eMMC): the choice of the MTP8960 |

They match the options 0 to 3 of the PBL (0 through its [fallback](#error-handling)), so `0x706034[7:2]` is very likely `BOOT_CONFIG[5:0]`. `BOOT_CONFIG[6]` selects "Secure Boot" (0) or "Fast Boot" (1); its use in this PBL was not identified. The schematic does not explain the levels of `BOOT_FROM_ROM` and `WDOG_DISABLE`.

The pull-ups are not needed if the corresponding `BOOT_CONFIG` fuses are blown: the hardware seems to combine the fuses and the pins. The 9 signals may be the 9 low bits of `CAPT_SEC_GPIO` (`0x7060C8`) kept by the [main control](#main-control), but only the number of bits and the name of the register suggest it.

The pull-ups are supplied by the 1.8 V rail `VREG_S4` through a P-channel FET driven by `MSM_RESOUT_N`, so only while this signal is low. This avoids a leakage current into the GPIOs after the boot.

## Download cookies

The later stages can ask the PBL to change its boot by writing three words to `0x43E50` (in the RPM code RAM, which survives a reset) and resetting the phone. `pbl_dload_check_cookie` (`0x7EA0`) reads them and clears them:

| `0x43E50` | `0x43E54` | `0x43E58` | Type | Boot option |
|-----------|-----------|-----------|------|-------------|
| `0x188D442F` | `0x06D73E09` | `0x88888888` | 1 | 13: EDL |
| `0x322A4F99` | `0xC67E4350` | `0x77777777` | 2 | 256: SD card, then EDL |
| `0xDFE699D3` | `0x8423C761` | `0x66666666` | 3 | 257: SD card |

The type 1 was checked in [QEMU](./qemu/README.md#emergency-download-mode): with this cookie written before a reset, the PBL enters EDL.

The cookie of type 2 is the one written by `boot_dload_transition_pbl_forced_dload` in [SBL1](./sbl1.md#error-handling), [SBL2](./sbl2.md) and [SBL3](./sbl3.md) when they fail.

## Finding SBL1

On an SD card or an eMMC, the PBL looks for the partition of SBL1 (`0x7740` / `0x78E4`):

1. **eMMC boot partition** (MMC only): the PBL reads the `EXT_CSD`. If `PARTITION_CONFIG` (byte 179) enables `boot1` or `boot2`, it reads from this boot partition. Otherwise it reads the user area.
2. **GPT** (`0xE4C8`): the PBL reads the primary GPT header (sector 1), or the backup one (last sector) if the primary is not valid (`"EFI PART"` signature). It looks for the first partition whose type GUID is **`DEA0BA2C-CBDD-4805-B4F9-F428251C3E98`** (the `SBL1` partition in [eMMC partitions](../windows_partitions/README.md)), and checks that it is inside the usable area of the disk.
3. **MBR** (`0xEF58`), if no GPT partition was found: the PBL reads sector 0, checks the `0xAA55` signature and takes the first **active** partition (boot indicator `0x80`).
4. The first sector of the partition must start with the code word **`0x844BDCD1`** (`0x760C`). The PBL then installs the read functions of the device in the flash shared data.
5. The word at offset 8 of the first sector must be **`0x7D0B435A`** (`0x3014`). The header of the image is then read at offset **`0x2800`** of the partition.

This is why the `SBL1` partition starts with the 12-byte block `0x844BDCD1`, `0x73D71034`, `0x7D0B435A` (repeated at `0`, `0x800`, `0x1000` and `0x1800`, see [SBL1](./sbl1.md#image-layout)), followed by the header at `0x2800`.

## Image header

`pbl_load_image` (`0x8B24`, `pbl_loader.c`) reads the 80-byte header into `0x202D8` and checks it. It is the same format as the header of [SBL1](./sbl1.md#boot-image-header-0x2800) and of the [emergency programmer](./programmer.md):

| Offset | Check |
|-------:|-------|
| `0x04` | Magic, must be `0x73D71034` |
| `0x14` | Offset of the image in the partition, not 0 |
| `0x18` | Destination address. `0xFFFFFFFF` = start of the System IMEM (`0x2A000000`) |
| `0x1C` | Image size, not 0. Must be code + signature + certificates, rounded up to 4 bytes |
| `0x20` | Code size, not 0 |
| `0x24`–`0x30` | Address and size of the signature and of the certificate chain |
| `0x34` | `oem_root_cert_sel`: which root certificate of the image to use (1 = the first). Given to the certificate check when the root key hash comes from the fuses |
| `0x38` | `oem_num_root_certs`: number of root certificates in the image. Used in the same case |

The destination range must be in the [load whitelist](#memory-used). The image is then read from the device to the destination, and its entry point is the destination address.

## Authentication

Images are authenticated **only if secure boot is enabled** (fuse `0x706038` bit 5). Otherwise the PBL jumps to any image with a valid header.

**Root key hash.** The PBL needs the SHA-256 of the root certificate it trusts:

- if fuse `0x706038` bit 4 is set, it reads the 32 bytes from the fuses, 5 bytes per 8-byte row and 2 in the last one, (`0x7042D8`–`0x704309`, `QFPROM_CORR_OEM_PK_HASH`) into `0x20640`;
- otherwise it takes one of the **13 hashes of the ROM table** at `0x119A4`, selected by `0x706038[3:0]`.

The root of the Nokia chain (`Nokia Windows Bootloader Trustroot CA 000004CF KCI`, SHA-256 `F771E62AF89994064F77CD3BC16829503BDF9A3D506D3FACECAEF3F808C868FD`, the **RKH** of the [programmer](./programmer.md)) is **not** in the ROM table. So, on the Lumia 520, the root key hash is the one blown in the fuses by Nokia. The leaf certificate also carries this hash in its subject.

**Checks.** `pbl_auth_image` (`0x5F4C`) calls the `secboot` library:

1. `0xF840` checks the certificate chain (X.509, RSA) against the root key hash and decodes the attributes of the leaf certificate (`SW_ID`, `HW_ID`, `DEBUG`, `OEM_ID`, `SHA1` / `SHA256`).
2. The image type (low word of `SW_ID`) must be **0** (SBL1) or **3** (the programmer has `SW_ID=…0003`). Both paths accept both types.
3. The version (high word of `SW_ID`) must be greater than or equal to the anti-rollback version of the fuses (`0x7041E8[1:0]`).
4. `0xF284` checks the signature of the header + code hash against the leaf key, and that `HW_ID` matches the hardware ID of the fuses: `0x7060E0[27:0]` in the high word (`0x007D00E1` on the Lumia 520), `0x7060E4` or `0x7040B8` in the low word (OEM_ID and MODEL_ID, `00000000`).

A failure is a fatal error (error codes 7, 8, 15, 18, see [Error codes](#error-codes)).

### Crypto engine

The SHA-1 and SHA-256 hashes are computed by the hardware **crypto engine 1** at `0x18500000` (the one used later by [qcearm8930.sys](../drivers/qcearm8930.md)), without DMA. The code around `0xC50` (data) and `0xEC8` (setup) uses these registers:

| Register | Use in the PBL |
|----------|----------------|
| `0x18500008` | Data input, one 32-bit word at a time (big-endian value of 4 bytes of the message) |
| `0x18500100` | Status: bit 0 = error, bit 1 = operation done, bit 2 = ready for a data word, bits 12:10 = state (not 0 once started) |
| `0x18500200` | Size of the data to write, rounded up to 16 bytes |
| `0x18500204` | Writing 1 starts the operation |
| `0x18500400` | Hash configuration: `0x001` = SHA-1, `0x201` = SHA-256. Bit 14 = last segment (the engine adds the padding) |
| `0x18500404` | Exact size of the segment, in bytes |
| `0x18500450`–`0x1850046F` | Hash state (5 or 8 words): initial value before the operation, result after it |
| `0x185004A0`, `0x185004A4` | Number of bytes already hashed (low, high) |
| `0x18500500` | General configuration (`0x6074` is the last value written) |

The hash state and the byte count are saved and restored between two segments, so a hash can be computed in several operations. The ROM also has code for the cipher part of the engine (`0xD70`, `0xA90`), which isn't used to authenticate SBL1.

With secure boot enabled, the PBL computes 5 hashes for the SBL1 of the Lumia 520:

| # | Algorithm | Size (bytes) | Data |
|---|-----------|-------------:|------|
| 1 | SHA-1 | 943 | Not identified (part of the leaf certificate ?) |
| 2 | SHA-256 | 900 | Root certificate. The result is the root key hash `F771E62A…` |
| 3 | SHA-256 | 82816 (`0x14380`) | 80-byte header + code (`0x50` + `0x14330`) |
| 4 | SHA-256 | 40 | (`SW_ID` XOR `0x3636363636363636`), then hash 3 |
| 5 | SHA-256 | 40 | (`HW_ID` XOR `0x5C5C5C5C5C5C5C5C`), then hash 4 |

Hash 5 is the last one computed, so it should be the one compared with the signature. It ties the signature to the `SW_ID` and to the `HW_ID`.

> [!NOTE]
> These registers and hashes were checked by running the ROM in an emulator (Unicorn), with an eMMC dump and the root key hash of Nokia as fuse values: the PBL accepts SBL1, and refuses it (error code 8) if one bit of its code is changed.

## Hand-off to SBL1

The PBL jumps to SBL1 with `R0` = `0x20240`. This block is filled by procedure 22 (`0x9248`): SBL1 copies 104 bytes from it (`sbl1_retrieve_shared_info_from_pbl`).

| Offset | Content |
|-------:|---------|
| `0x00` | `0x20200` |
| `0x04` | Pointer to the [function table](#function-table-for-sbl1) `0x10D40` |
| `0x08` | `0x2E000`: stack base of the PBL |
| `0x0C` | `0x201E8`: start of the PBL data passed on |
| `0x10` | `0x170`: size of these data |
| `0x14` | Version of the main state (20) |
| `0x18` | Low word of the hardware ID |
| `0x1C`, `0x20` | The two 16-bit values of `0x7043F0` (`USB_VID_PID`) |
| `0x24` | `0x201E8`: flash shared data (boot device, sector size, read functions) |
| `0x28`–`0x50` | Authentication data: secure boot flag, root key hash pointer and size, hardware ID, anti-rollback version, fuse flags, pointer to the ROM hash table |
| `0x54` | `0x202D8`: copy of the header of SBL1 |
| `0x58`, `0x5C` | Results of the [PMIC](#pmic) procedure: power-on register, charger detection |

### Function table for SBL1

The table at `0x10D40` lets the later stages call back into the Boot ROM:

| Index | Address | Function |
|------:|---------|----------|
| 0 | `0x8AF4` | Register two error callbacks (called by the PBL error handler, stored with the magic `0x4C2F0736` / `0x614883E2`) |
| 1 | `0xF840` | Check a certificate chain (`secboot`) |
| 2 | `0xF284` | Check an image signature (`secboot`) |
| 3 | `0x251C` | Enter EDL |
| 4 | `0x63B8` | Restart the boot from the SD card (the [fallback](#error-handling)) |

[SBL1](./sbl1.md), [SBL2](./sbl2.md) and [SBL3](./sbl3.md) use the secure boot flag and the root key hash passed this way (`boot_pbl_is_auth_enabled`).

## PMIC

When fuse `0x70600C` bit 22 is set, `pbl_pmic_init` (`0x8D38`) starts the SSBI link to the PMIC (`0x300000` / `0x500000`) and checks that register 3 reads `0x5A`. It reads PMIC register 4 (power-on reason ?):

- `0x24` (in the bits `0xF4`): it starts the USB stack to detect a charger (with a second USB device descriptor, `05C6:F006`) and waits in a loop. With fuse `0x706024` bit 2, the loop stops after 90 s.
- Then it writes register 5.

The register 4 value and the charger detection result are passed to SBL1. This part was only read quickly.

## Error handling

`pbl_error_log` (`0x6BEC`) adds an entry to the error log at `0x20008` (20 entries at most), and is used for errors the PBL can recover from. Its first parameter points to a 12-byte record `{line, file, code}` and the 3 others are free parameters. The 24-byte entry is a copy of them:

| Offset | Content |
|-------:|---------|
| `0x00` | Line number |
| `0x04` | Pointer to the source file name |
| `0x08` | Error code |
| `0x0C`–`0x14` | 3 parameters |

`pbl_fatal_error` (`0x6CD8`) is called with a source file, a line and an error code:

1. Calls the error callback registered by SBL1, if any.
2. Logs the error and copies the line, code and parameter to `0x43F18`–`0x43F20`, then the file name and the banner of the ROM from `0x43F24`. These survive a reset and can be read by the next boot.
3. If fuse `0x706024` bit 0 is **0**, calls `pbl_fallback` (`0x63B8`):
   1. If the boot option is not already 13 or 257, it sets the boot option to **257** and runs the procedures 14 to 22 again: it tries to boot **SBL1 from the microSD card**.
   2. If this is not possible, it enters **EDL** (`0x251C`).
4. Otherwise (or if EDL returns), it clears `0x2E000`–`0x43E50`, the System IMEM, its own RAM and its stack, then halts. With fuse `0x70600C` bit 22 and `0x706024` bit 3 set, it first writes PMIC registers `0x1C`, `0x10A`, `0x11D` and `0x204` (shutdown ?).

### Error codes

These names come from the Qualcomm boot sources of the later MSM8909. The PBL of that chip is different, but the codes 7, 8, 15 and 18 match the checks done [here](#authentication). The other ones were not checked in this ROM, and the last ones may not exist in it.

| Code | Meaning |
|-----:|---------|
| 1 | Flash detection, read or write error |
| 2 | Flash timeout |
| 3 | Assertion |
| 4 | SBL1 can't be loaded |
| 5 | Bad format of SBL1 |
| 6 | Flash specification version |
| 7 | Certificate chain refused |
| 8 | Signature refused |
| 9 | Exception or other error |
| 10 | Download mode can't be loaded |
| 11 | Bad boot option |
| 12 | SDCC speed selection |
| 13 | Out of bounds |
| 14 | Null pointer |
| 15 | Anti-rollback: the image is too old |
| 16 | Bad number of OEM root certificates |
| 17 | Bad OEM root certificate selected |
| 18 | Bad image type |
| 19 | No PMIC, or not the expected one |
| 20 | Failure of the "fast low current boot", which powers off the phone |
| 21 | USB enumeration failed |
| 22 | Error of the Sahara protocol |
| 23 | Watchdog reset debug |
| 24 | Stack copy error |

## Emergency Download mode (EDL)

`dload_main` (`0x362C`) starts the USB stack (`qhsusb`, version 02.02.07) and waits for packets. The phone enumerates as:

| Field | Value |
|-------|-------|
| `idVendor` / `idProduct` | `05C6` / `9008` |
| Manufacturer | `Qualcomm CDMA Technologies MSM` |
| Product | `QHSUSB_DLOAD` |
| Interface | class `FF`, subclass `FF`, protocol `FF` |
| Endpoints | `0x81` bulk IN, `0x01` bulk OUT |

It speaks the Qualcomm **DLOAD** (DMSS download) protocol: HDLC frames delimited by `0x7E`, with `0x7D` escaping and a CRC-16. Addresses and lengths are **big-endian**. `dload_process_packet` (`0x32D0`) handles these commands:

| Command | Name | Parameters | Action |
|--------:|------|------------|--------|
| `0x01` | Write | 24-bit address, 16-bit length, data | Copy the data to memory |
| `0x04` | Erase | 24-bit address, 24-bit length | Fill the range with zeros |
| `0x05` | Go | 32-bit address | Authenticate and [start the image](#go-command) whose header is at this address |
| `0x06` | No-op | | ACK |
| `0x07` | Parameter request | | Reply `0x08`: protocol version 8, minimum version 1, maximum write size, model `0x90` |
| `0x0A` | Reset | | ACK, stop the USB stack and reset (watchdog `0x62060`) |
| `0x0C` | Version request | | Reply `0x0D` with `"PBL_DloadVER2.0"` |
| `0x0E` | Power off | | Same as reset |
| `0x0F` | Write (32-bit) | 32-bit address, 16-bit length, data | Copy the data to memory |
| `0x16` | | | Reply `0x16`, `0x20`, then the 4-byte low word of the hardware ID |
| `0x17` | | | Reply `0x17`, `0x00`, `0x40`, then the 8-byte hardware ID |
| `0x18` | | | Reply `0x18`, `0x01`, `0x00`, then the 32-byte **root key hash** |

The write and erase commands only accept a range inside the [load whitelist](#memory-used) (`0x2E000`–`0x43E4F` or `0x2A000000`–`0x2A03FFFF`): the PBL can't be used to read memory, and nothing can be written outside these two areas. A bad command gets a NAK with the standard DLOAD codes (1 = bad CRC, 2 = invalid address, 3 = invalid length, 4 = packet too short, 6 = invalid command, 11 = image refused).

Checked in [QEMU](./qemu/README.md#emergency-download-mode), with the real PBL: the USB descriptors, the commands `0x06`, `0x07`, `0x0C`, `0x17`, `0x18` and a write (`0x0F`) to `0x2A000000`. The bulk packets are 512 bytes long, in high speed.

If fuse `0x706024` bit 1 is set, EDL ends with a fatal error after 90 s without a complete packet.

### Go command

The address of the Go command is the address of an **80-byte image header** (the same format as [above](#image-header)), not an entry point. `pbl_auth_loaded_image` (`0x5C3C`) checks that the image is in the whitelist and, if secure boot is enabled, authenticates it exactly like SBL1. It returns the destination address of the header, which must be in the whitelist too. The PBL then ACKs, stops the USB stack and jumps to it.

This is how the [emergency programmer](./programmer.md) is started: the host writes the whole file (header, code, signature and certificates) with `0x0F` and sends `0x05` with the address of the header.

## See also

- [Boot](./README.md) — the overall boot chain (PBL → SBL1 → SBL2 → SBL3 → UEFI → MainOS) and EDL mode.
- [Dump the Boot ROM](../boot_rom_dump/README.md) — how this image was read.
- [SBL1](./sbl1.md) — the next stage, loaded by the PBL.
- [Emergency programmer](./programmer.md) — the image pushed over USB in EDL mode.
- [RPM](./rpm.md) — the firmware that replaces the PBL data in the RPM code RAM and reuses the vector table at `0x43FE0`.
- [eMMC partitions](../windows_partitions/README.md) — the `SBL1` partition and its type GUID.
- [Physical Memory Mapping](../memory/README.md) — Boot ROM, RPM code RAM, security controller, SDCC controllers.
