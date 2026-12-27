## WlanCountrySvc.exe

WLAN country service (`WlanCountrySvc`): a Win32 service that sets the Wi-Fi regulatory domain to the country of the mobile network the phone is registered on.  
It's a small service (86 functions, most of them CRT and ETW code). It gets the MCC (Mobile Country Code) of the serving network from the "oemCellular" COM object of the radio stack, converts it to a 2-letter ISO 3166 country code with a built-in table, and sends it to [WlanProxyDriver.sys](../drivers/wlanproxydriver.md) (`\\.\WlanProxy`) with [IOCTL 0x122058](#ioctl-0x122058). The driver then forwards it to the Wi-Fi miniport [qcwlan8930.sys](../drivers/qcwlan8930.md#ioctl-0x122058). In flight mode it sends the "world" code `XX`, and it sends the last country code again each time a WLAN interface arrives ([WLANAPI.DLL](../libraries/wlanapi.md) notification).  
The PDB path is `E:\build_e\subtask\4B9F4CFE_98\output\wlancountry\fre\WlanCountrySvc.pdb`, the same "wlancountry" component as WlanProxyDriver.sys.

Location on the phone: `C:\Windows\System32\WlanCountrySvc.exe` ? (extracted with WLANAPI.DLL, WLANSVC.DLL and the other WLAN binaries, see [WLANAPI.DLL](../libraries/wlanapi.md)).  

### Imports

| DLL | Functions |
|-----|-----------|
| [wlanapi.dll](../libraries/wlanapi.md) | `WlanOpenHandle`, `WlanRegisterNotification`, `WlanCloseHandle` |
| api-ms-win-core-com-l1-1-0.dll | `CoInitializeEx`, `CoCreateInstanceFromApp`, `CoUninitialize` |
| api-ms-win-core-file-l1-2-0.dll | `CreateFileW` |
| api-ms-win-core-io-l1-1-1.dll | `DeviceIoControl` |
| api-ms-win-core-handle-l1-1-0.dll | `CloseHandle` |
| api-ms-win-core-errorhandling-l1-1-1.dll | `GetLastError` |
| api-ms-win-service-core-l1-1-1.dll | `StartServiceCtrlDispatcherW`, `SetServiceStatus` |
| api-ms-win-service-winsvc-l1-2-0.dll | `RegisterServiceCtrlHandlerW` |
| api-ms-win-core-synch-l1-2-0.dll | `CreateEventW`, `SetEvent`, `WaitForSingleObject`, `InitializeCriticalSection`, `EnterCriticalSection`, `LeaveCriticalSection`, `DeleteCriticalSection` |
| api-ms-win-eventing-provider-l1-1-0.dll | `EventRegister`, `EventWrite`, `EventUnregister` |
| MSVCR110.dll | `operator new`, `operator delete`, `memcmp`, `memset`, `strlen`, `__wgetmainargs`, `_initterm`, `_initterm_e`, `_amsg_exit`, `_exit`, `_cexit`, `exit`, … |
| api-ms-win-core-util-l1-1-0.dll | `EncodePointer`, `DecodePointer` |
| api-ms-win-core-profile-l1-1-0.dll | `QueryPerformanceCounter` |
| api-ms-win-core-processthreads-l1-1-1.dll | `GetCurrentThreadId` |
| api-ms-win-core-sysinfo-l1-2-0.dll | `GetSystemTimeAsFileTime`, `GetTickCount64` |

