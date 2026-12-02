## WLANMSM.DLL

Media-specific module (MSM) of the WLAN AutoConfig service: the 802.11 state machines between [WLANSVC.DLL](./wlansvc.md) and the Native Wi-Fi driver.  
`WLANMSM.DLL` (290 816 bytes, 1 167 functions, with symbols) runs inside the `wlansvc` svchost. It exports only `Dot11MsmInit` / `Dot11MsmDeInit`: the service gives it a 7-pointer function table and receives a 68-pointer table of `Dot11Msm*` functions (adapters, scans, connect / disconnect, profiles, radio state, statistics, soft AP, virtual station, Wi-Fi Direct). It talks to the adapters through the Native Wi-Fi filter (`\\.\NativeWiFiP\{GUID}`: 85 IOCTLs, an overlapped `ReadFile` loop for the upcalls, `WriteFile` for the EAPOL frames) and runs the connection state machine (station and AP), the soft AP manager (`Msam*`), the virtual station manager (`VstaMgr*`) and Wi-Fi Direct (`WFD*`). The security is delegated to [WLANSEC.DLL](./wlansec.md) (26 `MSMSec*` imports, [callback table](./wlansec.md#msm-callback-table)) and to `OneX.DLL` (802.1X for IHV profiles, `KeyExt*` / `OneXExt*`).  
It also hosts the IHV extensibility: when the adapter's driver key has `Ndi\IHVExtensions`, it starts `%SystemRoot%\system32\WLANExt.exe`, which loads the vendor DLL and talks back over two local RPC interfaces. Its only client is [WLANSVC.DLL](./wlansvc.md) (static import, `WimInit`).

Location on the phone: `C:\Windows\System32\WLANMSM.DLL` ? (extracted with `WLANAPI.DLL`, `WLANSVC.DLL`, [WLANHLP.DLL](./wlanhlp.md), `WLANSEC.DLL`, `WLANUTIL.DLL`, [wlancsp.dll](./wlancsp.md), [WlanCountrySvc.exe](../applications/wlancountrysvc.md) and `WlanProxyDriver.sys`; see [WLANAPI.DLL](./wlanapi.md), [WLANSEC.DLL](./wlansec.md), [WLANSVC.DLL](./wlansvc.md), [WLANUTIL.DLL](./wlanutil.md), [WlanProxyDriver.sys](../drivers/wlanproxydriver.md)).  

### Imports

| DLL | Functions |
|-----|-----------|
| WLANSEC.dll | `MSMSecInitialize`, `MSMSecDeinitialize`, `MSMSecInitializeAdapter`, `MSMSecDeinitializeAdapter`, `MSMSecPerformCapabilityMatch`, `MSMSecPerformPreAssociateSecurity`, `MSMSecPerformPostAssociateSecurity`, `MSMSecStopPostAssociateSecurity`, `MSMSecStopSecurity`, `MSMSecRedoSecurity`, `MSMSecRecvPacket`, `MSMSecRecvIndication`, `MSMSecSendPktCompletion`, `MSMSecIsUIRequestPending`, `MSMSecUIResponse`, `MSMSecCreateDiscoveryProfiles`, `MSMSecFreeProfile`, `MSMSecFreeMemory`, `MSMSecConnectionHealthCheck`, `MSMSecSetRuntimeState`, `MSMSecProcessSessionChange`, `MSMSecSetWcnOneXEnable`, `MSMSecSetAPSecondaryPSK`, `MSMSecSetAPPeerKey`, `MSMSecRemoveAPPeerKey`, `MSMSecQueryAPPeerPSKIndex` ([exports](./wlansec.md#exports)) |
| OneX.dll | `OneXCreateSupplicantPort`, `OneXDestroySupplicantPort`, `OneXStartAuthentication`, `OneXStopAuthentication`, `OneXUpdatePortProfile`, `OneXIndicatePacket`, `OneXIndicateSessionChange`, `OneXSetRuntimeState`, `OneXAddEapAttributes`, `OneXCreateDiscoveryProfiles`, `OneXQueryPendingUIRequest`, `OneXUIResponse`, `OneXReasonCodeToString`, `OneXFreeMemory` |
| RPCRT4.dll | Server: `RpcServerUseProtseqW`, `RpcServerInqBindings`, `RpcEpRegisterW`, `RpcEpUnregister`, `RpcServerRegisterIfEx`, `RpcServerUnregisterIfEx`, `RpcServerRegisterAuthInfoW`, `RpcBindingVectorFree`, `NdrServerCall2`, `RpcImpersonateClient`, `RpcRevertToSelf`, `RpcBindingToStringBindingW`, `RpcStringBindingParseW`, `RpcBindingInqAuthClientW`; client: `RpcStringBindingComposeW`, `RpcBindingFromStringBindingW`, `RpcEpResolveBinding`, `RpcBindingSetOption`, `RpcMgmtInqServerPrincNameW`, `RpcBindingSetAuthInfoExW`, `RpcBindingFree`, `NdrClientCall2`; `UuidCreate`, `UuidToStringW`, `RpcStringFreeW`, `I_RpcExceptionFilter` |
| ntdll.dll | `NtDeviceIoControlFile`, `NtWaitForSingleObject`, `NtOpenFile`, `RtlStringFromGUID`, `RtlFreeUnicodeString`, `RtlNtStatusToDosError`, `WinSqmIsOptedIn`, `WinSqmSetDWORD`, `WinSqmIncrementDWORD`, `WinSqmAddToAverageDWORD`, `EtwEventRegister`, `EtwEventUnregister`, `EtwEventWrite`, `EtwEventWriteTransfer`, `EtwEventEnabled`, `EtwEventActivityIdControl`, WPP (`EtwRegisterTraceGuidsW`, `EtwUnregisterTraceGuids`, `EtwTraceMessage`, `EtwGetTraceLoggerHandle`, `EtwGetTraceEnableLevel`, `EtwGetTraceEnableFlags`), `RtlCaptureContext`, `RtlLookupFunctionEntry`, `RtlVirtualUnwind` |
| api-ms-win-core-file-l1-2-1.dll, io-l1-1-1, kernel32-legacy-l1-1-1 | `CreateFileW`, `ReadFile`, `WriteFile`; `DeviceIoControl`, `CancelIo`, `CancelIoEx`; `BindIoCompletionCallback` |
| api-ms-win-core-processthreads-l1-1-2.dll | `CreateProcessW`, `TerminateProcess`, `OpenProcessToken`, `OpenThreadToken`, `GetCurrentProcess`, `GetCurrentThread`, `GetCurrentThreadId` |
| api-ms-win-core-registry-l1-1-0.dll, processenvironment-l1-2-0 | `RegOpenKeyExW`, `RegQueryValueExW`, `RegGetValueW`, `RegCloseKey`; `ExpandEnvironmentStringsW` |
| api-ms-win-security-base-l1-2-0.dll | `GetTokenInformation`, `GetLengthSid`, `IsValidSid`, `EqualSid`, `CopySid` |
| IPHLPAPI.DLL, NSI.dll | `ConvertInterfaceGuidToLuid`; `NsiSetParameter` (`SetWlanLayer2HintHelper` / `SetWlanLayer2HintToNsi`, 0x1001D9BC: layer-2 hint of the interface ?) |
| WS2_32.dll | `htons` |
| api-ms-win-core-threadpool-legacy-l1-1-0.dll, synch-l1-2-0, heap, handle, string, sysinfo-l1-2-2, errorhandling, libraryloader-l1-2-0, heap-obsolete | Timer queues (`CreateTimerQueue`, `CreateTimerQueueTimer`, `ChangeTimerQueueTimer`, …), `QueueUserWorkItem`, events, critical sections, `Sleep`, `HeapAlloc`, `LocalFree`, `DuplicateHandle`, `CloseHandle`, `MultiByteToWideChar`, `WideCharToMultiByte`, `GetVersionExW`, `GetTickCount64`, `GetModuleHandleExW`, `LoadStringW`, `FreeLibrary`, `DisableThreadLibraryCalls` |
| api-ms-win-core-apiquery-l1-1-0.dll | `ApiSetQueryApiSetPresence` (`IsIsImmersiveProcessPresent`, 0x1000E850, used by `GetUserTokenFromSessionID`) |
| api-ms-win-eventing-provider-l1-1-0.dll, classicprovider-l1-1-0 | `EventWrite`, `TraceMessage` |
| CRYPT32.dll (delay-load) | `CryptProtectData` (`Dot11MsmApiSetAPSecondaryKey`, 0x100318B0), `CryptUnprotectData` (`DecryptKeyMaterial`, 0x10023460) |
| ext-ms-win-session-wtsapi32-l1-1-0.dll (delay-load) | `WTSQueryUserToken` (`GetUserTokenFromSessionID`, 0x1001E024: impersonates the user for the IHV `Get/SetProfileCustomUserData`) |
| api-ms-win-security-sddl-l1-1-0.dll (delay-load) | `ConvertSidToStringSidW` |
| api-ms-win-core-com-l1-1-1.dll, OLEAUT32.dll (delay-load) | `CoInitializeEx`, `CoUninitialize`, `CoCreateInstance`, `CLSIDFromString`, `IIDFromString`; `SysAllocString`, `SysFreeString`, `VariantInit`, `VariantClear` |
| DEVOBJ.dll (delay-load) | `DevObjCreateDeviceInfoList`, `DevObjGetClassDevs`, `DevObjEnumDeviceInfo`, `DevObjOpenDevRegKey`, `DevObjDestroyDeviceInfoList` |
| eappcfg.dll (delay-load) | `EapHostPeerGetMethods`, `EapHostPeerGetMethodProperties`, `EapHostPeerFreeMemory`, `EapHostPeerFreeErrorMemory` (`OneXIsValidEapTypeAndFlags`, 0x1001ED0C) |
| msvcrt.dll | `malloc`, `free`, `memcpy(_s)`, `memset`, `memcmp`, `wcslen`, `wcscmp`, `_wcsnicmp`, `swprintf_s`, `_vsnwprintf`, `_wgetenv`, `towupper`, `mbtowc`, `strlen`, `_initterm`, … |

The msvcrt startup functions, `RtlCaptureContext` / `RtlLookupFunctionEntry` / `RtlVirtualUnwind`, `SetUnhandledExceptionFilter` / `UnhandledExceptionFilter` / `TerminateProcess` (also used for the IHV host), `RaiseException` and the delay-load helpers (`ResolveDelayLoadedAPI`, `DelayLoadFailureHook`) are the Visual C++ DLL CRT, delay-load and `/GS` boilerplate. `Etw*TraceGuids` / `EtwTraceMessage` / `TraceMessage` are WPP software tracing.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| [WLANSVC.DLL](./wlansvc.md) | Caller of `Dot11MsmInit`; 7-pointer function table ([ACM table](#acm-function-table)) | Notifications, profiles, user data, UI requests and global parameters of the service; `Dot11WlanNicActive` through out-table entry 67; its name (`Wlansvc.dll`) is also used by `LogMsmEvent` / `MsamSoftAPUTErrorHelper` as the module of the message strings ? |
| `\\.\NativeWiFiP\{<interface GUID>}`, `\\.\NativeWiFiP` | `CreateFileW` (`GENERIC_READ \| GENERIC_WRITE`, `OPEN_EXISTING`, `FILE_FLAG_OVERLAPPED`) + `BindIoCompletionCallback` (`KOpenWSIDot11Driver`, 0x1000CA34) | The Native Wi-Fi filter of the adapter ([IOCTLs](#devices-and-ioctls), [upcalls](#upcalls)); the driver (`nwifi.sys` ?) isn't in the extracted files |
| `\DEVICE\{<interface GUID>}` | `NtOpenFile` (`OpenNdisDevice`, `OpenDevice`; access 0x0012019F = `FILE_GENERIC_READ \| FILE_GENERIC_WRITE`) | NDIS OID queries (MAC address, link speed, maximum payload, statistics) |
| `%SystemRoot%\system32\WLANExt.exe` | `CreateProcessW` (`IniDot11MsmStartIhvHostProcess`, 0x1001FDE4) | IHV extensibility host ([IHV extensibility](#ihv-extensibility)); not in the extracted files |
| IHV extensibility DLL | Registry value `ExtensibilityDLL` of the adapter's `Ndi\IHVExtensions` key (`WlanDeviceExtMatch`, 0x1000AEBC) | Loaded by `WLANExt.exe`, not by this DLL; the name is passed as the host key ? |
| [WLANSEC.DLL](./wlansec.md) | Static import; function table passed to `MSMSecInitializeAdapter` by `InitDot11MsmSecurity` (0x1000A61C) | Security of the connections: [adapter parameters](./wlansec.md#adapter-parameters), [callbacks](./wlansec.md#msm-callback-table) |
| `msxml6.dll` ? | `CoCreateInstance(CLSID_DOMDocument60 {88D96A05-F192-11D4-A65F-0040963251E5}, IID_IXMLDOMDocument2 {2933BF95-7B36-11D2-B20E-00C04F983E60})` (`XcCreateXmlDoc`, via `WpCreateXmlDoc` 0x1002F530) | Parsing of the WLAN profiles (`SelectionNamespaces` set to the WLAN profile / policy / OneX / WFD schemas) |
| 802.1X module `{687607A0-6BA1-4355-99F4-4E3D749FFB19}` (`g_Dot1xClsid`) | Data | Identifier of the OneX settings in the profiles ? |

### Exports

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 1 | `Dot11MsmDeInit` | 0x10039838 | none; returns 5023 (`ERROR_INVALID_STATE` ?) if not initialised, else `Dot11MsmShutdown(1)` (0x10038E94) |
| 2 | `Dot11MsmInit` | 0x100087A0 | `const PVOID *pAcmFuncTable` (7 pointers, copied to `gAcmFuncTable` 0x1003E220), `PVOID *pMsmFuncTable` (out, [68 pointers](#msm-function-table)); 87 (`ERROR_INVALID_PARAMETER`) for NULL, 1247 (`ERROR_ALREADY_INITIALIZED`) on a second call |
| 3 | `InitializeDll` | 0x10008BCC | `HINSTANCE`, `DWORD reason`, `PVOID`: the body of `DllMain` ([Startup](#startup)) |

### Startup

`_DllMainCRTStartup` (0x1000E4D8): CRT. `DllMain` (0x10024734) only calls `InitializeDll`: on `DLL_PROCESS_ATTACH` it initialises the globals (`InitGlobalsAtStartup`), calls `DisableThreadLibraryCalls`, keeps the instance (`ghInstance`), registers WPP with the same 7 control GUIDs as [WLANSVC.DLL](./wlansvc.md) (`Vlib`, `NwfMsm`, `Wlansvc`, `WLanDiag`, `DiagL2Sec`, `WDiagCore`, `WFDProv`), the manifest provider (`McGenEventRegister`) and the networking correlation provider (`NetTraceRegisterCorrelationProviderEx`); `DLL_PROCESS_DETACH` unregisters them.

### Dot11MsmInit (0x100087A0)

1. Checks both pointers and the initialisation state, copies the 28-byte [ACM table](#acm-function-table).
2. `Dot11MsmStartup` (0x10008FEC): `WlanStartSqmIfNeeded` (SQM session if `WinSqmIsOptedIn`), `InitGlobalsAtStartup`, `NwfMsmQueueUserWorkItemInit`, `InitDot11MsmGlobals` (locks, adapter table, timer queue), `NWFInitialize` (adapter handle table and its lock; `gbNWFDriverInit`), `MSMSecInitialize` of [WLANSEC.DLL](./wlansec.md#msmsecinitialize-0x10009f48) (`gbMsmInit`, `gbMsmSecInit`).
3. Fills the caller's table and takes a reference (`Dot11MsmReference`).

#### ACM function table

The 7 pointers given by [WLANSVC.DLL](./wlansvc.md) (`g_AcmFuncTable` there). Meaning inferred from the callers in this DLL:

| Index | Used by | Meaning |
|-------|---------|---------|
| 0 | `Dot11MsmConnPostNotification`, `VstaMgrSendNotification`, `VstaMgrSendCTN`, `Dot11MsmSecSendNotification`, `Dot11MsmSecSendIhvNotification` | Sends a notification to the service (connection, virtual station, security, IHV) |
| 1 | `Dot11MsmSecGetConnectionProfile`, `Dot11MsmSecSetConnectionProfile`, `Dot11MsmSecIhvGet/SetProfileCustomUserData`, `Dot11MsmSecIhvSetCurrentProfile` | Get the current profile ? |
| 2 | `Dot11MsmSecSetConnectionProfile`, `Dot11MsmSecIhvSetCurrentProfile` | Set the current profile ? |
| 3 | `Dot11MsmSecSetUserProfile`, `Dot11MsmSecIhvSetProfileCustomUserData` | Store user data of a profile ? |
| 4 | `Dot11MsmSecGetUserProfile`, `Dot11MsmSecIhvGetProfileCustomUserData` | Read user data of a profile ? |
| 5 | `Dot11MsmSecUIRequest` | UI request (see [Media UI requests](./wlansvc.md#media-ui-requests)) |
| 6 | `Dot11MsmSecGetGlobalParams` | Global parameters ([WLANSEC callback 21](./wlansec.md#msm-callback-table)) |

#### MSM function table

The 68 pointers written to `pMsmFuncTable`; every name has the `Dot11Msm` prefix.

| Index | Function | Index | Function |
|-------|----------|-------|----------|
| 0 | `InitAdapter` | 34 | `ReAuthenticate` |
| 1 | `DeInitAdapter` | 35 | `SetRuntimeState` |
| 2 | `RemoveAdapterFromTable` | 36 | `QueryMediaStreamingMode` |
| 3 | `GetAdapterCapabilities` | 37 | `SetMediaStreamingMode` |
| 4 | `GetAdapterMacAddress` | 38 | `IhvControl` |
| 5 | `GetSupportedAuthCipherPairs` | 39 | `SetCurrentOpMode` |
| 6 | `GetCountryOrRegionStringList` | 40 | `QueryCurrentOpMode` |
| 7 | `SetHiddenSSIDList` | 41 | `ApiQueryAPConnectionStatus` |
| 8 | `ApiPerformScanRequest` | 42 | `ApiSetAPWCNData` |
| 9 | `GetScanResults` | 43 | `ApiQueryIntfSetting` |
| 10 | `GetNetworkBssList` | 44 | `ApiSetAPSecondaryKey` |
| 11 | `ApiValidateProfile` | 45 | `SetVSTAExtensibility` |
| 12 | `ApiIsProfileCompatible` | 46 | `APDisconnectClient` |
| 13 | `ApiConnect` | 47 | `SetProfileIndex` |
| 14 | `Disconnect` | 48 | `GetCostFromScanResult` |
| 15 | `ChangeLogonSession` | 49 | `WFDDiscover` |
| 16 | `ChangePowerSetting` | 50 | `WFDGetVisibleDevices` |
| 17 | `CreateDiscoveryProfiles` | 51 | `WFDStopDiscoverDevices` |
| 18 | `DestroyDiscoveryProfiles` | 52 | `SetWFDProperty` |
| 19 | `IsUIRequestPending` | 53 | `QueryWFDProperty` |
| 20 | `QueryExtUIRequest` | 54 | `WFDInitiateGONegotiation` |
| 21 | `UIResponse` | 55 | `WFDInviteDevice` |
| 22 | `SetRadioState` | 56 | `SendIncomingWFDGroupRequestDecision` |
| 23 | `QueryRadioState` | 57 | `WFDPerformProvisionDiscovery` |
| 24 | `SetAdHocIE` | 58 | `WFDSetIncomingPacketFilter` |
| 25 | `ApiQueryChannelNumber` | 59 | `WFDStopPeerOperations` |
| 26 | `QueryAssociationAttributes` | 60 | `WFDFlushDeviceList` |
| 27 | `QueryMaximumLinkSpeed` | 61 | `WFDSetGOPeerKey` |
| 28 | `QuerySecurityAttributes` | 62 | `WFDRemoveGOPeerKey` |
| 29 | `SetInterface` | 63 | `GetPowerSaveCapabilties` |
| 30 | `QueryInterface` | 64 | `SetOffloadNetworks` |
| 31 | `QueryStatistics` | 65 | `QueryChannelNumberAndPhyType` |
| 32 | `SetNdisPortState` | 66 | `QueryMFPNegotiated` |
| 33 | `ConnectionHealthCheck` | 67 | `SetNicActiveFn` (0x1000DE74): stores `g_pDot11WlanNicActiveFn`, given to WLANSEC as [callback 25](./wlansec.md#msm-callback-table) |

### Adapter object

Allocated by `Dot11MsmInitAdapter`; the fields below are the ones passed to [WLANSEC.DLL](./wlansec.md#adapter-parameters) by `InitDot11MsmSecurity` (0x1000A61C).

| Offset | Size | Comment |
|--------|------|---------|
| 0x098 | 4 | Capability flags: bit 0 → safe mode supported ([NIC capabilities](./wlansec.md#nic-capabilities) bit 1, WLANSEC callback 23 `SafeModeEnabled`), bit 1 → NIC capabilities bit 2 |
| 0x09C | 16 | Interface GUID |
| 0x10A | 0x802 | Adapter description |
| 0x312 | 6 | MAC address |
| 0x318 | 4 | Used by `InitDot11MsmExtensibleModule` to find the device for the IHV extensibility (`WlanGetExtensibilityInfo`) ? |
| 0x324 | ? | IHV adapter context (`DeInitDot11ExtIhvAdapter`) |
| 0x498 | 4 | WLANSEC adapter handle (out parameter of `MSMSecInitializeAdapter`) |
| 0x54C | 8 | Auth / cipher pair list (station) |
| 0x550 | 4 | Operation modes; bits 0x28 → AP lists below |
| 0x574, 0x578 | 8 | Auth / cipher pair lists of the AP mode |
| 0x724 | 4 | Bit 0 → WLANSEC capability bit 4 |

### Devices and IOCTLs

All the `\\.\NativeWiFiP` requests use `FILE_DEVICE_NETWORK` (0x12); they go through `NwfDevIoctl` (0x100054FC: `NtDeviceIoControlFile` with an event and `NtWaitForSingleObject`, or `DeviceIoControl` when asked) or an inline `NtDeviceIoControlFile`. Many of the `Set` requests return an NTSTATUS in a 4-byte output buffer, converted with `RtlNtStatusToDosError`.

| Device | IOCTL | Function | Used by | Use |
|--------|-------|----------|---------|-----|
| `\DEVICE\{GUID}` | 0x0017000E | `FILE_DEVICE_PHYSICAL_NETCARD`, 3, `METHOD_OUT_DIRECT` | `NdisQueryHwAddress` | OID query: MAC address |
| `\DEVICE\{GUID}` | 0x0017003E | function 0xF, `METHOD_OUT_DIRECT` (same code as in [WLANSVC.DLL](./wlansvc.md#devices-and-ioctls)) | `NdisQueryLinkSpeed`, `NdisQueryMaximumLinkSpeed`, `NdisQueryMaxPayloadSizeByGuid` (0x1000A89C), `NdisQueryPacketStatistics` | OID queries; the maximum payload (capped to 1514, minus 18) goes to WLANSEC |

Native Wi-Fi requests on `\\.\NativeWiFiP\{GUID}` (the `Get` / `Set` prefix of the name gives the direction; the names follow the `OID_DOT11_*` they carry):

| IOCTL | Function | Access, method | Used by |
|-------|----------|----------------|---------|
| 0x0012400C | 0x003 | read, METHOD_BUFFERED | `KGetDot11OpModeCapability` |
| 0x00124054 | 0x015 | read, METHOD_BUFFERED | `GetDot11MacAddress` |
| 0x00124074 | 0x01D | read, METHOD_BUFFERED | `KGetDot11SupportedPhyTypes` |
| 0x001240E4 | 0x039 | read, METHOD_BUFFERED | `GetDot11CurrentBSSID` |
| 0x001240EC | 0x03B | read, METHOD_BUFFERED | `KGetDot11SSIDData` |
| 0x001240F0 | 0x03C | read, METHOD_BUFFERED | `KGetDot11BSSTypeData` |
| 0x00124106 | 0x041 | read, METHOD_OUT_DIRECT | `KGetDot11BSSDescriptionList` |
| 0x001241F8 | 0x07E | read, METHOD_BUFFERED | `Dot11MsmAdaptGetCurrentRssi` |
| 0x00124340 | 0x0D0 | read, METHOD_BUFFERED | `KGetDot11SupportedCountryOrRegionStringList` |
| 0x00124350 | 0x0D4 | read, METHOD_BUFFERED | `KGetDot11Statistics` |
| 0x00124360 | 0x0D8 | read, METHOD_BUFFERED | `GetDot11NICHardwarePowerState` |
| 0x00124364 | 0x0D9 | read, METHOD_BUFFERED | `KGetDot11PhyAttributes` |
| 0x00124374 | 0x0DD | read, METHOD_BUFFERED | `KGetDot11ExtAPAttributes` |
| 0x00124390 | 0x0E4 | read, METHOD_BUFFERED | `KGetDot11AuthCipherPairList` |
| 0x001244BA | 0x12E | read, METHOD_OUT_DIRECT | `KGetWFDVisibleDevices` |
| 0x001244BC | 0x12F | read, METHOD_BUFFERED | `KGetWFDInterfaceCapabilities` |
| 0x001244C0 | 0x130 | read, METHOD_BUFFERED | `KSetWFDDeviceCapability` |
| 0x001244C4 | 0x131 | read, METHOD_BUFFERED | `KSetWFDGroupOwnerCapability` |
| 0x001244C8 | 0x132 | read, METHOD_BUFFERED | `KSetWFDDeviceInfo` |
| 0x001244E6 | 0x139 | read, METHOD_OUT_DIRECT | `KGetWFDDiscoveredDevices` |
| 0x001244EC | 0x13B | read, METHOD_BUFFERED | `KSetOffloadNetworks` |
| 0x001244F4 | 0x13D | read, METHOD_BUFFERED | `KSetWFDSecondaryDeviceTypeList` |
| 0x00124504 | 0x141 | read, METHOD_BUFFERED | `GetDot11MgmtFrameProtection` |
| 0x00124516 | 0x145 | read, METHOD_OUT_DIRECT | `KStopWFDDiscoverDevices` |
| 0x00124518 | 0x146 | read, METHOD_BUFFERED | `KSetWFDEnableHrdsssDevices` |
| 0x00128018 | 0x006 | write, METHOD_BUFFERED | `KPerformDot11ScanRequestV2` |
| 0x00128020 | 0x008 | write, METHOD_BUFFERED | `KPerformDot11ResetRequest` |
| 0x001280F8 | 0x03E | write, METHOD_BUFFERED | `KSetDot11Associate` |
| 0x001280FC | 0x03F | write, METHOD_BUFFERED | `KSetDot11Disassociate` |
| 0x0012833C | 0x0CF | write, METHOD_BUFFERED | `KSetDot11PmkIdList` |
| 0x00128358 | 0x0D6 | write, METHOD_BUFFERED | `KSetDot11PMK` |
| 0x0012835C | 0x0D7 | write, METHOD_BUFFERED | `Dot11MsmAdaptFlushBssList` |
| 0x00128378 | 0x0DE | write, METHOD_BUFFERED | `SetDot11StartAPRequest` |
| 0x0012837C | 0x0DF | write, METHOD_BUFFERED | `MsamConnStopAP` |
| 0x00128380 | 0x0E0 | write, METHOD_BUFFERED | `SetDot11ExtAPMaxPeers` |
| 0x00128384 | 0x0E1 | write, METHOD_BUFFERED | `IniMsamConnSetPreferredChannels` |
| 0x00128388 | 0x0E2 | write, METHOD_BUFFERED | `SetDot11ExtAPWPSEnabled` |
| 0x0012838C | 0x0E3 | write, METHOD_BUFFERED | `KSetDot11ExtAPAdditionalIEs` |
| 0x00128394 | 0x0E5 | write, METHOD_BUFFERED | `KSetDot11ExtStaAssociationParamIEs` |
| 0x00128398 | 0x0E6 | write, METHOD_BUFFERED | `KSetDot11DataBlob` |
| 0x001284CC | 0x133 | write, METHOD_BUFFERED | `KSetWFDListenState` |
| 0x001284D0 | 0x134 | write, METHOD_BUFFERED | `KSetWFDGONegotiationRequest` |
| 0x001284D4 | 0x135 | write, METHOD_BUFFERED | `KSendWFDInvitationRequest` |
| 0x001284D8 | 0x136 | write, METHOD_BUFFERED | `KSendIncomingWFDGroupRequestDecision` |
| 0x001284E0 | 0x138 | write, METHOD_BUFFERED | `KSetWFDAdditionalIEs` |
| 0x001284E8 | 0x13A | write, METHOD_BUFFERED | `KGetDot11PowerSaveCapabilities` |
| 0x001284F0 | 0x13C | write, METHOD_BUFFERED | `KSendWFDProvisionDiscoveryRequest` |
| 0x001284F8 | 0x13E | write, METHOD_BUFFERED | `KSetWFDIncomingPacketFilter` |
| 0x001284FC | 0x13F | write, METHOD_BUFFERED | `KSetWFDGroupStartParameters` |
| 0x00128508 | 0x142 | write, METHOD_BUFFERED | `KSetWFDFlushDeviceList` |
| 0x0012850C | 0x143 | write, METHOD_BUFFERED | `KSetWFDStopPeerOperations` |
| 0x0012C010 | 0x004 | read/write, METHOD_BUFFERED | `KGetDot11CurrentOpMode`, `KSetDot11CurrentOpMode` |
| 0x0012C040 | 0x010 | read/write, METHOD_BUFFERED | `SetDot11PowerMgmtMode` |
| 0x0012C048 | 0x012 | read/write, METHOD_BUFFERED | `SetDot11BeaconPeriod` |
| 0x0012C098 | 0x026 | read/write, METHOD_BUFFERED | `SetDot11FHSSCurChannelNum` |
| 0x0012C0B0 | 0x02C | read/write, METHOD_BUFFERED | `GetDot11DSSSCurChannel`, `SetDot11DSSSCurChannel` |
| 0x0012C0E8 | 0x03A | read/write, METHOD_BUFFERED | `KSetDot11MacAddress` |
| 0x0012C118 | 0x046 | read/write, METHOD_BUFFERED | `KSetDot11SSIDData` |
| 0x0012C11C | 0x047 | read/write, METHOD_BUFFERED | `KSetDot11BSSTypeData` |
| 0x0012C130 | 0x04C | read/write, METHOD_BUFFERED | `KSetDot11AuthAlgoList` |
| 0x0012C134 | 0x04D | read/write, METHOD_BUFFERED | `KSetDot11WEPKeyEntry` |
| 0x0012C138 | 0x04E | read/write, METHOD_BUFFERED | `KSetDot11WEPKeyMappingEntry` |
| 0x0012C13C | 0x04F | read/write, METHOD_BUFFERED | `SetDot11PrivacyInvoked` |
| 0x0012C140 | 0x050 | read/write, METHOD_BUFFERED | `SetDot11WEPDefaultKeyID` |
| 0x0012C148 | 0x052 | read/write, METHOD_BUFFERED | `SetDot11ExcludeUnencrypted` |
| 0x0012C174 | 0x05D | read/write, METHOD_BUFFERED | `GetDot11OFDMCurrentFrequency`, `SetDot11OFDMCurrentFrequency` |
| 0x0012C194 | 0x065 | read/write, METHOD_BUFFERED | `KDot11NICSpecificExtension` |
| 0x0012C1D4 | 0x075 | read/write, METHOD_BUFFERED | `GetDot11NICPowerState`, `SetDot11NICPowerState` |
| 0x0012C1DC | 0x077 | read/write, METHOD_BUFFERED | `SetDot11WPAUnicastCipherAlgoList` |
| 0x0012C1E0 | 0x078 | read/write, METHOD_BUFFERED | `SetDot11WPAMulticastCipherAlgoList` |
| 0x0012C320 | 0x0C8 | read/write, METHOD_BUFFERED | `KSetDot11SecurityProvider` |
| 0x0012C324 | 0x0C9 | read/write, METHOD_BUFFERED | `SetDot11ActiveSecurityProvider` |
| 0x0012C328 | 0x0CA | read/write, METHOD_BUFFERED | `KGetDot11TableSize` |
| 0x0012C32C | 0x0CB | read/write, METHOD_BUFFERED | `KSetDot11PortState` |
| 0x0012C330 | 0x0CC | read/write, METHOD_BUFFERED | `KGetDot11AuthCipherPairList` |
| 0x0012C334 | 0x0CD | read/write, METHOD_BUFFERED | `SetDot11PhyId` |
| 0x0012C338 | 0x0CE | read/write, METHOD_BUFFERED | `KSetDot11DesiredPhyList` |
| 0x0012C348 | 0x0D2 | read/write, METHOD_BUFFERED | `KSetDot11IbssParams` |
| 0x0012C34C | 0x0D3 | read/write, METHOD_BUFFERED | `KGetDot11LongData`, `KSetDot11LongData` |
| 0x0012C368 | 0x0DA | read/write, METHOD_BUFFERED | `SetDot11SafeModeEnabled` |
| 0x0012C36C | 0x0DB | read/write, METHOD_BUFFERED | `SetDot11HiddenNetworkMode` |
| 0x0012C370 | 0x0DC | read/write, METHOD_BUFFERED | `GetDot11SafeModeImplemented` |
| 0x0012C4B4 | 0x12D | read/write, METHOD_BUFFERED | `KPerformWFDDiscover` |
| 0x0012C4DC | 0x137 | read/write, METHOD_BUFFERED | `KSetDot11WFDGroupID` |
| 0x0012C500 | 0x140 | read/write, METHOD_BUFFERED | `KSetWFDGroupJoinParameters` |

### Upcalls

`PostDot11Listener` (0x1000C94C) posts an overlapped `ReadFile` on the adapter handle; `UpcallCallback` (0x1000BD7C, run by `ThreadPoolCallback` 0x100055D4 through `BindIoCompletionCallback`) re-posts it with a larger buffer on `STATUS_BUFFER_OVERFLOW` (0x80000005), stops on `STATUS_CANCELLED`, and gives each record to `Dot11MsmSecurityPacketParser` (0x1000BEDC) before reading again. Records of type 2 / 1 are timed (`GetTickCount64`): a type 1 that comes less than 100 ms after a type 2 is delayed by a `Sleep`. The parser switches on the record type (33 cases):

| Type | Handling |
|------|----------|
| 0, 3 | Connection upcall (`Dot11MsmConnCreateUpcallEvent` + `Dot11MsmConnPostEvent`): association success / failure ? |
| 1 | Connection upcall event (`Dot11MsmConnCreateUpcallEvent`) |
| 2 | Security packet (`Dot11MsmSecProcessSecurityPacket`, 0x1001E3D0 → `MSMSecRecvPacket` / `OneXIndicatePacket`; event 20014) |
| 4, 5 | Security indications (`Dot11MsmSecReceiveIndication`, 0x1001E358 → `MSMSecRecvIndication`, [indication types](./wlansec.md#device-indications)) |
| 7 | PHY state change (`IniDot11MsmNotifyPhyStateChange`) |
| 14, 15 | AP port up / down (`Dot11MsmConvertExtAPUpcallPortup` / `…Portdown`, then connection event) |
| 17 | AP client association failure (`WlanMsmSqmHostedNetworkClientAssocFail`) |
| 22 | SQM counter (`WinSqmIncrementDWORD`) |
| 23, 32 | `Dot11MsmConnectNotifyMsmEvent` |
| 28, 29 | Activity tracing only (`EtwEx_tidActivityInfo`) |
| 30, 31 | Ignored |
| 6, 8–13, 16, 18–21, 24–27 | Handled inline (Wi-Fi Direct, link quality, port up / down, …; not detailed) |

EAPOL frames are sent with `WriteFile` on the same handle (`SendDot11SecurityPacket`, 0x10026550, for `Dot11MsmSecSendPacket` and `Dot11OneXExtSendPacket`).

### Connection state machine

Events go through `Dot11MsmConnPostEvent` (0x1003910C) and `ProcessEventEntry` (0x10035088, ETW 20006); `PerformTransitActions` (0x1002FE84, ETW 20007) runs the `FsmProc*` handlers.

States: `Disconnected`, `Configuring`, `Ihv_Configuring`, `Associating`, `Wait_For_Portup`, `Authenticating`, `Roaming`, `Connected`, `Wait_For_Disconnected`, `Reset`, and for the AP mode `AP_Disconnected`, `AP_Reset_For_Connect`, `AP_Configuring`, `AP_Started`, `AP_Stopping`, `AP_Reset_For_Disconnect`.  
Events: `Cmd_Connect`, `Cmd_Disconnect`, `Force_Disconnect`, `Upcall_Association_Success`, `Upcall_Association_Failure`, `Upcall_Port_Up`, `Upcall_Port_Down`, `Upcall_Disconnect`, `IHV_Port_Up`, `IHV_Port_Down`, `IHV_Disconnect`, `Pre_Security_Success`, `Pre_Security_Failure`, `Post_Security_Success`, `Post_Security_Failure` (and their `IHV_` variants), `Reset_Success`, `Reset_Failure`, `Timeout`.  
The 802.1X state machine of the IHV profiles (`KeyExtStateTransition`, 0x1002014C, ETW 21012) has the states `stateKeyExtEnabled`, `StartAuth`, `Authenticating`, `Authenticated`, `AuthFailed`, `StopAuth`; its port is created with `OneXCreateSupplicantPort` (`KeyExtCreateOneXPort`, 0x10020BB8).

### IHV extensibility

1. `InitDot11MsmExtensibleModule` (0x1000ACE0) calls `WlanGetExtensibilityInfo` (0x1000AD94): `DevObjGetClassDevs(GUID_DEVCLASS_NET)`, then `WlanDeviceExtMatch` (0x1000AEBC) on each device: opens the driver key (`DevObjOpenDevRegKey`), compares its `NetCfgInstanceId` with the adapter GUID (`CLSIDFromString` + `memcmp`), opens `Ndi\IHVExtensions` and reads `ExtensibilityDLL`, `UIExtensibilityCLSID`, `GroupName`, `DiagnosticsID` and `AdapterOUI` (`ReadRegistryString` with `ExpandEnvironmentStringsW`, `ReadRegistryNumber`). No such key: no extensibility (error 2 internally).
2. `OpenDot11MsmExtensibilityHost` (0x1002B43C) shares one host per name (case-insensitive compare on host +96, the string given by the caller: the extensibility DLL ?); a new one is made by `InitDot11MsmExtensibilityHost` (0x10027FE0): 616-byte object, manual-reset event (+0x50), added to the pending list.
3. `IniDot11MsmStartIhvHostProcess` (0x1001FDE4) builds `%SystemRoot%\system32\WLANExt.exe` (`_wgetenv("SystemRoot")`) and the command line `"<path> <host object address in decimal>"` (`%s %Iu`), and calls `CreateProcessW` with `CREATE_NO_WINDOW` (0x08000000); the process and thread handles are closed.
4. The host waits up to 20 s for the event. `WLANExt.exe` calls server opnum 0 `RpcDot11ExtRegisterIhvProcess` (0x1002F890) with the number from its command line: the routine impersonates the caller, finds the pending host (`Dot11MsmFindPendingInitExtensibleHostByHandle`), builds the RPC client binding back to the host (`InitDot11MsmIhvHandlerRpcClient`, 0x1002E2D8, string at host +0x58) and sets the event.
5. Client opnum 0 (`IniDot11MsmExtensibilityInitSuccess`) completes the start; events 10000 / 10001 log the result. Then each adapter is attached with client opnum 2 (`InitDot11ExtIhvAdapter`).

### RPC

#### Server (called by WLANExt.exe)

`InitGenericRPCServer` (0x1001E844): `RpcServerUseProtseqW("ncalrpc", 10)`, `RpcEpRegisterW` with the annotation `IhvExtRpcServer` (dynamic endpoint), `RpcServerRegisterIfEx(flags 0x29 = `RPC_IF_AUTOLISTEN | RPC_IF_ALLOW_SECURE_ONLY | RPC_IF_ALLOW_LOCAL_ONLY`, max calls 1234, `LocalSecurityCheckCallback`)`, `RpcServerRegisterAuthInfoW(NULL, RPC_C_AUTHN_WINNT)`. `LocalSecurityCheckCallback` (0x1002E37C) accepts only `ncalrpc` calls with authentication level 6 (`PKT_PRIVACY`) and service 10 (`WINNT`), and impersonates the client (`WLIhvImpersonateClient`, which compares the SID with the process SID ?).

Interface `{C3F42C6E-D4CC-4E5A-938B-9C5E8A5D8C2E}` version 1.0, 15 procedures:

| Opnum | Routine | Address | Use |
|-------|---------|---------|-----|
| 0 | `RpcDot11ExtRegisterIhvProcess` | 0x1002F890 | Host registration ([above](#ihv-extensibility)) |
| 1 | `RpcDot11ExtPreAssociateCompletion` | 0x1003A084 | End of the IHV pre-association (`IHV_Pre_Security_*` events) |
| 2 | `RpcDot11ExtPostAssociateCompletion` | 0x10039F98 | End of the IHV post-association (`IHV_Post_Security_*`) |
| 3 | `RpcDot11ExtSendUIRequest` | 0x10036390 | UI request of the IHV DLL |
| 4 | `RpcDot11ExtSendNotification` | 0x100362C0 | IHV notification to the service |
| 5 | `RpcDot11ExtGetProfileCustomUserData` | 0x10036468 | User data of the profile (user token from `WTSQueryUserToken`) |
| 6 | `RpcDot11ExtSetProfileCustomUserData` | 0x10036528 | Same, write |
| 7 | `RpcDot11ExtNotifyChangeState` | 0x10039E90 | Port state change (`IHV_Port_Up` / `Down`, `IHV_Disconnect` ?) |
| 8 | `RpcDot11ExtSetCurrentProfile` | 0x10037BBC | Replace the current profile |
| 9 | `RpcDot11ExtStartOneX` | 0x1003620C | Start the OS 802.1X supplicant for the IHV (`KeyExt*`) |
| 10 | `RpcDot11ExtStopOneX` | 0x10036158 | Stop it |
| 11 | `RpcDot11ExtProcessSecurityPacket` | 0x1003609C | EAPOL packet from the IHV DLL to OneX |
| 12 | `RpcDot11ExtRequestVirtualStation` | 0x1003362C | Virtual station (`VstaMgr*`) |
| 13 | `RpcDot11ExtReleaseVirtualStation` | 0x1003356C | |
| 14 | `RpcDot11ExtSetVirtualStationAPProperties` | 0x100334A4 | |

#### Client (served by WLANExt.exe)

`GetBindingHandle` (0x1002BA60): `RpcStringBindingComposeW(<object UUID string>, "ncalrpc", NULL, NULL, "Security=Impersonation Dynamic False")`, `RpcEpResolveBinding`, `RpcBindingSetOption(RPC_C_OPT_UNIQUE_BINDING, 1)`, `RpcMgmtInqServerPrincNameW(WINNT)`, `RpcBindingSetAuthInfoExW(level 6 PKT_PRIVACY, WINNT, QoS v3: mutual authentication + local hint (0x11), static identity, impersonate, expected server SID = this process's SID)`.

Interface `{98E96949-BC59-47F1-92D1-8C25B46F85C7}` version 1.0:

| Opnum | Stub | Called by | Parameters | Use |
|-------|------|-----------|------------|-----|
| 0 | `IniDot11MsmExtensibilityInitSuccess` | `InitDot11MsmExtensibilityHost` | `[in] ?`, `[out] ?` | Confirms the host start |
| 2 | `RpcDot11ExtIhvInitAdapter` | `InitDot11ExtIhvAdapter` | `[in] *`, `[in] long`, `[in] long`, `[in] handle`, `[out] long *` | Attaches an adapter to the IHV DLL |
| 3 | `DeInitDot11ExtIhvAdapter` | `DeInitDot11MsmExtensibleModule`, `InitDot11MsmExtensibleModule` | `[in] long` | Detaches it |
| 4 | `ChangeLogonSession` | `ChangeLogonSessionForAllExtHosts` | `[in] long`, `[in] *` | Logon session change |
| 5 | `RpcDot11ExtIhvIsUIRequestPending` | `Dot11ExtIhvIsUIRequestPending` | `[in] handle`, `[out] long *` | |
| 6 | `Dot11ExtIhvPerformCompatibleProfileMatch` | `Dot11MsmProfileCompatibleProfile`, `Dot11MsmProfileCreateDiscoveryProfile` | `[in] long`, 4 `[in]` structures, `[out] long *` | Is the profile compatible with the IHV adapter |
| 7 | `Dot11ExtIhvValidateProfile` | `Dot11MsmProfileValidateProfile` | `[in] long`, 3 `[in]` structures, `[out] long *` | IHV part of the profile |
| 8 | `Dot11ExtIhvPerformPreAssociate` | `FsmProcCmdConnectWhenReset` | `[in] long`, `[in] long`, 4 `[in]` structures, `[out] long *` | IHV pre-association (state `Ihv_Configuring`) |
| 9 | `Dot11ExtIhvAdapterReset` | `Dot11MsmConnDisconnectSecurity` | `[in] long` | |
| 10 | `Dot11ExtIhvCreateDiscoveryProfiles` | `Dot11MsmProfileCreateDiscoveryProfile` | `[in] long`, `[in] long`, 2 `[in]` structures, `[out]` profiles, `[out] long *` | |
| 11 | `RpcDot11ExtIhvProcessUIResponse` | `Dot11ExtIhvProcessUIResponse` | `[in] handle`, `[in] long`, `[in]` structure | |
| 12 | `Dot11ExtIhvQueryExtUIRequest` | `Dot11MsmQueryExtUIRequest` | `[in] long`, `[in] hyper`, `[out]` request | |
| 13 | `Dot11OneXExtIndicateOneXResult` | `Dot11OneXExtInitialize` | `[in] long`, `[in] hyper`, `[in]` result | 802.1X result for the IHV |
| 14 | `Dot11ExtIhvControl` | `Dot11MsmIhvControl` | `[in] long`, `[in] long`, `[in]` buffer, `[in] long`, `[in, out]` buffer, `[out] long *` | `WlanIhvControl`; the driver side is `KDot11NICSpecificExtension` (IOCTL 0x0012C194) |

Opnum 1 isn't called by this DLL. Every procedure returns a `long`.

### ETW

Provider `Microsoft-Windows-WLAN-AutoConfig` `WLANSVC_EVT_GUID` {9580D7DD-0379-4658-9870-D5BE7D52D6DE} (same as [WLANSVC.DLL](./wlansvc.md#etw)), registered by `McGenEventRegister` in `InitializeDll`, plus `Microsoft_Windows_Networking_CorrelationId` {83ED54F0-4D48-4E45-B16E-726FFD1FA4AF}.

| Event | Descriptor | Channel, level | Opcode, task | Keyword | Written by |
|-------|------------|----------------|--------------|---------|------------|
| 10000 | `ExtHostStartFailureEvtDesc` | 8, error | 0, 0 | 0x4000000000000000 | `LogExtHostStartFailure` |
| 10001 | `ExtHostStartSuccessEvtDesc` | 8, info | 0, 0 | 0x4000000000000000 | `LogExtHostEvent` (0x100220AC) |
| 10002 | `ExtHostStoppedEvtDesc` | 8, warning | 0, 0 | 0x4000000000000000 | `LogExtHostEvent` |
| 10003 | `ExtHostStoppedUnexpectedlyEvtDesc` | 8, error | 0, 0 | 0x4000000000000000 | `LogExtHostEvent` |
| 10004 | `ExtHostTimedOutEvtDesc` | 8, warning | 0, 0 | 0x4000000000000000 | `LogExtHostEvent` |
| 11000 | `MsmAssociationStartEvtDesc` | 16, info | 193, 24011 | 0x8000000000000600 | `LogMsmEvent` (0x100219F4) |
| 11001 | `MsmAssociationSuccessEvtDesc` | 16, info | 194, 24011 | 0x8000000000000600 | `LogMsmEvent` |
| 11002 | `MsmAssociationFailureEvtDesc` | 16, error | 195, 24011 | 0x8000000000000600 | `LogMsmEvent` |
| 11004 | `MsmSecurityStopEvtDesc` | 16, info | 197, 24012 | 0x8000000000000600 | `LogMsmEvent` |
| 11005 | `MsmSecuritySuccessEvtDesc` | 16, info | 198, 24012 | 0x8000000000000600 | `LogMsmEvent` |
| 11006 | `MsmSecurityFailureEvtDesc` | 16, error | 199, 24012 | 0x8000000000000600 | `LogMsmEvent` |
| 11007 | `MsmIhvSecurityStartEvtDesc` | 16, info | 0, 0 | 0x8000000000000400 | `LogMsmEvent` |
| 11008 | `MsmIhvSecuritySuccessEvtDesc` | 16, info | 201, 24013 | 0x8000000000000600 | `LogMsmEvent` |
| 11009 | `MsmIhvSecurityFailureEvtDesc` | 16, error | 202, 24013 | 0x8000000000000600 | `LogMsmEvent` |
| 11010 | `MsmSecurityStartEvtDescSp1` | 16, info | 200, 24012 | 0x8000000000000600 | `LogMsmEvent` |
| 20000 | `MSMBeginConnect` | 17, info | | 0x2000000800000020 | connect |
| 20001 | `MSMBeginDisconnect` | 17, info | | 0x2000001000000020 | `Dot11MsmDisconnect` |
| 20002 | `MSMCallPreAssociateSecurity` | 17, info | | 0x2000000000000020 | `Dot11MsmSecConfigureSetting` |
| 20003 | `MSMCallStopSecurity` | 17, info | | 0x2000002000000020 | `Dot11MsmConnDisconnectSecurity`, `FsmProcCmdConnect` |
| 20004 | `MSMConnectComplete` | 17, info | | 0x2000000800000020 | connect |
| 20005 | `MSMConnectCompletePacketReceived` | 17, info | | 0x2000002000000020 | `Dot11MsmSecurityPacketParser` |
| 20006 | `MSMFSMTraceEvent` | 17, info | | 0x2000000000000020 | `ProcessEventEntry` |
| 20007 | `MSMFSMStateTransition` | 17, info | | 0x2000000000000020 | `PerformTransitActions` |
| 20008 | `MSMIncompatiblePHY` | 17, error | | 0x2000000800000020 | `Dot11MsmProfileCompatibleProfile` |
| 20009 | `MSMLinkQualityUpdateReceived` | 17, info | | 0x2000002000000020 | `Dot11MsmSecurityPacketParser` |
| 20010 | `MSMPortDownNotification` | 17, info | | 0x2000002000000020 | `FsmProcUpcallPortDown` |
| 20011 | `MSMPortUpNotification` | 17, info | | 0x2000002000000020 | `FsmProcIhvPortUp` |
| 20012 | `MSMPostConnectSecurityComplete` | 17, info | | 0x2000002000000020 | `Dot11MsmSecIndicateSecurityResult` |
| 20013 | `MSMPostConnectSecurityFailed` | 17, error | | 0x2000002000000020 | security result |
| 20014 | `MSMSecurityPacketReceived` | 17, info | | 0x2000002000000020 | `Dot11MsmSecurityPacketParser` |
| 20015 | `MSMSecurityPreconnectComplete` | 17, info | | 0x2000002000000020 | pre-connect completion |
| 20016 | `MSMSendMSMSecurityPacket` | 17, info | | 0x2000002000000020 | `Dot11MsmSecSendPacket` |
| 20017 | `MSMSendOneXSecurityPacket` | 17, info | | 0x2000002000000020 | `Dot11OneXExtSendPacket` |
| 20018 | `MSMSetConnectSetting` | 17, info | | 0x2000000800000020 | connect |
| 20019 | `MSAMReceivePortUp` | 16, info | | 0x8001002000000180 | `MsamFsmProcUpcallPortUp` |
| 20020 | `MSAMPostSecuritySuccess` | 16, info | | 0x8001002000000180 | `MsamFsmProcPostSecuritySuccess` |
| 20021 | `MSAMPostSecurityFailure` | 16, error | | 0x8001002000000180 | soft AP |
| 20022 | `MSMBeginScan` | 17, info | | 0x2000400000000020 | scan |
| 20023 | `MSMScanComplete` | 17, info | | 0x2000400000000020 | scan |
| 21012 | `MsmSecKeyExtStateChange` | 17, info | 0, 0 | 0x2000002000000040 | `KeyExtStateTransition` |
| 21013 | `MsmSecKeyExtOneXFailure` | 17, error | 0, 0 | 0x2000002000000040 | `KeyExtOneXUpdateResult` |
| 21014 | `MsmSecKeyExtOneXSuccess` | 17, info | 0, 0 | 0x2000002000000040 | KeyExt |
| 21039 | `MsmSecUIResponseValid` | 17, info | 0, 0 | 0x200000A000000040 | UI response |

The 2xxxx events have opcode 0 / task 0 unless given. The writes are guarded by `Microsoft_Windows_WLAN_AutoConfigEnableBits`. WPP traces use the 7 control GUIDs listed in [Startup](#startup) (`NwfMsm` {D905AC1D-65E7-4242-99EA-FE66A8355DF8} for this DLL ?).

### Registry

| Key | Values | Use |
|-----|--------|-----|
| Adapter driver key (`DevObjOpenDevRegKey`) | `NetCfgInstanceId` | Matches the device with the interface GUID |
| Adapter driver key `Ndi\IHVExtensions` | `ExtensibilityDLL`, `UIExtensibilityCLSID`, `GroupName`, `DiagnosticsID`, `AdapterOUI` | [IHV extensibility](#ihv-extensibility) |
| `HKLM\SOFTWARE\Microsoft\Cryptography` | `MachineGuid` | `RegGetValueW` in `GenerateFromSelfId` (0x10022770), referenced only from data tables (0x10004878…): seed of a generated identifier ? |
