# Emergency programmer (QHSUSB_ARMPRG)

The *programmer* (also called the *flash loader* or, in [WPInternals](https://github.com/ReneLergner/WPinternals), the *Lumia V1 programmer*) is a small signed Qualcomm image that a host pushes to the phone when it is in **Emergency Download mode (EDL)**, see [Boot](./README.md#notes). Once running, it exposes a USB interface that lets the host write raw data into the eMMC without any integrity check — which is what makes the [bootloader unlock](../unlock_bootloader/Readme.md) possible.

The image documented here is `FAST8930_FAME_ROW.elf` (the `FAST8930_FAME_ROW.hex` / `.bin` used by [wpi](https://github.com/fredericGette/wpi), rebased for analysis). `FAST8930` is the Qualcomm platform name of the MSM8930 family (the Lumia 520 uses the MSM8227), `FAME` the Nokia product line and `ROW` = *Rest Of World*.

The names of the commands and of the partition types come from the sources of this programmer (`emmcbld`), which are still present in the Qualcomm boot sources of the later MSM8909. That version is more recent, so the behaviour described here was checked in the image.

## Role in the unlock flow

The programmer is step 2 of the procedure described in the [bootloader unlock](../unlock_bootloader/Readme.md) and [developer device](../developer_device/README.md) pages. The host ([wpi](https://github.com/fredericGette/wpi), based on WPInternals 2.9) drives it like this:

1. The phone is forced into EDL mode (by erasing the [GPT](../windows_partitions/README.md)). The **PBL** then enumerates as USB `VID_05C6&PID_9008` ("Qualcomm HS‑USB QDLoader") and speaks the Qualcomm **DMSS/DLOAD** protocol.
2. The host checks the link with a DLOAD *No‑op* (`0x06` → ACK `0x02`), then uploads the programmer to IMEM with DLOAD *write* commands (`0x0F`, destination `0x2A000000`) and starts it with DLOAD *Go* (`0x05`, address `0x2A000000`).
3. The programmer re‑initialises the USB controller and re‑enumerates, again as `VID_05C6&PID_9008` ("Lumia Emergency" device interface, GUID `{71DE994D‑8B7C‑43DB‑A27E‑2AE7CD579A0C}`). From here it speaks the **"QCOM fast download" / Ehost streaming protocol** described [below](#command-set).
4. The host flashes the modified bootloader partitions (`HACK`, `SBL2`, engineering `SBL3`, `UEFI`, …) and reboots.

Before uploading, the host verifies that the **Root Key Hash (RKH)** of the programmer's certificate chain matches the one of the `SBL1` partition of the phone's FFU, so that an incompatible loader is never pushed.

## Image layout

The image is loaded at `0x2A000000`, inside the **System IMEM** (`0x2A000000`–`0x2A040000`, 256 KB), the same memory the `SBL1` and TrustZone use — the SDRAM is not initialised at this stage. See [Physical Memory Mapping](../memory/README.md#internal-memories).

| Segment | Range | Content |
|---------|-------|---------|
| `.header` | `0x2A000000`–`0x2A000050` | 80‑byte Qualcomm boot image header ("Long Header") |
| `.text` | `0x2A000050`–`0x2A011C94` | Code and read‑only data (`0x11C44` bytes) |
| `.bss` | `0x2A011C94`–`0x2A02C560` | Zero‑initialised data / buffers |

The whole image fits in the first `0x2C560` bytes (~181 KB) of IMEM.

### Boot image header (`0x2A000000`)

The 80‑byte header is the standard MSM8x30 bootloader header, parsed by `Qualcomm.parseSBL1orProgrammer()` in [wpi](https://github.com/fredericGette/wpi):

| Offset | Value | Meaning |
|-------:|-------|---------|
| 0x00 | `0x844BDCD1` | Code word |
| 0x04 | `0x73D71034` | Magic |
| 0x08 | `0x0000000D` | Image type = **13 (EhostDL** — Emergency Host Download) |
| 0x14 | `0x00000050` | Image source offset in the file |
| 0x18 | `0x2A000050` | Image destination / load address |
| 0x1C | `0x00013544` | Image size (code + signature + certificates) |
| 0x20 | `0x00011C44` | Code size |
| 0x24 | `0x2A011C94` | Signature pointer |
| 0x28 | `0x00000100` | Signature size (256 bytes, RSA‑2048) |
| 0x2C | `0x2A011D94` | Certificate chain pointer |
| 0x30 | `0x00001800` | Certificate chain size |

The entry point recorded in the ELF is `0x2A000050`; its first instruction (`B 0x2A00FDC0`) jumps to the C runtime start‑up (`start`). The host issues *Go* to the load base `0x2A000000`.

### Certificate chain

Two X.509 certificates (`sha1WithRSAEncryption`, RSA‑2048) follow the code, forming a Nokia bootloader attestation chain:

- **Leaf** — subject `CN=Bootloader attestation for user …`, carrying the signed attributes `SW_ID=…0003`, `HW_ID=007D00E1…`, `SW_SIZE=00011C94`, `MODEL_ID`, `OEM_ID`, `DEBUG`, `SHA256`.
- **Root** — `CN=Nokia Windows Bootloader Trustroot CA 000004CF KCI, O=Nokia`. The SHA‑256 of this last certificate is the **RKH** checked by the host.

## Start‑up

`start` (`0x2A00FDC0`, the C runtime entry):

1. Zeroes the `.bss` (`0x2A011C94`–`0x2A02C560`) and copies the `.data` image.
2. Runs the clock bring‑up chain (`0x2A002E68` → `sub_2A002A54`): busy‑wait calibration at 19.2 MHz (CXO), enables **PLL8**, and raises the Krait/bus clocks through the **GCC** (`0x00900000`, see [memory map](../memory/README.md#0x00100000--0x01000000)).
3. Enters `main` (`0x2A000428`), which:
   - programs a PMIC register over the **SSBI** bus (`HAL_sbi_*`, PM8038 at `0x00500000`);
   - initialises and connects the USB device controller (`sub_2A0007B8`), waiting for the host;
   - sets up the HDLC framer (`sub_2A000924`) and registers four protocol‑handler slots;
   - calls the service loop `sub_2A001AAC`.

The service loop pets a watchdog (`sub_2A00087C`, writing `0x1A400030`), polls USB, and dispatches received frames (`sub_2A001964`). A 10 ms heartbeat (`sub_2A000898`, `sub_2A01024C`/`sub_2A010184` software floating‑point for the timer maths) keeps the controller alive.

## USB interface

The programmer carries a complete Qualcomm **qhsusb** (ChipIdea) device‑controller stack (`qhsusb_dci_*`, `qhsusb_dcd_*`) driving the USB HS1 core (`0x12500000`, see [memory map](../memory/README.md#0x12000000--0x13000000)).

Descriptors (`0x2A011A50` area):

| | |
|---|---|
| Device | `idVendor 0x05C6`, `idProduct 0x9008`, `bcdUSB 0x0200` |
| Manufacturer string | `Qualcomm CDMA Technologies MSM` |
| Serial string | `1234567890ABCDEF` |
| Interface | 1 interface, class/subclass/protocol `0xFF`/`0xFF`/`0xFF` (vendor‑specific) |
| Endpoints | bulk IN `0x81`, bulk OUT `0x01`, `wMaxPacketSize 0x40` |

### Framing

All traffic is **HDLC‑framed**: `0x7E` start/stop flag, `0x7D` escape (the following byte XOR `0x20`), and a 16‑bit **CRC‑CCITT** FCS (polynomial `0x1021`, reflected `0x8408`, init `0xFFFF`, final XOR `0xFFFF`) appended before the trailing flag. TX escaping is done in `sub_2A0009D8`, the CRC in `sub_2A000124`/`sub_2A000328`. (The image also embeds CRC‑16, CRC‑30 and CRC‑32 routines.)

> [!NOTE]
> The host sends some commands **unframed** (plain bytes) while the programmer always answers **HDLC‑framed** — see the comments in `Program.cs` of [wpi](https://github.com/fredericGette/wpi).

## Command set

Each inbound frame starts with a 1‑byte command code. The dispatcher (`sub_2A001964`) indexes the handler table at `0x2A01196C` with `code − 1` for codes `0x01`–`0x23`; any other code, or an unimplemented one, returns an **illegal‑command** response (`0x0D`, error code 5, `"Invalid Command"`).

Besides command responses, the programmer emits two auxiliary frame types:

- `0x0D` — **error / illegal response**: a 4‑byte error code followed by an ASCII message (`sub_2A000CC4`).
- `0x0E` — **log** message, a bare ASCII string (`sub_2A000B5C`).

| Code | Handler | Response | Meaning / behaviour |
|-----:|---------|:--------:|---------------------|
| `0x01` | `sub_2A000D50` | `0x02` | **HELLO_REQ**. Checks the magic `QCOM fast download protocol host` and protocol version ≥ 2, then replies `QCOM fast download protocol target`, the flash‑device name (`eMMC`) and the write‑window parameters ([below](#flash-parameters)). |
| `0x03` | `sub_2A000FCC` | `0x0D` | READ_REQ — `"Feature not compiled in"` (reads are not supported). |
| `0x05` | `sub_2A001378` | `0x0D` | SIMPLE_WRITE_REQ — `"Simple write not allowed"`. |
| `0x07` | `sub_2A001394` | `0x08` | **STREAM_WRITE_REQ**. Writes a block to the eMMC at a byte offset (little‑endian, 4 bytes) + data. The response echoes the offset. This is the command used to flash every partition. |
| `0x09` | `sub_2A001568` | `0x0A` | **SYNC_REQ**. No‑op / echo: returns the payload unchanged. |
| `0x0B` | `sub_2A00130C` | `0x0C` | **RESET_REQ**. Only when no partition is open, otherwise `"Cannot reset before close"` (error 15). Flushes, then forces a reset (`sub_2A000860`, `0x1A400030`). |
| `0x11` | `sub_2A0015B8` | `0x12` | POWER_OFF — `"Power off not supported"` (error 21). |
| `0x13` | `sub_2A0015EC` | `0x14` | **OPEN_REQ** (single mode). `"Already opened…"` / `"Open failed"` on error. |
| `0x15` | `sub_2A00166C` | `0x16` | **CLOSE_REQ**. Flushes the last partial write. `"Cannot close when not previously opened"` / `"Close failed"`. |
| `0x17` | `sub_2A0016D8` | `0x18` | **SECURITY_REQ**. Sets the security mode. |
| `0x19` | `sub_2A001728` | `0x1A` | **PARTITION_TABLE_REQ**. In the sources: an override byte, then a partition table of 512 bytes at most. Here it's a stub: the request is ignored and the answer is always `{0x1A, 0x01}` (status 1 = the table differs, 0 would be accepted). |
| `0x1B` | `sub_2A001760` | `0x1C` | **OPEN_MULTI_REQ**. Opens a numbered area by partition‑type byte ([below](#partition-selection)). Needs a security mode (`0x17`) first, otherwise error 15. It also checks that a partition table was received, but this flag is already set in the image (`0x2A011948`), so `0x19` isn't needed. |
| `0x1D` | `sub_2A0014E8` | `0x0D` | ERASE_REQ — `"Erase not supported"` (error 1). |
| `0x23` | `sub_2A000FE8` | `0x24` | **GPP / partition‑info** command ([below](#gpp-info-command-0x23)). |

All other codes (`0x02`, `0x04`, `0x06`, `0x08`, `0x0A`, `0x0C`–`0x10`, `0x12`, `0x14`, `0x16`, `0x18`, `0x1A`, `0x1C`, `0x1E`–`0x22`) map to the illegal‑command handler.

> [!NOTE]
> The DLOAD write (`0x0F`) and Go (`0x05`) commands used to *upload* the programmer are implemented by the **PBL**, not by the programmer. Inside the programmer, `0x05` and `0x0F` are rejected.

### Flash parameters

The HELLO response advertises `eMMC` as the flash device plus a write window computed by `sub_2A005974` (≈ 128 blocks). It also copies a feature flag (bit `0x10` of the host's capability byte, stored at `off_2A000F64`).

### Partition selection

`OPEN_MULTI_REQ` carries a **partition type** byte that `sub_2A005A38` maps to an internal eMMC handle opened through the SDCC driver:

| Type byte | eMMC area |
|----------:|-----------|
| `0x21` (33, EMMCUSER) / `0x05` | User area, byte/LBA addressed (what [wpi](https://github.com/fredericGette/wpi) uses) |
| `0x22` / `0x04` / `0x10` | Boot partition 1 |
| `0x23` | Boot partition 2 |
| `0x25`, `0x26`, `0x27`, `0x28` | GPP1, GPP2, GPP3, GPP4 |
| `0x11` | User area, from the start of the first FAT partition found in the MBR (`sub_2A005800`, MBR types `0x0B`, then `0x0C`, then `0x0E`). Error 7 if there is none |
| `0x02`, `0x03`, `0x06`, `0x09`–`0x0F`, `0x12`, `0x13` | None: accepted, but the writes do nothing and **still report a success** |

The other types return error 7, including `0x24` (RPMB in the sources). The last group is made of the image types of the older NAND phones (modem, applications, DSP…).

### GPP / info command (`0x23`)

`sub_2A000FE8` validates a fixed 38‑byte frame, a magic word `0xDEAD` and a CRC‑16 over `0x118` bytes, then runs a sub‑command (byte at offset 7):

- **1** — *create the GPP partitions* (4 sizes), not compiled in this image: `"Feature not compiled in"`.
- **2** — *set active boot partition* (`sub_2A005E2C`, MMC `SWITCH` of the boot‑partition‑enable field). `"Set active boot partition successfully"` / `… failed`.
- **3** — *zero‑out* a sector range (start + count), 15 360 bytes at a time (`sub_2A005EBC`). Logs `"zeroout start … len …"`, `"Zeroed out successfully"` / `"Zeroing out failed"`.

The response (`0x24`) carries a 64‑byte device‑info block (`sub_2A005FF0`).

## Input validation and buffer handling

The command handlers do very little length validation — consistent with the loader's permissive, non‑secure design. There is exactly **one global inbound guard**, and the data path is safe only because its buffers are sized to that guard; the per‑command handlers themselves trust the frame length.

- **Global frame cap.** When a de‑framed frame is queued (`sub_2A000990`), any frame whose 16‑bit length field exceeds `dword_2A000E9C` = **`0x3C07`** (15 367 bytes) is dropped (its length is zeroed and it is never dispatched). In practice a frame is also a single USB bulk‑OUT transfer, and the HDLC function‑driver RX buffers are 4096 bytes (`sub_2A003270`), so the real ceiling is ~4 KB.
- **No per‑command length checks.** Handlers read the length at `frame+4` and copy accordingly without re‑checking it against their destination. `sub_2A0008E8` (the internal `memcpy`) has no bounds check. Examples: `HELLO` (`0x01`) only enforces a *minimum* (`len ≥ 0x24`); `STREAM_WRITE` (`0x07`) copies `len − 5` bytes into a scratch buffer (`0x2A01D4F0`, `0x3C04` bytes) that is merely *sized* to the frame cap rather than checked (it does range‑check the eMMC target offset and require even alignment); `GPP/info` (`0x23`) is the exception, requiring an exact 38‑byte frame plus magic and CRC.
- **Reply buffer and the one defensive check.** Responses are built in a **2048‑byte** buffer (`off_2A000EA4` = `0x2A0210F4`, exactly `0x800` before the next buffer at `0x2A0218F4`). The `HELLO` handler is the only one that guards it: `if (reply_len > 0x800)` it logs `"Internal error - reply_buffer overrun"` and **hangs forever** (`while(1)`).
- **Latent reply‑buffer overflow.** The echo handler `0x09` (`sub_2A001568`) copies `len − 1` request bytes into that same 2048‑byte buffer with no check:

  ```c
  v2 = (uint16)(frame[4] - 1);                  // up to the frame cap
  sub_2A0008E8(off_2A000EA4 + 1, frame + 7, v2); // memcpy, unchecked
  ```

  A frame larger than ~2049 bytes therefore overruns the reply buffer into the adjacent 2 KB scratch buffer at `0x2A0218F4`. That buffer belongs to an optional frame‑filter mechanism in the dispatcher (`sub_2A001964`): before the normal command table, each frame is offered to up to four callbacks (table at `0x2A015CA4`) that may answer it using this buffer, whose reply is then copied down into the reply buffer. In the sources, these are extension hooks, to add commands to the programmer without changing its USB code. In this image the four slots are all `NULL` (zeroed by `main` and never registered), so the filters never run and the buffer is idle — which is why the overflow lands there harmlessly in practice. The other small responders that build into the reply buffer share the lack of a check; only `HELLO` validates it.

## eMMC write path and bounds check

Writes reach the eMMC through a full **SDCC** (SD/eMMC controller) driver (`sdcc_*`, controller `0x12400000`, see [memory map](../memory/README.md#0x12000000--0x13000000)): `sdcc_init`, CID/CSD/EXT_CSD decode, `sdcc_mmc_switch`, physical‑partition access (user, boot1/2, RPMB, GPP1‑4), `sdcc_handle_read/write`.

`STREAM_WRITE_REQ` (`sub_2A001394` → `sub_2A005BD0` → `sdcc_handle_write`) enforces two guards that shape the whole unlock procedure:

- A target **below `0x4400`** (the [MBR + GPT](../windows_partitions/README.md) area) requires the partition table to have been read first; the handler reads the sector before writing.
- The end offset must stay below an upper limit `dword_2A00153C` ≈ **`0x1E7FE00`** (= sector `0xF3FF`) **and** below `0x1000000`.

This is why the host can only flash the bootloader partitions, which all live below sector `0xF400` (`SBL1`…`WINSECAPP`), and why it has to swap any partition with its `BACKUP_*` copy when the backup sits lower. It is also the origin of the two off‑by‑one work‑arounds in [wpi](https://github.com/fredericGette/wpi) (the GPT flashed as `0x41FF` instead of `0x4200`, and the `WINSECAPP` length capped at `0x1E7FE00`).

### No access to the microSD card

The programmer can only write to the eMMC, although its SDCC driver is generic: it knows four slots, and contains SD card code (`sdcc_find_sd_device`, …).

| Slot | Controller | Device | Slot table (`0x2A011C80`) |
|-----:|------------|--------|--------------------------:|
| 0 | SDCC1 `0x12400000` | eMMC | `0x21` |
| 1 | SDCC2 `0x12140000` | — | 0 |
| 2 | SDCC3 `0x12180000` | microSD card | 0 |
| 3 | SDCC4 `0x121C0000` | — | 0 |

- **The slot is hardcoded.** The only calls to `sdcc_handle_open` (`0x2A0061D8`) are the seven of `flash_open_all_partitions` (`0x2A0060BC`), all with slot 0.
- **The host can't select another slot.** The type byte of `OPEN_MULTI_REQ` only selects a physical partition *inside* the eMMC ([above](#partition-selection)), and `STREAM_WRITE_REQ` only carries an offset.
- **The microSD slot is disabled in the slot table**, so `sdcc_bsp_gpio_control` (`0x2A00A348`) would return before configuring its pads.

Patching the slot number and the table would invalidate the signature of the image. [SBL1](./sbl1.md#booting-from-a-microsd-card) has the same slot table.

## Error and log strings

The programmer reports failures as ASCII messages in `0x0D`/`0x0E` frames. The main ones:

`Invalid Command` · `Invalid magic number` · `Invalid protocol version` · `Parameter Request Packet Length Error` · `Unrecognized flash device` · `Internal error - reply_buffer overrun` · `Feature not compiled in` · `Invalid packet length` · `GPP/Info command failed. Invalid Magic Number` · `GPP/Info command failed. Invalid CRC` · `Set active boot partition failed/successfully` · `Partition info failed` · `Zeroed out successfully` / `Zeroing out failed` · `Cannot reset before close` · `Simple write not allowed` · `Write unsuccessful` · `Erase not supported` · `Power off not supported` · `Already opened in different mode` · `Open failed` · `Cannot close when not previously opened` · `Close failed` · `Set security mode failed.` · `No security mode received before open multi` · `No partition table received before open multi` · `Open multi failed, unknown error`

plus the full set of `SDCC_ERR_*` strings from the eMMC driver.

## See also

- [Boot](./README.md) — the overall boot chain and EDL mode.
- [Physical Memory Mapping](../memory/README.md) — IMEM, GCC, SDCC and USB register regions.
- [eMMC partitions](../windows_partitions/README.md) — the partitions the programmer writes.
- [wpi](https://github.com/fredericGette/wpi) / [WPInternals](https://github.com/ReneLergner/WPinternals) — the hosts that upload and drive this programmer.
