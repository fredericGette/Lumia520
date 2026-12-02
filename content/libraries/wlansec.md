## WLANSEC.DLL

Wireless LAN security module of the WLAN AutoConfig service: the 802.11 security state machines (WEP, WPA / WPA2 Personal and Enterprise, 802.1X, WPS / WCN, soft AP keys).  
`WLANSEC.DLL` (335 872 bytes, 1 094 functions, with symbols) is the security half of the media-specific module: it decides which authentication / cipher pair to use for a network (`MSMSecPerformCapabilityMatch`), runs the 802.1X supplicant through `OneX.DLL`, the EAPOL-Key 4-way and group-key handshakes (RSN and WPA, RC4 keys for dynamic WEP), the PMK cache and pre-authentication, and pushes the resulting keys and cipher settings down through a table of callbacks given by its caller. It also manages the per-peer PSKs of the soft AP / Wi-Fi Direct group owner, and runs the WCN 802.1X authenticator through a plug-in (`WcnEapAuthProxy.dll`). Keys are kept encrypted in memory with DPAPI (`CryptProtectData`), the hashes and ciphers come from the `PROV_RSA_AES` CryptoAPI provider, and the 802.1X results are written to the security audit log (event 5632).  
Its only client is [WLANMSM.DLL](./wlanmsm.md), which imports 26 of the 30 exports and is itself loaded by [WLANSVC.DLL](./wlansvc.md) (`Dot11MsmInit`). The reason-code strings come from the resources of [WLANSVC.DLL](./wlansvc.md), the ETW events go to the same `Microsoft-Windows-WLAN-AutoConfig` provider as the service's, and the miniport underneath everything is [qcwlan8930.sys](../drivers/qcwlan8930.md).

