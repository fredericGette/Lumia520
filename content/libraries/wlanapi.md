## WLANAPI.DLL

Client library of the Native Wi-Fi API: applications and services use it to manage Wi-Fi interfaces, networks, profiles, the hosted network / mobile hotspot and Wi-Fi Direct.  
`WLANAPI.DLL` is a big DLL (221 184 bytes, 756 functions, with symbols). Almost every export packs its arguments and calls the WLAN AutoConfig service (`wlansvc`: [WLANSVC.DLL](./wlansvc.md)) through one of two local RPC interfaces: the full interface `winwlan` (opnums 0…111) and the low-privilege interface `winwlan_lowpriv` (opnums 0…13). The rest is done locally: notification delivery (one async RPC call kept pending per client handle), XML profile parsing and generation (MSXML 6 with the schemas of `%windir%\L2Schemas`), reason code strings, Wi-Fi Direct out-of-band pairing, and an interactive UI thread used by PLAP (pre-logon access provider) connections that shows the 802.1X / EAP dialogs requested through WNF. It also implements a COM class, `CWiFiDirectDeviceAccessCapabilityHandler`, a stub.  
It's used by [BTHSERV.DLL](./bthserv.md#wi-fi-coexistence) (delay-load: current Wi-Fi channel for the Bluetooth / Wi-Fi coexistence) and by the Connection Manager's Wi-Fi provider [wlancsp.dll](./wlancsp.md) (profiles, connect / disconnect, scans, ACM notifications), and by [WiFiConnSvc.dll](./wificonnsvc.md) (scans, radio state, notifications, credential responses), and by the GNSS engine [ngp_svc.exe](../applications/ngp_svc.md#wi-fi-scans) (scans, list of access points). The 802.1X functions come from `OneX.DLL` and the `ext-ms-win-wlan-onexui-l1-1-0` API set, the EAP functions from `eappcfg.dll` (none of them analysed). The Wi-Fi miniport below the service is [qcwlan8930.sys](../drivers/qcwlan8930.md).

Location on the phone: `C:\Windows\System32\WLANAPI.DLL` ? (extracted with `WLANSVC.DLL`, `WLANHLP.DLL`, `WLANMSM.DLL`, `WLANSEC.DLL`, `WLANUTIL.DLL`, [wlancsp.dll](./wlancsp.md), [WlanCountrySvc.exe](../applications/wlancountrysvc.md) and `WlanProxyDriver.sys`; see [WLANHLP.DLL](./wlanhlp.md), [WLANMSM.DLL](./wlanmsm.md), [WLANSVC.DLL](./wlansvc.md), [WLANSEC.DLL](./wlansec.md), [WLANUTIL.DLL](./wlanutil.md) and [WlanProxyDriver.sys](../drivers/wlanproxydriver.md), the others aren't analysed).  

### Imports

| DLL | Functions |
|-----|-----------|
| RPCRT4.dll | `NdrClientCall2`, `NdrAsyncClientCall`, `RpcAsyncInitializeHandle`, `RpcAsyncCompleteCall`, `RpcAsyncCancelCall`, `RpcAsyncGetCallStatus`, `RpcSsDestroyClientContext`, `RpcStringBindingComposeW`, `RpcBindingFromStringBindingW`, `RpcEpResolveBinding`, `RpcBindingSetOption`, `RpcMgmtInqServerPrincNameW`, `RpcBindingSetAuthInfoExW`, `RpcStringFreeW`, `RpcBindingFree`, `RpcExceptionFilter` |
| ntdll.dll | `NtQueryWnfStateData`, `RtlSubscribeWnfStateChangeNotification`, `RtlUnsubscribeWnfStateChangeNotification`, `RtlUnsubscribeWnfNotificationWaitForCompletion`, `RtlNtStatusToDosError`, `WinSqmIncrementDWORD`, `EtwRegisterTraceGuidsW`, `EtwUnregisterTraceGuids`, `EtwGetTraceEnableFlags`, `EtwGetTraceEnableLevel`, `EtwGetTraceLoggerHandle`, `EtwTraceMessage` |
| api-ms-win-service-management-l1-1-0.dll | `OpenSCManagerW`, `OpenServiceW`, `CloseServiceHandle` |
| api-ms-win-service-winsvc-l1-2-0.dll | `ControlService` |
| api-ms-win-security-base-l1-2-0.dll | `CreateWellKnownSid`, `InitializeSecurityDescriptor`, `InitializeAcl`, `AddAccessAllowedAce`, `AddAccessDeniedAce`, `SetSecurityDescriptorDacl` / `Owner` / `Group`, `GetSecurityDescriptorDacl`, `GetSecurityDescriptorLength`, `MakeSelfRelativeSD`, `GetAce`, `GetLengthSid`, `IsValidSid`, `EqualSid` |
| api-ms-win-core-sysinfo-l1-2-2.dll | `GetTickCount`, `GetVersionExW`, `GetSystemWindowsDirectoryW` |
| api-ms-win-core-kernel32-legacy-l1-1-1.dll | `WTSGetActiveConsoleSessionId` |
| api-ms-win-core-processthreads-l1-1-2.dll | `CreateThread`, `GetCurrentProcessId`, `ProcessIdToSessionId`, `GetCurrentThreadId`, `GetCurrentProcess`, `TerminateProcess` |
| api-ms-win-core-synch-l1-2-0.dll | `CreateEventW`, `SetEvent`, `ResetEvent`, `WaitForSingleObject(Ex)`, `WaitForMultipleObjectsEx`, `Sleep`, critical sections |
| api-ms-win-core-libraryloader-l1-2-0.dll | `GetModuleHandleExW`, `LoadStringW`, `FreeLibrary` |
| api-ms-win-core-heap-l1-2-0.dll, api-ms-win-core-heap-obsolete-l1-1-0.dll | `GetProcessHeap`, `HeapAlloc`, `HeapFree`, `HeapDestroy`, `LocalFree` |
| api-ms-win-core-string-l1-1-0.dll, api-ms-win-core-string-obsolete-l1-1-0.dll | `MultiByteToWideChar`, `WideCharToMultiByte`, `lstrcmpW` |
| api-ms-win-core-file-l1-2-1.dll | `CompareFileTime` |
| api-ms-win-core-apiquery-l1-1-0.dll | `ApiSetQueryApiSetPresence` |
| api-ms-win-core-handle-l1-1-0.dll | `CloseHandle` |
| api-ms-win-core-errorhandling-l1-1-2.dll | `GetLastError`, `SetLastError`, `RaiseException`, `SetUnhandledExceptionFilter`, `UnhandledExceptionFilter` |
| api-ms-win-core-delayload-l1-1-1.dll | `ResolveDelayLoadedAPI`, `DelayLoadFailureHook` |
| api-ms-win-core-rtlsupport-l1-2-0.dll | `RtlCaptureContext`, `RtlLookupFunctionEntry`, `RtlVirtualUnwind` |
| msvcrt.dll | `malloc`, `free`, `memcpy`, `memmove`, `memset`, `memcmp`, `wcslen`, `_vsnwprintf`, `_beginthreadex`, `_endthreadex`, C++ exceptions, `_initterm`, `__dllonexit`, … |
| IPHLPAPI.DLL (delay-load) | `NotifyUnicastIpAddressChange`, `CancelMibChangeNotify2`, `GetUnicastIpAddressTable`, `ConvertInterfaceGuidToLuid`, `ConvertInterfaceLuidToGuid` |
| api-ms-win-security-sddl-l1-1-0.dll (delay-load) | `ConvertStringSecurityDescriptorToSecurityDescriptorW`, `ConvertSecurityDescriptorToStringSecurityDescriptorW` |
| api-ms-win-core-com-l1-1-1.dll (delay-load) | `CoInitializeEx`, `CoUninitialize`, `CoCreateInstance` |
| OLEAUT32.dll (delay-load) | `SysAllocString`, `SysAllocStringByteLen`, `SysFreeString`, `SysStringLen`, `VariantInit`, `VariantClear`, `VariantChangeType` |
| CRYPTSP.dll (delay-load) | `CryptAcquireContextW`, `CryptGenRandom`, `CryptReleaseContext` |
| bcrypt.dll (delay-load) | `BCryptOpenAlgorithmProvider` (`SHA256`, `Microsoft Primitive Provider`), `BCryptGetProperty`, `BCryptCreateHash`, `BCryptHashData`, `BCryptFinishHash`, `BCryptDestroyHash`, `BCryptCloseAlgorithmProvider` |
| ext-ms-win-ntuser-window-l1-1-2.dll (delay-load) | `GetDesktopWindow` |
| ext-ms-win-wlan-onexui-l1-1-0.dll (delay-load) | `OneXShowUI`, `OneXShowUIFromEAPCreds` |
| OneX.DLL (delay-load) | `OneXCreateDefaultProfile`, `OneXReasonCodeToString`, `OneXFreeMemory` |
| eappcfg.dll (delay-load) | `EapHostPeerConfigXml2Blob`, `EapHostPeerConfigBlob2Xml`, `EapHostPeerCredentialsXml2Blob`, `EapHostPeerFreeMemory`, `EapHostPeerFreeErrorMemory` |

The msvcrt, rtlsupport, errorhandling (except `GetLastError` / `SetLastError`) and processthreads `GetCurrentProcess` / `TerminateProcess` imports are the Visual C++ DLL CRT startup, C++ exception and `/GS` security cookie code. The `Etw*` imports are WPP software tracing.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| RPC server of the WLAN AutoConfig service ([WLANSVC.DLL](./wlansvc.md#rpc-server)) | `RpcStringBindingComposeW("ncalrpc")` + `RpcEpResolveBinding` ([RPC](#rpc)) | Everything: interfaces, scans, connections, profiles, hosted network, Wi-Fi Direct |
| `OneX.DLL`, `ext-ms-win-wlan-onexui-l1-1-0` | Delay-load | 802.1X reason strings, default profile, EAP credential dialogs ([interactive UI](#interactive-ui-plap)) |
| `eappcfg.dll` | Delay-load | EAP configuration and credentials XML ↔ blob (`WlanSetProfileEapXmlUserData`, profile XML) |
| MSXML 6 (`CLSID_XMLSchemaCache60` {88D96A07-F192-11D4-A65F-0040963251E5}, `IID_IXMLDOMSchemaCollection` {373984C8-B845-449B-91E7-45AC83036ADE}) | `CoCreateInstance` (`XcCreateSchemaCollection`, `XcCreateXmlDoc`) | Parsing and generating profile XML ([XML profiles](#xml-profiles)) |
| `%windir%\L2Schemas\WLAN_profile_v1.xsd`, `WLAN_profile_v2.xsd`, `WLAN_policy_v1.xsd`, `OneX_v1.xsd`, `WLANAP_profile_v1.xsd`, `WFD_profile_v1.xsd` | `GetSystemWindowsDirectoryW` + `\L2Schemas\`, loaded by the MSXML schema cache (`WpCreateProfileSchemaCollection`) | Validation of the profile XML |
| `wlanapi.dll` itself | `GetModuleHandleExW` + `LoadStringW` (`ReasonCodeToString`, `AcmReasonCodeToString`) | String resources of the reason codes (`WlanReasonCodeToString`) |
| `Dnscache` service | `OpenSCManagerW` / `OpenServiceW(…, SERVICE_PAUSE_CONTINUE)` / `ControlService(SERVICE_CONTROL_PARAMCHANGE)` (`WlanSendServiceControlMessage`, from `WlanDoPlap`) | Tells the DNS client that the network changed after a PLAP connection |

No DLL is loaded with `LoadLibrary` and no process is started.

### Exports

All the exports return a Win32 error code (`DWORD`) unless noted. The public functions have the parameters documented in the Windows SDK (`wlanapi.h`, `wlanapi.h` Wi-Fi Direct `WFD*`); the decompiled argument counts match them. "Opnum" is the opnum of the `winwlan` interface called by the export (`L` = `winwlan_lowpriv`), see [RPC](#rpc).

| Ordinal | Name | Address | Parameters | Opnum |
|---------|------|---------|------------|-------|
| 126 | `WlanOpenHandle` | 0x10008B04 | `DWORD dwClientVersion, PVOID pReserved (must be NULL), PDWORD pdwNegotiatedVersion, PHANDLE phClientHandle` | 0 |
| 68 | `WlanCloseHandle` | 0x10007ADC | `HANDLE hClientHandle, PVOID pReserved` | 16 (unregister), 1 |
| 78 | `WlanEnumInterfaces` | 0x100096E8 | `HANDLE, PVOID, PWLAN_INTERFACE_INFO_LIST *` | 2 |
| 145 | `WlanSetAutoConfigParameter` | 0x1001C450 | `HANDLE, WLAN_AUTOCONF_OPCODE, DWORD dwDataSize, PVOID pData, PVOID` | 3 |
| 129 | `WlanQueryAutoConfigParameter` | 0x1001C284 | `HANDLE, WLAN_AUTOCONF_OPCODE, PVOID, PDWORD, PVOID *, PWLAN_OPCODE_VALUE_TYPE` | 4 |
| 84 | `WlanGetInterfaceCapability` | 0x1001C064 | `HANDLE, const GUID *, PVOID, PWLAN_INTERFACE_CAPABILITY *` | 5 |
| 147 | `WlanSetInterface` | 0x1001BEF4 | `HANDLE, const GUID *, WLAN_INTF_OPCODE, DWORD, const PVOID, PVOID` | 6 |
| 131 | `WlanQueryInterface` | 0x10009054 | `HANDLE, const GUID *, WLAN_INTF_OPCODE, PVOID, PDWORD, PVOID *, PWLAN_OPCODE_VALUE_TYPE` | 7 |
| 113 | `WlanIhvControl` | 0x1001BCC4 | `HANDLE, const GUID *, WLAN_IHV_CONTROL_TYPE, DWORD, PVOID, DWORD, PVOID, PDWORD` | 8 |
| 142 | `WlanScan` | 0x1001BB14 | `HANDLE, const GUID *, const PDOT11_SSID, const PWLAN_RAW_DATA pIeData, PVOID` | 9 |
| 82 | `WlanGetAvailableNetworkList` | 0x1001B8F8 | `HANDLE, const GUID *, DWORD dwFlags, PVOID, PWLAN_AVAILABLE_NETWORK_LIST *` | 10 |
| 128 | `WlanPrivateGetAvailableNetworkList` | 0x10007640 | ? (5 stack words for the RPC call) | 11 |
| 86 | `WlanGetNetworkBssList` | 0x100093B0 | `HANDLE, const GUID *, const PDOT11_SSID, DOT11_BSS_TYPE, BOOL bSecurityEnabled, PVOID, PWLAN_BSS_LIST *` | 12 |
| 69 | `WlanConnect` | 0x100201B0 | `HANDLE, const GUID *, const PWLAN_CONNECTION_PARAMETERS, PVOID`; calls `WlanConnectEx` | 14 |
| 70 | `WlanConnectEx` | 0x1001B69C | 4 arguments ? | 14 |
| 74 | `WlanDisconnect` | 0x1001B4F8 | `HANDLE, const GUID *, PVOID` | 15 |
| 137 | `WlanRegisterNotification` | 0x10007998 | `HANDLE, DWORD dwNotifSource, BOOL bIgnoreDuplicate, WLAN_NOTIFICATION_CALLBACK, PVOID pCallbackContext, PVOID pReserved (must be NULL), PDWORD pdwPrevNotifSource` | 16, 17 ([notifications](#notifications)) |
| 150 | `WlanSetProfileEapUserData` | 0x1001B31C | `HANDLE, const GUID *, LPCWSTR strProfileName, EAP_METHOD_TYPE, DWORD dwFlags, DWORD, const LPBYTE, PVOID` | 18 |
| 151 | `WlanSetProfileEapXmlUserData` | 0x10028804 | `HANDLE, const GUID *, LPCWSTR, DWORD dwFlags, LPCWSTR strEapXmlUserData, PVOID` (XML → EAP blob locally, `EapHlpGetEapBlobFromXmlUserData`) | 20, 18 |
| 148 | `WlanSetProfile` | 0x1001B130 | `HANDLE, const GUID *, DWORD dwFlags, LPCWSTR strProfileXml, LPCWSTR strAllUserProfileSecurity, BOOL bOverwrite, PVOID, DWORD *pdwReasonCode` | 19 |
| 87 | `WlanGetProfile` | 0x1001AF34 | `HANDLE, const GUID *, LPCWSTR, PVOID, LPWSTR *pstrProfileXml, DWORD *pdwFlags, DWORD *pdwGrantedAccess` | 20 |
| 73 | `WlanDeleteProfile` | 0x1001AD80 | `HANDLE, const GUID *, LPCWSTR, PVOID` | 21 |
| 140 | `WlanRenameProfile` | 0x1001ABC8 | `HANDLE, const GUID *, LPCWSTR strOldProfileName, LPCWSTR strNewProfileName, PVOID` | 22 |
| 152 | `WlanSetProfileList` | 0x1001A868 | `HANDLE, const GUID *, DWORD dwItems, LPCWSTR *strProfileNames, PVOID` | 23 |
| 153 | `WlanSetProfileListForOffload` | 0x1001AA20 | 4 arguments ? | 24 |
| 92 | `WlanGetProfileList` | 0x1001A6B4 | `HANDLE, const GUID *, PVOID, PWLAN_PROFILE_INFO_LIST *` | 25 |
| 155 | `WlanSetProfilePosition` | 0x1001A4F4 | `HANDLE, const GUID *, LPCWSTR, DWORD dwPosition, PVOID` | 26 |
| 149 | `WlanSetProfileCustomUserData` | 0x1001A324 | `HANDLE, const GUID *, LPCWSTR, DWORD dwDataSize, const PBYTE, PVOID` | 27 |
| 88 | `WlanGetProfileCustomUserData` | 0x1001A134 | `HANDLE, const GUID *, LPCWSTR, PVOID, DWORD *, PBYTE *` | 28 |
| 146 | `WlanSetFilterList` | 0x10019FD4 | `HANDLE, WLAN_FILTER_LIST_TYPE, const PDOT11_NETWORK_LIST, PVOID` | 29 |
| 83 | `WlanGetFilterList` | 0x10019E48 | `HANDLE, WLAN_FILTER_LIST_TYPE, PVOID, PDOT11_NETWORK_LIST *` | 30 |
| 156 | `WlanSetPsdIEDataList` | 0x10019CD8 | `HANDLE, LPCWSTR strFormat, const PWLAN_RAW_DATA_LIST, PVOID` | 31 |
| 141 | `WlanSaveTemporaryProfile` | 0x10019808 | `HANDLE, const GUID *, LPCWSTR strProfileName, LPCWSTR strAllUserProfileSecurity, DWORD dwFlags, BOOL bOverWrite, PVOID` | 32 |
| 118 | `WlanIsUIRequestPending` | 0x100124E0 | 3 arguments: handle ?, UI request, `BOOL *pending` | 33 |
| 158 | `WlanSetUIForwardingNetworkList` | 0x10012270 | 3 arguments ? | 34 |
| 117 | `WlanIsNetworkSuppressed` | 0x10012090 | 2 arguments ? | 35 |
| 139 | `WlanRemoveUIForwardingNetworkList` | 0x100121C0 | ? | 36 |
| 143 | `WlanSendUIResponse` | 0x1001242C | UI request, response | 38 |
| 91 | `WlanGetProfileKeyInfo` | 0x10012338 | 6 arguments ? | 39 |
| 75 | `WlanDoPlap` | 0x1002956C | ? ([PLAP](#interactive-ui-plap)) | 40 (async) |
| 132 | `WlanQueryPlapCredentials` | 0x10011E4C | 5 arguments ? | 41 |
| 67 | `WlanCancelPlap` | 0x10011D9C | ? | 42 |
| 157 | `WlanSetSecuritySettings` | 0x10019660 | `HANDLE, WLAN_SECURABLE_OBJECT, LPCWSTR strModifiedSDDL` | 43 |
| 96 | `WlanGetSecuritySettings` | 0x10019460 | `HANDLE, WLAN_SECURABLE_OBJECT, PWLAN_OPCODE_VALUE_TYPE, LPWSTR *pstrCurrentSDDL, PDWORD pdwGrantedAccess` | 44 |
| 111, 112, 98, 99, 102, 107 | `WlanHostedNetworkStartUsing`, `…StopUsing`, `…ForceStart`, `…ForceStop`, `…InitSettings`, `…RefreshSecuritySettings` | 0x1002013C, 0x100200C8, 0x10020054, 0x1001FFE0, 0x1001FF6C, 0x1001FEF8 | `HANDLE, PWLAN_HOSTED_NETWORK_REASON pFailReason, PVOID` (the decompilation shows 2) | 45 (`HostedNetworkClientOperation`, operation code ?) |
| 101 | `WlanHostedNetworkHlpQueryEverUsed` | 0x10011AE8 | ? | 46 |
| 108 | `WlanHostedNetworkSetProperty` | 0x10018F68 | `HANDLE, WLAN_HOSTED_NETWORK_OPCODE, DWORD, PVOID, PWLAN_HOSTED_NETWORK_REASON, PVOID` | 47 |
| 103 | `WlanHostedNetworkQueryProperty` | 0x10019140 | `HANDLE, WLAN_HOSTED_NETWORK_OPCODE, PDWORD, PVOID *, PWLAN_OPCODE_VALUE_TYPE, PVOID` | 48 |
| 105 | `WlanHostedNetworkQueryStatus` | 0x10018DC0 | `HANDLE, PWLAN_HOSTED_NETWORK_STATUS *, PVOID` | 49 |
| 106 | `WlanHostedNetworkQueryWCNSettings` | 0x10011C28 | 4 arguments ? | 50 |
| 110 | `WlanHostedNetworkSetWCNSettings` | 0x10011B90 | 4 arguments ? | 51 |
| 100 | `WlanHostedNetworkFreeWCNSettings` | 0x10013050 | settings (local) | – |
| 89 | `WlanGetProfileEapUserDataInfo` | 0x10011CC0 | 4 arguments ? | 52 |
| 133 | `WlanQueryPreConnectInput` | 0x10011998 | 3 arguments ? | 53 |
| 71 | `WlanConnectWithInput` | 0x10011874 | 4 arguments ? | 54 |
| 136 | `WlanRefreshConnections` | 0x100117A4 | ? | 55 |
| 115 | `WlanInternalScan` | 0x100116D0 | 4 arguments ? | 56 |
| 109 | `WlanHostedNetworkSetSecondaryKey` | 0x10018BE0 | `HANDLE, DWORD dwKeyLength, PUCHAR, BOOL bIsPassPhrase, BOOL bPersistent, PWLAN_HOSTED_NETWORK_REASON, PVOID` | 57 |
| 104 | `WlanHostedNetworkQuerySecondaryKey` | 0x10018984 | `HANDLE, PDWORD, PUCHAR *, PBOOL, PBOOL, PWLAN_HOSTED_NETWORK_REASON, PVOID` | 58 |
| 138 | `WlanRegisterVirtualStationNotification` | 0x100187E0 | `HANDLE, BOOL bRegister, PVOID` | 59 |
| 77 | `WlanEnumAllInterfaces` | 0x100115E0 | 2 arguments ? | 60 |
| 134 | `WlanQueryVirtualInterfaceType` | 0x100114D0 | 2 arguments ? | 61 |
| 172 | `WlanWfdGetPeerInfo` | 0x100113EC | 5 arguments ? | 88 |
| 171, 173, 174 | `WlanWfdGOSetWCNSettings`, `WlanWfdStartGO`, `WlanWfdStopGO` | 0x10011350, 0x100112B8, 0x10011220 | 4 arguments ? | 83, 84, 85 |
| 161 | `WlanStartAP` | 0x10022C68 | 6 arguments ? | 91, 49 |
| 162 | `WlanStopAP` | 0x10022BC0 | 4 arguments ? | 92 |
| 125 | `WlanNotifyVsIeProviderInt` | 0x10013D20 | ? | 101 |
| 154 | `WlanSetProfileMetadata` | 0x10011134 | 6 arguments ? | 102 |
| 93 | `WlanGetProfileMetadata` | 0x10011048 | 6 arguments ? | 103 |
| 169 | `WlanWcmGetProfileList` | 0x10009A78 | 4 arguments ? | 104 |
| 170 | `WlanWcmSetInterface` | 0x1000B0B8 | 4 arguments ? | 105 |
| 168 | `WlanWcmGetInterface` | 0x1000B190 | 4 arguments ? | 106 |
| 163 | `WlanStoreRadioStateOnEnteringAirPlaneMode` | 0x10010F7C | 3 arguments ? | 107 |
| 97 | `WlanGetStoredRadioState` | 0x10010EB4 | 3 arguments ? | 108 |
| 95 | `WlanGetRadioInformation` | 0x10010DE8 | 3 arguments ? | 109 |
| 90 | `WlanGetProfileIndex` | 0x10010D1C | 3 arguments ? | 110 |
| 85 | `WlanGetMFPNegotiated` | 0x10010C5C | 4 arguments ? | 111 |
| 122 | `WlanLowPrivOpenHandle` | 0x10016C1C | like `WlanOpenHandle` | L0 |
| 119 | `WlanLowPrivCloseHandle` | 0x100186AC | handle | L1 |
| 124 | `WlanLowPrivSetInterface` | 0x10018540 | 5 arguments ? | L4 |
| 123 | `WlanLowPrivQueryInterface` | 0x1001839C | 6 arguments ? | L5 |
| 120 | `WlanLowPrivEnumInterfaces` | 0x1001820C | 2 arguments ? | L6 |
| 121 | `WlanLowPrivFreeMemory` | 0x1000EBF4 | `PVOID` (same code as `WFDFreeMemoryInt`) | – |
| 4 | `QueryNetconStatus` | 0x100218E8 | `const GUID *pInterfaceGuid ?, NETCON_STATUS *` | 0, 7, 1 |
| 5 | `QueryNetconVirtualCharacteristic` | 0x10014698 | 4 arguments ? | 61 |
| 130 | `WlanQueryCreateAllUserProfileRestricted` | 0x100215D0 | `BOOL *, ?` | 0, 44, 1 |
| 144 | `WlanSetAllUserProfileRestricted` | 0x10021804 | `BOOL` | 0, 43, 1 |
| 165 | `WlanTryUpgradeCurrentConnectionAuthCipher` | 0x10028E14 | ? | 7, 12, 10, 25, 19, 26 |
| 166 | `WlanUpdateProfileWithAuthCipher` | 0x10028668 | ? (local XML) | – |
| 81, 127, 94 | `WlanGenerateProfileXmlBasicSettings`, `WlanParseProfileXmlBasicSettings`, `WlanGetProfileSsidList` | 0x10027D0C, 0x100284D4, 0x1002834C | ? (local, [XML profiles](#xml-profiles)) | – |
| 76 | `WlanDoesBssMatchSecurity` | 0x1001EE3C | 4 arguments ? (local) | – |
| 79 | `WlanExtractPsdIEDataList` | 0x100199E0 | `HANDLE ?, DWORD dwIeDataSize, const PBYTE pRawIeData, LPCWSTR strFormat, PVOID, PWLAN_RAW_DATA_LIST *` (local) | – |
| 135 | `WlanReasonCodeToString` | 0x10013000 | `DWORD dwReasonCode, DWORD dwBufferSize, PWCHAR pStringBuffer, PVOID pReserved (must be NULL)` (local, [reason codes](#reason-codes)) | – |
| 159 | `WlanSignalValueToBar` | 0x1000D734 | `ULONG quality` → bars: 0 → 0, 1…99 → `5 * q / 100 + 1`, ≥ 100 → 5 | – |
| 160, 167, 164 | `WlanSsidToDisplayName`, `WlanUtf8SsidToDisplayName`, `WlanStringToSsid` | 0x100156D8, 0x100155B0, 0x1000D7C8 | SSID ↔ string conversions (local) | – |
| 116 | `WlanIsActiveConsoleUser` | 0x1000D760 | none; `ProcessIdToSessionId(GetCurrentProcessId())` compared with `WTSGetActiveConsoleSessionId()`, and `GetVersionExW` | – |
| 66 | `WlanAllocateMemory` | 0x1000EF18 | `DWORD dwMemorySize` → `PVOID` (`HeapAlloc` of the process heap) | – |
| 80 | `WlanFreeMemory` | 0x10009A20 | `PVOID` (`HeapFree`) | – |
| 114, 72 | `WlanInitPlapParams`, `WlanDeinitPlapParams` | 0x1000DF0C, 0x1000DEF4 | `PLAP_UI_PARAMS *` / none: set / clear the global `g_pPlapUIParams` | – |
| 3 | `DllGetClassObject` | 0x100127DC | `REFCLSID, REFIID, LPVOID *` ([COM](#com)) | – |
| 2 | `DllCanUnloadNow` | 0x1000D0D4 | none; `S_OK` when the object count is 0 | – |

`WlanIsActiveConsoleUser`, `WlanSignalValueToBar`, `WlanSsidToDisplayName`, `WlanStringToSsid` and `WlanUtf8SsidToDisplayName` are also exported by [WLANUTIL.DLL](./wlanutil.md), as forwarders to these functions. [WLANHLP.DLL](./wlanhlp.md#exports) forwards 110 others (the non-SDK functions: PLAP, UI, WCN, metadata, radio state, WCM, low-privilege and `…Int` Wi-Fi Direct).

The Wi-Fi Direct exports are thin wrappers of `…Lib` functions that make the RPC call; the `…Int` and plain names often share the same address:

| Ordinal | Name | Address | Opnum |
|---------|------|---------|-------|
| 21 | `WFDDiscoverDevicesInt` | 0x100202F8 | 62 |
| 29 | `WFDGetVisibleDevicesInt` | 0x100202E8 | 63 |
| 63 | `WFDStopDiscoverDevicesInt` | 0x100202D8 | 64 |
| 41, 42 | `WFDOpenHandle`, `WFDOpenHandleInt` | 0x1000A338 | 65 (and 1 to close on failure) |
| 12, 13 | `WFDCloseHandle`, `WFDCloseHandleInt` | 0x10020308 | 1 |
| 54 | `WFDRegisterNotificationInt` | 0x1000A318 | 16, 17 (`WFDRegisterNotificationInternal(…, 0)`) |
| 53 | `WFDQueryPropertyInt` | 0x100202C8 | 66 |
| 56 | `WFDSetPropertyInt` | 0x100202B8 | 67 |
| 57 | `WFDSetSecondaryDeviceTypeListInt` | 0x100202A8 | 68 |
| 47 | `WFDPairEnumerateCeremoniesInt` | 0x100262F8 | 69 |
| 48 | `WFDPairSelectCeremonyInt` | 0x10023008 | 70 |
| 49, 50 | `WFDPairWithDeviceAndOpenSessionExInt`, `WFDPairWithDeviceAndOpenSessionInt` | 0x10022FC0, 0x10022FE4 | 71 |
| 46 | `WFDPairCancelInt` | 0x10022FB0 | 72 |
| 45 | `WFDPairCancelByDeviceAddressInt` | 0x10020288 | 73 |
| 60, 61 | `WFDStartOpenSession`, `WFDStartOpenSessionInt` | 0x100262D8, 0x100262B8 | 74 (async) |
| 1 | `WFDGetSessionEndpointPairsInt` | 0x10022F90 | 75 |
| 18 | `WFDConfigureFirewallForSessionInt` | 0x10022F80 | 76 |
| 10, 11 | `WFDCancelOpenSession`, `WFDCancelOpenSessionInt` | 0x10022FA0 | 77 |
| 16, 17 | `WFDCloseSession`, `WFDCloseSessionInt` | 0x10023018 | 78 |
| 23 | `WFDForceDisconnectInt` | 0x10020278 | 79 |
| 24 | `WFDForceDisconnectLegacyPeerInt` | 0x10020268 | 80 |
| 7 | `WFDAcceptGroupRequestAndOpenSessionInt` | 0x10026310 | 81 |
| 20 | `WFDDeclineGroupRequestInt` | 0x10020298 | 82 |
| 6 | `WFDAcceptConnectRequestAndOpenSessionInt` | 0x10026298 | 86 |
| 19 | `WFDDeclineConnectRequestInt` | 0x10020258 | 87 |
| 26 | `WFDGetDefaultGroupProfileInt` | 0x10013D8C | 89 |
| 28 | `WFDGetProfileKeyInfoInt` | 0x10013D78 | 90 |
| 62 | `WFDStartUsingGroupInt` | 0x10020248 | 91 |
| 64 | `WFDStopUsingGroupInt` | 0x10020238 | 92 |
| 44 | `WFDOpenLegacySessionInt` | 0x10020228 | 93 (`WFDOpenLegacySessionWithProfileLib`) |
| 14 | `WFDCloseLegacySessionInt` | 0x10020218 | 94 |
| 30 | `WFDIsInterfaceWiFiDirect` | 0x10010B64 | 95 |
| 31 | `WFDIsWiFiDirectRunningOnWiFiAdapter` | 0x10010AA4 | 96 |
| 55 | `WFDSetAdditionalIEsInt` | 0x10013D48 | 97 |
| 65 | `WFDUpdateDeviceVisibility` | 0x10013D58 | 98 |
| 43 | `WFDOpenLegacySession` | 0x10026288 | 99 |
| 22 | `WFDFlushVisibleDeviceListInt` | 0x100201F8 | 100 |
| 38 | `WFDLowPrivOpenHandleInt` | 0x1001E550 | L8 |
| 33 | `WFDLowPrivCloseHandleInt` | 0x10020208 | L1 |
| 39 | `WFDLowPrivRegisterNotificationInt` | 0x10023028 | L2, L3 (`WFDRegisterNotificationInternal(…, 1)`) |
| 37 | `WFDLowPrivIsWfdSupportedInt` | 0x10013D68 | L7 |
| 40 | `WFDLowPrivStartOpenSessionByInterfaceIdInt` | 0x10026270 | L9 (async) |
| 32 | `WFDLowPrivCancelOpenSessionInt` | 0x10022F70 | L10 |
| 34 | `WFDLowPrivCloseSessionInt` | 0x10022F60 | L11 |
| 36 | `WFDLowPrivGetSessionEndpointPairsInt` | 0x10022F50 | L12 |
| 35 | `WFDLowPrivConfigureFirewallForSessionInt` | 0x10022F40 | L13 |
| 25 | `WFDFreeMemoryInt` | 0x1000EBF4 | – (`FreeWLMem`) |
| 52 | `WFDParseProfileXmlInt` | 0x100281E8 | – (`WpParseWfdProfileXml`) |
| 51 | `WFDParseOOBBlob` | 0x1002259C | – (`DWORD size, const BYTE *blob, WFD_OOB_BLOB_DATA *`) |
| 27 | `WFDGetOOBBlob` | 0x10025D18 | – |
| 58 | `WFDStartConnectorPairWithOOB` | 0x100279CC | 69, 70, 72, 74 (thread `wfdStartConnectorPairWithOobThreadProc`) |
| 59 | `WFDStartListenerPairWithOOB` | 0x10027678 | 74, 81 (thread `ListenerWorkerThreadProc`) |
| 8 | `WFDCancelConnectorPairWithOOB` | 0x100248DC | 72, 77 |
| 9 | `WFDCancelListenerPairWithOOB` | 0x10024718 | 77 |
| 15 | `WFDCloseOOBPairingSession` | 0x1001FD8C | 78 (`WFDOOBClientDestroyContext`) |

### Client handles

`WlanOpenHandle` (0x10008B04):

1. Returns `ERROR_INVALID_PARAMETER` (87) if `pReserved` isn't NULL or an output pointer is NULL.
2. RPC opnum 0 on the global binding `g_strBinding` returns the server context handle and the negotiated version. On failure, the error goes through `ServiceStatus` (0x100085F0), which turns `RPC_S_INVALID_BINDING` (1702), `RPC_S_UNKNOWN_IF` (1717), `RPC_S_CALL_FAILED_DNE` (1726) and `EPT_S_NOT_REGISTERED` (1753) into `ERROR_SERVICE_NOT_ACTIVE` (1062): this is the error seen when `wlansvc` isn't running.
3. `ClientCreateContext` (0x10008E54) allocates the 132-byte client context below (`RpcAsyncInitializeHandle`, `CreateEventW`, critical section), with `ClientRpcCallback` as async completion routine.
4. The context is inserted in the global handle table `g_hHandleTable` (created by `DllMain`) with the tag 0x434C4E54 (`CLNT`) and `ClientDestroyContext` as destructor; the returned `HANDLE` is the table handle, not a pointer. On failure, opnum 1 closes the server handle.

Client context (`ClientCreateContext`):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | RPC context handle (from opnum 0) |
| 0x04 | 4 | Client `HANDLE` (handle table) |
| 0x08 | 4 | Negotiated version |
| 0x0C | 4 | Notification callback (`WlanRegisterNotification`) |
| 0x10 | 4 | Callback context |
| 0x14 | 0x44 | `RPC_ASYNC_STATE` of the pending opnum 17 (`RpcAsyncInitializeHandle`), whose fields below are set by `WlanOpenHandle` / `ClientRegisterNotification` |
| 0x28 | 4 | `UserInfo`: pointer to the context itself |
| 0x34 | 4 | `NotificationType` = 2 (`RpcNotificationTypeApc`) |
| 0x38 | 4 | `NotificationRoutine` = `ClientRpcCallback` |
| 0x3C | 4 | `hThread`: the notification thread (APC target) |
| 0x58 | 4 | Async call pending |
| 0x5C | 4 | ? (reset when the thread starts) |
| 0x60 | 4 | Notification data returned by opnum 17 (freed before the next call) |
| 0x64 | 0x18 | Critical section |
| 0x7C | 4 | Stop event |
| 0x80 | 4 | Handle of the notification thread |

The other exports find the context with `HtReferenceHandleWithTag(g_hHandleTable, h, 'CLNT', …)` and release it with `HtDereferenceHandleWithTag`.

### Notifications

`WlanRegisterNotification` (0x10007998) rejects a non-NULL `pReserved` and a callback-less registration with a non-zero source mask (87); `dwNotifSource` must fit in 16 bits. It unregisters the previous registration (`ClientUnregisterNotification`, opnum 16) and, if the new mask isn't 0, calls `ClientRegisterNotification` (0x100081D0):

1. Starts the notification thread `NotificationApcThreadProc` (`CreateThread`) if there is none; the async calls complete on it by APC.
2. Opnum 16 registers the notification sources with the service.
3. Stores the callback and its context, then `ClientGetNotification` (0x10008498) issues the asynchronous opnum 17 (`NdrAsyncClientCall`), which completes when the service has a notification.

`ClientRpcCallback` (0x1000861C) runs when opnum 17 completes: it gets the result (`RpcAsyncCompleteCall`), converts the MSM notification data to the version 2 layout when needed (`WvConvertMsmNotificationDataToV2`), copies the `WLAN_NOTIFICATION_DATA` (0x240-byte copy, profile name with `StringCopyWorkerW`), calls the client callback, and issues opnum 17 again. The Wi-Fi Direct notifications use the same scheme (`wfdClientRegisterNotification` / `wfdClientGetNotification` / `wfdClientRpcCallback`), with opnums 16/17 or L2/L3 for the low-privilege handles.

[BTHSERV.DLL](./bthserv.md#wi-fi-coexistence) registers this way for the ACM / MSM notifications and reads `wlan_intf_opcode_channel_number` with `WlanQueryInterface`.

### Interactive UI (PLAP)

`WlanDoPlap` (0x1002956C) connects to a network before logon (PLAP, pre-logon access provider) and shows the 802.1X dialogs on the way:

1. Creates its events and starts the UI thread (`WlanHlpInitializeInteractiveUI`, 0x10028C5C: named events `UIFinishEvent` (manual reset) and `UIRequestEvent`, a request queue `CLockedUIRequestQueue`, a `CWlanSSODialogSink` (`CreateObject`, with the parent window), then `_beginthreadex(RunInteractiveUIThread)`).
2. Watches the IP addresses (`NotifyUnicastIpAddressChange` → `WlanIPAddressChangeCallback`).
3. Asynchronous RPC opnum 40 (`RpcAsyncDoPlap`) and a wait loop (`WaitForMultipleObjectsEx`, 100 ms; timeouts of 10 s, 600 s (0x927C0 ms), 6 s; `GetTickCount`) until the connection, the IP address (`GetAdapterConnectivity`) or a cancel (`RpcAsyncCancelCall`).
4. When the connection is done, `WlanSendServiceControlMessage` sends `SERVICE_CONTROL_PARAMCHANGE` to the `Dnscache` service.
5. Cleanup: `CancelMibChangeNotify2`, `WlanHlpDeInitializeInteractiveUI`, `CloseHandle`.

`RunInteractiveUIThread` (0x1002805C) calls `CoInitializeEx(COINIT_DISABLE_OLE1DDE)`, subscribes to the UI request WNF states (`StartSubscribeWnfUiRequest`, see [WNF states](#wnf-states)) and waits on `UIRequestEvent` / `UIFinishEvent`. Each request is shown by `BatchProcessUIRequests` → `CInteractiveUIRequest::DisplayInteractiveUI` (0x1001475C):

1. Returns `ERROR_NOT_SUPPORTED` (50) if the API set `ext-ms-win-wlan-onexui-l1-1-0` isn't present (`IsIsImmersiveProcessPresent`, `ApiSetQueryApiSetPresence`, result cached).
2. Unless the request type (request +0x2BC) is 4 (PLAP), checks that the service still waits for it (opnum 33).
3. `OneXShowUIFromEAPCreds`, then `OneXShowUI` if that fails, with the parent window (the desktop window by default, `GetDesktopWindow`).
4. Sends the user's answer with opnum 38 (`WlanSendUIResponse`), type 3, and clears the buffer.

### WNF states

| Name | Owner, sequence | Data | Action |
|------|-----------------|------|--------|
| 0x41941B20A3BC0875 `WNF_MUR_MEDIA_UI_REQUEST_WLAN` (`CMediaUiRequestSubscriber` constructor, 0x10021FEC; published by [WLANSVC.DLL](./wlansvc.md#wnf-states)) | `MUR`, 1 | Up to 0x1000 bytes: n × 32-byte entries (below) | Queried (`NtQueryWnfStateData`) then subscribed by `CMediaUiRequestSubscriber::Subscribe` (0x10027484), callback `InterfaceMappingCallback` (0x10026768) |
| Per-interface states, named in the mapping state | temporary names created by [WLANSVC.DLL](./wlansvc.md#wnf-states) | Session ID + UI request (below) | Queried and subscribed by `AddInterfaceStateSubscription` (0x10025F90), callback `UiRequestStateCallbackWrapper` (0x1001F084) → `CWlanSSODialogSink::WnfMediaUiRequestCallback` (0x10025C00) |

Mapping state entry (the data size must be a non-zero multiple of 32):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 16 | Interface GUID ? (a null GUID ends the list) |
| 0x10 | 8 | WNF state name of the interface's UI requests |
| 0x18 | 8 | `FILETIME`: only the entries newer than the last one seen are subscribed (`CompareFileTime`) |

Per-interface UI request state:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Session ID of the target client, or 0xFFFFFFFF for any; compared with `ProcessIdToSessionId(GetCurrentProcessId())` |
| 0x04 | 4 | Size of the block from here (0x28 + request size), set by [WLANSVC.DLL](./wlansvc.md#media-ui-requests) |
| 0x08 | 16 | GUID of the request (kept in the `CInteractiveUIRequest`) |
| 0x18 | 16 | GUID (logged): always {348C9CFF-CB90-4024-AE22-F17259A3934B} when published by [WLANSVC.DLL](./wlansvc.md#media-ui-requests) |
| 0x28 | 4 | Size of the request |
| 0x2C | n | UI request, copied in a BSTR (`SysAllocStringByteLen`) and queued (`DispatchMediaUiRequest`). Checked fields: +0x284 = 2 and +0x298 = 4 together are rejected, +0x2BC = request type (1, 2, 3 or 4 = PLAP), +0x44 = size of the EAP data |

An empty buffer on a per-interface state removes its subscription. The states (the mapping state and one temporary state per interface) are created and published by the WLAN service, [WLANSVC.DLL](./wlansvc.md#media-ui-requests).

### RPC

Binding (`STRING_BINDING_HANDLE_bind`, 0x10007348, and `LOWPRIV_STRING_BINDING_HANDLE_bind`, 0x10014D6C):

1. `RpcStringBindingComposeW(NULL, L"ncalrpc", NULL, NULL, L"Security=Impersonation Dynamic False")`, `RpcBindingFromStringBindingW`.
2. `RpcEpResolveBinding` with the interface: the endpoint is dynamic, registered by the service in the endpoint mapper.
3. `RpcBindingSetOption(RPC_C_OPT_UNIQUE_BINDING, 1)`.
4. `RpcMgmtInqServerPrincNameW(RPC_C_AUTHN_WINNT)`, then `RpcBindingSetAuthInfoExW(principal, RPC_C_AUTHN_LEVEL_PKT_PRIVACY, RPC_C_AUTHN_WINNT, …)` with an `RPC_SECURITY_QOS_V3`: capabilities `MUTUAL_AUTH | LOCAL_MA_HINT` (0x11), static identity tracking, `RPC_C_IMP_LEVEL_IMPERSONATE`, and the server SID = `CreateWellKnownSid(WinLocalSystemSid)` (22): the server must run as LocalSystem.

Interfaces:

- `winwlan` `{266F33B4-C7C1-4BD1-8F52-DDB8F2214EA9}` version 1.0 (`winwlan_StubDesc`).
- `winwlan_lowpriv` `{266F33B4-C7C1-4BD1-8F52-DDB8F2214EB0}` version 1.0 (`winwlan_lowpriv_StubDesc`).

All the calls are `NdrClientCall2`, except opnums 17, 40, 74, L3 and L9 (`NdrAsyncClientCall`). The opnum → export mapping is in the [Exports](#exports) tables; the stubs not exported:

| Opnum | Stub | Called by | Use |
|-------|------|-----------|-----|
| 1 | `RpcCloseHandle` (0x1000E2A0) | `WlanCloseHandle`, `WlanOpenHandle`, `WFDOpenHandleLib`, `WFDCloseHandleLib`, `WlanLowPrivOpenHandle` | Closes the server context handle |
| 12 | `RpcGetNetworkBssList` (0x1000E264) | `WlanGetNetworkBssList` | |
| 16 | `ClientRegisterNotification` / `ClientUnregisterNotification` / `RpcRegisterNotification` (0x1000B068) | `WlanRegisterNotification`, `WlanCloseHandle`, `wfdClient(Un)RegisterNotification` | Notification sources |
| 17 | `ClientGetNotification` (0x10008498), `ClientRpcCallback`, `RpcAsyncGetNotification` (0x1000B090) | notification code | Pending call returning the next notification |
| 18 | `RpcSetProfileEapUserData` (0x1000E214) | `WlanSetProfileEapUserData`, `WlanSetProfileEapXmlUserData` | |
| 20 | `RpcGetProfile` (0x1000E1DC) | `WlanGetProfile`, `WlanSetProfileEapXmlUserData` | |
| 40 | `RpcAsyncDoPlap` (0x1000E1A0) | `WlanDoPlap` | |
| 45 | `HostedNetworkClientOperation` (0x10019304) | the six hosted network start / stop exports | |
| 50, 51 | `RpcHostedNetworkQueryWCNSettings` / `RpcHostedNetworkSetWCNSettings` | `WlanHostedNetworkQuery/SetWCNSettings` | |
| 54 | `RpcConnectWithInput` (0x1000E120) | `WlanConnectWithInput` | |
| 66 | `RpcWFDQueryProperty` (0x1000E0F0) | `WFDQueryPropertyLib` | |
| 83, 84, 85 | `RpcWFDSetWCNSettings`, `RpcWFDStartGO`, `RpcWFDStopGO` | `WlanWfdGOSetWCNSettings`, `WlanWfdStartGO`, `WlanWfdStopGO` | Wi-Fi Direct group owner |
| 96 | `RpcIsWiFiDirectRunningOnWiFiAdapter` (0x1000E02C) | `WFDIsWiFiDirectRunningOnWiFiAdapter` | |
| L1, L2, L3, L5 | `RpcLowPrivCloseHandle`, `RpcLowPrivRegisterNotification`, `RpcLowPrivAsyncGetNotification`, `RpcLowPrivQueryInterface` | low-privilege exports | |

Opnums 13 (`RpcConnect`) and 37 (`RpcQueryExtUIRequest`) of `winwlan` aren't called by this DLL. The server routine of every opnum is listed in [WLANSVC.DLL](./wlansvc.md#rpc-server).

### XML profiles

The profile functions (`WlanParseProfileXmlBasicSettings`, `WlanGenerateProfileXmlBasicSettings`, `WlanGetProfileSsidList`, `WlanUpdateProfileWithAuthCipher`, `WFDParseProfileXmlInt`, `WlanSetProfileEapXmlUserData`) work locally on the XML with MSXML 6. `WpCreateXmlDoc` (0x100242F0) creates the document with the selection namespaces `WLANProfile`, `WLANProfileV2`, `WLANPolicy` (v1…v4), `LANProfile`, `LANPolicy`, `OneX`, the EAP property namespaces, `WLANAPProfile` and `WFDProfile`, and validates it with the schema collection built by `WpCreateProfileSchemaCollection` (0x1002265C) from `%windir%\L2Schemas\`:

| Namespace | Schema |
|-----------|--------|
| `http://www.microsoft.com/networking/WLAN/profile/v1` | `WLAN_profile_v1.xsd` |
| `http://www.microsoft.com/networking/WLAN/profile/v2` | `WLAN_profile_v2.xsd` |
| `http://www.microsoft.com/networking/WLAN/policy/v1` | `WLAN_policy_v1.xsd` |
| `http://www.microsoft.com/networking/OneX/v1` | `OneX_v1.xsd` |
| `http://www.microsoft.com/networking/WLANAP/profile/v1` | `WLANAP_profile_v1.xsd` |
| `http://www.microsoft.com/networking/WiFiDirect/profile/v1` | `WFD_profile_v1.xsd` |

The elements read are those of the public WLAN profile schema (`name`, `SSIDConfig`, `SSID`/`hex`/`name`, `SSIDBinaryList`, `SSIDPrefix`, `nonBroadcast`, `connectionType`, `connectionMode`, `autoSwitch`, `MSM/connectivity/phyType`, `MSM/security/authEncryption/{authentication, encryption, useOneX, FIPSMode}`, `sharedKey/{keyType, protected, keyMaterial}`, `keyIndex`, `PMKCacheMode`, `PMKCacheTTL`, `PMKCacheSize`, `preAuthMode`, `preAuthThrottle`, `IHV/OUIHeader`), the hosted network profile (`WLANAPProfile`: `maxNumberOfClients`, `phyConfig`, `preferredChannel`, …), the Wi-Fi Direct profile (`WFDProfile`: `groupID`, `deviceAddress`, `SSID`, `groupKey`, `legacyKey`, `localSettings/role` = `Client` / `GroupOwner`, `groupName`, `persistent`; SSID prefix `DIRECT-`) and the 802.1X settings (`OneX`: `cacheUserData`, `heldPeriod`, `authPeriod`, `startPeriod`, `maxStart`, `maxAuthFailures`, `supplicantMode`, `authMode` = `machineOrUser` / `machine` / `user` / `guest`, `singleSignOn/{type (preLogon, postLogon), maxDelay, allowAdditionalDialogs, maxDelayWithAdditionalDialogs, userBasedVirtualLan}`, `EAPConfig`).

### Reason codes

`WlanReasonCodeToString` (0x10013000) rejects a non-NULL `pReserved` (87) and calls `ReasonCodeToString` (0x1000E938), which returns 87 for a NULL or empty buffer. The codes 0x50000…0x5FFFF (802.1X) go to `OneXReasonCodeToString` (OneX.DLL); the others are loaded from the string resources of `wlanapi.dll` (`GetModuleHandleExW(L"wlanapi.dll")`, `AcmReasonCodeToString` → `LoadStringW` with a table at 0x10004618), then `FreeLibrary`.

### COM

`DllGetClassObject` only knows the CLSID `{BB80E1F9-88D9-4F4A-9522-E99B4E796D75}` (`CWiFiDirectDeviceAccessCapabilityHandler`; other CLSIDs return `CLASS_E_CLASSNOTAVAILABLE`). The class factory (`CClassFactory`) refuses aggregation and creates the object for the IID `{CFF8BBA0-33BA-40A2-923E-8696EB28ED98}` only (a capability handler interface, with a `CheckDeviceId(IXMLDOMElement *, LPCWSTR, LPWSTR *, CapabilityHandlerCheckError *)` method). `CheckDeviceId` (0x1000C514) always returns `E_NOTIMPL` (0x80004001). The object count (`dword_1002E780`) drives `DllCanUnloadNow`.  
Resource `REGISTRY` 100 is an ATL registrar script for another class, `WlanHlp.WlanSSODialogSink` (CLSID `{20681160-0CED-4040-A88C-A3618CD829E9}`, `InprocServer32` = `%MODULE%`, apartment), the same as in [WLANHLP.DLL](./wlanhlp.md#com); `DllGetClassObject` doesn't serve that CLSID, and `CWlanSSODialogSink` is only created internally by the [interactive UI](#interactive-ui-plap).

### Startup

`_DllMainCRTStartup` (0x1000B93C): `__security_init_cookie` on `DLL_PROCESS_ATTACH`, then the CRT (`__DllMainCRTStartup`, 0x1000B648) and `DllMain`.  
`DllMain` (0x1001EB04), `DLL_PROCESS_ATTACH`: `ATL::CComModule::Init`, `HtCreateHandleTable` (fails the load if it fails), `WFDOOBInitializeGlobalState`, then the WPP registration (`WPP_INIT_CONTROL_ARRAY`, `WPP_INIT_GUID_ARRAY`, `WppInitUm`). `DLL_PROCESS_DETACH`: `HtDestroyHandleTable`, `WFDOOBDeInitializeGlobalState`, `WppCleanupUm`, `ATL::CComModule::Term`.

### ETW

WPP software tracing: `WppInitUm` (0x10009ED4) registers each control GUID with `EtwRegisterTraceGuidsW` (callback `WppControlCallback`).

| Control GUID | Name |
|--------------|------|
| {9CC9BEB7-9D24-47C7-8F9D-CCC9DCAC29EB} | `WFDProv` |
| {637A0F36-DFF5-4B2F-83DD-B106C1C725E2} | `WDiagCore` |
| {2E8D9EC5-A712-48C4-8CE0-631EB0C1CD65} | `DiagL2Sec` |
| {6DA4DDCA-0901-4BAE-9AD4-7E6030BAB531} | `WLanDiag` |
| {0C5A3172-2248-44FD-B9A6-8389CB1DC56A} | `Wlansvc` |
| {D905AC1D-65E7-4242-99EA-FE66A8355DF8} | `NwfMsm` |
| {F860141E-94E0-418E-A8A6-2321623C3018} | `Vlib` |

### Named objects

| Name | Type | Created by |
|------|------|------------|
| `UIFinishEvent` | Event, manual reset | `WlanHlpInitializeInteractiveUI` |
| `UIRequestEvent` | Event, auto reset | `WlanHlpInitializeInteractiveUI` |
