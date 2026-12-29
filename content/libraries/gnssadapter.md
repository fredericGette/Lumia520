## GnssAdapter.dll

The adapter between the location service of Windows Phone 8.1 and the GPS driver: the only component of the location framework that sends IOCTLs to [Qcgnss.sys](../drivers/qcgnss.md).  
`GnssAdapter.dll` is an in-process COM server (94 208 bytes, 428 functions, C++ with ATL) with one class, `LocationGnssAdapter`. It shares the GPS between several position sessions, answers the assistance data requests of the GPS engine (time, position, XTRA files), gives the SUPL configuration of the operator to the engine, shows the dialog of the network-initiated location requests, and can delegate geofences to the hardware.  
It is loaded in the location service `lfsvc`. The binaries that contain the IIDs of its interfaces are `LocationPeGnss.dll` (positioning engine, `IGnssAdapter`) and `LocationGeofences.dll` (`IGnssAdapterGeofence`); they weren't analysed. The applications reach the service through [Geolocation.dll](./geolocation.md).

The function names come from the symbols of the DLL (`gnssadapter.pdb`). The names of the values (command types, notification types, triggers…) and of most of the IOCTLs come from the ETW manifest of the location framework, in the resources of `LocationServiceProviderResources.dll`. The names of the fields that are never traced come from `gnssdriver.h` (Windows 10) and are marked with "?" when the code doesn't confirm them.

Location on the phone: `C:\Windows\System32\GnssAdapter.dll`  

### Imports

| DLL | Functions |
|-----|-----------|
| api-ms-win-core-file-l1-2-1.dll | `CreateFileW` |
| api-ms-win-core-io-l1-1-1.dll | `DeviceIoControl`, `GetOverlappedResult`, `CancelIoEx` |
| api-ms-win-core-threadpool-l1-2-0.dll | `CreateThreadpoolIo`, `StartThreadpoolIo`, `CreateThreadpoolWait`, `SetThreadpoolWait`, `CreateThreadpoolTimer`, `SetThreadpoolTimer`, `TrySubmitThreadpoolCallback`, … |
| api-ms-win-core-com-l1-1-1.dll | `CoCreateInstance`, `CoInitializeEx`, `CoUninitialize`, `CoImpersonateClient`, `CoRevertToSelf`, `CreateStreamOnHGlobal`, `StringFromGUID2` |
| XmlLite.dll | `CreateXmlReader` |
| RPCRT4.dll | `RpcServerInqCallAttributesW` |
| api-ms-win-core-registry-l1-1-0.dll, l2-1-0.dll | `RegOpenKeyExW`, `RegQueryValueExW`, `RegQueryInfoKeyW`, `RegGetValueW`, `RegSetKeyValueW`, `RegCloseKey` |
| api-ms-win-core-libraryloader-l1-2-0.dll | `LoadLibraryExW`, `LoadStringW`, `FreeLibrary`, `GetModuleHandleExW` |
| api-ms-win-core-sysinfo-l1-2-2.dll | `GetSystemTimeAsFileTime`, `GetTickCount`, `GetTickCount64` |
| api-ms-win-core-handle-l1-1-0.dll | `DuplicateHandle`, `CloseHandle` |
| api-ms-win-core-synch-l1-2-0.dll | critical sections, `CreateEventW`, `SetEvent`, `WaitForSingleObject` |
| api-ms-win-core-processthreads-l1-1-2.dll | `OpenThreadToken`, `GetCurrentThread`, `GetCurrentProcess`, `GetCurrentProcessId` |
| api-ms-win-eventing-provider-l1-1-0.dll | `EventRegister`, `EventUnregister`, `EventWrite` |
| api-ms-win-core-localization-l1-2-1.dll | `FormatMessageW`, `GetThreadLocale`, `SetThreadLocale` |
| api-ms-win-core-string-l1-1-0.dll, l2-1-0.dll | `WideCharToMultiByte`, `CharNextW` |
| OLEAUT32.dll | `LoadTypeLib`, `RegisterTypeLib`, `UnRegisterTypeLib`, `Sys*String` (ATL) |

The other imports (msvcrt, rtlsupport, errorhandling, delayload, heap-obsolete) are the CRT, the C++ exceptions and the `/GS` security cookie.

### Dependencies

