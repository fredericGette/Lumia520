## Geolocation.dll

The location API of Windows Phone 8.1 for the applications: the WinRT classes of `Windows.Devices.Geolocation` and `Windows.Devices.Geolocation.Geofencing`, and `Windows.ApplicationModel.Background.LocationTrigger`.  
`Geolocation.dll` is an in-process WinRT server (212 992 bytes, 1222 functions, C++ with WRL). It doesn't compute any position: it's a client of the location service, which it reaches through the COM class `LocationManager` {08D9DFDF-C6F7-404A-A20F-66EEC0A609CD}. It converts the WinRT calls into [location sessions](#location-service-interfaces) and geofence requests, and the answers into WinRT objects and events. It also contains the proxy/stub code of the WinRT interfaces of these namespaces.  
The COM server is implemented by `LocationFramework.dll`, whose `RegisterLocationCOMServer` function is imported by the service DLL `lfsvc.dll` (service `lfsvc`; neither is documented here). The service is the one that uses the GPS, Wi-Fi and cellular positioning engines (see [GnssAdapter.dll](./gnssadapter.md) and [Qcgnss.sys](../drivers/qcgnss.md) for the GPS).  
Any application that uses `Geolocator` loads this DLL. In the binaries documented here, [WiFiConnSvc.dll](./wificonnsvc.md) uses it.

The function names come from the symbols of the DLL (`geolocation.pdb`). `WDG` stands for `Windows::Devices::Geolocation` below. The names of the methods and fields of the location service interfaces come from the metadata of `LocationService.Interop.ni.dll`, the .NET import of the same type library; their offsets were checked against the code of `Geolocation.dll`.

Location on the phone: `C:\Windows\System32\Geolocation.dll`  

### Imports

| DLL | Functions |
|-----|-----------|
| api-ms-win-core-com-l1-1-1.dll | `CoCreateInstance`, `CoSetProxyBlanket`, `CoQueryProxyBlanket`, `CoCopyProxy`, `CoIncrementMTAUsage`, `CoDecrementMTAUsage`, `CoGetApartmentType`, `CoCreateFreeThreadedMarshaler`, `CoMarshalInterface`, `CoReleaseMarshalData`, `CreateStreamOnHGlobal`, `RoGetAgileReference`, `CoTaskMemAlloc`, `CoTaskMemFree` |
| api-ms-win-core-winrt-l1-1-0.dll | `RoGetActivationFactory`, `RoInitialize`, `RoUninitialize` |
| api-ms-win-core-winrt-error-l1-1-1.dll | `RoOriginateError`, `RoOriginateErrorW`, `RoTransformError`, `GetRestrictedErrorInfo`, `SetRestrictedErrorInfo` |
| api-ms-win-core-winrt-string-l1-1-0.dll | `WindowsCreateString`, `WindowsCreateStringReference`, `WindowsDeleteString`, `WindowsDuplicateString`, `WindowsGetStringLen`, `WindowsGetStringRawBuffer`, `WindowsIsStringEmpty`, `WindowsStringHasEmbeddedNull`, `HSTRING_User*` |
| [SystemEventsBrokerClient.dll](#locationtrigger) | `SebCreateLocationEvent`, `SebDeleteEvent` |
| PsmApp.dll | `PsmRegisterAppStateChangeNotification`, `PsmUnregisterAppStateChangeNotification` |
| ntdll.dll | `RtlSubscribeWnfStateChangeNotification`, `RtlUnsubscribeWnfNotificationWaitForCompletion` |
| RPCRT4.dll | `NdrDllGetClassObject`, `NdrDllCanUnloadNow`, `NdrStubCall2`, `NdrStubForwardingFunction`, `NdrOleAllocate`, `NdrOleFree`, `NdrCStdStubBuffer_Release`, `NdrCStdStubBuffer2_Release`, `CStdStubBuffer_*`, `IUnknown_*_Proxy` |
| OLEAUT32.dll | `SysFreeString`, `SysStringLen` |
| api-ms-win-core-synch-l1-2-0.dll | `OpenEventW`, `CreateEventW`, `SetEvent`, `WaitForSingleObject`, `InitOnceExecuteOnce`, `Sleep`, critical section and SRW lock functions |
| api-ms-win-core-threadpool-l1-2-0.dll | `CreateThreadpoolWait`, `SetThreadpoolWait`, `WaitForThreadpoolWaitCallbacks`, `CloseThreadpoolWait`, `TrySubmitThreadpoolCallback`, `FreeLibraryWhenCallbackReturns` |
| api-ms-win-core-processthreads-l1-1-2.dll | `OpenProcess`, `OpenProcessToken`, `GetCurrentProcess`, `GetCurrentProcessId`, `GetCurrentThreadId`, `TerminateProcess` |
| api-ms-win-security-base-l1-2-0.dll | `GetTokenInformation` |
| api-ms-win-core-libraryloader-l1-2-0.dll | `GetModuleHandleExW`, `LoadStringW` |
| api-ms-win-core-sysinfo-l1-2-2.dll | `GetSystemTimeAsFileTime` |
| api-ms-win-core-handle-l1-1-0.dll | `CloseHandle` |
| api-ms-win-core-util-l1-1-0.dll | `EncodePointer`, `DecodePointer` |
| api-ms-win-eventing-provider-l1-1-0.dll | `EventRegister`, `EventUnregister`, `EventWrite` |
| api-ms-win-core-errorhandling-l1-1-2.dll | `GetLastError`, `RaiseException`, `SetUnhandledExceptionFilter`, `UnhandledExceptionFilter` |
| api-ms-win-core-rtlsupport-l1-2-0.dll | `RtlCaptureContext`, `RtlLookupFunctionEntry`, `RtlVirtualUnwind` |
| msvcrt.dll | `malloc`, `realloc`, `free`, `operator new`/`delete`, `memcpy`, `memset`, `wcscmp`, `wcsnlen`, `fmod`, `_isnan`, … (CRT, C++ exceptions) |

The rtlsupport and unhandled exception imports, `TerminateProcess`, and most of msvcrt are the Visual C++ DLL CRT startup, C++ exception and `/GS` security cookie code. The marshaling and apartment functions are used by the WRL / XWinRT templates.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| `LocationFramework.dll`, in the `lfsvc` service | `CoCreateInstance` {08D9DFDF-C6F7-404A-A20F-66EEC0A609CD}, local server ([connection](#connection)) | Positions and geofences |
| `LocationFrameworkPS.dll` (CLSID {270411D9-9832-48D5-BC1C-CE606B00F42E}) | COM proxy/stub (it contains the IIDs of `ILocationManager` and `IGeofenceAppBoundary`) | Marshaling of the calls to the service |
| WinRT `Windows.System.Threading.Core.SignalNotifier` | `RoGetActivationFactory` | Wait on the geofence events of the service ([signals](#signals)) |
| WinRT `Windows.Foundation.PropertyValue` | `RoGetActivationFactory` | `IReference<double>` and `IReference<DateTime>` values |
| WinRT `Windows.Foundation.Diagnostics.AsyncCausalityTracer` | `RoGetActivationFactory` | WRL trace of the asynchronous operations |
| {0000034B-0000-0000-C000-000000000046} (`GlobalOptions`), {00000323-0000-0000-C000-000000000046} (`StdGlobalInterfaceTable`) | `CoCreateInstance` | COM options, and interface pointers shared between apartments |

No DLL is loaded by name at run time, no process is started, and no file or registry value is read. The [error messages](#error-messages) are resources of the DLL itself.

### Exports

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 1 | `DllCanUnloadNow` | 0x1000FBD0 | none |
| 2 | `DllGetActivationFactory` | 0x1000FB78 | `HSTRING activatableClassId, IActivationFactory **` |
| 3 | `DllGetClassObject` | 0x1000FB98 | `REFCLSID, REFIID, void **` |

`DllGetActivationFactory` looks up the class in the WRL module. `DllGetClassObject` does the same, and gives the request to the proxy/stub code (`NdrDllGetClassObject`) when the result is `CLASS_E_CLASSNOTAVAILABLE`. The proxy/stub class is {1E4A4AE3-95E0-4C86-AB83-040899A93E51}.

Classes with an activation factory:

| WinRT class | Factory interface | Behaviour |
|-------------|-------------------|-----------|
| `Windows.Devices.Geolocation.Geolocator` | `IActivationFactory` only | [Geolocator](#geolocator) |
| `Windows.Devices.Geolocation.Geopoint` | `IGeopointFactory` {DB6B8D33-76BD-4E30-8AF7-A844DC37B7A0} | [Geopoint and Geocircle](#geopoint-and-geocircle) |
| `Windows.Devices.Geolocation.Geocircle` | `IGeocircleFactory` {AFD6531F-72B1-4F7D-87CC-4ED4C9849C05} | |
| `Windows.Devices.Geolocation.Geofencing.Geofence` | `IGeofenceFactory` {841F624B-325F-4B90-BCA7-2B8022A93796} | [Geofence](#geofence-1) |
| `Windows.Devices.Geolocation.Geofencing.GeofenceMonitor` | `IGeofenceMonitorStatics` {2DD32FCF-7E75-4899-ACE3-2BD0A65CCE06} | [GeofenceMonitor](#geofencemonitor) |
| `Windows.ApplicationModel.Background.LocationTrigger` | `ILocationTriggerFactory` {1106BB07-FF69-4E09-AA8B-1384EA475E98} | [LocationTrigger](#locationtrigger) |

The other classes (`Geoposition`, `Geocoordinate`, `GeocoordinateSatelliteData`, `PositionChangedEventArgs`, `StatusChangedEventArgs`, `GeofenceStateChangeReport`) are only created by the DLL.  
The proxy/stub code also covers interfaces that have no implementation here: `IGeopath`, `IGeopathFactory`, `IGeoboundingBox`, `IGeoboundingBoxFactory`, `IGeoboundingBoxStatics` and `ICivicAddress`.

### Startup

`_DllMainCRTStartup` (0x10025960): the usual CRT code. `DllMain` (0x1000E8F4) only registers the [ETW](#etw) provider on `DLL_PROCESS_ATTACH` and unregisters it on `DLL_PROCESS_DETACH`.  
The static constructors create an event used to keep the DLL loaded while a position request is active (`g_DllKeepAliveForAsyncWork`). Its destructor waits for the end of the requests, in steps of 2 s; it gives up after the first step without any signal.

### Location service interfaces

#### Connection

`GeolocationHelper::CreateLocationManager` (0x10011758):
1. `CoCreateInstance` of `LocationManager`, IID {3D0423B1-BBD4-4C4A-8F20-DA15228E0F3D}, with the context 0x100004 (`CLSCTX_LOCAL_SERVER`, `CLSCTX_ENABLE_CLOAKING`).
2. `CoSetProxyBlanket` with the default authentication, `RPC_C_IMP_LEVEL_IMPERSONATE` and `EOAC_STATIC_CLOAKING`: the service can impersonate the application. `E_NOINTERFACE` is accepted.

A new connection is made for each session. The access check is done by the service: `E_ACCESSDENIED` or `E_ABORT` is reported to the application as message [1001](#error-messages) (`ID_CAP_LOCATION` missing, or location turned off).

`ILocationManager` {3D0423B1-BBD4-4C4A-8F20-DA15228E0F3D}:

| Vtable offset | Method | Used by |
|---------------|--------|---------|
| 0x0C | `get_LocationMasterSwitch(int *)` | `Geolocator.LocationStatus` |
| 0x10 | `GetLocationSession(LOCATIONREQUEST, ILocationSession **)` | Position requests, tracking, last known position |
| 0x14 | `GetGeofenceAppBoundary(IGeofenceAppBoundary **)` | Geofences |

`ILocationSession` {77746361-335B-4217-9F7E-96AE01E96958}:

| Vtable offset | Method | Used |
|---------------|--------|------|
| 0x0C | `StartSubscriberRequest()` | Yes |
| 0x10 | `StopSubscriberRequest()` | Yes |
| 0x14 | `get_NotificationEventName(BSTR *)` | Yes |
| 0x18 | `get_NotificationHandle` | No |
| 0x1C | `get_CachedPositionInfo(ILocationInformation **)` | Yes, by `LastKnownGeoposition` |
| 0x20 | `get_NewPositionInfo(ILocationInformation **)` | Yes |
| 0x24 | `get_LOCATIONREQUEST` | No |

`ILocationInformation` {76C23039-0D4B-4340-9A00-731CFE28D79E}:

| Vtable offset | Method | Used |
|---------------|--------|------|
| 0x0C | `get_PositionInfoStatus(POSITIONINFO_STATUS *)` | Yes |
| 0x10 | `get_PositionInfoCoordinate(POSITIONINFO_COORDINATE *)` | Yes |
| 0x14 | `get_PositionInfoAccuracy(POSITIONINFO_ACCURACY *)` | Yes |
| 0x18 | [`get_PositionInfoSatellites(POSITIONINFO_SATELLITES *)`](#position-structures) | No |
| 0x1C | `get_PositionInfoVenue(ILocationVenueInformation **)` | No |

`IGeofenceAppBoundary` {7F062E80-7A1C-4C20-8716-3F1302D01E4C}:

| Vtable offset | Method | Used by |
|---------------|--------|---------|
| 0x0C | `Add(GEOFENCE *)` | `Geofences.InsertAt` |
| 0x10 | `Remove(GEOFENCE_ID)` | `Geofences.RemoveAt` |
| 0x14 | `RemoveAllGeofences()` | `Geofences.Clear` |
| 0x18 | `List(DWORD *count, GEOFENCE **)` | Creation of the monitor |
| 0x1C | `get_ForegroundEventName(LOCATION_TRIGGER_TYPE, BSTR *)` | [Signals](#signals) |
| 0x20 | `RegisterForChanges(LOCATION_TRIGGER_TYPE)` | Signals |
| 0x24 | `UnregisterForChanges(LOCATION_TRIGGER_TYPE)` | Signals |
| 0x28 | `AddTrigger(LOCATION_TRIGGER_TYPE, GUID)` | [LocationTrigger](#locationtrigger) |
| 0x2C | `RemoveTrigger(GUID)` | LocationTrigger |
| 0x30 | `GetGeofenceStateChangedReports(DWORD *count, GEOFENCE_REPORT **)` | `ReadReports` |
| 0x34 | `get_MonitoringStatus(GEOFENCE_MONITORING_STATUS *)` | `GeofenceMonitor.Status` |

`LOCATION_TRIGGER_TYPE`: 0 = geofence, 1 = geofence monitor status.

#### Session

`GeolocationHelper::CreateLocationSession` (0x10011C34) creates the session, then `GetSessionNotificationHandler` (0x100118FC) opens the event named by `get_NotificationEventName` with `OpenEventW(SYNCHRONIZE)`. The caller attaches a thread pool wait to this event before it starts the session. When the service sets the event, the callback reads the position with `get_NewPositionInfo`.

#### LOCATIONREQUEST

24 bytes, passed by value:

| Offset | Size | Single request (type 1) | Tracking (types 2 and 3) |
|--------|------|-------------------------|--------------------------|
| 0x00 | 4 | Session type: 1 = `SINGLESHOT` | 2 = `DISTANCETRACKING`, 3 = `PERIODICTRACKING` |
| 0x04 | 4 | Accuracy type: 1 = value given, 2 = any (only for `LastKnownGeoposition`) | 1 |
| 0x08 | 4 | Desired accuracy, in metres | Same |
| 0x0C | 4 | Maximum age, in ms | Threshold in metres (type 2), or interval in ms (type 3) |
| 0x10 | 4 | Response time (timeout), in ms | Not used |
| 0x14 | 4 | `VenueInformationMandatory`, always 0 | 0 |

The service also defines the accuracy type 3 (highest) and the session types 4 (geofence) and 5 (passive). This DLL doesn't use them.

#### Position structures

`POSITIONINFO_STATUS` (0x18 bytes):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | HRESULT of the position. 0x10000000 for a valid GPS position, see [below](#check-on-the-phone) |
| 0x04 | 4 | Positioning engine, see below |
| 0x08 | 8 | Time given by the positioning engine, 0 = none → `PositionSourceTimestamp` |
| 0x10 | 8 | Time → `Timestamp` |

`POSITIONINFO_COORDINATE` (0x30 bytes):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 8 | Latitude (double) |
| 0x08 | 8 | Longitude (double) |
| 0x10 | 8 | Altitude (double), NaN = unknown |
| 0x18 | 8 | Speed (double) |
| 0x20 | 8 | Heading (double) |
| 0x28 | 4 | Horizontal accuracy in metres → `Accuracy` |

`POSITIONINFO_ACCURACY` (0x30 bytes):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 each | Major axis and minor axis of the horizontal error, heading accuracy (not used) |
| 0x0C | 4 | Altitude accuracy, 0 = unknown → `AltitudeAccuracy` |
| 0x10 | 4 | Speed accuracy (not used) |
| 0x14 | 4 each | Confidences: horizontal, heading, altitude, speed (not used) |
| 0x24 | 4 | Position dilution of precision (float) |
| 0x28 | 4 | Horizontal dilution of precision (float) |
| 0x2C | 4 | Vertical dilution of precision (float) |

The dilutions of precision are given in `SatelliteData`, only when they are greater than 0.

`POSITIONINFO_SATELLITES` (0x808 bytes), not used by this DLL:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | `SatelliteCount` |
| 0x08 | 64 × 32 | `SatelliteData`: `SatelliteId` (+0x00), `UsedInPositioning` (+0x04), then `Elevation` (+0x08), `Azimuth` (+0x10) and `SignalToNoiseRatio` (+0x18) as doubles |

On the phone, the service never gave them: see [below](#check-on-the-phone).

Positioning engine → `PositionSource`:

| Engine | `PositionSource` |
|--------|------------------|
| 2 GNSS | 1 `Satellite` |
| 3 Wi-Fi | 2 `WiFi` |
| 4 cellular | 0 `Cellular` |
| 6 IP address | 3 `IPAddress` |
| 1 composite, 5 Orion venue, 7 unknown, 8 user | 4 `Unknown` |

#### GEOFENCE

0xD8 bytes:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 0x80 | Name (`Geofence.Id`), at most 63 characters |
| 0x80 | 0x0C | `GEOFENCE_ID`: application ID, geofence ID, reserved (4 bytes each). Filled by the service |
| 0x90 | 8 | Start time |
| 0x98 | 8 | Duration, in 100 ns units |
| 0xA0 | 8 | Dwell time, in 100 ns units |
| 0xA8 | 4 | Monitored states: 1 = entry, 2 = exit, 4 = removal |
| 0xAC | 1 | Single use |
| 0xB0 | 4 | Region type, always 1 (circle) |
| 0xB8 | 8 | Latitude of the centre (double) |
| 0xC0 | 8 | Longitude of the centre (double) |
| 0xC8 | 8 | Radius in metres (double) |
| 0xD0 | 4 | Last triggered state: 0 = unknown, 1 = entry, 2 = exit, 4 = removed |

#### GEOFENCE_REPORT

0x158 bytes:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 0xD8 | `GEOFENCE`. Its last triggered state (+0xD0) becomes `NewState` |
| 0xD8 | 4 | Removal reason: 0 = used, 1 = expired |
| 0xE0 | 0x30 | `POSITIONINFO_COORDINATE` |
| 0x110 | 0x30 | `POSITIONINFO_ACCURACY` |
| 0x140 | 0x18 | `POSITIONINFO_STATUS`. If its HRESULT is a failure, the report has no position |

#### Check on the phone

The connection and the single position requests (not the tracking, nor the geofences) were checked on a Lumia 520 with `wp81Gps`, a console application started by LocalSystem (SSH session). It isn't packaged, so it has no `ID_CAP_LOCATION` capability: LocalSystem is accepted by the access and launch permissions of the AppID {020FB939-2C8B-4DB7-9E90-9527966E38E5} (`LocalService` = `lfsvc`).

- **Creation**: `CoCreateInstance` works, but `CoCreateInstanceFromApp` fails with `REGDB_E_CLASSNOTREG` (0x80040154). In a phone build, `combaseapi.h` replaces the first one by the second one, unless `_COCREATE_API_NO_INLINE` is defined.
- **Master switch**: `get_LocationMasterSwitch` gives 1 when location is on. The registry value `Status` of `HKLM\SYSTEM\CurrentControlSet\Services\lfsvc\Service\Configuration` was also 1 (same setting ?).
- **Valid position**: the HRESULT of `POSITIONINFO_STATUS` is 0x10000000, not `S_OK`. It must be tested with `SUCCEEDED`.
- **No position**: the event is also set at the end of the response time. `get_NewPositionInfo` succeeds, the HRESULT of the status is 0x800705B4 (`ERROR_TIMEOUT`), and `get_PositionInfoCoordinate` and `get_PositionInfoAccuracy` return `S_FALSE` with NaN values.
- **Satellites**: with a valid GPS position, `get_PositionInfoSatellites` returns `S_FALSE` and 0 satellites. The driver gives them, when they are [asked directly](../drivers/qcgnss.md#ioctl-0x22004c--ioctl_gnss_get_fixdata).
- **End before the response time**: a single request of 300 s, with another request running at its beginning, ended after 123 s with the engine 3 (Wi-Fi) and 0x800B0101 (`CERT_E_EXPIRED`), while the clock of the phone was right. The certificate of the online positioning service is the likely cause ?
- **Delays**: the first GPS position came after 39 s outside, and the next ones in about 0.25 s while the GPS was still on. The accuracy was between 4 and 19 m. There was no position indoors.

### Geolocator

`WDG::GeolocatorImpl` object:

| Offset | Size | Comment |
|--------|------|---------|
| 0x20 | 4 | `DesiredAccuracy`: 0 = default, 1 = high |
| 0x24 | 0x0C | `DesiredAccuracyInMeters` (reference in the global interface table) |
| 0x30 | 8 | `MovementThreshold` (double) |
| 0x38 | 4 | `ReportInterval` |
| 0x3C | 4 | Location status, starts at 4 (`NotInitialized`) |
| 0x40 | 4 | ID of the next asynchronous operation, starts at 1 |
| 0x44 | 0x0C | `StatusChanged` handlers |
| 0x50 | 0x0C | `PositionChanged` handlers |
| 0x5C | 0x18 | Critical section of the handlers and of the start / stop |
| 0x74 | 0x18 | Critical section of the session |
| 0x8C | 4 | Location session (cookie in the global interface table) |
| 0x90 | 4 | Notification event of the session |
| 0x94 | 4 | Thread pool wait |
| 0x98 | 4 | Tracking active |
| 0x9C | 4 | Callback running |
| 0xA0 | 4 | Thread of the callback |
| 0xA4 | 4 | Registration of the application state notification |
| 0xA8 | 0x28 | Subscription to the [master switch](#wnf-states) state |
| 0xD0 | 1 | Application suspended |

The desired accuracy sent to the service is `DesiredAccuracyInMeters` if it's set. Otherwise it's 10 m for `High` and 500 m for `Default`. Setting `DesiredAccuracy` clears `DesiredAccuracyInMeters`.  
The four properties can't be changed while the tracking is active: the setters return `E_ABORT`.

`LocationStatus` (0x10013C84): while the tracking is stopped, it asks the service for the master switch. The status is `NotInitialized` if location is on, and `Disabled` if it's off or if the service can't be reached.

Conversion of a result to a status (0x10013894): success → `Ready`, `E_ABORT` or `E_ACCESSDENIED` → `Disabled`, any other error → `NoData`. `Initializing` is set just before a session is created. `NotAvailable` is never set by this DLL.

#### Position request

`GetGeopositionAsync()` calls `GetGeopositionAsync(maximumAge, timeout)` (0x10012FAC) with an age of 0 and a timeout of 120 s. The latter creates a `WDG::GetGeopositionOperationImpl` object, an asynchronous operation:

1. `InitializeAndStart` (0x10016080) registers for the application state (`PsmRegisterAppStateChangeNotification`). If the application is suspended, the request only starts when it resumes.
2. `StartInternal` (0x10015E1C) creates a [session](#session) of type 1 and starts it. The timeout is only given to the service: there's no timer in the DLL.
3. `SessionCompletionHandler` (0x10015AE0) runs when the event is set: it reads the new position. If its status is a success, the `Geoposition` is stored for `GetResults`; otherwise the operation fails with this HRESULT.
4. The session is stopped and released by a thread pool callback (`OperationClosureWorker`, 0x10014A88).

When the application is suspended during the request, the session is stopped. On resume, a new one is created with the same age and timeout: the timeout starts again from 0.

#### Tracking

The tracking starts when the first handler is added, for `PositionChanged` as well as `StatusChanged` (`AddEventHandler`, 0x10014664 and 0x100146F8). `MovementThreshold` or `ReportInterval` must be set before, otherwise the call fails with `E_ABORT` and message [2002](#error-messages). A failure of the start itself isn't returned to the application, it only changes the status.

`InitializeAndStartTracking` (0x100144E8):
1. Fails with `E_ABORT` and message 2003 if the application is suspended.
2. Registers for the application state.
3. Subscribes to the WNF state [WNF_LFS_MASTERSWITCH_STATE](#wnf-states).
4. `StartTrackingOperation` (0x1001412C): creates the session, registers the wait and starts the session. If both properties are set, `MovementThreshold` is used and `ReportInterval` is ignored. The threshold is truncated to an integer, with a minimum of 1 m.

`TrackingEventsHandler` (0x10013CB0) is called for each position: it updates the status, raises `PositionChanged` if the position is valid, and arms the wait again.

The tracking is stopped by:
* the removal of the last handler (`DeinitializeAndStopTracking`, 0x10012304)
* the suspension of the application (`PsmApplicationStateChangeHandler`, 0x10014294). It starts again on resume

When location is turned on again and the status is `Disabled`, `MasterSwitchChanged` (0x100142F8) stops the session and starts a new one. Nothing is done when location is turned off: the DLL relies on the service to report an error.

### Geopoint and Geocircle

The factories return `E_INVALIDARG` if the latitude isn't between -90 and 90, if the altitude reference system is greater than 4, or if the radius isn't greater than 0. The longitude isn't rejected but brought back to ]-180, 180] (`GetStandardRangeLongitude`, 0x1001098C). The default spatial reference ID is 4326 (WGS 84).  
A `Geopoint` built from a position of the service has the altitude reference system 1 (`Terrain`), or 0 (`Unspecified`) if the altitude is unknown.

### Geofence

`ValidateParametersAndCreateGeofence` (0x10019C74) returns `E_INVALIDARG` unless:
* the shape is a `Geocircle`, with a radius between 0.1 m and 10 018 754.3 m (a quarter of the circumference of the Earth) and the spatial reference ID 4326
* the dwell time, the start time and the duration aren't negative
* the monitored states are a combination of 1 (`Entered`), 2 (`Exited`) and 4 (`Removed`)
* the ID has 1 to 63 characters (message [3001](#error-messages))
* if the duration isn't 0: the end (start + duration) is in the future, and neither the time left nor the duration is shorter than the dwell time (message 3002)

| Constructor | Default values |
|-------------|----------------|
| `Geofence(id, geoshape)` | `Entered` and `Exited`, not single use, dwell time 10 s, no start time, no duration |
| `Geofence(id, geoshape, monitoredStates, singleUse)` | Dwell time 10 s, no start time, no duration. `monitoredStates` can't be `Removed` alone |
| `Geofence(id, geoshape, monitoredStates, singleUse, dwellTime)` | No start time, no duration |
| `Geofence(id, geoshape, monitoredStates, singleUse, dwellTime, startTime, duration)` | |

The object also implements the private interface `IGeofencePrivate` {0500E126-8668-4989-806B-73188E22F958}:

| Vtable offset | Method |
|---------------|--------|
| 0x18 | `SaveTo(GEOFENCE &)`: fills the [GEOFENCE](#geofence) structure, except the name |
| 0x1C | `SetSystemId(GEOFENCE_ID)` |
| 0x20 | `GetSystemId(GEOFENCE_ID *)` |

### GeofenceMonitor

`GeofenceMonitor.Current` (0x1002015C) returns a single object per process, created on first use. `WDG::Geofencing::CGeofenceMonitor`:

| Offset | Size | Comment |
|--------|------|---------|
| 0x20 | 4 | Collection of geofences |
| 0x24 | 8 | Client of `IGeofenceAppBoundary` (`shared_ptr`) |
| 0x2C | 4 | Signal notifier of the geofence changes |
| 0x30 | 4 | Signal notifier of the status changes |
| 0x34 | 0x0C | `GeofenceStateChanged` handlers |
| 0x40 | 0x0C | `StatusChanged` handlers |
| 0x4C | 4 | Registration of the application state notification |
| 0x50 | 1 | Signals connected |
| 0x54 | 4 | Subscription to [WNF_LFS_RUNNING_STATE](#wnf-states) |
| 0x58 | 4 | Number of notifications of this state |
| 0x5C | 0x18 | Critical section |

At creation (0x1001EEF4), it registers for the application state, connects to the service unless the application is suspended, subscribes to `WNF_LFS_RUNNING_STATE`, and fills the collection with the geofences already known by the service (`List`).

#### Connection to the geofences

`CGeofenceAppBoundaryClient` is a single object shared by the monitor, the collection and the triggers. `Connect` (0x1002107C) gets `IGeofenceAppBoundary` from the location manager and sets the authentication level to `RPC_C_AUTHN_LEVEL_PKT_PRIVACY` with impersonation.  
Every call to the service goes through `InvokeWithRetry` (0x100213D4). If the result is an RPC error (facility 1, or a Win32 error from 1700 to 1999), it disconnects, connects again and repeats the call. The number of attempts isn't limited; the loop ends if the connection itself fails.

#### Signals

When the first handler of an event is added, `ConnectSignalNotifierToServer` (0x1001BFC0):
1. calls `RegisterForChanges(type)` then `get_ForegroundEventName(type)`
2. creates a `Windows.System.Threading.Core.SignalNotifier` on this named event, and enables it

`Invoke` (0x1001D384) is called when the event is set. It raises `GeofenceStateChanged` or `StatusChanged` according to the notifier, then enables the notifier again. The arguments of the event are empty: the application has to call `ReadReports` or read `Status`.

The signals are disconnected when the last handler is removed and when the application is suspended. They're connected again on resume, and when the location service restarts (`OnServiceRestarted`, 0x1001CC34).

> [!NOTE]
> `OnResume` (0x1001C340) uses the test of the "remove handler" functions (at most one handler) to choose the signals to connect. An event without any handler is therefore registered in the service, and an event with two handlers or more isn't connected again after a suspension or a restart of the service.

#### Properties and methods

* `Status` (0x1001BEBC): `get_MonitoringStatus`. The values are the same as `GeofenceMonitorStatus` (0 = ready, 1 = initializing, 2 = no data, 3 = disabled, 4 = not initialized, 5 = not available). It's 5 when the call fails.
* `LastKnownGeoposition` (0x1001B44C): creates a session of type 1 with the accuracy type 2 (any), and reads `get_CachedPositionInfo` without starting it. If the service refuses, it returns `S_OK` and a null position.
* `ReadReports` (0x1001F610): `GetGeofenceStateChangedReports`, converted to a list of `GeofenceStateChangeReport`, in the order given by the service. The `Geofence` of a report is the object of the collection with the same ID, or a new object if it's no longer there.

#### Collection of geofences

`CGeofenceCollection` is the `IVector<Geofence>` returned by `Geofences`. Its changes are sent to the service, then applied to the local list:

| Method | Service call |
|--------|--------------|
| `InsertAt` (0x10023CB4) | `Add`. The ID returned by the service is stored in the `Geofence`. 0x800702BA is reported with message [4001](#error-messages) (ID already used) |
| `RemoveAt` (0x10023920) | `Remove`. `HRESULT_FROM_WIN32(ERROR_INVALID_DATA)` is ignored: the geofence is still removed from the list |
| `Clear` (0x100235D8) | `RemoveAllGeofences` |
| `Append`, `SetAt`, `RemoveAtEnd`, `ReplaceAll` | Built with the methods above |

The other methods only read the local list.

### LocationTrigger

Background trigger for the geofences. The object (`CLocationTrigger`) also has the interface `IBackgroundTrigger`, used when the background task is registered.

| Offset | Size | Comment |
|--------|------|---------|
| 0x18 | 16 | GUID of the event in the system events broker |
| 0x28 | 4 | Trigger type. Only 0 (`Geofence`) is supported |

* `Create` (0x1001A87C): returns `E_INVALIDARG` if the type isn't 0. Calls `SebCreateLocationEvent(30, &guid)` (meaning of 30 ?), then gives the GUID to the service with `AddTrigger(type, guid)`. The event is deleted (`SebDeleteEvent`) if the service refuses it.
* `Delete` (0x1001AA58): `RemoveTrigger(guid)`, then `SebDeleteEvent`.
* `get_EventId` returns the GUID, `get_SqmId` returns the type + 150.

### Error messages

String resources, given to the application with `RoOriginateErrorW` (`GeolocationHelper::OriginateError`, 0x1001199C):

| ID | Text |
|----|------|
| 1001 | Your App does not have permission to access location data. Make sure you have defined ID_CAP_LOCATION in the application manifest and that on your phone, you have turned on location by checking Settings > Location. |
| 2001 | Tracking location sessions are not supported for Background Agents. (not used) |
| 2002 | You must set the MovementThreshold property or the ReportInterval property before adding event handlers. |
| 2003 | Tracking operations cannot be started while the application is being suspended. |
| 3001 | The name of a geofence cannot be an empty string nor exceed 63 characters. |
| 3002 | An expired geofence, or a geofence with an expiration time smaller than the provided Dwell Time, cannot be added to the system. |
| 4001 | A geofence with the same Id already exists for the application. |

### WNF states

Version 1, well-known, system scope, not permanent.

| Name | Owner, sequence | Data | Action |
|------|-----------------|------|--------|
| 0x41950821A3BC1075 `WNF_LFS_RUNNING_STATE` (`.text:0x10001408`) | `LFS`, 2 | 4: non-zero = service running | Subscribed by [GeofenceMonitor](#geofencemonitor) (`OnWnfEvent`, 0x1001CE70): connects the signals again. The first notification is ignored |
| 0x41950821A3BC1875 `WNF_LFS_MASTERSWITCH_STATE` (`.text:0x10001410`) | `LFS`, 3 | 4: non-zero = location on | Subscribed by the [tracking](#tracking) of `Geolocator`: starts the session again |

Both names are also present in `LocationFramework.dll`, the likely publisher ?

### ETW

Provider `Microsoft-WindowsPhone-LocationServiceProvider` {4D13548F-C7B8-4174-BB7A-D7F64BF22D29}, registered in `DllMain` (enable callback 0x1000E6C4, enable bits at 0x1002A780). All the events have the version 0, the level 4 (information) and the opcode 0.

| Event | Name | Task | Keyword | Enable bit | Written when |
|-------|------|------|---------|------------|--------------|
| 15 | `GenericOperationResult` | 0 | 0x5 | 0x8 | A geofence function fails: HRESULT, source file and line |
| 500 | `GeolocationStartOperation` | 50 | 0x844 | 0x10 | A position request or a tracking starts |
| 501 | `GeolocationStartOperationResult` | 50 | 0x844 | 0x10 | Result of the start |
| 502 | `GeolocationEventHandler` | 50 | 0x864 | 0x20 | Position received: status, latitude, longitude, accuracy |
| 503 | `GeolocationStopTrackingOperation` | 50 | 0x864 | 0x20 | The tracking stops |
| 525 | `GfClientOperationAddGeofence` | 51 | 0x804 | 0x2000000 | `InsertAt` |
| 526 | `GfClientOperationRemoveGeofence` | 51 | 0x804 | 0x2000000 | `RemoveAt` |
| 527 | `GfClientOperationClearAllGeofences` | 51 | 0x804 | 0x2000000 | `Clear` |
| 528 | `GfClientRegisterForChanges` | 51 | 0x804 | 0x2000000 | A handler is added to the monitor |
| 529 | `GfClientUnregisterForChanges` | 51 | 0x804 | 0x2000000 | A handler is removed from the monitor |
| 530 | `GfClientReadGeofenceReports` | 51 | 0x804 | 0x2000000 | `ReadReports` |
| 531 | `GfClientSignalled` | 51 | 0x804 | 0x2000000 | The service signals a change: trigger type |
| 532 | `GfClientCreateTrigger` | 51 | 0x804 | 0x2000000 | `LocationTrigger` created |
| 533 | `GfClientDeleteTrigger` | 51 | 0x804 | 0x2000000 | `LocationTrigger` deleted |
| 534 | `GeofenceData` | 51 | 0x804 | 0x2000000 | For each geofence already known by the service, at the creation of the monitor |
| 550 | `GeofenceOperationResult` | 51 | 0x804 | 0x2000000 | A geofence operation fails: failed expression and HRESULT |
| 558 | `GeofenceReport` | 51 | 0x4 | 0x4000000 | For each report read by `ReadReports` |

> [!NOTE]
> The coordinates are written in clear in the events 502, 525, 526, 534 and 558.
