## CmNet.dll

Client library of the Connection Manager of Windows Phone 8.1: the `Cm…` API used to choose, acquire and release a network connection (Wi-Fi, cellular, …) and to manage the connections and their policies.  
`CmNet.dll` (274 functions, 52 exports) is mostly an RPC client: it keeps the sessions and the connection handles in the process, and sends the requests to the Connection Manager service through [three RPC interfaces](#rpc) (their GUIDs are also found in `CmService.dll`, not analysed). Two things are done locally: the [name resolution](#cmgetfirstipaddr--cmgetnextipaddr) on the interface of a connection (`DnsQueryEx`), and the Wi-Fi to cellular [failover check](#candidate-connections).  
Used by [WiFiConnSvc.dll](./wificonnsvc.md) and by many binaries that aren't analysed (`WinhttpPalWp.dll`, `wininetpalwp.dll`, `WebioPalWp.dll`, `PhoneService.dll`, `DpuSvc.dll`, `IcsService.dll`, `omadmclient.exe`, …: they contain its name). On the other side of the service, the Wi-Fi connections are handled by the plug-in [wlancsp.dll](./wlancsp.md).

Location on the phone: ?  

### Imports

| DLL | Functions |
|-----|-----------|
| RPCRT4.dll | `RpcStringBindingComposeW`, `RpcBindingFromStringBindingW`, `RpcBindingSetAuthInfoExW`, `RpcBindingFree`, `RpcStringFreeW`, `NdrClientCall2`, `I_RpcExceptionFilter` |
| [SecRuntime.dll](./secruntime.md) | `QueryTransientObjectSecurityDescriptor`, `FreeTransientObjectSecurityDescriptor`, `CapabilityCheck` |
| EMCLIENT.dll | `RmAccessCheck` |
| WS2_32.dll | `WSAStringToAddressW`, `htons`, `ntohl` |
| DNSAPI.dll (delay-load) | `DnsQueryEx`, `DnsCancelQuery`, `DnsFree` |
| CfmClient.dll (delay-load) | `CfmNotifReport` |
| ntdll.dll | `NtQueryWnfStateData`, `RtlQueryPackageIdentity`, `WinSqmStartSession`, `WinSqmSetDWORD`, `WinSqmIncrementDWORD`, `WinSqmEndSession` |
| api-ms-win-core-registry-l1-1-0.dll | `RegOpenKeyExW`, `RegQueryValueExW`, `RegCloseKey` |
| api-ms-win-core-synch-l1-2-0.dll | Critical sections, `CreateEventW`, `SetEvent`, `ResetEvent`, `WaitForSingleObject`, `InitOnceExecuteOnce`, `Sleep` |
| api-ms-win-core-processthreads-l1-1-2.dll | `GetCurrentProcess`, `GetCurrentProcessId`, `GetCurrentThread`, `OpenProcessToken`, `OpenThreadToken`, `TerminateProcess` |
| api-ms-win-security-base-l1-2-0.dll | `ImpersonateSelf`, `RevertToSelf` |
| api-ms-win-eventing-provider-l1-1-0.dll | `EventRegister`, `EventUnregister`, `EventWrite` |
| api-ms-win-core-errorhandling-l1-1-2.dll | `GetLastError`, `SetLastError`, `SetUnhandledExceptionFilter`, `UnhandledExceptionFilter` |
| api-ms-win-core-sysinfo, -handle, -libraryloader, -heap-obsolete, -delayload, -rtlsupport | `GetTickCount`, `CloseHandle`, `DisableThreadLibraryCalls`, `LocalFree`, `ResolveDelayLoadedAPI`, `DelayLoadFailureHook`, `RtlCaptureContext`, … |
| msvcrt.dll | `malloc`, `free`, `operator new`/`delete`, `memcpy`, `memset`, `memcmp`, `wcslen`, `_initterm`, … |

The msvcrt and rtlsupport imports, `TerminateProcess` and the exception filters are the CRT startup and `/GS` security cookie code.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| `DNSAPI.dll` | delay-load | [Name resolution](#cmgetfirstipaddr--cmgetnextipaddr) on the interface of a connection |
| `CfmClient.dll` | delay-load | `CfmNotifReport(100, &interfaceIndex, 4)` when a DNS query times out |
| RPC server of the Connection Manager (`CmService.dll` ?) | `ncalrpc`, no endpoint ([RPC](#rpc)) | Everything else |

No DLL is loaded with `LoadLibrary` and no process or COM server is started.

### Exports

Unless stated otherwise, they return a [`CM_RESULT`](#results) (0 = success). All of them, except `CmApiInit` and `CmApiDeinit`, fail with 13033 when `CmApiInit` hasn't been called; the functions that don't return a `CM_RESULT` then give it through `SetLastError`. The names of the parameters are deduced from their use.

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| | **Initialisation, sessions** | | |
| 7 | `CmApiInit` | 0x1000518C | none → `BOOL` ([startup](#startup)) |
| 6 | `CmApiDeinit` | 0x100051D4 | none |
| 10 | `CmCreateSession` | 0x10005224 | none → session handle, or NULL |
| 11 | `CmCreateSessionReference` | 0x10006C44 | `HANDLE session` → second handle on the same [session](#session), or NULL |
| 9 | `CmCloseSession` | 0x1000528C | `HANDLE session` |
| 48 | `CmSetRequirements` | 0x100052EC | `HANDLE session`, [`requirements *`](#requirements-and-preferences), `DWORD size` |
| 46 | `CmSetPreferences` | 0x10005390 | `HANDLE session`, [`preferences *`](#requirements-and-preferences), `DWORD size` |
| 47 | `CmSetPriority` | 0x100054AC | `HANDLE session`, `DWORD priority` |
| 40 | `CmSetAcquireTimeout` | 0x10005554 | `HANDLE session`, `DWORD milliseconds` (default: infinite) |
| 42 | `CmSetCustomClientId` | 0x10006F9C | `HANDLE session`, `LPCWSTR clientId`. Needs `ID_CAP_NETWORKING_ADMIN` (13029); 13024 if the connection of the session is acquired |
| 44 | `CmSetDataActivityState` | 0x100055FC | `HANDLE session`, `int state` (1 or 2 expected): [data activity](#data-activity) |
| 43 | `CmSetDataActivityOnAcquire` | 0x100056A0 | `DWORD state`: 2 = on, 1 = off, anything else is an assertion failure. [Data activity](#data-activity) |
| | **Connections** | | |
| 21 | `CmGetFirstCandidateConnection` | 0x1000579C | `HANDLE session`, `LPCWSTR` ? (can be NULL), 0, `DWORD *connection` (out): [candidates](#candidate-connections) |
| 23 | `CmGetNextCandidateConnection` | 0x10005844 | `HANDLE session`, `DWORD *connection` (out) |
| 20 | `CmGetCurrentConnection` | 0x10006E64 | `HANDLE session` → connection handle of the session, or 0 |
| 1 | `CmAcquireConnection` | 0x100058E4 | `DWORD connection`: [acquire](#acquire-and-release) |
| 2 | `CmAcquireConnectionByInterfaceIndex` | 0x1000712C | `DWORD interfaceIndex` (not 0 or -1), `HANDLE *session` (out): [acquire](#acquire-and-release) |
| 35 | `CmReleaseConnection` | 0x100059F8 | `DWORD connection` |
| 8 | `CmAreConnectionsSame` | 0x10006DBC | `DWORD connection1`, `DWORD connection2` → `BOOL`: same connection id in the service |
| 17 | `CmGetConnectionDetailsByHandle` | 0x100062F8 | `DWORD connection`, [`details *`](#connection-details) (out), `DWORD *size` (in/out): details level 0 |
| 18 | `CmGetConnectionDetailsByHandleWithDetailsLevel` | 0x10006308 | same + `DWORD level` (0 or 1, else 13006) |
| 19 | `CmGetConnectionDetailsByName` | 0x100063CC | `LPCWSTR name`, `details *` (out), `DWORD *size` (in/out) |
| 29 | `CmGetTypeSpecificInfoByConnectionName` | 0x10006454 | `LPCWSTR name`, `DWORD` ?, `void *info` (out), `DWORD *size` (in/out) |
| 22 | `CmGetFirstIpAddr` | 0x10005AA0 | `DWORD connection`, `LPCWSTR host`, `DWORD family` (0, `AF_INET` 2 or `AF_INET6` 23), `USHORT localPort`, `USHORT remotePort`, [`addresses *`](#cmgetfirstipaddr--cmgetnextipaddr) (out), `DWORD *size` (in/out) |
| 24 | `CmGetNextIpAddr` | 0x10005B78 | `DWORD connection`, `addresses *` (in/out), `DWORD *size` (in/out) |
| | **Configuration of the connections** | | |
| 4 | `CmAddConnectionConfig` | 0x10005C7C | `LPCWSTR name`, `const void *config`, `DWORD size` |
| 16 | `CmGetConnectionConfig` | 0x10005D1C | `LPCWSTR name`, `void *config` (out), `DWORD *size` (in/out) |
| 27 | `CmGetToUpdateConnectionConfig` | 0x10005DC0 | same + `HANDLE *update` (out): [update](#configuration-updates) |
| 51 | `CmUpdateConnectionConfig` | 0x10005E44 | `HANDLE update`, `DWORD` ?, `const void *config`, `DWORD size` |
| 12 | `CmDeleteConnectionConfig` | 0x10005EB8 | `LPCWSTR name` |
| 13 | `CmEnumConnectionsConfig` | 0x10005F40 | `void *list` (out), `DWORD *size` (in/out) |
| 14 | `CmEnumConnectionsConfigByType` | 0x10005FB8 | `GUID type` (by value, R0–R3), `void *list` (out), `DWORD *size` (in/out). Wi-Fi types: see [wlancsp.dll](./wlancsp.md#connection-types) |
| 32 | `CmRaiseAutoConnectPriority` | 0x10006050 | `LPCWSTR name` |
| 41 | `CmSetConnectionCharacteristicValue` | 0x100070AC | `LPCWSTR name`, `DWORD` characteristic ?, `DWORD` value ? |
| 33 | `CmReevaluateAlwaysConnectedConnections` | 0x10006D44 | none → `BOOL` |
| | **Policies** | | |
| 26 | `CmGetPolicyConfig` | 0x100060D8 | `const void *key`, `DWORD keySize`, `void *policy` (out), `DWORD *size` (in/out) |
| 28 | `CmGetToUpdatePolicyConfig` | 0x10006178 | same + `HANDLE *update` (out): [update](#configuration-updates) |
| 52 | `CmUpdatePolicyConfig` | 0x100061F4 | `HANDLE update`, `const void *policy`, `DWORD size` |
| 15 | `CmEnumPolicyConfig` | 0x10006268 | `void *list` (in/out, the DWORD at +4 is sent to the service: policy type ?), `DWORD *size` (in/out, at least 8) |
| 30 | `CmIsPolicyAssociatedWithCaller` | 0x10006CB0 | none → `BOOL`, asked to the service with the service tag of the caller; TRUE if the RPC call fails |
| | **Notifications** | | |
| 34 | `CmRegisterNotificationsListener` | 0x100064E4 | [`registration *`](#notifications), `DWORD size`, `DWORD *listener` (out) |
| 50 | `CmUnregisterNotificationsListener` | 0x1000654C | `DWORD listener` |
| 25 | `CmGetNotification` | 0x100065AC | `DWORD listener`, `void *notification` (out), `DWORD *size` (in/out) |
| 31 | `CmPostRetryNotification` | 0x10006F24 | `LPCWSTR name`, `DWORD` ? |
| | **Activity, zero rating** | | |
| 45 | `CmSetNetworkActivityReference` | 0x100071BC | `DWORD` ? (sent with the service tag) |
| 3 | `CmAcquireNdisReference` | 0x1000722C | none (sends the service tag) |
| 36 | `CmReleaseNdisReference` | 0x10007298 | none (sends the service tag) |
| 49 | `CmSetZeroRatedPolicyState` | 0x10007304 | `DWORD` ? |
| 39 | `CmRequestZeroRateEnforcement` | 0x10007370 | `DWORD` ? |
| 5 | `CmAddZeroRatedClient` | 0x100073DC | `LPCWSTR` ?, `LPCWSTR` ?, `DWORD` ? |
| 38 | `CmRemoveZeroRatedClient` | 0x1000745C | `LPCWSTR` ?, `LPCWSTR` ? |
| 37 | `CmRemoveAllZeroRatedClients` | 0x100074D4 | none |

The service tag is `TEB.SubProcessTag` (TEB+0xF60), which identifies the service of a shared `svchost.exe`.

### Results

Decimal codes from 13000. The meanings are deduced from the code of this DLL (see also those of [wlancsp.dll](./wlancsp.md), seen from the service side):

| Code | Meaning |
|------|---------|
| 13000 | Invalid requirements |
| 13001 | Invalid preferences |
| 13002 | Unknown session, or no session owns this connection handle |
| 13003 | Unknown connection (or NULL name) |
| 13005 | The connection has no interface index (`CmGetFirstIpAddr`) |
| 13006 | Invalid parameter |
| 13007 | Unsupported structure version (4 is expected) |
| 13010 | Buffer too small |
| 13011 | `CmGetNextCandidateConnection` without `CmGetFirstCandidateConnection` |
| 13012 | No (more) candidate connection |
| 13013 | `CmGetNextIpAddr` without `CmGetFirstIpAddr` |
| 13014 | No (more) address, name not resolved, or 4 queries already running |
| 13015 | Acquisition already pending or cancelled |
| 13017 | Connection already acquired |
| 13018 | Connection not acquired / not connected |
| 13019 | The current connection must be released before getting a candidate |
| 13024 | Not allowed: failover refused, client id set too late |
| 13027 | Out of memory |
| 13028 | Pending (acquisition) |
| 13029 | Access denied |
| 13032 | Failure |
| 13033 | `CmApiInit` not called |
| 13036 | The service isn't available ([RPC](#rpc)) |

### Startup

`DllEntryPoint` (0x1000B474): CRT. `DllMain` (`sub_10007688`) disables the thread notifications, registers the [ETW](#etw) provider and allocates the global critical section; on detach it deletes the critical section and unregisters the provider.  
`CmApiInit` increments a reference counter; the first call creates the global objects (`CreateGlobals`, `sub_10004D14`). `CmApiDeinit` decrements it; the last call destroys them (`sub_10004EFC`), which closes the sessions, unregisters the listeners and frees the RPC bindings. Every other export first counts itself in the calls in progress (`EnterApi`, `sub_10004630`): the last `CmApiDeinit` asserts that there is none.

| Global | Comment |
|--------|---------|
| 0x1000D298 | Critical section protecting the two counters |
| 0x1000D2A0 | Number of `CmApiInit` |
| 0x1000D2AC | Number of calls in progress |
| 0x1000D2A8 | [Session manager](#session-manager) (0x70 bytes) |
| 0x1000D2B0 | List of the [connection updates](#configuration-updates) |
| 0x1000D290 | List of the [policy updates](#configuration-updates) |
| 0x1000D294 | List of the registered [listeners](#notifications) |
| 0x1000D29C | [RPC](#rpc) client: critical section, then the three binding handles at +0x18, +0x1C, +0x20 |
| 0x1000D2A4 | [Data activity on acquire](#data-activity) |
| 0x1000D2C4 | The caller doesn't get the default [requirement](#requirements-and-preferences) |
| 0x1000D2C0 | An NDIS reference is taken with each acquired connection |

The last two are set once, when the first session is created (`InitOnceExecuteOnce`, `sub_10003760`):
- 0x1000D2C4 = 1 if `RmAccessCheck(28, process id)` doesn't return `E_ACCESSDENIED`, otherwise the result of `CapabilityCheck` for `ID_CAP_DATAPLANUSAGE_ADMIN`;
- 0x1000D2C0 = 1 if `RmAccessCheck(29, process id)` returns 0.

### Session manager

Built by `sub_10004E24`.

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 0x0C | List of the session handles |
| 0x0C | 0x18 | Critical section of the list |
| 0x24 | 0x24 | Connection table: critical section, then the list of the [connections](#connection) at 0x3C |
| 0x48 | 4 | Last good connection cache enabled (`EnableLastGoodConnectionCache`, [registry](#registry)) |
| 0x4C | 0x18 | Critical section of the cache |
| 0x64 | 0x0C | Cache entries (list, 10 at most) |

#### Session

A session handle is the address of a reference-counted object of 12 bytes (vtable, counter, session). `CmCreateSessionReference` creates another one for the same session. The session itself (0x70 bytes):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | vtable |
| 0x04 | 4 | Reference counter |
| 0x08 | 4 | Requirements |
| 0x0C | 4 | Preferences |
| 0x10 | 4 | Priority |
| 0x14 | 4 | Acquire timeout (-1) |
| 0x18 | 4 | Data activity state |
| 0x1C | 4 | Connection table |
| 0x20 | 0x0C | List of the candidates (connection ids of the service) |
| 0x2C | 4 | Current candidate |
| 0x30 | 4 | Handle of the current connection |
| 0x34 | 1 | `CmGetFirstCandidateConnection` done |
| 0x38 | 4 | Last good connection cache |
| 0x3C | 1 | Nothing to add to the cache (order taken from the cache, or cache disabled) |
| 0x40 | 4 | Number of notification registrations of type 700 |
| 0x44 | 4 | Value identifying the session in these [notifications](#notifications) (address of the session) |
| 0x48 | 0x18 | Critical section |
| 0x60 | 4 | Service tag of the thread that created the session |
| 0x64 | 4 | Custom client id (string) |
| 0x68 | 4 | Number of session handles |
| 0x6C | 1 | The current candidate is a cellular connection that follows a Wi-Fi one (failover) |
| 0x6D | 1 | This failover isn't allowed |

#### Connection

A connection handle is a number from a counter of the process (0x1000D048). Object of 0x3C bytes, created by `sub_10008B08`:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Connection id of the service |
| 0x04 | 4 | Handle |
| 0x08 | 4 | Session value for the notifications (session +0x44), or 0 |
| 0x0C | 4 | Priority |
| 0x10 | 4 | Acquire timeout |
| 0x14 | 1 | Acquired |
| 0x15 | 1 | Has been acquired (not reset by the release) |
| 0x16 | 1 | NDIS reference taken |
| 0x18 | 4 | [Resolver](#cmgetfirstipaddr--cmgetnextipaddr) |
| 0x1C | 4 | Session |
| 0x20 | 4 | Id of the pending acquire request |
| 0x24 | 4 | Event of the acquire request |
| 0x28 | 0x10 | Cancel handles of the DNS queries (4) |
| 0x38 | 4 | Critical section (of the session) |

### Requirements and preferences

Same layout for both, checked and copied by `sub_10003304` (requirements) and `sub_1000340C` (preferences):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Version, 4 |
| 0x04 | 4 | Number of entries |
| 0x08 + 12 n | 4 | Characteristic, 0…7 |
| 0x0C + 12 n | 4 | Operator: 0…3 (requirements) or 0…5 (preferences) |
| 0x10 + 12 n | 4 | Value (preferences: only with the operators 2…5, otherwise replaced by 0) |

If the session has no requirement and the caller isn't privileged (0x1000D2C4 = 0), `CmGetFirstCandidateConnection` sets one: characteristic 4, operator 0, value 3. It's related to the data plan usage, given the capability that avoids it (`ID_CAP_DATAPLANUSAGE_ADMIN`) ?

### Candidate connections

`CmGetFirstCandidateConnection` (`sub_1000387C`):

1. Sets the default requirement if needed. If the session has no requirement or only just got this one, the caller isn't privileged, ETW is enabled and the WNF state [`WNF_CNET_DPU_GLOBAL_STATE_OVER_LIMIT`](#wnf-state) isn't 0, logs the package name of the caller (event 404).
2. Returns 13019 if the current connection of the session is still acquired.
3. Asks the service for the candidates (opnum 0): array of DWORD, 10 at first, up to 5 tries while the buffer is too small.
4. If the last good connection cache has an entry for the same list, moves its connection to the front.
5. Creates the connection object of the first candidate and returns its handle. If the list is empty, the result is 13012.

The errors of the service are returned as 13032, except 13008 and 13029.

The cache is used only if `EnableLastGoodConnectionCache` isn't 0, for lists of at least 2 candidates. An entry is the list, the connection that worked and the time; it's valid for 30 s. It's added when the last handle of a session is closed, if the current connection has been acquired and isn't the first candidate.

`CmGetNextCandidateConnection` (`sub_10003CAC`) reads the details of the current connection, deletes it, and creates the connection of the next candidate. If the device type changes from `CMCD_WIFI` {3AD5E5A6-6448-4273-A265-A5E79E3852F6} to {F9A53167-4016-4198-9B41-86D9522DC019} (cellular, from the name of the registry key), it's a failover: allowed unless the registry value [`AllowFailover`](#registry) is 0.

### Acquire and release

`CmAcquireConnection` (→ `sub_10008340`):

1. Returns 13024 if the connection is a refused failover. Counts the failovers with [SQM](#sqm).
2. Returns 13017 if it's already acquired, 13015 if a request is pending.
3. Sends the acquire request (opnum 0 or 1) with the handle of an event. If the result is 13028 (pending), waits for the event with the acquire timeout, then reads the result (opnum 2).
4. On success: takes an NDIS reference (if 0x1000D2C0), sends the data activity state of the session if it's set, marks the connection as acquired, and does the [data activity on acquire](#data-activity) (whose result is ignored).

`CmReleaseConnection` (→ `sub_100084D8`) cancels the DNS queries, releases the NDIS reference, resets the data activity state to 0, and releases the connection in the service (opnum 3 or 2). If the connection isn't acquired and no request is pending, it returns 13018; a pending request that ended with an error is only forgotten (result 0).  
`CmCloseSession` also releases the connection, when the last handle of the session is closed.

`CmAcquireConnectionByInterfaceIndex` (→ `sub_100069F0`) creates a session and acquires, in one call to the service (opnum 5 or 3), the connection that uses the network interface. The caller gets the session handle.

### Data activity

`CmSetDataActivityState` sends the old and the new state of an acquired connection to the service (opnum 4); otherwise it's only stored in the session and sent by `CmAcquireConnection`. State 2 = active, 1 = inactive ?

`CmSetDataActivityOnAcquire` does it for the whole process: 2 increments a counter, 1 decrements it. While the counter is positive, each `CmAcquireConnection` (`sub_100081C4`) also acquires, once per interface index, a hidden session with the state 2. When the counter goes back to 0, the hidden sessions are set to state 1 and closed. The caller must have one of the capabilities `ID_CAP_NETWORKING`, `ID_CAP_NETWORKING_INTERNET_CLIENT`, `ID_CAP_NETWORKING_INTERNET_CLIENT_SERVER`, `ID_CAP_NETWORKING_PRIVATE_NETWORK_CLIENT_SERVER` (13029 otherwise).

### Connection details

Structure filled by the service; only the fields read by this DLL are known. The DLL itself first tries with 1000 bytes.

| Offset | Size | Comment |
|--------|------|---------|
| 0x000 | 4 | Version, 4 (set by the caller) |
| 0x318 | 16 | Device type GUID (see [candidates](#candidate-connections)) |
| 0x338 | 4 | State: 200 = connected |
| 0x35C | 4 | Interface index, -1 if none |
| 0x364 | 4 | Number of local addresses |
| 0x368 | 128 n | Local addresses (`SOCKADDR_STORAGE`) |

### CmGetFirstIpAddr / CmGetNextIpAddr

`CmGetFirstIpAddr` (`sub_100086D8`, `sub_10007C18`) gives the pairs of local and remote addresses that can be used to connect to a host through an acquired connection:

1. Reads the connection details: interface index and local addresses.
2. If `host` is an address (`WSAStringToAddressW`, IPv6 then IPv4 when the family is 0), uses it.
3. Otherwise resolves it on the interface with an asynchronous `DnsQueryEx` (`sub_10007960`): type A for IPv4, AAAA for IPv6, and AAAA with the option 0x4000 (`DNS_QUERY_DUAL_ADDR`) for the family 0. IPv6 is asked only if there is a loopback or global (2000::/3) IPv6 local address: otherwise the family 0 becomes IPv4, and the family 23 fails with 13014. Up to 4 queries per connection; they're cancelled by the release of the connection. A timeout (1460) is reported with `CfmNotifReport`.
4. Returns the first pair (`sub_10007E40`); `CmGetNextIpAddr` returns the next ones. The two addresses must be of the same family, and both or neither of them loopback (and link-local in IPv6).

Structure returned (0x308 bytes):

| Offset | Size | Comment |
|--------|------|---------|
| 0x000 | 4 | Version, 4 |
| 0x008 | 128 | Local address and port (`SOCKADDR_STORAGE`) |
| 0x088 | 128 | Remote address and port (`SOCKADDR_STORAGE`) |
| 0x108 | 0x200 | Name of the first DNS record (256 characters) |

Resolver object (0x228 bytes):

| Offset | Size | Comment |
|--------|------|---------|
| 0x000 | 4 | Interface index |
| 0x004 | 0x0C | Vector of the local addresses |
| 0x010 | 0x0C | Vector of the remote addresses |
| 0x01C | 4 | Index of the next pair |
| 0x020 | 2 | Local port (network order) |
| 0x022 | 2 | Remote port (network order) |
| 0x024 | 0x200 | Name |
| 0x224 | 4 | Error of the initialisation |

### Configuration updates

A configuration is modified in two steps. `CmGetToUpdateConnectionConfig` / `CmGetToUpdatePolicyConfig` read it and keep a copy; the update handle is the address of the object below. `CmUpdateConnectionConfig` / `CmUpdatePolicyConfig` send both the copy and the new configuration to the service (to detect a concurrent change ?). The handle is freed by the update, even when the service refuses it.

| Offset | Size | Connection update (0x8C bytes) |
|--------|------|---------|
| 0x00 | 0x82 | Name (65 characters) |
| 0x84 | 4 | Pointer to the old configuration |
| 0x88 | 4 | Size of the old configuration |

| Offset | Size | Policy update (0x10 bytes) |
|--------|------|---------|
| 0x00 | 8 | Pointer and size of the key |
| 0x08 | 8 | Pointer and size of the old policy |

### Notifications

`CmRegisterNotificationsListener` (`sub_10004B18`) sends this structure to the service and keeps the listener id returned:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 8 | ? |
| 0x08 | 4 | Number of entries |
| 0x0C + 140 n | 4 | Type of the entry |
| 0x10 + 140 n | 136 | Depends on the type |

Only the type 700 is handled by this DLL: the data begins with a session handle, which is replaced (in the structure of the caller) by the address of the session. The same value is then sent with the acquire requests of the session.  
The notification is read with `CmGetNotification`. How the listener is told that one is available isn't visible here (in the first 8 bytes of the structure ?).

### RPC

Bindings: `ncalrpc` without endpoint, authentication level 6 (`RPC_C_AUTHN_LEVEL_PKT_PRIVACY`), service 10 (`RPC_C_AUTHN_WINNT`), QoS version 5 (dynamic identity, `RPC_C_IMP_LEVEL_IDENTIFY`) with the server security descriptor of [`QueryTransientObjectSecurityDescriptor`](./secruntime.md#querytransientobjectsecuritydescriptor-0x10003c20)`(9, L"CmNetRpc\Server")` (`sub_10008E60`). There is one binding per interface, created on first use (`sub_10008F5C`).

Each stub tries up to 3 times, 1 s apart, while the exception is 1717, 1722, 1726, 1727 or 1753. Exceptions become 13029 (access denied), 13036 (one of the five above) or 13032. Every procedure takes the binding as first parameter and returns an RPC status; the last parameter is `[out] CM_RESULT *`, omitted below.

| Interface (1.0) | Stub descriptor | Level | Use |
|-----------------|-----------------|-------|-----|
| {8D629E2C-F7EC-49EB-A056-8B2BFEB96FAC} | 0x10001668 | 256 | [Queries](#queries) |
| {15E3DB5C-3B8F-4DD7-8CF8-BA73519DE99E} | 0x10001D00 | 1 | [Connections](#connections) |
| {1AD2F609-E30D-402E-9BA2-D78E52F3FA4B} | 0x100022D0 | 16 | [Administration](#administration), and the sessions with a custom client id |

The level is an internal constant. In the capability check of the DLL (`sub_10003674`), 1 stands for the `ID_CAP_NETWORKING…` capabilities and 16 for `ID_CAP_NETWORKING_ADMIN`: the service probably requires them for these interfaces ?

#### Queries

| Opnum | Stub | Called by | Parameters |
|-------|------|-----------|------------|
| 0 | `sub_10008FD0` | `CmGetFirstCandidateConnection` | `[in]` requirements, size, preferences, size, string; `[in,out]` buffer of ids, size; `[in]` service tag, client id |
| 1 | `sub_100096F8` | `CmGetConnectionConfig`, `CmGetToUpdateConnectionConfig` | `[in]` name; `[in,out]` buffer, size |
| 2 | `sub_10009990` | `CmEnumConnectionsConfig` | `[in,out]` buffer, size |
| 3 | `sub_10009A68` | `CmEnumConnectionsConfigByType` | `[in]` type GUID, 16; `[in,out]` buffer, size |
| 4 | `sub_10009B54` | `CmGetPolicyConfig`, `CmGetToUpdatePolicyConfig` | `[in]` key, size; `[in,out]` buffer, size |
| 5 | `sub_10009D48` | `CmEnumPolicyConfig` | `[in]` DWORD; `[in,out]` buffer, size |
| 6 | `sub_10009F00` | `CmGetConnectionDetailsByHandle…` | `[in]` connection id; `[in,out]` buffer, size; `[in]` level |
| 7 | `sub_10009FF8` | `CmGetConnectionDetailsByName` | `[in]` name; `[in,out]` buffer, size |
| 8 | `sub_1000A0E0` | `CmGetTypeSpecificInfoByConnectionName` | `[in]` name, DWORD; `[in,out]` buffer, size |
| 9 | `sub_1000A1D8` | `CmRegisterNotificationsListener` | `[in]` registration, size; `[out]` listener id |
| 10 | `sub_1000A2B0` | `CmUnregisterNotificationsListener`, last `CmApiDeinit` | `[in]` listener id |
| 11 | `sub_1000A360` | `CmGetNotification` | `[in]` listener id; `[in,out]` buffer, size |

#### Connections

| Opnum | Stub | Called by | Parameters |
|-------|------|-----------|------------|
| 0 | `sub_10009124` | `CmAcquireConnection` | `[in]` connection id, priority, session value, service tag, client id (NULL here), event handle; `[out]` request id |
| 2 | `sub_1000924C` | `CmAcquireConnection`, `CmReleaseConnection` | `[in]` request id; `[out]` result of the request |
| 3 | `sub_10009310` | `CmReleaseConnection` | `[in]` connection id, priority, session value, service tag, client id (NULL here) |
| 4 | `sub_1000942C` | `CmSetDataActivityState`, `CmAcquireConnection`, `CmReleaseConnection` | `[in]` connection id, old state, new state |
| 5 | `sub_10009504` | `CmAcquireConnectionByInterfaceIndex` | `[in]` interface index, service tag, client id (NULL here); `[out]` connection id |
| 6 | `sub_1000A73C` | `CmSetNetworkActivityReference` | `[in]` DWORD, service tag |
| 7 | `sub_1000A800` | `CmAcquireNdisReference`, `CmAcquireConnection` | `[in]` service tag |
| 8 | `sub_1000A8B4` | `CmReleaseNdisReference`, `CmReleaseConnection` | `[in]` service tag |

The opnum 1 isn't used.

#### Administration

The opnums 0 to 3 replace those of the other interfaces, with the same parameters, when the session has a custom client id.

| Opnum | Stub | Called by | Parameters |
|-------|------|-----------|------------|
| 0 | `sub_10008FD0` | `CmGetFirstCandidateConnection` | as opnum 0 of [Queries](#queries) |
| 1 | `sub_10009124` | `CmAcquireConnection` | as opnum 0 of [Connections](#connections) |
| 2 | `sub_10009310` | `CmReleaseConnection` | as opnum 3 of [Connections](#connections) |
| 3 | `sub_10009504` | `CmAcquireConnectionByInterfaceIndex` | as opnum 5 of [Connections](#connections) |
| 4 | `sub_10009620` | `CmAddConnectionConfig` | `[in]` name, configuration, size |
| 5 | `sub_100097E0` | `CmUpdateConnectionConfig` | `[in]` name, DWORD, old configuration, size, new configuration, size |
| 6 | `sub_100098DC` | `CmDeleteConnectionConfig` | `[in]` name |
| 7 | `sub_10009C4C` | `CmUpdatePolicyConfig` | `[in]` key, size, old policy, size, new policy, size |
| 8 | `sub_10009E30` | `CmIsPolicyAssociatedWithCaller` | `[in]` service tag, 0; the last parameter is the `BOOL` result |
| 9 | `sub_1000A968` | `CmSetZeroRatedPolicyState` | `[in]` DWORD |
| 10 | `sub_1000AA1C` | `CmRequestZeroRateEnforcement` | `[in]` DWORD |
| 11 | `sub_1000AAD0` | `CmAddZeroRatedClient` | `[in]` string, string, DWORD |
| 12 | `sub_1000ABA8` | `CmRemoveZeroRatedClient` | `[in]` string, string |
| 13 | `sub_1000AC6C` | `CmRemoveAllZeroRatedClients` | |
| 14 | `sub_1000A448` | `CmPostRetryNotification` | `[in]` name, DWORD |
| 15 | `sub_1000A50C` | `CmReevaluateAlwaysConnectedConnections` | |
| 16 | `sub_1000A5B0` | `CmSetConnectionCharacteristicValue` | `[in]` name, DWORD, DWORD |
| 17 | `sub_1000A688` | `CmRaiseAutoConnectPriority` | `[in]` name |

### Registry

| Key | Value | Comment |
|-----|-------|---------|
| `HKLM\Software\Microsoft\Windows Phone\ConnMgr` | `EnableLastGoodConnectionCache` | DWORD, 0 if missing: last good connection cache of the [candidates](#candidate-connections). Read when the API is initialised |
| `HKLM\SOFTWARE\Microsoft\Windows Phone\ConnMgr\CellularFailover` | `AllowFailover` | DWORD, 1 if missing: 0 forbids the [failover](#candidate-connections) from Wi-Fi to cellular. Read at each failover |

### WNF state

| Name | Owner, sequence | Data | Use |
|------|-----------------|------|-----|
| 0x1583002EA3BC1075 `WNF_CNET_DPU_GLOBAL_STATE_OVER_LIMIT` (`.text:0x1000148C`) | `CNET`, 2 | 4 bytes | Read with `NtQueryWnfStateData`, only to log the event 404 (also used by [wptimesvc.dll](./wptimesvc.md)) |

### ETW

Provider {7D3FBDDE-E6CC-4B91-A483-5A70AA31F2EC}, registered in `DllMain` (enable bits in `dword_1000D280`).

| Event | Level | Keyword | Enable bit | Written when |
|-------|-------|---------|------------|--------------|
| 100 | 2 (error) | 0x4 | 0x1 | Export called without `CmApiInit` |
| 200 | 2 (error) | 0x8 | 0x2 | RPC exception (code) |
| 201 | 2 (error) | 0x8 | 0x2 | `QueryTransientObjectSecurityDescriptor` failed (status) |
| 300 | 2 (error) | 0x10 | 0x4 | Data activity on acquire failed (result) |
| 400 | 4 (info) | 0x10 | 0x8 | End of `CmGetFirstIpAddr` (host, connection handle, result, …) |
| 401 | 4 (info) | 0x10 | 0x8 | `DnsQueryEx` returned (return value, status) |
| 402 | 4 (info) | 0x10 | 0x8 | Asynchronous DNS query completed (status) |
| 403 | 4 (info) | 0x10 | 0x8 | DNS query cancelled |
| 404 | 4 (info) | 0x10 | 0x8 | Unprivileged application using the network over the data limit ? (package name) |
| 405 | 2 (error) | 0x10 | 0x4 | Resolver not usable (host, error) |
| 406 | 2 (error) | 0x10 | 0x4 | The connection has no local address |
| 407 | 2 (error) | 0x10 | 0x4 | Address pair returned, or none left (name, index, number of pairs, result) |

### SQM

Session `g_WpSqmBiWeeklySession` {E2D43DAC-5CAB-4C09-8D18-5DF758ED1570} (as in [BthAvrcp.dll](./bthavrcp.md)).

| Data point | Comment |
|------------|---------|
| 2133 | Incremented by `CmAcquireConnection` for an allowed failover to cellular |
| 2134 | Incremented by `CmAcquireConnection` for a refused failover |
| 2135 | Value of `AllowFailover` (0 or 1), set at each failover |
