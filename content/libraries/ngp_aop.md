## ngp_aop.dll

Network positioning library of Nokia: it computes the position of the phone from the cells and the Wi-Fi access points, without GNSS.  
It has two sources of positions: an **online** one (it sends the measurements to the location server of Nokia, which returns a position) and an **offline** one (it downloads radio maps, and computes the position on the phone). It also does two things that aren't needed to answer a request: it **learns** the position of the cells seen during a GNSS fix, and it **collects fingerprints** (GNSS position + cells + access points) and uploads them to Nokia.  
It's loaded by [ngp_svc.exe](../applications/ngp_svc.md#network-positioning), which supplies the measurements. It relies on [ngp_pos.dll](./ngp_pos.md) for the system functions, the data types and the measurements, and on [ngp_slp.dll](./ngp_slp.md) to talk to the location server.

Location on the phone: `C:\Windows\System32\ngp_aop.dll` (it uses the folder `C:\PROGRAMS\nGPSvc`).  

1 315 720 bytes, 12 813 functions, most of them C++ templates. File version `2.0.14.0130 arm`. The names of the classes come from the RTTI. The names of the methods don't exist in the binary: they're descriptions, except the ones of the exports.

### Imports

| DLL | Functions |
|-----|-----------|
| [ngp_pos.dll](./ngp_pos.md) | 534 functions: data types (`posclient::schema`), generic objects (`posclient::gom`), system functions (`posclient::core`), download, encryption, `radioadaptation::RadioAdaptationFactory::create` |
| [ngp_slp.dll](./ngp_slp.md) | `SlpGwFactory::createSlpGw`, `SlpGwRequestParam`: constructor, destructor, `setStringAttribute`, `setUIntAttribute`, `setPtrAttribute` |
| XmlLite.dll | `CreateXmlReader` (answers of the server) |
| api-ms-win-core-com-l1-1-1 | `CreateStreamOnHGlobal` |
| RPCRT4.dll | `RpcServerRegisterIf3`, `RpcServerInqBindings`, `RpcEpRegisterW`, `RpcServerListen`, `RpcMgmtStopServerListening`, `RpcServerUnregisterIfEx`, `RpcBindingVectorFree`, `RpcAsyncCompleteCall`, `RpcAsyncAbortCall`, `NdrServerCall2`, `NdrAsyncServerCall`: only for the [unused RPC server](#unused-rpc-server) |
| SecurityRuntime | `QueryTransientObjectSecurityDescriptor`, `FreeTransientObjectSecurityDescriptor`: same |

The rest (`MSVCR120`, `MSVCP120`, `EncodePointer`, `GetTickCount64`…) is the C and C++ runtime. zlib, a zip reader and an ASN.1 PER decoder are linked statically.

### Dependencies

"Storage folder" is the current directory of the process. In [ngp_svc.exe](../applications/ngp_svc.md#service) it's `%LOCALAPPDATA%`.

| File | How | Use |
|------|-----|-----|
| `C:\PROGRAMS\nGPSvc\posclient_wlan_blacklist.txt` | `Directory::openFile` | [Access points to ignore](#measurements) |
| `C:\PROGRAMS\nGPSvc\rmd\A\` | `Directory::copyFile` | Preinstalled [radio maps](#radio-maps), copied to the storage folder |
| `<storage>\rmd\A\<g or f>\<region>` | Downloaded | [Radio maps](#radio-maps) |
| `<storage>\rmdtable.bin` | Read, written | [State of the radio maps](#state-of-the-maps) |
| `rmddata.bin` | Read, then deleted | Old format ? |
| `<storage>\clt_*.tbl` | Read, written | [Learning tables](#learning) |
| `<storage>\online_estimate.bin` | Read, written | Last [online position](#online-positioning) |
| `.\cache` | Read, written | [Wi-Fi cache](#wi-fi-cache) |
| `.\file1.bin` to `.\file5.bin` | Read, written | [Fingerprints](#fingerprint-collection) |
| `radius.log` | `std::ofstream` (`sub_1003E864`) | Trace of the offline computation ? |
| `c:\data\test\fpreport_30_<time>.bin`, `fpreport_40_<time>.bin` | Written by `sub_100CC1DC` | Copy of the fingerprint reports, for the tests. No call to this method was found |
| `http://radiomap.vcdn.nokia.com/p/d/radiomap/A/…` | HTTP port 80, with the [download](./ngp_pos.md#ihttprequest) class of ngp_pos.dll | [Radio maps](#radio-maps) |
| Location server | [ngp_slp.dll](./ngp_slp.md) | [Online positioning](#online-positioning), [upload of the fingerprints](#upload) |

No DLL is loaded at run time, no process or COM server is started, and the registry isn't used.

### Exports

All of them are static methods of C++ classes.

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 1 | `posclient::IPositioningControl::availableFeatures` | 0x10006200 | none. Always returns 3 |
| 2 | `posclient::IMeasurementsAdaptation::extensionId` | 0x10006220 | none. Always returns 102 |
| 3 | `posclient::IPositioningControl::extensionId` | 0x100061E0 | none. Always returns 101 |
| 4 | `posclient::ISystemInfo::extensionId` | 0x100079A0 | none. Always returns 103 |
| 5 | `posclient::IPositioning::open` | 0x10006190 | `const InitOptions *`. Returns the [positioning object](#positioning-object), `NULL` in case of failure |
| 6 | `posclient::IPositioning::version` | 0x100061C0 | none. Always returns 2 |

`DllMain` (`sub_10007D3C`) only opens and closes the traces of ngp_pos.dll (`posclient::Debug`).

#### InitOptions

| Offset | Size | Comment | Value of ngp_svc.exe |
|--------|------|---------|------|
| 0x00 | 4 | Size of the structure | 20 |
| 0x04 | 4 | Version | 2 |
| 0x08 | 4 | Flags. Bit 0: delete the stored data (maps, tables, caches, fingerprints) | 0 at start, 1 when it reopens the library |
| 0x0C | 4 | Mask of the components: 1 = [offline](#offline-positioning), 2 = [online](#online-positioning), 4 = [fingerprint collection](#fingerprint-collection) | −1 (all) |
| 0x10 | 4 | Object of the host (`IAdaptationExtension`). It's asked for its extension 102 (`IMeasurementsAdaptation`), which supplies the measurements | `nGpAopAdaptation` |

### Positioning object

It has 0xA4 bytes (constructor `sub_1000622C`, initialisation `sub_100065CC`). The components are created by `sub_100067D4` and deleted by `sub_10006918`.

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | vtable `IPositioning` |
| 0x04 | 4 | vtable `IPositioningControl` |
| 0x08 | 20 | vtables of the observers: offline, online, measurements, timer, asynchronous calls |
| 0x20 | 20 | Copy of [InitOptions](#initoptions) |
| 0x34 | 20 | [Options](#options-of-a-request) of the tracking |
| 0x48 | 4 | Observer of the host, called with the positions |
| 0x4C | 4 | `IMeasurementsAdaptation` of the host |
| 0x50 | 4 | Dispatcher of asynchronous calls |
| 0x54 | 4 | `MeasurementsProvider`: [measurements](#measurements) |
| 0x58 | 4 | `IRadioAdaptation` ([ngp_pos.dll](./ngp_pos.md)) |
| 0x5C | 4 | [Offline](#offline-positioning) engine |
| 0x60 | 4 | `SlpFpMain`: [fingerprint collection](#fingerprint-collection) |
| 0x64 | 4 | [Online](#online-positioning) positioner |
| 0x68 | 4 | Timer |
| 0x6C | 4 | Empty `PositionEstimate` |
| 0x70 | 4 | Last position |
| 0x78 | 1 | Set by the method +0x1C, cleared by +0x20 |
| 0x7C | 12 | Objects `ZeroPowerMode`, `LowPowerMode`, `AccurateMode` |
| 0x88 | 4 | Current [mode](#modes) |
| 0x8C | 20 | [Options](#options-of-a-request) of the request in progress |
| 0xA0 | 4 | `SystemInfoImpl` |

Methods of `IPositioning` (vtable 0x100D95F4). They return a [status](./ngp_pos.md#status-codes) of ngp_pos.dll: 15 when the library is closed, 6 when there's no observer, 7 when none of the sources is allowed.

| Offset | Use | Function |
|--------|-----|----------|
| 0x00 | Destructor | |
| 0x04 | Get an extension: 101 = `IPositioningControl`, 103 = `ISystemInfo` | `sub_100069FC` |
| 0x08 | Last position (4 if there's none) | `sub_10006A28` |
| 0x0C | Set the observer (0 = remove it) | `sub_10006A50` |
| 0x10 | Request one position (`options`) | `sub_10006A74` |
| 0x14 | Cancel the request | `sub_10006B40` |
| 0x18 | Set the tracking options and the [mode](#modes) (`options`) | `sub_10006B74` |
| 0x1C | Set the byte 0x78 (start the tracking ?) | `sub_10006BD4` |
| 0x20 | Clear the byte 0x78 (stop the tracking ?) | `sub_10006C00` |

`IPositioningControl` (vtable 0x100D95E0) can close and reopen the components (+0x0C, `sub_10006C50`).  
`ISystemInfo` (vtable 0x100DE074) forwards the battery level, the model, the firmware, the IMEI and the home network to [SystemInfo](./ngp_pos.md#systeminfo).

> [!NOTE]
> [ngp_svc.exe](../applications/ngp_svc.md) doesn't import the identifiers of these two extensions, and no use of them was found in it. `SystemInfo` would then stay empty: the requests contain neither the model, nor the IMEI (even truncated), nor the home network ?

#### Options of a request

| Offset | Size | Comment | Value of ngp_svc.exe |
|--------|------|---------|------|
| 0x00 | 4 | Size of the structure | 20 |
| 0x04 | 4 | Version | 2 |
| 0x08 | 4 | Mask of the [technologies](#answer): bit 2 allows Wi-Fi, bit 4 allows the cells (`sub_10007038`) | 0x3FFF |
| 0x0C | 4 | Mask of the sources: 2 = online, 4 = offline | −1 |
| 0x10 | 4 | [Mode](#modes) | 0 at start, then the one of the message 0x6000 |

#### Modes

| Value | Class | Behaviour |
|-------|-------|-----------|
| 0 | `ZeroPowerMode` | Asks for nothing. It only uses the measurements made for another reason |
| 1 | `LowPowerMode` | Offline position first. Online when the last one is too old |
| 2 | `AccurateMode` | Online position at the start, then with a timer (`sub_10005B60`) and at each new Wi-Fi measurement (`sub_10005C3C`). Offline as a fallback |

For a single request (`sub_10006AE0`), the online source is tried first. If it can't start or if it fails (`sub_10006C98`), the offline engine is used.  
A position found online is given to the offline engine, which uses it as a starting point.

### Measurements

`MeasurementsProvider` (`sub_1004E0A8`) receives the measurements of `IRadioAdaptation` and gives a copy to each component, according to its mask: 1 = cells, 2 = Wi-Fi, 4 = GNSS.  
Before that, `MeasurementsValidator` (`sub_10051D20`) checks each cell and access point. The access points measured more than 6 s ago are removed (`sub_10052A54`).

`sub_1004EB44` loads `posclient_wlan_blacklist.txt`: one manufacturer prefix (OUI, `xx:xx:xx`) per line. The access points of these manufacturers are ignored ? (mobile access points, whose position means nothing).

### Online positioning

The class `online::Positioner` (0x170 bytes, `sub_100AD46C`) uses the gateway of [ngp_slp.dll](./ngp_slp.md) with these [attributes](./ngp_slp.md#attributes):

| Attribute | Value |
|-----------|-------|
| 1 | `download` |
| 2 | `position` |
| 3 | `3.0` |
| 4 | `8bit` |
| 5 | `text/xml` |
| 101 | 512 |
| 102 | 3 (all the networks, even in roaming) |
| 201 | The observer |

| Offset | Method (vtable 0x100E04C4) | Function |
|--------|--------|----------|
| 0x04 | Request a position. Mask of the measurements (1 = cells, 2 = Wi-Fi) and of the sources (1 = server, 2 = [cache](#wi-fi-cache)) | `sub_100AE814` |
| 0x08 | Last position, read from `online_estimate.bin` | `sub_100AE8A4` |
| 0x10 | Cancel | `sub_100AE9A8` |
| 0x14 | Measure only | `sub_100AEA58` |
| 0x18 | Position of the given measurements | `sub_100AEA90` |
| 0x1C | Delete the data: 1 = last position, 2 = Wi-Fi cache, 4 = ? | `sub_100AED00` |

#### Request

XML document built by `sub_100AF724` and `sub_100AF980`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<SLP-POS version="3.0" xmlns="http://schemas.nokia.com/slp-pos/3.0" xmlns:xsi="…">
  <positioningRequest>
    <fp rid="…"> … </fp>
  </positioningRequest>
</SLP-POS>
```

| Element of `fp` | Content |
|---------|---------|
| `geranCell` | GSM cell: identity, `tA`, `rxLev`. Up to 16 neighbours `geranNMR`: `bsic`, `bcch`, `rxLev`, `lac`, `cid` |
| `utra-fddCell` | WCDMA cell. Up to 8 frequencies `utra-fddCMR` (`uarfcn_dl`), and 32 neighbours `utra-fddIFMR`: `p-cpich`, `uc-id`, `ecn0`, `rscp`, `pathloss` |
| `utra-tddCell` | TD-SCDMA cell, with `utra-tddCMR` and `utra-tddIFMR` |
| `wlan` | Access point: `BSSID`, `powRx`, `powTx`, `ueRssi` |

The LTE and CDMA cells are never sent. The SSID isn't sent either. This document contains no identifier of the phone, but the [envelope](./ngp_slp.md#request) added by ngp_slp.dll has fields for it.

#### Answer

`sub_100B194C` reads the element `positioningResponse`: either `pos` with `cep68` (`lat`, `lon`, `alt`, `altAcc`, `radius`, `posType`), or `err` with `status`.

`posType` gives the technology of the position (`sub_10002864`). It's a mask:

| `posType` | Technology |
|-----------|------------|
| `Unknown` | 0 |
| `Wlan` | 2 |
| `Geran`, `Utra-fdd`, `Utra-tdd` | 4 (cell) |
| `Hybrid` | 6 (cell and Wi-Fi) |
| `GeranEcid`, `Utra-fddEcid`, `Utra-tddEcid` | 8 (cell and strength or delay of the signal) |
| `GeranLocArea`, `Utra-fddLocArea`, `Utra-tddLocArea` | 16 (location area) |
| `Operator` | 32 |
| `Country` | 64 |
| `Rnc` | 2048 |

The position is refused with the status 4 (`sub_100AE43C`) when the technology is 0, 32 or 64, or when it's 16 or 2048 with a radius greater than 20 km.

The status starts with `Client.` or `Server.` (`sub_10002DB4`): `InvalidData`, `NotAuthorized` (2), `PositioningMethodNotSupported` (3), `PositionNotFound` (4), `ProtocolError` (5), `SystemFailure` (6), `ResourceShortage` (7), `TimeOut` (8), `Unspecified` (9), `VersionNotSupported` (10). The numbers are the internal ones: negative for `Client.`, positive for `Server.`.

The position is saved in `online_estimate.bin` (`sub_100AE52C`), and in the Wi-Fi cache.

#### Wi-Fi cache

File `cache`: a header of 8 bytes, then up to 65 535 records of 32 bytes. Each record contains the BSSID, the time, the longitude, the latitude and the radius.  
- An access point with a position is valid for 42 days. An access point unknown to the server is also stored, for 7 days.
- The old records are removed once per day.
- A position can be computed from the cache, without network, when at least 2 access points are known (`sub_100B80F4`).

### Offline positioning

The class `offline::Engine` (0x90 bytes, `sub_10019CE8`) searches the measured cells in the [radio maps](#radio-maps) and in the [learning tables](#learning). Each cell found has a coverage area (ellipse). They're combined by one of the estimators `AopImpl`, `AopImplServingCenter` or `AopImplSmallestCenter`; the choice wasn't analysed.  
When only an area is known, the result is a fallback position (`sub_1001CEC8`): the centre of the area, with an uncertainty computed from its axes.  
The engine only uses the cells, not the access points ?

A position given by another source is accepted as a starting point if its uncertainty is at most 35 km (`sub_1001AAA4`).

`sub_1001A038` deletes the stored data. Its mask: 1 = history ?, 2 = learning tables, 4 = database of the radio maps, 8 = downloaded maps.

#### Radio maps

A map covers a square of 1° × 1°. Its number (`sub_10018E28`, `sub_1006D060`) is a DWORD:  
- high word: (latitude rounded down + 90) × 50
- low word: (longitude rounded down + 180) × 50

The map of the current square is downloaded, then the 8 around it (`sub_1001B904`).

URL: `http://radiomap.vcdn.nokia.com/p/d/radiomap/A/<technology>/<version>/<region>`

| Part | Value |
|------|-------|
| Technology | `g` (GSM) or `f` (WCDMA). The reader of the database also knows `t` (TD-SCDMA), but it's never downloaded |
| Version | 1 or 2: the DLL looks for `index.xml` in each of these folders (`sub_10057254`) |
| Region | Number of the square in hexadecimal (8 digits), or `mcc_mnc_info` for the number 0 (list of the networks ?) |

Download (`RMDownload`, `sub_10055E90`):  
1. The map is copied from `C:\PROGRAMS\nGPSvc\rmd\A`, if it exists there (`sub_10057D14`).
2. Otherwise it's downloaded, only when the active connection is **Wi-Fi or Ethernet**, never with the cellular data. The download waits up to 7 days for such a connection.
3. The new file has the extension `.new`. The old one is renamed to `.bak` during the replacement (`sub_10055BAC`).
4. The maps use at most 128 MB. The least recently used ones are deleted (`sub_100585C8`).

The [state of the cellular network](./ngp_pos.md#measurements) must be 3 or 4.  
After a failure, the delay before the next attempt grows: 1 min, 5 min, 20 min, 1 h, 10 h, 23 h. A map that is present is checked again after 23 days.

A map is a zip file. The files in it are named after the network and the location area (`<MCC>_<MNC>_F…_L…`). There's also an index in pages of 512 bytes (magic `NPTI`, `sub_100712F0`). The content is encoded in ASN.1 PER (`SlpRmDecoder`).

> [!NOTE]
> The maps are encrypted with AES-CBC (`Decryptor`, `sub_1005F1D0`), but the key and the initialisation vector are constants of the DLL, the same on all the phones. They're downloaded in clear text (HTTP), and no signature check was found: a server that takes the place of `radiomap.vcdn.nokia.com` could give false maps, and so false positions.

##### State of the maps

`rmdtable.bin` starts with the magic `NPCR` (0x5243504E), the version 1 and the number of entries. Each entry has 17 bytes: number of the region, three other fields (dates and size ?), and the state. The file is saved after 50 changes, or when a state changes.

#### Learning

`LearningPrivate` (`sub_10045648`) compares the GNSS positions with the cells measured less than 30 minutes apart, and computes the position of these cells. The five technologies are supported, including LTE and CDMA, which have no radio map.

There's one file per network: `clt_<id>.tbl` (`clt_<4><SID><NID>.tbl` for CDMA).  
The id is technology × 1 000 000 + MCC × 1000 + MNC (`sub_10049DA0`). The technology is 1 for GSM; 2, 3 and 5 are WCDMA, TD-SCDMA and LTE, in an order that isn't established.

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Magic `NPCL` (0x4C43504E) |
| 0x04 | 1 | Version (3) |
| 0x05 | 4 | Id of the network |
| 0x09 | 4 | Number of entries (3196 at most) |
| 0x0D | 15 × n | Entries: id of the cell (4), learned data (11, or 10 before the version 3) |

### Fingerprint collection

The classes `SlpFpStorage::*` build a database of positions for Nokia: they record what the phone receives at a known position, and send it to the location server. This is probably how the online database is filled.

> [!NOTE]
> [ngp_svc.exe](../applications/ngp_svc.md) enables all the components, so the collection is active as soon as the service opens the library. No check of a setting of the user was found in this DLL.

#### Collection

`SlpFpCollector` (`sub_100C8BA8`) receives all the measurements. There are three types of fingerprint:

| Type | Content | File | Maximum size |
|------|---------|------|--------------|
| GNSS | Position, cell and access points | `file1.bin` | 100 000 bytes |
| Without GNSS | Cell and access points | `file2.bin` | 20 000 bytes |
| LTE | Position and LTE cell | `file5.bin` | 50 000 bytes |

A GNSS or LTE fingerprint is recorded when (`sub_100C8E00`, `sub_100CFBAC`):  
- the GNSS position has a speed, of at most 150 km/h, and an uncertainty below 775 m
- the last one is more than 60 s old
- the phone has moved since the last one. The distance required is 200 m × the number of fingerprints already in the file (?), 30 km at most. So the more the file contains, the rarer they become

The collector then asks for a measurement of the cells. It also asks for a Wi-Fi scan if the speed is at most 60 km/h, if the last scan is at least 55 s old, and if the battery level is at least 25 % (always true if the level is never given, see [Positioning object](#positioning-object)).

A fingerprint without GNSS is recorded at most every 4 hours, when there's no GNSS position for 3 minutes. It needs a cell (not LTE) and at least 2 access points, measured at most 5 s apart.

At most 50 access points are kept, with a signal of at least −120 dBm. Only the BSSID and the signal level are recorded.

`file3.bin` contains the state of the upload and `file4.bin` the state of the collector. The fingerprints older than 30 days aren't sent. The files should be encrypted with the key `slpfp.key`, but the [encryption](./ngp_pos.md#encryption) of this version of ngp_pos.dll does nothing: they're in clear text.

#### Upload

`sub_100CB4E8` decides when to send the fingerprints:

| Last upload | [Priority](./ngp_slp.md#network-conditions) | Network |
|-------------|----------|---------|
| Less than 3 days ago | | Nothing is sent |
| 3 to 7 days ago | 1 | Wi-Fi only |
| More than 7 days ago | 2 | Wi-Fi, or cellular data when not roaming |

After a failure, the next attempt is at least 1 hour later. An upload is abandoned after 10 minutes.

The attributes of the gateway are `upload`, `fingerprint`, `2.0`, `binary`, `application/octet-stream`, and 4096 for the size of the pieces (`sub_100CD82C`).  
There are two binary reports of at most 30 000 bytes: V30 (`sub_100CCB8C`: GNSS and without GNSS) and V40 (`sub_100CCDB8`: LTE).

| Network | Fingerprints per upload |
|---------|------|
| Wi-Fi | V30: 100 000 bytes (GNSS) and 20 000 bytes (without GNSS). V40: 50 000 bytes. In fact all the files |
| Other | About 10 000 bytes in total |

The V30 report contains the platform, the model, `IMEI:<imei>` and `IMSI:<imsi>` (`sub_100CD19C`). These aren't the real identifiers: ngp_pos.dll only gives the [model part of the IMEI, and the network part of the IMSI](./ngp_pos.md#systeminfo). The V40 report replaces them by the manufacturer, the model and the firmware, and the MCC and MNC.

The server answers with the XML element `fingerprintResponse`. The records sent are deleted when its `status` is `Server.UploadOk`, or starts with `Client.` (report refused: there's no point in sending it again).

### Unused RPC server

The DLL contains an RPC server (`PosClientRPCHandler`, 0x94 bytes), which gives the same functions to other processes. The function that creates it (`sub_1000A014`) isn't called and isn't exported: this server is never started.

| | |
|---|---|
| Interface | `{559D77F0-74EC-4460-B5A7-E67DA1CBCAF4}`, version 0.1, 18 procedures |
| Registration | `RpcServerRegisterIf3`, flags 0x29, 1234 calls at most, then `RpcEpRegisterW` |
| Security | `QueryTransientObjectSecurityDescriptor(9, "InteropRPC\Interface")` |

| Opnum | Function | Use |
|-------|----------|-----|
| 0 | `sub_100185C0` | Open a client |
| 1 | `sub_10018640` | Close it |
| 2 | `sub_10018670` | Wait for an event (asynchronous) |
| 5 | `sub_10018784` | Type of the next event (1 to 6) |
| 6 | `sub_100187E4` | Get a position |
| others | | ? |
