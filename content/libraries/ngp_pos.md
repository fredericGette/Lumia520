## ngp_pos.dll

Common library of the network positioning of Nokia (`posclient`): system functions, network, encryption, XML, and the classes that describe the cells, the Wi-Fi access points and the positions.  
In spite of its name it doesn't compute any position. That's done by [ngp_aop.dll](./ngp_aop.md), which is its main user. `ngp_pos.dll` also contains the converter of the measurements (cells, Wi-Fi, GNSS) given by [ngp_svc.exe](../applications/ngp_svc.md#network-positioning).  
It's imported by [ngp_aop.dll](./ngp_aop.md) (534 functions), [ngp_slp.dll](./ngp_slp.md) (26: threads, timers, files, identity of the phone) and [ngp_svc.exe](../applications/ngp_svc.md) (18: `PositionEstimate` only).

Location on the phone: `C:\Windows\System32\ngp_pos.dll` (the library itself uses the folder `C:\PROGRAMS\nGPSvc`).  

844 168 bytes, 6572 functions, most of them C++ templates. The original name in the version resource is `ngp_aop_adapt.dll`, product version `2.0.14.0220`, file version `2.0.13.1218 arm`. The names of the classes and of the exported methods come from the binary. The methods that are only in a vtable have no name: they're descriptions.

### Imports

| DLL | Functions |
|-----|-----------|
| [WINHTTP.dll](./winhttp.md) | `WinHttpOpen`, `WinHttpConnect`, `WinHttpOpenRequest`, `WinHttpSetOption`, `WinHttpSendRequest`, `WinHttpReceiveResponse`, `WinHttpQueryHeaders`, `WinHttpReadData`, `WinHttpCloseHandle` |
| IPHLPAPI.DLL | `GetIfTable`, `GetIfEntry`, `ConvertInterfaceIndexToLuid`, `NotifyIpInterfaceChange`, `CancelMibChangeNotify2` |
| CmOemUtil.dll | `CmUtilSetWiFiActive`, `CmUtilSetWiFiDormant` |
| bcrypt.dll | `BCryptOpenAlgorithmProvider`, `BCryptCloseAlgorithmProvider`, `BCryptGetProperty`, `BCryptSetProperty`, `BCryptGenerateSymmetricKey`, `BCryptDestroyKey`, `BCryptEncrypt`, `BCryptDecrypt`, `BCryptCreateHash`, `BCryptHashData`, `BCryptFinishHash` |
| api-ms-win-core-file-l1-2-1, l2-1-1 | `CreateFileW`, `DeleteFileW`, `CreateDirectoryW`, `RemoveDirectoryW`, `FindFirstFileW`, `FindNextFileW`, `FindClose`, `GetFullPathNameW`, `SetFileTime`, `CopyFileExW`, `MoveFileExW` |
| api-ms-win-core-synch-l1-2-0 | `CreateMutexW`, `OpenMutexW`, `ReleaseMutex`, `CreateSemaphoreExW`, `ReleaseSemaphore`, `CreateWaitableTimerExW`, `SetWaitableTimerEx`, `CancelWaitableTimer`, `WaitForSingleObject`, `SleepEx` |
| api-ms-win-core-processthreads-l1-1-2 | `CreateThread`, `OpenThread`, `ResumeThread`, `SetThreadPriority`, `QueueUserAPC`, `GetCurrentThread`, `GetCurrentThreadId`, `GetCurrentProcessId` |
| api-ms-win-core-string-l1-1-0 | `MultiByteToWideChar`, `WideCharToMultiByte` |
| api-ms-win-core-sysinfo-l1-2-2 | `GetTickCount`, `GetTickCount64`, `GetSystemTimeAsFileTime` |
| api-ms-win-core-processenvironment-l1-2-0 | `GetCurrentDirectoryW` |
| api-ms-win-core-heap, handle, errorhandling | `GetProcessHeap`, `HeapAlloc`, `HeapFree`, `CloseHandle`, `GetLastError`, `RaiseException` |

The rest (`MSVCR120`, `MSVCP120`, `EncodePointer`, `QueryPerformanceCounter`…) is the C and C++ runtime. The files are read and written with the C functions (`fopen_s`, `fread`, `fwrite`…).

### Dependencies

| File | How | Use |
|------|-----|-----|
| `C:\PROGRAMS\nGPSvc` | `Directory::getPreinstalledFilesPath` | Only returned to the caller |
| Current directory | `Directory::getDefaultStoragePath` | Returned to the caller. In [ngp_svc.exe](../applications/ngp_svc.md#service) it's `%LOCALAPPDATA%` |

The other paths and the addresses of the servers are given by the callers. No DLL is loaded at run time, no process or COM server is started, and the registry isn't used.  
The library contains a statically linked copy of the XML parser Expat 2.1.0.

### Exports

1329 C++ symbols, exported by ordinal and by decorated name:

| Classes | Role |
|---------|------|
| `posclient::schema::*` | [Data model](#data-model): cells, access points, positions. More than half of the exports |
| `posclient::gom::*`, `GenericObjectWrapper` | [Generic objects](#generic-objects) on which the data model is built |
| `posclient::core::*` | [System functions](#system-functions) |
| `posclient::network::*` | [Connections and HTTP](#network) |
| `posclient::radioadaptation::*` | [Measurements](#measurements) |
| `ICryptography`, `ICryptographyUtility` | [Encryption](#encryption) |
| `IXmlParser`, `XmlParserExp` | XML parser: a layer over Expat, which calls an observer at the start and at the end of each element |
| `Buffer`, `BufferStream`, `IStream`, `ISerializable` | Memory buffer and streams |
| `Midpoint`, `ShapeMatrix`, `StateEstimate`, `StateEstimateCovariance`, `Symmetric2by2Matrix`, `Symmetric4by4Matrix` | Mathematics: position, error ellipse, state of a filter with 4 variables |
| `Debug` | [Traces](#traces), all empty |

The interfaces have a static method `create` or `open` which returns the implementation for the phone (`WPThread`, `WPMutex`, `CryptoWin`…).

#### Status codes

Type `posclient::Status`. It's returned by the methods, or thrown as a C++ exception.

| Value | Meaning |
|-------|---------|
| 0 | Success |
| 1 | General error |
| 2 | Value not present, or operation not allowed on this object |
| 3 | Out of memory |
| 4 | Not found |
| 6 | Wrong type or wrong state |
| 7 | Not supported |
| 8 | A request of this type is already running |
| 9 | Timeout |
| 10 | Success, but some values were ignored because they were out of range |
| 11 | Invalid parameter |
| 12 | The file can't be opened |
| 13 | Network error, HTTP status other than 200, or connection not allowed |
| 14 | Invalid answer of the server (WinHTTP errors 12152 and 12181 to 12184) |
| 15 | Cancelled |

### System functions

#### SystemInfo

The identity of the phone isn't read from the system. It's a set of global variables, which another module has to fill with the setters. Only [ngp_aop.dll](./ngp_aop.md#positioning-object) imports them. It calls them on request of its host, but no such request was found in [ngp_svc.exe](../applications/ngp_svc.md): the values could stay empty ?

| Function | Value |
|----------|-------|
| `getManufacturer` | Always `Nokia` |
| `getPlatformId` | Always `windows` |
| `getModelId`, `getFirmware` | Value given to `setModelId`, `setFirmware`. Fails when it's empty |
| `getBatteryLevel` | Value given to `setBatteryLevel` (0 to 100), 100 by default |
| `getHomeMcc`, `getHomeMnc` | Values given to `setHomeMccMnc`, written without leading zero. Fail when they aren't known |
| `getImei` | See below. Fails when it's empty |
| `getImsi` | See below |

> [!NOTE]
> The library doesn't give the real identifiers of the user:
> - `setImei` (0x1005D764) only accepts 15 characters. It keeps the first 8 (type allocation code: model of the phone) and replaces the 7 others by `0`.
> - `getImsi` (0x1005D4C0) returns the MCC and the MNC of the home network, completed with `0` up to 15 characters.

#### Files

`Directory` contains static functions (`mkPath`, `rmPath`, `copyFile`, `renameFile`, `setFileModificationTime`…) and gives access to the content of a folder (`Directory::open`).

- `openFile` opens an existing file in read only mode (`rb`) or in read/write mode (`rb+`), `createFile` uses `wb+`. The second parameter is the size of the buffer (0 = default one). A failure throws the exception 12.
- `rmPath` deletes a folder and all its content.
- `rmFile` and `rmDir` succeed when the file doesn't exist.

#### Threads and synchronisation

| Interface | Implementation |
|-----------|----------------|
| `IThread` | `CreateThread`. With the second parameter of `create`, the thread is created suspended. It runs the method +0x04 of its observer |
| `IMutex` | `CreateMutexW`, `OpenMutexW`. When its third parameter is false, the name gets the prefix `global//` (sic: not the `Global\` prefix of Windows) |
| `LockableBase` | Unnamed mutex, base class of the objects protected by a lock |
| `ISemaphore` | `CreateSemaphoreExW` |
| `ITimer` | `CreateWaitableTimerExW`, with a delay and a tolerance in ms. The observer is called by an APC |
| `ITime` | `utcTime` (seconds since 1970), `gpsTime`, `timeSinceBoot` (`GetTickCount`, in ms). The source can be replaced with `setTimeProvider` |

The priorities 1 to 6 of `IThread` are the Windows priorities −15, −1, 0, 1, 2 and 15.

`AsyncCallDispatcher` calls a function later on the thread that opened the dispatcher. There's one dispatcher per thread, stored in the thread local storage. It uses `QueueUserAPC` (type 1). The type 2, with window messages, isn't implemented.  
The calls and the timers therefore only run when the thread waits in an alertable state, as the main loop of the dispatcher does (`SleepEx`).

### Network

#### IConnectionManager

`WPConnectionManager` (0x38 bytes) lists the network interfaces with `GetIfTable` (`sub_10068038`). The list is read again after a notification of `NotifyIpInterfaceChange` (IPv4 only).

| Type of connection | Interface type |
|--------------------|----------------|
| 1 | 71: Wi-Fi |
| 2 | 243, 244: cellular (WWAN) |
| 4 | 6: Ethernet |

The other interfaces are ignored. An `IConnection` contains:

| Offset | Size | Comment |
|--------|------|---------|
| 0x08 | 8 | LUID of the interface, `luid()` |
| 0x10 | 4 | Type, `type()` |
| 0x14 | 1 | `isConnected()`: operational status 4 or 5 |
| 0x18 | 8 | `bytesTransferred()`: only the bytes sent (`dwOutOctets`) |

| vtable | Method | Address |
|--------|--------|---------|
| 0x04 | List of the connections | `sub_10067D70` |
| 0x08 | Starts a measure of the traffic | `sub_10067EC8` |
| 0x0C | Gives the connections that sent data since the start of the measure | `sub_10067EE8` |
| 0x14, 0x18 | Keeps the Wi-Fi active (`CmUtilSetWiFiActive`), releases it (`CmUtilSetWiFiDormant`). Only for a connection of type 1 | `sub_10067FEC`, `sub_10068014` |

#### IHTTPRequest

`WPHTTPRequest` (0x28 bytes) downloads files. `create` receives the name of the server.

| vtable | Method | Address |
|--------|--------|---------|
| 0x04 | Checks that a file exists: `HEAD`, then `GET` if the status is neither 200 nor 404 | `sub_10069A5C` |
| 0x08 | Downloads a file: path on the server, local file, counter of bytes | `sub_10069AAC` |
| 0x0C | Cancels | `sub_10069D00` |
| 0x10 | Is cancelled | `sub_10069D20` |
| 0x14 | Sets the types of connection allowed (mask) | `sub_10069D40` |

- The connection always uses the port 80, without TLS. There's no user agent and the keep-alive is disabled.
- The answer is read in blocks of 102 400 bytes. After an error the local file is deleted.
- Windows chooses the connection. The mask is only checked afterwards: if an interface of another type sent data during the request, the result is 13.

> [!NOTE]
> The download is in clear text, and this library doesn't check the content of the file. [ngp_aop.dll](./ngp_aop.md#radio-maps), which chooses the server and uses the files, decrypts them with a constant key, and no signature check was found in it.

### Encryption

`ICryptography` (`CryptoWin`, 0x2C bytes) uses the CNG library:

| vtable | Method | Address |
|--------|--------|---------|
| 0x04 | MD5 hash | `sub_100671D8` |
| 0x08 | AES-CBC decryption, with padding | 0x10067364 |
| 0x0C | AES-CBC encryption, with padding | `sub_10067398` |
| 0x10 | Frees a result | `sub_100675C8` |

The key and the initialisation vector are given by the caller. The last key is kept in the object.

`ICryptographyUtility` looks like a protection of data with a name, but this version does nothing: the two methods return the data unchanged, and `clear` is empty.

### Measurements

`WPRadioAdaptation` (0x4C bytes) is the bridge between [ngp_aop.dll](./ngp_aop.md#measurements) and the object of the host that supplies the measurements (`IMeasurementsAdaptation`, `nGpAopAdaptation` in [ngp_svc.exe](../applications/ngp_svc.md#network-positioning)). There's only one per process, with a counter of users: `RadioAdaptationFactory::create` creates it, `IRadioAdaptation::open` returns it only if it already exists.

| Offset | Size | Comment |
|--------|------|---------|
| 0x08 | 0x10 | Lock |
| 0x18 | 4 | Observer |
| 0x1C | 4 | Last request id |
| 0x20 | 8 | Requests in progress |
| 0x28 | 4 | State of the cellular network: 0 to 4, plus 0x1000 when it isn't reliable |
| 0x2C | 4 | Time when it became unreliable |
| 0x30, 0x34 | 4 each | State of the Wi-Fi, of the GNSS: 0 to 3 |
| 0x38, 0x3C | 4 each | Timers of the cell request, of the Wi-Fi request |
| 0x40 | 4 | Interface `IMeasurementsReceiver`, called by the host |
| 0x44 | 4 | `IMeasurementsAdaptation` of the host |
| 0x48 | 1 | A value of the last measurement was out of range |

Types of measurement: 1 = cells, 2 = Wi-Fi, 4 = GNSS. The cells and the Wi-Fi can be requested; the GNSS positions can only be received, after a subscription.

| vtable of `IRadioAdaptation` | Method | Address |
|--------|--------|---------|
| 0x04 | Requests a measurement (type, id returned). Fails with 9 (timeout) after 3 s for the cells, 10 s for the Wi-Fi. A second request of the same type returns 8 and the id of the first one | `sub_1006ECCC` |
| 0x08 | Cancels a request (id) | `sub_1006EDCC` |
| 0x10 | Sets the observer | `sub_1006F04C` |
| 0x14 | Subscribes to types of measurement, or unsubscribes (mask) | `sub_1006B3AC` |
| 0x20, 0x24, 0x28 | State of the cellular network, of the Wi-Fi, of the GNSS | `sub_1006F36C`, `sub_1006F3C0`, `sub_1006F410` |

| vtable of `IMeasurementsReceiver` | Called by the host with | Address |
|--------|------------|---------|
| 0x08 | [Cells](#cells) | `sub_1006B52C` |
| 0x0C | State of the cellular network | `sub_1006B5DC` |
| 0x10 | [Access points](#access-points) | `sub_1006B668` |
| 0x14 | State of the Wi-Fi | `sub_1006B6FC` |
| 0x18 | Position (`PositionEstimate`) | `sub_1006B740` |
| 0x1C | State of the GNSS | `sub_1006B8A0` |
| 0x20 | Failure (type, status) | `sub_1006B8E4` |

The methods of the host used here are 0x08 and 0x0C (request and cancel the cells), 0x18 and 0x20 (request and cancel the Wi-Fi), 0x2C and 0x30 (subscribe and unsubscribe, with the type + 0x10000).

Each measurement is converted to a [MeasurementContainer](#data-model) with the current time, then given to the observer.

#### Cells

Structure of 2836 bytes given by the host, checked and copied by `sub_10071EC8`. An older version of 2252 bytes, without the TD-SCDMA parts, is also accepted. All the fields are DWORDs. The structure is converted by `sub_1006B940`.

| Offset | Size | Comment |
|--------|------|---------|
| 0x000 | 4 | Size: 2836 or 2252 |
| 0x004 | 4 | Technologies present: 1, 2 = CDMA, 4 = GSM, 8 = WCDMA, 0x10 = LTE, 0x20 = TD-SCDMA |
| 0x008 | 0x24 | GSM serving cell |
| 0x02C | 0x34 | WCDMA serving cell |
| 0x060 | 0x28 | TD-SCDMA serving cell |
| 0x088 | 0x28 | LTE serving cell |
| 0x0B0 | 4 + 15 × 32 | GSM neighbours: number, then cells |
| 0x294 | 4 + 15 × 40 | WCDMA neighbours |
| 0x4F0 | 4 + 15 × 36 | TD-SCDMA neighbours |
| 0x710 | 4 + 15 × 36 | LTE neighbours |
| 0x930 | 4 + 12 × 40 | CDMA cells |

Each cell starts with a mask of its valid fields. In the tables below, the bit is given in brackets. A field out of range is ignored (status 10).

Serving cells:

| Offset in the cell | GSM | WCDMA | TD-SCDMA | LTE |
|------|-----|-------|----------|-----|
| 0x04 | MCC (1) | MCC (1) | MCC (1) | MCC (1) |
| 0x08 | MNC (2) | MNC (2) | MNC (2) | MNC (2) |
| 0x0C | LAC (4) | LAC (4) | LAC (4) | Cell id, 28 bits (4) |
| 0x10 | Cell id (8) | Cell id, 28 bits (8) | Cell id, 28 bits (8) | EARFCN (8) |
| 0x14 | Timing advance (0x10) | Uplink UARFCN (0x10) | UARFCN (0x10) | PCI (0x10) |
| 0x18 | ARFCN (0x20) | Not read | Cell parameter (0x20) | TAC (0x20) |
| 0x1C | BSIC (0x40) | Not read | Timing advance (0x40) | RSRP, 0.1 dBm (0x40) |
| 0x20 | Signal level, 0 to 63 (0x80) | Downlink UARFCN (0x80) | RSCP, dBm (0x80) | RSRQ, 0.1 dB (0x80) |
| 0x24 | | Scrambling code (0x100) | Path loss, 46 to 158 dB (0x100) | Timing advance, 0 to 1282 (0x100) |
| 0x28 | | RSCP, dBm (0x200) | | |
| 0x2C | | Not read (Ec/No ?) | | |
| 0x30 | | Path loss, 46 to 158 dB (0x800) | | |

Neighbours:

| Offset in the cell | GSM | WCDMA | TD-SCDMA | LTE |
|------|-----|-------|----------|-----|
| 0x04 | MCC ? The LAC and the cell id are ignored when it's above 999 | Not read | Not read | Not read |
| 0x0C | LAC (4) | Not read | Not read | Not read |
| 0x10 | Cell id (8) | Cell id, 28 bits (8) | Cell id, 28 bits (8) | EARFCN (8) |
| 0x14 | ARFCN (0x10) | UARFCN (0x10) | UARFCN (0x10) | PCI (0x10) |
| 0x18 | BSIC (0x20) | Scrambling code (0x20) | Cell parameter (0x20) | TAC (0x20) |
| 0x1C | Signal level (0x40) | RSCP, dBm (0x40) | RSCP, dBm (0x40) | RSRP, 0.1 dBm (0x40) |
| 0x20 | | Not read | Path loss (0x80) | RSRQ, 0.1 dB (0x80) |
| 0x24 | | Path loss (0x100) | | |

CDMA (`sub_1006DA38`): only the first cell with a serving flag of 1 is used. +0x04 serving flag (1), +0x08 NID (2), +0x0C SID (4), +0x10 base station id (8). Its signal level isn't read.

The signal levels are converted to the codes of the 3GPP reports: RSCP + 116 (−5 to 91), (RSRP + 140) + 1 (0 to 97), (RSRQ + 20) × 2 (0 to 34).

#### Access points

A WORD at +0x04 gives the number of access points. They start at +0x08, with 56 bytes each (`sub_1006DFAC`):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 8 | BSSID, read as a big-endian number |
| 0x08 | 32 | SSID |
| 0x28 | 1 | Length of the SSID |
| 0x29 | 1 | Type of network. Only the value 1 is accepted (infrastructure ?) |
| 0x2A | 1 | Bit 0: the frequency must be ignored |
| 0x2E | 2 | Signal level (dBm), 0x8000 = unknown |
| 0x30 | 4 | Frequency in kHz, −1 = unknown. Only used for the band: 0 = 2.4 GHz (2400000 to 2500000), 1 = 5 GHz (4900000 to 5900000) |
| 0x34 | 4 | Time |

The access points whose SSID ends with `_nomap` are ignored, in upper or lower case (`sub_1006F95C`). The SSID isn't kept in the result.

### Generic objects

The namespace `gom` implements objects whose properties are identified by a number.

| Class | Role |
|-------|------|
| `Variant` | Value with its type |
| `GenericObject` | Object: a key (its class) and a list of `InternalVariant` (property number and value) |
| `ValueCollection` | List of `Variant` |
| `ObjectBase` | Base of the objects with fixed fields: key at +0x10, extension at +0x14, mask of the valid fields at +0x18 |
| `CharacterData` | String |
| `SharedPointer` | Pointer to an object with a counter of references (at +0x04 of the object) |

Reading a field that isn't valid throws the exception 2. `valueExists` tests the mask.

Serialised format, little-endian:

| Element | Format |
|---------|--------|
| `Variant` | WORD type, WORD property number (0 in a collection), value |
| `GenericObject` | WORD key, DWORD number of properties, properties |
| `ValueCollection` | DWORD number of values, values |
| `CharacterData` | DWORD length, characters |

| Type | Value | Type | Value |
|------|-------|------|-------|
| 0 | Empty | 8 | 64 bits, unsigned |
| 1 | 8 bits, signed | 9 | Float |
| 2 | 8 bits, unsigned | 10 | Double |
| 3 | 16 bits, signed | 11 | Boolean (1 byte) |
| 4 | 16 bits, unsigned | 12 | `CharacterData` |
| 5 | 32 bits, signed | 13 | `GenericObject` |
| 6 | 32 bits, unsigned | 14 | `ObjectBase`: WORD key, then its own format |
| 7 | 64 bits, signed | 15 | `ValueCollection` |

### Data model

The namespace `schema` has two families: the **measurements** received from the phone, and the **injections**, which associate a cell or a position with a coverage area (data learnt from the GNSS ?). In the names, `Geran` = GSM, `UtraFdd` = WCDMA, `UtraTdd` = UMTS TDD (TD-SCDMA ?), `EUtra` = LTE.

Keys of the generic objects:

| Key | Class | Key | Class |
|-----|-------|-----|-------|
| 1 | `MeasurementContainer` | 12 | `CellularObjectInjection` |
| 2 | `GeranCellMeasurement` | 13 | `GnssInjection` |
| 3 | `UtraFddCellMeasurement` | 14 | `EUtraCellMeasurement` |
| 4 | `UtraTddCellMeasurement` | 15 | `EUtraServingCellInjection` |
| 5 | `Injection` | 16 | `EUtraNeighborCellInjection` |
| 6 | `GeranServingCellInjection` | 17 | `CdmaCellMeasurement` |
| 7 | `UtraFddServingCellInjection` | 18 | `CdmaServingCellInjection` |
| 8 | `UtraTddServingCellInjection` | 19 | `CdmaNeighborCellInjection` |
| 9 | `GeranNeighborCellInjection` | 20 | `WlanMeasurement` |
| 10 | `UtraFddNeighborCellInjection` | 21 | `GnssMeasurement` |
| 11 | `UtraTddNeighborCellInjection` | | |

Some keys of the objects with fixed fields: 100 `GeranCellDn`, 101 `UtraCellDn`, 104 `Area`, 113 `PositionEstimate`, 114 `CellularObjectDn`, 121 `EUtraCellDn`, 122 `CdmaCellDn`, 130 `GnssMeasurementData`. The classes `…Dn` contain the identity of a cell or of an access point.

Properties:

| Number | Content |
|--------|---------|
| 129 | `WlanApMeasurement` |
| 130 | `GnssMeasurementData` |
| 200 | Identity (`…Dn`) |
| 201 | Frequency |
| 202 | Measurement of the serving cell |
| 203 | Measurement of the neighbour cell |
| 204 | Coverage area |
| 205 | Time (seconds since 1970) |
| 207 | Time when the state of the network became unreliable (WCDMA and TD-SCDMA) |
| 300, 301, 302, 310, 312 | Measurements: GSM, WCDMA, TD-SCDMA, LTE, CDMA |
| 303 | Measurements of the neighbours |
| 304, 305, 306, 311, 313 | Injections: GSM, WCDMA, TD-SCDMA, LTE, CDMA |
| 307 | Injections of the neighbours |
| 308, 309 | Injections: `CellularObjectInjection`, `GnssInjection` |
| 314, 315 | Measurements: Wi-Fi, GNSS |

#### PositionEstimate

0x88 bytes. It's the format of the positions exchanged with [ngp_svc.exe](../applications/ngp_svc.md#network-positioning).

| Offset | Size | Valid bit | Comment |
|--------|------|-----------|---------|
| 0x18 | 4 | | Mask of the valid fields |
| 0x1C | 4 | 0x0001 | Time |
| 0x20 | 8 | 0x0002 | Latitude, degrees |
| 0x28 | 8 | 0x0004 | Longitude, degrees |
| 0x30 | 8 | 0x0008 | Horizontal uncertainty (CEP) |
| 0x38, 0x40 | 8 each | 0x0010, 0x0020 | Major and minor axes of the error ellipse |
| 0x48 | 8 | 0x0040 | Angle of the ellipse, 0 to 180° |
| 0x50 | 8 | 0x0080 | Altitude, −16383.5 to 16383.5 |
| 0x58 | 8 | 0x0100 | Uncertainty of the altitude |
| 0x60, 0x68 | 8 each | 0x0200, 0x0400 | Speed, uncertainty |
| 0x70, 0x78 | 8 each | 0x0800, 0x1000 | Course (−180 to 180°), uncertainty |
| 0x80 | 4 | 0x2000 | Technology |
| 0x84 | 4 | 0x4000 | Source |

All the 8-byte fields are doubles. `setHorizontalAccuracy` and `setAltitudeAccuracy` write the same fields as the uncertainties, from an integer. `isNoPos` is true when the latitude or the longitude is missing.

#### Coverage

Compact format of an area. The coordinates are 32-bit integers: latitude × 2³¹ / 90, longitude × 2³¹ / 180.

| Offset | Size | Valid bit | Comment |
|--------|------|-----------|---------|
| 0x08 | 4 | | Mask of the valid fields |
| 0x0C, 0x10 | 4 each | 0x01, 0x02 | Latitude, longitude |
| 0x14, 0x18 | 4 each | 0x08, 0x10 | Major and minor axes |
| 0x1C | 4 | 0x20 | Angle (float) |
| 0x20, 0x24 | 4 each | 0x04, 0x40 | Altitude, uncertainty (float) |
| 0x28 | 4 | 0x80 | Horizontal uncertainty, CEP (float) |

Serialised format: BYTE 1 (version), WORD mask, then the valid fields in the order of this table.

`Utility` contains the calculations on these areas: conversions between metres and degrees (WGS84 ellipsoid), distance on a sphere of 6371010 m, intersection, Mahalanobis (`mDistance`) and Bhattacharyya (`bDistance`) distances between two ellipses. `trimWlanCollection` keeps a maximum number of access points.

### Startup

`DllEntryPoint` (0x10072F20): `__security_init_cookie`, then `dllmain_dispatch` (C runtime, constructors of the global objects). `DllMain` does nothing.

### Traces

All the functions of `Debug` are empty, and `Debug::init` returns false.  
The code of a trace system remains in the DLL (class `DebugCommon`, configuration file `posclient_debug.conf`, output `posclient.log`), but nothing creates this object. There's no ETW or WPP trace.
