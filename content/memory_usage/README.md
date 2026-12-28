# Memory usage (Windows Phone 8.1)

Consumers of the 512 MB of RAM of the Lumia 520, measured on a phone showing no opened application, with a few additional services installed (SSH server, ...).

- **116.6 MB** are reserved: this memory is never given to Windows.
- **239.9 MB** are used by Windows, its drivers, services and applications.
- **155.5 MB** are available for the applications.

The consumers under 7 MB are grouped. `?` = not confirmed. The usage of Windows changes over time: these values are a snapshot (2026-12-27).

| Consumer | MB | % | Type | Comment |
|----------|---:|--:|------|---------|
| Available memory | 155.5 | 30.4 | Windows | Almost only standby cache: content of files kept in RAM, and released when an application needs memory. Less than 1 MB is really empty |
| Modem (AMSS) | 74.0 | 14.5 | Reserved | [Software](../amss/software/README.md) (68 MB) and [firmware](../amss/firmware/README.md) (6 MB) images, 0x89000000–0x8DA00000 |
| Code of the applications and libraries | 65.3 | 12.8 | Windows | 575 EXE and DLL files, each one under 3 MB. The largest: `coreclr.dll` (2.3 MB), `qca3xxcompiler8930.dll` (1.9 MB), `mscorlib.ni.dll` (1.9 MB). 55 % is in files used by only one process |
| Private memory of the other processes | 37.9 | 7.4 | Windows | About 50 processes, each one under 3 MB. The largest: `HeadlessHost.exe` (2.9 MB). The 20 `svchost.exe` use 24 MB |
| Nonpaged pool | 26.7 | 5.2 | Windows | Data of the kernel and of the drivers which must stay in RAM |
| Images of the drivers | 23.0 | 4.5 | Windows | 188 drivers, each one under 3 MB. The largest: [qccamavs8930.sys](../drivers/qccamavs8930.md) (2.0 MB), `QCWLAN8930.sys` (1.9 MB), `Ntfs.sys` (1.4 MB), `tcpip.sys` (1.3 MB) |
| Paged pool | 20.9 | 4.1 | Windows | Part of the pool present in RAM. The registry is its main user |
| Audio DSP (ADSP) | 18.0 | 3.5 | Reserved | [Firmware](../adsp_firmware/README.md) at 0x8DA00000 |
| Private memory of `starthost.exe` | 11.0 | 2.1 | Windows | Start screen |
| File system metadata cache | 10.2 | 2.0 | Windows |  |
| Private memory of `MobileUI.exe` | 9.8 | 1.9 | Windows | Shell |
| Run-time buffers of the drivers | 8.7 | 1.7 | Windows | 1.8 MB for the audio: [QCOMAVSDecoder.sys](../drivers/qcomavsdecoder.md#buffers), [QCOMAVSEncoder.sys](../drivers/qcomavsencoder.md#buffers) and [qcq6ad8930.sys](../drivers/qcq6ad8930.md#shared-memory) (matched by size). Two buffers of 2 MB: [qc8x60aud.sys](../drivers/qc8x60aud.md) ? |
| Wi-Fi / Bluetooth processor (WCNSS) | 8.0 | 1.6 | Reserved | [Firmware](../wcnss_firmware/README.md) at 0x8F000000 (uses 7 MB) |
| [Other reserved memory](#other-reserved-memory) | 16.6 | 3.2 | Reserved | Consumers under 7 MB |
| [Other Windows memory](#other-windows-memory) | 26.5 | 5.2 | Windows | Consumers under 7 MB |
| **Total** | **512.0** | **100** | | |

## Other reserved memory

See [Physical Memory Mapping](../memory/README.md#main-memory-sdram) for the addresses.

| Consumer | MB | Comment |
|----------|---:|---------|
| UEFI frame buffer | 4.0 | 0x80400000 |
| Modem remote file system (RMTFS) buffer ? | 3.0 | 0x8FB00000, [qcremotefs8930.sys](../drivers/qcremotefs8930.md#shared-memory-buffer) |
| Shared memory (SMEM) | 2.0 | 0x80000000, [qcsmem8930.sys](../drivers/qcsmem8930.md#memory-resources) |
| Several smaller areas | 7.6 | TrustZone buffers and ACPI / boot data (0x80200000, 0x81400000), 2 MB not identified at 0x88E00000, small areas at the end of the RAM |
| **Total** | **16.6** | |

## Other Windows memory

| Consumer | MB | Comment |
|----------|---:|---------|
| Page tables | 4.9 |  |
| Shared memory between processes | 4.7 | Sections backed by the page file |
| Mapped data files | 4.3 | Font cache, `locale.nls`, ... |
| Page type 12 | 3.3 | Not identified. Page frame database ? |
| Modified pages | 3.3 | Waiting to be written to the eMMC |
| Pages locked by drivers | 2.8 |  |
| Kernel stacks | 2.6 |  |
| Session memory and pages in transition | 0.4 |  |
| **Total** | **26.5** | |

## Method

- Reserved memory: gaps between the ranges of `HKEY_LOCAL_MACHINE\HARDWARE\RESOURCEMAP\System Resources\Physical Memory`, compared with the [Physical Memory Mapping](../memory/README.md#main-memory-sdram).
- Windows memory: type of each of the 101225 physical pages, given by `NtQuerySystemInformation` (class 79 `SystemSuperfetchInformation`, request 6 `SuperfetchPfnQuery`).
- Processes: private working sets given by `NtQuerySystemInformation` (class 5), measured a few minutes before the pages.
- Libraries: pages present in the working sets (`NtQueryVirtualMemory`, class 4), a page shared by several processes being counted once. This finds 98 % of the code pages.
- Drivers: virtual address of the pages compared with the list of the loaded modules (`NtQuerySystemInformation`, class 11).
