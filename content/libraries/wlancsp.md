## wlancsp.dll

Wi-Fi Connection Service Provider (CSP) of the Windows Phone Connection Manager (internal name `Wlan_CSP.dll`, 102 400 bytes, 328 functions, with symbols).  
`wlancsp.dll` is the plug-in through which the Connection Manager (client side: [CmNet.dll](./cmnet.md)) handles Wi-Fi connections. It exports the generic `CmCsp*` interface (initialise, add / update / delete / get a connection configuration, connect, disconnect, query the state, migrate an old configuration). It keeps a list of named Wi-Fi connections, each with an optional WLAN XML profile, and drives them through the Native Wi-Fi API of [WLANAPI.DLL](./wlanapi.md) (`WlanSetProfile`, `WlanConnect`, `WlanDisconnect`, scans and ACM notifications). It then waits for an IP address on the interface (`NotifyUnicastIpAddressChange`) before it reports the connection as up. State changes go back to the Connection Manager through a callback, on a work-item queue. The DLL also holds the "NIC active" reference of the Wi-Fi adapter on `\\.\NDIS` (deep-sleep policy) and sets its wake capability through WMI. It talks to the Wi-Fi connection service `WifiConnSvc` through five `WIFI` WNF states and the `WiFiConnSvc` registry keys (connection order, ignored networks, stale-network interval).  
The profile parser and validator (MSXML 6 with the `%windir%\L2Schemas` schemas, `AcmValidateProfileStatic`, `MSMSecValidateProfile`, `OneXValidateProfile`) are compiled-in copies of the [WLANSVC.DLL](./wlansvc.md) code. The host that loads the CSP (the Connection Manager service) isn't among the analysed binaries. Below it are [WLANSVC.DLL](./wlansvc.md) (through [WLANAPI.DLL](./wlanapi.md)) and the miniport [qcwlan8930.sys](../drivers/qcwlan8930.md).

Location on the phone: `C:\Windows\System32\wlancsp.dll` ? (extracted with [WLANAPI.DLL](./wlanapi.md), [WLANSVC.DLL](./wlansvc.md), [WLANHLP.DLL](./wlanhlp.md), [WLANMSM.DLL](./wlanmsm.md), [WLANSEC.DLL](./wlansec.md), [WLANUTIL.DLL](./wlanutil.md), [WlanCountrySvc.exe](../applications/wlancountrysvc.md) and [WlanProxyDriver.sys](../drivers/wlanproxydriver.md)).  

### Imports

| DLL | Functions |
|-----|-----------|
| wlanapi | `WlanOpenHandle`, `WlanCloseHandle`, `WlanRegisterNotification`, `WlanEnumInterfaces`, `WlanQueryInterface`, `WlanGetInterfaceCapability`, `WlanGetAvailableNetworkList`, `WlanGetNetworkBssList`, `WlanScan`, `WlanGetProfile`, `WlanSetProfile`, `WlanSaveTemporaryProfile`, `WlanDeleteProfile`, `WlanConnect`, `WlanDisconnect`, `WlanFreeMemory`, `WlanStringToSsid`, `WlanUtf8SsidToDisplayName` |
| IPHLPAPI | `NotifyUnicastIpAddressChange`, `CancelMibChangeNotify2`, `GetUnicastIpAddressTable`, `DeleteUnicastIpAddressEntry`, `ConvertInterfaceGuidToLuid`, `GetIfTable2`, `FreeMibTable` |
| DNSAPI | `DnsFlushResolverCache` |
| WS2_32 | `htons` |
| ntdll | `RtlSubscribeWnfStateChangeNotification`, `RtlUnsubscribeWnfNotificationWaitForCompletion`, `RtlPublishWnfStateData`, `NtQuerySystemTime`, `WinSqmStartSession`, `WinSqmEndSession`, `WinSqmSetDWORD`, `WinSqmIncrementDWORD`, `EtwTraceMessage` |
| DEVOBJ | `DevObjCreateDeviceInfoList`, `DevObjGetClassDevs`, `DevObjEnumDeviceInfo`, `DevObjGetDeviceProperty`, `DevObjOpenDevRegKey`, `DevObjDestroyDeviceInfoList` |
| WMICLNT | `WmiOpenBlock`, `WmiQuerySingleInstanceW`, `WmiSetSingleInstanceW`, `WmiCloseBlock` |
| SecRuntime | `CapabilityCheck` |
| WiFiHelper | `Dot11SsidToHexString` |
| eappcfg | `EapHostPeerGetMethods`, `EapHostPeerGetMethodProperties`, `EapHostPeerConfigXml2Blob`, `EapHostPeerConfigBlob2Xml`, `EapHostPeerFreeMemory`, `EapHostPeerFreeErrorMemory` |
| CRYPT32 | `CryptUnprotectData` |
| RPCRT4 | `RpcImpersonateClient`, `RpcRevertToSelfEx`, `UuidFromStringW` |
| OLEAUT32 | `SysAllocString`, `SysFreeString`, `SysStringLen`, `VariantInit`, `VariantClear`, `VariantChangeType` |
| api-ms-win-core-com-l1-1-1 | `CoInitializeEx`, `CoUninitialize`, `CoCreateInstance` |
| api-ms-win-core-registry-l1-1-0 | `RegOpenKeyExW`, `RegCreateKeyExW`, `RegQueryValueExW`, `RegSetValueExW`, `RegDeleteValueW`, `RegCloseKey` |
| api-ms-win-service-management-l1-1-0, api-ms-win-service-winsvc-l1-2-0 | `OpenSCManagerW`, `OpenServiceW`, `QueryServiceStatus`, `CloseServiceHandle` |
| api-ms-win-core-file-l1-2-1, api-ms-win-core-io-l1-1-1 | `CreateFileW`, `DeviceIoControl` |
| api-ms-win-core-libraryloader-l1-2-0 | `LoadLibraryExW`, `GetProcAddress`, `FreeLibrary` |
| api-ms-win-core-threadpool-legacy-l1-1-0 | `QueueUserWorkItem` |
| api-ms-win-core-synch-l1-2-0, api-ms-win-core-kernel32-legacy-l1-1-1 | `CreateEventW`, `SetEvent`, `ResetEvent`, `WaitForSingleObject`, `WaitForMultipleObjects`, `Sleep`, critical sections |
| api-ms-win-core-sysinfo-l1-2-2, api-ms-win-core-timezone-l1-1-0 | `GetSystemTime`, `GetTickCount64`, `GetSystemWindowsDirectoryW`, `SystemTimeToFileTime` |
| api-ms-win-core-processthreads-l1-1-2 | `GetCurrentThread`, `OpenThreadToken`, `GetCurrentProcess`, `TerminateProcess` |
| api-ms-win-eventing-provider-l1-1-0 | `EventRegister`, `EventUnregister`, `EventWrite` |
| others | `CloseHandle`, heap, string conversion (`MultiByteToWideChar`, `WideCharToMultiByte`, `lstrcmpW`), `LocalFree`, error handling, `RtlCaptureContext` / `RtlLookupFunctionEntry` / `RtlVirtualUnwind` |
| msvcrt | `malloc`, `free`, `operator delete`, `memcpy`/`memmove`(`_s`), `memset`, `memcmp`, `wcslen`, `wcscmp`, `wcsstr`, `strlen`, `swprintf_s`, `_vsnwprintf`, `iswdigit`, `iswxdigit`, `towlower`, `mbtowc`, CRT start-up |

