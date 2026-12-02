## WlanProxyDriver.sys

WLAN proxy driver: validates a country code (or a tx power cap) and forwards it to the Wi-Fi miniport.  
It's a tiny KMDF driver (5 functions of its own) with a single device interface and the symbolic link `\DosDevices\WlanProxy`. It accepts 2 IOCTLs, checks their buffer, then opens `\??\QcomWifi` ([qcwlan8930.sys](./qcwlan8930.md)) and sends it [IOCTL 0x122058](#ioctl-0x122058) with the same buffer.  
It doesn't keep any state and doesn't read any file. The build path of the PDB (`E:\build_e\subtask\4B9F4CFE_98\output\wlancountry\fre\WlanProxyDriver.pdb`) shows it belongs to the Microsoft "wlancountry" component (setting the Wi-Fi regulatory domain from the country the phone is in ?).  
Its user-mode client is [WlanCountrySvc.exe](../applications/wlancountrysvc.md), which sends it the country code of the mobile network (`XX` in flight mode).

Device name : none (unnamed FDO, no `WdfDeviceInitAssignName`)  
Symbolic link : `\DosDevices\WlanProxy`  

There's no parameters in the registry.  

GUID of the ETW provider (manifest-based, `McGenEventRegister`):  
`{8e8ec24e-5b62-481f-aa10-7919cbb0719d}`  

