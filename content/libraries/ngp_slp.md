## ngp_slp.dll

Client of the Nokia location server `slp.pos.nlp.nokia.com`: it carries the requests of the GNSS service in an HTTPS `POST` and gives back the answers.  
Here "SLP" is the **Simple Location Protocol**, an XML and MIME format of Nokia ("SLP gateway", `SlpGw`). It isn't SUPL: the DLL contains no SUPL (ULP) code. The address of the SUPL server of the operator (H-SLP) isn't used here, it's given to the modem.  
The DLL only transports the data: it doesn't decode the content of the requests and of the answers. It's a C++ library with one worker thread, one HTTPS connection at a time, and up to several requests in each `POST`.  
It's imported by [ngp_svc.exe](../applications/ngp_svc.md#slp-gateway), which uses it to download the [assistance data](./ngp_core.md#assistance-data) of [ngp_core.dll](./ngp_core.md), and by [ngp_aop.dll](./ngp_aop.md) (services [`position`](./ngp_aop.md#online-positioning) and [`fingerprint`](./ngp_aop.md#upload)). It relies on [WINHTTP.dll](./winhttp.md) for the network and on [ngp_pos.dll](./ngp_pos.md) for the threads, the timers and the identity of the phone.

Location on the phone: `C:\Windows\System32\ngp_slp.dll` (its client certificate is in `C:\PROGRAMS\nGPSvc\cert`).  

190 856 bytes, 1704 functions, most of them C++ templates. Version string `2.0.14.0220`, PDB `wpodnpclient-releases_2.0.14.0220\build\windows\vs12\posclient\ARM\Win8.1Release\ngp_slp.pdb`. The names of the classes come from the RTTI. The names of the methods don't exist in the binary: they're descriptions, except the ones of the exports.

### Imports

| DLL | Functions |
|-----|-----------|
| [WINHTTP.dll](./winhttp.md) | `WinHttpOpen`, `WinHttpConnect`, `WinHttpOpenRequest`, `WinHttpAddRequestHeaders`, `WinHttpSendRequest`, `WinHttpWriteData`, `WinHttpReceiveResponse`, `WinHttpQueryHeaders`, `WinHttpReadData`, `WinHttpQueryOption`, `WinHttpSetOption`, `WinHttpSetStatusCallback`, `WinHttpCloseHandle` |
| CmOemUtil.dll | `ActivateCellularConnection`, `DeactivateCellularConnection`, `CmUtilSetWiFiActive`, `CmUtilSetWiFiDormant` |
| CRYPT32.dll | `PFXImportCertStore`, `CertEnumCertificatesInStore`, `CertCompareCertificateName`, `CertVerifySubjectCertificateContext`, `CertGetCertificateContextProperty`, `CertFreeCertificateContext`, `CertCloseStore` |
| XmlLite.dll | `CreateXmlReader` |
| [ngp_pos.dll](./ngp_pos.md), `posclient::core` | `IThread`, `ISemaphore`, `ITimer`: `create`; `IThread::sleep`; `AsyncCallDispatcher::openDispatcher`; `Directory`: `concat`, `openFile`; `Unicode`: conversions UTF-8 / UTF-16; `SystemInfo`: `getManufacturer`, `getModelId`, `getFirmware`, `getImsi`, `getImei`, `getHomeMcc`, `getHomeMnc` |
| [ngp_pos.dll](./ngp_pos.md), other | `LockableBase` (lock), `IStream::readUint8`, `network::IConnectionManager::create`, `network::IConnection::type`, `radioadaptation::IRadioAdaptation::open` |
| api-ms-win-core-synch-l1-2-0 | `CreateMutexW`, `WaitForSingleObject`, `ReleaseMutex` |
| api-ms-win-core-com-l1-1-1 | `CreateStreamOnHGlobal` |
| api-ms-win-core-sysinfo-l1-2-2 | `GetSystemTime` |