`TerminateProcess`, `GetCurrentProcess`, `SetUnhandledExceptionFilter`, `UnhandledExceptionFilter`, `RaiseException`, the `Rtl*` unwind functions and the msvcrt `_initterm` / `_onexit` / `_lock` / `__dllonexit` / `_XcptFilter` / `_amsg_exit` / `__C_specific_handler` imports are the CRT and `/GS` boilerplate. All imports are ordinary (no delay-load): the `*_0` functions (0x10011C4C…0x10011DC0) are plain import thunks.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| `iphlpapi.dll` | `LoadLibraryExW(L"iphlpapi.dll", 0, LOAD_LIBRARY_SEARCH_SYSTEM32)`, `GetProcAddress("GetWPAOACSupportLevel")`, `FreeLibrary` (`CspInterface::CspInterface`, 0x100091FC) | `GetWPAOACSupportLevel() == 2` (AOAC support level ?) enables the [stale network detection](#network-availability) |
| MSXML 6 (`msxml6.dll`) | `CoCreateInstance` `CLSID_DOMDocument60` {88d96a05-f192-11d4-a65f-0040963251e5} / `IID_IXMLDOMDocument2` (`XcCreateXmlDoc`, 0x1000FF24) and `CLSID_XMLSchemaCache60` {88d96a07-f192-11d4-a65f-0040963251e5} / `IID_IXMLDOMSchemaCollection` (`XcCreateSchemaCollection`, 0x100100B4) | Parse, validate and regenerate the WLAN XML profiles |
| `%windir%\L2Schemas\WLAN_profile_v1.xsd`, `WLAN_profile_v2.xsd`, `WLAN_policy_v1.xsd`, `OneX_v1.xsd`, `WLANAP_profile_v1.xsd`, `WFD_profile_v1.xsd` | `GetSystemWindowsDirectoryW` + `L"\\L2Schemas\\"` + file name, added to the schema cache (`WpCreateProfileSchemaCollection`, 0x1000AA18) | XML schemas of the namespaces `http://www.microsoft.com/networking/WLAN/profile/v1`, `…/WLAN/profile/v2`, `…/WLAN/policy/v1`, `…/OneX/v1`, `…/WLANAP/profile/v1`, `…/WiFiDirect/profile/v1` |
| `\\.\NDIS` | `CreateFileW` + `DeviceIoControl` (`CspInterface::InitializeNdis`, `UpdateNicRefFromLuid`) | "NIC active" reference of the Wi-Fi adapter, see [Devices and IOCTLs](#devices-and-ioctls) |
| `WifiConnSvc` service | `OpenSCManagerW` + `OpenServiceW(L"WifiConnSvc", SERVICE_QUERY_STATUS)` + `QueryServiceStatus` (`IsWifiConnSvcStarted`, 0x10008388) | Decides whether `CmCspSetNetworkQuietMode` waits for the acknowledgement of the service; the service is [WiFiConnSvc.dll](./wificonnsvc.md) |

### Exports

The `CM_RESULT` values returned are decimal codes from 13000 (0x32C8) up; `CspWin32ErrToCmErr` (0x10005D44) maps the Win32 errors to them. Meanings inferred from the code paths: 13003 not supported, 13004 unknown connection type, 13006 invalid parameter, 13007 unsupported structure version, 13010 buffer too small, 13015 / 13032 failure, 13017 already connected, 13018 already disconnected, 13024 Wi-Fi (station mode) disabled, 13027 out of memory, 13030 not implemented.

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 1 | `CmCspAddConnectionConfig` | 0x100050D0 | `LPCWSTR name`, `GUID type` (by value, R1–R3 + stack), `CspWiFiSpecificInfo *info`, `DWORD cbInfo` → `CM_RESULT`. Type must be one of the two [connection types](#connection-types) (13004 otherwise). Calls `CspAddOrUpdateConnectionConfig` (0x10004F18) → `CspConnAdd` |
| 2 | `CmCspCancelPendingConnect` | 0x10005550 | `LPCWSTR name`: sets the connection's cancel flag (+0x180, 0 → 2, atomic) then `WlanDisconnect`; 1168 → error if not found or already flagged |
| 3 | `CmCspClaimConnection` | 0x1000563C | ignored; returns 13003 (event `CmClaimOutOfBand`) |
| 4 | `CmCspCompareConnectionConfig` | 0x10005628 | ignored; returns 0 |
| 5 | `CmCspConnect` | 0x10005440 | `LPCWSTR name`, `DWORD resource`, `WCHAR *interfaceName` (out), `DWORD cbInterfaceName` → [connect](#connect); 13024 when the CSP is disabled, 13017 when already connected |
| 6 | `CmCspConnectionConfigMigrateNeeded` | 0x100056FC | `const CspWiFiSpecificInfo *info`, `DWORD cbInfo` (≥ 0x54), `BOOL *needed`, `DWORD *cbNew` → see [migration](#migration) |
| 7 | `CmCspDeinitialize` | 0x10004E40 | none: ends the SQM session, `InterfaceRemoval`, unregisters the ACM notification, `WlanCloseHandle`, waits for the notification queue to drain (`g_hQueueDoneEvent`), `CspConnDeinitialize`, clears the host callback |
| 8 | `CmCspDeleteConnectionConfig` | 0x100052B0 | `LPCWSTR name`: removes the connection and its interface profile (`WlanDeleteProfile`). For a connection of type {8568b401-…} that isn't flagged 0x40 and has +0xF4 = 0, marks the SSID as ignored in `WiFiConnSvc\Parameters\BUL` ([registry](#registry)). SQM 1818 = connection count |
| 9 | `CmCspDisconnect` | 0x100054E4 | `LPCWSTR name`: `CspConnDisconnect` = state trigger 2, then waits ≤ 60 s for the disconnect event (1460 timeout). 13018 if already disconnected |
| 10 | `CmCspEnableConnection` | 0x100056EC | ignored; returns 13030 |
| 11 | `CmCspGetConnectionConfig` | 0x1000517C | `LPCWSTR name`, `CspWiFiSpecificInfo *out`, `DWORD *cbOut` (in/out) → `CspConnGet`: rebuilds a version-3 structure (0xA0 + strings); 13010 and the size if too small |
| 12 | `CmCspGetConnectionInfo` | 0x100055EC | `LPCWSTR name`, `CM_CSP_CONNECTION_INFO *info`, `DWORD *cbInfo` → [connection info](#connection-info) |
| 13 | `CmCspGetResource` | 0x10005398 | `LPCWSTR name`, `BYTE *buffer`, `DWORD *cbBuffer`, `DWORD *resource`: when the connection is connected (state 4), `*resource` = the `resource` given to `CmCspConnect` (+0xA0) and `*cbBuffer` = 0. Otherwise `*resource` = 0 and the buffer receives the 16-byte GUID {c54dc729-87fa-48da-a1b5-479e209d9752} (meaning ?), 13010 if `*cbBuffer` < 16 |
| 14 | `CmCspGetTypeSpecificInfo` | 0x1000566C | `LPCWSTR name`, `DWORD infoType` (only 1; 50 otherwise), `WCHAR *buffer`, `DWORD *cb` (≤ 512): name of the WLAN profile of the connection (`PM_PROFILE` + 0x18) |
| 15 | `CmCspInitialize` | 0x10004B70 | `const CM_CSP_HOST_INFO *host`, `void *p2` (must be non-null, use ?), `CM_CSP_CAPS *caps` (out), `DWORD *cbCaps` (≥ 0x38) → [initialisation](#cmcspinitialize-0x10004b70) |
| 16 | `CmCspMigrateConnectionConfig` | 0x100058C4 | `const CspWiFiSpecificInfo *old`, `DWORD cbOld`, `CspWiFiSpecificInfo *new`, `DWORD *cbNew` → [migration](#migration) |
| 17 | `CmCspSetDataActivityState` | 0x100056E0 | ignored; returns 0 |
| 18 | `CmCspSetNetworkQuietMode` | 0x10005B28 | `BOOL quiet`: `ResetEvent(g_hActivityChangeComplete)`, publishes `quiet != 0` to `WNF_WIFI_CONNECTION_ACTIVE`; if that succeeds and `WifiConnSvc` is running (state neither stopped nor stop-pending), waits ≤ 5 s for the service's acknowledgement ([WNF](#wnf-states)). Always returns 0 |
| 19 | `CmCspUpdateConnectionConfig` | 0x1000523C | `LPCWSTR name`, `p2`, `p3` (unused), `CspWiFiSpecificInfo *info`, `DWORD cbInfo`, `BOOL *applied` (out): `CspConnUpdate` with the type forced to {8568b401-…} (a connection of the other type is converted and re-sorted). `*applied` = success and `info+0x48` = 0 |

Global objects:

- `g_ConnList` (0x100142B4, `LIST_ENTRY`, lock `g_csConnList`): the connections (`_CSP_WIFI_CONNECTION`, 392 bytes, reference counted at +0x9C, see [the connection object](#connection-object)), sorted by `CspConnAddList`: the {8568b401-…} connections first, then the {98af6531-…} ones by decreasing priority, then reordered by the registry connection order (`CspConnReorderLocalApList`).
- `g_cspInterface` (0x100145C8, `CspInterface`, built by the dynamic initializer at 0x10004B3C, destroyed with `atexit`): the single Wi-Fi interface.

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 0x18 | `CRITICAL_SECTION` (`EnterCriticalSection(&g_cspInterface)`) |
| 0x18 | 16 | Interface GUID (from `InterfaceArrival`, zero when there is none) |
| 0x28 | 1 | Interface present |
| 0x2A | 256 | Interface GUID as a string `{%08x-…}` (`CspConnGUIDToString`); copied to the caller by `CmCspConnect` and used for the `Tcpip\Parameters\Interfaces` key |
| 0x12C | 4 | Cached `WLAN_AVAILABLE_NETWORK_LIST *` (`ScanEvent`) |
| 0x130 | 4 | Scan-complete event (manual reset), set at the end of `ScanEvent`; `CspConnSetInterfaceProfile` waits ≤ 10 s on it after a `WlanScan` |
| 0x134 | 1 | NIC active reference held (`\\.\NDIS`) |
| 0x135 | 1 | NIC should be up (deep-sleep status; initially 1) |
| 0x138 | 4 | `\\.\NDIS` handle |
| 0x13C | 4 | `StaleNetworkDetectIntervalInSeconds` (default 120) |
| 0x140 | 4 | `GetWPAOACSupportLevel() == 2` |

Other globals: `g_hClientHandle` (WLAN handle), `g_bCspEnabled` (station mode allowed, [WNF](#wnf-states)), `g_bAutoConnectEnabled`, `g_IPWaitTimeMax`, `g_CspHostInfo` (0x10014288: the 3 dwords of `CM_CSP_HOST_INFO`), `g_CspNotificationQueue` (0x100142D4), the AP order list `g_APOrderListHead` (0x10014294), `g_hWlanSqmSession`, and the current connection name (65 WCHARs at 0x10014540, written by `CspConnConnect` and read by `DisableStationMode`; IDA types the area as part of `g_hWlanSqmSession`, 0x1001453C).

### Startup

`_DllMainCRTStartup` (0x10012304): CRT, `/GS` cookie, dynamic initializer of `g_cspInterface`. `DllMain` (0x10004B54): `McGenEventRegister` on `DLL_PROCESS_ATTACH`, `McGenEventUnregister` on detach ([ETW](#etw)).  
`CspInterface::CspInterface` (0x100091FC) creates the scan-complete event, reads `StaleNetworkDetectIntervalInSeconds`, queries `iphlpapi!GetWPAOACSupportLevel` and opens `\\.\NDIS` (`InitializeNdis`).

### CmCspInitialize (0x10004B70)

`CM_CSP_HOST_INFO` (in):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Version, ≥ 4 (13007 otherwise) |
| 0x04 | 4 | Notification callback, `void cb(const CM_CSP_NOTIFICATION *n, DWORD cb /* 156 */, void *context)`, required |
| 0x08 | 4 | Context passed back to the callback |

1. Checks the parameters (13006), `*cbCaps` ≥ 0x38 (else 13010 with 56).
2. Creates `g_hQueueDoneEvent`, `CspConnInitialize` (0x100062A0): `IPWaitTimeMax` ([registry](#registry)), the critical sections, `g_hActivityChangeComplete`, the notification queue (`CspConnInitNotifQueue`), the AP order (`CspConnReadAPOrderFromReg`), and the five WNF subscriptions with `CspWnfNotificationCallback` ([WNF](#wnf-states)).
3. `WlanOpenHandle(2, …, &g_hClientHandle)`, `WlanRegisterNotification(source 0x18 = ACM | MSM, CspAcmNotificationCallback)`.
4. `WlanEnumInterfaces`: if the first interface's state (`WlanQueryInterface(wlan_intf_opcode_interface_state)`) isn't `not_ready`, `InterfaceArrival` and, if enabled, a `ScanEvent`. If no NIC reference is held but the NIC should be up, `TryBringUpNic`. Publishes `WNF_WIFI_CSP_POWER_DEEPSLEEP_STATUS` = 3 (reference held) or 2.
5. `WinSqmStartSession(g_WpSqmGlobalSession, 9, 0)`.
6. Saves the host info and fills `CM_CSP_CAPS`:

| Offset | Size | Value/Comment |
|--------|------|---------------|
| 0x00 | 4 | 4 (version ?) |
| 0x04 | 4 | 2: number of connection types |
| 0x08 | 16 | {8568b401-858e-4b7b-b3df-0fd4927f131b} |
| 0x18 | 8 | 0 |
| 0x20 | 16 | {98af6531-6f64-4796-9719-1fd9a850dc1b} |
| 0x30 | 8 | 0 |

Any failure calls `CmCspDeinitialize`. Events `WlanCspStart`, `WlanCspOpenWlanHandle`, `WlanCspRegisterWlan`, `WlanCspInitPowerStates`, `WlanCspStartExit` (result).

### Connection types

| GUID | Use in the code |
|------|-----------------|
| {8568b401-858e-4b7b-b3df-0fd4927f131b} | Configured connection: the type of every updated configuration; deleting one adds its SSID to the ignored networks, adding one removes it; listed first; reported as `CM_CSP_CONNECTION_INFO` type for every connection not of the other type |
| {98af6531-6f64-4796-9719-1fd9a850dc1b} | Automatic connection (networks added by [WiFiConnSvc.dll](./wificonnsvc.md#automatic-connection-autoconnectmanager)): sorted by the priority at `info+0x58`; when its network becomes visible it is counted in `WlanCspNumberOfAutoConnectNetworks` and reported available after the scan pass |

Other GUIDs: `CMCD_WIFI` {3ad5e5a6-6448-4273-a265-a5e79e3852f6} (device type of the connection info), network types `CMCN_WIFI_FSSS` {991241c6-01cc-42cf-8c07-0d97079496ca}, `CMCN_WIFI_DSSS` {f33fafce-77b8-4c1e-ba9a-7338351847c4}, `CMCN_WIFI_802_11_A` {2a1150a4-7dc3-4e91-aa08-c4e271674f7b}, `CMCN_WIFI_802_11_B` {085703fb-a93c-4d78-a364-a1b6e9d68826}, `CMCN_WIFI_802_11_G` {151ee71b-a534-449f-97a0-0d2c5f08bffb}, `CMCN_WIFI_802_11_N` {d4ada027-8907-4b17-9e39-d44bade1fc12}, `CMCN_WIFI_UNKNOWN` {334fe23f-0115-450c-86ba-64f95eb67dd8} (`CspPhyTypeToNetworkType`, from `DOT11_PHY_TYPE` 1, 2, 4, 5, 6, 7, other).

### CspWiFiSpecificInfo

Connection configuration passed to `CmCspAddConnectionConfig` / `CmCspUpdateConnectionConfig` and returned by `CmCspGetConnectionConfig` (`CspWiFiSpecificInfo_v3`; versions 2 and 3, a fixed header followed by the strings).

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Version: 3 (≤ 3 accepted by Add, 2 or 3 by the migration) |
| 0x04 | 0x14 | ? (not read) |
| 0x18 | 4 | Flags (copied to the connection +0x134). 0x1: SSID valid, required when there is no XML profile. 0x2: secure discovery connection (`wlan_connection_mode_discovery_secure` instead of `_unsecure`); with 0x2 or a `WPA_PSK` / `RSNA_PSK` auth (4 / 7), the connection reasons 0x48005, 0x48014, 0x50005 make the connect fail with 1244 (authentication failure ?). 0x4: hidden network (`WlanScan` before the first connection, `WLAN_CONNECTION_HIDDEN_NETWORK`). 0x20: set by `CspConnGetSecuritySettings` when the profile's security settings have no auth / cipher list but another part (+0x19C, 802.1X ?). 0x40: don't mark as ignored on delete. 0x800: match the network by SSID only, ignoring auth and cipher. 0x2000: set by the migration from version 2 |
| 0x1C | 36 | `DOT11_SSID` (length + 32 bytes) |
| 0x40 | 4 | `DOT11_AUTH_ALGORITHM` (replaced by the profile's first auth / cipher pair when there is one) |
| 0x44 | 4 | `DOT11_CIPHER_ALGORITHM` |
| 0x48 | 4 | Update only: non-zero = store the profile without pushing it to the interface (`*applied` = FALSE) |
| 0x4C | 4 | Size in bytes of the XML profile at 0xA0 |
| 0x50 | 4 | Total size in bytes of the strings at 0xA0 (XML profile + second string) |
| 0x54 | 4 | Header size: 0xA0 (version 3); version 2 headers are 0x54 bytes and end here |
| 0x58 | 4 | Priority (sort key of the {98af6531-…} connections) |
| 0x5C | 1 | ? (stored and returned) |
| 0x5D | 30 | ? (stored and returned) |
| 0x80 | 8 | 2 dwords, ? (stored and returned) |
| 0x88 | 8 | 2 dwords, ? (stored and returned, swapped in the connection object) |
| 0x90 | 8 | `FILETIME` (the migration writes the current time: creation time ?) |
| 0x98 | 4 | `float` (0.0 after migration) |
| 0x9C | 4 | `float` (1.0 after migration) |
| 0xA0 | var. | WLAN XML profile (UTF-16, `+0x4C` bytes), then a second UTF-16 string (`+0x50 − +0x4C` bytes), kept as is in the connection (+0x10C) and returned by `CmCspGetConnectionConfig` (content ?) |

The fields 0x58…0x9C and the flags are returned only when the caller has the capability `ID_CAP_WIFI_ADMIN` or `ID_CAP_WIFI_PROFILE_ADMIN` (`VerifyCapability`: `RpcImpersonateClient`, `OpenThreadToken`, [SecRuntime.dll](./secruntime.md)`!CapabilityCheck`). Without it, only the SSID and the auth / cipher are filled in, and the size fields are 0.

### Connection object

`CspConnAdd` (0x100068C4) refuses an existing name (183). It parses and validates the XML profile if there is one (`CspParseAndValidateProfile`, 0x100065C0: `WpParseProfileXml`, profile name 1…255 characters, `AcmValidateProfileStatic`; the errors become 1206). Then it allocates a `_CSP_WIFI_CONNECTION`, copies the header fields, regenerates the XML (`WpGenerateProfileXml`) and reads the security settings (`CspConnGetSecuritySettings`). If the interface is there, it pushes the profile (`CspConnSetInterfaceProfile`). It inserts the connection in the list and reports it unavailable if it isn't in the last scan.

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 8 | `LIST_ENTRY` |
| 0x08 | 130 | Connection name (WCHAR[65]) |
| 0x8C | 16 | Connection type GUID |
| 0x9C | 4 | Reference count |
| 0xA0 | 4 | `resource` of the last `CmCspConnect` |
| 0xA4 | 4 | Interface profile set |
| 0xA8 | 4 | Number of profile updates |
| 0xAC | 4 | Network available (last scan) |
| 0xB0 | 16 | Current network type GUID (`CMCN_WIFI_*`, initially 802.11 B) |
| 0xC0 | 4 | `PM_PROFILE *` (parsed profile; the name is at +0x18) or NULL for a discovery connection |
| 0xC4 | 0x18 | `CRITICAL_SECTION` of the state |
| 0xDC | 4 | State (0 disconnected, 1 disconnecting, 2 connecting, 3 L2 connected, 4 connected) |
| 0xE0 | 4 | L2-connected event |
| 0xE4 | 4 | Disconnected event |
| 0xE8, 0xEC | 4 + 4 | Last connection / disconnection reason (`WLAN_REASON_CODE`, initially 0x10001) |
| 0xF0 | 4 | WEP cipher (1, 5 or 0x101 in the profile's pairs, or the configured cipher): IP failures reported as 1244 instead of 487 |
| 0xF4 | 4 | Dword at +0x18 of the profile's auth / cipher list structure (802.1X ?) |
| 0xF8 | 4 | 1 when no connect is in progress (0 during `CspConnConnect`) |
| 0xFC | 4 | Available-notification pending ({98af6531-…} connections) |
| 0x100 | 4 | Auth algorithm |
| 0x104 | 4 | Cipher algorithm |
| 0x108 | 4 | Profile XML (regenerated by `WpGenerateProfileXml`, or read back with `WlanGetProfile`), given to `WlanSetProfile` |
| 0x10C | 4 | Second string of the configuration |
| 0x110 | 36 | `DOT11_SSID` |
| 0x134 | 4 | Flags (`info+0x18`) |
| 0x138 | 4 | Priority (`info+0x58`) |
| 0x140…0x17C | | `info+0x5C…0x9C` |
| 0x180 | 4 | Cancel state (0, 1 = connect done, 2 = cancel requested) |

### Connect

`CspConnConnect` (0x100077B4) copies the name to the current-connection global, notifies state 101, then calls `CspConnDoConnect` (0x100071B0). That one pushes the profile if needed, then runs `CspConnConnectCore` (0x100073F4):

1. Fails with 5023 and `WlanCspConnFailUnavailable` if the network isn't available.
2. `NotifyUnicastIpAddressChange(AF_UNSPEC, CspConnIpAddressChangeCallback)`; the callback only takes addresses of an `IF_TYPE_IEEE80211` (71) interface. An IPv4 address that isn't 169.254.x.x sets the IP event; IPv6 addresses are only logged, link-local (fe80::/10) or not.
3. State trigger 1 → `CspStateConnecting`: `WlanConnect` with `WLAN_CONNECTION_PARAMETERS` {`wlan_connection_mode_profile` + profile name, or discovery secure / unsecure + SSID, BSS type from the profile or infrastructure, flag hidden network}. Doesn't connect if cancelled (1223).
4. Waits ≤ 180 s for the L2-connected event (timeout → trigger 2), checks the connection reason, notifies state 103, then waits ≤ `IPWaitTimeMax` for the IP event or the disconnected event (1460 → trigger 2, failure 487 or 1244). SQM 1070…1074 count the time to an address (< 5, 10, 15, 20 s, more).
5. For a discovery connection (no profile): `WlanSaveTemporaryProfile` named after the SSID (flags 0x10000), `WlanGetProfile` and parse, so that the connection now has a profile.
6. Trigger 0x80 → connected (`CspStateConnected`: `wlan_intf_opcode_current_connection`, network type change notification, notification type 2); stores `resource` and copies the interface GUID string to the caller.

If the network disappears after a failure, state 1 (unavailable) is reported. SQM 722 / 723 count failed / successful connects.

The state machine (`CspStateTrigger`, 0x10008838, table 0x100013A8 = {state, triggers, new state}, handlers 0x10001474):

| From | Trigger | To |
|------|---------|----|
| disconnected | 0x1 connect | connecting |
| connecting | 0x10 connection complete (success) | L2 connected |
| connecting | 0x100 connection complete (failure), 0x40 disconnected, 0x200 | disconnected |
| connecting, L2 connected, connected | 0x2 disconnect | disconnecting |
| L2 connected | 0x80 IP address | connected |
| L2 connected, connected, disconnecting | 0x40, 0x200 | disconnected |
| connected | 0x20 disconnecting | disconnecting |
| disconnecting | 0x100 | disconnected |

The triggers come from the ACM notifications (`CspAcmNotificationCallback`, 0x10007CCC, `WLAN_NOTIFICATION_SOURCE_ACM` codes 10 connection complete, 11 connection attempt fail, 20 disconnecting, 21 disconnected, matched on the SSID; 13 / 14 interface arrival / removal; 8 scan fail and 26 scan list refresh → `ScanEvent`, code 7 scan complete isn't handled; `WLAN_NOTIFICATION_SOURCE_MSM` code 2 associated → SQM 720). `CspStateDisconnected` deletes the DHCP / router-advertised addresses of the interface (`GetUnicastIpAddressTable`, `DeleteUnicastIpAddressEntry` for prefix origin 3 / 4), deletes `Tcpip\Parameters\Interfaces\{GUID}\DhcpIPAddress`, notifies available (0) or unavailable (1), and calls `DnsFlushResolverCache`.

### Network availability

`CspInterface::ScanEvent` (0x100095C8) refreshes the network list (`WlanGetAvailableNetworkList(flags 2)`, one `WlanCspAvailableNetworkItem` event per entry). Then it checks every connection with `IsNetworkAvailable` (0x10009A34), which looks for a connectable entry with the same SSID (and the same auth / cipher unless flag 0x800). It then calls `WlanGetNetworkBssList`: no BSS gives reason 2. If the stale detection is on and the connection isn't connected, a BSS list whose entries are all older than `StaleNetworkDetectIntervalInSeconds` (`NtQuerySystemTime` − `ullHostTimestamp`) gives reason 3. A network not in the list gives reason 1. A connected network that disappears is disconnected (SQM 3247 / 3248 for reasons 1 / 2).

### Notifications

`CspConnQueueNotification` (0x10008E78) copies a 156-byte `CM_CSP_NOTIFICATION` to a queue served by a `QueueUserWorkItem` worker (`CspConnWrkEventHandler`, 0x10008FB8), which calls the host callback with it.

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | 4 (version ?) |
| 0x04 | 130 | Connection name |
| 0x88 | 4 | Type: 0 connection state, 1 network type change, 2 connected |
| 0x8C | 4 / 16 | Type 0: `CM_CONNECTION_STATE`. Type 1: network type GUID. Type 2: 0 |
| 0x90 | 4 | Type 2: 300 000 (meaning ?) |

`CM_CONNECTION_STATE` values sent: 0 available, 1 unavailable, 101 connect started, 103 L2 connected (waiting for IP), 400 disconnecting.

### Connection info

`CspConnGetConnectionInfo` (0x10007918) fills `CM_CSP_CONNECTION_INFO` (version 4 at offset 0, size ≥ 0x158; the size returned is 0x158).

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | 4 (checked) |
| 0x04 | 256 | Interface GUID string (connected or L2 connected only) |
| 0x104 | 16 | Connection type GUID |
| 0x114 | 16 | `CMCD_WIFI` |
| 0x124 | 16 | Network type (from the current connection's PHY, or the slowest PHY of `WlanGetInterfaceCapability` when not connected) |
| 0x134 | 4 | State: 0 available / 1 unavailable (disconnected), 400 disconnecting, 100 connecting, 103 L2 connected, 200 connected |
| 0x138 | 4 | Bandwidth in kbit/s (11 000, 54 000, 300 000; the connection's rate when connected) |
| 0x13C…0x144 | 12 | 0 |

### Migration

`CmCspConnectionConfigMigrateNeeded` returns `needed` = TRUE for a version 2 structure (new size = strings + 0xA0) and for a version 3 one whose header size isn't 0xA0 (0x54…0xA0). For a version 2 WPA / WPA2 Enterprise configuration (auth 3 or 6, cipher TKIP or CCMP), the new size also accounts for the PEAP fix-up. `CmCspMigrateConnectionConfig` copies the header and the strings into a version-3 layout (header size 0xA0). For a version 2 or 0x58-byte header it sets priority 0, the current `FILETIME`, 0.0 / 1.0 and flag 0x2000, and it clears 0x5C…0x8C. For a version 2 enterprise configuration, `UpdatePeapMsChapXml` (0x10008468) inserts before `</PeapExtensions>` (if there is no `<PeapExtensionsV2` yet): `<PeapExtensionsV2 xmlns="http://www.microsoft.com/provisioning/MsPeapConnectionPropertiesV2"><AllowPromptingWhenServerCANotFound xmlns="http://www.microsoft.com/provisioning/MsPeapConnectionPropertiesV3">true</AllowPromptingWhenServerCANotFound></PeapExtensionsV2>`. `CspConnSetInterfaceProfile` (0x10006690) doesn't re-push an interface profile that has `<PeapExtensions` without `V2` (`SkipSetProfile`).

### NIC power

`UpdateNicRefFromLuid` (0x10009CE4) sends the "NIC active" reference (IOCTL 0x00170088) or dereference (0x0017008C) to `\\.\NDIS` for the interface LUID; the same knob as `IntfNicActiveControlKnob` in [WLANSVC.DLL](./wlansvc.md#devices-and-ioctls). The reference is taken on interface arrival and on `WNF_WIFI_CSP_POWER_DEEPSLEEP_STATUS` = 1, and released on removal and on 0. `TryBringUpNic` (0x10009D94) looks in `GetIfTable2` for a hardware interface with physical medium `NdisPhysicalMediumNative802_11` (9) when the Wi-Fi interface isn't registered yet. `SetPowerWakeCapability` (0x10009FAC, on interface arrival) reads `PowerWakeCapability` ([registry](#registry)), finds the device instance of the adapter (`DevObj*` on `GUID_DEVCLASS_NET` {4d36e972-e325-11ce-bfc1-08002be10318}, `NetCfgInstanceId` = the interface GUID) and writes the value to the WMI block `GUID_POWER_DEVICE_WAKE_ENABLE` {a9546a82-feb0-11d0-bd26-00aa00b7b32a}, instance `<DeviceInstanceId>_0`.

### WNF states

All are subscribed in `CspConnInitialize` with `CspWnfNotificationCallback` (0x10008120) and read as a DWORD.

| Name | Owner, sequence | Data | Action |
|------|-----------------|------|--------|
| 0x0880073AA3BC3075 `WNF_WIFI_CSP_STATE` (`.text:0x10001B50`) | `WIFI`, 6 | 4: 0 enable, 1 disable, 2 disable done | Subscribed: 1 → `g_bCspEnabled` = 0, `DisableStationMode` (disconnects the current connection, reports all unavailable), publishes 2 (`CspConnUpdateState`); 0 → enabled + `ScanEvent`. 0 and 1 are published by [WiFiConnSvc.dll](./wificonnsvc.md#radio-and-power) |
| 0x0880073AA3BC1875 `WNF_WIFI_CSP_POWER_DEEPSLEEP_STATUS` (`.text:0x10001B48`) | `WIFI`, 3 | 4: 0 / 1 requests, 2 / 3 status | Subscribed: 0 → release the NIC reference, 1 → take it (`PowerSleepStatusEvent`), both published by [WiFiConnSvc.dll](./wificonnsvc.md#radio-and-power); published: 2 no reference, 3 reference held (`CmCspInitialize`, `InterfaceArrival`, `PowerSleepStatusEvent`) |
| 0x0880073AA3BC3875 `WNF_WIFI_CONNECTION_ORDER_CHANGE` (`.text:0x10001B58`) | `WIFI`, 7 | not read | Subscribed: re-reads `WiFiConnSvc\ConnOrdering` and reorders the list. Published by [WiFiConnSvc.dll](./wificonnsvc.md#wnf-states) |
| 0x0880073AA3BC5075 `WNF_WIFI_PROFILE_LIST_UPDATED` (`.text:0x10001B40`) | `WIFI`, 10 | 4: 0 / 1 | Subscribed: `g_bAutoConnectEnabled`. Published by [WiFiConnSvc.dll](./wificonnsvc.md#automatic-connection-autoconnectmanager) |
| 0x0880073AA3BC4075 `WNF_WIFI_CONNECTION_ACTIVE` (`.text:0x10001B38`) | `WIFI`, 8 | 4 | Published by `CmCspSetNetworkQuietMode` (0 / 1); subscribed: a value > 1 sets `g_hActivityChangeComplete` (acknowledgement of [WiFiConnSvc.dll](./wificonnsvc.md#radio-and-power): 2 after 0, 3 after 1) |

### ETW

Provider `{6be684e4-194c-43b0-b9b8-8269646de989}` (symbol `MICROSOFT_WINDOWMOBILE_Wlansvc`, handle `Microsoft_WindowsPhone_Connectivity_CspWiFiHandle`), registered in `DllMain`. Each write is guarded by a bit of `Microsoft_WindowsPhone_Connectivity_CspWiFiEnableBits`. All the descriptors have version 0, channel 0, opcode 0, task 0. Keywords (named after the events that use them): 0x1 scan, 0x2 interface / power, 0x4 start / stop, 0x8 notifications, 0x10 connect, 0x20 configuration.

| Event | Level | Keyword | Written by |
|-------|-------|---------|------------|
| 1 `WlanCspStart`, 2 `WlanCspStop` | 0 | 0x4 | `CmCspInitialize`, `CmCspDeinitialize` |
| 4 `AddWiFiConnection`, 5 `UpdateWiFiConnection`, 6 `DeleteWiFiConnection` | 0 | 0x20 | the three configuration exports (name, result) |
| 7 `InterfaceArrival`, 8 `InterfaceRemoval` | 0 | 0x2 | `CspAcmNotificationCallback` |
| 9 / 10 `CMAcquireConnStart` / `Exit`, 17 / 18 `CMDisconnStart` / `Exit`, 19 / 20 `CMCancelConnStart` / `Exit` | 4 | 0x10 | `CmCspConnect`, `CmCspDisconnect`, `CmCspCancelPendingConnect` |
| 11 `WlanCspStateTrans`, 21 `WlanCspResetState` | 4 | 0 | `CspStateTrigger`, `CspConnDoConnect` |
| 12 `WlanCSPAPAvailabilityTrans`, 13 `WlanCSPLogSSID` | 4 | 0 | `CspConnNotifyConnectionStatus`, `CspParseAndValidateProfile` |
| 16 `WlanCSPLogIPFailure`, 25 `WlanCspConnFailUnavailable`, 67 `WlanCspWaitForConnectionTimeout`, 84 `WlanCspWaitForIPError`, 105 `WlanCspDoConnectFailure`, 106 `WlanCspConnectCoreFailure` | 2 | 0x10 | connect path |
| 65 `WlanCspAttemptFailReason`, 66 `WlanCspConnectFailReason` | 2 | 0x10 | `CspConnConnectionEvent` |
| 68 `WlanCspCancelBeforeWlanConnect`, 80 / 81 / 83 IPv4 / IPv6 address, 88 `WlanCspDisconnectingCurConn`, 89 `WlanCspDisconnectTimeout`, 93 `WlanCspReleaseIPAddress`, 127 `WlanCspDisconnectNotAvailable`, 128 `WlanCspGetNetworkBssList` | 4 | 0x10 | connect / disconnect / availability |
| 125 `WlanCspIgnoreDeletedNetworkFailed`, 126 `WlanCspAddIgnoredNetworkFailed` | 2 | 0x10 | `BUL` registry failures |
| 23 `WlanACMScanVisibleNetworkNum`, 40 `ScanCompleteArrival`, 103 `WlanCspNumberOfAutoConnectNetworks` | 4 | 0x1 | `ScanEvent` |
| 26, 27, 117, 118 (interface profile), 32 / 33 (`GetConnectionInfo` / `GetConnectionConfig` return, 33 at level 5), 57…60 (discovery connection), 100 / 101 (AP order), 107…111 (migration), 113, 115, 116 (PEAP update) | 4 (2 for 58, 60) | 0x20 | configuration paths |
| 38 `SetIntfProfileReturn` | 4 | 0 | `CspConnSetInterfaceProfile` |
| 39 `CspNotifToCm`, 64 `WlanCspAcmNotifLog` | 4 | 0x8 | notification worker, ACM callback |
| 86 / 87 `WlanCspDisable` / `EnableSTAEvent`, 94 `WlanCspDisableComplete`, 91 `WlanCspBringUpNic`, 112 `CmCspSetNetworkQuietModeCalled`, 121 / 122 / 124 (interface arrival / removal ignored) | 4 | 0x2 | station mode and NIC power |
| 31 `CmClaimOutOfBand` | 4 | 0x4 | `CmCspClaimConnection` |
| 34 `CspConnInitializeFailure`, 41 `SendNotifFailure`, 90 `WlanCspFailGetIfTable`, 119 / 120 (`OpenSCManager` / `OpenService` failed) | 2 | 0 | failures |
| 75…77 (initialisation steps) | 4 | 0 | `CmCspInitialize` |

The profile code also has WPP traces (`WPP_GLOBAL_Control`, `EtwTraceMessage`). SQM (`WinSqmIncrementDWORD` / `WinSqmSetDWORD` on the session started with `g_WpSqmGlobalSession`, 9): 720, 721, 722, 723, 1056, 1070…1074, 1818, 3247, 3248.

### Registry

| Key | Value | Use |
|-----|-------|-----|
| `HKLM\Software\Microsoft\Wlansvc\Parameters` | `IPWaitTimeMax` (DWORD, ms) | Time allowed to get an IP address after the L2 connection: default 20 000, capped at 300 000 (`CspConnInitialize`) |
| `HKLM\System\CurrentControlSet\Services\WiFiConnSvc\Parameters\Config` | `StaleNetworkDetectIntervalInSeconds` (DWORD) | Age above which a BSS list counts as stale (default 120) |
| same key | `PowerWakeCapability` (DWORD) | Value written to `GUID_POWER_DEVICE_WAKE_ENABLE` of the adapter. The same key holds `EnableStaticIP`, read by [NRSDriver.sys](../drivers/nrsdriver.md) |
| `HKLM\SYSTEM\CurrentControlSet\services\WiFiConnSvc\ConnOrdering` | `1`, `2`, `3`, … (read until one is missing) | Connection order: profile names, the connections with these profile names are moved to the front in that order (`CspConnReadAPOrderFromReg`, `CspConnReorderLocalApList`) |
| `HKLM\System\CurrentControlSet\Services\WiFiConnSvc\Parameters\BUL` | value name = SSID in hex (`WiFiHelper!Dot11SsidToHexString`), DWORD flags; deleted when 0 | Per-network flags; bit 0x2 = ignored network (`SetNetworkFlag`, `GetNetworkFlags`, `SetNetworkFlags`, `RegCreateKeyExW` with `KEY_ALL_ACCESS`) |
| `HKLM\System\CurrentControlSet\Services\Tcpip\Parameters\Interfaces\{interface GUID}` | `DhcpIPAddress` (deleted) | Forgets the DHCP address when the connection goes down |
| Device key of the network adapter (`DevObjOpenDevRegKey`, `DIREG_DRV`) | `NetCfgInstanceId` | Matches the adapter with the interface GUID |

### Devices and IOCTLs

| Device | IOCTL | Code | Sent by | Buffer |
|--------|-------|------|---------|--------|
| `\\.\NDIS` | 0x00170088 | device 0x17, function 0x22, `METHOD_BUFFERED`, `FILE_ANY_ACCESS` | `UpdateNicRefFromLuid` (reference) | Input 0x18 bytes: `NDIS_OBJECT_HEADER` {Type 0x80, Revision 1, Size 0x14} at 0x00, 0 at 0x04, `NET_LUID` at 0x08, DWORD 4 at 0x10 (?), 0 at 0x14; no output |
| `\\.\NDIS` | 0x0017008C | function 0x23 | `UpdateNicRefFromLuid` (dereference) | Same input |
