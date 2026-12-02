## WLANSVC.DLL

WLAN AutoConfig service (`wlansvc`): the service behind the Native Wi-Fi API, which manages the Wi-Fi interfaces, scans, profiles, connections, the hosted network / mobile hotspot (SoftAP) and Wi-Fi Direct.  
`WLANSVC.DLL` is a svchost service DLL (1 220 608 bytes, 3 288 functions, with symbols). `WlanSvcMain` initialises about 30 managers (handle table, profile store, timers, interfaces, hosted network, virtual interfaces, Wi-Fi Direct, ICS DHCP, notifications, …) and then serves the three local RPC interfaces: `winwlan` and `winwlan_lowpriv`, the server side of [WLANAPI.DLL](./wlanapi.md#rpc), and the Wireless Diagnostics interface. The 802.11 state machines are in [WLANMSM.DLL](./wlanmsm.md) (association; `Dot11MsmInit`, function table exchange) and [WLANSEC.DLL](./wlansec.md) (security, loaded by `WLANMSM.DLL`), the 802.1X ones in `OneX.DLL`; the service talks to the NDIS stack directly only for the interface list, statistics and the "NIC active" control, and to the virtual Wi-Fi filter driver (`\\.\vwififlt`) for SoftAP, Wi-Fi Direct and virtual stations. Profiles are XML files under `%ProgramData%\Microsoft\Wlansvc\Profiles`, parsed with MSXML 6. It publishes the WNF states that carry the 802.1X / EAP UI requests to the clients ([WNF states](#wnf-states)), and registers itself with the NLA service (`nlaplg` RPC client) for network cost and logon notifications.  
Its clients are [WLANAPI.DLL](./wlanapi.md) and, through it, [BTHSERV.DLL](./bthserv.md#wi-fi-coexistence), which watches the `wlansvc` service state. The Wi-Fi miniport below is [qcwlan8930.sys](../drivers/qcwlan8930.md).

Location on the phone: `C:\Windows\System32\WLANSVC.DLL` ? (extracted with `WLANAPI.DLL`, `WLANHLP.DLL`, `WLANMSM.DLL`, `WLANSEC.DLL`, `WLANUTIL.DLL`, [wlancsp.dll](./wlancsp.md), [WlanCountrySvc.exe](../applications/wlancountrysvc.md) and `WlanProxyDriver.sys`; only [WLANAPI.DLL](./wlanapi.md), [WLANHLP.DLL](./wlanhlp.md), [WLANMSM.DLL](./wlanmsm.md), [WLANSEC.DLL](./wlansec.md), [WLANUTIL.DLL](./wlanutil.md), [wlancsp.dll](./wlancsp.md) and [WlanProxyDriver.sys](../drivers/wlanproxydriver.md) are analysed).  
Service name: `wlansvc` (`RegisterServiceCtrlHandlerExW(L"wlansvc", NhScmNotificationHandler)`), hosted by svchost (`SvchostPushServiceGlobals`).  

### Imports

| DLL | Functions |
|-----|-----------|
| RPCRT4.dll | Server: `RpcServerUseProtseqW`, `RpcServerInqBindings`, `RpcServerInqDefaultPrincNameW`, `RpcServerRegisterAuthInfoW`, `RpcServerRegisterIfEx`, `RpcServerRegisterIf3`, `RpcEpRegisterW`, `RpcEpUnregister`, `RpcServerListen`, `RpcServerUnregisterIfEx`, `RpcServerInqCallAttributesW`, `RpcImpersonateClient`, `RpcRevertToSelf(Ex)`, `RpcGetAuthorizationContextForClient`, `RpcFreeAuthorizationContext`, `RpcServerSubscribeForNotification`, `RpcServerUnsubscribeForNotification`, `RpcServerTestCancel`, `NdrServerCall2`, `NdrAsyncServerCall`, `RpcAsyncCompleteCall`, `RpcAsyncAbortCall`, `RpcBindingToStringBindingW`, `RpcStringBindingParseW`, `RpcBindingVectorFree`. Client: `NdrClientCall2`, `RpcStringBindingComposeW`, `RpcBindingFromStringBindingW`, `RpcBindingSetOption`, `RpcMgmtInqServerPrincNameW`, `RpcBindingSetAuthInfoW`, `RpcBindingFree`, `RpcStringFreeW`. `UuidCreate`, `UuidToStringW`, `UuidFromStringW`, `I_RpcExceptionFilter` |
| ntdll.dll | WNF: `NtCreateWnfStateName`, `NtDeleteWnfStateName`, `NtQueryWnfStateNameInformation`, `NtQueryWnfStateData`, `RtlPublishWnfStateData`, `RtlTestAndPublishWnfStateData`, `RtlSubscribeWnfStateChangeNotification`, `RtlUnsubscribeWnfStateChangeNotification`, `RtlUnsubscribeWnfNotificationWaitForCompletion`. `NtOpenFile`, `NtPowerInformation`, `RtlNtStatusToDosError`, `RtlStringFromGUID`, `RtlIpv4StringToAddressW`, `RtlRandomEx`, `WinSqm*`, `EtwEventRegister`, `EtwEventWrite`, `EtwEventWriteTransfer`, `EtwEventActivityIdControl`, `EtwEventEnabled`, WPP (`EtwRegisterTraceGuidsW`, `EtwTraceMessage`, …) |
| api-ms-win-service-* | `RegisterServiceCtrlHandlerExW`, `SetServiceStatus`, `OpenSCManagerW`, `OpenServiceW`, `StartServiceW`, `ControlService`, `QueryServiceStatusEx`, `QueryServiceConfigW`, `ChangeServiceConfigW`, `NotifyServiceStatusChangeW`, `I_ScRegisterDeviceNotification`, `I_ScUnregisterDeviceNotification` |
| api-ms-win-core-registry-l1-1-0.dll | `RegOpenKeyExW/A`, `RegCreateKeyExW/A`, `RegQueryValueExW/A`, `RegGetValueW`, `RegSetValueExW/A`, `RegEnumKeyExW`, `RegEnumValueW`, `RegDeleteKeyExW`, `RegDeleteValueW`, `RegCloseKey` |
| api-ms-win-core-file-*, io | `CreateFileW`, `DeleteFileW`, `CreateDirectoryW`, `FindFirstFileW`, `FindNextFileW`, `GetFileTime`, `SetFileTime`, `GetTempFileNameW`, `MoveFileExW`, `DeviceIoControl` |
| api-ms-win-core-libraryloader-l1-2-0.dll, kernel32-legacy | `LoadLibraryExW`, `LoadLibraryW`, `GetProcAddress`, `FreeLibrary`, `GetModuleHandleW`, `GetModuleHandleExW`, `GetModuleFileNameW`, `LoadStringW`, resources; `WTSGetActiveConsoleSessionId`, `GetComputerNameW/A`, `WaitForMultipleObjects` |
| api-ms-win-security-*, AUTHZ.dll (delay-load) | Tokens, SIDs, ACLs, security descriptors (`CheckTokenMembership`, `IsWellKnownSid`, `CreateWellKnownSid`, …), SDDL conversions, `AuthzAccessCheck` |
| api-ms-win-core-threadpool-*, synch, processthreads | Thread pool work and timers, timer queues, `QueueUserWorkItem`, waitable timers, events, critical sections, `CreateThread`, `OpenProcess`, `OpenProcessToken`, `OpenThreadToken`, `GetExitCodeProcess` |
| [WLANMSM.DLL](./wlanmsm.md) | `Dot11MsmInit`, `Dot11MsmDeInit` |
| OneX.DLL | `OneXReasonCodeToString`, `OneXFreeMemory`, `OneXUpdateProfilePostDiscovery` |
| SYSNTFY.dll | `SysNotifyStartServer`, `SysNotifyStopServer` (logon / logoff notifications) |
| dhcpcsvc.DLL | `DhcpQueryLeaseInfo`, `DhcpFreeLeaseInfo` |
| CRYPTSP.dll, bcrypt.dll (delay-load), CRYPT32.dll (delay-load) | `CryptAcquireContextW`, hashes, `CryptImportKey`; `BCryptGenRandom`, SHA-256 (`Microsoft Primitive Provider`); `CryptProtectData`, `CryptUnprotectData`, `CryptProtectMemory`, `CryptUnprotectMemory` (profile keys) |
| api-ms-win-eventing-controller-l1-1-0.dll, classicprovider, provider | `StartTraceW`, `ControlTraceW`, `EnableTraceEx2`, `TraceMessage`, `EventWrite` (debug auto-tracing) |
| api-ms-win-shell-shellfolders-l1-1-0.dll | `SHGetFolderPathAndSubDirW` (migration) |
| IPHLPAPI.DLL (delay-load) | `GetAdaptersAddresses`, `GetIfEntry2`, unicast address table / entries, `NotifyUnicastIpAddressChange`, `CancelMibChangeNotify2`, LUID ↔ GUID / index / name conversions |
| DSROLE.dll (delay-load) | `DsRoleGetPrimaryDomainInformation`, `DsRoleFreeMemory` |
| api-ms-win-power-setting-l1-1-0.dll (delay-load) | `PowerSettingRegisterNotification`, `PowerSettingUnregisterNotification` |
| api-ms-win-core-com-l1-1-1.dll (delay-load), OLEAUT32.dll (delay-load) | `CoInitializeEx`, `CoCreateInstance`, `CoCreateGuid`, `CoTaskMem*`, `StringFromGUID2`, `CLSIDFromString`, `IIDFromString`; BSTR / VARIANT functions |
| WMICLNT.dll (delay-load) | `WmiNotificationRegistrationW` |
| DEVOBJ.dll (delay-load), api-ms-win-devices-query-l1-1-1.dll (delay-load) | `DevObjGetClassDevs`, `DevObjEnumDeviceInfo`, `DevObjGetDeviceProperty`, `DevObjGetDeviceRegistryProperty`, `DevObjGetDeviceInstanceId`, `DevObjOpenDevRegKey`, …; `DevCreateObjectQueryEx`, `DevGetObjectProperties(Ex)`, `DevFreeObjectProperties`, `DevCloseObjectQuery` |
| profapi.dll (delay-load) | `GetBasicProfileFolderPath` |
| ext-ms-win-wlan-scard-l1-1-0.dll (delay-load) | `SCardEstablishContext`, `SCardListReadersW`, `SCardConnectW`, `SCardDisconnect`, `SCardReleaseContext` |
| ext-ms-win-wlan-grouppolicy-l1-1-0.dll (delay-load) | `WLGPAInit`, `WLGPADeInit` |
| ext-ms-win-session-wtsapi32-l1-1-0.dll (delay-load) | `WTSEnumerateSessionsW`, `WTSQueryUserToken`, `WTSFreeMemory` |
| eappcfg.dll (delay-load) | `EapHostPeerGetMethods`, `EapHostPeerGetMethodProperties`, `EapHostPeerConfigXml2Blob`, `EapHostPeerConfigBlob2Xml`, `EapHostPeerQueryCredentialInputFields`, `EapHostPeerQueryUserBlobFromCredentialInputFields`, `EapHostPeerFreeMemory`, `EapHostPeerFreeErrorMemory` |
| api-ms-win-core-psapi-obsolete-l1-1-0.dll | `K32EnumProcessModules`, `K32GetModuleBaseNameW` |
| msvcrt.dll | `malloc`, `free`, `memcpy`, string functions, `qsort_s`, `time`, `getenv`, C++ exceptions, `_initterm`, `__dllonexit`, … |
| other api-ms-win-core-* | heap, string, sysinfo (`GetVersionExW`, `GetTickCount64`, `GetSystemTimeAsFileTime`, …), timezone, realtime, profile (`QueryPerformanceCounter`), shlwapi-legacy (`Path*`), `ExpandEnvironmentStringsW`, `OutputDebugStringA`, `ApiSetQueryApiSetPresence`, `DuplicateHandle` |

The msvcrt startup functions, rtlsupport, `SetUnhandledExceptionFilter` / `UnhandledExceptionFilter` / `TerminateProcess` and the delay-load helpers (`ResolveDelayLoadedAPI`, `DelayLoadFailureHook`) are the Visual C++ DLL CRT, C++ exception, delay-load and `/GS` boilerplate. `Etw*TraceGuids` / `EtwTraceMessage` are WPP software tracing.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| `%windir%\System32\wlansvcpal.dll` | `ExpandEnvironmentStringsW` + `LoadLibraryW`, `GetProcAddress("WlanSvcPAL_GetFunctionTable")` (`WlanSvcPAL_Initialize`, 0x10037744, at service start; the start fails if it can't be loaded) | Platform adaptation layer: a 4-pointer function table; two entries are used by `WFDMgrConfigureFirewallForSession` / `WlanSvcPAL_WFDCloseFirewallConfiguration` (firewall rules of the Wi-Fi Direct sessions) |
| [WLANMSM.DLL](./wlanmsm.md) | Static import, `Dot11MsmInit` (`WimInit`) | Media-specific module: 802.11 state machines and the NDIS / OID interface of the adapters; exchanges function tables with the service (`MsmLoadLibrary`: `g_AcmFuncTable` ([ACM table](./wlanmsm.md#acm-function-table)), and `Dot11WlanNicActive` on Always-On-Always-Connected devices, which `WLANMSM.DLL` passes on to WLANSEC.DLL as [callback 25](./wlansec.md#msm-callback-table)); it delegates the security (keys, 802.1X, WPA handshakes) to [WLANSEC.DLL](./wlansec.md) (`MSMSec*` exports) |
| Vendor-specific IE providers | `LoadLibraryExW(<DLL from the registry>)`, `GetProcAddress("VsIeProviderGetFunctionTable")` (`VsIeProviderListInitializeNextProvider`, 0x10035AF4) | DLLs listed under `SYSTEM\CurrentControlSet\Services\WlanSvc\Parameters\VendorSpecificIEProviders`, accepted only if known (`VsIeProviderListIsAcceptableProvider`: `MIRACAST_IE_PROVIDER_GUID` {B7D94B4D-5DB1-4E70-B5C3-DD003EEEBE66}, `TETHERING_IE_PROVIDER_GUID` {02166B50-0459-44D9-9EC1-073431B7D9C9} ?) |
| Wi-Fi Direct provisioning plug-in | `RegQueryValueExW` of `SYSTEM\CurrentControlSet\Services\Wlansvc\Parameters\WfdProvPlugin` (DLL path, `ExpandEnvironmentStringsW`) and `DllEntryPoint` (export name), `LoadLibraryExW` + `GetProcAddress` (`LoadWfdProvLibrary`, 0x10076CD0) | Optional Wi-Fi Direct provisioning DLL; the file name comes from the registry |
| `wevtapi.dll` | `LoadLibraryExW`, `GetProcAddress("EvtSubscribe", "EvtClose", "EvtCreateRenderContext", "EvtRender")` (`WdiagLoadEventLibrary`, 0x1001F9B4) | Wireless diagnostics: subscribes to event 4042 of `Microsoft-Windows-NCSI/Operational` (`InterfaceGuid`, `Capability`, `CapabilityChangeReason`, `Family`) |
| `API-MS-Win-Core-LocalRegistry-L1-1-0.dll` / `advapi32.dll` | `LoadLibraryExW` + `GetProcAddress` (`ATL::CRegKey::DeleteSubKey`) | ATL boilerplate (`RegDeleteKeyExW`) |
| Licensing / feature policies `Microsoft-Windows-CoreSystem-Wlansvc-SoftAPEnable`, `-EnableOnDemandScan`, `-EnableNetworkOffload` | Functions resolved at run time from an obfuscated, checksummed import table (`GetModuleHandleExW` + parsing of the PE export directory) in `EnableSoftAP` (0x10033984), `EnableOnDemandScan` (0x10030274), `EnableUserNetworkOffload` (0x10031D98), called by `DllMain` | Enable the SoftAP / Wi-Fi Direct GO, on-demand scans and network offload (`g_bEnableWFDSoftAP`, `g_bEnableOnDemandScan`, `g_bEnableNetworkOffload`); the API called isn't visible statically (a policy query such as `SLGetWindowsInformationDWORD` ?) |
| `\\.\NDIS` | `CreateFileW` + `DeviceIoControl` ([NDIS IOCTLs](#devices-and-ioctls)) | Interface list, NIC active control |
| `\DEVICE\{<interface GUID>}` | `NtOpenFile` (`OpenNdisDevice`, `OpenDevice`) + `DeviceIoControl` | NDIS statistics / physical medium of an adapter |
| `\\.\vwififlt` | `CreateFileW(GENERIC_READ, FILE_FLAG_OVERLAPPED)` (`VLibPvtOpenFilterHandle`, 0x1003623C) | Virtual Wi-Fi filter driver ([IOCTLs](#devices-and-ioctls)); not opened if the virtualisation isn't enabled (`byte_100FB751`) |
| `%ProgramData%\Microsoft\Wlansvc\Profiles\Interfaces\{interface GUID}\{profile GUID}.xml`, `…\Profiles\Machine\{GUID}.xml` | `GetBasicProfileFolderPath` + `StringCchPrintfW("%s\%s\%s\%s\%s\%s.%s")` (`StpGetProfileFilePath`, 0x10087D40); `CreateFileW` (`StLoadNamedProfileMetaData`, `StSaveNamedProfileMetaData`) | Profile store (XML) and its metadata |
| `%windir%\L2Schemas\WLAN_profile_v1.xsd`, `WLAN_profile_v2.xsd`, `WLAN_policy_v1.xsd`, `OneX_v1.xsd`, `WLANAP_profile_v1.xsd`, `WFD_profile_v1.xsd` | MSXML schema cache | Profile validation (same list as [WLANAPI.DLL](./wlanapi.md#xml-profiles)) |
| MSXML 6 (`CLSID_DOMDocument60` {88D96A05-F192-11D4-A65F-0040963251E5}, `CLSID_XMLSchemaCache60` {88D96A07-F192-11D4-A65F-0040963251E5}) | `CoCreateInstance` (`XcCreateXmlDoc`, `XcCreateSchemaCollection`) | Profile XML |
| `%windir%\tracing\wireless\WlanDbgTraces\WlanDbgTrace.NN.etl`, `%windir%\tracing\wireless\<date><name>`, `*.bin` | `StartTraceW` (`StartWlanDbgTracing`, `WlanRtTraceStart`), `CreateFileW` (`FindUnusedTraceFileName`), `FindFirstFileW` / `DeleteFileW` | Debug auto-tracing ("WLAN UFO debug auto-tracing") and runtime traces, unless disabled by `SOFTWARE\[Policies\]Microsoft\WlanDbgAutoTracing` |
| Services `SharedAccess` (ICS), `wcncsvc`, `DeviceAssociationService` | `OpenServiceW` / `StartServiceW` (`StartOrUpdateICSService`, `wfdApiPairAsyncStartWCNServiceCallback`, `WFDPmIntStartDAS`) | Hosted network sharing, WCN pairing, Wi-Fi Direct device pairing store |
| COM: `CLSID_CNetCfg` {5B035261-40F9-11D1-AAEC-00805FC1270E} (`INetCfg`), `CLSID_LegacyConnectionManager` {BA126AD1-2166-11D1-B1D0-00805FC1270E} (`INetConnectionRefresh`), `CLSID_DeviceAccessPolicyCheck` {D313A859-B510-461A-B4A7-70FF73AEF1F1}, `CLSID_DeviceAccessPolicyManager` {778DE47F-7ADC-4C4D-974D-771BD1675DC5}, `CLSID_DeviceAccessEvents` {B7259EF0-83A6-4A3B-A2ED-93EE23DE7863}, `IHNetIcsSettings` {85D18B6F-3032-11D4-9348-00C04F8EEB71} (CLSID from `Parameters\ComInterfaceProviders\IHNetIcsSettings`) | `CoCreateInstance` (`ChangeRegistryValue`, `AcmNotifyConnectionStatus`, `WFDConnect*`, `ICSServiceCleanupConfigurationThread`) | Network configuration, refresh of the connection folder, device access consent of the Wi-Fi Direct peers, ICS cleanup; servers not analysed |
| NLA service, endpoint `nlaplg` | RPC client ([RPC client](#rpc-client)) | Network location awareness plug-in |

### Exports

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 4 | `WlanSvcMain` | 0x1002135C | none (`ServiceMain` of the svchost service; the arguments aren't used) |
| 1 | `SvchostPushServiceGlobals` | 0x100380AC | `SVCHOST_GLOBAL_DATA *`: stored in `g_svcHostGlobalData` if `GetVersionExW` reports a major version ≥ 6 |
| 3 | `WLNotifyOnLogon` | 0x10095BE4 | `?`, `notification *` (+4: session ID): logon notification, see [Logon / logoff](#logon--logoff) |
| 2 | `WLNotifyOnLogoff` | 0x10095B10 | same, logoff |

### Startup

`_DllMainCRTStartup` (0x10038F6C): CRT, `/GS` cookie. `DllMain` (0x100CE3FC, `DLL_PROCESS_ATTACH`): `McGenEventRegister` (manifest provider, [ETW](#etw)), `NetTraceRegisterCorrelationProvider`, `NtPowerInformation(66)` → `g_bAoAc` (Always-On-Always-Connected platform), the `Software\Microsoft\Wlansvc` debug values (`StopBGScanTimerIfWontScan`, `MockAoAcFlag`, `DisableWPPDump`, `DisableDiagnostics`), the three feature policies (`EnableSoftAP`, `EnableOnDemandScan`, `EnableUserNetworkOffload`, see [Dependencies](#dependencies)), `WifiMaxPeers` (`System\CurrentControlSet\Services\ICSSVC\Settings`), `WFDGoPeerConnectTimeout`, `WFDDeviceCategory`, `WFDOperatingChannelOverrideDisabled`. `DLL_PROCESS_DETACH` unregisters the providers.

### WlanSvcMain (0x1002135C)

1. WPP registration (`WlanSvcInitTracing`: control GUIDs in [ETW](#etw)), SQM, `HtCreateHandleTable`; fails with 13 if `SvchostPushServiceGlobals` wasn't called.
2. `RegisterServiceCtrlHandlerExW(L"wlansvc", NhScmNotificationHandler)`, status `SERVICE_START_PENDING` (wait hint 4 000 ms).
3. Initialisation, each failure ending the start (`WlanLogServiceFailure`, event 4002): `WlanSvcPAL_Initialize` (`wlansvcpal.dll`), `StInit` (profile store), `WlanSvcContextInit`, `AcmInitSessionContext`, `TmInit` (timers), `PmInit` (profile manager / cost policies), `TraceConnInit`, `ReqInitialize`, `VIntfMgrInit` (virtual interfaces), `APDhcpInit` (DHCP server of the SoftAP), `HNMgrInit` (hosted network), `VLibInit` (virtual Wi-Fi library, `\\.\vwififlt`), `WimInit` (interface manager, `Dot11MsmInit`), `HNMgrSynchronizeWim`, `VsIeProviderManagerInitialize`, `WFDMgrInitialize` (Wi-Fi Direct), `InitACSecurity` (API permissions), `NhInit` (notification handler), `WlanSvcInitRPCServer`, `InitializeWirelessDiagnostics` (unless `DisableDiagnostics`), `NlaWPlgInitialize` (NLA plug-in), `WLGPAInit` (group policy, only if the `ext-ms-win-wlan-grouppolicy` API set is present), `InitUIForwardingList`, `WLNotifyInit` (logon / logoff).
4. Stop event, `AcmNotifySessionChange`, `NhStart`; registrations: SCM device notifications for `GUID_NDIS_LAN_CLASS` {AD498944-762F-11D0-8DCB-00C04FC3358C} (`NhRegisterScmNotification`), WMI NDIS notifications (`NhRegisterWmiNotification`: `GUID_NDIS_NOTIFY_BIND`, `_UNBIND`, `_FILTER_ARRIVAL`, `_FILTER_REMOVAL`), power settings (`NhRegisterPowerManagementNotification`).
5. `WlanSvcStartRPCServer` ([RPC server](#rpc-server)), then the svchost wait (`g_svcHostGlobalData` + 0x60: `RegisterStopCallback(&g_hWaitObject, L"wlansvc", g_hStopServiceEvent, WlanStopService)`), status `SERVICE_RUNNING` (controls accepted 197 = stop, shutdown, power event, session change).
6. `WlanLogServiceEvent`, `WimLoadInterfaces` (enumerates the adapters), `CompleteMigration` (Vista / XP profile and policy migration, `SOFTWARE\Microsoft\WLANSVC\MigrationData`), `NlaWPlgInitRegTimer`.

`NhScmNotificationHandler` (0x10015B44) queues the device events (`WimNotificationHandler`, `NhEnqueueNotification`), resume from low power (`NhHandleResumeFromLowPower`), power settings (`GUID_MONITOR_POWER_ON` → `WimChangeScreenPower`, others → `WimChangePowerSetting`), session changes, and passes the device events to the diagnostics (`WDiagNotifyEvent`). The adapter events are recognised by `WimFatDeviceEventHandler` (0x10024244, `\DEVICE\` + `NDISUIO` names) and `WimRnwfDeviceEventHandler` (0x100243A8, device interface strings starting with {5CBF81BF-5055-47CD-9055-A76B2B4E3698} or {E475CF9A-60CD-4439-A75F-0079CE0E18A1}, the class GUIDs of the virtual Wi-Fi adapters ?).

### RPC server

`WlanSvcStartRPCServer` (0x100210A8):

1. `RpcServerUseProtseqW(L"ncalrpc", 10, SD)` with the security descriptor `D:(A;;GRGWGX;;;WD)(A;;GRGWGX;;;RC)(A;;GA;;;BA)(A;;GA;;;OW)(A;;GA;;;S-1-15-2-1)S:(ML;;NW;;;LW)` (Everyone and restricted code: read / write / execute; administrators, owner rights and all application packages: all; low integrity label), `RpcServerInqBindings`.
2. Authentication: `RpcServerRegisterAuthInfoW` with `RPC_C_AUTHN_GSS_KERBEROS` (16) when the API set checked by `IsIsImmersiveProcessPresent_2` is present (`ext-ms-win-security-kerberos-l1-1-0` ?), otherwise `RPC_C_AUTHN_WINNT` (10), once without and once with the default principal name, then `RPC_C_AUTHN_GSS_NEGOTIATE` (9).
3. `RpcServerRegisterIfEx(winwlan, flags 0x29, 1234, LocalSecurityCheckCallback)` and `RpcServerRegisterIf3(winwlan_lowpriv, flags 0x29, 1234, …, SD)`: flags `RPC_IF_AUTOLISTEN | RPC_IF_ALLOW_SECURE_ONLY | RPC_IF_ALLOW_LOCAL_ONLY`; the low-privilege interface also gets the security descriptor above.
4. `RpcEpRegisterW` of both interfaces, with the annotations `Wlan Service` and `Wlan Service LowPriv`: the endpoint is dynamic, the clients find it with `RpcEpResolveBinding` ([WLANAPI.DLL](./wlanapi.md#rpc)).

`LocalSecurityCheckCallback` (0x1001D9FC) rejects (`ERROR_ACCESS_DENIED`) any call whose binding protocol sequence isn't `ncalrpc`. The access rights per function are checked in the routines against the security descriptors of `SYSTEM\CurrentControlSet\Services\WLANSVC\Parameters\WlanAPIPermissions` (`ReadSecurityDescriptorFromRegistry`; securable objects `Permit List`, `Deny List`, `AC Enabled`, `BC Scan Enabled`, `BSS Type`, `Show Denied`, `Interface Properties`, `Ihv Control`, `All User Profiles Order`, `Add New All User Profiles`, `Add New Per User Profiles`, `Media Streaming Mode Enabled`, `Current Operation Mode`, `Get Plain Text Key`, `Hosted Network Elevated Access`, `Virtual Station Extensibility`, `WFD Elevated Access`: `WLAN_SECURABLE_OBJECT` order). Some operations are reserved to other services, recognised by their service SID: `IsCallerWCMSvc` (S-1-5-80-4155767994-3874329934-3800885181-2130851812-726865888, `wcmsvc`), `IsCallerWCNSvc` (S-1-5-80-1555863574-1012459212-3842453055-37978308-1142448422, `wcncsvc`), `IsCallerDeviceAssociationService` (S-1-5-80-2536636004-4072673470-1048721469-2703517266-1433793019).

`RpcOpenHandle` (opnum 0, 0x1001D110) gets the client's process ID (`RpcServerInqCallAttributesW`), allocates a 0x484-byte client context and links it in `g_RpcServerContext` (initialised by `WlanSvcInitRPCServer` with the LocalService SID, `LocalCreateWellKnownSid(23)`).

The opnums 17, 40, 74 and lowpriv 3 and 9 are asynchronous (`NdrAsyncServerCall`, completed with `RpcAsyncCompleteCall`); the others are `NdrServerCall2`. The client export of each opnum is in the [WLANAPI.DLL exports](./wlanapi.md#exports).

Interface `winwlan` `{266F33B4-C7C1-4BD1-8F52-DDB8F2214EA9}` version 1.0 (`dword_10005150`):

| Opnum | Server routine | Address | Opnum | Server routine | Address |
|-------|----------------|---------|-------|----------------|---------|
| 0 | `RpcOpenHandle` | 0x1001D110 | 56 | `RpcInternalScan` | 0x100C9FC0 |
| 1 | `RpcCloseHandle` | 0x10014EA0 | 57 | `RpcHostedNetworkSetSecondaryKey` | 0x100E0228 |
| 2 | `RpcEnumInterfaces` | 0x1001CDF4 | 58 | `RpcHostedNetworkQuerySecondaryKey` | 0x100B3D38 |
| 3 | `RpcSetAutoConfigParameter` | 0x100C08DC | 59 | `RpcRegisterVirtualStationNotification` | 0x10081F74 |
| 4 | `RpcQueryAutoConfigParameter` | 0x100AE9C0 | 60 | `RpcEnumAllInterfaces` | 0x100B7208 |
| 5 | `RpcGetInterfaceCapability` | 0x100C67BC | 61 | `RpcQueryInterfacePortType` | 0x100B82D8 |
| 6 | `RpcSetInterface` | 0x100CC19C | 62 | `RpcWFDDiscoverDevices` | 0x100BDAC8 |
| 7 | `RpcQueryInterface` | 0x1001779C | 63 | `RpcWFDGetVisibleDevices` | 0x100B679C |
| 8 | `RpcIhvControl` | 0x100C6704 | 64 | `RpcWFDStopDiscoverDevices` | 0x100B66BC |
| 9 | `RpcScan` | 0x100CA050 | 65 | `RpcWFDOpenHandle` | 0x10022EEC |
| 10 | `RpcGetAvailableNetworkList` | 0x100E0328 | 66 | `RpcWFDQueryProperty` | 0x100C9214 |
| 11 | `RpcPrivateGetAvailableNetworkList` | 0x1001718C | 67 | `RpcWFDSetProperty` | 0x100C929C |
| 12 | `RpcGetNetworkBssList` | 0x100174AC | 68 | `RpcWFDSetSecondaryDeviceTypeList` | 0x100C90D8 |
| 13 | `RpcConnect` | 0x100DA9B4 | 69 | `RpcWFDPairEnumerateCeremonies` | 0x100C4998 |
| 14 | `RpcConnectEx` | 0x100DA818 | 70 | `RpcWFDPairSelectCeremony` | 0x100A2EFC |
| 15 | `RpcDisconnect` | 0x100DFCB8 | 71 | `RpcWFDPairWithDevice` | 0x100A2D68 |
| 16 | `RpcRegisterNotification` | 0x1001D910 | 72 | `RpcWFDPairCancel` | 0x100A2C88 |
| 17 | `RpcAsyncGetNotification` | 0x10016440 | 73 | `RpcWFDPairCancelByDeviceAddress` | 0x100A2BA0 |
| 18 | `RpcSetProfileEapUserData` | 0x100E3CDC | 74 | `RpcWFDOpenSession` | 0x100C522C |
| 19 | `RpcSetProfile` | 0x100E7820 | 75 | `RpcWFDGetSessionEndpointPairs` | 0x100C39A8 |
| 20 | `RpcGetProfile` | 0x100D76DC | 76 | `RpcWFDConfigureFirewallForSession` | 0x100C94E8 |
| 21 | `RpcDeleteProfile` | 0x100E5214 | 77 | `RpcWFDCancelOpenSession` | 0x100A2AD8 |
| 22 | `RpcRenameProfile` | 0x100E38CC | 78 | `RpcWFDCloseSession` | 0x100C4780 |
| 23 | `RpcSetProfileList` | 0x100E5138 | 79 | `RpcWFDForceDisconnect` | 0x100C44DC |
| 24 | `RpcSetProfileListForOffload` | 0x100DA6B0 | 80 | `RpcWFDForceDisconnectLegacyPeer` | 0x100E08E4 |
| 25 | `RpcGetProfileList` | 0x100D73C4 | 81 | `RpcWFDAcceptGroupRequestAndOpenSession` | 0x100C99B4 |
| 26 | `RpcSetProfilePosition` | 0x100E5060 | 82 | `RpcWFDDeclineGroupRequest` | 0x100BCE3C |
| 27 | `RpcSetProfileCustomUserData` | 0x100E3BFC | 83 | `RpcWFDSetWCNSettings` | 0x100B3BAC |
| 28 | `RpcGetProfileCustomUserData` | 0x100D63F4 | 84 | `RpcWFDStartGO` | 0x100EB184 |
| 29 | `RpcSetFilterList` | 0x100CB90C | 85 | `RpcWFDStopGO` | 0x100E2DC8 |
| 30 | `RpcGetFilterList` | 0x100C6664 | 86 | `RpcWFDAcceptConnectRequestAndOpenSession` | 0x100C9BD0 |
| 31 | `RpcSetPsdIEDataList` | 0x100AA8F8 | 87 | `RpcWFDDeclineConnectRequest` | 0x100B6914 |
| 32 | `RpcSaveTemporaryProfile` | 0x100E986C | 88 | `RpcWFDGetPeerInfo` | 0x100AED10 |
| 33 | `RpcIsUIRequestPending` | 0x100BEA34 | 89 | `RpcWFDGetDefaultGroupProfile` | 0x100CBFF0 |
| 34 | `RpcSetUIForwardingNetworkList` | 0x100A9958 | 90 | `RpcWFDGetProfileKeyInfo` | 0x1009ACC8 |
| 35 | `RpcIsNetworkSuppressed` | 0x100A9880 | 91 | `RpcWFDStartUsingGroup` | 0x100CF824 |
| 36 | `RpcRemoveUIForwardingNetworkList` | 0x100A98F0 | 92 | `RpcWFDStopUsingGroup` | 0x100C42A8 |
| 37 | `RpcQueryExtUIRequest` | 0x100BE9D4 | 93 | `RpcWFDOpenLegacySessionWithProfile` | 0x100CF75C |
| 38 | `RpcUIResponse` | 0x100CC634 | 94 | `RpcWFDCloseLegacySession` | 0x100CF694 |
| 39 | `RpcGetProfileKeyInfo` | 0x100D722C | 95 | `RpcWFDIsInterfaceWiFiDirect` | 0x100B54BC |
| 40 | `RpcAsyncDoPlap` | 0x100D3D08 | 96 | `RpcIsWiFiDirectRunningOnWiFiAdapter` | 0x100C3464 |
| 41 | `RpcQueryPlapCredentials` | 0x100E25F4 | 97 | `RpcWFDSetAdditionalIEs` | 0x100C8524 |
| 42 | `RpcCancelPlap` | 0x100C6848 | 98 | `RpcWFDUpdateDeviceVisibility` | 0x10093FD8 |
| 43 | `RpcSetSecuritySettings` | 0x100AE93C | 99 | `RpcWFDOpenLegacySession` | 0x100C4E3C |
| 44 | `RpcGetSecuritySettings` | 0x100AEB4C | 100 | `RpcWFDFlushVisibleDeviceList` | 0x100B53E8 |
| 45 | `RpcHostedNetworkPerformOperation` | 0x100EB0C4 | 101 | `RpcWlanNotifyVsIeProvider` | 0x100CB788 |
| 46 | `RpcHostedNetworkHlpQueryEverUsed` | 0x10091EC0 | 102 | `RpcSetProfileMetadata` | 0x100D70D8 |
| 47 | `RpcHostedNetworkSetProperty` | 0x100E9950 | 103 | `RpcGetProfileMetadata` | 0x100D6AC8 |
| 48 | `RpcHostedNetworkQueryProperty` | 0x100D06D8 | 104 | `RpcWCMGetProfileList` | 0x10015118 |
| 49 | `RpcHostedNetworkQueryStatus` | 0x100C797C | 105 | `RpcWcmSetInterface` | 0x100249AC |
| 50 | `RpcHostedNetworkQueryWCNSettings` | 0x100B3C78 | 106 | `RpcWcmGetInterface` | 0x100234E0 |
| 51 | `RpcHostedNetworkSetWCNSettings` | 0x100BE608 | 107 | `RpcStoreRadioState` | 0x100A8F90 |
| 52 | `RpcGetProfileEapUserDataInfo` | 0x100D74AC | 108 | `RpcGetStoredRadioState` | 0x100A8ED4 |
| 53 | `RpcQueryPreConnectInput` | 0x100DA740 | 109 | `RpcGetRadioInformation` | 0x100BE918 |
| 54 | `RpcConnectWithInput` | 0x100DA9C8 | 110 | `RpcGetProfileIndex` | 0x100D5D6C |
| 55 | `RpcRefreshConnections` | 0x100E4DA8 | 111 | `RpcGetMFPNegotiated` | 0x100BE864 |

Interface `winwlan_lowpriv` `{266F33B4-C7C1-4BD1-8F52-DDB8F2214EB0}` version 1.0 (`dword_100044C8`):

| Opnum | Server routine | Address |
|-------|----------------|---------|
| 0 | `RpcLowPrivOpenHandle` | 0x1009FB94 |
| 1 | `RpcLowPrivCloseHandle` | 0x100E36C8 |
| 2 | `RpcLowPrivRegisterNotification` | 0x1009ADD4 |
| 3 | `RpcLowPrivAsyncGetNotification` | 0x100AB774 |
| 4 | `RpcLowPrivSetInterface` | 0x100CD17C |
| 5 | `RpcLowPrivQueryInterface` | 0x100CAC14 |
| 6 | `RpcLowPrivEnumInterfaces` | 0x100CACA0 |
| 7 | `RpcWfdLowPrivIsWfdSupported` | 0x100B5450 |
| 8 | `RpcWfdLowPrivOpenHandle` | 0x100BB798 |
| 9 | `RpcWfdLowPrivOpenSessionByInterfaceId` | 0x100C504C |
| 10 | `RpcWfdLowPrivCancelOpenSession` | 0x100A2A34 |
| 11 | `RpcWfdLowPrivCloseSession` | 0x100C4674 |
| 12 | `RpcWfdLowPrivGetSessionEndpointPairs` | 0x100C38B0 |
| 13 | `RpcWfdLowPrivConfigureFirewallForSession` | 0x100C93EC |

Wireless diagnostics interface `{25952C5D-7976-4AA1-A3CB-C35F7AE79D1B}` version 1.1 (`dword_100087E0`), started by `WdiagStartRpcServer` (0x1001FAC0): `RpcServerUseProtseqW(L"ncalrpc")`, `RpcEpRegisterW` with the annotation `Wireless Diagnostics`, `RpcServerRegisterIfEx(…, 0, 0, 40)` (no callback), authentication 10, 16 (if available) and 9, `RpcServerListen(3, 1234, 1)`, then `WDiagInitRPCSecurity` and `InitWlanDbgTracing`. Its client isn't known (a diagnostics helper class ?).

| Opnum | Server routine | Address |
|-------|----------------|---------|
| 0 | `Srv_WDiagRpcInitSession` | 0x100CC428 |
| 1 | `Srv_WDiagRpcEndSession` | 0x100C0BB8 |
| 2 | `Srv_WDiagRpcQueryStatistics` | 0x100A1964 |
| 3 | `Srv_WDiagRpcQueryConnectionContextInfo` | 0x100CAFB8 |
| 4 | `Srv_WDiagRpcAutoConfigGetInterfaceInfo` | 0x100C7A2C |
| 5 | `Srv_WDiagRpcGetExtensibilityInfo` | 0x100AD110 |

### RPC client

`NlaplgRegister` (0x100271FC), `NlaplgUnregister` (0x10027418) and `NlaplgCommit` (0x10090E54) call the interface `{AA411582-9BDF-48FB-B42B-FAA1EEE33949}` version 1.0 (stub descriptor `off_100093D8`), the NLA (network location awareness) plug-in interface of the `nlasvc` service ?. The binding (`STRING_HANDLE_bind`, 0x10035924) is `RpcStringBindingComposeW(NULL, L"ncalrpc", NULL, L"nlaplg", L"Security=Impersonation Dynamic False")`, `RpcBindingSetOption(RPC_C_OPT_UNIQUE_BINDING, 1)`, `RpcMgmtInqServerPrincNameW(RPC_C_AUTHN_WINNT)`, `RpcBindingSetAuthInfoW(principal, RPC_C_AUTHN_LEVEL_PKT_PRIVACY, RPC_C_AUTHN_WINNT)`.

| Opnum | Stub | Called by | Parameters | Use |
|-------|------|-----------|------------|-----|
| 0 | `NlaplgRegister` | `NlaWPlg*` | `[in] handle`, `[in, ref] ?` (8), `[out, ref] context`, returns `NTSTATUS` | Registers the WLAN plug-in |
| 1 | `NlaplgUnregister` | `NlaWPlg*` | `[in] context` | |
| 2 | `NlaplgCommit` | `NlaWPlg_CostDataIndicate`, `NlaWPlg_WLanDataIndicate`, `NlaWPlg_OnexDataIndicate` | `[in] context`, `[in, ref] data` | Sends the cost, WLAN and 802.1X information of a connection |

### Logon / logoff

`WLNotifyInit` (0x10020CA0) reads the domain role (`DsRoleGetPrimaryDomainInformation`: `g_bDomainJoined`), sets `SYSTEM\CurrentControlSet\Control\Winlogon\Notifications\Components\Wlansvc` (`Events` = `Logon,Logoff`, `StSetTimelyKey`), creates four manual-reset events and starts `SysNotifyStartServer("Wlansvc", 60, …)` with the callbacks `WLNotifyOnLogon` / `WLNotifyOnLogoff` (also exported). On a domain-joined device, `WLNotifyOnLogon` (for the console session only) queues `WLNotifyOnLogonWorker` and waits up to 1 s for it, then up to the configured delay for the single sign-on connection (pre-logon / post-logon 802.1X, events 13001…13014). `StRegisterCredProviders` registers the PLAP credential providers `OnexCredentialProvider` {07AA0886-CC8D-4e19-A410-1C75AF686E62} and `OnexPlapSmartcardCredentialProvider` {33c86cd6-705f-4ba1-9adb-67070b837775}, and the filter `PlapLogonProviderFilter` {edd749de-2ef1-4a80-98d1-81f20e6df58e}.

### Media UI requests

The 802.1X / EAP dialogs (and other UI requests) are sent to the clients through WNF, read by the UI thread of [WLANAPI.DLL](./wlanapi.md#interactive-ui-plap):

1. When an interface arrives (`WimAddInterface`, 0x10026674), `AddInterfaceToInterfaceStateNameList` creates a per-interface state name (`CreateInterfaceStateName`: `NtCreateWnfStateName(…, WnfTemporaryStateName (3), …, max 4096 bytes, SD)` with the SDDL `D:(A;;0x10003;;;SY)(A;;0x10002;;;<wlansvc SID>)(A;;0x10002;;;<dot3svc SID>)(A;;1;;;IU)`: system all, the `wlansvc` (S-1-5-80-1428027539-…) and `dot3svc` (S-1-5-80-3787436395-…) services publish, interactive users subscribe) and adds the 32-byte entry {interface GUID, state name, `GetSystemTimeAsFileTime`} to the mapping state `WNF_MUR_MEDIA_UI_REQUEST_WLAN` (`RtlTestAndPublishWnfStateData` / `RtlPublishWnfStateData`). `WimRemoveInterface` removes it (`RemoveInterfaceFromInterfaceStateNameList`).
2. `AcmSendUIRequest` (0x100ADBF8) builds the request and calls `PublishWlanInterfaceMediaUiRequest` (0x100A8354) → `PublishInterfaceMediaUiRequest` (0x1009DCF0), which finds the interface's state in the mapping state and publishes the data below. For a UI request type (`AcmIsUIRequestNotificationType`), it sets bit 0 of the request flags and an expiry time (`GetTickCount64() + 600 000` ms, in 100 ns units).
3. `IntfCleanupUIRequestList` publishes an empty buffer to clear the state.

Published data (per-interface state):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Session ID of the target client (request +0x30), or 0xFFFFFFFF |
| 0x04 | 4 | Size of the block from here (0x28 + request size) |
| 0x08 | 16 | GUID of the request |
| 0x18 | 16 | {348C9CFF-CB90-4024-AE22-F17259A3934B} (constant: type of the media, WLAN ?) |
| 0x28 | 4 | Size of the request |
| 0x2C | n | Request (`WLAN_UI_REQUEST`-like ?): +0x00 flags, +0x08 expiry time, +0x10 interface GUID, +0x30 session ID, +0x44 count of variable entries (88 bytes each) |

The answers come back through RPC opnum 38 (`RpcUIResponse`); opnum 33 (`RpcIsUIRequestPending`) lets the client check that the request is still wanted.

### WNF states

| Name | Owner, sequence | Data | Action |
|------|-----------------|------|--------|
| 0x41941B20A3BC0875 `WNF_MUR_MEDIA_UI_REQUEST_WLAN` (`.text:0x10001A68`) | `MUR`, 1 | n × 32-byte entries: interface GUID, per-interface state name, `FILETIME` | Queried (`NtQueryWnfStateData`, `GetInterfaceStateNameList`) and published (`SetInterfaceStateNameList`, 0x100264D4) on interface arrival / removal ([Media UI requests](#media-ui-requests)); consumed by [WLANAPI.DLL](./wlanapi.md#wnf-states) |
| Per-interface states (temporary names, `NtCreateWnfStateName`) | – | Session ID + UI request (above) | Published by `PublishInterfaceMediaUiRequest` |
| 0x4194063EA3BC1075 `WNF_SHR_DHCP_IPv4_LEASE_LIST` (`.text:0x1000B320`) | `SHR`, 2 | `WNF_DHCP_TABLE_HEADER` + `WNF_DHCP_IPv4_RECORD`s (the DHCP leases of the shared access service) | Subscribed by `ICSDHCPNotificationSession::Start` (0x10082894), callback `ICSDHCPNotificationSession::WNFCallback` (0x100A9F28): leases in the SoftAP range (`IsLeaseInRange`) trigger the peer notifications of the hosted network (`TriggerNotificationsForRecord`) |
| Device access change state (name returned by `IDeviceAccessConsentEvents`) | ? | ? | Subscribed by `WFDConnectSubscribeForDeviceAccessChange` (0x100BBE88), callback `WFDConnectDeviceAccessChangeWnfCallback` (0x100C43EC): consent changes for a Wi-Fi Direct peer |

### Devices and IOCTLs

| Device | IOCTL | Function | Used by | Use |
|--------|-------|----------|---------|-----|
| `\\.\NDIS` | 0x00170010 | `FILE_DEVICE_PHYSICAL_NETCARD`, 4, `METHOD_BUFFERED` (`IOCTL_NDIS_ENUMERATE_INTERFACES`) | `NdisEnumerateInterfaces` (0x10025E70) | List of the NDIS interfaces; the returned offsets are turned into pointers |
| `\\.\NDIS` | 0x00170088, 0x0017008C | function 0x22 / 0x23, `METHOD_BUFFERED` | `IntfNicActiveControlKnob` (0x10023778) | Input: interface LUID (`ConvertInterfaceGuidToLuid`); "NIC active" reference / dereference of the adapter on AOAC platforms ? Also sent by [wlancsp.dll](./wlancsp.md#devices-and-ioctls) (0x18-byte input: `NDIS_OBJECT_HEADER` {0x80, 1, 0x14} + `NET_LUID`), driven by the deep-sleep WNF state |
| `\DEVICE\{GUID}` | 0x0017003E | function 0xF, `METHOD_OUT_DIRECT` (`IOCTL_NDIS_QUERY_SELECTED_STATS`) | `NdisQueryPhysicalMedium` (0x10026044, `WlanStatsOidList`), `NdisQueryStatistics` (0x10086050, `StatsOidList`) | OID queries (physical medium, statistics) |
| `\\.\vwififlt` | 0x00120008 | `FILE_DEVICE_NETWORK`, 2, `METHOD_BUFFERED` | `VLibPvtAskFilterToSetSoftAP` | Create / delete the SoftAP virtual adapter |
| `\\.\vwififlt` | 0x0012000C | function 3 | `VLibPvtAskFilterToSetWFDDevice` | Wi-Fi Direct device adapter |
| `\\.\vwififlt` | 0x00120010 | function 4 | `VLibPvtAskFilterToSetWFDRole` | Wi-Fi Direct role (GO / client) adapter |
| `\\.\vwififlt` | 0x00120014 | function 5 | `VLibPvtQueryMaximumWFDRoleCount` | Maximum number of Wi-Fi Direct roles |
| `\\.\vwififlt` | 0x00120018 | function 6 | `VLibPvtQueryAdapterInfo` | Adapter information |
| `\\.\vwififlt` | 0x0012001C | function 7 | `VLibPvtAskFilterToSetVirtualStation` | Virtual station adapter |

The `\\.\vwififlt` requests go through `VLibPvtSendIoctlToFilter` (0x100294E8): overlapped `DeviceIoControl` and an infinite wait on the event. The filter driver itself (`vwififlt.sys`) isn't in the extracted files.

### Registry

| Key | Values | Use |
|-----|--------|-----|
| `HKLM\Software\Microsoft\Wlansvc` | `StopBGScanTimerIfWontScan`, `MockAoAcFlag`, `DisableWPPDump`, `DisableDiagnostics`, `WFDGoPeerConnectTimeout`, `WFDDeviceCategory`, `WFDOperatingChannelOverrideDisabled`, subkeys `DisableBackgroundScanOptimization`, `AutoScanHiddenNetworks` | Debug and Wi-Fi Direct settings (`DllMain`, `WimReadFromRegistry`) |
| `HKLM\Software\Microsoft\Wlansvc\GlobalParameters` ? | `PermitList`, `DenyList`, `ShowDeniedNetworks`, `AllowAPMode`, `BlockTime`, `AllowVirtualStationExtensibility`, `AllowWFD` | Filters and global settings (`WimQueryGlobalParameters`, `WimSaveToRegistry`) |
| `HKLM\Software\Microsoft\WlanSvc\PowerProfiles\ClassB` / `ClassG` / `ClassN` / `ClassAC` | `PowerTxRx`, `PowerIdle`, `PowerTail`, `TailDuration`, `EnergyFactor` | Energy model per PHY (`StGetPowerProfileFromRegistry`) |
| `HKLM\SYSTEM\CurrentControlSet\Services\WLANSVC\Parameters\WlanAPIPermissions` | Security descriptors of the securable objects | API access checks |
| `…\WLANSVC\Parameters\HostedNetworkSettings` | `HostedNetworkSettings`, `EncryptedSettings`, `EverUsed`, … | Hosted network configuration (encrypted with `CryptProtectData`) |
| `…\WLANSVC\Parameters\TraceConnSettings` | `TraceConnEnabled`, `TraceConnMaxErrors`, `TraceResumeDelay` | Connection tracing |
| `…\WLANSVC\Parameters\WFD` | `DefaultGOProfile`, `DefaultGOSecurity`, `GracePeriodTimeoutMs` | Wi-Fi Direct group owner |
| `…\WlanSvc\Parameters\VendorSpecificIEProviders`, `…\WfdProvPlugin`, `…\ComInterfaceProviders` | DLL / CLSID registrations | [Dependencies](#dependencies) |
| `HKLM\System\CurrentControlSet\Services\ICSSVC\Settings` | `WifiMaxPeers` | Maximum number of SoftAP clients |
| `HKLM\System\CurrentControlSet\Services\SharedAccess\Parameters` | `StandaloneDhcpAddress`, `StandaloneDhcpGuid` | DHCP of the hosted network |
| `HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces\{GUID}` | `EnableDHCP` | Wi-Fi Direct / SoftAP interfaces |
| `HKLM\Software\Policies\Microsoft\Windows\Wireless\NetCost`, `HKLM\Software\Microsoft\Windows NT\CurrentVersion\NetworkList\DefaultMediaCost` | Cost policies (`User Cost`, `Operator Cost`, `Hotspot Profile`, …) | Network cost of the profiles (`PmLoadCostPolicyData`, `MergeCostMetaData`) |
| `HKLM\SOFTWARE\Microsoft\WLANSVC\MigrationData\…` | `WLANSVCMigrationDone`, `WLANSVCUpgradeStatus`, … | Migration of the older profiles and policies |
| `HKLM\SOFTWARE\Microsoft\Cryptography` | `MachineGuid` | ? |
| `HKLM\SYSTEM\CurrentControlSet\Control\WMI\Autologger\…` | `Start`, `FileName`, `MaxFileSize`, `EnableLevel`, `MatchAnyKeyword`, … | Debug auto-tracing |
| Adapter driver key (`DevObjOpenDevRegKey`) `Ndi\IHVExtensions` | `ExtensibilityDLL`, `UIExtensibilityCLSID`, `GroupName`, `AdapterOUI`, `DiagnosticsID` | IHV extensibility information of the adapter (`WlanDeviceExtMatch`, reported by `Srv_WDiagRpcGetExtensibilityInfo`); the IHV DLL isn't loaded by this DLL: [WLANMSM.DLL](./wlanmsm.md#ihv-extensibility) reads the same values and starts `WLANExt.exe`, which loads it |

### ETW

Manifest provider `Microsoft-Windows-WLAN-AutoConfig` `WLANSVC_EVT_GUID` {9580D7DD-0379-4658-9870-D5BE7D52D6DE}, registered by `McGenEventRegister` (`DllMain`), plus the networking correlation provider `Microsoft_Windows_Networking_CorrelationId` {83ED54F0-4D48-4E45-B16E-726FFD1FA4AF} (`NetTraceRegisterCorrelationProvider`). Events found (`EVENT_DESCRIPTOR`s passed to the `Template_*` writers):

| Event | Descriptor | Channel, level | Opcode, task | Keyword | Written by |
|-------|------------|----------------|--------------|---------|------------|
| 4002 | `WlansvcFailureEvtDesc` | 8, error | 0, 0 | 0x4000000000000000 | `WlanLogServiceFailure` |
| 8000 | `WlansvcConnectionStartEvtDesc` | 16, info | 189, 24010 | 0x8000000000000600 | `WlanLogConnectionStartEvent` |
| 8002 | `WlansvcConnectionFailEvtDesc` | 16, error | 191, 24010 | 0x8000000000000600 | `WlanLogConnectionFailureEvent` |
| 8003 | `WlansvcDisconnectedEvtDesc` | 16, info | 192, 24010 | 0x8000000000000600 | `WlanLogDisconnectedEvent` |
| 8005 | `WlansvcSoftAPStartBeginEvtDesc` | 16, info | 1, 24015 | 0x8001000000000080 | `SoftAPUTStartBegin` |
| 8006 | `WlansvcSoftAPStartEndEvtDesc` | 16, info | 2, 24015 | 0x8001000000000080 | `SoftAPUTStartEnd` |
| 8007 | `WlansvcSoftAPStartFailedEvtDesc` | 16, error | 2, 24015 | 0x8001000000000080 | `SoftAPUTStartEnd` |
| 8008 | `WlansvcSoftAPStopBeginEvtDesc` | 16, info | 1, 24016 | 0x8001000000000080 | `SoftAPUTStopBegin` |
| 8009 | `WlansvcSoftAPStopEndEvtDesc` | 16, info | 2, 24016 | 0x8001000000000080 | `SoftAPUTStopEnd` |
| 8010 | `WlansvcSoftAPStopFailedEvtDesc` | 16, error | 2, 24016 | 0x8001000000000080 | `SoftAPUTStopFailed` |
| 8012 | `WlansvcNloDiscoveryEventDesc` | 16, info | 0, 24010 | 0x8000000000000200 | `IntfGenerateStateMachineEvent` |
| 13001 | `WlansvcPrelogonSkip` | 16, info | 0, 0 | 0x8000000000000400 | `WlanLogPrelogonSkip` |
| 13002 | `WlansvcPrelogonBegin` | 16, info | 0, 0 | 0x8000000000000400 | `WlanLogPrelogonBegin` |
| 13011 | `WlansvcPostlogonSkip` | 16, info | 0, 0 | 0x8000000000000000 | `WlanLogPostlogonSkip` |
| 13013 | `WlansvcPostlogonConnection` | 16, info | 0, 0 | 0x8000000000000000 | `WlanLogPostlogonConnection` |
| 13014 | `WlansvcPostlogonBeginSp1` | 16, info | 0, 0 | 0x8000000000000400 | `WlanLogPostlogonBegin` |
| 13101 | `WlansvcGroupPolicyCostChanged` | 16, info | 0, 24100 | 0x8000000000000400 | `NlaWPlg_GPCostUpdate` |
| 14000 | `WlanSvcMediaNotificationReceived` | 17, info | 0, 0 | 0x2000000000000401 | `IntfGenerateStateMachineEvent` |
| 14001 | `WlanSvcPeerNotificationReceived` | 17, info | 0, 0 | 0x2000000000000001 | `IntfGenerateStateMachineEvent` |
| 14002 | `WlanSvcEnableAutoConfig` | 17, info | 0, 0 | 0x2000004000000001 | `IntfEnableAutoConnection` |
| 14004 | `WlanSvcSetBSSType` | 17, info | 0, 0 | 0x2000004000000001 | `IntfSetBssType` |
| 14005 | `WlanSvcSetRadioState` | 17, info | 0, 0 | 0x2000004000000401 | `IntfSetRadioState` |
| 14006 | `WlanSvcStartAutoConfig` | 17, info | 0, 0 | 0x2000000000000001 | `IntfStartAutoConfig` |
| 14007 | `WlanSvcStopAutoConfig` | 17, info | 0, 0 | 0x2000000000000001 | `IntfStopAutoConfig` |
| 14008 | `WlanSvcPowerSetting` | 17, info | 0, 0 | 0x2000004000000401 | `IntfChangePowerSetting` |
| 14010 | `WlanSvcRadioOff` | 17, info | 0, 0 | 0x2000000000000401 | `IntfChangeRadioState` |
| 14011 | `WlanSvcChangeRadioState` | 17, info | 0, 0 | 0x2000004000000401 | `IntfChangeRadioState` |
| 14012 | `WlanSvcProfileUpdateIgnored` | 17, info | 0, 0 | 0x2000000000000001 | `IntfOnConnectionHealthDetermined` |
| 14013 | `WlanSvcProfileUpdated` | 17, info | 0, 0 | 0x2000004000000001 | `IntfOnConnectionHealthDetermined` |
| 14014 | `WlanSvcInvalidConnectionReset` | 17, info | 0, 0 | 0x2000000000000001 | `IntfValidateCurrentConnection` |
| 14017 | `WlanSvcConnectionCancelled` | 17, info | 0, 0 | 0x2000000800000001 | `IntfConnectionComplete` |
| 14018 | `WlanSvcConnectionFailed` | 17, error | 0, 0 | 0x2000000800000001 | `IntfConnectionComplete` |
| 14019 | `WlanSvcStopConnectionAttempts` | 17, info | 0, 0 | 0x2000000800000001 | `IntfConnectionComplete` |
| 14020 | `WlanSvcConnectionSucceeded` | 17, info | 0, 0 | 0x2000000800000001 | `IntfConnectionComplete` |
| 14022 | `WlanSvcDisconnectRequest` | 17, info | 0, 0 | 0x2000001000000001 | `IntfDisconnect` |
| 14024 | `WlanSvcDisconnecting` | 17, info | 0, 0 | 0x2000001000000001 | `IntfStopCurrentConnection` |
| 14025 | `WlanSvcSetInterfaceState` | 17, info | 0, 0 | 0x2000000000000001 | `IntfSetInterfaceState` |
| 14026 | `WlanSvcUIRequestResult` | 17, info | 0, 0 | 0x2000000000000001 | `IntfRetryUIRequest`, `StateFailedFn` |
| 14029 | `WlanSvcInterfaceInitialized` | 17, info | 0, 0 | 0x2000000000000001 | `IntfInitContext` |
| 14030 | `WlanSvcCurrentOpMode` | 17, info | 0, 0 | 0x2000000000000001 | `IntfInitContext` |
| 14032 | `WlanSvcInterfaceQueryFail` | 17, error | 0, 0 | 0x2000000000000002 | `WimValidateInterface` |
| 14033 | `WlanSvcInterfaceQueryRetry` | 17, warning | 0, 0 | 0x2000000000000002 | `WimValidateInterface` |
| 14034 | `WlanSvcInterfaceName` | 17, info | 0, 0 | 0x2000000000000002 | `WimGetInterfaceDescriptionFromGuid` |
| 14038 | `WlanSvcClearRuntimeState` | 17, info | 0, 0 | 0x2000001000000004 | `StateWtsSessionChangeFn` |
| 14041 | `WlanSvcScanRequestIgnored` | 17, info | 0, 0 | 0x2000000000000004 | `StateScanFn`, `WFDDeviceCanIDiscover` |
| 14043 | `WlanSvcScanStopped` | 17, info | 0, 0 | 0x2000000000000004 | `StateQueryFn` |
| 14044 | `WlanSvcNoAutoSwitch` | 17, info | 0, 0 | 0x2000000000000004 | `StateACIterateFn`, `StateACWcmTriggerFn`, `StateQueryFn` |
| 14046 | `WlanSvcSessionAdded` | 17, info | 0, 0 | 0x2000000000000008 | `AddUserSession` |
| 14047 | `WlanSvcSessionRefreshed` | 17, info | 0, 0 | 0x2000000000000008 | `RefreshUserSession` |
| 14050 | `WlanSvcUIRequestHandledByDiscovery` | 17, info | 0, 0 | 0x2000000000000010 | `AcmUIRequest` |
| 14052 | `WlanSvcUIRequestTimelyFailure` | 17, error | 0, 0 | 0x2000000000000010 | `AcmUIRequest` |
| 14054 | `WlanSvcEnableBackgroundScan` | 17, info | 0, 0 | 0x2000004000000001 | `IntfEnableBackgroundScan` |
| 14055 | `WlanSvcDiscardBackgroundScan` | 17, info | 0, 0 | 0x2000000000000004 | `StateScanFn` |
| 14057 | `WlanSvcDiscardBackgroundScan3` | 17, info | 0, 0 | 0x2000000000000004 | `StateScanFn`, `WFDDeviceCanIDiscover` |
| 14058 | `WlanSvcConnectionActivityContext` | 17, info | 210, 24010 | 0x2000000000000004 | `WlanLogConnectionStartEvent` |

WPP software tracing (`WlanSvcInitTracing` → `WppInitUm`), same control GUIDs as [WLANAPI.DLL](./wlanapi.md#etw):

| Control GUID | Name |
|--------------|------|
| {F860141E-94E0-418E-A8A6-2321623C3018} | `Vlib` |
| {D905AC1D-65E7-4242-99EA-FE66A8355DF8} | `NwfMsm` |
| {0C5A3172-2248-44FD-B9A6-8389CB1DC56A} | `Wlansvc` |
| {6DA4DDCA-0901-4BAE-9AD4-7E6030BAB531} | `WLanDiag` |
| {2E8D9EC5-A712-48C4-8CE0-631EB0C1CD65} | `DiagL2Sec` |
| {637A0F36-DFF5-4B2F-83DD-B106C1C725E2} | `WDiagCore` |
| {9CC9BEB7-9D24-47C7-8F9D-CCC9DCAC29EB} | `WFDProv` |

### Named objects

| Name | Type | Used by |
|------|------|---------|
| `Global\Windows.Machine.OOBE` | Mutex (`OpenMutexW`) | `StSaveProfileCreatorSIDMetaData`: detects the out-of-box experience ? |
