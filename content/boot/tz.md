# TZ (Qualcomm TrustZone / TZBSP)

`TZ` is the **TrustZone** monitor of the MSM8930. It is loaded and authenticated by [SBL2](./sbl2.md#boot-configuration) from the [`TZ` partition](../windows_partitions/README.md) (partition type GUID `A053AA7F-40B8-4B1C-BA08-2F68AC71A4F4`). SBL2 runs it immediately (`tz_exec_func`, caches and MMU off); TrustZone initialises itself and returns to SBL2. From then on it stays resident in the **secure world** and serves the later boot stages ([SBL3](./sbl3.md), UEFI) and the MainOS through **SMC** calls. See [Boot](./README.md) for the overall chain.

The image is the Qualcomm **TZBSP** (TrustZone Board Support Package). It runs from the **System IMEM** at `0x2A000000` — the same memory [SBL1](./sbl1.md) ran from, now reused once SBL1 has handed off (see [Physical Memory Mapping](../memory/README.md#internal-memories)).

This page is reverse-engineered from a dump of the `TZ` partition of the Lumia 520. It is static analysis, untested on a phone (but TZ also runs in [QEMU](./qemu/README.md), where the [start-up](#start-up) and the [loading of an application](#loading-an-application-0x3f001) were observed) — except the PIL-unlock scrub, whose removal was confirmed by the one-byte `TZ` patch (see [Unlocking a region](#unlocking-a-region-tzbsp_pil_unlock_area-smc-0x806) and [Dump the decrypted WCNSS firmware](../wcnss_firmware_dump/README.md)).

## Loading the image in IDA

As for [SBL1](./sbl1.md#loading-the-image-in-ida) and [SBL2](./sbl2.md#loading-the-image-in-ida), the raw `TZ.img` must be wrapped in a minimal ELF so IDA picks up the architecture, the load address and the entry point from the program header. The code is **ARM (ARMv7-A)**, loaded at **`0x2A000000`**, which is also the entry point.

`TZ.img` is a plain v3 Qualcomm boot image (a 40-byte header, no `0x2800` preamble like SBL1). A small script turns it into `TZ.elf`:

```
python mbn2elf.py TZ.img TZ.elf
```

It reads the load address and the code size from the header, emits one RWX `PT_LOAD` segment with the code at the load address, and adds a `.text` and a `.shstrtab` section. The signature and the certificate chain are **not** copied into the ELF (they are signing data, not code).

To convert between a code address and a file offset in the **original `TZ.img`**:

> **file offset = address − `0x2A000000` + `0x28`**

## Image layout

| Segment | File range (`TZ.img`) | Load range | Content |
|---------|-----------|------------|---------|
| `.header` | `0x0`–`0x28` | — | 40-byte boot image header |
| `.text` | `0x28`–`0x30758` | `0x2A000000`–`0x2A030730` | Code and read-only data (`0x30730` bytes) |
| `.signature` | `0x30758`–`0x30858` | `0x2A030730` | Signature (`0x100` bytes) |
| `.certificates` | `0x30858`–`0x32058` | `0x2A030830` | Certificate chain (`0x1800` bytes) |
| padding | `0x32058`–`0x7D000` | — | `0xFF` / `0x00` fill |

### Boot image header (`0x0`)

| Offset | Value | Meaning |
|-------:|-------|---------|
| 0x00 | `0x00000019` | Image id (`0x19`, TrustZone) |
| 0x04 | `0x00000003` | Header version |
| 0x08 | `0x00000000` | Image source |
| 0x0C | `0x2A000000` | Image destination / load address |
| 0x10 | `0x00032030` | Image size (code + signature + certificates) |
| 0x14 | `0x00030730` | Code size |
| 0x18 | `0x2A030730` | Signature pointer |
| 0x1C | `0x00000100` | Signature size |
| 0x20 | `0x2A030830` | Certificate chain pointer |
| 0x24 | `0x00001800` | Certificate chain size |

The `TZ` partition is `0x3E8` sectors (`0x7D000` bytes) — see the [eMMC partitions](../windows_partitions/README.md).

At run time TZBSP also uses System IMEM outside the loaded code: its `.bss` and various state blocks sit above `0x2A030730`, and it keeps per-core data up to about `0x2A03F738` (`4 × cpu_id`). The crash/debug cookie area around `0x2A03F000` shared with [SBL2](./sbl2.md#after-a-crash) and [SBL3](./sbl3.md#download-mode) is part of the same IMEM.

## Start-up

The image starts with the ARMv7 exception vector table at `0x2A000000`:

| Offset | Vector | Target |
|-------:|--------|--------|
| 0x00 | Reset | `loc_2A00002C` → cold/warm split |
| 0x04 | Undefined | `loc_2A000028` (spin) |
| 0x08 | SWI / SMC | `tzbsp_loop_here` |
| 0x0C | Prefetch abort | `loc_2A000024` (spin) |
| 0x10 | Data abort | `loc_2A000020` (spin) |
| 0x14–0x1C | Reserved / IRQ / FIQ | `tzbsp_loop_here` |

The reset path reads the flag `dword_2A02B48C`: if it is 0 the core takes the **cold-boot** branch (`loc_2A0001B4`), otherwise a **warm/secondary-core** branch.

`start` (`0x2A0001B4`) is the C entry:

- **Warm / secondary core** (flag already set): programs a few `0x0200xxxx` registers (RPM-side handshake), takes a per-core spinlock, records the core in a bitmask, switches through the ARM modes (`CPSR` `0xD3`/`0xDB`/`0xD7`), calls `kr_sysini()` (Krait core init: caches, branch prediction) and returns into the dispatcher.
- **Cold boot** (flag 0): saves the incoming arguments, sets up the first core, calls the one-time init, sets the flag to 1, applies a Krait errata workaround (checks the MIDR `0x510F06xx` / family, sets `ACTLR2` bit 22), then enters the monitor.

One-time init registers the **PIL** (Peripheral Image Loader) and the subsystem table: `sub_2A0008E0` logs `"Initializing PIL"`, clears `dword_2A02C020` (`0x208` bytes) and initialises **10** subsystem descriptors (13 dwords each).

The hardware brought up during init is visible in the error strings `DMOV Init Failed`, `SBI Init Failed`, `PMIC Init Failed`, `BAM Init Failed`, `SMMU Init Failed`, `Failed to initialize HW crypto` (`0x2A012D50`…): DMA mover, SSBI, PMIC, BAM, the SMMU and the hardware crypto engine (CE).

## SMC syscall interface

The secure monitor dispatches **SMC** calls through a registry. The dispatcher descriptor at `0x2A029DD8` holds the table bounds `{0x2A02B49C, 0x2A02B9E8}`. Each entry is variable length:

| Field | Size | Meaning |
|-------|------|---------|
| command | 4 | Command id (see table) |
| name pointer | 4 | Pointer to the handler name string |
| name length | 4 | Length of that string |
| handler | 4 | Handler address |
| argument count | 4 | Number of 32-bit arguments (`n`) |
| argument sizes | 4 × `n` | Size of each argument (4 = word, 16 = 16-byte buffer, 1 = byte) |

### SMC id encoding

The value a caller passes to the SMC instruction is:

> **smc_id = (command << 12) | argument_count**

This reconciles the two TZ calls already documented in [SBL3](./sbl3.md): `boot_rollback_blow_version` calls `0x2006004` (command `0x2006` = `tzbsp_qfprom_rollback_write_row`, 4 args), and the "boot stage done" call `0x403002` is command `0x403` = `tzbsp_milestone_set` with 2 args.

### Registered handlers

47 handlers are registered, grouped by service (the high bits of the command):

| Command | SMC id | Handler | Args | Role |
|--------:|-------:|---------|-----:|------|
| `0x0401` | `0x401002` | `tzbsp_set_boot_addr` | 2 | Set a core's warm-boot entry address |
| `0x0403` | `0x403002` | `tzbsp_milestone_set` | 2 | Record a boot milestone (used by SBL3 to signal end of stage) |
| `0x0405` | `0x405004` | `tzbsp_cpu_config` | 4 | CPU configuration |
| `0x0406` | `0x406004` | `tzbsp_cpu_config_query` | 4 | Query CPU configuration |
| `0x0801` | `0x801002` | `tzbsp_pil_init_image_ns` | 2 | Register a non-secure image with the PIL |
| `0x0802` | `0x802003` | `tzbsp_pil_mem_area` | 3 | Declare a subsystem's memory area |
| `0x0805` | `0x805001` | `tzbsp_pil_auth_reset_ns` | 1 | Authenticate and bring a subsystem out of reset |
| `0x0806` | `0x806001` | `tzbsp_pil_unlock_area` | 1 | Unlock a subsystem's memory area — [zeroes it first](#unlocking-a-region-tzbsp_pil_unlock_area-smc-0x806) |
| `0x0807` | `0x807001` | `tzbsp_pil_is_subsystem_supported` | 1 | Is a subsystem supported |
| `0x0808` | `0x808001` | `tzbsp_pil_is_subsystem_mandated` | 1 | Is a subsystem mandated |
| `0x0c01` | `0xc01001` | `tzbsp_write_lpass_qdsp6_nmi` | 1 | NMI to the LPASS Hexagon |
| `0x0c02` | `0xc02002` | `tzbsp_set_cpu_ctx_buf` | 2 | Set the CPU-context dump buffer |
| `0x0c03` | `0xc03002` | `tzbsp_write_mss_qdsp6_nmi` | 2 | NMI to the modem Hexagon |
| `0x0c04` | `0xc04002` | `tzbsp_set_l1_dump_buf` | 2 | Set the L1-cache dump buffer |
| `0x0c06` | `0xc06001` | `tzbsp_query_l1_dump_buf_size` | 1 | Query L1 dump buffer size |
| `0x0c07` | `0xc07002` | `tzbsp_set_l2_dump_buf` | 2 | Set the L2-cache dump buffer |
| `0x0c08` | `0xc08001` | `tzbsp_query_l2_dump_buf_size` | 1 | Query L2 dump buffer size |
| `0x1001` | `0x1001002` | `tzbsp_lock_shared_resource` | 2 | Lock a shared resource |
| `0x1002` | `0x1002002` | `tzbsp_resource_config` | 2 | Configure a resource |
| `0x1801` | `0x1801001` | `tzbsp_is_service_available` | 1 | Is a service available |
| `0x1802` | `0x1802002` | `tzbsp_get_diag` | 2 | Read the TZ diagnostic area |
| `0x1803` | `0x1803001` | `tzbsp_fver_get_version` | 1 | Get a feature version |
| `0x1c01` | `0x1c01002` | `tzbsp_ssd_decrypt_img_ns` | 2 | SSD: decrypt an image |
| `0x1c02` | `0x1c02002` | `tzbsp_ssd_encrypt_keystore` | 2 | SSD: encrypt a keystore |
| `0x1c03` | `0x1c03002` | `tzbsp_ssd_parse_md_xml` | 2 | SSD: parse the metadata XML |
| `0x1c04` | `0x1c04003` | `tzbsp_ssd_decrypt_chunk` | 3 | SSD: decrypt a chunk |
| `0x2001` | `0x2001001` | `tzbsp_blow_sw_fuse` | 1 | Blow a software fuse |
| `0x2002` | `0x2002001` | `tzbsp_is_sw_fuse_blown` | 1 | Is a software fuse blown |
| `0x2003` | `0x2003004` | `tzbsp_qfprom_write_row` | 4 | Write one QFPROM row |
| `0x2004` | `0x2004004` | `tzbsp_qfprom_write_multiple_rows` | 4 | Write several QFPROM rows |
| `0x2005` | `0x2005004` | `tzbsp_qfprom_read_row` | 4 | Read one QFPROM row |
| `0x2006` | `0x2006004` | `tzbsp_qfprom_rollback_write_row` | 4 | Blow an anti-rollback fuse (used by SBL3) |
| `0x2801` | `0x2801002` | `tzbsp_prng_getdata_syscall` | 2 | Hardware RNG |
| `0x2c01` | `0x2c01004` | `tzbsp_secure_channel_init` | 4 | Open a secure channel |
| `0x2c02` | `0x2c02002` | `tzbsp_secure_channel_deinit` | 2 | Close a secure channel |
| `0x3001` | `0x3001004` | `tzbsp_exec_protect_memory2` | 4 | Protect a memory region (XPU) |
| `0x3402` | `0x3402002` | `tzbsp_dcvs_register_core` | 2 | DCVS: register a core |
| `0x3403` | `0x3403002` | `tzbsp_dcvs_set_params` | 2 | DCVS: set parameters |
| `0x3405` | `0x3405002` | `tzbsp_dcvs_init` | 2 | DCVS: init |
| `0x3406` | `0x3406004` | `tzbsp_dcvs_set_power_params` | 4 | DCVS: set power parameters |
| `0x3801` | `0x3801006` | `tzbsp_nfdbg_config` | 6 | Non-secure debug config |
| `0x3802` | `0x3802000` | `tzbsp_nfdbg_ctx_size` | 0 | Non-secure debug context size |
| `0x3803` | `0x3803001` | `tzbsp_nfdbg_is_int_ok` | 1 | Non-secure debug check |
| `0x3e801` | `0x3e801001` | `tzbsp_exec_smc_ext` | 1 (16-byte) | Execute an extended SMC |
| `0x3f001` | `0x3f001001` | `tzbsp_exec_smc` | 1 (16-byte) | Execute an SMC |
| `0x3f401` | `0x3f401002` | `tzbsp_tzos_smc` | 2 | Call into the TZ OS |
| `0x3f801` | `0x3f801004` | `tzbsp_oem_do_something` | 4 | OEM hook |

### Loading an application (`0x3F001`)

The UEFI sends the `WINSECAPP` partition to TZ with the older form of SMC, where `R0` = 1 and `R2` is the address of a buffer (see [TzeLoaderDxe](./uefi.md#trustzone-application)):

| Offset | Value | Meaning |
|-------:|-------|---------|
| `0x00` | 88 | Length of the buffer |
| `0x04` | 16 | Offset of the arguments |
| `0x08` | 64 | Offset of the response |
| `0x0C` | `0x3F001` | Command |
| `0x10` | 1 | Request: load an application |
| `0x14` | 0 | ? |
| `0x18` | `0x7FE00` | Size of the image |
| `0x1C` | | Physical address of the image |
| `0x20` | | Name, 32 bytes (empty) |
| `0x48` | 1 | Response: success |
| `0x4C` | 0 | Response: ? |
| `0x50` | `0xEE01` | Response: type (application identifier) |
| `0x54` | 1 | Response: identifier of the application |

[qcscm8930.sys](../drivers/qcscm8930.md) finds this identifier later, with the name `qcom.tz.winsecapp`.

## Services

### Peripheral Image Loader (PIL)

The PIL (`tzbsp_pil_*`, the `Initializing PIL` path) is how the non-secure world brings up the other processors (modem/MSS, audio DSP/LPASS, etc.): the HLOS hands TrustZone an image and a memory area, TrustZone authenticates it, protects its memory with the **XPU**, and releases the subsystem from reset. The subsystem names appear in the memory-map strings (`LPASS`, `MMSS_IMEM`, `SYS_IMEM`, …). Ten subsystem slots are initialised at start-up.

The ten slots live in the array `dword_2A02C020` (`0x208` bytes, cleared by `sub_2A0008E0`), one `0x34`-byte record per channel. The channel number is the PAS peripheral id used by [qcpil8930.sys](../drivers/qcpil8930.md) (1 = ADSP/Q6, 4 = modem SW, 5 = modem FW, 6 = WCNSS). Within a record, `+0x04` holds the registered image and `+0x2C` (index 11) holds the **state** (3 = authenticated / running; reset to 1 once the region is unlocked).

#### Unlocking a region (`tzbsp_pil_unlock_area`, SMC `0x806`)

This is the command [qcpil8930.sys](../drivers/qcpil8930.md) sends on an image **unload** (IOCTL `0x9C412408`) and that [qccdi8930.sys](../drivers/qccdi8930.md)'s `SetMemoryProtection` sends before a crash dump. **It scrubs the region to zero as it unlocks it** — the decrypted subsystem image is never handed back to the non-secure world.

`tzbsp_pil_unlock_area(ch)` (`sub_2A000480`):

1. Rejects `ch == 7` and the "PIL not ready" case (`sub_2A00359E`). If the slot has no image (`+0x04 == 0`) it does nothing.
2. `sub_2A003542(ch, 0)` runs the per-subsystem pre-step (one of `sub_2A00A0F4`/`…A1EC`/`…A20C`/`…A13E`/`…A33C` for channels 1/4/5/6/9).
3. Chooses how to unlock:
   - if the state (`+0x2C`) **is 3** (running): `tzbsp_pil_unlock_xpu` (`sub_2A000B12`, **no scrub**) when the runtime check `sub_2A003344` is true, otherwise `tzbsp_pil_unlock_xpu_zero` (`sub_2A000B46`, **scrub**);
   - if the state **is not 3**: `tzbsp_pil_unlock_xpu` (no scrub).
4. `sub_2A0009BC` clears the `0x34`-byte slot and sets the state back to 1.

Both unlock variants call `sub_2A003754(ch, zero)` with `zero = 0` (plain) or `1` (zeroing). For each run of the subsystem's memory, when `zero != 0` it does:

```c
_rt_memclr_A(run_start, run_end - run_start);   // wipe the region
tzbsp_dcache_flush_region(run_start, run_end - run_start);
```

and then drops the XPU protection (`sub_2A00251C`, `tzbsp_blist_disable_s_area`).

The branch selector `sub_2A003344` is `MEMORY[0x2A03C6F8] != 0 || (sub_2A0032FC(1) | dword_2A029158) == 0`, where `dword_2A029158` is bit 5 of the hardware register `0x1BA00224` (a security/fuse status) — i.e. the no-scrub path depends on device fuses, not on anything the caller controls. On a retail/engineering Lumia 520 the selector is **false**, so unlocking a running subsystem (state 3) always takes the **zeroing** path.

> [!NOTE]
> Consequence for reverse engineering: with the **stock** `TZ`, there is **no HLOS/SMC path that exposes a decrypted subsystem image** (modem, ADSP, WCNSS) to the apps processor. Every unlock of a running secure region zeroes it first, so [qccdi8930.sys](../drivers/qccdi8930.md#dump-segments)'s crash dump of `AMSS`/`ADSP`/`WCN`, an image unload followed by a read, and an SBL3 RAM dump of the carve-out all return zeros (verified on the WCNSS region `0x8F000000`–`0x8F700000`, 2026-12-20).
>
> But the scrub is only `TZ` code, and `TZ` is **not authenticated on a wpi-unlocked phone** (SBL1's `HACK` clears `GlobalIsSecurityEnabled` and the flashed [SBL2](./sbl2.md#image-authentication) does not check it). So a **one-byte patch to the `TZ` partition** turns `tzbsp_pil_unlock_xpu_zero`'s scrub argument from `1` to `0` (`0x2A000B5C` `MOVS R1,#1` → `MOVS R1,#0`; `TZ.img` file offset `0xB84`, `0x01` → `0x00`), after which an unload leaves the decrypted image in place: this was used to read back the decrypted WCNSS/RIVA firmware (≈2.0 MiB of code and strings instead of zeros, 2026-12-20). See [Dump the decrypted WCNSS firmware](../wcnss_firmware_dump/README.md). Without patching `TZ`, the alternatives are offline decryption of the `.mbn` using the keys in the [SSD keystore](#ssd-secure-software-download), or JTAG access to the running subsystem.

### QFPROM fuses and anti-rollback

`tzbsp_qfprom_*` read and write the one-time-programmable QFPROM rows (`QFPROM Version 00.01.00`). `tzbsp_qfprom_rollback_write_row` (command `0x2006`) is the fuse writer that [SBL3](./sbl3.md#anti-rollback) calls to blow an anti-rollback version fuse when it loads a newer image. The secure-boot / image authentication fuses (`SW_ID`, `HW_ID`, `OEM_ID`, `DEBUG`, `SHA256` strings) are read from here.

### SSD (Secure Software Download)

`tzbsp_ssd_*` decrypt signed/encrypted images using the metadata XML embedded in the image (`<SSD_METADATA>`, `<IMG_ENC_ALGO>AES-128-ENCRYPT`, `<IEK_ENC_ALGO>RSA-2048`, `<MD_SIG_ALGO>`/`SHA-256`…). The keys are driven through the hardware crypto engine (CE) channels `CHAN_CE1_IN_TZ`, `CHAN_CE2_OUT_TZ`, etc.

#### Content of the `SSD` partition: the SSD keystore

The [`SSD` partition](../windows_partitions/README.md) is 16 KiB (sectors `0x7000`–`0x701F`). It holds the **SSD keystore**: the RSA keys TrustZone uses to check and decrypt SSD images. [SBL3](./sbl3.md) (`boot_load_ssd_partition`) copies its first `0x2000` bytes to `0x8F702000`, and TrustZone reads the keystore from that copy.

In an `SSD.img` extracted from an FFU, the partition is **all zeros**. On a real phone it isn't empty, because the keystore is encrypted on the device with a key that belongs to that phone (see [Encryption](#encryption)).

##### Layout

The layout is fixed by two tables in TZ: start sector `dword_2A029CCC` = `{0, 1, 4, 5, 6}` and sector count `dword_2A029CE0` = `{1, 3, 1, 1, 1}`. That makes 5 slots of 512-byte sectors. `sub_2A012B82` registers a keystore buffer, and refuses it if it is shorter than `0xE00` bytes (7 sectors). `sub_2A012C4C` reads a slot and `sub_2A012C08` writes one.

| Slot | Offset | Sectors | Content |
|---:|---|---:|---|
| 0 | `0x000` | 1 | Header: 16-bit **pair count** `N` |
| 1 | `0x200` | 3 | Key of pair 1 |
| 2 | `0x800` | 1 | Key ID of pair 1 |
| 3 | `0xA00` | 1 | Key of pair 2 |
| 4 | `0xC00` | 1 | Key ID of pair 2 |

Slots 1 to 4 are records with the same layout:

| Offset | Size | Content |
|---|---|---|
| `0x00` | 2 | Plaintext length `L` (little-endian) |
| `0x02` | 16 | AES IV |
| `0x12` | `L + 16 − (L & 0xF)` | AES-128-CBC ciphertext of the plaintext with PKCS#7 padding. Always at least one padding byte, at most `0x4EE` bytes |

A retail Lumia 520 has `N = 2`, so all four records are used, and 1,701 bytes are non-zero:

| Slot | `L` | Stored size | Plaintext (from how TZ reads it) |
|---:|---|---|---|
| 1 | `0x4C2` (1218) | `0x4E0` | RSA-2048 private key, DER PKCS#8 |
| 2 | `0x20` (32) | `0x40` | Key ID of the private key |
| 3 | `0x126` (294) | `0x140` | RSA-2048 public key, DER `SubjectPublicKeyInfo` |
| 4 | `0x20` (32) | `0x40` | Key ID of the public key |

##### How the keys are used

The decrypted keystore is searched by key ID. TZ walks the ID slots (2, 4, …), compares the first 32 bytes of each with an ID from the image's metadata XML, and on a match reads the key from the slot just before. Both IDs are base64 in the XML and decode to 32 bytes:

| Function | ID compared with | Bytes taken from the key's plaintext | What it is |
|---|---|---|---|
| `sub_2A00842C` (from `sub_2A0085AA`) | `<IEK_ENC_PUB_KEY_ID>` (metadata context `+0x21`) | 256 bytes at offset 37 (or 38 if byte 37 is `00`) and 256 bytes at offset 303 (or 304) | Modulus `n` and private exponent `d` of a PKCS#8 RSA-2048 key. Used to RSA-decrypt `<IEK_CIPHER_VALUE>`, the image encryption key (IEK). `sub_2A00887E` then loads the IEK into the AES engine |
| `sub_2A00829C` (from `sub_2A0086FE`) | `<MD_SIG_OEM_PUB_KEY_ID>` (metadata context `+0x278`) | 256 bytes at offset 33 and 3 bytes at offset 291 | Modulus `n` and exponent `e` (`01 00 01`) of a 294-byte RSA-2048 `SubjectPublicKeyInfo`. Used to check `<MD_SIGNATURE>` |

These offsets only work for exactly those DER encodings, which also explains the lengths 1218 and 294 in the dump.

##### Encryption

Both directions call the same AES routine, `sub_2A0075DA(iv, in, len, out, direction)`. It sets up a CE cipher context with algorithm 0 (AES-128), mode 1 (CBC) and the 16-byte IV. It sets the **key parameter to `NULL`, which raises the context's "no software key" flag** (byte 139). So the keystore is never encrypted with a key stored in the image. The engine supplies the key, which is presumably the per-device key derived from the Secret Hardware Key (`TZ HW Crypto key derived from SHK`). The step inside the CE driver that picks that key hasn't been traced. Because of this hardware key, the encrypted keystore only works on the phone that wrote it, and an FFU can't ship one.

**Encrypting**: `tzbsp_ssd_encrypt_keystore` (command `0x1c02`, `sub_2A004772` → `sub_2A008B36`):

1. The normal world passes a pointer and a length (2 words). The buffer must start with the 8-byte magic `ssdksimg`, followed by the plaintext keystore in the layout above.
2. TZ registers the buffer just after the magic and reads `N` from slot 0.
3. For each slot 1 … `2N`, it reads `L`, rejects a padded length above `0x4EE`, and gets a fresh random IV from `tzbsp_prng_getdata`. It adds PKCS#7 padding, encrypts the record in place and writes it back.
4. It returns the buffer pointer advanced by 8 and the length reduced by 8. That is the encrypted keystore, ready for the normal world to write to the `SSD` partition.

Which normal-world component calls `0x1c02` and writes the partition (a provisioning tool, or the MainOS on first boot) hasn't been traced.

**Decrypting**: `sub_2A008A16` → `sub_2A008946`. This happens once, on the first SSD request:

- `tzbsp_ssd_decrypt_img_ns` / `sub_2A0045DC`, or `tzbsp_ssd_parse_md_xml` / `sub_2A00445C`, for a buffer that starts with `tzssdimg`.
- `sub_2A00483E` (the PIL path), for an ELF whose metadata segment starts with `<?xml`.

Each of these first protects `0x8F702000`–`0x8F704000` with the XPU (`tzbsp_exec_protect_memory2`). Then it registers that SBL3 copy as the keystore and decrypts records 1 … `2N` in place, with the IV at record `+0x02` and the ciphertext at `+0x12`. The one-shot flag `byte_2A02947C` is then cleared. From that point the plaintext keys exist only in memory that only TrustZone can reach.

### Secure channel and crypto

`tzbsp_secure_channel_*` set up an authenticated, replay-protected channel (the `tzbsp_secure_channel_init`, `tzbsp_secure_message`, `tzbsp_authenticate_decrypt_message` error strings around `0x2A00C9xx`–`0x2A00D0xx`). Keys are derived from the hardware (`TZ HW Crypto key derived from SHK` — the Secret Hardware Key), via `CeML*` cipher calls and a KDF (`tzbsp_prng_getdata_syscall` for the RNG).

### XPU / memory protection

`tzbsp_exec_protect_memory2` (command `0x3001`, `sub_2A001910`) programs the **XPU** (eXtended memory Protection Unit) so a region belongs to a subsystem and can't be touched by others. The XPU error handler (`xpu: >>> [%u] XPU error dump …`) decodes the fault: master id, VMID, physical address, bus flags. The protectable regions are named in the table at `0x2A028120` (`CFPB0`, `SDCC1`, `BAM_DMA`, `RPM_MSGRAM`, `APSS_L2_TCM`, `MMSS_IMEM`, `SYS_IMEM`, `LPASS`, …).

This SMC is **not** a way for the HLOS to open a subsystem's memory: both directions validate the region with `sub_2A001118` = `tzbsp_blist_is_ns_area`, so it only acts on **non-secure** areas (protect sets one aside, unprotect gives it back). It keeps its own table of at most 4 such regions (`dword_2A02CF90`), and its unprotect path `sub_2A009738` does **not** find a PIL/subsystem carve-out there (returns `-118`) — and, like the PIL unlock, it `_rt_memclr_A`s the region before releasing it. So there is no `0x3001` path to read a secure subsystem region such as the WCNSS image at `0x8F000000`; see [the PIL unlock](#unlocking-a-region-tzbsp_pil_unlock_area-smc-0x806).

### DCVS and CPU control

`tzbsp_dcvs_*` implement Dynamic Clock and Voltage Scaling for the Krait cores; `tzbsp_set_boot_addr` / `tzbsp_cpu_config` set the warm-boot vector and configuration used when the HLOS powers a secondary core up (the warm-boot branch of `start`). `tzbsp_set_l1_dump_buf` / `tzbsp_set_l2_dump_buf` give TrustZone the buffers where it dumps the caches on a crash — related to the [crash dump](./sbl3.md#download-mode) collected by SBL3.

## Interrupts

The secure monitor owns a set of interrupts, named in the strings at `0x2A002EE0`/`0x2A009FB0`: `SGI WDT Reset`, `SPI XPU`, `SPI TOP IMEM`, `PPI MMSS IMEM XPU`, `PPI GPT Secure`, `SPI WDog Bark`, `PPI WDT Secure`. Stray FIQs are logged (`isr: Stray FIQ: %u`).

## See also

- [Boot](./README.md) — the overall boot chain.
- [SBL2](./sbl2.md) — loads and runs TrustZone, then gets control back.
- [SBL3](./sbl3.md) — calls `tzbsp_milestone_set` (`0x403002`) and `tzbsp_qfprom_rollback_write_row` (`0x2006004`).
- [Physical Memory Mapping](../memory/README.md#internal-memories) — System IMEM, where TrustZone runs.
- [eMMC partitions](../windows_partitions/README.md) — the `TZ` partition.