| File | How | Use |
|------|-----|-----|
| [Qcgnss.sys](../drivers/qcgnss.md), device named in the registry value [`DriverPath`](#registry) | `CreateFileW`, `DeviceIoControl` | [GPS driver](#driver-interface) |
| [ShellChromeAPI.dll](./shellchromeapi.md#action-dialogs) | delay-load: `Shl::ActionDialog::ActionDialog::Create` (partial screen) | [Dialog](#network-initiated-requests) of the network-initiated requests |
| [SecRuntime.dll](./secruntime.md) | delay-load: `CapabilityCheck`, `QueryTransientObjectSecurityDescriptor`, `FreeTransientObjectSecurityDescriptor` | Capabilities of the callers, security of the event `SuplCspUpdatedEvent` |
| `dmwappushsvc.dll` | delay-load: `WBXMLToTextXMLGeneric`, `WSPFreeBuffer` | Decodes the [SUPL bootstrap file of the SIM](#hslp-of-the-sim) |
| `GnssAdapterRes.dll` | `LoadLibraryExW` as a data file, `LoadStringW` | Texts of the dialog (the strings are in its `.mui`, not available) |
| Location component factory {A7B9649E-FECE-4AE3-958C-C36B133E937F} | `CoCreateInstance`, in-process | Creates the other [components](#components-of-the-framework), and gives an `ILocationManager`. Server: `LocationFramework.dll` |
| `LocationWebproxy.dll` | component 4 | Downloads the [assistance data](#assistance-data-a-gnss) |
| Cellular API {3F9A55B0-8355-4CE4-B6D6-A65CAC63DB67}, IID {BC5D649C-7DD5-4FEE-BBC2-B80D73ABED98} | `CoCreateInstance` | Registration status, IMSI and files of the SIM. Server: `CellularAPI.dll` ? |
| `SuplCsps.dll` (not analysed) | [registry](#registry) and event `SuplCspUpdatedEvent` | Configuration service provider that receives the SUPL settings of the operator |

### Exports

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 1 | `DllCanUnloadNow` | 0x1000431C | none |
| 2 | `DllGetClassObject` | 0x10004B54 | `REFCLSID, REFIID, void **` |
| 3 | `DllRegisterServer` | 0x10004D2C | none |
| 4 | `DllUnregisterServer` | 0x10004D14 | none |

The class has no ATL registration script: its registry keys aren't written by `DllRegisterServer`.

### COM classes and interfaces

| Name | GUID |
|------|------|
| CLSID `LocationGnssAdapter` | {9B97D384-048C-4E24-926D-DB6F0841C9E4} |
| `IGnssAdapter` | {67B89B7E-4003-4F69-AEA6-836C2F605AEA} |
| `IGnssAdapterGeofence` | {033911AC-1A3F-4961-865E-D0E4CA19975B} |

`DllMain` (0x100043F8) only registers the [ETW](#etw) provider. The real initialisation is in the [construction](#startup) of the object.

#### IGnssAdapter

| Offset | Method | Address | Comment |
|--------|--------|---------|---------|
| 0x0C | `get_DeviceCapability` | 0x1000C760 | Output of 52 bytes: a subset of the [device capability](#device-capability) |
| 0x10 | `get_Position` | 0x1000DE7C | Session id → final flag and `ILocationInformation` built from the last [fix](#gnss_fixdata) |
| 0x14 | `StartFixSession` | 0x1000EDD0 | [`LOCATIONREQUEST`](./geolocation.md#locationrequest) by value → session id |
| 0x18 | `ModifyFixSession` | 0x1000E60C | New `LOCATIONREQUEST`, of the same type |
| 0x1C | `StopFixSession` | 0x1000E4A0 | |
| 0x20 | `get_NotificationHandle` | 0x1000C8E0 | Duplicate of the event signalled when the session has a new position |
| 0x24 | `ClearAGnssData` | 0x1000C988 | Mask: 1 time, 2 position, 4 blob |
| 0x28 | `put_EnableSatelliteData` | 0x1000CA0C | Asks for the satellites in the fixes of the sessions started or modified afterwards. Its caller isn't known; it doesn't seem to be called for a [single position request](./geolocation.md#check-on-the-phone) |
| 0x2C | `put_LocationSwitch` | 0x1000CA5C | State of the master switch: command 1, then command 2 (see [SUPL](#supl-configuration)) |
| 0x30 | `put_EngineState` | 0x1000CAB8 | 1 warm, 2 cold, 3 hot, 5 reset: commands 6, 7, 8 and 9 |
| 0x34 | `Dispose` | 0x1000CB24 | |

#### IGnssAdapterGeofence

| Offset | Method | Address | Comment |
|--------|--------|---------|---------|
| 0x0C | `AddGeofence` | 0x1000D0D0 | `GEOFENCE_INFORMATION` by value → id |
| 0x10 | `RemoveGeofence` | 0x1000D21C | |
| 0x14 | `ResetTracking` | 0x1000D328 | Command 16 |
| 0x18 | `get_GeofenceEventHandle` | 0x1000C4D4 | Event signalled for each alert |
| 0x1C | `get_TrackingStatusEventHandle` | 0x1000C56C | Event signalled when the tracking status changes |
| 0x20 | `get_GeofenceEventInformation` | 0x1000E8CC | Takes the oldest alert: id, state, position. 0x800700E8 (`ERROR_NO_DATA`) when there is none |
| 0x24 | `get_TrackingStatus` | 0x1000C604 | 1 = tracking |
| 0x28 | `DisableTracking` | 0x1000C64C | Command 16, status = 0, signals the event |
| 0x2C | `EnableTracking` | 0x1000C6B8 | |
| 0x30 | `GetTrackingDisabledStatus` | 0x1000C714 | |

After `Dispose`, or after an unrecoverable error of the driver, the methods return E_ABORT.

### CLocationGnssAdapter

Constructor 0x1000BF04. The three interfaces are at +0x00 (`IGnssDriverListener`, private), +0x04 (`IGnssAdapter`) and +0x08 (`IGnssAdapterGeofence`); the offsets below are from the start of the object.

| Offset | Size | Comment |
|--------|------|---------|
| 0x0C | 4 | Reference count |
| 0x10 | 0x1C | Critical section |
| 0x2C | 4 | Disposed |
| 0x30 | 4 | [Driver wrapper](#driver-interface) (`IGnssDriver`) |
| 0x34 | 0x25C | [Device capability](#device-capability), read from the driver |
| 0x290 | 0x214 | [Platform capability](#platform-capability), sent to the driver |
| 0x4A4 | 4 | Parts asked in the fixes: 1 basic, 2 accuracy, 4 satellites. 3 by default |
| 0x4A8 | 4 | Counter of session ids |
| 0x4AC | 0x10 | Map of the driver sessions |
| 0x4BC | 0x10 | Multimap of the adapter sessions (key = id of the driver session) |
| 0x4CC | 8 | List of the assistance data requests being processed |
| 0x4D8 | 4 | Event: no assistance request in progress |
| 0x4DC | 4 | Web service proxy |
| 0x4E0 | 4 | [`ISuplHandler`](#supl-configuration) |
| 0x4E4 | 4 | Dialog being shown |
| 0x4E8 | 4 | Number of running adapter sessions |
| 0x4EC | 4 | Tick count of the start of the first one |
| 0x4F0 | 8 | List of the geofence alerts not yet read |
| 0x4FC | 4 | Tracking status, 1 by default |
| 0x500 | 4 | Event: geofence alert |
| 0x504 | 4 | Event: tracking status |
| 0x508 | 4 | Hardware geofences supported |
| 0x50C | 4 | Tracking disabled |
| 0x510 | 4 | Next fake geofence id |
| 0x514 | 4 | A position was injected and no real fix was received since |
| 0x518 | 0x30 | Injected position |

#### Startup

`FinalConstruct` (0x1000C1B8):
1. Checks the [access](#access-checks).
2. Reads the [`DriverPath`](#registry) of the component and opens the driver. Without this value the creation fails with 0x8007064A (`ERROR_BAD_CONFIGURATION`).
3. Sends the [platform capability](#platform-capability) (the result is ignored) and reads the [device capability](#device-capability). A driver version higher than the adapter's (2) is only traced.
4. If the driver needs assistance data (`RequireAGnssInjection`), sends three `LISTEN_AGNSS`: one per type of request.
5. If the driver version is 2 or more and both bits 0 and 1 of `GeofencingSupport` are set: creates the two geofence events, listens to the alerts and to the tracking status, resets the tracking (command 16), and listens to the driver errors (`LISTEN_ERROR`).
6. If the driver supports at least one of control plane, V2UPL, SUPL 1 and SUPL 2: creates the [SUPL handler](#supl-configuration) and listens to the network-initiated requests.
7. Gets the state of the master switch from `ILocationManager` {BB31BCF1-230A-4BEA-ABEF-26A3887F122A} (method +0x0C) and applies it with `put_LocationSwitch`.

A failure disposes the object. `InternalDispose` (0x1000C018) disposes the SUPL handler, closes the dialog, cancels the downloads, resets the tracking of the geofences, waits for the assistance requests in progress, signals the event of every session before stopping it, and releases the driver.

> [!NOTE]
> On the Lumia 520, the device capability answered by [Qcgnss.sys](../drivers/qcgnss.md#ioctl-0x220008--ioctl_gnss_get_device_capability) has `GeofencingSupport`, `SupportDistanceTracking`, `SupportContinuousTracking` and `SupportMultipleFixSessions` at 0. So the step 5 is skipped (no hardware geofence, and `LISTEN_ERROR`, unknown to the driver, is never sent), only single shot sessions are accepted, and all the clients share one driver session.

### Fix sessions

An *adapter session* is what a client starts; a *driver session* is what the driver knows. Several adapter sessions can use the same driver session.

`StartFixSession` (0x1000EDD0):
1. Checks the type of the request (table below).
2. When the driver doesn't support several sessions, reuses the driver session of the same type that isn't stopped. Otherwise creates a new one. Both kinds of session take their id from the same counter.
3. Creates the adapter session with its auto-reset event.
4. Calls `UpdateGnssSession` (0x1000E3AC), which fills the [parameters](#gnss_fixsession_param) and sends `START_FIXSESSION` then `GET_FIXDATA`, or only `MODIFY_FIXSESSION` when the driver session already runs. The parameter is the smallest one asked by the adapter sessions: a longer one doesn't replace it. The times are converted from ms to seconds. The accuracy and the maximum age of the request aren't sent.

| Type | Name | Parameter kept | Condition |
|------|------|----------------|-----------|
| 1 | Single shot | Response time | None |
| 2 | Distance tracking | Threshold, in metres | `SupportDistanceTracking`, else E_NOTIMPL |
| 3 | Periodic tracking | Interval | `SupportContinuousTracking`, else E_NOTIMPL |
| 4 | Geofence | - | E_NOTIMPL |

Any other type fails with E_INVALIDARG.

`StopFixSession` stops the driver session when no adapter session uses it anymore. When the last adapter session stops, the duration of use of the GPS, in seconds, is given to the component 113 (`LocationSqmAdapter`, {074987A0-6ED9-4CDD-9E5F-E36025A01F54}, method +0x3C).

#### Driver session

Node of the map (offsets from the start of the node):

| Offset | Size | Comment |
|--------|------|---------|
| 0x10 | 4 | Session id |
| 0x18 | 4 | Type |
| 0x1C | 4 | State: 0 = not started, 1 = running, 2 = stopped |
| 0x20 | 0x8A0 | Last [`GNSS_FIXDATA`](#gnss_fixdata) |
| 0x8C0 | 8 | Time of reception (`FILETIME`) |
| 0x8C8 | 8 | Copied to +0x40 of the parameters, always 0 |
| 0x8D0 | 4 | Parameter (response time, threshold or interval) |

#### Reception of a fix

`OnGnssFixEvent` (0x1000F0DC):
1. A fix of an unknown session stops this session in the driver.
2. If a position was [injected](#assistance-data-a-gnss), a fix with the same latitude and longitude (difference below 0.000001°) and an accuracy that isn't better is considered as an echo of it and is ignored. The first other fix ends this filter.
3. The fix is stored in the driver session, and the event of each of its adapter sessions is signalled.
4. Single shot session and final fix: the driver session is stopped. Otherwise, `GET_FIXDATA` is sent again.

`get_Position` then converts the stored fix into a `LocationInformation` object (component 3), through its internal interface {8AC882BE-EDDB-4FC7-9B83-AD43225AF02E}: status and times (+0x20), coordinates (+0x24), accuracy (+0x28), satellites (+0x2C).

### Assistance data (A-GNSS)

When a `LISTEN_AGNSS` completes, the request (type at +0x08, blob format at +0x0C) is processed by a thread pool callback, `AgnssWorkerThread` (0x1000E6E4). A request of a type already being processed is answered with E_ABORT.

| Type | Source | Data injected |
|------|--------|---------------|
| 1 Time (0x1000D468) | Web service proxy, method +0x34 | UTC time, and uncertainty = half of the round trip + 2000 ms. The answer of the server has at least 48 bytes, with a timestamp at +0x28 in seconds since 1900 (NTP format) |
| 2 Position (0x1000DA7C) | A single shot `LOCATIONREQUEST` {1, 2 (any accuracy), 0, 0, 30000 ms, 0} to the location service itself, method +0x10 of `ILocationManager` | Position found by the other engines (Wi-Fi, cells), also kept at +0x518 |
| 3 Blob (0x1000CDFC) | Web service proxy, method +0x30 | File of the format asked: 1 XTRA1, 2 XTRA2, 4 LTO, 8 XTRA3 |

The web service proxy is the component 4 (`LocationWebServiceProxy`, CLSID {0D9D975A-C577-4B5C-93B0-D1BE4944DEDE} in the registry of the phone, interface {EEBB662E-423D-46AA-B468-912C45623B2A} ?, method +0x38 = cancel). The wait of the position has no timeout of its own.  
The result is sent with `INJECT_AGNSS` ([format](#gnss_agnss_inject)), even on failure: the status is then the HRESULT turned into an NTSTATUS (0xC0000000 + its lower 27 bits). Then `LISTEN_AGNSS` is sent again.

### Network-initiated requests

The operator (or an emergency service) can ask for the position of the phone. `OnGnssNiRequest` (0x1000EB70) decides the answer from the notification type:

| Notification type | Dialog | Answer |
|-------------------|--------|--------|
| 1 `NoNotifyNoVerify` | none | Accept |
| 2 `NotifyOnly` | one button (string 132) | Accept, or timeout if the user doesn't answer |
| 3 `NotifyVerifyDefaultAllow` | two buttons (130, 131) | Accept with the first button, deny with the second, or timeout |
| 4 `NotifyVerifyDefaultNotAllow` | two buttons (130, 131) | Same |
| 5 `PrivacyOverride` | none | Accept |

The default answer is "deny", also when another dialog is already shown or when the dialog can't be created. After the answer, `LISTEN_NI` is sent again, then `RESPOND_NI` with the id of the request and the answer (1 accept, 2 deny, 3 timeout).

> [!NOTE]
> With the types 1 and 5, the position is given without telling the user. The only trace is the ETW event `NiRequest`.

`CreateNiDialog` (0x1000732C) fills an `ACTION_DIALOG_PARTIAL_SCREEN_CONFIG`: title = string 100, sound `SystemExclamation`, timeout = `Runtime_NiTimeout` of the [registry](#registry) (30 s by default), and calls `Shl::ActionDialog::Create` with the importance 1. The text depends on the request; the requestor is cut to 63 characters and the client name to 50:

| Request type | Notification | Requestor and client | Client only | Requestor only | Neither |
|---|---|---|---|---|---|
| 1 `SingleShot` | Notify only | 106 | 104 | 102 | - |
| 1 `SingleShot` | Verify | 107 | 105 | 103 | 101 |
| 2 `AreaTrigger` | Notify only | 117 | 115 | 113 | - |
| 2 `AreaTrigger` | Verify | 116 | 114 | 112 | 111 |

A second line gives the timeout and what happens then: string 122 (type 3) or 121 (type 4).

### SUPL configuration

`CSuplHandler` (constructor 0x10008AE0, `CreateSuplHandler` 0x1000A5C8, IID {B8B7A6B4-A8DA-4C30-9F79-DF1907F4A88B}) sends to the GPS engine the address of the SUPL server of the operator (HSLP), its certificates and the positioning method. It has two methods, `OnMasterSwitchChange` (+0x0C) and `Dispose` (+0x10), and receives the notifications of the cellular API:

| Offset | Interface | IID |
|--------|-----------|-----|
| 0x04 | `ICellularModemExistenceChange` | {08215DCE-FF59-4187-A733-1060745CB4D8} |
| 0x08 | `ISlotChange` | {3F3F4059-363C-425E-8867-FF7848607D6F} |
| 0x0C | `ICellularCanAvailabilityChange` | {CE85D509-EE31-42CA-9079-3E4119E2492D} |
| 0x10 | `IConfiguredLinesChange` | {A0A48986-F012-4E8D-84DC-40AE96B8759A} |
| 0x14 | `ICanRegistrationStateChange` | {F9621D5B-B555-4D47-82FB-05074EF008F1} |
| 0x18 | `ISlotStateChange` | {C3235AB5-E7C5-4C11-A8B4-E24404C37EA1} |
| 0x1C | `IIMSICompletion` | {A9342324-DA50-46B2-BA1C-2B1CB60C3817} |
| 0x20 | `IUICCChange` | {7F81A7F3-C9E1-457E-AD29-F109A8D9860E} |
| 0x24 | `IReadRecordCompletion` | {5A8C7C5F-AACE-47B8-B38B-41785A9FC090} |
| 0x28 | `IDataAffinityChange` | not in the interface map |

Main fields:

| Offset | Size | Comment |
|--------|------|---------|
| 0x4C | 4 | `IGnssDriver` |
| 0x5C, 0x60 | 4 each | Master switch, `LocMasterSwitchDependencyNII` |
| 0x64 | 4 | Cellular API object |
| 0x7C | 4 | Registration status: 0 unknown, 1 unregistered, 2 home, 3 attempting, 4 denied, 5 roaming, 6 domestic roaming |
| 0x80 | 4 | System types registered. Bits 0 and 1 = CDMA ? |
| 0x84 | 4 | A 3GPP registration (another system type) is present |
| 0x88 | 0x30 | `RILIMSI`: MCC at +0xB0, MNC at +0xB4 of the object |
| 0xC8 | 0x25C | [Device capability](#device-capability) |
| 0x334 | 0x18 | HSLP read from the SIM |
| 0x350 | 4 | Information received: 1 IMSI, 2 HSLP of the SIM, 4 registration |
| 0x354, 0x360, 0x398 | 4 each | Number of retries, retry timer, a driver call failed |

#### PushConfiguration (0x100087B4)

Called for one of these triggers: 1 `CAN_Removed`, 2 `Csp_Update` (event `SuplCspUpdatedEvent`), 3 `Cellular_Update` (the three pieces of information at +0x350 are there), 4 `Config_Retry`.
1. When the phone isn't registered (status other than 2, 5 or 6), only sends the command `ForceOperationMode` with the value 4 (MSS: the GPS works alone, without the network).
2. V2UPL (0x10007DDC), only with a CDMA registration: sends `V2UPL_MPC` and `V2UPL_PDE` (at least one must exist).
3. [SUPL](#pushsuplconfiguration-0x100083dc). The code tests the field +0x350 before, but its test is always true: only the trigger 3 really waits for the three pieces of information.
4. If at least one was accepted, sends these commands:

| Command | Value |
|---------|-------|
| 2 `SetLocationNIRequestAllowed` | State of the master switch, or always 1 if `LocMasterSwitchDependencyNII` is 0 |
| 15 `SetNiTimeoutInterval` | `NiDefaultTimeout` + 5 s. `NiDefaultTimeout` is also written in `Runtime_NiTimeout`, for the dialog |
| 14 `SetUplServerAccessInterval` | `ServerAccessInterval` |
| 4 `ForceOperationMode` | `HighAccPositioningMethod` converted: 0 → 0 (any), 1 → 1 (MSA), 2 → 2 (MSB), 3 → 4 (MSS), 4 → 0x20 (OTDOA), 5 → 0x10 (AFLT). Always 4 (MSS) when roaming (status 5 or 6) |

The V2UPL values are used when only the V2UPL configuration was accepted.  
Any failure sets the mode to MSS. When it is a call to the driver that failed, the configuration is sent again after 5 minutes, then twice longer each time up to 30 minutes, 5 times at most (`SuplConfigRetryBackOff`, 0x10007E90).

#### PushSuplConfiguration (0x100083DC)

1. With a CDMA registration and a driver of version 2 or more, `Version` must be at least 2, else 0x80070032 (`ERROR_NOT_SUPPORTED`).
2. With a 3GPP registration, the MCC and MNC of the SIM must be in `MCCMNCPairs` (`(mcc,mnc)(mcc,mnc)…`), else E_FAIL.
3. Chooses the HSLP:

| Order | Source | Value |
|-------|--------|-------|
| 1 | 2 `UICC` | [File of the SIM](#hslp-of-the-sim), unless `DisableHslpFromUicc` ≠ 0 |
| 2 | 1 `CSP` | Registry value `Addr` |
| 3 | 3 `IMSI` | `h-slp.mnc%3.3d.mcc%3.3d.pub.3gppnetwork.org`, only with a 3GPP registration |

4. Deletes the certificates of the engine (action 3), then injects `RootCertificate`, `RootCertificate2` and `RootCertificate3` (the last two are optional, and only sent to a driver of version 2 or more).
5. Sends the SUPL version (`Version`, minor 0), then the HSLP.

#### HSLP of the SIM

`OnUICCAppAdded` (0x10009E3C) looks for the PKCS#15 application of the SIM (AID A0 00 00 00 63 `PKCS-15`), reads its directory (EF 0x5031), follows the entry of tag 0xA7 to find the object with the OID 67 2B 05 01, and reads the file it gives. This file is a WAP provisioning document in WBXML. `ExtractHslpFromBootstrap` (0x10009648) removes the 0xFF at the end, converts it to XML with `dmwappushsvc.dll`, and takes the value of the `parm` named `ADDR`. An `APPID` other than `ap0004` (SUPL) is refused with E_FAIL.

### Geofences

`AddGeofence` only accepts circles (E_INVALIDARG otherwise). It asks for the entry and exit alerts, and returns the id given by the driver. While the tracking is disabled, it sends nothing and returns ids from a counter.  
`OnGeofenceAlert` (0x1000ECF8) adds the alert to the list with the current time, signals the event and listens again. `OnGeofenceTrackingSystemStatusChange` (0x1000D2BC) sets the tracking status to 1 when the NTSTATUS received is a success.

### Driver interface

`CGnssDriverWrapper` (constructor 0x10005178, `CreateGnssDriverInstance` 0x100052A4, 0x44 bytes) opens the device with `CreateFileW` (`GENERIC_READ | GENERIC_WRITE`, shared, overlapped) and binds it to a thread pool I/O object.

| Offset | Size | Comment |
|--------|------|---------|
| 0x04 | 0x18 | Critical section |
| 0x1C | 4 | Released |
| 0x20 | 4 | `IGnssDriverListener` |
| 0x24 | 4 | File handle |
| 0x28 | 4 | `TP_IO` |
| 0x2C | 0x10 | Cache of events |
| 0x3C | 4 | List of the pending requests |
| 0x40 | 4 | Event: no pending request |

`InternalDeviceIoControl` (0x100057C4) has two modes:
- **Synchronous**: the lower bit of `hEvent` is set, so the completion doesn't go to the thread pool, and the caller waits with `GetOverlappedResult`.
- **Listen**: the request keeps a buffer of 2736 bytes for the answer. Its completion calls `OnGnssEvent` of the listener with an [event](#gnss_event).

It returns 0x800704C7 (`ERROR_CANCELLED`) once released. `Release` cancels every pending request and waits for their end.

| Offset | Method | Address | IOCTL | Input size | Mode |
|--------|--------|---------|-------|------------|------|
| 0x00 | `SendPlatformCapability` | 0x10005F80 | 0x220004 | 0x214 | sync |
| 0x04 | `GetDeviceCapability` | 0x10005B58 | 0x220008 | 0 (output 0x25C) | sync |
| 0x08 | `SendDriverCommandVoid` | 0x10006174 | 0x22000C | 0x218 | sync |
| 0x0C | `SendDriverCommandBool` | 0x10006220 | 0x22000C | 0x218 | sync |
| 0x10 | `SendDriverCommandDword` | 0x100061B8 | 0x22000C | 0x218 | sync |
| 0x14 | `SetSuplVersion` | 0x10006270 | 0x22000C | 0x21C | sync |
| 0x18 | `ClearAgnssData` | 0x100062B4 | 0x22000C | 0x218 | sync |
| 0x1C | `StartFixSession` | 0x10005BB0 | 0x220040 | 0x24C | sync |
| 0x20 | `ModifyFixSession` | 0x10005C38 | 0x220044 | 0x24C | sync |
| 0x24 | `StopFixSession` | 0x10005CC0 | 0x220048 | 0x20C | sync, then cancels the requests of the session |
| 0x28 | `GetFixData` | 0x10005D78 | 0x22004C | 4 (session id) | listen |
| 0x2C | `ListenAgnss` | 0x10005DC8 | 0x2200C0 | 0 | listen |
| 0x30 | `InjectAgnss` | 0x100062F8 | 0x220080 | variable | sync |
| 0x34 | `ListenNi` | 0x10005E0C | 0x220100 | 0 | listen |
| 0x38 | `RespondNi` | 0x10006418 | 0x22010C | 0x10 | sync |
| 0x3C | `ListenGnssError` | 0x10005E50 | 0x2200C4 | 0 | listen |
| 0x40 | `ConfigSuplHslp` | 0x10005FD8 | 0x220104 | 0x414 | sync |
| 0x44 | `ConfigSuplCert` | 0x100060EC | 0x220108 | variable | sync |
| 0x48 | `ConfigV2Upl` | 0x10006060 | 0x220120 | 0x414 | sync |
| 0x4C | `CreateGeofence` | 0x10005E94 | 0x220140 | 0x420 (output 0x210) | sync |
| 0x50 | `DeleteGeofence` | 0x10006498 | 0x220144 | 0x20C | sync |
| 0x54 | `ListenGeofenceAlert` | 0x10005EF4 | 0x220148 | 0 | listen |
| 0x58 | `ListenGeofenceTrackingStatus` | 0x10005F38 | 0x22014C | 0 | listen |
| 0x5C | `Release` | 0x1000593C | - | - | - |

[ngp_svc.exe](../applications/ngp_svc.md) answers these requests, behind the driver (see [Qcgnss.sys](../drivers/qcgnss.md)). They're decoded by its engine [ngp_core.dll](./ngp_core.md#client-requests).

#### Platform capability

0x214 bytes: size, version 2, `SupportAgnssInjection` ? = 1 (+0x08), `AgnssFormatSupported` ? = 0xF (+0x0C: XTRA1, XTRA2, LTO and XTRA3), then 0.

#### Device capability

0x25C bytes, content on the Lumia 520 in [Qcgnss.sys](../drivers/qcgnss.md#ioctl-0x220008--ioctl_gnss_get_device_capability). Fields used by this DLL:

| Offset | Name | Use |
|--------|------|-----|
| 0x04 | Version | 2 or more: geofences, three certificates, SUPL 2 for CDMA |
| 0x08 | `SupportMultipleFixSessions` | One driver session per adapter session |
| 0x10 | `RequireAGnssInjection` | Assistance data |
| 0x1C | `SupportDistanceTracking` | Sessions of type 2 |
| 0x20 | `SupportContinuousTracking` | Sessions of type 3 |
| 0x38 | `GeofencingSupport` | Hardware geofences if the bits 0 and 1 are set |
| 0x44, 0x48, 0x4C, 0x50 | `SupportCpLocation` ?, `SupportUplV2` ?, `SupportSuplV1` ?, `SupportSuplV2` ? | SUPL handler if one of them is set |
| 0x5C | `MaxGeofencesSupported` ? | Only returned by `get_DeviceCapability` |

#### Driver command

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Size: 0x218, or 0x21C with two DWORDs |
| 0x04 | 4 | Version = 2 |
| 0x08 | 4 | Command type |
| 0x0C | 4 | 0 |
| 0x10 | 4 | Size of the data: 0, 4 or 8 |
| 0x14 | 0x200 | Not used |
| 0x214 | 4 or 8 | Data |

| Command | Name | Data | Sent by |
|---------|------|------|---------|
| 1 | `SetLocationServiceEnabled` | 0 or 1 | `put_LocationSwitch` |
| 2 | `SetLocationNIRequestAllowed` | 0 or 1 | [SUPL handler](#pushconfiguration-0x100087b4) |
| 4 | `ForceOperationMode` | 0 any, 1 MSA, 2 MSB, 4 MSS, 8 cell id, 0x10 AFLT, 0x20 OTDOA | SUPL handler |
| 6 | `SetEngineWarm` | - | `put_EngineState` |
| 7 | `SetEngineCold` | - | `put_EngineState` |
| 8 | `SetEngineHot` | - | `put_EngineState` |
| 9 | `ResetEngine` | - | `put_EngineState` |
| 10 | `ClearAgnssData` | 1 time, 2 position, 3 blob | `ClearAGnssData` |
| 12 | `SetSuplVersion` | Major, minor | SUPL handler |
| 14 | `SetUplServerAccessInterval` | Value of the registry | SUPL handler |
| 15 | `SetNiTimeoutInterval` | Seconds | SUPL handler |
| 16 | `ResetGeofencesTracking` (not in the manifest) | - | Startup, `ResetTracking`, `DisableTracking`, `Dispose` |

The manifest also names 3 `ForceSatelliteSystem`, 5 `SetEngineKeepWarmPeriod`, 11 `SetDefaultFixResponseTime` and 13 `SetNMEALogging`, which this DLL doesn't send.

#### GNSS_FIXSESSION_PARAM

0x24C bytes (`START_FIXSESSION`, `MODIFY_FIXSESSION`):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Size = 0x24C |
| 0x04 | 4 | 0 (the other structures have the version 2 here) |
| 0x08 | 4 | Session id |
| 0x0C | 4 | Type: 1 single shot, 2 distance, 3 periodic |
| 0x34 | 4 | 1, meaning ? |
| 0x3C | 4 | Parts of the fix asked: 1 basic, 2 accuracy, 4 satellites |
| 0x40 | 8 | 0 |
| 0x48 | 4 | Response time (s), threshold (m) or interval (s) |

`STOP_FIXSESSION` (0x20C bytes): size, version 2, session id.

#### GNSS_EVENT

Answer of the listen requests: size at +0x00, type at +0x08, data at +0x210.

| Type | Minimum size | Data | Handler |
|------|--------------|------|---------|
| 1 | 0x2A0. With satellites: 0x2B0 + 32 per satellite, 64 at most | [`GNSS_FIXDATA`](#gnss_fixdata) | `OnGnssFixEvent` 0x1000F0DC |
| 2 | 0x220 | Assistance data request: type +0x08, blob format +0x0C | [`AgnssWorkerThread`](#assistance-data-a-gnss) 0x1000E6E4 |
| 3 | 0x620 | `GNSS_ERRORINFO`: NTSTATUS +0x08, recoverable +0x0C | `OnGnssError` 0x1000D3CC |
| 12 | 0x748 | [`GNSS_NI_REQUEST_PARAM`](#gnss_ni_request_param) | `OnGnssNiRequest` 0x1000EB70 |
| 14 | 0x490 | `GNSS_GEOFENCE_ALERT_DATA`: id +0x08, state +0x0C (1 enter, 2 exit), position +0x10, accuracy +0x40 | `OnGeofenceAlert` 0x1000ECF8 |
| 15 | 0x424 | `GNSS_GEOFENCES_TRACKINGSTATUS_DATA`: NTSTATUS +0x08 | `OnGeofenceTrackingSystemStatusChange` 0x1000D2BC |

After a recoverable error, the DLL listens again. After an unrecoverable one, it disposes the adapter.

#### GNSS_FIXDATA

| Offset | Size | Comment |
|--------|------|---------|
| 0x08 | 4 | Session id |
| 0x0C | 8 | Time of the fix (`FILETIME`) |
| 0x14 | 4 | Final fix |
| 0x18 | 4 | NTSTATUS |
| 0x1C | 4 | Valid parts: 1 basic, 2 accuracy, 4 satellites |
| 0x20 | 0x30 | Basic: latitude (+0x28), longitude (+0x30), altitude (+0x38), speed (+0x40), heading (+0x48), doubles |
| 0x50 | 0x40 | Accuracy: horizontal (+0x58), vertical (+0x6C) and speed (+0x70) accuracies (integers), position (+0x84) and horizontal (+0x88) dilutions of precision (floats) |
| 0x98 | 4 | Number of satellites |
| 0xA0 | 32 each | Satellite: id (+0x00), used in the fix (+0x04), then elevation (+0x08), azimuth (+0x10) and signal to noise ratio (+0x18), doubles. Values seen on the phone in [Qcgnss.sys](../drivers/qcgnss.md#ioctl-0x22004c--ioctl_gnss_get_fixdata) |

#### GNSS_AGNSS_INJECT

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Size |
| 0x04 | 4 | Version = 2 |
| 0x08 | 4 | Type: 1 time, 2 position, 3 blob |
| 0x0C | 4 | NTSTATUS |
| 0x10 | 4 | Size of the data |
| 0x218 | variable | Data, starting with its own size and version |

| Type | Size of the data | Data |
|------|------------------|------|
| Time | 0x14 | `FILETIME` +0x220, uncertainty in ms +0x228 |
| Position | 0x80 | Basic part +0x228 and accuracy part +0x258, same formats as in the fix |
| Blob | 0x18 + size of the file | Format +0x228, size of the file +0x22C, file +0x230 |

#### GNSS_NI_REQUEST_PARAM

| Offset | Size | Comment |
|--------|------|---------|
| 0x08 | 4 | Request id |
| 0x0C | 4 | Request type: 1 single shot, 2 area trigger |
| 0x10 | 4 | [Notification type](#network-initiated-requests) |
| 0x14 | 4 | Plane: 1 SUPL, 2 control plane, 3 V2UPL (no client name) |
| 0x20 | 520 | Requestor, Unicode string |
| 0x228 | 520 | Client name, Unicode string |

`RESPOND_NI` (0x10 bytes): size, version 2, request id, answer (1 accept, 2 deny, 3 timeout).

#### SUPL structures

| IOCTL | Content |
|-------|---------|
| 0x220104, 0x414 bytes | Size, version 2, HSLP (+0x08, 260 bytes, UTF-8), HSLP made from the IMSI (+0x10C, 260 bytes), `NiDefaultTimeout` + 5 (+0x210) |
| 0x220108, 0x314 bytes + certificate (0x318 for a purge) | Size, version 2, action (+0x08: 1 inject, 2 delete, 3 purge), name (+0x0C, 260 bytes), size of the certificate (+0x110), certificate (+0x314) |
| 0x220120, 0x414 bytes | Size, version 2, MPC address (+0x08, 260 bytes), PDE address (+0x10C, 260 bytes), application type (+0x210, 1 byte) = 3 |

#### Geofence structures

| IOCTL | Content |
|-------|---------|
| 0x220140, 0x420 bytes | Size, version 2, alerts asked (+0x08) = 3 (enter and exit), initial state (+0x0C: 0 unknown, 1 inside, 2 outside), shape (+0x18) = 1 (circle), latitude, longitude and radius (doubles, +0x20, +0x28, +0x30) |
| Output, 0x210 bytes | NTSTATUS (+0x08), geofence id (+0x0C) |
| 0x220144, 0x20C bytes | Size, version 2, geofence id |

### Components of the framework

`LocationHelper::CreateLocationComponent` (0x10004DC4) creates the objects of the location framework: `CoCreateInstance` of {A7B9649E-FECE-4AE3-958C-C36B133E937F} with the IID {E0D94BD9-AF1C-4D49-96A6-9B6A71C26DF7}, then its method +0x0C (component id, IID, result). `GetComponentRegKeyName` (0x1000A920) gives the name of each component, which is also its registry key:

| Id | Component | Id | Component |
|----|-----------|----|-----------|
| 1 | `LocationProviderHelper` | 64 | `LocationProviderGnss` |
| 2 | `LocationSession` | 65 | `LocationAcquireSingleShotGnss` |
| 3 | `LocationInformation` | 66 | `LocationAcquirePeriodicTrackingGnss` |
| 4 | `LocationWebServiceProxy` | 67 | `LocationAcquireDistanceTrackingGnsss` |
| 6 | `ServerTileInformation` | 80 | `LocationGnssAdapter` |
| 16 | `LocationProviderComposite` | 96 | `LocationCrowdsource` |
| 17 | `LocationAcquireSingleShotCpe` | 97 | `LocationDcpAdapter` |
| 18 | `LocationAcquireEmulatedTrackingCpe` | 112 | `LocationWer` |
| 19 | `LocationAcquireDistanceTrackingCpe` | 113 | `LocationSqmAdapter` |
| 20 | `LocationMovementDetector` | 114 | `LocationBackgroundBroker` |
| 32 | `LocationProviderWiFi` | 115 | `LocationSystemNotificationsCenter` |
| 33 | `LocationAdapterWiFi` | 116 | `LocationResourceVoter` |
| 34 | `LocationAcquireSingleShotWiFi` | 256 | `GeofenceTracker` |
| 48 | `LocationProviderCell` | 257 | `GeofenceManager` |
| 49 | `LocationAdapterCell` | 258 | `GeofenceSettings` |
| 50 | `LocationAcquireSingleShotCell` | 259 | `GeofenceEventSubscriptions` |
| | | 260 | `GeofenceAppServices` |
| | | 261 | `GeofenceStore` |

`LocationHelper::Report` (0x10004E34) sends an internal error to the component 112 (`LocationWer`, {55673B1F-186D-4F18-8F46-B9E30D39C849}).

### Access checks

`CLocationAccessGuard::LocationAccessCheck` (0x1000ACEC) takes a mask:

| Mask | Check |
|------|-------|
| 1 | Capability `ID_CAP_LOCATION` of the caller (`SecRuntime!CapabilityCheck` on the impersonated token) |
| 0x10 | Capability `ID_CAP_LOCATION_ADMIN` |
| 0x100 | Used by the startup. Nothing is checked during an RPC call from another process. Otherwise (`IsInprocessCaller`, 0x1000AAEC), the process must be able to open the key `…\lfsvc\Service\VerifyLocationAdminCapability` for reading and writing, else E_ACCESSDENIED |

### Registry

`HKLM\SYSTEM\CurrentControlSet\Services\lfsvc\Components\LocationGnssAdapter\Settings`:

| Value | Type | Comment |
|-------|------|---------|
| `DriverPath` | REG_SZ | Path of the device: `\\.\GnssDriver` on the Lumia 520 |

`HKLM\SYSTEM\CurrentControlSet\Services\lfsvc\Components\SUPL` (also used by `SuplCsps.dll`):

| Value | Default | Comment |
|-------|---------|---------|
| `Addr` | - | HSLP of the operator |
| `Version` | 1 | SUPL version |
| `MCCMNCPairs` | - | Networks for which the configuration is valid, `(mcc,mnc)(mcc,mnc)…` |
| `NiDefaultTimeout` | 30 | Time given to the user to answer, in seconds |
| `ServerAccessInterval` | 60 | |
| `HighAccPositioningMethod` | 0 | [Positioning method](#pushconfiguration-0x100087b4) |
| `LocMasterSwitchDependencyNII` | 1 | 0 = the network-initiated requests are accepted even when the location is turned off |
| `DisableHslpFromUicc` | 0 | 1 = ignores the HSLP of the SIM |
| `V2UPL_MPC`, `V2UPL_PDE` | - | V2UPL servers |
| `V2UPL_NiDefaultTimeout`, `V2UPL_ServerAccessInterval`, `V2UPL_PositioningMethod_MR`, `V2UPL_LocMasterSwitchDependencyNII` | 30, 60, 0, 1 | Same as the SUPL values |
| `Runtime_NiTimeout` | 30 | Written by this DLL: timeout of the dialog |
| `RootCertificate`, `RootCertificate2`, `RootCertificate3` (subkeys) | - | `Name` and `Data` of each certificate |

### Named objects

| Name | Comment |
|------|---------|
| `SuplCspUpdatedEvent` | Event created with the security descriptor of the transient object of the same name (type 1). When it is signalled, the SUPL configuration is read and sent again. The name is also in `SuplCsps.dll`, which probably signals it |

### ETW

Provider `Microsoft-WindowsPhone-LocationServiceProvider` {4D13548F-C7B8-4174-BB7A-D7F64BF22D29}, shared with the other binaries of the framework (see [Geolocation.dll](./geolocation.md#etw)). The enable bits are at 0x10012200. The events have the version 0 and the level 4 (information), except the event 12.

| Event | Name | Opcode, task | Keyword | Enable bit | Written when |
|-------|------|--------------|---------|------------|--------------|
| 12 | `ETWMESSAGE` | 0, 10 | 0x5 | 0x1 | Debug text (level 0) |
| 201, 202 | `GnssAdapterStartFixSession`, `GnssAdapterStopFixSession` | 1 / 2, 1 | 0x140 | 0x40 | Adapter session |
| 203, 204 | `GnssDriverStartFixSession`, `GnssDriverStopFixSession` | 1 / 2, 1 | 0x140 | 0x40 | Driver session |
| 205 | `GnssPosition` | 0, 1 | 0x160 | 0x80 | Fix received: position, speed, accuracies, dilutions |
| 206 | `GnssDriverModifyFixSession` | 1, 1 | 0x140 | 0x40 | Driver session modified |
| 207 | `GnssDriverIoctlResult` | 1, 1 | 0x140 | 0x40 | An IOCTL failed or took more than 1 s: session, code, HRESULT, duration |
| 208 | `GnssSatellites` | 1, 1 | 0x140 | 0x40 | Satellites of a fix |
| 230 | `SuplHslpConfig` | 0, 4 | 0x2004 | 0x1000 | HSLP, its source, HSLP of the IMSI |
| 231 | `V2Uplconfig` | 0, 4 | 0x2004 | 0x1000 | MPC, PDE, application type |
| 232 | `SuplVersion` | 0, 4 | 0x2004 | 0x1000 | Major, minor |
| 233 | `CertConfig` | 0, 4 | 0x2004 | 0x1000 | Action, name, size |
| 234 | `SendDrivercommandDword` | 0, 2 | 0x114 | 0x2000 | Driver command and value |
| 235 | `AgnssInjection` | 0, 2 | 0x114 | 0x2000 | Type, status, size |
| 236, 237 | `NiRequest`, `NiResponse` | 0, 2 | 0x114 | 0x2000 | Network-initiated request and its answer |
| 238 | `ForceOperationMode` | 0, 2 | 0x114 | 0x2000 | Command 4 |
| 239 | `AgnssRequest` | 0, 2 | 0x114 | 0x2000 | Type, blob format |
| 240 | `SuplReconfiguration` | 0, 2 | 0x2114 | 0x4000 | Trigger, registration status |
| 241 | `AgnssClear` | 0, 2 | 0x114 | 0x2000 | Type |
| 242, 243, 244 | `AgnssPositionInjection`, `AgnssTimeInjection`, `AgnssBlobInjection` | 0, 2 | 0x114 | 0x2000 | Data injected |
| 245, 246 | `GeofenceAdd`, `GeofenceRemove` | 0, 2 | 0x114 | 0x2000 | Ids, HRESULT |
| 247 | `ResetGeofenceTracking` | 0, 2 | 0x114 | 0x2000 | HRESULT |
| 248, 249 | `GeofenceEvent`, `TrackingStatus` | 0, 2 | 0x114 | 0x2000 | Alert, new status |
| 265 | `GnssError` | 0, 2 | 0x114 | 0x2000 | Error of the driver, recoverable, description |

> [!NOTE]
> The coordinates are written in clear in the events 205 and 242.
