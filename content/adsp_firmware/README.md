# ADSP (LPASS) firmware

The ADSP is the audio DSP of the MSM8930: a Hexagon core (QDSP6) in the LPASS (Low Power Audio SubSystem). It decodes and encodes the audio streams, applies the audio effects, processes the voice calls and drives the audio ports (codec, HDMI, Bluetooth, FM). Its firmware is `qcadsp8930.mbn` (6,091,904 bytes), loaded by [qcpil8930.sys](../drivers/qcpil8930.md) at the request of [qcadsp8930.sys](../drivers/qcadsp8930.md) into the carve-out at `0x8DA00000` (see [Physical Memory Mapping](../memory/README.md)).

This page is about the decrypted image, read from the RAM of a running phone on 2026-12-23 with `wp81powertool --dump adsp`. The method is the one of [Dump the decrypted WCNSS firmware](../wcnss_firmware_dump/README.md), with the same `TZ` patch. Unloading the ADSP stops the audio until the next reboot, but not the Wi-Fi.

Dump: `adsp-lpass.bin`, 24 MiB (`0x1800000` bytes, physical `0x8DA00000`), wrapped as an ELF by [`adsp_bin2elf.py`](tools/adsp_bin2elf.py) (`adsp_bin2elf.py adsp-lpass.bin qcadsp8930.mbn out.elf`), with the program headers of `qcadsp8930.mbn`. It is not in this repository (Qualcomm proprietary code): make your own with the dump method.  
Disassembly: IDA, ELF Hexagon. Addresses below are virtual addresses, see [Memory map](#memory-map).

Everything here comes from reading the disassembly, the strings and the RAM content. Nothing was tested by sending commands to the ADSP. A `?` marks a guess.

### Function names

The image has no symbols. IDA finds 13,322 functions:

| Functions | Name | Origin |
|-----------|------|--------|
| 10,879 | `sub_xxxx` | No name |
| 2,027 | `<source file or codec>_sub_xxxx` | Only the source file or the codec is known, from the log messages used by the function or from data tables shared with ADSP modules of the SDM660 |
| 416 | Other | Mostly guessed from the log messages, or found with the SDM660 tables |

The names guessed from log messages can be wrong: `afe_nokia_aep_set_param_cmd` and `vmx_set_param_cmd` are also the functions that create the AFE service and the voice matrix.  
The log messages are the best guide in this image. Each one has a constant descriptor `{ line (16 bits), subsystem id (16 bits), mask, format, source file }`.

## Version

| | |
|-|-|
| Qualcomm build | `Q6_BUILD_TS_Fri_May_24_01:06:37_PDT_2013_M8930BAAAANAZL120287` |
| Final build | `ENGG time:Q6_BUILD_TS_Fri_Sep__6_10:24:42_FLEDT_2013_0x70FFFFFF`: this is the "DSP Image Creation Date" of the boot log. The firmware contains Nokia code, so this is probably a rebuild by Nokia (?) |
| Operating system | QuRT, `QURT Kernel ver.: 01.02.00.02.06` |
| Audio framework | Qualcomm "Elite" (`EliteMain.cpp`, `qurt_elite_*.cpp`) |

## Memory map

The virtual address `0xC0000000` is the physical address `0x8DA00000`: physical = virtual − `0x32600000`.

| Virtual address | Physical address | Size | Content |
|-----------------|------------------|------|---------|
| `0xC0000000–0xC044EFFF` | `0x8DA00000` | 4.3 MB | Code (`.mbn` segment, RWX). QuRT kernel in the first 128 KB, kernel heap at `0xC0020000` (`0x80000` bytes), the rest of the firmware from `0xC0100000` |
| `0xC044F000–0xC058AFFF` | `0x8DE4F000` | 1.2 MB | Constants (`.mbn` segment, read only): strings, codec tables |
| `0xC058C000–0xC05C8FFF` | `0x8DF8C000` | 244 KB | Initialised data (`.mbn` segment) |
| `0xC0600000–0xC079CFFF` | `0x8E000000` | 1.6 MB | Data and BSS (`.mbn` segment). `0xC0600000` is also the base of the small data (register `GP`) |
| `0xC079D000–0xC11FFFFF` | `0x8E19D000` | 10.4 MB | Heap (starts at `0xC079C380`), stacks. Mostly zeros in the dump, which was taken without audio activity |

`qcadsp8930.mbn` has one more segment, 64 KB at `0x28400000` (the LPM, see [Registers and internal memories](#registers-and-internal-memories)). It is outside of the carve-out, so it is not in this dump.

The ADSP uses only `0x1200000` bytes (18 MB, up to `0x8EC00000`): this is the size of its `DEFAULT_PHYSPOOL` in the [boot log](#boot-log), and the end address of the crash dump table of [qccdi8930.sys](../drivers/qccdi8930.md#example-of-memory-regions). The last 6 MB of the 24 MB given by the ACPI `CONF` method of `\_SB.ADSP` contained Windows data in the dump.

### Registers and internal memories

QuRT maps these physical ranges at the same virtual address (from the [boot log](#boot-log)). The use comes from the code that accesses them.

| Address | Size | Use |
|---------|------|-----|
| `0x00108000` | `0x6000` | RPM message RAM |
| `0x00200000`, `0x00700000`, `0x00802000` | `0x1000` each | MPM (`MPM_*`), QFPROM raw fuses (`QFPROM_RAW_*`), TLMM (with `HW_REVISION_NUMBER` at `0x00802054`) |
| `0x00903000` | `0x1000` | Clock controller (`MARM_CLK_BRANCH_ENA_VOTE`…), TSENS registers |
| `0x01200000` | `0x1000` | Hardware mutexes (`0x01200604`) |
| `0x031A0000` | `0x1000` | FM audio of the WCNSS (pool `riva_fm_reg_pool`) |
| `0x03200000` | `0x1000` | WCNSS control, `0x03200A08` used by `AFERivaIpc.cpp` |
| `0x03280000` | `0x8000` | WCNSS ? |
| `0x04A00000` | `0x1000` | HDMI audio (`AFEDalDeviceDriver.cpp`) |
| `0x12800000` | `0x1000` | ? |
| `0x28000000` | `0x1000` | LPASS clock control |
| `0x28008000` | `0x1000` | LPASS control and status (`LPASS_CSR_GP_CTL`, `AHBI_CFG`, `DML_CTL`…) |
| `0x28009000` | `0x1000` | Audio timer: AV timer (`0x28009000`), Bluetooth / FM audio synchronisation (`0x28009400`) |
| `0x28080000` | `0x8000` | SLIMbus controller and its BAM (`0x28084000`) |
| `0x28100000` | `0x10000` | Audio interface (I²S / PCM ports and their DMA) |
| `0x28400000` | `0x10000` | LPM (low power memory, internal RAM): `0x28408000` (`0x3000` bytes) for the AFE DMA buffers, `0x2840B000` (`0x5000` bytes) for the "LPM" heap |
| `0x28800000` | `0x1000` | QDSP6SS (control of the DSP core). `0x28800010` is the `STOP` register written by [qcadsp8930.sys](../drivers/qcadsp8930.md) |
| `0x28880000` | `0x4000` | Watchdog (`0x28882000–0x28882024`) |
| `0x28885000` | `0x1000` | IPC interrupts to the other processors (SMD, SMSM, WCNSS) |
| `0x28887000` | `0x1000` | Used for the CPU voltage low power mode (`LPASS_QDSP6SS_SLPC_CFG`, `LPASS_QDSP6SS_PD_HS_START`…) |
| `0x2888C000` | `0x4000` | TCXO counter (`LPASS_QDSP6SS_TCXO_COUNT_VAL`, `LPASS_QDSP6SS_TCXO_COUNTER_ENABLE`). Used for the voltage scaling (AVS) ? |
| `0x28890000` | `0x10000` | Interrupt configuration (pool `sirc_reg_pool`) |
| `0x288A0000` | `0x1000` | ? |
| `0x288B0000` | `0x1000` | SPM / SAW (power state machine) |
| `0x28C00000` | `0x20000` | TCM (tightly coupled memory). The pool is declared with 4 MB, only 128 KB are mapped |

The pools also declare the shared memory (`smem_pool`, `0x80000000`, 2 MB), used by SMD, SMSM and SMEM.

## Start

The entry point is `0xC0000000`:
1. Clears `SSR`, kills the data, instruction and L2 caches, and jumps to `0xC0000040`.
2. Computes the difference between the real address and `0xC0000000`, prepares the heap start (`0xC079C380`) and the MMU, then starts the QuRT kernel.
3. The kernel creates the root thread (`QuRT_root`, `sub_C01294A0`), which calls the main function `sub_C0124590`.

`sub_C0124590`:
1. Logs the build date.
2. Allocates and frees 11 blocks of `0x80000` bytes to check the heap ("Heap allocation is verified").
3. Starts the core services: SMD, DIAG (`diag_task`), `sys_m_task`, SPM, NPA (clock and power resources).
4. Initialises Elite (`sub_C0130DD0`): test and reset of the LPASS hardware (`LPASS_ssr.c`), Elite heaps, APR, AV timer.
5. Starts the power manager (MMPM), sleep and the watchdog.
6. Creates the audio services (`sub_C0130C50`), in this order: VPM, VSM, voice timer, 2 voice matrices (Rx and Tx), core, AFE, ADM, ASM, USM. Then starts them, and initialises CVD (`sub_C018DE90`: MVM, CVS, CVP).
7. Sends an APR packet with the opcode `0x113A2` (?) and waits until the core service receives `0x1127E`, which ends this thread.

### Boot log

QuRT keeps its log in RAM, at `0xC0001118`. Extract from the dump (the lists of pools and mappings are given in [Registers and internal memories](#registers-and-internal-memories)):

```
heap init: start c0020000 size 0x80000
space init ...
PT_ASID0 c001e000
Init memory pools...
[…]
14 name DEFAULT_PHYSPOOL pool c0005288
	0 start 8da00000 size 1200000
[…]
QURT kernel started
QURT root task started
HWIO_LPASS_QDSP6SS_TCXO_COUNT_VAL_ADDR = 680050688 
[…]
Started QURT Timer Server
QURT timer server started

**********************************
* DSP Image Creation Date: ENGG time:Q6_BUILD_TS_Fri_Sep__6_10:24:42_FLEDT_2013_0x70FFFFFF
*******************************************************
QURT Timer IST started

Heap allocation is verified
smd_task started.
SSR: start test
SSR: end test
0 ms:Power Collapsed Enter
0 ms:Power Collapsed Exit
WDT Vote AGAINST Power Collapse
WDT Vote For Power Collapse
400 ms:Power Collapsed Enter
[…]
2000 ms:Power Collapsed Enter
```

The ADSP enters power collapse as soon as it has nothing to do.

### Threads

System threads found in the thread table of the dump (`0xC0631BC0`):

| Thread | Entry | Stack | Use |
|--------|-------|-------|-----|
| `QuRT TimerServ`, `QuRT TimerIST` | `0xC012AAD0`, `0xC012AA20` | `0x1000` | QuRT timers |
| `IST…` (several) | `0xC0280988` | `0x1FF8` | Interrupt service threads, one per interrupt |
| `smd_task` | `0xC012A490` | `0x1000` | SMD |
| `diag_task` | `0xC01B2FC0` | `0x7FF8` | Qualcomm DIAG |
| `sys_m_task` | `0xC01AC990` | `0x7FF8` | [SSR notifications](#ssr-notifications) |
| `DAL_WorkLoop` (several) | `0xC012A490` | `0x2000` | DAL drivers |
| `SLEEP` | `0xC01E1B60` | `0x8000` | Low power modes |
| `WDT_ist` | `0xC01C6E60` | `0x8000` | Watchdog |
| `MVM_TASK`, `CVS_IST`, `CVP_TASK` | `0xC01A5780` | `0x3FF8` | Voice services (CVD) |

The Elite services have their own threads, with 3 or 4 letter names: `ACS` (core), `ADM`, `ASM`, `USM`, `VPM`, `VSM`, `VTM` (voice timer), `AfeS` (AFE), `AfeV` (AFE VFR, timing of the voice frames), `VMX1` / `VMX2` (voice matrices), `MXAR` / `MXAT` (audio matrices), `AVT` (AV timer). Others are created with each stream or call: `ADec`, `AEnc` (audio decoder, encoder), `UDec`, `UEnc` (ultrasound), `VDC`, `VEC` (voice decoder, encoder), `VPR`, `VPT` (voice processing Rx, Tx), `TXSR` (stream router), `Aac2` (second thread of the AAC decoder).

## Communication with the applications processor

### SMD channels

| Channel | Use |
|---------|-----|
| `apr_audio_svc` | APR packets from Windows ([qcq6ad8930.sys](../drivers/qcq6ad8930.md#smd-channels)) |
| `apr_apps2` | APR packets from Windows, for the raw APR clients |
| `apr_voice_svc` | APR packets from the modem |
| `sys_mon` | [SSR notifications](#ssr-notifications) from [qcadsp8930.sys](../drivers/qcadsp8930.md#sysmon) |

DIAG also uses SMD (`diagcomm_smd.c`), and the firmware contains SMD loopback test servers.

### SSR notifications

`sys_m_task` reads messages from `sys_mon` and compares them with a table (`0xC0593428`):

`ssr:modem:`, `ssr:wcnss:`, `ssr:dsps:`, `ssr:gnss:` and `ssr:ext_modem:`, each followed by `before_shutdown` or `after_powerup`.

The answer is `ssr:ack`, or `err:unknown` for another message. `info:version` is answered by `info:version:0:1`. Windows only sends the 2 `wcnss` messages.

### APR services

An APR address is a domain (3 = modem, 4 = ADSP, 5 = applications) and a service. Services of the ADSP (name table at `0xC0593310`, packet handlers from the table built at start):

| Address | Service | Handler | Use |
|---------|---------|---------|-----|
| `0x403` | Core | `sub_C0141DD0` | [Core service](#core-service) |
| `0x404` | AFE | `sub_C014E4C0` | Audio Front End: audio ports |
| `0x405` | VSM | `sub_C0147440` | Voice Stream Manager: vocoders |
| `0x406` | VPM | `sub_C0132DC0` | Voice Processing Manager: echo cancellation, noise suppression… |
| `0x407` | ASM | `sub_C0139830` | Audio Stream Manager: playback and record streams |
| `0x408` | ADM | `sub_C015AC50` | Audio Device Manager: connects the streams to the ports |
| `0x409` | MVM | `sub_C019ECC0` | Multimode Voice Manager (CVD) |
| `0x40A` | CVS | `sub_C0199E60` | Core Voice Stream (CVD), uses VSM |
| `0x40B` | CVP | `sub_C0192550` | Core Voice Processor (CVD), uses VPM |
| `0x40C` | USM | `sub_C0178160` | Ultrasound Stream Manager |
| `0x415` | `qcom.mm.dsf` | ? | ? |

### Core service

Commands handled by `sub_C0141E50`. The command names in capitals are in the log messages of the firmware.

| Opcode | Command | Response |
|--------|---------|----------|
| `0x10D6D`, `0x11283` | Performance monitor (2 versions) | `0x10D6C`, `0x11284` |
| `0x11152` | Get the versions of the services | `0x11153` |
| `0x11156`, `0x12900` | Get the memory statistics (2 versions) | `0x11157`, `0x12901` |
| `0x1115A` | Reset the peak heap usage | Acknowledge |
| `0x1115B` | Stores its parameter + 1 in a variable (?) | Acknowledge |
| `0x1115C` ? | `ADSP_CMD_SET_POWER_COLLAPSE_STATE`: makes a MIPS request to the power manager, to prevent or allow the power collapse | `0x110DD` |
| `0x1115D` | `ADSP_CMD_REMOTE_BUS_BW_REQUEST`: bus bandwidth request for another processor | `0x110DD` |
| `0x1127E` | Ends the main thread, see [Start](#start) | |
| `0x11280` | Get the state (are the services ready ?) | `0x11282` |
| `0x11285` | Set the license, see [below](#license) | Acknowledge |
| `0x11286` | Clears the stored license (?) | Acknowledge |
| `0x12912` | `ADSP_CMD_THERMAL_MITIGATION_REQUEST` | `0x110DD` |

#### License

`0x11285` is the command sent by [qcadsp8930.sys](../drivers/qcadsp8930.md#audio-license) through [qcq6ad8930.sys](../drivers/qcq6ad8930.md) with the physical address of `AUDIO.PROVISION`. The logs call it the "Dolby License Packet", and it accepts a single ID. The ADSP maps the buffer and keeps a copy (`AdspCoreSvc_LicenseStore.cpp`).  
The Dolby Digital decoder needs it ("Failed to get license for the eAc3 decoder").

### Other opcodes

| Service | Opcodes |
|---------|---------|
| ADM | `0x10304` `ADM_CMD_COPP_OPEN`, `0x10310` `ADM_CMD_MULTI_CHANNEL_COPP_OPEN`, `0x10319` the same `_V2`, `0x10333` the same `_V3`. Others between `0x10301` and `0x10334` |
| AFE | Responses: `0x10100` active ports, `0x10101` port handles, `0x10103` DMA channel, `0x10104` get parameters. Real time proxy port: `0x100E0–0x100E3`, `0x10105` |
| ASM | Between `0x10BCA` and `0x10DB2` (sessions: `sub_C013CC50`, data: `sub_C0139830`) |
| USM | `0x12303–0x12310`, `0x11271–0x1127C`, `0x12719` |

## Audio

A playback stream goes through: decoder → POPP (effects of the stream) → matrix (mix of the streams) → COPP (effects of the device) → AFE port. A record stream goes the other way: AFE port → COPreP → matrix → POPreP → encoder.

### Decoders

Chosen by `sub_C029A130` from the media format ID of ASM:

| Format ID | Codec |
|-----------|-------|
| `0x10BE5` | PCM |
| `0x10BE7` | ADPCM |
| `0x10BE9` | MP3 |
| `0x10BEA`, `0x10D86` | AAC, HE-AAC. Two implementations: Dolby Pulse and ETSI eAAC+ |
| `0x10BEB`, `0x10BEC` | AMR-NB, AMR-WB (?) |
| `0x10BED` | QCELP 13K (?) |
| `0x10BEE`, `0x10BEF`, `0x10BF0` | EVRC, EVRC-B, EVRC-WB (?) |
| `0x10BF3` | WMA Pro |
| `0x10BF4` | WMA Standard |
| `0x10BF5` | AMR-WB+ |
| `0x10BF6`, `0x10C3C` | AC-3, E-AC-3 (Dolby Digital, Dolby Digital Plus). Needs the [license](#license) |
| `0x10BF7`, `0x10C2E` | G.711 (A-law and µ-law, order not known) |
| `0x10C15` | Vorbis |
| `0x10C16` | FLAC |
| `0x10C2F` | DTMF generator |
| `0x10D6B` | GSM FR (?) |

The voice codecs marked `?` share the same class (`CDecoderCapiLib`): the list of codecs is sure, but which ID is which codec was not checked in the code.  
AC-3, E-AC-3 and others (`0x10D88–0x10D8A`: DTS ?) can also be sent without decoding (pass-through), for HDMI.

### Encoders

`sub_C0296A30`: PCM (`0x10BE5`, multichannel `0x10C66`), ADPCM (`0x10BE7`), eAAC+ (`0x10BEA`), SBC (`0x10BF2`, for Bluetooth), the same voice codecs as the decoders, and `0x10D91` (?).

### Effects

An effect is an "APPI" module. The topology, a number given when a stream or a device is opened, chooses the list of modules. The table is at `0xC0471060`: `{ topology ID, POPP list, COPP list, POPreP list, COPreP list }`. The order of the 4 lists was deduced from their content.

Modules (the load is the default value declared by the module, in thousands of DSP cycles per second):

| Module ID | Effect | Load |
|-----------|--------|------|
| `0x2` | Combined post-processing (`appi_combopp`) | 16,200 |
| `0x3` | Downmix | 20,000 |
| `0x4` | Sample slip (clock drift correction) | 400 |
| `0x5` | DAK: Dolby effects | 50,000 |
| `0x10719` | Resampler | 5,000 |
| `0x10BFE` | Volume. The only module enabled by default | 1,200 |
| `0x10C35`, `0x10C37` | Gain | 200 |
| `0x10712` | Peak meter | 600 |
| `0x10C39` | Spectrum analyser (SPA) | 2,000 |
| `0x10C2A` | Bass enhancement (PBE) | 10,100 |
| `0x10C02`, `0x10C41` | Multiband IIR (equalizer) | 7,200 |
| `0x10C3D`, `0x1031F` | Multistage IIR | 57,600 |
| `0x10705`, `0x10706` | IIR per channel | 3,600 |
| `0x10C06`, `0x1070B` | Multiband dynamic range control (MBDRC) | 33,000 |
| `0x10C59` | QEnsemble (stereo widening ?) | 1,400 |
| `0x10C4A` | Noise suppression for the record (EANS) | 15,000 |
| `0x10716` | Automatic gain for the record (AIG) | 5,000 |
| `0x10005010` | SRS TruMedia. This is the ID used by [qc8x60aud.sys](../drivers/qc8x60aud.md) | 166,000 |
| `0x10003005` | [Nokia](#nokia-code) mono / stereo capture | 35,000 |
| `0x10003006` | [Nokia](#nokia-code) surround capture | 60,000 |

Topologies:

| Topology ID | Used as | Modules |
|-------------|---------|---------|
| `0x10BE4` | Playback stream | Downmix, resampler, combined post-processing, SPA, volume |
| `0x10C68` | Playback stream | Downmix, resampler, volume |
| `0x10D83` | Playback stream | `0x10C68` + combined post-processing, SPA, peak meter |
| `0x10D8B` | Playback stream | Resampler, peak meter, volume |
| `0x10BE6` | Playback stream | DAK |
| `0x10004000` | Playback stream | Downmix, resampler, DAK, volume, SPA, peak meter |
| `0x10BE4`, `0x10C68` | Record stream | Downmix, resampler, volume |
| `0x10003003`, `0x10003004` | Record stream | Sample slip, volume, Nokia `0x10003006` |
| `0x10BE3`, `0x10314` | Playback device | Resampler, volume, combined post-processing, PBE, multiband IIR, MBDRC, QEnsemble, SPA, gain, sample slip |
| `0x10317` | Playback device | The same + peak meter |
| `0xABCDEFE3` | Playback device | The same as `0x10BE3`, with the multistage IIR instead of the multiband IIR |
| `0x10312` | Playback device | Resampler, volume, sample slip |
| `0x10313` | Playback device | The same as `0x10BE3`, without the combined post-processing and QEnsemble |
| `0x1031B` | Playback device | Resampler, peak meter, volume |
| `0x10D90` | Playback device | Resampler, SRS TruMedia, peak meter, volume, gain |
| `0x106CA` | Playback device | DAK |
| `0x10704`, `0x1070D–0x1070F` | Playback device | Variants with the IIR per channel or the stereo MBDRC |
| `0x10BE3`, `0x10315`, `0x10316` | Record device | Sample slip, volume, gain, multistage IIR, EANS, multiband IIR, AIG, MBDRC, resampler |
| `0xABCDEFE3` | Record device | Volume, gain, multistage IIR (2 modules), EANS, MBDRC, sample slip, resampler |
| `0x10312` | Record device | Sample slip, volume, resampler |
| `0x10003000`, `0x10003001`, `0x10003009` | Record device | Sample slip, volume, Nokia `0x10003005` |
| `0x10003002` | Record device | The same + Nokia `0x10003006` |
| `0x10715` | Record device | Multistage IIR |

Which topologies are used by Windows on the Lumia 520 is not known.

### Audio ports (AFE)

Drivers found in the source file names: I²S / PCM (`AFEAudioIfDriver.cpp`), SLIMbus (`AFESlimbusDriver.cpp`, for the codec, see [qcsitarcodec8930.sys](../drivers/qcsitarcodec8930.md)), HDMI (`AFEDriverHdmi.cpp`), Bluetooth and FM through the [WCNSS](../wcnss_firmware/README.md) (`AFERivaDriver.cpp`), and a "real time proxy" port that exchanges the samples with the applications processor through memory (`AFERtProxyDriver.cpp`).  
AFE also contains the sidetone filter, the resampler and the speaker protection (`AFESpkrProt.cpp`, `AfeSpkrProtLib.cpp`).

## Voice

The voice calls are controlled by 3 services (CVD): MVM manages the call and uses CVS (the stream: vocoder, mute, recording) and CVP (the device: echo cancellation, volume, calibration). Each one is a state machine: `RESET`, `INIT` (MVM only), `IDLE`, `RUN`, `ERROR`.  
They use the Elite services VSM and VPM, which create the threads of the call (`VEC`, `VDC`, `VPT`, `VPR`).

Contents: vocoders (AMR-NB, AMR-WB, EVRC, EVRC-B / WB, QCELP 13K, GSM FR, G.711), echo cancellation and noise suppression (Fluence and MMECNS, recognised by data tables identical to those of the SDM660 modules), TTY (`Voice_CtmRx.cpp`, `Voice_CtmTx.cpp`), DTMF detection and generation, comfort noise, call recording, and "host PCM" (the applications processor can read or replace the samples during a call).

## Nokia code

Nokia added its own audio processing (path `nokia_audio_processing` in the strings):

- **AEP**, for the voice calls: `Nokia_AEP_ul.cpp` (uplink, microphone), `Nokia_AEP_dl_pre.cpp` and `Nokia_AEP_dl_post.cpp` (downlink, before and after the Qualcomm processing). Its IDs are between `0x10003200` and `0x10003240`.
- **Capture** (`0x10003005`): automatic gain (`c_agc.c`), noise suppression (`c_ns.c`), wind noise (`c_wnr.c`, `c_mwnr.c`), microphone equalizer (`c_miceq.c`) and calibration (`c_calib.c`), audio zoom (`c_monozoom.c`).
- **Surround capture** (`0x10003006`, `sce.c`): analysis of the microphones and synthesis in stereo (`c_sce_syn20.c`) or 5.1 (`c_sce_syn51.c`).
- **AFE parameters** `0x100031xx`: [qcq6ad8930.sys](../drivers/qcq6ad8930.md#battery-temperature) sends `0x10003102`, `0x10003103` and `0x10003108`.

The capture modules are probably the Nokia "Rich Recording".

## Software components

Grouped from the 436 C and C++ source file names found in the strings:

| Group | Files (examples) |
|-------|------------------|
| OS | `qurt_*.c`, `qurt_elite_*.cpp`, `sys_init.c`, `sys_m.c`, `heap.c`, `tlb.c`, `err.c`, `err_inject_crash.c`, `wdt.c` |
| Power | `npa*.c`, `sleep*.c`, `lpr_definition_cpu_vdd.c`, `CLpr*.cpp`, `spm.c`, `Q6Mmpm*.c`, `DalRPM*.c`, `RPMMessageRAM.c` |
| Drivers | `DalSlimBus*.c`, `DalSps*.c` (BAM), `HALaudioif.c`, `avtimer_*.c`, `aud_sync_hal.c`, `LPASS_ssr.c` |
| Inter-processor | `smem*.c`, `smsm*.c`, `smd_*.c`, `spinlock.c`, `aprv2_*.c`, `aprtalsmd.c` |
| Diagnostics | `diag*.c`, `msg.c`, `event.c`, `ULogCore*.c`, `dsm*.c` |
| Elite | `EliteMain.cpp`, `AdspCoreSvc*.cpp`, `AudioStreamMgr*.cpp`, `AudDevMgr*.cpp`, `AudioDecSvc*.cpp`, `AudioEncSvc*.cpp`, `MixerSvc*.cpp`, `StreamRouterSvc.cpp`, `SwitchSvc.cpp`, `AFE*.cpp` |
| Effects | `audproc_*.cpp`, `appi_*.cpp`, `srs_TruMedia_appi.cpp`, `dak_appi*.c`, `mobilesurround.c`, `latenight.c`, `tdas*.c` |
| Codecs | `C*DecoderLib.cpp`, `C*EncoderLib.cpp`, `ddplusdecoder.cpp`, `aacdecoder.c`, `sbrdecoder.c`, `msaudio*.cpp` (WMA), `csbcencoderlib.cpp` |
| Voice | `mvm_module.c`, `cvs_module.c`, `cvp_module.c`, `vocsvc.c`, `VoiceSvc.cpp`, `VoiceDevSvc.cpp`, `Vprx_*.cpp`, `Vptx_*.cpp` |
| Ultrasound | `Ultrasound*.cpp`, `CCapiEposStylusEncoderLib.cpp` (EPOS stylus), `CCapiUsDetectLib.cpp` |
| Nokia | `Nokia_AEP_*.cpp`, `aep_*.c`, `a_*.c`, `c_*.c`, `nap_*.c`, `aca.c`, `tuf.c`, `sce.c` |

## Not known

- The content of the LPM (`0x28400000`) and of the TCM (`0x28C00000`): they are not in the dump.
- The registers marked `?`, and the use of the APR service `0x415`.
- The meaning of most of the AFE, ASM, USM and voice opcodes.
- The topologies, Nokia modules and Dolby effects really used by Windows on the Lumia 520.
- The `0x113A2` packet sent at the end of the start sequence.
- Whether the ADSP firmware differs between the Lumia models.

## See also

- [qcadsp8930.sys](../drivers/qcadsp8930.md): loads the firmware, handles its crashes, sends the license and the SSR notifications.
- [qcq6ad8930.sys](../drivers/qcq6ad8930.md): APR client of the audio services.
- [qc8x60aud.sys](../drivers/qc8x60aud.md): Windows audio endpoints.
- [WCNSS (RIVA) firmware](../wcnss_firmware/README.md) and its [dump method](../wcnss_firmware_dump/README.md).
