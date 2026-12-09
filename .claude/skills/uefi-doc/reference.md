# UEFI reference for decoding the decompilation (ARM32, 4-byte pointers)

Hex-Rays shows table calls as `*((int (**)(...))off_X + N)` (N = index of 4-byte slots) or as
`(char *)off_X + (unsigned)&word_28[4]` (the offset is the *address* of the fake symbol:
`word_28[4]` = 0x28 + 2·4 = 0x30, `byte_40[24]` = 0x58, `&off_AC` = 0xAC). Convert to a byte
offset, then look it up below. When in doubt, read the `LDR Rx, [Ry,#imm]` in the disassembly.

## Globals set by the library constructors

| Global | Set from | Meaning |
|--------|----------|---------|
| `gImageHandle` | entry `R0` | image handle |
| `gST` | entry `R1` | `EFI_SYSTEM_TABLE` |
| `gBS` | `gST + 0x3C` | boot services |
| `gRT` | `gST + 0x38` | runtime services |

`EFI_SYSTEM_TABLE`: 0x18 FirmwareVendor, 0x1C FirmwareRevision, 0x20 ConsoleInHandle, 0x24 ConIn,
0x28 ConsoleOutHandle, 0x2C ConOut, 0x30 StandardErrorHandle, 0x34 StdErr, 0x38 RuntimeServices,
0x3C BootServices, 0x40 NumberOfTableEntries, 0x44 ConfigurationTable.

## EFI_BOOT_SERVICES (gBS)

| Off | Slot | Function | | Off | Slot | Function |
|----:|-----:|----------|-|----:|-----:|----------|
| 0x18 | 6 | RaiseTPL | | 0x78 | 30 | Exit |
| 0x1C | 7 | RestoreTPL | | 0x7C | 31 | UnloadImage |
| 0x20 | 8 | AllocatePages | | 0x80 | 32 | ExitBootServices |
| 0x24 | 9 | FreePages | | 0x84 | 33 | GetNextMonotonicCount |
| 0x28 | 10 | GetMemoryMap | | 0x88 | 34 | Stall (µs) |
| 0x2C | 11 | AllocatePool | | 0x8C | 35 | SetWatchdogTimer (s) |
| 0x30 | 12 | FreePool | | 0x90 | 36 | ConnectController |
| 0x34 | 13 | CreateEvent | | 0x94 | 37 | DisconnectController |
| 0x38 | 14 | SetTimer (100 ns units) | | 0x98 | 38 | OpenProtocol |
| 0x3C | 15 | WaitForEvent | | 0x9C | 39 | CloseProtocol |
| 0x40 | 16 | SignalEvent | | 0xA0 | 40 | OpenProtocolInformation |
| 0x44 | 17 | CloseEvent | | 0xA4 | 41 | ProtocolsPerHandle |
| 0x48 | 18 | CheckEvent | | 0xA8 | 42 | LocateHandleBuffer |
| 0x4C | 19 | InstallProtocolInterface | | 0xAC | 43 | LocateProtocol |
| 0x50 | 20 | ReinstallProtocolInterface | | 0xB0 | 44 | InstallMultipleProtocolInterfaces |
| 0x54 | 21 | UninstallProtocolInterface | | 0xB4 | 45 | UninstallMultipleProtocolInterfaces |
| 0x58 | 22 | HandleProtocol | | 0xB8 | 46 | CalculateCrc32 |
| 0x60 | 24 | RegisterProtocolNotify | | 0xBC | 47 | CopyMem |
| 0x64 | 25 | LocateHandle | | 0xC0 | 48 | SetMem |
| 0x68 | 26 | LocateDevicePath | | 0xC4 | 49 | CreateEventEx |
| 0x6C | 27 | InstallConfigurationTable | | | | |
| 0x70 | 28 | LoadImage | | | | |
| 0x74 | 29 | StartImage | | | | |

CreateEvent types: `0x80000000` EVT_TIMER, `0x200` EVT_NOTIFY_SIGNAL, `0x100` EVT_NOTIFY_WAIT,
`0x201` EVT_SIGNAL_EXIT_BOOT_SERVICES, `0x60000202` EVT_SIGNAL_VIRTUAL_ADDRESS_CHANGE.
TPL: 4 APPLICATION, 8 CALLBACK, 16 NOTIFY. SetTimer type: 0 cancel, 1 periodic, 2 relative
(`300000000` = 30 s, `10000000` = 1 s). LocateHandleBuffer search type: 0 AllHandles, 1 ByRegisterNotify, 2 ByProtocol.

## EFI_RUNTIME_SERVICES (gRT)

| Off | Slot | Function |
|----:|-----:|----------|
| 0x18 | 6 | GetTime |
| 0x1C | 7 | SetTime |
| 0x20 | 8 | GetWakeupTime |
| 0x24 | 9 | SetWakeupTime |
| 0x28 | 10 | SetVirtualAddressMap |
| 0x2C | 11 | ConvertPointer |
| 0x30 | 12 | GetVariable(Name, Guid, *Attr, *Size, Data) |
| 0x34 | 13 | GetNextVariableName |
| 0x38 | 14 | SetVariable(Name, Guid, Attr, Size, Data) |
| 0x3C | 15 | GetNextHighMonotonicCount |
| 0x40 | 16 | ResetSystem(Type, Status, Size, Data) — 0 Cold, 1 Warm, 2 Shutdown |
| 0x44 | 17 | UpdateCapsule |
| 0x48 | 18 | QueryCapsuleCapabilities |
| 0x4C | 19 | QueryVariableInfo |

