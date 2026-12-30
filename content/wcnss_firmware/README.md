# WCNSS (RIVA) firmware

The WCNSS is the connectivity subsystem of the MSM8930: an ARM core (called "RIVA" by Qualcomm) with the digital parts of the Wi-Fi, Bluetooth and FM radios. The external chip WCN3660 is only the RF front-end. The firmware of this core is `qcwcnss8930.mbn`, loaded by [qcpil8930.sys](../drivers/qcpil8930.md) into the carve-out `0x8F000000–0x8F700000` (see [Physical Memory Mapping](../memory/README.md)).

The code segments of `qcwcnss8930.mbn` are encrypted, and TrustZone decrypts them in place at load. This page is about the decrypted image, read from RAM with the method of [Dump the decrypted WCNSS firmware](../wcnss_firmware_dump/README.md) (2026-12-20).

Dump: `WCNSS-riva-decrypted.bin`, 7 MiB (`0x700000` bytes, physical `0x8F000000`), wrapped as an ELF by [`wcn_elf.py`](../wcnss_firmware_dump/tools/wcn_elf.py). It is not in this repository (Qualcomm proprietary code): make your own with the dump method.  
Disassembly: IDA, ELF ARM little-endian. Addresses below are runtime addresses (the image runs at the address where it is loaded, see [Reset](#reset)).

### Function names

The image has no symbols. About 5,100 of the 9,800 functions found by IDA have names, obtained with [Diaphora](https://github.com/joxeankoret/diaphora) by comparison with a Pronto image for the MSM8909 (the successor of RIVA, `M8909…_pronto_bsp_arm9.elf`) whose functions had names.  
The firmware logs a lot with its own function names (`"%s: %d: …"` with `__func__`), so the Diaphora names could be checked against them:

| Diaphora match | Right names |
|----------------|-------------|
| Best / partial, ratio ≥ 0.8 | ≈ 99 % |
| Partial, ratio 0.7–0.8 | ≈ 93 % |
| Ratio < 0.7 | Mostly wrong, not kept |

The names of the WLAN HAL code (`halMsg_*`) are the least reliable: it differs the most between the two builds. Example of a wrong name: the start function of the module 3 (see [WCN modules](#wcn-modules)) is called `LLM_ProcTimer_WAKEUP`. Another one: `halPhy_Is5GSupported` (`0x8F1376AA`) only checks that the length of a string is greater than 23. The names `sub_xxxx` below are functions without a name.

## Version

| | |
|-|-|
| Build | `M8930B-AAAANAZW-1.1.50088` (also `MBAAAANAZW1150088`) |
| Build date | `Jan 23 2014 05:30:00` |
| Build tree | `Z:\M8930BAAAANAZW1150088\wcnss_proc\…` (from the paths in the asserts: `core\power\npa`, `core\power\rpm`, `core\power\spm`, `core\power\ulog`, `core\services\diag`, `core\apttests\mproc`, `pmic\target\msm8930_pm8038`) |
| Bluetooth controller | `Release 5.01.0 (Build 2003) [PF=… BB=2003 LMP=2003 CFG=RAM PHY=…]`, built by `SYS_InitReleaseVersion`. This is the string `BT_QSOC_RIVA_STR_ID` "Release 5.01.0" of the [Bluetooth stack](../bluetooth/README.md#hci-vendor-specific) |
| Chip revisions known | `RIVA_CHIP_REV_ID_1_0`, `RIVA_CHIP_REV_ID_2_0` |
| Compiler | ARM RVCT / armlink (veneers `$Ven$AT$L$$…`, `__aeabi_*`, `_rt_memclr_w`), stack protector (`__stack_chk_fail`, canary `0x5FC29F91`) |
| Instruction set | Thumb-2 for almost everything (9,455 of 9,798 functions), ARM for the vectors, the exception handlers and the REX context switch |

The source file names that appear in the strings (243 files) give the content of the firmware: see [Software components](#software-components).

## Memory map

The ELF sections are the 5 loadable segments of `qcwcnss8930.mbn`. The dump is the RAM of a running subsystem, so the "zero-initialised" segments contain their runtime data.

| Address | Size | Section (`.mbn` segment) | Content |
|---------|------|--------------------------|---------|
| `0x8F000000–0x8F002653` | 9.6 KB | `.boot` (PH2) | ARM vectors, [reset](#reset) code (entry `0x8F001228`), exception handlers, early boot (150 functions) |
| `0x8F002654–0x8F00FFFF` | 54 KB | (no segment) | Runtime data |
| `0x8F010000–0x8F016FFF` | 28 KB | `.bss` (PH3, file size 0) | Starts with the MMU first-level translation table (`TTBR0 = 0x8F010000`, written by the reset code) |
| `0x8F017000–0x8F017FFF` | 4 KB | `.data` (PH4) | Initialised data |
| `0x8F018000–0x8F1CD521` | 1.7 MB | `.text` (PH5) | Code (9,648 functions) |
| `0x8F1CD522–~0x8F1F8000` | ~170 KB | `.text` | Constants, strings, function pointer tables |
| `~0x8F1F8000–0x8F440BEF` | ~2.3 MB | `.text` | Runtime data: REX TCBs and stacks, DAL workloops, heaps, buffers. The `.mbn` segment PH5 covers this area, but it's zero-initialised by the firmware |
| `0x8F441000–0x8F44319F` | 8.6 KB | `.data_hi` (PH1) | Initialised data |
| `0x8F4431A0–0x8F6FFFFF` | 2.7 MB | (no segment) | Zeros |

So only 4.3 MB of the 7 MB carve-out are used. The [ACPI `CONF` of `\_SB.RIVA`](../memory/README.md) gives only `0x8F200000–0x8F700000`.

### Registers used

Count of accesses found by IDA (literal pool addresses), grouped by MB (by 64 KB for `0x03000000`):

| Address | Accesses | Used by | |
|---------|----------|---------|-|
| `0x02000000` | 141 | `Clock_InitCore`, `riva_mailbox_open`, `smsm_register_interrupt`, `GPIOIntr_*`, `ChipInfo_DriverInit`, `QDSSAttachDrivers` | MSM registers outside the WCNSS: clocks, IPC interrupts (see `0x02011008` in [Physical Memory Mapping](../memory/README.md)), chip information, debug (QDSS) |
| `0x03000000–0x0300FFFF` | 1368 | `rfInit` register lists, `rfTxXOfn_*`, `calUtils_*`, `phyGrabAdcSamples`, `basebandasic_fft` | `0x03000000–0x03001FFF`: registers of the WCN3660 as seen by the WLAN core, see [WCN3660 (IRIS)](#wcn3660-iris). `0x03004000–0x0300FFFF`: WLAN PHY (ADC capture, test waveforms, FFT, RX DC offset / IQ measurements) |
| `0x03010000–0x0301FFFF` | 1722 | `wlan_pronto_1_0_register_agc_update`, `clpc_cal_*`, `phyEnableTxDACs`, `load_ofdm_*_fir` | WLAN PHY: AGC, transmit power control, TX DACs, TX / DPD FIR filters (`0x03018000`) |
| `0x03080000–0x0308FFFF` | 962 | `halBmu_*`, `Common_updateEDCAHWRegisters` | WLAN MAC |
| `0x03100000` | 73 | `reset`, `SLC_SchedulerMaster`, `riva_audio_fm_tx_start`, FM code | `0x03100400`, `0x03100414`: written at the start of the reset code (?). `0x03180000…`: FM core, `0x031A0014` / `0x031A0018`: FM transmit audio input (see [FM](#fm)). `0x031C0000`: SSBI controller of the FM radio |
| `0x03200000` | 282 | `reset`, `halWlanPwrUp/Down`, `Riva_Uart_Init`, `halPS_SetHostBusy` | RIVA PMU / control (`0x03204028` = `PMU_CFG`, see [qcwcn8930.sys](../drivers/qcwcn8930.md#iris-xo-clock); `0x032040A0` = boot remap address, see [Reset](#reset)) |
| `0x03300000` | 837 | `PFAL_LC_*`, `PFAL_VOICE_*` | Bluetooth link controller (baseband) |
| `0x03400000` | 29 | `PFAL_RM_*`, `PFAL_CRYPTO_*`, `WCN_BT_CORE_PowerOn` | Bluetooth radio interface and crypto engine. `0x03480000`: SSBI controller of the Bluetooth radio |
| `0x03800000` | 148 | `halBmu_*`, `halDpu_*`, receive filters | WLAN data path (BMU buffer manager, DPU encryption) |
| `0x03900000` | 7 | `mcc_UpdateBeaconStats`, `ipc_router_packet_read_header` | ? |

The WCN3660 is programmed through these registers, see [WCN3660 (IRIS)](#wcn3660-iris).

## Reset

Vectors at `0x8F000000`: 8 `B` instructions to `reset` (`0x8F001228`, the `e_entry` of the `.mbn`), `undef_handler`, `svc_handler`, `pabort_handler`, `dabort_handler`, `reserved_handler`, `irq_handler`, `fiq_handler`.

`reset`:
1. If bit 0 of `0x03204028` (`PMU_CFG`) is set: sets bits 3–5, waits for bit 6 to clear, then clears bits 3 and 5.
2. `0x03100400 = 0x3FC`, `0x03100414 = 5`.
3. SVC mode with IRQ and FIQ masked (`CPSR = 0xD3`), cache/MMU control bits in `SCTLR`.
4. Relocation offset `= (0x032040A0 << 16) − 0x8F000000`. `0x032040A0` is the boot remap register of the RIVA (`RIVA_PMU_CCPU_BOOT_REMAP_ADDR` in the Linux `pil-riva.c`), written by the PIL with the load address `>> 16`: the offset is 0 when the image is at `0x8F000000`.
5. `TTBR0 = 0x8F010000 + offset`. If bit 0 of `PMU_CFG` is clear, `sub_8F00031C` builds the translation table.
6. TLB and cache invalidation, `DACR = 0x10004001`, then jump to the C runtime initialisation, which calls `sub_8F128D54` (`main`).

## Operating system

The firmware runs on REX, the Qualcomm real-time executive (`rex_*`, `"REX Idle Task"`, `"Assertion !TASKS_ARE_LOCKED( ) failed"`), with the Qualcomm core services on top: DALSYS (drivers, events, workloops), NPA and sleep (power), SMEM / SMSM / SMD Lite (communication with the applications processor), DIAG, ULog, QMI, the error handler `err` (crash log `"ERR crash log report.  Version %d."`) and the watchdog `dog` (`"Watchdog detects task starvation"`).

### Start

`main` (`sub_8F128D54`) only calls `rex_init`, which creates the tasks `REX Idle Task` (priority 0), `REX DPC Task` and `Main Task` (priority 66, entry `sub_8F12926C`), and starts the scheduler.

`Main Task` (`sub_8F12926C`):
1. `Riva_Uart_Init`.
2. `sub_8F1290AA`: core services. `sub_8F128EA4` initialises `msg`, DALSYS, the sleep LPRs, SPM, SMSM and the timer task, then `err_init`. `sub_8F128F70` creates the tasks SLEEP, DOG, SYS_M and DIAG. Ends with `npa_define_marker("/core/cpu")`.
3. `WCN_Main`: the [WCN modules](#wcn-modules).
4. Loops forever on `rex_wait` (signals 2 and 4, cleared and ignored).

### Tasks

REX tasks created with `rex_def_task` (the name is given by the call to `sub_8F10A3DC` just before):

| Task | Priority | Stack | Entry | Created by |
|------|----------|-------|-------|------------|
| REX Idle Task | 0 | 1024 | `rex_idle_task` | `rex_init` |
| REX DPC Task | | 1024 | `0x8F1127A4` | `rex_init` |
| Main Task | 66 | 3072 | `sub_8F12926C` | `rex_init` |
| TIMER | 251 | 512 | `sub_8F126FA4` | `sub_8F128EA4` |
| SLEEP | 1 | 384 | `sub_8F15B09C` | `sub_8F128F70` |
| DOG | 252 | 512 | `sub_8F11C906` | `sub_8F128F70` |
| SYS_M | 117 | 512 | `sub_8F135638` | `sub_8F128F70` |
| DIAG | 60 | 2048 | `sub_8F122EC8` | `sub_8F128F70` |

The radio software runs in DAL workloops: a REX task (`WorkLoopExecute`, stack 5120 bytes unless given) that waits for DAL events. `DALSYS_RegisterWorkLoop` names them `DAL_WL_%d`; `registerWorkLoop` takes a name.

| Workloop | Priority | Created by | Events (handler) |
|----------|----------|------------|------------------|
| BT HIF | 249 | `BT_Core_RegisterWorkLoops` | `BT_HIF_Task`: host interface (HCI over SMD) |
| BT LLM | 240 | `BT_Core_RegisterWorkLoops` | `BT_LLM_Task`: link manager |
| BT wakeup | 250 | `PFAL_SYS_WAKE_setupWakeupWorkloop` | |
| PM config | 245 | `sub_8F01ECCE` | `PM_ConfigTask` |
| LLM CxM | 240 | `LLM_CxM_Init` | Bluetooth side of the coexistence |
| RIVA CxM CP | 180 | `sub_8F019DEE` | Coexistence with the LTE modem (`riva_cxm_*`) |
| SMD loopback | 200 | `sub_8F073A4C` | `smd_lb_server_workloop` |
| `SLM` | 170 | `sub_8F0E4CAC` | WLAN "SLM" (MAC management, power save, coexistence) |
| `MTP` | 160, stack 6144 | `sub_8F0C3F8A` | WLAN control messages from the host (`wlan_mtp.c`) |
| `CBC` | 110 | `sub_8F0C3BE4` | `wlan_qct_cbc_wloop.c` |
| `SLM_CLI` | 9 | `slmCliInit` | WLAN debug command line |
| `SLM TEST WLOOP` | 10 | `slmTestInit` | WLAN tests |
| NPA, Core work containers | variable | `npa_init_workloops`, `Core_RegisterContainerWorkLoopEx` | |

## WCN modules

`WCN_Main` handles 5 modules, in this order (table `createModuleInterfacesFuncPtrs`):

| Index | Create function | |
|-------|-----------------|-|
| 0 | `WCN_PM_ModuleCreate` | Power management |
| 1 | `WCN_CXM_ModuleCreate` | Coexistence (Wi-Fi / Bluetooth / LTE) |
| 2 | `WCN_BT_ModuleCreate` | Bluetooth (and FM, which shares the `BTFM_*` code) |
| 3 | `sub_8F0C3A6E` | ? (next to the WLAN `MTP` code) |
| 4 | `WCN_WLAN_ModuleCreate` | WLAN |

Each create function fills a table of function pointers (`+0` ?, `+4` pre-init, `+8` start, …). `WCN_Main` calls: `WCN_TopLevelModuleCreate` → `WCN_TopLevelModuleConnect` → `WCN_InitHardwareForInfo` / `WCN_InitHardwareInfo` / `WCN_DeInitHardwareForInfo` (chip and RF versions: `WCN_UpdateChipVersion`, `WCN_UpdateRadioPhyVersion`) → `WCN_BootTestInit` → `WCN_TopLevelPreInit` (all `+4`) → `WCN_TopLevelModuleStart` (all `+8`).

## Communication with the applications processor

All the channels are SMD Lite channels on the edge 6 (APPS↔RIVA), packet mode, FIFO `0x2000`:

| SMD channel | Opened by (firmware) | Windows driver | Content |
|-------------|----------------------|----------------|---------|
| `APPS_RIVA_BT_CMD` | `PFAL_SMDL_Init` | [qcbluetooth8930.sys](../drivers/qcbluetooth8930.md) | HCI commands and events |
| `APPS_RIVA_BT_ACL` | `PFAL_SMDL_Init` | [qcbluetooth8930.sys](../drivers/qcbluetooth8930.md) | HCI ACL data |
| `APPS_FM` | `sub_8F076176` | [qcfmtransport8930.sys](../drivers/qcfmtransport8930.md) | FM commands and events |
| `WLAN_CTRL` | `sub_8F0C3EF8` (`WLANMTP_StartEventHandler`) | [qcwcn8930.sys](../drivers/qcwcn8930.md) / qcwlan8930.sys | WLAN control messages (to the HAL, `halMsg_*`: 169 handlers named). The WLAN data doesn't use SMD: it's moved by the DXE DMA engine |
| `APPS_RIVA_CTRL`, `APPS_RIVA_DATA` | `diagcomm_smdl_open_init` | [qcdiagrouter8930.sys](../drivers/qcdiagrouter8930.md) ? | DIAG |
| `LOOPBACK` | `smdl_open` | | SMD test |

The state of the subsystem is also published with SMSM (`smsm_init`, `smsm_dal.c`), and the power requests go to the RPM (`DalRPM*`, `npa_remote_rpm_protocol.c`, `"rpm_firmware_version (major: %d) (minor: %d) (build: %d)"`).

## Bluetooth controller

The Bluetooth controller is a full controller (baseband + link manager), with Low Energy:

| Prefix / file | |
|---------------|-|
| `HCI_*`, `hif_server.c`, `bt_hif_task.c` | Host interface: HCI over the SMD channels |
| `LLM_*`, `llm_*.c`, `bt_llm_task.c` | Link manager: LMP, connections, security (SSP: `LLM_sp_numcomp.c`, `LLM_sp_passkey.c`, `LLM_sp_sha2.c`), SCO, AFH, LE connections (`llm_le_connmngr.c`, `LLM_LE_control_pdu.c`, AES-CCM) |
| `SLC_*` | Scheduler of the link controller (piconets, sniff, inquiry/page scan, LE connection events) |
| `PFAL_*` | Platform abstraction: link controller (`PFAL_LC_*`), radio (`PFAL_RM_*`), voice (`PFAL_VOICE_*`), crypto, SMD, coexistence queue (`PFAL_COEX_QTA_*`), patches (`PFAL_SYS_*Patch`) |
| `A2DP*.c`, `A2DP_SBC_Encoder.c` | A2DP offload: SBC encoder in the firmware |
| `CFG_*`, `SYS_database.c` | Configuration (NVM tags) |
| `fm_*.c`, `pfal_fm_*.c` | FM receiver / transmitter, RDS (shares the `BTFM_Utils_*` buffers), see [FM](#fm) |

`CFG=RAM` in the version string: this controller runs entirely from RAM (the full Bluetooth stack is in the image), unlike the Qualcomm Bluetooth SoCs where a ROM is patched.

### HCI vendor specific commands

`HCI_VendorCommand` (called by `HCI_ProcQ_HOST_CMD_RX`) handles the commands of OGF `0x3F` (opcode `0xFC00 | OCF`). From the decompiled code (the meaning of most sub-commands is a guess from the functions called):

| OCF | Sub-command (byte 3) | Action |
|-----|----------------------|--------|
| `0x00` (EDL) | `0x03` | Status, reset reason (`PFAL_DBG_ResetReasonSet`) |
| | `0x05` | Reset reason |
| | `0x06` | `HCI_SendVersionString`: the "Release 5.01.0 …" string (*Application Get Version*, see [Bluetooth stack](../bluetooth/README.md#hci-vendor-specific)) |
| | `0x07` | `HCI_SendVersionString` with the string pointed by `0x70000018` |
| | `0x00–0x02`, `0x0A–0x0D`, `0x12`, `0x13` | Accepted and ignored (`nullsub`): the patch download commands of the ROM based chips |
| `0x04`, `0x06`, `0x0A` | | A2DP offload (`HCI_A2DP_VS_Command`) |
| `0x0B` (NVM access) | `0x01` | Write a configuration tag. Special tags: `0x48` HCI command override, `0x13` / `0x14` power level override per modulation. Also writes RAM patches (`PFAL_SYS_writePatch`) |
| | `0x02`, `0x03` | `0x03`: `CFG_Init` and HCI reset |
| | other | Read a tag (`CFG_GetConfigParameterInfo`), or a patch (`PFAL_SYS_readPatch`) |
| `0x0C` | `0x00` / `0x01` | Read / write the Bluetooth baseband register file (`0x33FF000 + 4·index`) |
| | `0x02` / `0x03` | **Read / write an arbitrary 32-bit memory address** (address in the command bytes) |
| | `0x04` / `0x05` | Read / write the WCN3660 radio registers over SSBI (`BT_SSBI_Peek`, `BT_SSBI_Poke`) |
| | `0x0B` | Result of the boot test (`WCN_GetBootTestResult`) |
| `0x11` | | Coexistence (`QTA_VS_Command`) |
| `0x3FF` | | Debug log |

### Bluetooth sniffer feasibility

It looks possible to turn the WCN3660 into a Bluetooth Low Energy sniffer (in the style of [Sniffle](https://github.com/nccgroup/Sniffle)), but not as a configuration toggle: it would be a firmware-patching project, closer to [InternalBlue](https://github.com/seemoo-lab/internalblue) than to flashing a dedicated sniffer onto a dev board. The radio and the firmware give all the needed primitives; the stock firmware just does not expose a promiscuous capture mode.

**The receiver is fully programmable.** A BLE sniffer must lock onto an arbitrary access address, on an arbitrary channel, with an arbitrary CRC init, and read back the raw PDU. Each knob is a register the link-controller code already drives:

| Capability | Where |
|------------|-------|
| Access address (correlator sync word) | `PFAL_RM_rx_Write_SyncInfo` writes a byte buffer to the radio register `0x34AFFFC`. The RX test mode loads the Direct Test Mode address `0x71764129` (the bytes `")Avq"` in the code), but it is only data from a buffer — any 32-bit value works |
| Channel | `PFAL_LC_LE_setDataChannel(n)` → baseband `0x33FF094` / `0x33FF380`, any of the 40 BLE channels |
| CRC init | `PFAL_LC_writeBdAddr(PFAL_LC_LE_ADV_CHAN_CRC_INIT)`, a writable register |
| Raw RX to memory | `PFAL_LC_LE_procRxDataChan_PDUheader` reads the received header from `0x33FF134`; `PFAL_LC_DXE_LE_RX_cmem2ddr` DMAs the payload from the baseband to DDR. A continuous RX context exists (`PFAL_LC_ContextRx_LE_TEST_RX_SCAN`, `PFAL_LC_LE_EnableRxHwTestMode`) |

**The firmware is a strong foothold.** The HCI vendor command `0xFC0C` (see [HCI vendor specific commands](#hci-vendor-specific-commands)) exposes, straight to the host over the normal HCI path, the baseband register file (sub `0x00`/`0x01`), **arbitrary 32-bit memory read/write** (sub `0x02`/`0x03`) and the radio SSBI registers (sub `0x04`/`0x05`). `0xFC0B` writes **RAM code patches** (`PFAL_SYS_writePatch` remaps a ROM address to a RAM patch), and `HCI_sendDebugEventPacket` already sends raw `0xFF` debug events up to the host. So from the host you can read and write memory, re-point code, and exfiltrate bytes — the same primitives InternalBlue uses to graft a monitor mode onto a stock controller.

**What is missing (the actual work):**

- **No promiscuous "dump every PDU" mode.** The stock link-layer only forwards what it expects: advertising reports while scanning, connection data once it owns the connection. There is no command that delivers every raw PDU (CRC failures included) with a timestamp. You would add it with a RAM patch hooking the RX-done path to call `HCI_sendDebugEventPacket`.
- **Connection following is the hard part.** To sniff an existing connection you must capture a `CONNECT_IND`, compute the hop sequence, and retune the radio each connection event within microseconds. The baseband scheduler (`SLC_*`) does this for its own connections, but there is no command to point it at a connection you only overheard; you would have to drive the channel / access-address / CRC registers yourself on a tight timer.
- **No symbols, no source.** About 9,800 functions, only ~half named, and the baseband (`PFAL_LC_*`) names are the least certain (see [Function names](#function-names)).

**Realistic verdict:**

- *Advertising / scan sniffer:* quite feasible. Passive scan already receives advertising PDUs on channels 37/38/39; a modest RAM patch to dump them raw (CRC-failed included) over debug events gets most of the way, and the vendor commands can be sent from the host without any Windows support.
- *Full connection-following sniffer like Sniffle:* architecturally possible — radio, memory access and code patching are all there — but a significant firmware-hacking effort, and the per-event channel hopping is non-trivial to drive from patched code.

## FM

The FM radio is handled by the Bluetooth module (`WCN_BT_ModuleCreate`, `BTFM_*` buffers) but has its own SMD channel, `APPS_FM`, and its own command set. Its source files are `fm_ctrl.c`, `fm_hci.c`, `fm_hif_cmds.c`, `fm_hif_tx_cmds.c`, `fm_transport.c`, `fm_rx_state*.c` (tuning, searching, tuned, AF tuning), `fm_rx_rds_group_0.c`, `fm_tx_state.c`, `pfal_fm_*.c`. Diaphora found almost no names in this code (the Pronto image used for the names has no FM), so the functions below are `sub_xxxx`.

**The firmware contains an FM transmitter with RDS**, which isn't used by Windows Phone.

### Commands

`sub_8F076176` opens `APPS_FM`; `sub_8F07622E` reads the packets (`smdl_read`) and queues them (`sub_8F076112`); `sub_8F0762E0` executes them. A command is `opcode` (2 bytes, little endian), parameter length, parameters, as in [qcfmminiport.dll](../libraries/qcfmminiport.md#commands); the answer is an event `0x0F` (command complete). The opcode groups (OGF = opcode >> 10) are the ones of the Linux `radio-iris` driver of the same chip family:

| Opcode | OGF | Group (Linux names) | Handled by the firmware | Sent by qcfmminiport.dll |
|--------|-----|---------------------|-------------------------|--------------------------|
| `0x4C01–0x4C18` | `0x13` | Receive control | Yes (switch with 24 cases) | Yes |
| `0x5001–0x5009` | `0x14` | **Transmit control** | Yes | **No** |
| `0x5401–0x5404`, … | `0x15` | Common control (tune, calibration…) | Yes | Yes |
| `0x58xx` | `0x16` | Status parameters | ? (not compared in `sub_8F0762E0`, handled elsewhere ?) | Yes |
| `0xFC03`, … | `0x3F` | Diagnostic | Yes | Yes |

Transmit commands. The firmware has names only for `FM_HIF_CMD_SetTxConfig` and `FM_HIF_CMD_SetToneGenerator` (strings of `fm_hif_tx_cmds.c`), the others are descriptions. Unless noted, the answer is only a status byte: 0 = OK, `0x0C` = not allowed in this state, `0x12` = invalid parameter. "Tested" = accepted by a phone, see [Transmit test](#transmit-test).

| Opcode | Command | Parameters | Firmware |
|--------|---------|------------|----------|
| `0x5001` | **Enable the transmitter** | none | `sub_8F0756D4`: sets the bit 1 of the FM register 3 (the receiver enable `0x4C01` sets the bit 0), then `sub_8F067C8A` sets the FM mode to 2. Answer: status, emphasis, RDS standard. Tested |
| `0x5002` | Disable the transmitter | none | `sub_8F0757DC`: clears the same bit. Tested |
| `0x5003` | Get the transmit configuration | none | `sub_8F075814`. Answer: status, emphasis, RDS standard, lowest and highest frequency (dwords, kHz). Tested |
| `0x5004` | `SetTxConfig` | 10: emphasis (0–1), RDS standard (0–2), lowest and highest frequency (dwords, 76 000–108 000 kHz) | `sub_8F0758EE`. Tested |
| `0x5005` | **Load raw RDS groups** | 1 + 8 × n: n (≤ 31), then n groups of four 16-bit words (blocks A, B, C, D, little endian) | `sub_8F075A32`: replaces the content of the queue. Answer: status, number of groups accepted. Tested |
| `0x5006` | Raw RDS control | 2: mode, count | `sub_8F075B02`, only when tuned. Mode 0: pause, 1: repeat the queue continuously, 2: send it `count` times (1–62), 3: clear the queue. Mode 1 tested; mode 3 is refused (`0x0C`) while the groups are being sent |
| `0x5007` | Size of the RDS queue | none | `sub_8F075E7C`. Answer: status, 62 (constant). Works even when the FM is off. Tested |
| `0x5008` | RDS RadioText (RT) | 5 + n: mode (1 = start, 0 = stop), PI code (16 bits), program type ?, n, text (1–64 bytes) | `sub_8F075C8C`. Tested |
| `0x5009` | RDS Program Service name (PS) | 6 + 9 × n: mode (1 = start, 0 = stop), PI code (16 bits), program type ?, repeat count ? (1–15), n (1–12), n names of 9 bytes | `sub_8F075D4A`. Tested |

The frequency is set with the same command as the receiver, `0x5401` (dword, kHz): the answer is a command status event `0x10`, then a tune status event `0x01`.  
While raw groups are sent, the firmware sends the event `0x0E` (2 bytes: 0, 62), built by `sub_8F077D08`, each time the queue has been sent.

Diagnostic commands useful with the transmitter (all refused with `0x0C` when the FM is off):

| Opcode | Command | Parameters | Firmware |
|--------|---------|------------|----------|
| `0xFC04` | **Read a FM register of the WCN3660** | 2: register (16 bits) | `sub_8F0748B2` → SSBI read `sub_8F075EC4`. Answer: status, value (8 bits). Tested |
| `0xFC05` | Write a FM register of the WCN3660 | 3: register (16 bits), value | `sub_8F07491C` → SSBI write `sub_8F075F38`. Not tested |
| `0xFC08` | `SetToneGenerator` | 1: tone (0 = none, 1–7) | `sub_8F075E3E` → `sub_8F06FDBA`: stops the audio stream and fills the 960-byte audio buffer with a built-in waveform. Tested |

### Receiver capabilities

From the firmware, [qcfmminiport.dll](../libraries/qcfmminiport.md) and tests on two phones (no datasheet of the WCN3660 was used):

| Capability | Value | Source |
|------------|-------|--------|
| Frequency range | 87.5–108.0 MHz | `sub_8F073FE2` (tune command `0x5401`) answers `0x12` outside this range, so most of the Japanese band (76–90 MHz) is out of reach. Tested: 76.0 and 87.45 MHz are refused; 108.05 MHz is accepted (the check has a step of 100 kHz) but the tune status event never comes |
| Tuning step | 50 kHz | `sub_8F06751E` converts the frequency to units of 50 kHz. Tested. Windows Phone uses 100 or 200 kHz, depending on the region (registry) |
| Tuning time | ~0.11 s | Measured between the command `0x5401` and the tune status event |
| RSSI | Steps of 1 dB, lowest value −114 dBm | Measured. The accuracy of the dBm values isn't known |
| Broadcast stations received | −111 to −92 dBm | Measured, headset plugged in. −111 dBm is only detected, not necessarily listenable: the real sensitivity isn't known |
| Channel width | ~150–200 kHz ? | Estimated from the width of the 96.0 MHz interference |
| Antenna | Headset cable | See [Antenna inputs](#antenna-inputs) |

Features tested on real stations, with a headset (one phone):

| Feature | Commands | Result |
|---------|----------|--------|
| Search | `0x4C0E` with 0, 1, direction (0 = up, 1 = down) | Stops on the next station (4 stations found, −96 to −107 dBm) in 1.3–2.5 s, and wraps at the end of the band |
| RDS groups | `0x4C12` with the mask `FFFFFFFF`, then 1 and 0 (dword, byte) | Event `0x08` for each group: 11.4 groups/s, the full rate of RDS, at −96 to −100 dBm |
| Station name (PS) | | Event `0x09` |
| RadioText (RT) | `0x4C13` with the mask `0xFF` | Event `0x0A`: the text received so far, sent again each time it grows. With the mask 0, the text can still be read from the raw groups (type 2A) |
| Alternative frequencies | | Event `0x0B`: current frequency (dword, kHz), PI code (16 bits), number of frequencies (byte), frequencies (dwords, kHz) |
| RDS counters | `0x5801` | Counts the groups received |

Not confirmed:

- Stereo: no stereo status event (`0x03`) was received with `0x4C06` = 0, 1, 1, 1. The signal may be too weak (−96 dBm at best), or the parameters wrong.
- Audio: the sound itself wasn't tested, nor the mute and the two de-emphasis settings (50 / 75 µs ?). The sound goes to the audio DSP.
- Signal quality thresholds of the search, notch filter used while a mobile data call is up, choice of the side of the local oscillator (HLSI), automatic switch to an alternative frequency.

Limits: the FM has one mode at a time, so it can't receive and transmit simultaneously, and the phone makes an interference at 96.0 MHz (see below).

### Antenna inputs

The FM receiver of the WCN3660 can use one of two antenna inputs, selected with the command `0x4C07` (`SetAntennaType` in [qcfmminiport.dll](../libraries/qcfmminiport.md#commands), 1 parameter byte: 0 or 1, otherwise error `0x12`). `sub_8F073F8E` stores it in the bit 6 of the FM register 9.

| Input | Use | On the Lumia 520 |
|-------|-----|------------------|
| 0 | **Headset cable** | Works: the broadcast stations are received with a headset, and disappear without it |
| 1 | Internal antenna of the phone, to use the FM without a headset ? | Probably not connected: nothing is received, with a headset (tested on one phone) or without (two phones) |

The use of the input 0 is confirmed by a test on two phones (RSSI in dBm, floor −114):

| Phone | Input | Headset | Station A − 100 kHz | Station A + 100 kHz | Station B | Station C | 95.9 MHz |
|-------|-------|---------|------|------|------|------|------|
| 1 | 0 | Yes | −99 | −98 | −94 | −93 | −108 |
| 1 | 0 | No | −114 | −114 | −114 | −114 | −108 |
| 2 | 0 | Yes | −95 | −96 | −92 | −97 | −107 |
| 2 | 0 | No | −114 | −114 | −114 | −114 | −108 |
| 1, 2 | 1 | No | −114 | −114 | −114 | −114 | −114 |

The signal at 95.9 MHz doesn't depend on the headset: it isn't a broadcast station but the edge of an **interference centred on 96.0 MHz**, very probably made by the phone itself. Scan in steps of 50 kHz, input 0, without headset (3 passes, ±1 dB):

| Phone | ≤ 95.85 MHz | 95.90 | 95.95 | 96.00 | 96.05 | ≥ 96.10 MHz |
|-------|------|------|------|------|------|------|
| 1 | −114 | −108 | −104 | −104 | −104 | −114 |
| 2 | −114 | −108 | −104 | −103 | −103 | −114 |

96.0 MHz is exactly 5 × 19.2 MHz, so it's probably the 5th harmonic of the 19.2 MHz clock (the only one in the FM band); the source itself wasn't identified. It isn't received on the input 1. A weak station near 96.0 MHz can be masked, and this frequency must be ignored when looking for stations or for a free channel.

The use of the input 1 is deduced from the similar "internal antenna" option of Qualcomm's FM software for Android (from memory, not checked); the firmware doesn't name the inputs. qcfmminiport.dll sends 0 when it's closed.

- The selection is kept when the FM is disabled and enabled again. If it's left on 1, the receiver is deaf: send `0x4C07` with 0 before using it.
- It's only for the receiver: in transmit mode `sub_8F067D20` stores the value but does nothing else with it. The transmitter should have its own output pin.

### Transmit mode

`sub_8F06C386` returns the FM mode (`byte_8F1D8B90`): 0 off, 1 receive, **2 transmit**. The transmitter has its own state machine (`fm_tx_state.c`, `determineDisMode_v2` — a wrong Diaphora name — sets the state): `TX_RADIO_OFF`, `TX_IDLE`, `TX_TUNING`, `TX_TUNED`, `TX_RAW`, `TX_RT`, `TX_PS`, `TX_RT_PS`, `TX_RT_RAW`, `TX_PS_RAW`, `TX_RT_PS_RAW`.

- `sub_8F072BE0` (no caller found, production test ?) has one setup function per mode (`v & 7`). The one of mode 2, `sub_8F072398`, programs the FM core registers `0x03180000`, `0x03180004`, `0x0318000C`, `0x03190000`, and optionally starts RDS with a built-in test text: `sub_8F068890("Qualcomm FM RDS Tx Radiotext Production Test:               0000", 8, 0x1234, 65)` (RDS group type ?, PI code `0x1234`, length 65). `sub_8F068890` splits the text into the RDS group buffers.
- Audio: `sub_8F06FE94` → `riva_audio_fm_tx_start(0, 960, 120)` sends the mailbox command `0x300` (`riva_mailbox_send_cmd`) with the addresses `0x031A0014` and `0x031A0018`: the audio DSP is asked to stream the sound to these FM core registers. `sub_8F06FDBA` calls `riva_audio_fm_tx_stop` when the mode is 2. The receive side has `riva_audio_fm_rx_stop` the same way.

So the firmware can send audio, and data through RDS: RadioText (64 characters), PS names (8 characters) and raw groups, about 1.2 kbit/s raw for RDS. With raw groups, about 6 of the 8 bytes of each group are free (11.4 groups/s), so roughly 70 bytes/s.

### Not used on the Lumia 520

- [qcfmminiport.dll](../libraries/qcfmminiport.md) only implements a receiver (`MiniportFmRxDevice`) and never sends an opcode of the group `0x14`.
- [qcfmtransport8930.sys](../drivers/qcfmtransport8930.md) forwards any packet to `APPS_FM` without checking it, so the transmit commands can be sent from user mode through `\\.\qcfmtransportdriver`, without any patch.

### Transmit test

Test of 2026-12-29 with two Lumia 520, one transmitting and the other receiving, driven by a small program that writes raw packets to `\\.\qcfmtransportdriver`. **The transmitter runs, but nothing was received by the other phone.**

What works:
- All the commands marked "Tested" above are accepted. Enable, disable, configuration, tune and tone were tested on both phones, the RDS commands (`0x5005`, `0x5006`, `0x5008`, `0x5009`) on one.
- The WCN3660 really switches to transmit. Its registers, read with `0xFC04` (transmit values from one phone, receive values from the other):

| Register | Transmit 94.5 MHz | Transmit 100.0 MHz | Receive 94.5 MHz | |
|----------|------|------|------|-|
| 259 | `D0` | `D0` | `EE` | Block enables ? |
| 316 | `FF` | `FF` | `80` | Written with 255 only in transmit mode (`sub_8F06EFF0`): output power ? |
| 371, 372 | `4B`, `12` | `4B`, `12` | `94`, `F5` | |
| 512, 523, 528 | `01` | `01` | `00` | Set by `sub_8F072F44`, transmit only |
| (360:359) − (362:361) | 242 | 195 | 239 | VCO counter: the oscillator runs and follows the frequency |

- The RDS encoder runs at the right speed: with 8 raw groups repeated, the event `0x0E` comes every ~0.7 s; 8 × 104 bits / 0.7 s ≈ 1 190 bit/s, the RDS rate being 1 187.5 bit/s.

What doesn't:

| Transmitter | Receiver | Result |
|-------------|----------|--------|
| Tone on 94.5 MHz | 94.3–94.7 MHz, before, during and after | RSSI always −114 dBm (the noise floor) |
| Tone on 94.5 MHz (phones swapped) | 87.5–107.9 MHz, steps of 200 kHz | Only the broadcast stations |
| RT, PS and raw RDS groups on 100.3 MHz | 100.3 MHz, RDS enabled | RSSI −114 dBm, no RDS event |

Both receivers work: they get the broadcast stations, down to −111 dBm. They must use the [antenna input](#antenna-inputs) 0.

In these first tests a headset (the antenna) was plugged into each phone, but the phones and the headsets weren't close to each other. The test was repeated on 88.5 MHz (a free channel) with the phones and the headsets side by side: tone, then raw RDS groups.

| Direction | Broadcast stations heard by the receiver | Result |
|-----------|------------------------------------------|--------|
| Phone 1 → phone 2 | 7 | Nothing: RSSI always −114 dBm within ±200 kHz, no new signal in the band (steps of 200 kHz), no RDS event |
| Phone 2 → phone 1 | 4 | Same |

Meanwhile the transmitter accepts every command and sends its `0x0E` events. So the FM transmitter can't be used to send data between two unmodified Lumia 520. The likely explanation is that the FM transmit output of the WCN3660 isn't connected on the board. This isn't proved: it would need a measurement on the pin of the chip.

> [!NOTE]
> - A pending read of `\\.\qcfmtransportdriver` can't be cancelled (see [qcfmtransport8930.sys](../drivers/qcfmtransport8930.md#smd-channel)). Before exiting, a program can send `0x5007`: its answer completes the read.
> - FM transmission is regulated: very low power only, in the countries that allow it, and on a free frequency.

## WLAN

| Prefix / file | |
|---------------|-|
| `hal*.c` (`halMsg_*`, `halBmu_*`, `halDpu_*`, `halPS_*`, `halRateTable.c`) | Hardware abstraction layer: the messages of the host driver, the MAC hardware |
| `wlan_qct_slm_*.c` | "SLM": station / AP / P2P management, power save, beacon handling, coexistence, packet filters, InNav (`wlan_qct_slm_innav_core.c`, positioning) |
| `mcc_*` | Multi-channel concurrency (station + P2P on two channels) |
| `PwrSave_*.c`, `NetWakeup_MatchPtrn.c`, `Bmps_RssiMonitor.c` | Power save offloads: ARP reply, IPv6 neighbour solicitation reply, wake-up patterns, RSSI monitoring |
| `wlan_srm*.c` | ? (state machine, "rm" / "cm") |
| `wlan_mtp.c`, `wlan_bal.c`, `wlan_pal.c` | Transport of the host messages (`WLAN_CTRL`), bus and platform abstraction |
| `phy*.c`, `HalPhy_Api.c`, `dpd_fxdpnt_SW_PRIMA.c`, `rf*` | PHY and RF calibration (RX DC offset, IQ, TX power, DPD). `PRIMA` is the name of the WLAN core |
| `ptt*.c` | Production test (PTT/FTM): packet generator, waveforms, NV tables, memory read/write (`pttDbgReadMemory`, `pttDbgWriteMemory`) |
| `wlan_sec_*` | Crypto helpers (RC4, AES key wrap, MIC, HMAC) |

### Debug messages

The WLAN code logs with `xx_msg_v3_const_2903(file, line, module, level, format, …)` (`0x8F020B0C`). The HAL uses the wrapper `xx_msg_v3_const_1534(pMac, level, format, …)` (`0x8F08A420`, module 4; level 255 = fatal error, stops the firmware). A message goes through two filters:

1. **Level mask of the module**: table `0x8F1D8530`, 5 bytes per module (mask, then the name). The message is kept if the bit `1 << level` is set. All the masks are `0x06` in the dump: only the levels 1 and 2 are kept.
2. **DIAG runtime mask of the SSID** (`msg_mask_tbl`, checked by `msg_send_prep`): all zeros in the dump, so nothing is sent. It's set by the DIAG commands `0x7D` / `0x4B 0x12 0x61`, or by the control message 11 (`diag_ctrl_update_msg_mask`).

| Module | Name | DIAG SSID |
|--------|------|-----------|
| 0 | MTP | 4507 |
| 1 | BAL | 4508 |
| 2 | SLM | 4509 |
| 3 | PAL | 4510 |
| 4 | HAL | 4511 |
| 5 | SRM | 4512 |

| Level | Prefix | DIAG mask bit |
|-------|--------|---------------|
| 1 | `F` | 0x10 |
| 2 | `E` | 0x08 |
| 3 | `W` | 0x04 |
| 4 | `I` | 0x02 |
| 5 | `IL` | 0x01 |

Messages of a scan:

| Function | Level | Message |
|----------|-------|---------|
| `halMsg_StartScan` | 4 | `StartScan (Channel = %d)` |
| `halPhy_ChangeChannel` | 4 | `(chId %d, band %d, cbState %d) --> (chId %d, band %d cbState %d)` |
| `halPhy_ChangeChannel` | 3 | `halPhySetChannel(channel %d, cbState %d)` |
| `halMsg_StartScanPostSetChan` | 2 | `Start scan Rsp: Mgmt Rate Index = %d, Power = %d` |
| `halMsg_StartScan`, `halMsg_StartScanPostSetChan` | 2 | `halPhy_ChangeChannel failed` |

The messages should be readable on a PC through the TCP transport of [qcdiagrouter8930.sys](../drivers/qcdiagrouter8930.md). Not tested.

### Dump commands

`halMsg_DumpCommandReq` handles the message `WLAN_HAL_DUMP_COMMAND_REQ`: a command number and 4 arguments. The table `halMenuDumpTable` (`0x8F1E6A60`, 103 entries of 12 bytes) gives the number, the help text and the function. The results are logged with the level 1. Some of them:

| Command | Help text |
|---------|-----------|
| 7 / 8 | `HAL:Read Register <address>` / `HAL:Write Register <address> <value>` |
| 9 | `HAL:Read Memory <address> <# of dwords> <1/2/4 block>` |
| 13 | `HAL:Enable log level <module> <level> <0/1>`: changes the level mask above, only caller of `sub_8F020BA6` |
| 242 | `dump halPhy regs` |

Some commands are stubs, for example 234 (`Tune RF Channel 1`) and 99 (`dump RSSI register values`). [qcwlan8930.sys](../drivers/qcwlan8930.md) contains `WDI_ProcessHALDumpCmdReq`, but no way to call it from user mode is known.

### 5 GHz support

The firmware contains the 5 GHz code: `rfInit` has [register lists](#wlan-register-lists) for the channels above 14, and the calibration cache `calTable` (`0x8F25FD24`, 736 DWORDs per band) has different non-zero values for the two bands in the dump. But the Lumia 520 has no factory TX power calibration for the 5 GHz channels and doesn't receive any 5 GHz network, see [qcwlan8930.sys](../drivers/qcwlan8930.md#5-ghz).

## Coexistence

`riva_cxm_*.c` (coexistence with the LTE modem: `riva_cxm_modem_*`, metrics `LTE_CxM_Metrics_*`), `CXM_INTERVAL_*` (time sharing between Wi-Fi and Bluetooth: `"CxM - End of BT_Interval-setting-up WLAN Interval"`), `PFAL_COEX_QTA.c` and `wlan_qct_slm_coex_*.c` on each side.

## WCN3660 (IRIS)

The registers used by the firmware are listed in [WCN3660](../components/wcn3660.md).

The WCN3660 (internal name "IRIS") is the RF transceiver of the 3 radios. **It has no firmware**: no code of the RIVA image sends code or a large block of data to it. The RIVA only writes its registers: settings per band and channel, and the results of the calibrations it runs. The biggest table written is `PFAL_RM_PVC_TABLE` (32 entries), and it goes to a register of the WCNSS (`0x034A00A4…`), not to the WCN3660. The only firmware update of the WCNSS, the Bluetooth RAM patch (`PFAL_SYS_writePatch`), patches the RIVA code.

### Identification

`WCN_UpdateRadioPhyVersion` reads the SSBI registers 1 (high byte) and 0 (low byte) of the Bluetooth path and stores the chip ID in `WCN_Hardware_Info` (`word_8F1FC256`). The firmware knows 6 versions of the chip (2 foundries):

| Version strings |
|-----------------|
| `Iris_TSMC_1.0`, `Iris_TSMC_1.1`, `Iris_TSMC_2.0`, `Iris_TSMC_3.0` |
| `Iris_GF_2.0`, `Iris_GF_3.0` (GlobalFoundries) |

The Lumia 520 of the dump has `Iris_GF_2.0`: the RAM contains `"WCN v2.0 RadioPhy vIris_GF_2.0 with 19.2MHz XO"`.

On the WLAN side, `rfFoundryVersion` reads `0x03000010` and keeps bits 8–11 (foundry), but the decompiled function always returns 2, so the branch `== 1` of `rfInit` is never taken ?

### Access paths

| Path | Registers | Used by |
|------|-----------|---------|
| Bluetooth SSBI controller: `0x03480000` command, `0x03480004` status / read data | 8-bit | `WCN_BT_SSBI_Access` (power on / off of the Bluetooth core, chip ID). `PFAL_RM_BT_SSBI_Access` → `BT_SSBI_Peek` / `BT_SSBI_Poke`, called by `PFAL_RM_radioInit`, `PFAL_RM_radioDeInit`, `PFAL_RM_progRegInit`, `PFAL_RM_programRegs`, `PFAL_RM_Platform_Config`, `PFAL_RM_setTxLUT`, `PFAL_RM_runMosCal`, `PFAL_RM_temperaturePeriodicCalibration`, `VFC_Start`, and the [vendor HCI command](#hci-vendor-specific-commands) `0x0C` |
| FM SSBI controller: `0x031C0000` command, `0x031C0004` status / read data | 8-bit | `WCN_FM_SSBI_Write` (2 callers), `WCN_FM_SSBI_Read` (no caller); the FM code logs `PFAL_FM_SSBI_Read/Write` errors |
| WLAN window `0x03000000–0x03001FFF` | 16-bit values | `palWriteRegister` / `palReadRegister`, about 1,000 calls: `rfInit` and its lists, `rfTxXOfn_*` (XO), `calUtils_trigger_rfic_cal`, `calUtils_write_iq_coef` / `calUtils_read_iq_coef`, `phyHkDacTxLo_cal_restore`, `calUtils_setup_iris_cal_mode` |

SSBI command word (written to the command register):

| Bits | |
|------|-|
| 24 | 1 = read |
| 8–22 | Register address |
| 0–7 | Data (write) |

Status register: bit 25 = transfer in progress (checked before the write: "'In Progress' on initial check"), bit 26 = denied, bit 27 = done. The functions poll up to 100,000 times (then "timeout"). For a read, the data is the low byte of the status register.

### WLAN register lists

`rfInit(…, channel, width)` writes a fixed list of registers chosen by the band (channel < 14: 2.4 GHz, > 14: 5 GHz) and the channel width (20, 40 or 80 MHz): `sub_8F0DA074` (common part, starts with `0x03000000 = 0x8000` and a 6 ms wait: reset ?), then `sub_8F0DA262` / `sub_8F0DA2BA` (band), then one of `sub_8F0DA30C`, `sub_8F0DA710`, `sub_8F0DA8AC`, `sub_8F0DAA42`, `sub_8F0DAD8E`, `sub_8F0DAF34` (band × width). Each list is a sequence of `palWriteRegister(address, value)` with constants. The 80 MHz lists exist although the WCN3660 is an 802.11n chip (code shared with later chips ?).

## Software components

Grouped from the source file names found in the strings:

| Group | Files (examples) |
|-------|------------------|
| Boot, OS | `boot_exception_c_handlers.c`, `tmc.c`, `dog.c`, `err.c`, `err_inject_crash.c`, `memheap.c`, `amssheap.c`, `stack_protect.c`, `tramp*.c` (interrupts, QGIC, GPIO), `sys_m.c` |
| DAL | `DALModEnv.c`, `DalTF.c`, `ClockLegacy.c`, `Core*.c` |
| Power | `npa*.c`, `sleep*.c`, `lpr_definition_{cxo,pxo,rpm,vdd_dig}.c`, `spm.c`, `DalRPM*.c`, `RPM*.c`, `riva_pm*.c`, `pm_wcn_proc_npa.c`, `CLpr*.cpp` |
| Inter-processor | `smem*.c`, `smsm*.c`, `smd_*.c`, `smdl_dal.c`, `spinlock*.c`, `smd_loopback_*.c` |
| Diagnostics | `diag*.c`, `msg.c`, `event.c`, `ULogCore*.c`, `dsm*.c` |
| Bluetooth / FM | see [Bluetooth controller](#bluetooth-controller) and [FM](#fm) |
| WLAN | see [WLAN](#wlan) |
| Coexistence | see [Coexistence](#coexistence) |
| Tests | `wlan_hal_unit_test.c`, `phy_unit_test.c`, `mproc_daltf_spinlock_test.c`, `services_daltf_legacy_time_tests.c`, `[RIVA]TestDalsys…` strings |

## Not known

- The module 3 of `WCN_Main`.
- The registers at `0x03100000` and `0x03900000`.
- Whether the FM transmit output of the WCN3660 is connected on the board of the Lumia 520: nothing is received from it, even side by side (see [Transmit test](#transmit-test)).
- How the WLAN window `0x03000000–0x03001FFF` reaches the WCN3660 (16-bit registers, so not the 8-bit SSBI used by Bluetooth and FM ?).
- The meaning of most of the vendor specific HCI sub-commands, and the WLAN messages of the host driver (only the handlers are named).
- Whether the RAM patch mechanism of the Bluetooth controller (`PFAL_SYS_writePatch` through the NVM access command) is used by the Windows driver.
