## ngp_svc.exe

Nokia/Microsoft GNSS engine service ("Next Generation Positioning" ?), service name `nGpSvc`. It's the process that answers the location requests queued by [Qcgnss.sys](../drivers/qcgnss.md).  
`ngp_svc.exe` (223 624 bytes, 732 functions, C++, PDB `E:\build_e\subtask\9BE4833D_98\output\gnss\fre\ngp_svc.pdb`, build strings `Jan 28 2015` `15:58:14`) contains almost no positioning logic. It hosts a **message bus** implemented by [ngp_core.dll](../libraries/ngp_core.md), and connects it to the rest of the phone with a set of adapters: GNSS driver, GPS of the modem (QMI), cellular measurements (QMI), sensors, Wi-Fi scans, location server of Nokia (SLP), HTTP, files, power and audio state.  
The decisions are taken in [ngp_core.dll](../libraries/ngp_core.md) (engine: decodes the client requests, chooses the sources, predicts the orbits), in [ngp_aop.dll](../libraries/ngp_aop.md) (network positioning from cells and Wi-Fi, based on the common library [ngp_pos.dll](../libraries/ngp_pos.md)), and in `ngp_tp.dll`, which isn't analysed here (navigation with the inertial sensors). [ngp_slp.dll](../libraries/ngp_slp.md) is the connection to the location server of Nokia.

Location on the phone: `C:\Windows\System32\ngp_svc.exe`  

The names of the QMI messages below don't come from the binary: they're the public names of the Qualcomm services with the same service and message ids. The texts of the WPP traces aren't in the binary, so the names of the bus messages are descriptions.

### Imports

| DLL | Functions |
|-----|-----------|
| [qccium8930.dll](../libraries/qccium8930.md) | `qmi_client_notifier_init`, `qmi_client_get_service_list`, `qmi_client_init`, `qmi_client_register_error_cb`, `qmi_client_send_msg_sync`, `qmi_client_message_decode`, `qmi_client_release` |
| [ngp_aop.dll](../libraries/ngp_aop.md) | `posclient::IPositioning::open`, `posclient::IMeasurementsAdaptation::extensionId` |
| [ngp_pos.dll](../libraries/ngp_pos.md) | `posclient::schema::PositionEstimate`: `create`, getters and setters |
| [ngp_slp.dll](../libraries/ngp_slp.md) | `SlpGwFactory::createSlpGw`, `SlpGwRequestParam`: constructor, destructor, `setStringAttribute`, `setUIntAttribute`, `setPtrAttribute` |
| CmOemUtil.dll | `ActivateCellularConnection`, `DeactivateCellularConnection` |
| [npetsec.dll](../libraries/npetsec.md) | `NPETSEC_Init`, `NPETSEC_ReadImeiStr`, `NPETSEC_Deinit` |
| wpSensors.dll | `SensorOpen`, `SensorStart`, `SensorStop`, `SensorEnableIdleOperation` |
| [wlanapi.dll](../libraries/wlanapi.md) | `WlanOpenHandle`, `WlanCloseHandle`, `WlanEnumInterfaces`, `WlanRegisterNotification`, `WlanScan`, `WlanGetAvailableNetworkList`, `WlanGetNetworkBssList`, `WlanFreeMemory` |
| [WINHTTP.dll](../libraries/winhttp.md) | `WinHttpOpen`, `WinHttpConnect`, `WinHttpOpenRequest`, `WinHttpAddRequestHeaders`, `WinHttpSendRequest`, `WinHttpReceiveResponse`, `WinHttpQueryHeaders`, `WinHttpReadData`, `WinHttpGetProxyForUrl`, `WinHttpGetIEProxyConfigForCurrentUser`, `WinHttpCloseHandle` |
| RPCRT4.dll | `RpcServerUseProtseqW`, `RpcServerInqBindings`, `RpcEpRegisterW`, `RpcServerRegisterIf3`, `RpcServerUnregisterIfEx`, `RpcBindingVectorFree`, `RpcAsyncCompleteCall`, `RpcAsyncAbortCall`, `RpcServerTestCancel`, `NdrServerCall2`, `NdrAsyncServerCall`, `I_RpcExceptionFilter` |
| SecurityRuntime.dll | `QueryTransientObjectSecurityDescriptor`, `FreeTransientObjectSecurityDescriptor` |
| api-ms-win-service-core-* | `StartServiceCtrlDispatcherW`, `RegisterServiceCtrlHandlerExW`, `SetServiceStatus` |
| api-ms-win-power-setting-* | `PowerSettingRegisterNotification`, `PowerSettingUnregisterNotification` |
| api-ms-win-core-com-* | `CoInitializeEx`, `CoUninitialize`, `CoCreateInstance`, `CoCreateInstanceFromApp`, `PropVariantClear` |
| api-ms-win-core-file / io / registry / libraryloader-* | `CreateFileW`, `DeviceIoControl`, `GetOverlappedResult`, `GetOverlappedResultEx`, `Reg*`, `LoadLibraryExW`, `GetProcAddress` |