The CRT functions of MSVCR110.dll (except `operator new` / `delete`, `memcmp`, `memset`, `strlen`) and the last four DLLs are the standard Visual C++ startup and `/GS` security cookie code. There are no exports besides the entry point.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| `\\.\WlanProxy` ([WlanProxyDriver.sys](../drivers/wlanproxydriver.md)) | `CreateFileW`, `DeviceIoControl` | Sets the country code of the Wi-Fi driver, see [IOCTL 0x122058](#ioctl-0x122058) |
| COM server of CLSID `{9d27b916-4f17-4ee8-a71c-d84222993d64}` (DLL ?) | `CoCreateInstanceFromApp`, IID `{17ae6dc1-3723-4085-99ba-7160cdb8bfc1}` | "oemCellular" object: modem, power state (flight mode) and MCC notifications, see [Cellular listener](#cellular-listener). Also used by [ncsd.dll](../libraries/ncsd.md#readprlid) and [ngp_svc.exe](./ngp_svc.md#phone-state) |

No other file, process or registry value is used: there is no `LoadLibrary`, `CreateProcess` or `Reg*` call in the binary.

### Parameters

`wmain` is `sub_402158` (0x402158). It only looks at `argc` and always returns 0.

| Command line | Usage | Exit code | Started by |
|---|---|---|---|
| `WlanCountrySvc.exe` | No argument: calls `StartServiceCtrlDispatcherW` with the table {`L"WlanCountrySvc"`, `SvcMain` (`sub_4021A4`, 0x4021A4)}, see [Service](#service) | 0 | Service Control Manager |
| `WlanCountrySvc.exe <anything>` | Nothing done: the process exits at once | 0 | |

### Service

`SvcMain` (`sub_4021A4`):
1. Registers the [ETW provider](#etw) (`McGenEventRegister`), logs "SvcMain".
2. `RegisterServiceCtrlHandlerW(L"WlanCountrySvc", sub_402614)`. Failure → "RegisterServiceCtrlHandler failed", the ETW provider is unregistered and the function returns.
3. Service status (global at 0x405710): type `SERVICE_WIN32_OWN_PROCESS` (0x10), state `SERVICE_START_PENDING`, wait hint 1000 ms.
4. `sub_402294` (0x402294):
   1. `InitializeCriticalSection` (protects the current country code), `CreateEventW(NULL, manual reset, non-signaled, NULL)`: the stop event. Failure → "CreateEvent failed", `SERVICE_STOPPED` with the `GetLastError` code as `dwWin32ExitCode`.
   2. Reports `SERVICE_RUNNING` with `SERVICE_ACCEPT_STOP`.
   3. `sub_401E88`: [WLAN notification](#wlan-notification).
   4. `sub_401DE4`: creates the [cellular listener](#cellular-listener) ("RilListener::Register" on failure).
   5. `WaitForSingleObject(stop event, INFINITE)`.
   6. `sub_4023C8`: unregisters the WLAN notification (`WlanRegisterNotification(h, WLAN_NOTIFICATION_SOURCE_NONE, …)`), `WlanCloseHandle`, unregisters every COM callback and calls `CoUninitialize`, reports `SERVICE_STOPPED` ("SERVICE_STOPPED"), deletes the critical section, closes the event and unregisters the ETW provider.

The control handler `sub_402614` (0x402614) only handles `SERVICE_CONTROL_STOP` (1): it sets the stop event.

### Country code logic

Two globals hold the state: the current country code (2 bytes at 0x405758, under the critical section) and the flight mode flag (0x40575C).

| Event | Function | Action |
|-------|----------|--------|
| New MCC from the network | `sub_401554` (0x401554) | If the MCC is the same as the previous one, only an ETW event is written. Otherwise the MCC is looked up in the [MCC table](#mcc-table) (first match); not found → "Country code not found!" and `XX`. Then `sub_40251C`: if the 2 letters differ from the stored code they are stored, and the IOCTL is sent if flight mode is off |
| Entering flight mode (power state 1) | `sub_4012C4` → `sub_402498(1)` | Flight mode on, sends `XX` (the stored code is kept) |
| Exiting flight mode (power state 3) | `sub_4012C4` → `sub_402498(0)` | Flight mode off, sends the stored code again (`sub_4024BC`) if one was received |
| Other power state | `sub_4012C4` | ETW event with the value, nothing else |
| WLAN interface arrival | `sub_401F78` → `sub_4025FC` | If flight mode is off, sends the stored code again |

The country code is only sent with [IOCTL 0x122058](#ioctl-0x122058). The `DeviceIoControl` result is ignored.

### WLAN notification

`sub_401E88` (0x401E88):
1. `WlanOpenHandle(dwClientVersion = 2, NULL, &negotiated, &h)` (handle kept at 0x405748). Failure → "Opening WLAN handle failed".
2. `WlanRegisterNotification(h, WLAN_NOTIFICATION_SOURCE_ACM (8), bIgnoreDuplicate = TRUE, sub_401F78, NULL, NULL, NULL)`. Failure → "WlanRegisterNotification failed", handle closed.

The callback `sub_401F78` only reacts to `NotificationSource` = `WLAN_NOTIFICATION_SOURCE_ACM` with `NotificationCode` = 13 (`wlan_notification_acm_interface_arrival`): it logs the name of the code and sends the stored country code again (for example when Wi-Fi is turned on and the miniport has just started).

### Cellular listener

`sub_401DE4` creates a `CellularListener` object (0x20 bytes, vtable `off_4034E8`) and calls `CellularListener::Register` (`sub_40185C`) with the two callbacks `sub_402498` (power state) and `sub_40251C` (country code):

1. `CellularListener::InitializeOEMCellular` (`sub_401D28`): `CoInitializeEx(NULL, COINIT_MULTITHREADED)`, then `CoCreateInstanceFromApp(CLSID {9d27b916-4f17-4ee8-a71c-d84222993d64}, NULL, CLSCTX_INPROC_SERVER, NULL, 1, MULTI_QI {IID {17ae6dc1-3723-4085-99ba-7160cdb8bfc1}})`: the oemCellular interface, kept at object +0x08.
2. `CellularListener::RegisterForModemChanges` (`sub_401CC0`): oemCellular method +0x0C with the listener (registers the modem callback ?).

The COM callback objects are reference-counted and their `QueryInterface` only accepts `IUnknown`. Their method names come from the ETW strings:

| Object (vtable) | Methods (after `IUnknown`) | What it does |
|-----------------|----------------------------|--------------|
| `CellularListener` (`off_4034E8`) | `OnOemModemAdded` (`sub_401960`), `OnOemModemRemoved` (`sub_401AD0`), `OnOemModemExistenceDone` (`sub_401B1C`) | When a modem is added, creates the power-state listener and the CAN listener on it. When a modem is removed (or one is added after "existence done"), unregisters everything (`sub_401C14`) and registers again with oemCellular methods +0x10 then +0x0C |
| `PowerStateListener` (`off_403500`, 0x10 bytes) | `OnPowerState` ? (`sub_4012C4`) | Registered with modem method +0x1C (`ListerPowerState`, second argument 0), unregistered with method +0x20. Power state 1 = entering flight mode, 3 = exiting flight mode |
| `CanListener` (`off_403530`, 0x14 bytes) | `OnOemCanAdded` (`sub_401620`), `OnOemCanRemoved` (`sub_401704`), `OnOemCanDone` (`sub_401768`) | Registered with modem method +0x0C (`ListenCan`), unregistered with method +0x10. When a CAN (cellular access network ?) is added, creates the MCC listener on it |
| `MCCListener` (`off_403510`, 0x14 bytes) | `OnMcc` ? (`sub_401418`) | Registered with CAN method +0x0C (`ListenMCC`), unregistered with method +0x10. The second argument points to an object (first field) whose method +0x20 fills a 0x20-byte structure: if bit 1 of the DWORD at +0x04 is set, the DWORD at +0x0C is the MCC, passed to `sub_401554`; otherwise "MCC not available" |

At shutdown (`sub_4018CC`) the listener also calls oemCellular methods +0x14 and +0x18 (? release) before `CoUninitialize`. The COM server of the CLSID and the exact interface definitions aren't known.

### MCC table

241 entries of 4 bytes at 0x405018: MCC (WORD) followed by 2 ANSI letters (no terminator). The lookup stops at the first match, so the duplicate MCCs (340 = GP / MQ, 362 = AN ×3) always give the first code. Examples: 208 → `FR`, 234 / 235 → `GB`, 262 → `DE`, 310–316 → `US`, 404–406 → `IN`, 460 / 461 → `CN`. The last entry is MCC 1 → `BR` (test network ?). MCCs not in the table give `XX`.

### IOCTL 0x122058

This IOCTL is sent by WlanCountrySvc.exe (`sub_4010E0`, 0x4010E0) to [WlanProxyDriver.sys](../drivers/wlanproxydriver.md#ioctl-0x122058)

| Property | Value |
|----------|-------|
| Device | 0x12 |
| Function | 0x816 |
| Access | FILE_ANY_ACCESS |
| Method | METHOD_BUFFERED |

| Name | Device name | InputBuffer size | OutputBuffer Size |
|------|-------------|------------------|-------------------|
| Set the country code | \\.\WlanProxy | 2 | 0 (NULL) |

Inputbuffer:  
| Bytes | Value | Comment |
|-------|-------|---------|
| 00-01 | e.g. `46 52` | Country code from the [MCC table](#mcc-table) (`FR`), or `58 58` (`XX`) in flight mode or for an unknown MCC |

The device is opened for each request (`sub_401144`): `CreateFileW(L"\\\\.\\WlanProxy", GENERIC_READ | GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL)`, then closed after the IOCTL. Errors 2 ("WLAN driver handle not found") and 5 (`ERROR_ACCESS_DENIED`) have their own ETW message.

WlanProxyDriver.sys checks the input buffer length (2 to 4 bytes: the 2 bytes sent here are valid), checks that both letters are `A`–`Z` (`XX` passes), and forwards the 2 bytes to `\??\QcomWifi`. The missing output buffer doesn't matter.

### ETW

GUID of the ETW provider (manifest-based, `McGenEventRegister`):  
`{879bff2e-19ea-4aa3-a30d-54e7b6f8b1bf}`  

| Event id | Level | Content |
|----------|-------|---------|
| 1 | 2 (error) | Message and Win32 error code ("CreateFile failed", "Opening WLAN handle failed", "WlanRegisterNotification failed") |
| 2 | 2 | `CreateFileW` error message |
| 3 | 2 | Function name and failing HRESULT |
| 0x0B | 2 | New country code |
| 0x0C | 2 | Country code unchanged |
| 0x14 | 4 (info) | Trace message (function names, "Entering flight mode", "Exiting flight mode", "SERVICE_STOPPED", …) |
| 0x16 | 4 | New MCC |
| 0x17 | 4 | MCC unchanged |
