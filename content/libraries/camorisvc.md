## CamOriSvc.dll

Nokia camera orientation service: gives the accelerometer samples to the camera driver while the camera is powered on.  
`CamOriSvc.dll` is a small service DLL (15 872 bytes, 55 functions, about half of them CRT). It waits for the camera state event of [nokia_cam_esp.sys](../drivers/nokia_cam_esp.md#named-event), opens the accelerometer with `wpSensors.dll` when the camera is powered on, sends each sample (X, Y, Z) to the ESP driver, and closes the accelerometer when the camera is powered off. The camera driver [qccamavs8930.sys](../drivers/qccamavs8930.md#ioctl-0x222410-0x222414-0x222424--esp) then reads the last sample and turns it into one of 4 orientations.  
It isn't a standard `svchost` DLL (there's no `ServiceMain` export): it's a plug-in of the Nokia OEM Service Host, `OEMServiceHost.exe` (not documented here), see [Service host](#service-host). The service name is `CamOriSvc`.

Location on the phone: ?  

### Imports

| DLL | Functions |
|-----|-----------|
| wpSensors.dll | `SensorOpen`, `SensorStart`, `SensorStop`, `SensorEnableIdleOperation` |
| api-ms-win-devices-config-l1-1-0.dll | `CM_Get_Device_Interface_List_SizeW`, `CM_Get_Device_Interface_ListW` |
| api-ms-win-core-file-l1-2-0.dll | `CreateFileW` |
| api-ms-win-core-io-l1-1-1.dll | `DeviceIoControl` |
| api-ms-win-core-handle-l1-1-0.dll | `CloseHandle` |
| api-ms-win-core-synch-l1-2-0.dll | `CreateEventW`, `SetEvent`, `WaitForMultipleObjectsEx` |
| api-ms-win-service-core-l1-1-1.dll | `SetServiceStatus` |
| api-ms-win-service-winsvc-l1-2-0.dll | `RegisterServiceCtrlHandlerW` |
| api-ms-win-core-debug-l1-1-1.dll | `OutputDebugStringA`, `OutputDebugStringW` |
| api-ms-win-core-errorhandling-l1-1-1.dll | `GetLastError` |
| api-ms-win-core-util-l1-1-0.dll | `EncodePointer`, `DecodePointer` |
| api-ms-win-core-profile-l1-1-0.dll | `QueryPerformanceCounter` |
| api-ms-win-core-processthreads-l1-1-1.dll | `GetCurrentThreadId` |
| api-ms-win-core-sysinfo-l1-2-0.dll | `GetTickCount64`, `GetSystemTimeAsFileTime` |
| MSVCR110.dll | `operator new`/`delete`, `vsprintf_s`, `printf`, `free`, `_malloc_crt`, `_calloc_crt`, `_initterm`, `_initterm_e`, `_amsg_exit`, `_onexit`, `__dllonexit`, `_lock`, `_unlock`, `__CppXcptFilter`, `__C_specific_handler`, `__clean_type_info_names_internal` |