Location on the phone: `C:\Windows\System32\WLANSEC.DLL` ? (extracted with `WLANAPI.DLL`, `WLANSVC.DLL`, [WLANHLP.DLL](./wlanhlp.md), [WLANMSM.DLL](./wlanmsm.md), `WLANUTIL.DLL`, [wlancsp.dll](./wlancsp.md), [WlanCountrySvc.exe](../applications/wlancountrysvc.md) and `WlanProxyDriver.sys`; see [WLANAPI.DLL](./wlanapi.md), [WLANSVC.DLL](./wlansvc.md), [WLANUTIL.DLL](./wlanutil.md) and [WlanProxyDriver.sys](../drivers/wlanproxydriver.md); `WLANMSM.DLL` isn't analysed).  

### Imports

| DLL | Functions |
|-----|-----------|
| OneX.DLL | `OneXInitialize`, `OneXDeInitialize`, `OneXCreateSupplicantPort`, `OneXDestroySupplicantPort`, `OneXUpdatePortProfile`, `OneXSetAuthParams`, `OneXCopyAuthParams`, `OneXFreeAuthParams`, `OneXCompareAuthParams`, `OneXStartAuthentication`, `OneXStopAuthentication`, `OneXForceAuthenticatedState`, `OneXIndicatePacket`, `OneXQueryState`, `OneXQueryPendingUIRequest`, `OneXUIResponse`, `OneXSetRuntimeState`, `OneXIndicateSessionChange`, `OneXCreateDefaultProfile`, `OneXCreateDiscoveryProfiles`, `OneXReasonCodeToString`, `OneXRestartReasonCodeToString`, `OneXFreeMemory` |
| CRYPTSP.dll (delay-load) | `CryptAcquireContextW`, `CryptReleaseContext`, `CryptGenRandom`, `CryptCreateHash`, `CryptHashData`, `CryptSetHashParam`, `CryptGetHashParam`, `CryptDestroyHash`, `CryptImportKey`, `CryptSetKeyParam`, `CryptEncrypt`, `CryptDecrypt`, `CryptDestroyKey` |
| CRYPT32.dll (delay-load) | `CryptProtectData`, `CryptUnprotectData` |
| AUTHZ.dll (delay-load) | `AuthziInitializeAuditEventType`, `AuthziFreeAuditEventType`, `AuthziInitializeAuditParams`, `AuthziInitializeAuditEvent`, `AuthziLogAuditEvent`, `AuthzFreeAuditEvent` |
| dhcpcsvc.DLL | `DhcpIsEnabled`, `DhcpGetFallbackParams` |
| WS2_32.dll | `htons`, `ntohs` |
| RPCRT4.dll | `UuidCreate`, `UuidToStringW`, `RpcStringFreeW` |
| ntdll.dll | `RtlNtStatusToDosError`, `EtwEventRegister`, `EtwEventUnregister`, `EtwEventEnabled`, `EtwEventWrite`, `EtwEventWriteTransfer`, `EtwEventActivityIdControl`, WPP (`EtwRegisterTraceGuidsW`, `EtwUnregisterTraceGuids`, `EtwGetTraceLoggerHandle`, `EtwGetTraceEnableFlags`, `EtwGetTraceEnableLevel`, `EtwTraceMessage`), `RtlCaptureContext`, `RtlLookupFunctionEntry`, `RtlVirtualUnwind` |
| api-ms-win-core-libraryloader-l1-2-0.dll | `LoadLibraryExW`, `GetProcAddress`, `FreeLibrary`, `GetModuleHandleExW`, `LoadStringW` |
| api-ms-win-core-registry-l1-1-0.dll | `RegOpenKeyExW`, `RegQueryValueExW`, `RegCloseKey` |
| api-ms-win-security-base-l1-2-0.dll, processthreads | `OpenProcessToken`, `GetTokenInformation`, `AdjustTokenPrivileges`, `GetCurrentProcess`, `GetCurrentThreadId`, `TerminateProcess` |
| api-ms-win-core-threadpool-legacy-l1-1-0.dll | `QueueUserWorkItem`, `CreateTimerQueue`, `DeleteTimerQueueEx`, `CreateTimerQueueTimer`, `ChangeTimerQueueTimer`, `DeleteTimerQueueTimer` |
| api-ms-win-core-synch-l1-2-0.dll | `CreateEventW`, `WaitForSingleObject`, `Sleep`, critical sections |
| other api-ms-win-core-* | heap (`HeapAlloc`, `HeapFree`, `GetProcessHeap`, `LocalFree`), `DuplicateHandle`, `CloseHandle`, `GetSystemTimeAsFileTime`, `GetTickCount64`, `ExpandEnvironmentStringsW`, `GetLastError`, `SetLastError`, `TraceMessage` |
| msvcrt.dll | `malloc`, `free`, `memcpy`, `memset`, `memcmp`, `wcslen`, `strlen`, `swprintf_s`, `mbstowcs_s`, `mbtowc`, `towupper`, `rand`, `srand`, `time`, `_initterm`, `_amsg_exit`, `_XcptFilter`, `__C_specific_handler` |

The msvcrt startup functions, the rtlsupport unwinding functions, `SetUnhandledExceptionFilter` / `UnhandledExceptionFilter` / `TerminateProcess` and the delay-load helpers (`ResolveDelayLoadedAPI`, `DelayLoadFailureHook`) are the Visual C++ DLL CRT, delay-load and `/GS` boilerplate. `Etw*TraceGuids` / `EtwTraceMessage` / `TraceMessage` are WPP software tracing.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| `WcnEapAuthProxy.dll`, or the DLL named by the default value of `HKLM\SYSTEM\CurrentControlSet\Services\Wlansvc\Parameters\OneXAuthenticator` | `RegOpenKeyExW` / `RegQueryValueExW` (default value) + `ExpandEnvironmentStringsW`, then `LoadLibraryExW`; `GetProcAddress("WcnEapPluginGetInfo")` (`WcnEapInit`, 0x100171BC) | WCN (Wi-Fi Protected Setup) EAP authenticator plug-in, used when the interface is a soft AP / group owner, see [WCN 802.1X authenticator](#wcn-8021x-authenticator) |
| [WLANSVC.DLL](./wlansvc.md) | `GetModuleHandleExW(0, L"wlansvc.dll")` + `LoadStringW` (`ReasonCodeToString`, 0x10014E58 → `AcmReasonCodeToString`, 0x10011DFC) | Text of the WLAN reason codes for the audit events: a 132-entry table (reason code → string ID) at 0x10006970; the codes 0x50000…0x5FFFF go to `OneXReasonCodeToString` instead (same split as in [WLANAPI.DLL](./wlanapi.md)) |
| [WLANMSM.DLL](./wlanmsm.md) | Function table passed to `MSMSecInitializeAdapter` by `InitDot11MsmSecurity` ([MSM callback table](#msm-callback-table)) | Everything that reaches the adapter (keys, cipher settings, EAPOL frames) and the connection completions / UI requests sent up to the service |
| COM: `g_SecurityClsid` {461CDD3F-D54E-4033-A0AA-6CD24F152AA1}, `g_Dot1xClsid` {687607A0-6BA1-4355-99F4-4E3D749FFB19} | Not instantiated: passed with each UI request (`MSMUIRequest`) | Identify the UI that handles the request (PSK / WEP key dialog, and the 802.1X / EAP dialog); the servers aren't in the extracted files |

### Exports

All the exports return a Win32 error code; most return 21 (`ERROR_NOT_READY`) if `MSMSecInitialize` hasn't been called (`IncThreadCountAndCheckInitializedEx`) and 87 for a NULL parameter. The adapter handle is the adapter object returned by `MSMSecInitializeAdapter`, validated against the active-adapter list (`SecMgrValidateRefAndLockAdapter`). The peer handle is the peer's MAC address. Each operation is checked against the interface security state (`IsValidIntfSecStateForAction`, [interface states](#interface-states-and-actions)) and fails with 5023 (`ERROR_INVALID_STATE`) when not allowed.

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 9 | `MSMSecInitialize` | 0x10009F48 | none; first call initialises the module (reference counted) |
| 3 | `MSMSecDeinitialize` | 0x100464F0 | none; last call frees everything |
| 10 | `MSMSecInitializeAdapter` | 0x1000A4A8 | `HANDLE hMsmAdapter` (the `WLANMSM.DLL` adapter object), adapter parameters ([below](#adapter-parameters)), `HANDLE *phAdapter` (must point to NULL) |
| 4 | `MSMSecDeinitializeAdapter` | 0x100436A4 | `HANDLE hAdapter`: marks the adapter deleted and dereferences it |
| 12 | `MSMSecPerformCapabilityMatch` | 0x10007F14 | `HANDLE hAdapter`, network description (SSID length ≤ 32, BSS type at +0x24 = 1 infrastructure / 2 independent), profile, ?, BSS list (count < 64), `[out]` result: auth / cipher pairs usable for the network |
| 14 | `MSMSecPerformPreAssociateSecurity` | 0x1003F3D0 | `HANDLE hAdapter`, connection ID, network description, BSS entry, profile (stack +0), runtime state (+4), BSS list (+8), notification session (+0xC), connect flags (+0x10), `[out]` (+0x14); see [below](#msmsecperformpreassociatesecurity-0x1003f3d0) |
| 13 | `MSMSecPerformPostAssociateSecurity` | 0x1003EF24 | `HANDLE hAdapter`, ?, `BYTE peerMac[6]`, `ULONG cbAssocParams`, association completion parameters (`ValidateAssociationCompletionParams`) |
| 28 | `MSMSecStopPostAssociateSecurity` | 0x1003E60C | `HANDLE hAdapter`, `BYTE peerMac[6]`, `[out] DWORD *`: destroys the peer's port |
| 29 | `MSMSecStopSecurity` | 0x1003BD98 | `HANDLE hAdapter`: stops security on the interface (`SecMgrStopSecurity`), WCN authenticator off, `PmkCacheInvalidate` |
| 21 | `MSMSecRedoSecurity` | 0x10042D44 | `HANDLE hAdapter`, connection ID, ?, new profile, runtime state: re-authentication with an updated profile when only the key / credentials changed (`MSMSecProfileDifferentHelper`, `CheckProfileValidForReauth`) |
| 20 | `MSMSecRecvPacket` | 0x1003E23C | `HANDLE hAdapter`, `ULONG cbPacket`, `BYTE *packet` (802.3 header): EtherType 0x888E (EAPOL) → the peer's port queue (`SecMgrValidateAndEnqueueEapolPacket`), 0x88C7 (RSN pre-authentication) → `PreAuthIndicatePacket`; others rejected |
| 23 | `MSMSecSendPktCompletion` | 0x10023950 | `void *packet`, …: frees a packet sent through the `SendPacket` callback |
| 19 | `MSMSecRecvIndication` | 0x1004608C | `HANDLE hAdapter`, `ULONG type`, ?, `ULONG cbData`, `BYTE *data`: driver indications, see [Device indications](#device-indications) |
| 11 | `MSMSecIsUIRequestPending` | 0x1003A018 | `HANDLE hAdapter`, ?, UI request, `[out] BOOL *pending`: type 1 / 2 (PSK, key) → `SecMgrIsMSMSecUIRequestPending`, type 4 (802.1X) → `SecMgrIsOneXUIRequestPending` |
| 30 | `MSMSecUIResponse` | 0x1004321C | `HANDLE hAdapter`, ?, UI request, UI response: checked (`MSMSecValidateL2UIRequest`, `MSMSecValidateL2UIResponse`, `ReqMatchesResp`), then `SecMgrHandleMSMSecUIResp` or `SecMgrHandleOneXUIResp` (→ `OneXUIResponse`); the response buffer is zeroed on error |
| 1 | `MSMSecConnectionHealthCheck` | 0x1003DA48 | `HANDLE hAdapter`, `[out] DWORD *health` (2 = healthy), `[out] DWORD *reason`; see [Connection health](#connection-health) |
| 2 | `MSMSecCreateDiscoveryProfiles` | 0x1003DF80 | ?, `HANDLE hAdapter`, network description, ?, BSS list, `[out] profile **` (NULL-terminated array), `[out] DWORD *`: security profiles to try on a network without a profile (`CreateDiscoveryProfiles`, `OneXCreateDiscoveryProfiles`) |
| 26 | `MSMSecSetRuntimeState` | 0x1003D774 | `HANDLE hAdapter`, runtime state (NULL frees it): copied to the interface and to the infrastructure port (`SecMgrSetRTStatePort` → `OneXSetRuntimeState`) |
| 27 | `MSMSecSetWcnOneXEnable` | 0x1003ECB4 | `HANDLE hAdapter`, `BOOL enable`: starts / stops the [WCN 802.1X authenticator](#wcn-8021x-authenticator) |
| 25 | `MSMSecSetAPSecondaryPSK` | 0x1003D504 | `HANDLE hAdapter`, key (`+0` flags: bit 0 ?, bit 1 passphrase; `+4` raw data): secondary PSK of the soft AP (`CopyPSK`) |
| 24 | `MSMSecSetAPPeerKey` | 0x1003D26C | `HANDLE hAdapter`, `BYTE peerMac[6]`, key (same format): per-peer PSK, kept in the peer key list (`InsertIntoPeerKeyList`, interface +0x934) |
| 22 | `MSMSecRemoveAPPeerKey` | 0x1003D040 | `HANDLE hAdapter`, `BYTE peerMac[6]` |
| 16 | `MSMSecQueryAPPeerPSKIndex` | 0x1003CE34 | `HANDLE hAdapter`, `BYTE peerMac[6]`, `[out] DWORD *index`: which PSK the peer used (`SecMgrGetPortSendKeyIndex`); soft AP only |
| 15 | `MSMSecProcessSessionChange` | 0x10009E00 | `DWORD event`, `DWORD sessionId`: `OneXIndicateSessionChange(1, event, sessionId, 0)` |
| 17 | `MSMSecQueryIntfState` | 0x10039E98 | `HANDLE hAdapter`, `[out] state **` (`SecMgrGetIntfState`) |
| 18 | `MSMSecQueryPeerState` | 0x1003DCB4 | `HANDLE hAdapter`, `BYTE peerMac[6]`, `[out] state **` (`SecMgrGetPortState`) |
| 5 | `MSMSecFreeIntfState` | 0x1002A67C | state returned by `MSMSecQueryIntfState` |
| 7 | `MSMSecFreePeerState` | 0x10025B64 | state returned by `MSMSecQueryPeerState` |
| 8 | `MSMSecFreeProfile` | 0x10024570 | profile returned by `MSMSecCreateDiscoveryProfiles` (`FreeMSMSecConfig`) |
| 6 | `MSMSecFreeMemory` | 0x10023A4C | memory returned by the other exports |

`MSMSecFreeIntfState`, `MSMSecFreePeerState`, `MSMSecQueryIntfState` and `MSMSecQueryPeerState` aren't imported by `WLANMSM.DLL`.

Global state `g_MSMSecState` (0x100492C0):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Initialised flag (set by `IncrementMSMSecRefCountEx` once everything is up) |
| 0x08 | ? | Read / write lock of the module (`CreateReadWriteLock`, `DllMain`) |
| 0x44 | 4 | Reference count of `MSMSecInitialize` / `MSMSecDeinitialize` |
| 0x48 | 4 | Number of threads inside the module (`IncThreadCountEx` / `DecThreadCountEx`; `WaitForMSMSecThreads` waits for 0) |
| 0x4C | 4 | Timer queue (`MSMSecInitializeTimers` → `CreateTimerQueue`) |
| 0x50 | 4 | CryptoAPI provider (`InitializeCryptProvider`: `CryptAcquireContextW(NULL, NULL, PROV_RSA_AES, 0)`) |
| 0x54 | 4 | Auditing state (`InitializeAuditing`) |
| 0x58 | 4 | Handle table of the 802.1X ports (`MSMSecInitializeAuthMgrHandleTable` → `HtCreateHandleTable`) |
| 0x60 | 4 | Last adapter ID (incremented atomically for each adapter, stored at adapter +0x8C8) |
| 0x68 | ? | Lock of the adapter lists |
| 0xA4 | 8 | List of the active adapters |
| 0xAC | 8 | List of the deleted adapters, still referenced |

### Startup

`_DllMainCRTStartup` (0x1000C69C): CRT, `/GS` cookie. `DllMain` (0x1001EF74, `DLL_PROCESS_ATTACH`): WPP registration (`WppInitUm`, three control GUIDs, [ETW](#etw)), `McGenEventRegister` (manifest provider), `NetTraceRegisterCorrelationProvider`, clears `g_MSMSecState` and creates its lock (the load fails if that fails). `DLL_PROCESS_DETACH` undoes it.

### MSMSecInitialize (0x10009F48)

Under the module lock, `IncrementMSMSecRefCountEx` (0x10009FC0) does the work on the first call only:

1. `InitializeStateMachines`: the state machine definitions of the security, 802.1X, key, pre-authentication and WPS managers (`SecMgrPortStateMachineInit`, `AuthMgrPortStateMachineInit`, `KeyMgrPortStateMachineInit`, `PreAuthMgrStateMachineInit`, `WpsAuthMgrStateMachineInit`).
2. `MSMSecInitializeGlobals` (0x1000A040): the adapter lists and their lock, `InitializeCryptProvider`, `MSMSecInitializeOneX` (`OneXInitialize(0)`), `MSMSecInitializeTimers`, the 802.1X port handle table, `InitializeAuditing` (`EnableSinglePrivilege`: `AdjustTokenPrivileges` with privilege 21 `SeAuditPrivilege`, then `RegisterAuditProvider`: `AuthziInitializeAuditEventType(0, 2, 5632, 12)`).
3. Sets the initialised flag. On failure everything is undone and the count goes back to 0.

`MSMSecDeinitialize` (0x100464F0) → `DecrementMSMSecRefCountEx` (0x10043784): on the last call, clears the flag, waits for the threads, marks every adapter deleted, frees the globals (`OneXDeInitialize`, timers, provider, audit) and the state machines.

### Adapter parameters

`MSMSecInitializeAdapter` checks the parameters (`IsAdapterInitParamsValid`: table and +0x4C not NULL, `CheckNICCapabilities`, `ValidateMSMTable`), allocates a 2 832-byte (0xB10) adapter object (`SecMgrCreateAdapter` → `SecMgrInitializeAdapter`, 0x1000A8A8) and inserts it in the active list. The structure is built on the stack by `InitDot11MsmSecurity` (`WLANMSM.DLL`, 0x1000A61C), the rest being zero:

| Offset | Size | Copied to (adapter) | Comment |
|--------|------|---------------------|---------|
| 0x00 | 4 | +0x828 (0x68 bytes copied) | Pointer to the [MSM callback table](#msm-callback-table) |
| 0x04 | 6 | +0x890 | MAC address of the adapter (`WLANMSM.DLL` adapter +0x312) |
| 0x0C | 48 | +0x898 (`CopyNICCapabilities`) | [NIC capabilities](#nic-capabilities) |
| 0x3C | 16 | +0x10 | Interface GUID (`WLANMSM.DLL` adapter +0x9C; logged as GUID by event 21001) |
| 0x4C | 4 | +0x824 | Maximum payload: `NdisQueryMaxPayloadSizeByGuid`, capped to 1 514, minus 18; must not be 0. `CheckMaxPayload` / `SufficientPayloadForAuthCipher` check that each auth / cipher pair fits |
| 0x50 | 0x802 | +0x20 | Adapter description (`StringCchCopyW`, 0x401 characters, from `WLANMSM.DLL` adapter +0x10A; logged as a string by event 21001) |

#### NIC capabilities

| Offset (in block) | Offset (params) | Size | Copied to (adapter) | Comment |
|-------------------|-----------------|------|---------------------|---------|
| 0x00 | 0x0C | 8 | +0x898 | Auth / cipher pair list (count ?, pointer): `WLANMSM.DLL` adapter +0x54C |
| 0x08 | 0x14 | 8 | +0x8A0 | Second list: the same list (+0x54C) again (unicast and multicast pairs ?) |
| 0x10 | 0x1C | 8 | +0x8A8 | Third list, only with flag bit 3: `WLANMSM.DLL` adapter +0x574 |
| 0x18 | 0x24 | 8 | +0x8B0 | Fourth list, only with flag bit 3: adapter +0x578 |
| 0x28 | 0x34 | 4 | +0x8C0 | Maximum number of PMKIDs given to the driver (`PmkCacheInitialize` → PMK cache +0xA0, caps `GeneratePMKIdResponse`); value at +0x24 of the 44-byte answer of IOCTL 0x0012C328 (`FILE_DEVICE_NETWORK`, function 0xCA, `METHOD_BUFFERED`, `FILE_READ_ACCESS | FILE_WRITE_ACCESS`; `GetDot11TableSize` → `KGetDot11TableSize`, sent to the adapter handle) |
| 0x2C | 0x38 | 4 | +0x8C4 | Flags: bit 0 always set (callback 22 `SetPMK` required); bit 1 = bit 0 of `WLANMSM.DLL` adapter +0x98 (callback 23 `SafeModeEnabled` required); bit 2 = bit 1 of adapter +0x98 (when set, `SecMgrPlumbConfig` doesn't call `SafeModeEnabled`); bit 3 = adapter +0x550 & 0x28 (the AP lists are present; 0x28 = extensible AP / Wi-Fi Direct group owner operation modes ?); bit 4 = bit 0 of adapter +0x724. Bits 0…2 are logged by event 21001 |

The constructor then creates the adapter lock (+0x8CC), takes a new adapter ID (+0x8C8), initialises the PMK cache (+0xA28), the pre-authentication manager (+0x9EC) and the group-key timer (+0xAE0), and stores the timer queue (+0x918). Other adapter fields used by the exports: +0x0C MSM adapter handle (first parameter), +0x90C connection ID, +0x914 connect flags, +0x91C number of ports, +0x920 port list, +0x934 peer key list (soft AP), +0x940 interface security state, +0x970 WCN authenticator enabled, +0x974 and +0x978 profile copies (`MSMSecRedoSecurity`, `UpdateIntfProfileKey`).

### MSM callback table

26 function pointers (0x68 bytes) filled by `InitDot11MsmSecurity` (`WLANMSM.DLL`, 0x1000A61C). `ValidateMSMTable` (0x1000B308) requires entries 0…21, and 22 / 23 when bits 0 / 1 of the capability flags are set. The adapter keeps a copy at +0x828; each port (peer) keeps one at +0x14. Wrappers named `MSM*` in this DLL log the call (and the key material, scrubbed afterwards) and call the entry.

| Index | Offset | `WLANMSM.DLL` function | Wrapper / user in WLANSEC | Use |
|-------|--------|------------------------|---------------------------|-----|
| 0 | 0x00 | `FreeWLMemory` | `MSMGetConnectionProfile` / `MSMGetUserProfile` / `MSMGetGlobalParams` (free argument) | Frees the memory returned by entries 2, 4 and 21 |
| 1 | 0x04 | `Dot11MsmSecSetUserProfile` | `MSMSetUserProfile` | Stores the 802.1X user data (credentials) |
| 2 | 0x08 | `Dot11MsmSecGetUserProfile` | `MSMGetUserProfile` | Reads the 802.1X user data |
| 3 | 0x0C | `Dot11MsmSecSetConnectionProfile` | `MSMSetConnectionProfile` | Stores the updated connection profile (`UpdateIntfProfileKey`, `AuthMgrOneXSetConnectionProfile`) |
| 4 | 0x10 | `Dot11MsmSecGetConnectionProfile` | `MSMGetConnectionProfile` | Reads the connection profile |
| 5 | 0x14 | `Dot11MsmSecUIRequest` | `MSMPostUIRequest` (`SecMgrUIRequest`) | Sends a UI request (PSK / key / 802.1X) up to the service |
| 6 | 0x18 | `Dot11MsmSecPreConnectCompletion` | `MSMConnectCompletion` (`ConnectCompletionWorker`) | Completes the pre-association step (event 21024); WLANMSM posts a connection event 10 (success) or 12 (failure) to its state machine |
| 7 | 0x1C | `Dot11MsmSecIndicateSecurityResult` | `MSMIndicateSecurityResult` (`IndicateSecurityResultWorker`) | Security success / failure of a peer (`SecMgrSuccessEntryAction`, `SecMgrFailureEntryAction`; event 21025) |
| 8 | 0x20 | `Dot11MsmSecSendNotification` | `MSMSendNotification` (`NotifWorker`, `AuthMgrOneXNotify`) | Notifications to the service (802.1X state) |
| 9 | 0x24 | `Dot11MsmSecSendPacket` | `MSMSendPacket` | Sends an EAPOL / pre-authentication frame (event 21026); returns 997 (pending) until `MSMSecSendPktCompletion` (called by `SendCallback` in WLANMSM) |
| 10 | 0x28 | `Dot11MsmSecSetEthertypeHandling` | `MSMExemptAndRegisterEtherTypes` | Privacy exemptions and EtherType registration (0x888E, 0x88C7) |
| 11 | 0x2C | `Dot11MsmSecSetAuthAlgorithm` | `MSMSetAuthAlgorithm` | Authentication algorithm (`SecMgrPlumbConfig`) |
| 12 | 0x30 | `Dot11MsmSecSetUnicastCipherAlgo` | `MSMSetUnicastCipherAlgorithm` | Unicast cipher |
| 13 | 0x34 | `Dot11MsmSecSetMulticastCipherAlgo` | `MSMSetMulticastCipherAlgorithm` | Multicast cipher (`ProfileRequiresMcastCipher`) |
| 14 | 0x38 | `Dot11MsmSecSetDefaultKey` | `MSMSetDefaultKey` | Group / WEP default key (event 21022) |
| 15 | 0x3C | `Dot11MsmSecSetKeyMappingKey` | `MSMSetKeyMappingKey` (`InstallPairwiseKey`) | Pairwise key (event 21023) |
| 16 | 0x40 | `Dot11MsmSecSetPrivacyInvoked` | none: `MSMSetPrivacyInvoked` (0x1001B460) only traces and returns 0 | Privacy invoked (WLANMSM: `SetDot11PrivacyInvoked`); never called by this build |
| 17 | 0x44 | `Dot11MsmSecSetExcludeUnencrypted` | `MSMSetExcludeUnencrypted` (`MSMSetEncryption`) | Drop unencrypted frames |
| 18 | 0x48 | `Dot11MsmSecSetPmkId` | `MSMSetPmkID` (`UpdatePMKIDInDriver`) | PMKID list for the association request |
| 19 | 0x4C | `Dot11MsmSecSetDefaultKeyId` | `MSMSetDefaultKeyID` | Default key index (event 21066) |
| 20 | 0x50 | `Dot11MsmSecQueryDecryptionStatistics` | `MSMQueryDecryptionStatistics` (`SecMgrQueryPacketCounters`) | Decryption counters ([Connection health](#connection-health)) |
| 21 | 0x54 | `Dot11MsmSecGetGlobalParams` | `MSMGetGlobalParams` (`AuthMgrOneXQueryParams`) | Global 802.1X parameters |
| 22 | 0x58 | `Dot11MsmSecSetPMK` | `MSMSetPMK` (`PlumbRsnaPsk`, `KeyMgrPlumbPMK`, `PlumbPMKFromPMKCacheEntry`) | PMK to the driver, for an offloaded 4-way handshake |
| 23 | 0x5C | `Dot11MsmSecSafeModeEnabled` | `MSMSetSafeModeEnabled` | "Safe mode" enabled for the connection (FIPS ?) |
| 24 | 0x60 | `Dot11MsmSecGetLinkQuality` | `MSMGetLinkQuality` (`SecMgrGetLinkQuality`) | Link quality ([Connection health](#connection-health)) |
| 25 | 0x64 | `*g_pDot11WlanNicActiveFn` (the `Dot11WlanNicActive` function of [WLANSVC.DLL](./wlansvc.md#dependencies), NULL unless given by the service) | `SecMgrSuccessEntryAction` | "NIC active" request after a successful key exchange, called with (interface GUID, 0, 1000) when the port flag +0x5E8 is set, then the flag is cleared; keeps the adapter active on Always-On-Always-Connected devices ? |

### MSMSecPerformPreAssociateSecurity (0x1003F3D0)

1. Checks the network description (`IsNwDescValid`), the profile and the BSS list (`IsBSSListValid`), duplicates the runtime state, checks the connect flags (`MSMSecCheckConnectFlags`), copies the profile (`CopyMSMSecConfig`), removes the keys it can't decrypt (`StripUndecryptableKeys`) and validates it (`CheckProfileValidForConnect`).
2. Locks the adapter, logs the SSID and profile (event 21064), checks the interface state (action 1), runs `PerformCapabilityMatchInternal` against the BSS entry and list.
3. Initialises the PMK cache and pre-authentication for the profile (`PmkCacheInitializeProfile`, `PreAuthInitializeProfile`), sets the PMK cache TTL (adapter +0xAFC: profile +0x50 × 1000 ms, or infinite), stores the connection ID (+0x90C), notification session, connect flags and runtime state, moves the interface to `PROCESSING_PREASSOCIATE`.
4. Queues the rest to a worker (`AllocateAndInitializeAPIContextPreAssociateSecurity`, `QueueIntfWorkerThread` → `SecMgrIntfWorker` → `SecMgrPreAssociateCompletion` → `SecMgrPreAssociateCompletionLocked`, 0x10039C0C): plumbing of the cipher and keys (`SecMgrPlumbConfig`: auth algorithm, unicast / multicast ciphers, exclude unencrypted, safe mode, WEP keys, EtherTypes), or a UI request (`SecMgrUIRequest` → callback 5) when the key has to be asked, the work then resuming in `SecMgrHandleMSMSecUIResp` with the answer; the completion goes back through callback 6.

`MSMSecPerformPostAssociateSecurity` (0x1003EF24) is called once associated: it finds or creates the port of the peer (`SecMgrCreatePort`, at most 128 ports), moves the interface to `PROCESSING_POSTASSOCIATE` and starts the port state machine (802.1X through `OneXCreateSupplicantPort` / `OneXStartAuthentication`, then the key manager), event 21030.

### Port state machines

Each port (peer) runs four state machines on its own queues (`Port Public Queue`, `Port Private Queue`; `QueuePortEvent`, `ProcessPublicPortEvent`); the event names are the `MSMSEC_PORT_PUBLIC_EVENT_*` and `MSMSEC_PORT_PRIVATE_EVENT_*` strings. State changes are logged by events 21057, 21010, 21015 / 21019 and 21042.

| Manager | States | Role |
|---------|--------|------|
| Security (`SecMgr`) | `Inactive`, `Active`, `StartAuth`, `WaitForAuthSuccess`, `ReviveCache`, `KeyActivate`, `WaitForKeyStart`, `WaitForKeySuccess`, `Success`, `Failure`, `KeyDeactivate`, `ForceAuthenticated`, `RoamAuthenticate` | Sequences authentication and key exchange, PMK cache fast roaming (`SecMgrCanDoFastRoam`), reports the result (callback 7) |
| 802.1X (`AuthMgr`) | `Disabled`, `FakeAuth`, `Enabled`, `StartAuth`, `Authenticating`, `AuthenticationSuccess`, `ForceAuthenticated`, `Authenticated`, `Deactivate`, `AuthFailed` | Drives the `OneX.DLL` supplicant port; the `AuthMgrOneX*` functions are the callbacks given to OneX (send packet, UI request, notifications, user / connection profile, result); results audited ([Audit](#audit)) and logged (events 12011…12014) |
| Key (`KeyMgr`) | `Inactive`, `PHS1`, `PHS2`, `Success`, `GHS`, `Failure` (supplicant); authenticator side `MSMSEC_PORT_KEY_AUTH_INACTIVE`, `PHS1`, `PHS2`, `GHS`, `SUCCESS`, `FAILURE` | EAPOL-Key: RSN 4-way handshake (messages M1…M4, events 21049…21052), group handshake (G1 / G2, 21053 / 21054), WPA (21059…21061), dynamic WEP RC4 keys (21046, 21047, 21065); as authenticator (soft AP) it sends M1, M3, G1 (21016…21018); offloaded handshakes (`KeyMgrOffloadedHandshakeSuccess`, event 21020) |
| Pre-authentication (`PreAuthMgr`) | `Disabled`, `InitializeProfile`, `Enabled`, `Activated`, `PreAuthStarted`, `PreAuthInProgress`, `ProcessOneXResult`, `ProcessTimeout` | RSN pre-authentication with the PMKID candidates (EtherType 0x88C7), separate OneX ports (`PreAuthMgrCreateOneXPort`) |
| WPS (`WpsAuthMgr`) | `Disabled`, `FakeAuth`, `Enabled`, `Authenticating`, `Failed` | WPS / WCN EAP exchange on a port ([WCN 802.1X authenticator](#wcn-8021x-authenticator)) |

Key derivations are done here: `ConvertPassword2Key` / `F` (PBKDF2-SHA1 passphrase → PSK), `SSN_PRF`, `GenerateRSNPTK`, `GenerateRSNGTK`, `GeneratePMKID`, `GenerateOpportunisticPMKID`, `VerifyMIC` (`WL_HMAC_SHA1`, `ElGetHMACMD5Digest`), `AES_WRAP` / `AES_UNWRAP` (key data), `rc4`. The keys held in the objects are encrypted with `CryptProtectData(…, CRYPTPROTECT_UI_FORBIDDEN)` (`EncryptKeyMaterial`, 0x10021C34) and decrypted only when used (`DecryptKeyMaterial`, 0x10021D1C), then scrubbed (`ScrubKeyMaterial`).

### Interface states and actions

Interface security state (adapter +0x940, `IntfSecStateStr`): 1 `INITIALIZED`, 2 `PROCESSING_PREASSOCIATE`, 3 `PREASSOCIATE_DONE`, 4 `STOPPING_SECURITY`, 5 `PROCESSING_POSTASSOCIATE`, 6 `PROCESSING_STOP_POSTASSOCIATE`, 7 `WAIT_FOR_UI_RESPONSE`. Changes are logged by event 21002.

Actions checked by `IsValidIntfSecStateForAction` (`IntfActionStr`, 0x10013324): 1 PreAssociate Security, 2 PreAssociate Completion, 3 Stop Security, 4 PostAssociate Security, 5 Stop PostAssociate Security, 6 Receive packet, 7 OneX Callback, 8 Security UI Response / Check pending, 9 OneX UI Response / Check pending, 10 Device Indication, 11 Redo Security, 12 Connection health check, 13 Post connect key update, 14 Set runtime state, 15 Set WCN OneX enable, 16 Set AP secondary key, 17 Set AP peer key, 18 Get AP client key index.

### Device indications

`MSMSecRecvIndication` checks the data (`ValidateSecurityIndication`) and gives it to the key manager of the peer (`KeyMgrRecvIndication`):

| Type | Name (`DeviceIndicationStr`) | Data | Handling |
|------|------------------------------|------|----------|
| 5 | MIC failure | Peer MAC at +12 (`ValidateMICFailureIndication`) | `KeyMgrRecvMICFailureIndication` (TKIP countermeasures ?) |
| 6 | PMKID candidate list | `ValidatePMKIDIndication` | `PmkCacheRecvPmkIdIndication` (PMK cache / pre-authentication candidates) |
| 10 | Key handshake start | Peer MAC | `KeyMgrRecv4WayStart` (offloaded handshake) |
| 11 | Key handshake completed | Peer MAC | `KeyMgrRecv4WayCompletion` |
| 12 | PSK mismatch | Peer MAC (`ValidatePSKMismatchIndication`) | `KeyMgrRecvPSKMismatch` |

### Connection health

`SecMgrConnectionHealthCheck` (0x10029CC4), for profiles that need it (`ProfileRequiresHealthCheck`): compares the decryption counters (callback 20, saved at adapter +0x988) with the previous call; if frames are failing to decrypt it checks the link quality (callback 24) and whether receive traffic is expected (`SecMgrIsRxExpectedOnAdapter`: `DhcpIsEnabled` on the interface GUID and `DhcpGetFallbackParams`, i.e. no traffic expected on a fallback / static configuration ?), and `SecMgrIsNetworkQualityGood`. Returns healthy (2) or unhealthy with a reason (event 21037, "Connection health check"). A suspected wrong PSK (`SecMgrPSKMismatchSuspected`) is reported the same way.

### WCN 802.1X authenticator

`MSMSecSetWcnOneXEnable(TRUE)` → `WpsAuthMgrInitializeWcnOneX` → `WcnOneXInitialize` → `WcnEapInit` (0x100171BC):

1. `RegOpenKeyExW(HKLM, L"SYSTEM\CurrentControlSet\Services\Wlansvc\Parameters\OneXAuthenticator", 0, KEY_QUERY_VALUE)`, `RegQueryValueExW(NULL)` (default value), `ExpandEnvironmentStringsW`; without the value, `LoadLibraryExW(L"WcnEapAuthProxy.dll")`, otherwise the expanded path.
2. `GetProcAddress("WcnEapPluginGetInfo")`, called with (1, `&g_WcnOneXInfo.pPlugin` (0x1004F80C)); then the first function of the returned table is called with the 2 callbacks of this DLL at 0x1004F810: `WcnOneXSendEapPacket` and `WcnOneXStopEapSession`.

`WcnOneXInitializeGlobals` (0x1001F024) receives 3 values from the WPS manager (two functions and a context, at 0x1004F800…0x1004F808). The authenticator ports (`WcnOneXCreateAuthenticatorPort`) send EAP-Request/Identity and run the EAP-WSC session with the plug-in (`WcnOneXProcessPacket`, `WcnOneXStartAuthentication`, `WcnOneXStopAuthentication`). The plug-in isn't in the extracted files.

### Audit

`AuditLogRecordOneXResult` (0x1002046C) writes the 802.1X result to the Security log: `AuthziInitializeAuditParams` with 12 parameters (SSID, peer and local MAC addresses, reason text from `ReasonCodeToString`, …), `AuthziInitializeAuditEvent`, `AuthziLogAuditEvent`. The event type registered at start is 5632 (category 2), the Windows "A request was made to authenticate to a wireless network" audit event.

### ETW

Manifest provider `Microsoft-Windows-WLAN-AutoConfig` `WLANSVC_EVT_GUID` {9580D7DD-0379-4658-9870-D5BE7D52D6DE} (the provider of [WLANSVC.DLL](./wlansvc.md#etw)), registered in `DllMain` (`McGenEventRegister`), plus the correlation provider `Microsoft_Windows_Networking_CorrelationId` {83ED54F0-4D48-4E45-B16E-726FFD1FA4AF} (`NetTraceRegisterCorrelationProvider`; activity correlation with `GUID_SECMGR` {DB1D3BBE-3EC8-4477-B222-77D8A1C9A812}, `SecMgrCorrelateToSession`). The events are written only if their keyword is enabled (`dword_1004942C`: 0x100 general, 0x800 packets).

Channel 17 (debug ?), task 0, opcode 0:

| Event | Descriptor | Level | Keyword | Written by |
|-------|------------|-------|---------|------------|
| 21001 | `MsmSecSecMgrNewAdapter` | info | 0x2000002000000040 | `MSMSecLogAdapterInfo` (adapter ID, interface GUID, MAC, description, NIC flags) |
| 21002 | `MsmSecSecMgrIntfStateChange` | info | 0x2000002000000040 | `SecMgrIntfStateTransition` |
| 21003 | `MsmSecSecMgrStopSecurity` | info | 0x2000002000000040 | `SecMgrStopSecurity` |
| 21004 | `MsmSecSecMgrInvalidUIResponse` | error | 0x2000002000000040 | `SecMgrHandleMSMSecUIResp` |
| 21005 | `MsmSecSecMgrAlreadyHaveKey` | error | 0x2000002000000040 | `SecMgrHandleMSMSecUIResp` |
| 21006 | `MsmSecSecMgrReceivedUIResponse` | info | 0x2000002000000040 | `SecMgrHandleMSMSecUIResp` |
| 21007 | `MsmSecAuthTimeout` | info | 0x2000002000000040 | `AuthMgrCheckTimeout` |
| 21009 | `MsmSecFastRoamVeto` | warning | 0x2000002000000040 | `AuthMgrForceAuthenticatedEntryAction` |
| 21010 | `MsmSecAuthMgrStateChange` | info | 0x2000002000000040 | `AuthMgrPortStateTransition` |
| 21011 | `MsmSecSendUIResponse` | info | 0x2000002000000040 | `AuthMgrHandleUIResponse` |
| 21015 | `MsmSecKeyMgrStateChange` | info | 0x2000002000000040 | `SetKeyMgrKeyExStatus` |
| 21016, 21017, 21018 | `MsmSecAuthSendM1`, `…M3`, `…G1` | info | 0x2000042000000040 | Key manager (authenticator) |
| 21019 | `MsmSecKeyMgrAuthStateChange` | info | 0x2000002000000040 | `KeyMgrAuthStateMachineProcessPrivateEvent` |
| 21020 | `MsmSecConnectionSecuredOffloaded` | info | 0x2000002000000040 | `KeyMgrStateMachineProcessPrivateEvent` |
| 21021 | `MsmSecKeyExchangeStatusChange` | info | 0x2000002000000040 | `KeyMgrNotifyKeyExchangeStatus` |
| 21022, 21023 | `MsmSecDefaultKeySet`, `MsmSecPairwiseKeySet` | info | 0x200000A000000040 | `LogDefaultKey`, `LogPairwiseKey` |
| 21024 | `MsmSecConnectCompletion` | info | 0x2000002000000040 | `ConnectCompletionWorker` |
| 21025 | `MsmSecIndicateSecurityResult` | info | 0x2000002000000040 | `IndicateSecurityResultWorker` |
| 21026, 21032 | `MsmSecTxPacket`, `MsmSecRxPacket` | info | 0x2000042000000040 | `MSMSendPacket`, `MSMSecRecvPacket` (keyword 0x800) |
| 21027 | `MsmSecSendUIRequest` | info | 0x2000002000000040 | `MSMUIRequest` |
| 21028, 21029 | `MsmSecConnectNotification`, `MsmSecDisconnectNotification` | info | 0x2000002000000040 | `MSMSecPerformPreAssociateSecurity`, `MSMSecStopSecurity` |
| 21030, 21031 | `MsmSecPortUp`, `MsmSecPortDown` | info | 0x2000002000000040 | `MSMSecPerformPostAssociateSecurity`, `MSMSecStopPostAssociateSecurity` |
| 21033 | `MsmSecUIResponse` | info | 0x2000002000000040 | `MSMSecUIResponse` |
| 21034 | `MsmSecCreateDiscoveryProfiles` | info | 0x2000002000000040 | `MSMSecCreateDiscoveryProfiles` |
| 21035 | `MsmSecTxComplete` | info | 0x2000002000000040 | `MSMSecSendPktCompletion` |
| 21036 | `MsmSecRedoSecurity` | info | 0x2000002000000040 | `MSMSecRedoSecurity` |
| 21037 | `MsmSecConnectionHealth` | info | 0x2000002000000040 | `MSMSecConnectionHealthCheck` |
| 21038 | `MsmSecTransitionNetworkSuspected` | info | 0x200000A000000040 | `GetNetworkCapabilitiesFromBSSDescription` |
| 21039 | `MsmSecUIResponseValid` | info | 0x200000A000000040 | `MSMSecValidateL2UIResponse` |
| 21040 | `MsmSecSendPacketFailed` | error | 0x2000002000000040 | `AuthMgrOneXSendPacket` |
| 21041 | `MsmSecPMKCacheInvalid` | error | 0x200000A000000040 | `PmkCacheCheckFastRoam` |
| 21042 | `MsmSecPreAuthMgrStateChange` | info | 0x2000002000000040 | `PreAuthMgrStateTransition` |
| 21043, 21044, 21045 | `MsmSecPreAuthSuccess`, `MsmSecPreAuthOneXFailure`, `MsmSecPreAuthOneXSuccess` | info / error | 0x2000002000000040 | Pre-authentication |
| 21046, 21047, 21065 | `MsmSecEAPOLKeyContainsUnicastKey`, `MsmSecConnectionSecuredRC4`, `MsmSecEAPOLKeyContainsMulticastKey` | info | 0x2000002000000040 / 0x200000A000000040 | `KeyMgrKeyRecvRC4` |
| 21048 | `MsmSecConnectionSecuredRSN` | info | 0x2000002000000040 | `KeyMgrProcessRSNMessage3` |
| 21049…21054 | `MsmSecRSNMessageM1`…`M4`, `G1`, `G2` | info | 0x2000042000000040 | `KeyMgrKeyRecvRSN` |
| 21055 | `MsmSecFastRoamEnabled` | info | 0x2000002000000040 | `SecMgrCanDoFastRoam` |
| 21056 | `MsmSecUnknownFailureTransition` | error | 0x2000002000000040 | `SecMgrFailureEntryAction` |
| 21057 | `MsmSecSecMgrStateChange` | info | 0x2000002000000040 | `SecMgrPortStateTransition` |
| 21058 | `MsmSecConnectionSecuredWPA` | info | 0x2000002000000040 | `KeyMgrProcessWPAGroupMessage` |
| 21059, 21060, 21061 | `MsmSecWPAMessageM1`, `…M3`, `…G1` | info | 0x2000042000000040 | `KeyMgrKeyRecvSSN` |
| 21062 | `MsmSecEAPOLPacketCacheOverflow` | error | 0x2000002000000040 | `KeyCacheAddItem` |
| 21063 | `MsmSecPMKCacheOverflow` | error | 0x2000002000000040 | `PmkCacheAddEntryInt` |
| 21064 | `MsmSecProfile` | info | 0x2000002000000040 | `MSMSecLogProfile` |
| 21066 | `MsmSecDefaultKeyId` | info | 0x200000A000000040 | `MSMSetDefaultKeyID` |

Channel 16 (operational), the 802.1X events of the WLAN AutoConfig log:

| Event | Descriptor | Level | Keyword | Written by |
|-------|------------|-------|---------|------------|
| 12011 | `WlansecOneXStartEvtDesc` | info | 0x8000000000000600 | `MSMSecLogOneXStart` |
| 12012 | `WlansecOneXSuccessEvtDesc` | info | 0x8000000000000600 | `MSMSecLogOneXSuccess` |
| 12013 | `WlansecOneXFailureEvtDesc` | error | 0x8000000000000600 | `MSMSecLogOneXFailure` |
| 12014 | `WlansecOneXRestartEvtDesc` | info | 0x8000000000000600 | `MSMSecLogOneXRestart` |

WPP software tracing (`WppInitUm`), control GUIDs:

| Control GUID | Name |
|--------------|------|
| {253F4CD1-9475-4642-88E0-6790D7A86CDE} | `Utilsib` |
| {20644520-D1C2-4024-B6F6-311F99AA51ED} | `MSMSec` |
| {ED092A80-0125-4403-92AC-4C06632420F8} | `WlanUtil` |

### Registry

| Key | Values | Use |
|-----|--------|-----|
| `HKLM\SYSTEM\CurrentControlSet\Services\Wlansvc\Parameters\OneXAuthenticator` | (default): path of the WCN EAP plug-in (`REG_EXPAND_SZ` ?) | [WCN 802.1X authenticator](#wcn-8021x-authenticator); `WcnEapAuthProxy.dll` if absent |