It communicates with the following devices:  
| Device | Driver | Comment |
|--------|--------|---------|
| \??\QcomWifi | [qcwlan8930.sys](./qcwlan8930.md) | [IOCTL 0x122058](#ioctl-0x122058) "Set the country code" |

It only imports `ntoskrnl.exe` (`ZwOpenFile`, `ZwDeviceIoControlFile`, `ZwClose`, ETW) and `WDFLDR.SYS`.

### WDF configuration

`DriverEntry` (0x406008) registers the ETW provider and calls `WdfDriverCreate` with `EvtDriverDeviceAdd` (0x405494) and `EvtDriverUnload` = `WlanProxyUnload` (0x4054A0, only unregisters the ETW provider).  
`EvtDriverDeviceAdd` jumps to `WlanProxyDeviceCreate` (0x405008):
- `WdfDeviceCreate` with a context `DEVICE_CONTEXT` (holds only the queue handle).
- `WdfDeviceCreateDeviceInterface` with the [interface GUID](#interface-guid).
- `WdfDeviceCreateSymbolicLink` `\DosDevices\WlanProxy`.
- One default **sequential** queue with only `EvtIoDeviceControl` (`EvtWdfIoQueueIoDeviceControl`, 0x405168).

No security descriptor is set by the driver (no `WdfDeviceInitAssignSDDLString`): the access rights come from the INF / device class.

### Processing of a request

`EvtWdfIoQueueIoDeviceControl` (0x405168):
1. `WdfRequestRetrieveInputBuffer(MinimumRequiredSize = InputBufferLength, &Buffer, &Length)`. Failure (e.g. empty input buffer) → the request is completed with that status. `Length` (the size of the input buffer) is the length used by the next steps.
2. Validation of the buffer depending on the IoControlCode (see below). Any other code → `STATUS_INVALID_DEVICE_REQUEST` (0xC0000010).
3. `WlanProxySendToQcomWifi` (0x405384): `ZwOpenFile("\??\QcomWifi", GENERIC_READ | GENERIC_WRITE, OBJ_CASE_INSENSITIVE | OBJ_KERNEL_HANDLE, ShareAccess = FILE_SHARE_READ | FILE_SHARE_WRITE, OpenOptions = 0)`, then `ZwDeviceIoControlFile(0x122058, InputBuffer = request buffer, InputBufferLength = Length, no OutputBuffer)`, then `ZwClose`.
4. The request is completed with the status of `ZwOpenFile` / `ZwDeviceIoControlFile`, with `BytesReturned` = 0.

> [!NOTE]
> Hex-Rays shows the length as the `OutputBufferLength` parameter of `EvtIoDeviceControl`, but that parameter is spilled to the stack slot `var_8` that is then passed as the `Length` output of `WdfRequestRetrieveInputBuffer`: every later read of `var_8` is the **input buffer length**. The OutputBufferLength of the request isn't used (e.g. `DeviceIoControl(h, 0x122058, buf, 2, NULL, 0, …)` as sent by [WlanCountrySvc.exe](../applications/wlancountrysvc.md#ioctl-0x122058) is valid).

A `ZwOpenFile` failure is traced (an extra event "STATUS_ACCESS_DENIED" for 0xC0000022). The handle is opened without `FILE_SYNCHRONOUS_IO_*` and without event: the driver relies on qcwlan8930.sys completing the IOCTL synchronously.

---

### IOCTL 0x122054

This IOCTL is processed by WlanProxyDriver.sys (`EvtWdfIoQueueIoDeviceControl`, 0x405168)

| Property | Value |
|----------|-------|
| Device | 0x12 |
| Function | 0x815 |
| Access | FILE_ANY_ACCESS |
| Method | METHOD_BUFFERED |

| Name | InputBuffer size | OutputBuffer Size |
|------|------------------|-------------------|
| Set the maximum tx power (TxPowerCap) | 1 | not used |

Inputbuffer:  
| Bytes | Value | Comment |
|-------|-------|---------|
| 00 | e.g. 0F | Maximum tx power (signed byte), must be > 0 |

Input buffer length ≠ 1 → `STATUS_INVALID_PARAMETER` (0xC000000D), event with the length. Value ≤ 0 → `STATUS_INVALID_PARAMETER` ("Non-positive TxPowerCap"). Otherwise the value is traced and the buffer is forwarded.

> [!NOTE]
> `WlanProxySendToQcomWifi` always sends **0x122058** (set the country code): the 1-byte tx power cap is forwarded to `hdd_setCountryCode` of qcwlan8930.sys instead of its [IOCTL 0x122054](./qcwlan8930.md#ioctl-0x122054) (`set_tx_power_cap`). This IOCTL therefore doesn't set the tx power (bug ?).

---

### IOCTL 0x122058

This IOCTL is processed by WlanProxyDriver.sys (`EvtWdfIoQueueIoDeviceControl`, 0x405168), and also sent by WlanProxyDriver.sys to [qcwlan8930.sys](./qcwlan8930.md#ioctl-0x122058)  
This IOCTL is sent to `\\.\WlanProxy` by [WlanCountrySvc.exe](../applications/wlancountrysvc.md#ioctl-0x122058) (InputBufferLength 2, no output buffer)

| Property | Value |
|----------|-------|
| Device | 0x12 |
| Function | 0x816 |
| Access | FILE_ANY_ACCESS |
| Method | METHOD_BUFFERED |

Received:  
| Name | InputBuffer size | OutputBuffer Size |
|------|------------------|-------------------|
| Set the country code | 2 to 4 | not used |

Sent:  
| Name | Device name | InputBuffer size | OutputBuffer Size |
|------|-------------|------------------|-------------------|
| Set the country code | \??\QcomWifi | Input buffer length of the received request (2 to 4; 1 for [IOCTL 0x122054](#ioctl-0x122054)) | 0 |

Inputbuffer:  
| Bytes | Value | Comment |
|-------|-------|---------|
| 00-01 | e.g. `46 52` | Country code, 2 ANSI upper-case letters `A`–`Z` (`FR`) |
| 02 | `49`, `4F` or `00` | Optional: `I` (indoor), `O` (outdoor) or 0 |
| 03 | ? | Optional, not checked |

`WlanProxyValidateCountryCode` (0x4052A4):
- Input buffer length not in 2..4 → `STATUS_INVALID_PARAMETER` (0xC000000D), event with the length.
- Byte 0 or 1 not in `A`–`Z` → `STATUS_INVALID_PARAMETER` ("Invalid characters in country code").
- Byte 2 present and not `I`, `O` or 0 → `STATUS_INVALID_PARAMETER` ("Country code not Indoor/Outdoor").

The format is the 3-character country string of IEEE 802.11d (`dot11CountryString`).

---

### Interface GUID

WlanProxy Interface Class GUID (`WdfDeviceCreateDeviceInterface`)  
`{f42db1a0-fc1b-4438-b6e9-be17d9bb34b4}`