Variable attributes: 1 NON_VOLATILE, 2 BOOTSERVICE_ACCESS, 4 RUNTIME_ACCESS (7 = all three),
0x20 TIME_BASED_AUTHENTICATED_WRITE_ACCESS, 0x40 APPEND_WRITE.

## EFI_STATUS (32-bit)

`0x80000000 | n`: 1 LOAD_ERROR, 2 INVALID_PARAMETER, 3 UNSUPPORTED, 4 BAD_BUFFER_SIZE,
5 BUFFER_TOO_SMALL, 6 NOT_READY, 7 DEVICE_ERROR, 8 WRITE_PROTECTED, 9 OUT_OF_RESOURCES,
10 VOLUME_CORRUPTED, 11 VOLUME_FULL, 12 NO_MEDIA, 13 MEDIA_CHANGED, 14 NOT_FOUND,
15 ACCESS_DENIED, 16 NO_RESPONSE, 17 NO_MAPPING, 18 TIMEOUT, 19 NOT_STARTED, 20 ALREADY_STARTED,
21 ABORTED, 26 SECURITY_VIOLATION. Hex-Rays prints them signed: `-2147483634` = `0x8000000E` NOT_FOUND.

## Common protocols

`EFI_BLOCK_IO_PROTOCOL`: 0x00 Revision (8), 0x08 Media, 0x0C Reset, 0x10 ReadBlocks(This, MediaId,
Lba (8, in R2:R3), BufferSize, Buffer), 0x14 WriteBlocks, 0x18 FlushBlocks.
`EFI_BLOCK_IO_MEDIA`: 0x00 MediaId, 0x04 RemovableMedia, 0x05 MediaPresent, 0x06 LogicalPartition,
0x07 ReadOnly, 0x08 WriteCaching, 0x0C BlockSize, 0x10 IoAlign, 0x18 LastBlock (8).
On the Lumia 520 the eMMC user area has MediaId `0x636D6D65` (`"emmc"`).

`EFI_USBFN_IO_PROTOCOL` (from `UsbfnDxe`): 0x00 Revision, 0x04 DetectPort, 0x08
ConfigureEnableEndpoints, 0x0C GetEndpointMaxPacketSize, 0x10 GetDeviceInfo, 0x14
GetVendorIdProductId, 0x18 AbortTransfer, 0x1C GetEndpointStallState, 0x20 SetEndpointStallState,
0x24 EventHandler, 0x28 Transfer, 0x2C GetMaxTransferSize, 0x30 AllocateTransferBuffer, 0x34
FreeTransferBuffer, 0x38 StartController, 0x3C StopController, 0x40 SetEndpointPolicy, 0x44
GetEndpointPolicy.
`EFI_USBFN_MESSAGE` (EventHandler): 0 None, 1 SetupPacket, 2 EndpointStatusChangedRx,
3 EndpointStatusChangedTx, 4 BusEventDetach, 5 BusEventAttach, 6 BusEventReset, 7 BusEventSuspend,
8 BusEventResume, 9 BusEventSpeed.
`EFI_USBFN_PORT_TYPE`: 0 Unknown, 1 StandardDownstream (PC), 2 ChargingDownstream,
3 DedicatedCharging (wall charger), 4 InvalidDedicatedCharging.

`EFI_SIMPLE_FILE_SYSTEM_PROTOCOL`: 0x08 OpenVolume. `EFI_FILE_PROTOCOL`: 0x08 Open(This, *New,
Name, Mode (8), Attributes (8)), 0x0C Close, 0x10 Delete, 0x14 Read, 0x18 Write, 0x1C GetPosition,
0x20 SetPosition, 0x24 GetInfo, 0x28 SetInfo, 0x2C Flush. Mode: 1 READ, 2 WRITE,
`0x8000000000000000` CREATE.

`EFI_GRAPHICS_OUTPUT_PROTOCOL`: 0x00 QueryMode, 0x04 SetMode, 0x08 Blt, 0x0C Mode.

## EDK2 libraries usually linked in (don't document them)

`BaseLib`, `BasePrintLib`, `BaseMemoryLib*`, `UefiLib`, `UefiDevicePathLib`, `DxeHobLib`,
`UefiRuntimeLib`, `MemoryAllocationLib`, `DebugLib` (QcomPkg), and the `EmbeddedPkg` `EfiFileLib`
(`EfiOpen`: paths `fsN:\file` = Nth `SIMPLE_FILE_SYSTEM` handle, `fvN:Name` = file `Name` of the
Nth firmware volume, `blkN:`, `aN:` memory, `lN:` load file, `tftp:`). Its `ASSERT` strings give
the source paths; the module's own source file is the one under `<Vendor>Pkg\<Module>\`.

The Qualcomm `DebugLib` gate (`DebugPrintEnabled`-like function) on the documented retail modules
always returns 0: the log strings are in the binary but never printed. Check it once per module.

## TrustZone (SCM) calls

Legacy Qualcomm SCM: `SMC #0` with `R0` = 1, `R2` = physical address of a command buffer
`{len, buf_offset, resp_hdr_offset, id, payload…}`, repeated while `R0` > 0 (interrupted). The
response header (at `resp_hdr_offset`) is `{len, buf_offset, is_complete}`. Map `id` to the
handler with the table "Registered handlers" of `content/boot/tz.md`
(`0x3F401` = `tzbsp_tzos_smc`, forwarded to the secure OS / a QSEE application).