The rest is synchronisation, threads, WPP tracing (`api-ms-win-eventing-classicprovider`) and the C runtime (`MSVCR120.dll`). The binary has no exports.

### Dependencies

| File | How | Use |
|------|-----|-----|
| [ngp_core.dll](../libraries/ngp_core.md) | `LoadLibraryExW` + `GetProcAddress` (`sub_407D24`) | Message bus and engine, see [Core](#core) |
| `ngp_tp.dll` | `LoadLibraryExW` + `GetProcAddress` (`sub_420F80`). Optional | Navigation with the sensors, see [Inertial navigation](#inertial-navigation) |
| COM server of CLSID `{9D27B916-4F17-4EE8-A71C-D84222993D64}` (DLL ?) | `CoCreateInstanceFromApp`, IID `{17AE6DC1-3723-4085-99BA-7160CDB8BFC1}` | "oemCellular" object (also used by [WlanCountrySvc.exe](./wlancountrysvc.md) and [ncsd.dll](../libraries/ncsd.md)): call state |
| COM server of CLSID `{BCDE0395-E52F-467C-8E3D-C4579291692E}` (`MMDeviceEnumerator`) | `CoCreateInstance`, IID `{A95664D2-9614-4F35-A746-DE8DB63617E6}` | Connection of a headset |
| `\\.\GnssDriver` ([Qcgnss.sys](../drivers/qcgnss.md)) | `CreateFileW`, `DeviceIoControl` | Client requests, see [Driver adapter](#driver-adapter) |
| `\\.\NokiaActivityDetectionDevice` (driver ?) | `CreateFileW`, `DeviceIoControl` | See [Activity detection device](#activity-detection-device) |
| `\DosDevices\NokiaBarometer` (driver ?) | `SensorOpen` | Barometer |
| `http://77.86.226.29/astnc/a.php` | WinHTTP | See [HTTP assistance data](#http-assistance-data) |
| Files of `%LOCALAPPDATA%`, `c:\data\shareddata\oem\public\ngp\`, `c:\data\test\`, `c:\data\users\public\documents\` | `fopen_s` | See [Files](#files) |

### Parameters

The command line isn't used: `wmain` (`sub_401F20`) only calls `StartServiceCtrlDispatcherW` for the service `nGpSvc`.

### Service

`ServiceMain` is `sub_401FCC`. The service runs in its own process (type 0x10) and accepts the controls stop, shutdown and preshutdown (0x105). Each of them (`sub_4023D0`) sets the state to stop pending, with a wait hint of 15 s, and signals the worker thread `sub_402844`:  
1. Reads the [registry](#registry) (`sub_402504`).
2. Creates the engine object (`sub_40E230`). The current directory becomes `%LOCALAPPDATA%`. The trace file is opened, `ngp_core.dll` is loaded, the current time is posted (message 0x0001, seconds since 1980-01-06), then the adapters are created. The failure of any adapter stops the service, except the one of `ngp_tp.dll`.
3. Sends the configuration to the core (message 0xA008, `sub_40F224`).
4. Runs the main loop (`sub_40ED88`), which waits for the service stop event and for a timer. The core programs this timer with a message 0x3000 (delay in ms at +0x0C, tolerance at +0x10, −1 = no timer), and gets a message 0x3008 when it expires.

To stop, the service posts a message 0xF00 and waits for the answer 0xE00 of the core.

### Core

`sub_407D24` gets the following [functions of ngp_core.dll](../libraries/ngp_core.md#exports):

| Function | Usage |
|----------|-------|
| `ngp_api_init`, `ngp_api_free` | Start and stop. `init` receives a table of callbacks of the service (0x43103C): memory, trace file, text log, tick count, critical sections |
| `ngp_api_create`, `ngp_api_send` | Allocates a message (type, size), posts it on the bus |
| `ngp_api_handler_add`, `ngp_api_handler_pop`, `ngp_api_handler_clean` | Registers a callback for a message type, removes it |
| `ngp_api_decode`, `ngp_api_clear`, `ngp_api_get_file` | Assistance data |
| `ngp_api_set_ephemeris`, `ngp_api_get_ephemeris`, `ngp_api_set_ephemeris_glo`, `ngp_api_get_ephemeris_glo` | GPS and GLONASS ephemerides |

Header of a message (same format as the [messages of Qcgnss.sys](../drivers/qcgnss.md#messages-exchanged-with-the-engine)):

| Offset | Size | Value | Comment |
|--------|------|-------|---------|
| 0x00 | 2 | e.g. 0x5003 | Message type |
| 0x02 | 2 | | Size of the message, header included |
| 0x04 | 4 | | Tick count, written by `ngp_api_create` |
| 0x08 | 4 | | Origin, parameter of `ngp_api_create`: 1 = message of the core. The messages of origin 0 advance its [clock](../libraries/ngp_core.md#ngp_api_send-0x10004980) |
| 0x0C | | | Content. Often a number of elements, then the elements: WORD type, WORD size (these 4 bytes included), data |

Most adapters copy the messages they receive into a list and process them in a worker thread, which is created on demand and ends after 10 s without work (60 s for the HTTP and SLP ones).

#### Messages

"To" = the core or another adapter asks something to this adapter. "From" = posted by this adapter.

| Adapter | Constructor | To | From |
|---------|-------------|----|------|
| Main loop | `sub_40E230` | 0x3000, 0xE00 | 0x0001, 0x3008, 0xF00, 0xA008 |
| [Driver](#driver-adapter) | `sub_40C74C` | 0x4000, 0x4014, 0x4015 | Every message read from the driver, 0x4004 (driver lost) |
| [Phone state](#phone-state) (`nGpAiding`) | `sub_402D7C` | 0x8000 | 0x8004, 0x8008 |
| Ephemerides | `sub_410104` | 0x9000, 0x9005 | 0x9004 |
| [Sensors](#sensors) | `sub_41CE18` | 0xF000 | 0xF00A, 0xF00D, 0xF00E, 0xF010, 0xF011 |
| [Network positioning](#network-positioning) (`nGpAop`) | `sub_405298` | 0x6000, 0x1102, 0x1103, 0x1304, 0x130C, 0x7002 | 0x1100, 0x6008, 0x7000 |
| [SLP gateway](#slp-gateway) (`nGpSlp`) | `sub_41FD88` | 0xE000 | 0xE004, 0xE008 |
| [Inertial navigation](#inertial-navigation) | `sub_420D48` | 0xF000, 0xF00A, 0xF00D, 0xF00E, 0xF011, 0x8008, 0x5041 | 0x5040 |
| [HTTP](#http-assistance-data) | `sub_40B32C` | 0x2000, 0x9000 | The answer of the server |
| [Files](#files) | `sub_40C32C` | 0xC000 | 0xC004 |
| [Wi-Fi scans](#wi-fi-scans) | `sub_423C84` | 0x7000 | 0x7002 |
| [Modem GPS](#modem-gps) | `sub_411748` (second parameter 0) | 0x5000 … 0x5032, 0xF00F, 0x1102, 0xF00 | 0x5002 … 0x5044 |
| [Modem geofences](#modem-gps) | `sub_411748` (second parameter 1) | 0x5000, 0x5045, 0x5047, 0xF00 | 0x5046, 0x5048, 0x5049, 0x504A |
| [Cells](#cells) | `sub_419444` | 0x1100, 0xF00 | 0x1101, 0x1102, 0x1103, 0x8008 |
| [Data connection](#data-connection) | `sub_40F4D4` | 0x5026 | 0x5027 |

The core also exposes its bus to other processes, see [RPC](#rpc).

### Driver adapter

`sub_40CFB0` opens `\??\GnssDriver` (`GENERIC_READ | GENERIC_WRITE`, not shared, overlapped).

- **Requests**: the thread `sub_40D814` loops on [IOCTL 0x220808](../drivers/qcgnss.md#ioctl-0x220808--engine-get-the-next-message) with an output buffer of 0xFFFF bytes. It checks that the size returned is ≥ 12 and equal to the WORD at +0x02, then posts the message on the bus without changing it. So the IOCTLs of the location clients (message 0x4013) are decoded by [ngp_core.dll](../libraries/ngp_core.md#client-requests), not by this program.
- **Answers**: the messages 0x4000, 0x4014 and 0x4015 of the core are sent as they are with [IOCTL 0x220804](../drivers/qcgnss.md#ioctl-0x220804--engine-post-a-message) (`sub_40D500`), up to 10 tries.
- When a read fails, the handle is closed and a message 0x4004 is posted. The device is opened again by the next message to send.

`sub_40D384` would send [IOCTL 0x22000C](../drivers/qcgnss.md#ioctl-0x22000c--ioctl_gnss_send_drivercommand) (540 bytes), but nothing calls it.

### Modem GPS

Two QMI clients of the location service of the modem (**QMI_LOC**, service 16; service object at 0x431428, `sub_418304`): one for the positions, one for the geofences. The service waits up to 65 s for the modem. The events are selected with `QMI_LOC_REG_EVENTS` (0x21): mask 0x3F0021FB for the first client, 0x408000 for the geofence client.  
A request (`sub_418BE8`) is sent with a timeout of 2 s, then its result is awaited in an indication with the same id, for 2 s too.

Bus to modem:

| Message | QMI | Size | Comment |
|---------|-----|------|---------|
| 0x5000, element 0xD8 | 0xA6 | 12 | Time ? |
| 0x5000, element 0xE8 | 0x38 `INJECT_UTC_TIME` | 16 | |
| 0x5000, element 0xF8 | 0x39 `INJECT_POSITION` | 128 | |
| 0x5000, element 0x108 | 0xA1 | 104 | GPS ephemeris |
| 0x5000, element 0x118 | 0xA2 | 56 | GLONASS ephemeris |
| 0x5000, element 0x128 | 0xA3 | 8 | Ionospheric model |
| 0x5000, element 0x148 | 0xA4 | 16 | UTC model ? |
| 0x5000, element 0x1A0 | 0xA0 | 0 | Version of the modem. The client is restarted first |
| 0x5000, element 0x1D0 | 0x35 `INJECT_PREDICTED_ORBITS_DATA` | 1044 | One part of an XTRA file |
| 0x5003 | 0x22 `START`, 0x23 `STOP` | 104, 1 | +0x0C session id, +0x0E 1 = start / 2 = stop, +0x10 interval in units of 100 ms (0 or 0xFFFF = 1 s) |
| 0x5007 | 0x3A `SET_ENGINE_LOCK` | | |
| 0x5008 | 0x44 `DELETE_ASSIST_DATA` | 1736 | Answer 0x5044 |
| 0x5009 | 0x4A `SET_OPERATION_MODE` | | Value of the message → mode: 1 → 3, 2 → 2, 4 → 4, 8 and 16 → 5, others → 1 |
| 0x5020 | 0x5C `INJECT_SUPL_CERTIFICATE`, 0x5D `DELETE_SUPL_CERTIFICATE` | 2008, 2 | 1 = add, 2 = delete, 3 = delete all. At most 2000 bytes, 10 slots, see [Registry](#registry). Answer 0x5021 |
| 0x5022 | 0x42 `SET_SERVER`, type 3 | 300 | URL of the SUPL server. Answer 0x5023 |
| 0x5032 | 0x42 `SET_SERVER`, types 2 and 1 | 300 | Two `a.b.c.d:port` strings (V2UPL MPC and PDE). Answer 0x5033 |
| 0x5024 | 0x54 `SET_PROTOCOL_CONFIG_PARAMETERS` | 60 | SUPL version. Answer 0x5025 |
| 0x5027 | 0x53 `INFORM_LOCATION_SERVER_CONN_STATUS` | 124 | See [Data connection](#data-connection) |
| 0x5029 | 0x34 `NI_USER_RESPONSE` | 1392 | Answer of the user to a network-initiated request |
| 0x5030 | - | - | Only stores the default time to answer in the registry (`NiTimeout`) |
| 0x5045 | 0x63 `ADD_CIRCULAR_GEOFENCE` | 48 | Answer 0x5046 |
| 0x5047 | 0x64 `DELETE_GEOFENCE` | 8 | Answer 0x5048 |
| 0x1102 | 0x6A | 24 | Current cell (MCC, MNC, LAC, cell id) |
| 0xF00F | 0x39 `INJECT_POSITION` | 128 | Altitude only, from the barometer |

Modem to bus:

| QMI indication | Message | Comment |
|----------------|---------|---------|
| 0x24 `EVENT_POSITION_REPORT` | 0x5002, element 0x68 | Position. The satellites of the last indication 0x25 are added in an element 0x158 |
| 0x25 `EVENT_GNSS_SV_INFO` | - | Kept for the next position |
| 0x26 `EVENT_NMEA` | 0x500A | |
| 0x27 `EVENT_NI_NOTIFY_VERIFY_REQ` | 0x5028 | Network-initiated request: SUPL, V2UPL or control plane. The texts are converted from GSM-7, UTF-8 or UCS-2 (`sub_416E5C`) |
| 0x28, 0x29, 0x2A `EVENT_INJECT_*_REQ` | 0x5002, element 0x1E0 | The modem asks for the time (1), orbits (4) or a position (2) |
| 0x2B `EVENT_ENGINE_STATE` | 0x5006 | 1 = on, 2 = off ? |
| 0x31 `EVENT_LOCATION_SERVER_CONNECTION_REQ` | 0x5026 | The modem needs a data connection to the SUPL server |
| 0x61 `EVENT_GEOFENCE_GEN_ALERT` | 0x504A | |
| 0x62, 0x80 (geofence breach) | 0x5049 | |
| 0xA9, 0xAA | 0x5002, elements 0x108, 0x118 | GPS, GLONASS ephemeris decoded by the modem |
| 0xAE | 0x5043 | Raw measurements ? |
| 0xAF | 0x5042, element 0x5000 | Data of one satellite ? |
| 0xB0 | 0x5042, element 0x5001 | Navigation message of one satellite: 3 DWORDs taken from the bits of the subframe ? |

### Cells

`sub_41AF98` opens a client of the network access service of the modem (**QMI_NAS**, service 3; service object at 0x42B678) and registers its indications (request 0x03, `sub_41B59C`).  
On a message 0x1100 with an element 0x1F0, `sub_41C900` reads the home network once (0x25 `GET_HOME_NETWORK` → message 0x1103), then `sub_41CA74` tries, until one gives a cell:  
1. 0x43 `GET_CELL_LOCATION_INFO`: GSM, WCDMA and LTE cells with their neighbours.
2. 0x6D: TD-SCDMA cell ?
3. 0x65 `GET_CDMA_POSITION_INFO`: CDMA base stations. This step can't work: the answer is written in the buffer of step 2, but the program reads another buffer, which it has just filled with zeros. No message is posted.

The result is a message 0x1102 with one element per technology:

| Element | Technology | Type given to [ngp_aop.dll](../libraries/ngp_aop.md) |
|---------|------------|------|
| 0x38 | GSM | 4 |
| 0x48 | WCDMA | 8 |
| 0x88 | TD-SCDMA ? | 0x20 |
| 0xC8 | LTE | 0x10 |
| 0x2F8 | CDMA | 3 |

| Indication | Message | Comment |
|------------|---------|---------|
| 0x4C `NETWORK_TIME` | 0x8008, element 0xD8 | Time given by the network (NITZ), converted to days and seconds since 1980 (`sub_41A940`) |
| 0x4E `SYS_INFO` | 0x1101 | Serving network: MCC, MNC, LAC, cell id and service state |

### Network positioning

The thread `sub_4077F4` opens the `posclient` library ([`IPositioning::open`](../libraries/ngp_aop.md#initoptions), with all its components) with an adaptation object (`nGpAopAdaptation`) that supplies the measurements:  
- cells (message 0x1102), converted to a [structure of 2836 bytes](../libraries/ngp_pos.md#cells) (`sub_406FBC`)
- [Wi-Fi access points](../libraries/ngp_pos.md#access-points) (message 0x7002, `sub_406D7C`). [ngp_pos.dll](../libraries/ngp_pos.md) ignores the ones whose SSID ends with `_nomap`
- positions of the engine (message 0x1304, `sub_406C74`): given at most once per second, and only when both axes of the error ellipse are between 0.1 and 500 m. The library uses them to [learn the position of the cells](../libraries/ngp_aop.md#learning), and to record [fingerprints](../libraries/ngp_aop.md#fingerprint-collection) that it uploads to Nokia

In the other direction, the library asks for cells (0x1100) and Wi-Fi scans (0x7000).  
A message 0x6000 (`sub_4070B0`) sets the [mode](../libraries/ngp_aop.md#modes) of the positioning (WORD at +0x0C = 3; the byte at +0x10 is 1 for `LowPowerMode`, 2 for `AccurateMode`, `ZeroPowerMode` otherwise), or closes and reopens the library after deleting its stored data (2). The position is returned by `sub_40744C` in a message 0x6008: latitude and longitude, horizontal uncertainty (CEP / 1.52), and altitude when it's known. A failure is a message 0x6008 of 16 bytes with the code 2001.

### Wi-Fi scans

`sub_424968` opens the WLAN API (version 2), takes the first interface and registers for the ACM notifications. The WORD at +0x0C of the message 0x7000 selects the operation:

| Value | Operation |
|-------|-----------|
| 0 | `WlanScan`. The results are sent when the scan complete notification (7) comes |
| 1 | Sends the known results (`WlanGetNetworkBssList`, `sub_424BBC`) |
| 2, 3 | Increments, decrements a counter that isn't used elsewhere |

The answer 0x7002 has 56 bytes per access point: BSSID, SSID, type, RSSI, frequency and time.

### Sensors

A message 0xF000 contains elements 0xF008 (start), 0xF018 (stop) and 0xF028 (rates), with a mask of sensors at +4 of the element:

| Mask | Source | Message | Content |
|------|--------|---------|---------|
| 0x0200 | QMI sensor manager (service 256 `SNS_SMGR`), sensors 0 and 10 (accelerometer and gyroscope) | 0xF00A | Time, 3 + 3 floats |
| 0x0020 | Same service, sensor 20 (magnetometer), and `SensorOpen(3)` | 0xF00D | Time, raw and calibrated field, accuracy |
| 0x0400 | `SensorOpen(-1, "\DosDevices\NokiaBarometer")` | 0xF00E | Time, pressure |
| 0x0010 | `SensorOpen(1)`, [proximity](../drivers/wpsensorsclx.md) | 0xF011 | State |
| 0x0100 | [Activity detection device](#activity-detection-device) | 0xF010 | Activity |

The sensors of `wpSensors.dll` are kept running during the low power epoch (`SensorEnableIdleOperation(handle, 1)`).  
The sensor manager (`sub_41E128`, service object at 0x431464) is used with the request 0x02 (`sub_41F544`, 272 bytes) and the indication 0x03 (`sub_41E79C`). The values are 16.16 fixed point numbers and the time is in 1/32768 s. The Z axis is inverted.  
The documented sensor drivers of the Lumia 520 are an accelerometer and a light/proximity sensor: the sources with a gyroscope, a magnetometer or a barometer should find nothing on this phone.

#### Activity detection device

`sub_4252E4` opens `\\.\NokiaActivityDetectionDevice` (`GENERIC_READ`, `FILE_SHARE_READ`). The driver isn't known.

| IOCTL | Device | Function | Access | Method | Input | Output | Usage |
|-------|--------|----------|--------|--------|-------|--------|-------|
| 0x80016004 | 0x8001 | 0x801 (2049) | FILE_READ_ACCESS | METHOD_BUFFERED | 0 | 16 | Capabilities: +0x04 flags (bit 0: the last 8 bytes are valid, bit 2: the 12-byte configuration is supported), +0x08 supported activities ? (0x23F by default) |
| 0x80016008 | 0x8001 | 0x802 (2050) | FILE_READ_ACCESS | METHOD_BUFFERED | 8 | 0 | Selects the activities: the mask, 0xA3F here. 0 = stop |
| 0x8001600C | 0x8001 | 0x803 (2051) | FILE_READ_ACCESS | METHOD_BUFFERED | 0 | 16 | Waits for the next event (thread `sub_425014`): +0x00 activity, +0x08 confidence ? |
| 0x80016010 | 0x8001 | 0x804 (2052) | FILE_READ_ACCESS | METHOD_BUFFERED | 12 | 0 | Same as 0x80016008, with one more DWORD (1) |

### Inertial navigation

`ngp_tp.dll` exports `tpp_initialize_tpn_free`, `tpp_advance_navigation_step`, `tpp_stop_navigation`, `tpp_process_gnss_pvt`, `tpp_process_barometer`, `tpp_process_magnetometer`, `tpp_process_call_information` and `tpp_get_api_version`. When the DLL is missing, the service runs without it.  
It's started by the [sensor](#sensors) mask 0x0201 (`sub_422034`) with 17 options, among them `DEVICE` = `phone`, `START_OPTION` = `sensors_reliable_wireless`, `GNSS` = `on` (`gnss_high_sensitivity_7`), `WIFI` = `off`, `SPEED` = `off`, `MISALIGNMENT` = `automatic`, `MODE_OF_TRANSIT` = `automatic`, `BAROMETER` and `MAGNETOMETER` = `on` or `off`.  
Each accelerometer/gyroscope sample (0xF00A) advances the navigation by one step (`sub_421B6C`), and the position is posted in a message 0x5040. The library also receives the positions of the GPS (0x5041), the pressure converted to an altitude, the magnetic field, and the state of the phone: call, headset, proximity. After an error it's restarted, 3 times at most.

### Phone state

The object `nGpAiding` receives a message 0x8000 with a mask of the states to follow, and answers 0x8004 with the bits it doesn't support (mask & 0xE3E3). The changes are posted in messages 0x8008:

| Mask | Source | Element | Value |
|------|--------|---------|-------|
| 0x0004 | Power setting `{5D3E9A59-E9D5-4B00-A6BD-FF34FF516548}` (power source) | 0x18 | 1 = battery, 2 = external power |
| 0x0008 | Power setting `{A7AD8041-B45A-4CAE-87A3-EECBB468A9E1}` (battery percentage) | 0x28 | 0 to 100 |
| 0x0800 | oemCellular object, notification 0x100000FE | 0x80B8 | Call state: 2 = in a call ?, 1 = no call ? |
| 0x1000 | Power setting `{02731015-4510-4526-99E6-E5A17EBD1AEA}` (monitor) | 0x98 | 1 = on, 2 = off |
| ? | `IMMNotificationClient`, audio endpoints with the form factor 5 (headset) | 0x80C8 | 2 = active (connected), 1 = any other state |

### SLP gateway

`nGpSlp` creates the gateway of [ngp_slp.dll](../libraries/ngp_slp.md) (`SlpGwFactory::createSlpGw(1)`), which exchanges data with the server `slp.pos.nlp.nokia.com` in HTTPS. It isn't SUPL, in spite of the name of the class. It gives it the content of the messages 0xE000 (`sub_4200E8`):

| Element | Operation |
|---------|-----------|
| 0xE030 | Connects to the gateway, with 5 strings and a number ([attributes](../libraries/ngp_slp.md#attributes) 1 to 5 and 101) |
| 0xE040 | Cancels the request whose id is at +0x14 |
| 0xE060 | Starts a request. Its data are given to the gateway when it asks for them (`sub_4202F8`). The BYTE at +0x14 is the priority (attribute 102), which the gateway ignores |

The result is a message 0xE004: element processed (+0x10), [status](../libraries/ngp_slp.md#status-codes) (+0x12) and id of the request (+0x14). The rest comes in messages 0xE008, with the [state of the network](../libraries/ngp_slp.md#network-conditions) (+0x0D), the final status (+0x0E) and an element at +0x14:

| Element | Content |
|---------|---------|
| 0xE010 | Data received: id of the request (+0x04), 2301 or 2303 (+0x08), size (+0x0A), data (+0x0C) |
| 0xE078 | End of the request: id (+0x04) |

### Data connection

When the modem asks for a connection to its SUPL server (message 0x5026), `sub_40FD80` calls `ActivateCellularConnection` of `CmOemUtil.dll` with the URL of the server (`SuplHslpAddress`). The connection is shared by the requests, with a counter, and closed by the last one.  
The answer 0x5027 contains the result (+0x11), the IP type (+0x13: 1, 2 or 3) and the APN (+0x14). It's sent to the modem, which opens the connection itself.

### HTTP assistance data

When the registry value `csEphemerides` isn't 0, `sub_40BCA8` sends the message 0x9000 (with the WORD at +0x0C = 0) to a server and posts its answer on the bus:

- `ActivateCellularConnection("http://77.86.226.29/")`, then the proxy of the user, if any
- `POST http://77.86.226.29/astnc/a.php`, port 80, user agent `NGP/1.0`, header `Content-Type: application/octet-stream;`
- the body is the message, and the answer (12 to 8196 bytes) must be a message too

> [!NOTE]
> The exchange is in clear text, without authentication, and only the size of the answer is checked: whoever controls the network or this address can post any message on the bus of the service. The default value of `csEphemerides` on the phone isn't known.

### Files

The core reads and writes its files with messages 0xC000 (`sub_40C3A4`): id at +0x0C, 1 = read / 2 = write at +0x0E, offset at +0x10, size at +0x14, data at +0x18. The answer is a message 0xC004.

| Id | File |
|----|------|
| 10 | `c:\data\shareddata\oem\public\ngp\ngp-configuration.ngp` |
| bit 0x200 set | `%LOCALAPPDATA%\orbits\<id>` (4 hexadecimal digits) |
| bit 0x100 set | `%LOCALAPPDATA%\cwp\<id>` |
| others | `%LOCALAPPDATA%\<id>` |

Trace files:

| File | Condition |
|------|-----------|
| `<tracePath>ngp-YYYY-MM-DD-hh-mm-ss.ngp` | `traceOn` ≠ 0 and `traceReduced` = 0. Every message of the bus, in binary |
| `<tracePath>ngp-YYYY-MM-DD-hh-mm-ss.ngr` | `traceOn` ≠ 0 and `traceReduced` ≠ 0. Without the messages marked 1 at +0x08 |
| `c:\data\users\public\documents\<id>\YYYY-MM-DD-hh-mm-ss` | `traceOn` = 0, if the folder `<id>` exists and doesn't contain a file `disable`. Reduced trace |
| `c:\data\test\ngp-YYYY-MM-DD-hh-mm-ss.dat` / `.txt` | `dataOn` ≠ 0. Data exchanged with `ngp_tp.dll` / calibration of the magnetometer |

`<id>` is computed from the IMEI: MD5 of the IMEI followed by `N`, written as `XXXX-XXXX-XXXX-XXXX` with the characters `0123456789ABCDEFGHJKLMNPQRSTWXYZ`. So a trace can be started on a retail phone by creating the right folder in the public documents.

### RPC

The service gives access to its bus with a local RPC server (`sub_409014`): `ncalrpc`, dynamic endpoint registered in the endpoint mapper, interface `{C970C4F7-20E1-4A2D-B723-A1FED1241319}` version 0.1. The security descriptors come from `QueryTransientObjectSecurityDescriptor` (`DefaultRpcAccess` and `InteropRPC\Interface`).

| Opnum | Function | Comment |
|-------|----------|---------|
| 0 | `sub_408458` | Connects. The client gives a GUID, `{5DF5E4C3-B9E7-4574-97CB-A11119FD3530}` or `{62EB5C24-A4B2-4ED0-9386-5A141D4A67DB}`, otherwise 0x80070005. Returns a context handle and an id |
| 1 | `sub_408664` | Disconnects |
| 2 | `sub_408B58` | Sets an option: 0 posts a message 0x7000, 1 posts a message 0x1200 |
| 3 | `sub_408DC8` | Asynchronous: completes when a message is available, with its size |
| 4 | `sub_408CD4` | Gets this message |
| 5 | `sub_408880` | Posts a message on the bus. Its size must match its header |
| 6 | `sub_408998` | Subscribes to a message type |
| 7 | `sub_408A78` | Unsubscribes |

About 10 messages are kept per client; when the queue is full it's emptied. The client isn't known: none of the other binaries searched (about 1400) contains the GUID of the interface or the two keys.  
A second server with the same functions, interface `{C970C4F7-20E1-4A2D-B723-A1FED1241320}`, is in the code but is never started (`sub_4099E4` has no caller).

### Registry

`HKLM\Software\OEM\Nokia\GPS`:

| Value | Type | Access | Comment |
|-------|------|--------|---------|
| `traceOn`, `traceReduced`, `traceFlush` | REG_DWORD | read | Trace file, see [Files](#files). `traceReduced` is 1 by default |
| `tracePath` | string | read | Folder of the traces, `c:\data\test\` by default |
| `dataOn` | REG_DWORD | read | Files of the inertial navigation |
| `sensors`, `barometricAltimeter`, `sensorEnhancedGNSS` | REG_DWORD | read | Given to the core (message 0xA008) |
| `astncTimer`, `astncTimerBg` | REG_DWORD | read | Same. Minimum delays between two requests of [assistance data](../libraries/ngp_core.md#assistance-data), after a session and after a background refresh, in ms. The core uses 900000 and 14400000 by default |
| `flashTime` | REG_DWORD | read | Multiplies the clock given to the core (tests) |
| `csEphemerides` | REG_DWORD | read | ≠ 0 enables the [HTTP assistance data](#http-assistance-data) |
| `SuplCert00` … `SuplCert09` | REG_SZ | read, write, delete | Name of the certificate in each of the 10 slots of the modem |
| `SuplHslpAddress` | REG_SZ | read, write | URL of the SUPL server |
| `NiTimeout` | REG_DWORD | read, write | Time given to the user to answer a network-initiated request, in ms. 30000 by default |
| `GPSForceDisableAudioNoiseCancellation` | REG_DWORD | (write) | 1 while the GPS engine is on, but this build never writes it: the flag that enables it (0x431A15) is never set |

`HKLM\Software\Microsoft\Windows NT\CurrentVersion\WUDF\Services\qcSensors\Parameters`: `NokiaCalibrationDataClasses`, `NokiaCalibrationDataErrorMargin`, `NokiaCalibrationDataR`, `NokiaCalibrationDataRmse`, `NokiaCalibrationDataUnreliability`, `NokiaCalibrationDataXo`, `NokiaCalibrationDataYo`, `NokiaCalibrationDataZo`. Calibration of the magnetometer, only copied to the `.txt` file (`sub_423798`).

### GUIDs

WPP control GUID:  
`{953F43B6-7324-4084-9153-AD43BD21BA0B}`

Interfaces implemented by `nGpAiding` (`IOemCellularModemExistenceChange`, `IOpaqueModemNotifications` and `IModemOpaqueCommandCompletion`, in an unknown order):  
`{A2CBC3C1-79D5-4F9D-A6F9-FDE497848EC1}`  
`{85A26F4E-CD62-4B6E-90A1-0D5E2D6EE3FF}`  
`{C9B4415B-0643-4855-BB04-A5354F038E62}`

Interface implemented by `nGpAidingClient` (`IMMNotificationClient`):  
`{7991EEC9-7E89-4D85-8390-6C703CEC60C0}`
