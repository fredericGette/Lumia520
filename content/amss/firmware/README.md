# AMSS firmware

The firmware image ("Q6FW") is the signal processing part of the modem of the MSM8930: demodulation, decoding, cell search and transmission for each radio technology. It runs on its own Hexagon (QDSP6) processor, Q6FW, with its own kernel. The protocol stacks are in the other image, on the other processor of the modem (Q6SW), see [Processors](../software/README.md#processors) and [AMSS software](../software/README.md).

It is `qcdsp1v18930.mbn` (2,839,752 bytes), loaded by [qcpil8930.sys](../../drivers/qcpil8930.md) at the request of [qcamss8930.sys](../../drivers/qcamss8930.md), before the software image, into the carve-out `0x8D400000–0x8DA00000` (see [Physical Memory Mapping](../../memory/README.md)).

The segments of `qcdsp1v18930.mbn` are encrypted, and TrustZone decrypts them in place at load. This page is about the decrypted image, read from the RAM of a running phone on 2026-12-28 with `wp81powertool --dump amss-fw`, after a dump of the software image. The method is the one of [Dump the decrypted WCNSS firmware](../../wcnss_firmware_dump/README.md), with the same `TZ` patch. Unloading the modem stops the calls and the mobile data until the next reboot, but not the Wi-Fi.

Dump: `amss-fw.bin`, 6 MiB (`0x600000` bytes, physical `0x8D400000`), wrapped as an ELF by [`amss_bin2elf.py`](../tools/amss_bin2elf.py), with the program headers of `qcdsp1v18930.mbn`:

```
python amss_bin2elf.py amss-fw.bin 8D400000 qcdsp1v18930.mbn AMSS-FW-decrypted.elf
```

The dump is not in this repository (Qualcomm proprietary code): make your own with the dump method. Don't load `amss-fw.bin` as a flat file: the [overlays](#overlays) would be at the wrong address.  
Disassembly: IDA, ELF Hexagon (QDSP6). IDA finds 4,834 functions.

Everything here comes from the program headers, the strings, the RAM content and a first look at the disassembly. A `?` marks a guess.

### Function names

The image has no symbols. It was compared with the same MSM8909 source tree as the [AMSS software](../software/README.md#function-names), but this tree has almost none of the sources of the firmware image, so only the kernel has real names:

| Functions | Name | Origin |
|-----------|------|--------|
| 107 | Real | Identical code in the QuRT library of the MSM8909 modem |
| 17 | Real | Referenced by this code |
| 2 | Real | `memset` (`0x8D300340`) and `strlen` (`0x8D5CB3B0`): identical code in the AMSS software |
| 1,621 | `<source file>_sub_xxxx` | Only the source file is known, from the [log messages](#log-messages) |
| About 3,090 | `sub_xxxx` | No name |

## Version

| | |
|-|-|
| Build | `MODEM_FW_MPSS_NI_2_0_2_4_2.20.02.171.03.02`, `Apr  8 2014` `14:38:24` |
| LTE part | `VU_MODEM_FW_LTE_MPSS_NI_2_0_2_4_2.01.01.103.01` |
| Operating system | BLAST, `BLAST Kernel ver.: 02.04.02.02.00`: an early version of QuRT, see [Kernel](../software/README.md#kernel) |

## Memory map

The entry point is `0x8D400000`. These segments run at the address where they are loaded (virtual = physical):

| Address | Size | Access | Content |
|---------|------|--------|---------|
| `0x8D400000–0x8D400A73` | 2.6 KB | R-X | [Start](#start) code (11 functions) |
| `0x8D4F8000–0x8D5F596F` | 1 MB | R-X | Main code (3,966 functions) |
| `0x8D5F6000–0x8D691E3B` | 624 KB | R-- | Constants, strings |
| `0x8D693000–0x8D88B9BF` | 2 MB | RW- | Data (only the first `0x4B6F4` bytes are in the `.mbn`), then BSS. Kernel log at `0x8D7A8908` |
| `0x8D88B9C0–0x8D89BFFF` | 66 KB | RW- | No segment: starts at the end of the BSS, heap ? |
| `0x8D900000–0x8D916FFF` | 92 KB | RW- | Data |
| `0x8D940000–0x8D9554FF` | 85 KB | RW- | Data |
| `0x8D956000–0x8D958393` | 9 KB | | Hash segment of the `.mbn`. Only zeros at run time |
| `0x8D980000–0x8D9B1FFF` | 200 KB | RW- | No segment. The software image maps `0x8D980000` (`0x80000` bytes): memory shared by the two images ? |

The rest of the carve-out contains only zeros, except the area `0x8D401000–0x8D4F64C7`, described below.

### Overlays

The other segments have a virtual address different from their physical address. They are loaded in the area `0x8D401000–0x8D4F64C7` of the SDRAM, but they are linked for `0x8D2F0000–0x8D3F64C7`.  
Most of them are overlays: the code and the data used during the traffic of one radio technology. The firmware copies them to its [fast internal memories](#tcm-and-itcm) only when they are needed (`fw_mem_overlay.cc`, `fw_mem_tcm.cc`):

```
Loading overlay @0x%08x: va_load=0x%08x, pa_run=0x%08x, size=%d
Enabled overlay @0x%08x: virt=0x%08x, phys=0x%08x, size=%d
```

Each overlay has a descriptor in the data segment, that starts with 6 DWORDs: name, virtual start, virtual end, physical address in SDRAM, physical address where it runs, and a state or a counter (?).

| Overlay | Descriptor | Virtual address | In SDRAM | Runs at | Last DWORD |
|---------|------------|-----------------|----------|---------|------------|
| `itcm_wfw_traffic_overlay` (WCDMA) | `0x8D693600` | `0x8D314000–0x8D315000` | `0x8D418000` | `0x08203000` | 3 |
| `tcm_wfw_traffic_overlay` (WCDMA) | `0x8D693680` | `0x8D324000–0x8D367000` | `0x8D424000` | `0x08014000` | 2 |
| `tcm_gfw_traffic_overlay` (GSM) | `0x8D6AC3A0` | `0x8D374000` (empty) | `0x8D474000` | `0x08014000` | 2 |
| `itcm_cdma1x_traffic_overlay` (CDMA 1x) | `0x8D693A00` | `0x8D316000–0x8D317000` | `0x8D41A000` | `0x08203000` | 0 |
| `tcm_cdma1x_traffic_overlay` (CDMA 1x) | `0x8D693980` | `0x8D394000–0x8D3A0000` | `0x8D494000` | `0x08014000` | 0 |
| `tcm_mcdo_traffic_overlay` (EV-DO) | `0x8D693CD8` | `0x8D3B0000–0x8D3D2000` | `0x8D4B0000` | `0x08020000` | 0 |
| `tcm_lte_traffic_overlay` (LTE) | `0x8D6B6698` | `0x8D3E0000–0x8D3F7000` | `0x8D4E0000` | `0x08020000` | 0 |

Several overlays run at the same physical address, so they can't be loaded at the same time. In this dump, the last DWORD is not 0 only for GSM and WCDMA, the two technologies of the Lumia 520.

Three other segments are in the same area, and no descriptor was found for them. They contain the time critical part of the kernel, and very likely fill the reserved parts of the [ITCM and of the TCM](#tcm-and-itcm):

| Virtual address | In SDRAM | Size | Access | Content |
|-----------------|----------|------|--------|---------|
| `0x8D2F0000` | `0x8D401000` | `0x2CAC` | R-X | 102 functions, called from everywhere. Scheduler and exceptions of the kernel: `QURTK_schedule_new` (`0x8D2F0E60`), `QURTK_continuation_event` (`0x8D2F0440`), `QURTK_invalid_tlbmiss` (`0x8D2F0160`)… |
| `0x8D300000` | `0x8D403CC0` | `0x25DC` | R-X | 33 functions, called from everywhere, e.g. `memset` (`0x8D300340`) |
| `0x8D302800` | `0x8D4064C0` | `0x10B47` | RWX | 99 % of zeros in the dump. Variables of the kernel: `QURTK_int_max` (`0x8D303450`), `QURTK_trace_mask` (`0x8D303838`), `QURTK_trace_buffers` (`0x8D303F60`)… |

> [!NOTE]
> The dump only contains the SDRAM. For these segments, it has the copy used to fill the TCM, not the content of the TCM: the values of their variables are probably not the run-time ones.

### TCM and ITCM

The firmware uses two fast internal memories, 400 KB in total: the TCM (tightly coupled memory) and the ITCM (for the instructions ?). Their addresses and sizes are constants in the function that initialises them (`0x8D5291D0`, `fw_mem_tcm.cc`). The hardware is not measured, so the real memories could be larger.

| Memory | Physical address | Size | Reserved at start | Left for the overlays |
|--------|------------------|------|-------------------|-----------------------|
| TCM | `0x08000000–0x0805FFFF` | 384 KB (`0x60000`) | 80 KB (`0x14000`) | 304 KB, from `0x08014000` |
| ITCM | `0x08200000–0x08203FFF` | 16 KB (`0x4000`) | 12 KB (`0x3000`) | 4 KB, from `0x08203000` |

The reserved sizes are those of the three segments without descriptor, rounded up to 4 KB: `0x8D2F0000` for the ITCM, `0x8D300000` and `0x8D302800` for the TCM. The copy itself was not found in the code.

Space used by the overlays:

| Technology | TCM | ITCM |
|------------|-----|------|
| WCDMA | 268 KB (`0x43000`) | 4 KB |
| EV-DO | 136 KB (`0x22000`) | |
| LTE | 92 KB (`0x17000`) | |
| CDMA 1x | 48 KB (`0xC000`) | 4 KB |
| GSM | 0 (empty overlay) | |

WCDMA leaves only 36 KB of the TCM free.

## Start

The entry point `0x8D400000`:
1. Clears `SSR`, kills the data, instruction and L2 caches, and jumps to `0x8D400040`.
2. Computes the difference between the real address and `0x8D400000` (register `R25`), and adds it to every address used before the MMU is ready. The [ADSP](../../adsp_firmware/README.md#start) does the same.
3. Prepares the start of the heap (`0x8D88B9C0`, the end of the BSS) and initialises `SYSCFG`, the cycle counters and the hardware loop registers.

Then the BLAST kernel starts. Some of its variables: `QURT_error_info` (`0x8D7A8480`), `QURTK_mmap_table_ptr` (`0x8D6D15B4`), `QURTK_thread_id_table` (`0x8D802B20`), `pthread_id_table` (`0x8D803BA4`), `heap_Base` (`0x8D8029EC`), `heap_Limit` (`0x8D8029E8`). Its log is in RAM at `0x8D7A8908`:

```
BLAST kernel started
BLAST root task started
Started BLAST Timer Server
BLAST timer server started
BLAST Timer IST started
```

## Log messages

The code refers to 4,255 constant descriptors of log messages. They are different from those of the [AMSS software](../software/README.md#log-messages): 13 bytes, not aligned, and the text is always in the image.

| Offset | Size | Content |
|--------|------|---------|
| 0x0 | 4 | Address of the path of the source file |
| 0x4 | 4 | Address of the text |
| 0x8 | 2 | Line number |
| 0xA | 2 | ? |
| 0xC | 1 | Number of arguments ? (matches the text for 88 % of the messages) |

## Software components

From the source file names found in the strings (about 300 distinct names):

| Component | Folder | Examples |
|-----------|--------|----------|
| LTE | `modem/fw/lte` | `lte_main.c`, `lte_LL1_*.c`, `dlcch.c` |
| GSM / GPRS / EDGE | `modem/fw/geran` | `gfw_main.c`, `gfw_burst_scheduler.c`, `gfw_acq_task.c`, `gfw_edge_dec_task.c` |
| WCDMA / HSPA | `modem/fw/wcdma` | `wfw_main.c`, `wfw_chan_hw_*.c`, `wfw_tcm.c` |
| CDMA 1x / EV-DO | `modem/fw/c2k` | `cdma1x_*.cc`, `cfw_tcm_alloc.cc` |
| Radio hardware | `modem/fw/drivers` | `fw_rf.c`, `fw_rxlm.c`, `fw_txlm.c`, `fw_vpe.c`, `fw_xo_util.c` |
| Memory, RTOS | `modem/fw/library` | `fw_mem_overlay.cc`, `fw_mem_tcm.cc`, `fw_mem_heap.cc`, `fw_mem_tlb.cc`, `fw_rtos.c` |
| Services | `modem/fw/services` | `fw_app.cc`, `fw_crm.cc`, `fw_diag*.cc` |
| Messages | `modem/mcs/msgr` | `msgr.c`, `msgr_smd.c`, `msgri_*.c` |
| Inter-processor | `core/mproc` | `smd_*.c`, `smem.c`, `spinlock.c` |

The messages with the software image probably use the message router (`msgr`) over SMD (`msgr_smd.c`) (?).

The image contains LTE and CDMA code, but the Lumia 520 is a GSM / WCDMA phone.

## Not known

- The names of most of the functions.
- The rest of the overlay descriptors, and the exact meaning of their sixth DWORD.
- The content of the TCM and of the ITCM: they are not in the dump.
- The registers of the radio hardware.
- The content of `0x8D900000`, `0x8D940000` and `0x8D980000`.

## See also

- [AMSS software](../software/README.md): the other image of the modem.
- [qcamss8930.sys](../../drivers/qcamss8930.md): loads the two images and handles the modem crashes.
- [ADSP (LPASS) firmware](../../adsp_firmware/README.md), [WCNSS (RIVA) firmware](../../wcnss_firmware/README.md): the other subsystems.
