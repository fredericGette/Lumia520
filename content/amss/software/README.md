# AMSS software

The AMSS (Advanced Mobile Subscriber Software) is the modem of the MSM8930. It uses two images, that run on two different Hexagon (QDSP6) [processors](#processors), each with its own kernel:
- the **software** image ("Q6SW", this page): protocol stacks, SIM card, data services, GPS, IMS, and the QMI services used by Windows,
- the **firmware** image ("Q6FW"): signal processing of the radio, see [AMSS firmware](../firmware/README.md).

The software image is `qcdsp28930.mbn` (29,776,208 bytes), loaded by [qcpil8930.sys](../../drivers/qcpil8930.md) at the request of [qcamss8930.sys](../../drivers/qcamss8930.md) into the carve-out `0x89000000–0x8D400000` (see [Physical Memory Mapping](../../memory/README.md)).

The segments of `qcdsp28930.mbn` are encrypted, and TrustZone decrypts them in place at load. This page is about the decrypted image, read from the RAM of a running phone on 2026-12-28 with `wp81powertool --dump amss-sw`. The method is the one of [Dump the decrypted WCNSS firmware](../../wcnss_firmware_dump/README.md), with the same `TZ` patch. Unloading the modem stops the calls and the mobile data until the next reboot, but not the Wi-Fi.

Dump: `amss-sw.bin`, 68 MiB (`0x4400000` bytes, physical `0x89000000`), wrapped as an ELF by [`amss_bin2elf.py`](../tools/amss_bin2elf.py), with the program headers of `qcdsp28930.mbn`:

```
python amss_bin2elf.py amss-sw.bin 89000000 qcdsp28930.mbn AMSS-SW-decrypted.elf
```

The dump is not in this repository (Qualcomm proprietary code): make your own with the dump method.  
Disassembly: IDA, ELF Hexagon (QDSP6). The first analysis takes more than 30 minutes, and finds 134,893 functions. The image has no symbols.

> [!WARNING]
> The dump is the RAM of a modem that was running. It can contain private data (IMEI, SIM card identifiers, keys…): don't publish it.

Everything here comes from the program headers, the strings, the RAM content and a comparison with the sources of another modem. Most of the code has not been studied yet. A `?` marks a guess.

## Processors

The MSM8930 has three Hexagon (QDSP6) processors, two of them in the modem:

| Processor | Image | Kernel | Role | Control registers (QDSP6SS) | Watchdog interrupt | TrustZone id |
|-----------|-------|--------|------|-----------------------------|--------------------|--------------|
| Q6SW | AMSS software (this page) | BLAST `02.04.02.02.09` | Protocols, data, SIM card, GPS | `0x08900000` | 68 | 4 |
| Q6FW | [AMSS firmware](../firmware/README.md) | BLAST `02.04.02.02.00` | Signal processing of the radio | `0x08800000` | 67 | 5 |
| LPASS Q6 | [ADSP](../../adsp_firmware/README.md) | QuRT | Audio | `0x28800000` | | 1 |

The signal processing of the radio has very strict deadlines, and the protocol stacks are much larger but less urgent: with two processors, the protocols can't delay the radio (this is a deduction, not something found in the images).

Sources:
- The Linux kernel for this family of chips: [`devices-8960.c`](https://github.com/LineageOS/android_kernel_google_msm/blob/cm-14.1/arch/arm/mach-msm/devices-8960.c) declares three `pil_qdsp6v4` devices (`q6`, `modem_fw` and `modem`) with the addresses above, and [`board-8930.c`](https://github.com/LineageOS/android_kernel_google_msm/blob/cm-14.1/arch/arm/mach-msm/board-8930.c) uses the three for the MSM8930. `modem` depends on `modem_fw`: the firmware image is started first, as on Windows.
- [`modem-8960.c`](https://github.com/LineageOS/android_kernel_google_msm/blob/cm-14.1/arch/arm/mach-msm/modem-8960.c) has one watchdog register for each processor of the modem (`0x08882024` for Q6FW, `0x08982024` for Q6SW), and one interrupt. The interrupts are the same in [qcamss8930.sys](../../drivers/qcamss8930.md#crash-handling).
- In this image, the kernel uses the interrupt controller at `0x08990000` (`qdsp6ss_l2vic_*` variables), in the range of Q6SW.

### Function names

The image has no symbols. The names come from a comparison with a partial source tree of the modem of the MSM8909 (`MPSS.JO.2.0`, 2016). This tree has no linked image, and most of its libraries are empty, so [Diaphora](https://github.com/joxeankoret/diaphora) could not be used as for the [WCNSS](../../wcnss_firmware/README.md#function-names).

| Functions | Name | Origin | Reliability |
|-----------|------|--------|-------------|
| 5,923 | Real | [Log messages](#log-messages) aligned with those of the source file of the same name | Good: 81 % of the calls between these functions are also in the sources (0.2 % for random pairs) |
| 1,417 | Real | Call graph: function called by the same functions as in the sources | Guess: 88 % right (215 / 244) in a test with hidden names |
| 143 | Real | Position in a table of function pointers | 67 / 68 right in the same test |
| 130 | Real | QuRT library: identical code (108), or referenced by this code (22) | Very good |
| 10 | Real | Identified by hand (`memcpy`, `msg_send_3`…) | Good |
| 13,018 | `<source file>_sub_xxxx` | Only the source file is known, from the log messages | Good |
| About 114,000 | `sub_xxxx` | No name | |

The sources are more recent than the image, so a function can have been renamed, split or merged since. 488 variables have also been named, because they are used by the same functions as in the sources: these names are guesses.

Some functions called from everywhere:

| Address | Name | |
|---------|------|-|
| `0x89EB5AF0`, `0x89EB5A60`, `0x89EB5750`, `0x89EB5670` | `msg_send`, `msg_send_1`, `msg_send_2`, `msg_send_3` | Send a [log message](#log-messages) with 0 to 3 arguments |
| `0x89E53D20` | `err_Fatal_internal3` | Fatal error: called after each failed assertion |
| `0x89F82910` | `__stack_chk_fail` | Stack protector |
| `0x89DC33A0`, `0x89EA6430`, `0x89F83370` | `memcpy`, `memset`, `strlen` | |
| `0x89EB3C90`, `0x89EB38C0` | `modem_mem_alloc`, `modem_mem_free` | Heap of the modem |
| `0x89E4A7A0` | `dsmi_free_packet` | Frees a data packet (DSM) |
| `0x89FB3BB0`, `0x89FB3AB0` | `rex_set_timer`, `rex_clr_timer` | Timers of REX, the older Qualcomm API, here on top of the kernel |
| `0x8A436BE8` | `rrc_get_state` | State of the WCDMA RRC |
| `0x89E361F4` | `qmi_svc_put_result_tlv` | Adds the result to a QMI response |

## Version

| | |
|-|-|
| Build | `M8930B-AAAANAZM-2.0.242037`, `Apr 15 2014` `05:00:00` |
| Second build | `BAAAANAZQ20242037`, `Sep 30 2014` `14:45:41`: probably a rebuild by Nokia / Microsoft (?) |
| Build trees | `/local/mnt/workspace/CRMBuilds/M8930BAAAANAZM20242037.1_mpss_ecmdr_20140415_052400/…/modem_proc/…` and `E:/build_e/subtask/B7811D1A_34/modem_proc_WP1_0/modem_proc/…` |
| CDMA search library | `SRCH_LIBRARY:8930B-BAAAANAZQ-20242037-Apr 15 2014-05:29:51` |
| Operating system | BLAST, `BLAST Kernel ver.: 02.04.02.02.09`. It is an early version of QuRT, the system of the [ADSP](../../adsp_firmware/README.md): see [Kernel](#kernel) |

## Memory map

The image runs at the address where it is loaded (virtual = physical). The entry point is `0x89000000`.

| Address | Size | Access | Content |
|---------|------|--------|---------|
| `0x89000000–0x89100053` | 1 MB | RWX | BLAST kernel, its log (`0x89001008`) and its heap (`0x89010000`, `0x80000` bytes) |
| `0x89100060–0x89676E4F` | 5.5 MB | R-X | Code |
| `0x89676E50–0x89D965B7` | 7.1 MB | R-X | Code |
| `0x89DC0000–0x89DC3FFF` | 16 KB | R-X | Time critical code: scheduler and exceptions of the kernel, `memcpy` |
| `0x89E00000–0x8A68196F` | 8.5 MB | R-X | Code |
| `0x8A700000–0x8AC198D9` | 5.1 MB | R-- | Constants, strings |
| `0x8AC1B000–0x8C85383F` | 28.2 MB | RW- | Data (only the first `0xEE2A0` bytes are in the `.mbn`), then BSS |
| `0x8C854000–0x8C8676EF` | 78 KB | RW- | Data |
| `0x8C868000–0x8C88F94F` | 158 KB | R-- | Constants |
| `0x8C890000–0x8C892203` | 8.5 KB | | Hash segment of the `.mbn`. Overwritten at run time |
| `0x8C88F950–0x8CD78FFF` | 4.9 MB | RW- | No segment: RAM used at run time (heap ?), 1 MB of non-zero bytes |
| `0x8CD79000–0x8D3FFFFF` | 6.5 MB | | Zeros |

### Physical ranges mapped

The kernel logs its memory pools and its static mappings. Every range is mapped at the same virtual address.

| Pool | Physical ranges |
|------|-----------------|
| `DEFAULT_PHYSPOOL` | `0x89000000` (`0x4400000`) |
| `HWIO_POOL` | `0x14000000` (`0x1000000`), `0x01A00000` (`0x80000`) |
| `SHARED_EFS` | `0x8FB00000` (`0x300000`) |

| Address | Size | Use |
|---------|------|-----|
| `0x00100000`, `0x00200000` | `0x100000` each | RPM message RAM (`0x00108000`) in the first one, MPM (`MPM_*`) in the second one |
| `0x00300000`, `0x00400000`, `0x00500000`, `0x00600000`, `0x00C00000` | `0x4000` each | SSBI2 of the PMIC (`0x00300000`, `0x00500000`), and of a second PMIC arbiter (`PA2_SSBI2_CTL` at `0x00600000`, `PA2_SSBI2_CMD` at `0x00C00000`) |
| `0x00700000` | `0x10000` | Security controller / QFPROM |
| `0x00800000` | `0x4000` | TLMM (GPIO) |
| `0x00900000` | `0x4000` | Clock controller |
| `0x00A00000`, `0x00D00000` | `0x100000` each | DDR controllers (`EBI1_CH0_*`, `EBI1_CH1_*`) |
| `0x01000000`, `0x01100000`, `0x01200000`, `0x01300000`, `0x01400000`, `0x01500000` | `0x4000` each | SPDM (`SPDM_*`, the first two), hardware mutexes (`SFPB_MUTEX_MUTEX_REG0`, `0x01200604`), then the bus fabrics: system (`SFAB_*`), apps (`AFAB_*`) and Daytona (`DAY_*`) |
| `0x05200000` | `0x4000` | Bus fabric (`FABRIC_ID_REVISION_REG0`), the one of the multimedia subsystem ? |
| `0x08800000` | `0x100000` | Q6FW: control registers of the [processor](#processors) of the AMSS firmware |
| `0x08900000` | `0x100000` | Q6SW: control registers of the processor of this image. Interrupt controller at `0x08990000` |
| `0x08A00000` | `0x100000` | Modem subsystem: starts with the GPS / GNSS registers (`RC_CONTROL`, `RC_GPS_ON`) |
| `0x08B00000` | `0x20000` | Modem subsystem. `0x08B00000` = enable register of the two processors (`MSS_ENABLE`) |
| `0x08C00000` | `0x80000` | Modem subsystem: radio registers (`TQ0_ENABLE`, `RXFE_*`, `TX_*`) |
| `0x12400000` | `0x100000` | A2 BAM (`0x124C2000`, modem data, see [qcbamdmux8930.sys](../../drivers/qcbamdmux8930.md)) |
| `0x12500000`, `0x12540000` | `0x10000` each | USB controller (`0x12500000`) |
| `0x12560000` | `0x4000` | Crypto engine 2 |
| `0x16000000–0x166FFFFF` | `0x700000` | GSBI1–7 (serial buses) |
| `0x18360000` | `0x4000` | ? |
| `0x18500000` | `0x4000` | Crypto engine |
| `0x1A000000–0x1A2FFFFF` | `0x300000` | GSBI8–10 |
| `0x1A400000` | `0x4000` | TCSR (`TCSR_*`: interrupt and DMA multiplexers, fabric configuration) |
| `0x1A500000` | `0x1000` | Random number generator |
| `0x2A030000` | `0x10000` | System IMEM |
| `0x80000000` | `0x200000` | Shared memory (SMEM) |
| `0x8D980000` | `0x80000` | End of the carve-out of the [AMSS firmware](../firmware/README.md#memory-map): memory shared by the two images ? |
| `0x8F700000` | `0x100000` | ? |
| `0x8FB00000` | `0x300000` | `SHARED_EFS`: buffer of the remote file system (the modem EFS), see [qcremotefs8930.sys](../../drivers/qcremotefs8930.md#shared-memory-buffer) |

A mapping doesn't prove that the range is used. The names come from [Physical Memory Mapping](../../memory/README.md).

## Kernel

BLAST is an early version of QuRT: 108 functions of this image are identical, byte for byte, to functions of the QuRT library of the MSM8909 modem (the addresses in the instructions excepted). They are the kernel (`QURTK_*`), its API (`qurt_mutex_*`, `qurt_timer_*`, `qurt_tls_*`…) and `pthread`. The same is true for the [AMSS firmware](../firmware/README.md#start).

Some variables of the kernel, found with the relocations of this library:

| Address | Name |
|---------|------|
| `0x89000BE0` | `QURT_error_info` |
| `0x89003460` | `QURTK_MAX_HTHREADS` |
| `0x89003470` | `QURTK_thread_id_table` |
| `0x8900F994` | `QURTK_mmap_table_ptr` |
| `0x89090234` | `QURTK_MAX_THREADS` |
| `0x890925D0` | `QURTK_int_max` |
| `0x8AD087E0` | `QURTK_thread_objs` |
| `0x8C852800` | `pthread_id_table` |
| `0x8C863E94`, `0x8C863E98` | `heap_Base`, `heap_Limit` |

### Boot log

The kernel log is in RAM at `0x89001008`. Extract:

```
heap init: start 89010000 size 0x80000
space init ...
PT_ASID0 8900e000
Init memory pools...
0 name DEFAULT_PHYSPOOL pool 89003578
0 start 89000000 size 4400000
1 name HWIO_POOL pool 89003650
[…]
2 name SHARED_EFS pool 89003728
0 start 8fb00000 size 300000
mmap vaddr=8900000, paddr=8900000, size=100000, per=3, cache=4
[…]
BLAST kernel started
BLAST root task started
Started BLAST Timer Server
BLAST timer server started
BLAST Timer IST started
```

## Log messages

The code refers to 47,743 constant descriptors of log messages (for DIAG). They are the best guide in this image: each one gives the source file and the line. A descriptor is 16 bytes:

| Offset | Size | Content |
|--------|------|---------|
| 0x0 | 2 | Line number |
| 0x2 | 2 | Subsystem id (e.g. 5 = call manager, 3005 = WCDMA RRC, 3007 = LTE NAS) |
| 0x4 | 4 | Mask (level) |
| 0x8 | 4 | Address of the text, or hash of the text |
| 0xC | 4 | Address of the name of the source file |

For 10,201 of them, the text is not in the image, only its hash: the last 4 bytes (big-endian) of the MD5 of `<source file>:<text>`. Example: the MD5 of `smd_main.c:Unknown cmd %d ignored` ends with `0A2609D9`, and the descriptor contains `0x0A2609D9`. The build tree of the MSM8909 has the list of its messages (`msg_hash.txt`), which gives the text of 7,078 of them.

## Software components

From the source file names found in the strings (about 2,500 distinct names). The folders are relative to `modem_proc`.

| Component | Folder | Examples |
|-----------|--------|----------|
| GSM / GPRS | `modem/geran` | `gllc*.c`, `gpl1_*.c`, `gprs_pdu.c` |
| WCDMA | `modem/wcdma` | `rrc*.c`, `rlc*.c`, `macdlhs.c`, `mcalwcdma_*.c` |
| LTE | `modem/lte` | `lte_rrc_*.c`, `lte_pdcp_*.c`, `lte_rlc*.c`, `lte_mac_dl.c` |
| CDMA 1x / EV-DO | `modem/1x`, `modem/hdr` | `rxctraffic.c`, `txctraffic.c`, `hdr*.c` |
| NAS, call manager | `modem/nas`, `modem/mmode` | `emm_*.c`, `cb_*.c`, `cmxdbm.c` |
| Data | `modem/datamodem` | `ps_*.c`, `ds*.c`, `dhcp*.c`, `ds_rmnet_*.c` |
| A2 (data accelerator) | `modem/utils/a2` | `a2_*.c` |
| SIM card | `modem/uim` | `gsdi*.c`, `mmgsdi*.c`, `gstk*.c`, `estk*.c` |
| SMS, phone book | `modem/wms`, `modem/pbm` | `wmsmsg.c`, `qmi_pbm.c` |
| IMS | `modem/ims` | `qipcall*.c`, `qpSip*.cpp`, `ImsRegmanager_FwTask.cpp` |
| [GPS](#gps) | `modem/gps` | `aries_gpsdiag.c`, `lbs.c`, `tm_nmea.c` |
| RF drivers | `modem/rfa` | `rflte_*.c`, `rfc*.c`, `wtr1605*.c`, `ftm_*.c` |
| Security | `modem/sec`, `core/securemsm` | `secips*.c` (IPsec), `secssl*.c`, `sfs*.cpp`, `secx509*.c` |
| QMI services | several | `qmi_nas.c` (network), `qmi_voice.c`, `qmi_wms.c` (SMS), `qmi_pbm.c` (phone book), `qmi_pds.c` (position), `qmi_sar.c` |
| Push-to-talk (QChat) | `core/qcen`, `core/qcmed` | `qpm*.cpp`, `qtm*.cpp`, `qfp*.cpp` |
| Core services | `core` | `smd*.c`, `ipc_router_*.c`, `diag*.c`, `DalRPM*.c`, `npa*.c`, `dsm*.c`, `fs*.c` |

The [QMI services](../../drivers/qcqmux8930.md#services-of-the-modem) offered to Windows on the phone were listed: there are 21.

The code of a component can be present without being used: the image also contains LTE and CDMA code, but the Lumia 520 is a GSM / WCDMA phone.

### Nokia settings

The modem EFS has a folder for Nokia, `/nv/item_files/modem/nokia/`. Names found in the constants:

- `nokia_config_legacy_fast_dormancy_disable`
- `nokia_config_3gpp_rel8_fast_dormancy_disabled`
- `nokia_config_wcdma_bmc_disabled`
- `nokia_cfg_uim_lte_check_disabled`
- `nokia_config_hplmn_sea_algo_ts23122_compliant`

`nokia_config_au_emergency_call_enabled` was also seen in the run-time data.

## Factory test commands (FTM)

The image contains the factory test mode (FTM) of Qualcomm, used to calibrate and test the radio. The commands are DIAG requests of the subsystem 11 (`0x0B`). This section comes from the code only: no command was sent to the phone.

| Address | Content |
|---------|---------|
| `0x8AA56608` | DIAG registration table (first command, last command, function), with 17 entries: 0, 1, 2, 3, 7, 8, 9, 10, 11, 13, 16, 17, 21, 27, 32, 39, 45 |
| `0x89BEC3D0` | Function of all the entries: copies the request for the test task |
| `0x89F4CE50` | Dispatcher: calls the function of each technology. It tests the byte `0x8C859140` (1 = the modem is in factory test mode ?) |
| `0x89C00720` | GSM commands |

In the names of the MSM8909 sources, 2 = GSM, 17 = GSM extended, 13 = GSM bit error rate, 1 = WCDMA, 16 = WCDMA bit error rate.

### GSM commands

| Bytes | Value | Comment |
|-------|-------|---------|
| 00 | 4B | DIAG subsystem command |
| 01 | 0B | Subsystem: FTM |
| 02-03 | 02 00 | GSM |
| 04-05 | ? | Number of the command, see below |
| 06-… | ? | Parameters |

The function tests these numbers. The names come from the MSM8909 sources:

| Number | Name | Function | Use |
|--------|------|----------|-----|
| 2, 3 | `FTM_SET_TX_ON`, `FTM_SET_TX_OFF` | `0x89C00BC0` | Transmitter on / off |
| 7 | `FTM_SET_MODE` | `0x89C00360` | Band. In the MSM8909: 10 = GSM 900, 11 = GSM 1800, 12 = GSM 1900, 18 = GSM 850 |
| 8 | `FTM_SET_CHAN` | `0x89C00EC0` | Channel (16 bits at offset 06) |
| 11 | `FTM_GSM_CAPTURE_IQ` | ? | Capture of raw radio samples ? |
| 216 | `FTM_SET_TRANSMIT_CONT` | `0x89C02B20` | Continuous transmission: random data or tone |
| 217 | `FTM_SET_TRANSMIT_BURST` | `0x89C02A90` | Transmission of a number of bursts, or without end |
| 225 | `FTM_SET_RX_BURST` | `0x89C02CB0` | Starts or stops the reception |
| 230 | `FTM_GET_GSM_RSSI` | in `0x89C00720` | Signal strength. Waits 55 ms before the answer |

The other numbers tested (13, 58, 186, 231 to 234, 237, 240, 246, 247, 251, 252, 254) are mostly for the calibration.

Parameters of 216 and 217, at offset 08 (structure `ftm_tx_burst_type` of the MSM8909, the code reads the same offsets):

| Bytes | Comment |
|-------|---------|
| 08 | Slot number |
| 09-0A | Source of the data: 0 = random, 1 = tone, 2 = buffer (the code only reads the byte 09) |
| 0B | Training sequence (from the MSM8909, not seen in the code) |
| 0C-0F | Number of bursts |
| 10 | 1 = without end |

### Access from Windows

- The modem must be in factory test mode: DMS operating mode 2, see [qcshutdownsvc8930.exe](../../applications/qcshutdownsvc8930.md#diag-client). The normal service stops.
- The requests can come from a PC through [qcdiagrouter8930.sys](../../drivers/qcdiagrouter8930.md), or from a program of the phone through [qcdiagcsi8930.sys](../../drivers/qcdiagcsi8930.md) (?).

> [!WARNING]
> The commands 2, 216 and 217 can make the phone transmit without any network control, on frequencies licensed to the operators. Use them only over a cable with attenuators or in a shielded box. A continuous transmission may also overheat the power amplifier.

## GPS

The GPS receiver is a part of the modem: the WTR1605 receives the signal, and this image computes the position (folder `modem/gps`). This section comes from the strings and the source file names of the image. On the phone, only the reception of the satellites was tested, see [Qcgnss.sys](../../drivers/qcgnss.md).

| Capability | Found in the image |
|------------|--------------------|
| GPS and GLONASS | Search, tracking and decoding of both: `mc_*.c`, `cd_*.c`, and `mc_gloafc.c`, `mc_glodebits.c`, `cd_glodecode.c`, `cd_glosvcalc.c` for GLONASS |
| SBAS (correction satellites, e.g. WAAS and EGNOS) | `SBAS_SEARCH` (`0x8A8DF268`), choice of the satellite (`SBAS_Steer: …`), settings `qmi_pdsi_get_sbas_config` / `qmi_pdsi_set_sbas_config` |
| Galileo, BeiDou, QZSS | No string: probably not supported |
| Assistance by the network | SUPL (`tm_umts_up_supl.c`), RRLP for GSM (`tm_rrlp.c`), LPP for LTE (`tm_lpp.c`), IS-801 for CDMA (`tm_is801_*.c`) |
| Predicted orbits (XTRA) | `tm_xtra.c`. Servers: `http://xtra1.gpsonextra.net/xtra2.bin` (`0x8AB6BCA0`), also `xtra2` and `xtra3`. Time server: `time.gpsonextra.net` |
| Power saving (DPO) | The receiver is off a part of the time during the tracking: `DPO Active %d Enable %d Forced %d ActivityCount %lu` (`0x8A8E1376`) |
| Motion sensors | Heading filter that uses a gyroscope (`nf_heading_filter.c`, `nf_sensors_api.c`). Probably not used: the Lumia 520 has no gyroscope (?) |
| NMEA | `$GPGGA`, `$GPRMC`, `$GPGSV`, `$GLGSV`, `$GPGSA`, `$GNGSA`, `$GPVTG`, `$GNGNS` (`tm_nmea.c`) |

A capability can be in the image without being enabled on the Lumia 520. LPP and IS-801 are probably not used, because the phone has no LTE and no CDMA.

The image has the QMI position service (PDS, `qmi_pds.c`). Windows uses another one, QMI_LOC: [ngp_svc.exe](../../applications/ngp_svc.md#modem-gps) receives the positions, the GPS and GLONASS ephemerides and the geofence events from it, and answers the requests of the applications through [Qcgnss.sys](../../drivers/qcgnss.md). Its assistance data come from a Nokia server in HTTPS, not from SUPL.

## Without a SIM card

Checked on the phone, with [wp81Modem](https://github.com/fredericGette/wp81Modem) and [wp81Gps](https://github.com/fredericGette/wp81Gps). The modem works without a SIM card:
- its [operating mode](../../drivers/qcqmux8930.md#example-operating-mode-of-the-modem) is online,
- it finds a 3G cell and measures it, but it isn't registered: the [service is limited](../../drivers/qcqmux8930.md#example-network-state),
- it can [search the operators](../../drivers/qcqmux8930.md#example-network-scan),
- the [GPS](#gps) receives satellites.

## Not known

- If the factory test commands work on a retail phone, and the initialisation or calibration they need.
- The names of most of the functions (about 114,000 have none).
- The list of the threads and their role.
- The use of the ranges marked `?`.
- The protocol between the software and firmware images.
- The performance of the GPS (accuracy, sensitivity, update rate, number of channels), and which of its capabilities are enabled.

## See also

- [AMSS firmware](../firmware/README.md): the other image of the modem.
- [qcamss8930.sys](../../drivers/qcamss8930.md): loads the two images and handles the modem crashes.
- [qcqmux8930.sys](../../drivers/qcqmux8930.md), [qcipcrouter8930.sys](../../drivers/qcipcrouter8930.md): transport of the QMI messages.
- [ADSP (LPASS) firmware](../../adsp_firmware/README.md), [WCNSS (RIVA) firmware](../../wcnss_firmware/README.md): the other subsystems.