The util, profile, processthreads and sysinfo imports, and all of MSVCR110 except `new`/`delete`, `vsprintf_s` and `printf`, are the Visual C++ DLL CRT startup and `/GS` security cookie code.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| [nokia_cam_esp.sys](../drivers/nokia_cam_esp.md) | `CreateFileW` on the first device interface `{E5FDE9D7-7A0E-4048-81BB-A77CAF7B349F}` ([Open](#open-sub_1000112c)) | Camera state, and destination of the samples |
| `OEMServiceHost.exe` | Loads the DLL and calls [GET_SVC](#get_svc-0x100015b0) | Service process, log and service status |

No DLL is loaded at run time, no process or COM server is started, and no file or registry value is read.

### Exports

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 1 | `GET_SVC` | 0x100015B0 | Host context object. Returns the service object |

### Startup

`start` (`_DllMainCRTStartup`, 0x10002064): `__security_init_cookie`, then the usual `dllmain_dispatch` (`sub_10001F68`). `DllMain` (`sub_10001580`) only returns TRUE.

### Service host

`OEMServiceHost.exe` ("Nokia OEM Service Host") wasn't analysed. According to its strings, it's started with `-k <svcgrpname>`, reads its list of plug-ins from the subkeys of `HKLM\SOFTWARE\OEM\Nokia\NokiaSvcHost\Plugins` (values `Path`, `Args`, `Enabled`; the root key is a guess ?), loads the DLL and gets `GET_SVC` by name. It unloads the DLL when the plug-in's main function returns FALSE, which is what `CamOriSvc.dll` always does.  
Other DLLs with a `GET_SVC` export (not documented here): `BatteryHelperPluginSvc.dll`, `DlnaPluginSvc.dll`, `FeedbackService.dll`, `Flip2SilenceService.dll`, `LifeTimerService.dll`, `MrqSvc.dll`, `NdtkSvc.dll`, `NokCgSvc.dll`.

#### GET_SVC (0x100015B0)

Stores the host context in `dword_10005240` and returns the static service object (`off_10005010`, only a vtable pointer).

Vtable of the service object (0x10003C50):

| Offset | Function | Comment |
|--------|----------|---------|
| 0x00 | `sub_100015A0` | Returns the service name, `L"CamOriSvc"` |
| 0x04 | `sub_100015E0` | Returns the address of the main function, [Main](#main-sub_100015f0) |

Methods of the host context used by the DLL. The service object is always the first parameter:

| Vtable offset | Parameters | Use |
|---------------|------------|-----|
| 0x04 | service object, `const char *` | Log a message |
| 0x08 | service object, `SERVICE_STATUS *` | Called after each `SetServiceStatus` with the same status (log of the state ?) |

### Global state

| Address | Size | Comment |
|---------|------|---------|
| `.data:0x1000500C` | 4 | Next service checkpoint, starts at 1 |
| `.data:0x10005010` | 4 | Service object |
| `.data:0x10005218` | 0x1C | `SERVICE_STATUS` |
| `.data:0x10005234` | 4 | Service status handle |
| `.data:0x10005238` | 4 | Accelerometer handle, 0 = closed |
| `.data:0x1000523C` | 4 | Stop event (unnamed, manual reset) |
| `.data:0x10005240` | 4 | Host context |
| `.data:0x10005244` | 4 | `CameraDriverOrientationInterface` object |

### Main (sub_100015F0)

`CameraOrientationSvc::Main`:
1. `RegisterServiceCtrlHandlerW(L"CamOriSvc", …)` with the [control handler](#control-handler-sub_100018ac). Returns if it fails.
2. Reports `SERVICE_START_PENDING` (type `SERVICE_WIN32_SHARE_PROCESS`, wait hint 3000 ms).
3. Creates the stop event and the [CameraDriverOrientationInterface](#cameradriverorientationinterface) object, and [opens](#open-sub_1000112c) the ESP driver.
4. Calls [OnCameraEvent](#oncameraevent-sub_100019d8) once, in case the camera is already on. A failure is only logged.
5. Reports `SERVICE_RUNNING`, accepting `SERVICE_ACCEPT_STOP` and `SERVICE_ACCEPT_SHUTDOWN`.
6. Waits without timeout for the stop event and the camera event (`WaitForMultipleObjectsEx`). Camera event: `OnCameraEvent`, whose result is ignored, then waits again. Stop event or wait error: leaves the loop.
7. Reports `SERVICE_STOP_PENDING`, closes the ESP driver, deletes the object and reports `SERVICE_STOPPED` with the error code. Always returns 0.

If the ESP driver can't be opened, the service stops at once with the error: there's no retry and no device arrival notification.

> [!NOTE]
> `Main` doesn't close the accelerometer when the service stops. If the camera is on at that time the sensor isn't stopped, and a sample can still reach the callback while the object is being deleted. Once the object pointer is 0, the callback only logs "ERROR: cam==0".

#### Control handler (sub_100018AC)

`SERVICE_CONTROL_STOP` and `SERVICE_CONTROL_SHUTDOWN` report `SERVICE_STOP_PENDING`, set the stop event, and report the status again. `SERVICE_CONTROL_INTERROGATE` and the other controls are only logged.

### OnCameraEvent (sub_100019D8)

Reads the [status flags](#ioctls) of the ESP driver into the object, then tests bit 0 ("IsAccelerometerDataRequested", the camera is powered on):
* 1: [OpenAccelerometer](#openaccelerometer-sub_10001a48)
* 0: [CloseAccelerometer](#closeaccelerometer-sub_10001b20)

Returns 5023 (`ERROR_INVALID_STATE`) if the object doesn't exist.

### OpenAccelerometer (sub_10001A48)

Does nothing if the accelerometer is already open. Otherwise:
1. `SensorOpen(0, 0)`: sensor type 0, the [accelerometer](../drivers/wpsensorsclx.md). The second parameter is ?
2. `SensorEnableIdleOperation(handle, 1)`: keeps the sensor running during the low power epoch (see [IOCTL 0x220024](../drivers/wpsensorsclx.md#ioctl-0x220024--enableidleoperation)).
3. `SensorStart(handle, OnAccelerometerSample, 0, 33000)`: the last parameter is the interval in µs ?, about 30 samples per second.

If step 2 or 3 fails, it calls `SensorStop` and forgets the handle without closing it.

### CloseAccelerometer (sub_10001B20)

`SensorStop`, `SensorEnableIdleOperation(handle, 0)`, then `CloseHandle`. The errors of the first two calls are only logged.

### OnAccelerometerSample (sub_10001BC8)

Callback given to `SensorStart`. The second parameter is the sample, the first one isn't used. It calls `SendOrientationData` (`sub_10001364`), which copies the 3 floats at offset 0x18 of the sample into the input buffer of [IOCTL 0x22240C](#ioctls). There's no filter, no unit conversion and no rotation: the driver receives the raw X, Y, Z of the [accelerometer driver](../drivers/acckxtnk1000.md), in g.

### CameraDriverOrientationInterface

C++ class (vtable 0x100039DC, destructor only) that wraps the ESP driver, 16 bytes:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | vtable |
| 0x04 | 4 | Handle of the ESP driver, -1 = closed |
| 0x08 | 4 | Handle of the camera event |
| 0x0C | 4 | Last status flags read. Bit 0: camera powered on |

Its methods log with `sub_10001008`: `OutputDebugStringA` and `printf`, not the log of the host.

#### Open (sub_1000112C)

1. Finds the ESP driver (`FindFirstDeviceName`, `sub_10001424`): first entry of `CM_Get_Device_Interface_ListW` for `{E5FDE9D7-7A0E-4048-81BB-A77CAF7B349F}`.
2. `CreateFileW` with `GENERIC_READ | GENERIC_WRITE`, shared for reading and writing.
3. `CreateEventW(NULL, FALSE, FALSE, L"CamDrvOrientationInterfaceUpdate")`: **auto-reset** event.
4. Sends IOCTL 0x222400 (`SendRegistrationMessage`, `sub_100014C0`). The driver then opens the event by its name, `\BaseNamedObjects\CamDrvOrientationInterfaceUpdate`.

The event is created before the IOCTL, so the driver opens this auto-reset event instead of creating its own notification event. This is why nobody has to reset it.

| Error returned | When |
|----------------|------|
| 183 (`ERROR_ALREADY_EXISTS`) | Already open |
| 87 (`ERROR_INVALID_PARAMETER`) | `CM_Get_Device_Interface_List_SizeW` failed |
| 14 (`ERROR_OUTOFMEMORY`) | No memory for the list |
| 321 (`ERROR_DEVICE_ENUMERATION_ERROR`) | `CM_Get_Device_Interface_ListW` failed |
| 3 (`ERROR_PATH_NOT_FOUND`) | No list returned |
| 6 (`ERROR_INVALID_HANDLE`) | `CreateFileW` failed |
| `GetLastError` | `CreateEventW` or the IOCTL failed |

#### Close (sub_10001234)

Closes the driver and the event. `SendUnregistrationMessage` only writes its name in the log: no IOCTL is sent, and the driver keeps its reference to the event.

### IOCTLs

Sent to [nokia_cam_esp.sys](../drivers/nokia_cam_esp.md), all with Device 0x22, FILE_ANY_ACCESS and METHOD_BUFFERED.

| IOCTL | Function | Sent by | InputBuffer size | OutputBuffer size | Use |
|-------|----------|---------|------------------|-------------------|-----|
| [0x222400](../drivers/nokia_cam_esp.md#ioctl-0x222400) | 0x900 | `SendRegistrationMessage` (`sub_100014C0`) | 0 | 0 | Make the driver open the camera event |
| [0x222408](../drivers/nokia_cam_esp.md#ioctl-0x222408) | 0x902 | `UpdateStateFromCameraDriver` (`sub_10001298`) | 0 | 4 | Read the status flags. Any other size returned: error 13 (`ERROR_INVALID_DATA`) |
| [0x22240C](../drivers/nokia_cam_esp.md#ioctl-0x22240c) | 0x903 | `SendOrientationData` (`sub_10001364`) | 16 | 0 | Write a sample |

Inputbuffer of 0x22240C:  
| Bytes | Value | Comment |
|-------|-------|---------|
| 00-03 | 01 00 00 00 | Data valid, always 1 |
| 04-07 | | X (float), sample +0x18 |
| 08-0B | | Y (float), sample +0x1C |
| 0C-0F | | Z (float), sample +0x20 |

The driver considers the camera as powered off after 1800 samples that nobody reads ([reader timeout](../drivers/nokia_cam_esp.md#reader-timeout)): about 1 minute at 33 ms per sample. It then signals the event, and the service closes the accelerometer.

### Named objects

| Name | Type | Use |
|------|------|-----|
| `CamDrvOrientationInterfaceUpdate` | Auto-reset event | Created by the service, signaled by [nokia_cam_esp.sys](../drivers/nokia_cam_esp.md#named-event) when the camera state changes |