The rest (`MSVCR120`, `MSVCP120`, `EncodePointer`, `QueryPerformanceCounter`, `RaiseException`…) is the C and C++ runtime. `rand` and `srand` are used for the [MIME boundary](#request).

### Dependencies

| File | How | Use |
|------|-----|-----|
| `C:\PROGRAMS\nGPSvc\cert\slpclientcert.p12` | `Directory::openFile` of [ngp_pos.dll](./ngp_pos.md), then `PFXImportCertStore` | [Client certificate](#certificates) |
| `https://slp.pos.nlp.nokia.com:443/` | WinHTTP | Location server |

No DLL is loaded at run time, no process or COM server is started, and the registry isn't used.

### Exports

`SlpGwFactory` and `SlpGwRequestParam` are C++ classes. The addresses are the ones of the methods.

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 1 | `SlpGwRequestParam::SlpGwRequestParam` | 0x10004B10 | none |
| 2 | `SlpGw::~SlpGw` | 0x10004A24 | none |
| 3 | `SlpGwRequestParam::~SlpGwRequestParam` | 0x10004B7C | none |
| 4 | `SlpGwFactory::createSlpGw` (static) | 0x10004A38 | `int version` |
| 5 | `SlpGwRequestParam::externalize` | 0x10004FC0 | `const char *&, unsigned long &` |
| 6 | `SlpGwRequestParam::getPtrAttribute` | 0x10004F14 | `SlpGwRequestAttribute, void *&` |
| 7 | `SlpGwRequestParam::getStringAttribute` | 0x10004DDC | `SlpGwRequestAttribute, const char *&, unsigned long &length` |
| 8 | `SlpGwRequestParam::getUIntAttribute` | 0x10004E84 | `SlpGwRequestAttribute, unsigned long &` |
| 9 | `SlpGwRequestParam::internalize` | 0x10004FE0 | `const char *, unsigned long` |
| 10 | `SlpGwRequestParam::isAttributePresent` | 0x10004BA8 | `SlpGwRequestAttribute` |
| 11 | `SlpGwRequestParam::removeAttribute` | 0x10004BDC | `SlpGwRequestAttribute` |
| 12 | `SlpGwRequestParam::setPtrAttribute` | 0x10004D5C | `SlpGwRequestAttribute, void *` |
| 13 | `SlpGwRequestParam::setStringAttribute` | 0x10004BF4 | `SlpGwRequestAttribute, const char *, unsigned long length` |
| 14 | `SlpGwRequestParam::setUIntAttribute` | 0x10004CB0 | `SlpGwRequestAttribute, unsigned long` |
| 15 | `SlpGwFactory::version` (static) | 0x10004A80 | none, returns 1 |

`createSlpGw` returns a [SlpGateway1](#slpgateway1) object (0x98 bytes), or `NULL` when the version isn't 1.  
`externalize` and `internalize` aren't implemented: they return 2001.

#### Attributes

`SlpGwRequestParam` is a dictionary: attribute → type (1 = string, 2 = integer, 3 = pointer) and value. Setting an attribute replaces its previous value. Reading an attribute with another type returns 2002, and reading a missing one returns 2004.

| Attribute | Type | Meaning | Given by ngp_svc.exe |
|-----------|------|---------|----------------------|
| 1 | String | Operation, name of the XML element of the [request](#request) | `download` |
| 2 | String | Service: `gnss`, `position` or `fingerprint` | `gnss` |
| 3 | String | Version of the service | `1.000` |
| 4 | String | `Content-Transfer-Encoding` | `binary` |
| 5 | String | `Content-Type` of the data | `application/octet-stream` |
| 101 | Integer | Maximum size of the pieces of the answer given to the observer | 0x2000 |
| 102 | Integer | [Priority](#network-conditions) of a request, 3 by default | Yes, but ignored |
| 201 | Pointer | [Observer](#observer) | The `nGpSlp` object |

### SlpGateway1

Object used by the client. It's a thin layer over the [shared engine](#engine).

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | vtable (0x1001E83C) |
| 0x04 | 4 | Engine `SlpGwMain`, `NULL` when not connected |
| 0x08 | 8 | `SlpGwObserverWrapper`: vtable, and the observer (attribute 201) |
| 0x10 | 5 × 0x18 | Strings: attributes 1 to 5 |
| 0x88 | 4 | Attribute 101 |
| 0x8C | 4 | [Dispatcher](./ngp_pos.md#threads-and-synchronisation) of the thread that called `connect` ?: the observer is called on this thread, with `QueueUserAPC` |
| 0x90 | 1 | Connected |
| 0x94 | 4 | Client number |

| vtable | Method | Address | Role |
|--------|--------|---------|------|
| 0x00 | Destructor | `sub_10005194` | |
| 0x04 | Connect (`SlpGwRequestParam *`) | `sub_10005240` | The attributes 1 to 5, 101 and 201 are mandatory (2002). The service must be `gnss`, `position` or `fingerprint` (2201). 2102 if already connected. Nothing is sent to the network |
| 0x08 | Disconnect | `sub_10005610` | Ends the requests of this client with 2206 |
| 0x0C | Attach a request (`int *id, SlpGwRequestParam *`) | `sub_10005670` | The request waits for the next `POST`, but doesn't start it. Reads the attribute 102 |
| 0x10 | Start a request (`int *id`) | `sub_1000572C` | Starts a `POST` as soon as possible. The `SlpGwRequestParam *` given by [ngp_svc.exe](../applications/ngp_svc.md#slp-gateway) as third parameter isn't read, so its priority has no effect |
| 0x14 | Give the data (`const void *, int size, bool last, int id`) | `sub_10005800` | Only allowed when the observer is asked for the data. `last` isn't read |
| 0x18 | Cancel a request (`int id`) | `sub_10005884` | The request ends with 2207 |
| 0x1C | ? | `sub_100058E0` | Returns 2001 |

When the client isn't connected, the methods that return a status return 2204.

#### Observer

Interface `MSlpGwObserver`, implemented by the client:

| vtable | Parameters | Called when |
|--------|------------|-------------|
| 0x04 | `int id` | The gateway wants the data of the request |
| 0x08 | `const void *data, int size, int id, int status` | A piece of the answer is received. The status is 2301, or 2303 for the last piece |
| 0x0C | `int mask` | [State of the network](#network-conditions), before the data are asked |
| 0x10 | `int error, int id` | The request is finished, with 0 or an error |

#### Status codes

| Value | Meaning |
|-------|---------|
| 0 | Success |
| 2001 | General error, also used for the network and HTTP errors |
| 2002 | Missing attribute, or wrong type |
| 2003 | Out of memory |
| 2004 | Not found |
| 2102 | Already connected |
| 2201 | Service not supported, or `Client.ProtocolError` / `Client.VersionNotSupported` of the server |
| 2202 | `Client.NotAuthorized` of the server |
| 2204 | Not connected, or failure of the connection |
| 2206 | The client is disconnected |
| 2207 | Request cancelled, or its data didn't arrive in time |
| 2301, 2303 | Answer: more data follow / last data |
| ≥ 100000 | Internal codes, replaced by 2001 for the client |

### Engine

`SlpGwMain` (0xF0 bytes) is shared by all the gateways of the process: global pointer at 0x10029FBC, with a number of users, protected by the mutex at 0x10029FC4. It's created by the first connection (`sub_100085EC`) and deleted by the last disconnection (`sub_10008718`).

| Offset | Size | Comment |
|--------|------|---------|
| 0x08 | 0x28 | `SlpGwHttpSession`: WinHTTP session, state of the cellular and Wi-Fi connections |
| 0x30 | 0x18 | `SlpGwHttpConnection` |
| 0x48 | 0x4C | `SlpGwSlpRequest`: HTTP request |
| 0x98 | 4 | `SlpGwSlpHandler`: list of requests, format of the messages |
| 0x9C | 0x10 | Last request id |
| 0xAC | 4 | Last client number |
| 0xB0 | 0x10 | Thread |
| 0xC0, 0xC4 | 4 each | Semaphores: thread started / event waiting |
| 0xC8, 0xC9, 0xCA | 1 each | Stop asked / thread finished / `POST` in progress |
| 0xD0 | 0x1C | Queue of events |
| 0xEC | 4 | Number of users |

The thread (`sub_10008C7C`) is created on demand and processes a queue of events, the most urgent first:

| Order | Event | Sent by | Action |
|-------|-------|---------|--------|
| 1 | 4 | Stop | Closes the HTTP handles, then the thread ends |
| 2 | 2 | Callback of WinHTTP | Next step of the [exchange](#exchange) |
| 3 | 3 | Data of a request complete, or timeout | Same |
| 4 | 1 | Start of a request | Connects and sends the headers. Only when no `POST` is in progress |

Each request (`SlpGwRequestData`, 0xE0 bytes) has a state at +0xD4:

| State | Meaning |
|-------|---------|
| 1 | Waits for a `POST` |
| 2 | Chosen for the current `POST` |
| 3 | Its data are asked to the client |
| 4 | Data complete |
| 5 | Sent |
| 6 | Answer received |
| 7 | Finished |

#### Settings

The class `posclient::Settings` looks like a configuration reader, but all its values are constants (`sub_1001AEC8`, `sub_1001ACEC`). They can't be changed without modifying the DLL.

| Name | Value | Use |
|------|-------|-----|
| `server_name` | `slp.pos.nlp.nokia.com` | |
| `server_port` | 443 | |
| `thread_wait_msec` | 300000 | Wait for the end of the thread (5 minutes) |
| `client_cert_dir` | `C:\PROGRAMS\nGPSvc\cert` | [Client certificate](#certificates) |
| `client_cert_filename` | `slpclientcert.p12` | |
| `prepare_first_data_request_timeout`, `attach_first_data_request_timeout` | 500 | Time (ms) given to the client to supply its data |
| `prepare_data_request_timeout`, `attach_data_request_timeout` | 200 | Same, after each piece of data |

### Exchange

1. **Connection** (`sub_10009320`, `sub_10003178`): `CmUtilSetWiFiActive` and `ActivateCellularConnection` with the name of the server, then `WinHttpOpen` (asynchronous, default proxy, no user agent) and `WinHttpConnect`.
2. **Request** (`sub_100034C8`): `WinHttpOpenRequest` for `POST /` with `WINHTTP_FLAG_SECURE` and `WINHTTP_FLAG_REFRESH`. The keep-alive is disabled (`WINHTTP_DISABLE_KEEP_ALIVE`), and the client certificate is set (`WINHTTP_OPTION_CLIENT_CERT_CONTEXT`). Without this certificate the exchange fails.
3. **Headers** (`sub_10003520`): `transfer-encoding: chunked` and the `content-type` of the [message](#request). They're sent without any body.
4. **Server certificate** (`sub_100038FC`): once the headers are sent, the certificate of the server is [checked](#certificates). The body, which contains the identity of the phone, is only sent after this check.
5. **Data** (`sub_10011EB0`): the waiting requests are grouped in the same message. Each client receives the state of the network, then is asked for its data. The XML part is sent first, then the data of each request in the order of their numbers. Each block is written as an HTTP chunk.
6. **Answer** (`sub_10003AB4`): the status must be 200. The body is read in blocks of 5119 bytes, then decoded.
7. The three WinHTTP handles are closed, `DeactivateCellularConnection` and `CmUtilSetWiFiDormant` release the network. The next waiting request starts a new connection.

The callback of the request (`sub_10008A30`) handles these WinHTTP notifications: `SENDREQUEST_COMPLETE`, `WRITE_COMPLETE`, `HEADERS_AVAILABLE`, `READ_COMPLETE`, `REQUEST_ERROR`, `SECURE_FAILURE` and `HANDLE_CLOSING`. The callbacks of the session and of the connection only handle `HANDLE_CLOSING`.

#### Network conditions

Before it asks for the data, the DLL computes a mask (`sub_10011E7C`). It's also given to the observer.

| Bit | Meaning |
|-----|---------|
| 1 | Always set |
| 2 | All the active connections of the `IConnectionManager` have the type 1 ([Wi-Fi](./ngp_pos.md#iconnectionmanager)) |
| 4 | The [state of the cellular network](./ngp_pos.md#measurements) of `IRadioAdaptation` is 0 or 4, or isn't available (roaming or unknown ?) |

It decides which requests take part in the `POST` (`sub_10012C24`), according to their priority (attribute 102):

| Mask | Priorities accepted |
|------|---------------------|
| Bit 2 set | All |
| Bit 4 set, bit 2 clear | 3 |
| Bits 2 and 4 clear | 2 and 3 |

If the request that started the `POST` isn't accepted, or was cancelled, nothing is sent. The requests of [ngp_svc.exe](../applications/ngp_svc.md#slp-gateway) always have the priority 3. [ngp_aop.dll](./ngp_aop.md) uses 3 for the positions, and 1 or 2 for the [upload of the fingerprints](./ngp_aop.md#upload), according to the age of the last one.

#### Request

The body is a `multipart/related` message. Its boundary is made of 70 random characters (`sub_1001270C`), from `rand` seeded with the minutes, seconds and milliseconds of the clock. The header is:

`content-type: multipart/related;boundary="<boundary>";type=text/xml;start="slpMessagePart"`

The first part (`sub_10011F78`), of type `text/xml` and `Content-ID: slpMessagePart`, describes the phone and the requests:

```xml
<?xml version="1.0"?>
<SimpleLocationProtocol version="2.0">
  <SlpRequest type="terminal" platform="windows" swId="slpgw" swVersion="2.0.14.0220"
              fwId="<manufacturer>;<model>;<firmware>" imsi="…" imei="…" mcc="…" mnc="…">
    <download type="gnss" version="1.000" oid="1" href="cid:part1" />
  </SlpRequest>
</SimpleLocationProtocol>
```

- There's one element per request. `download`, `gnss` and `1.000` are the attributes 1, 2 and 3.
- `oid` is the number of the request in the message: 1 for the request that started the `POST`, then 2, 3…
- `mcc` and `mnc` are the ones of the home network. Each attribute from `imsi` to `mnc` is omitted when it isn't available.
- `imsi` and `imei` are [incomplete](./ngp_pos.md#systeminfo): `imsi` is the MCC and the MNC of the home network completed with `0`, `imei` is the first 8 digits (model of the phone) followed by 7 `0`.
- The `;` in the manufacturer, the model and the firmware are replaced by `_`.

Each request then has its own part (`sub_100123FC`), with the headers `Content-Type` (attribute 5), `Content-Transfer-Encoding` (attribute 4) and `Content-ID: part<oid>`, followed by the data of the client.

> [!NOTE]
> In spite of their names, `imsi` and `imei` don't identify the user or the phone: they only give the home operator and the model.

#### Answer

The answer is a `multipart` message too. Its `content-type` header must contain `boundary=` and `start=` (`sub_1000B94C`). The parts are separated and stored by `Content-ID` (`sub_1000BAC4`), and the part named by `start` is read with XmlLite (`sub_10018E58`):

- the root is `SimpleLocationProtocol`, and it must contain an element `SlpResponse`
- the attribute `status` of `SlpResponse` is `ok`, `Client.ProtocolError`, `Client.VersionNotSupported` or `Client.NotAuthorized` ([status codes](#status-codes)). Any other value gives 2001
- each element `result` in `SlpResponse` has the attributes `oid` (number of the request) and `href` (`cid:` followed by the `Content-ID` of the part with the data)

The data of the part are given to the client of the request `oid`, in pieces of at most the size of the attribute 101. A request without `result` ends with 2001.

### Certificates

**Server** (`sub_1001B264`): in addition to the usual checks of WinHTTP, the DLL looks for the self-signed certificates in the chain sent with the certificate of the server. There must be at least one, and the SHA-1 hash of each of them must be in a list of 31 hashes (0x10029010). So a root certificate added to the phone isn't enough to intercept the exchange.

**Client** (`sub_10012F38`, `sub_1001B4A8`): the file `slpclientcert.p12` is imported with `PFXImportCertStore`, and the first certificate of the store is used. The certificate is loaded once and kept by the engine.

> [!NOTE]
> The file is protected by a password written in the DLL, hidden by a simple XOR (`sub_1001B070`). If it fails, a second one is tried (`sub_1001B16C`). This doesn't protect the private key: anybody who has the two files can use the certificate.

### Startup

`DllEntryPoint` (0x1001BDC4): `__security_init_cookie`, then `dllmain_dispatch` (C runtime, constructors of the constant strings). `DllMain` (`sub_1001B58C`) creates the mutex of the [engine](#engine) without name on `DLL_PROCESS_ATTACH`, and closes it on `DLL_PROCESS_DETACH`.  
There's no ETW or WPP trace.
