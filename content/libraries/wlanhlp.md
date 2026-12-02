## WLANHLP.DLL

Windows Wireless LAN 802.11 Client Side Helper API (version resource: `6.3.9651.0 (winbluephone_gdr1.150113-1731)`).  
`WLANHLP.DLL` contains no code: it's a 16 384-byte forwarder DLL (one 7 860-byte `.text` section holding the debug and export directories, plus a `.rsrc` section), whose 110 exports all forward to [WLANAPI.DLL](./wlanapi.md#exports). The exports are the private / internal half of the Native Wi-Fi client API: PLAP and interactive UI, hosted network WCN settings, profile metadata and XML helpers, radio state, WCM, the low-privilege handles and the `…Int` Wi-Fi Direct entry points; none of the public SDK functions (`WlanOpenHandle`, `WlanScan`, `WlanConnect`…) is in it. `WLANAPI.DLL`'s 172 exports are these 110, the 5 of [WLANUTIL.DLL](./wlanutil.md#exports), and the public ones.  
It also carries, unused, the ATL registration script of the `WlanSSODialogSink` COM class, whose code is in `WLANAPI.DLL` ([COM](#com)): the helper code was merged into `WLANAPI.DLL` and `WLANHLP.DLL` keeps the old DLL name working.  
No client was found: among the extracted binaries, only `WLANAPI.DLL` names `wlanhlp` (in that same registration script); the users would link to it by name and land in `WLANAPI.DLL`.

Location on the phone: `C:\Windows\System32\WLANHLP.DLL` ? (extracted with [WLANAPI.DLL](./wlanapi.md), [WLANSVC.DLL](./wlansvc.md), [WLANMSM.DLL](./wlanmsm.md), [WLANSEC.DLL](./wlansec.md), [WLANUTIL.DLL](./wlanutil.md), [wlancsp.dll](./wlancsp.md), [WlanCountrySvc.exe](../applications/wlancountrysvc.md) and [WlanProxyDriver.sys](../drivers/wlanproxydriver.md)).  

### Imports

None: the DLL has no import directory, and no entry point (`AddressOfEntryPoint` = 0, so no `DllMain`). The only data directories are the exports, the resources and the debug directory.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| [WLANAPI.DLL](./wlanapi.md) | Export forwarders `wlanapi.<name>` (resolved by the loader when a client imports or `GetProcAddress`es an export) | Implements every export |

There is no `MUI` resource (unlike [WLANUTIL.DLL](./wlanutil.md#dependencies)), so no `.mui` satellite.

### Exports

All exports are forwarded by name to the export of the same name of [WLANAPI.DLL](./wlanapi.md#exports), where the parameters are documented. The table gives the address of the forwarder string (in `.text`), the target's ordinal and address in `WLANAPI.DLL` (its export RVA has the Thumb bit set, address + 1), and the `winwlan` opnum the target calls (`L` = `winwlan_lowpriv`, – = done locally; see [WLANAPI.DLL RPC](./wlanapi.md#rpc)).

| Ordinal | Name | Forwarder | WLANAPI.DLL ordinal, address | Opnum |
|---------|------|-----------|------------------------------|-------|
| 1 | `WFDGetSessionEndpointPairsInt` | 0x100014DE | 1, 0x10022F90 | 75 |
| 2 | `QueryNetconStatus` | 0x10001516 | 4, 0x100218E8 | 0, 7, 1 |
| 3 | `QueryNetconVirtualCharacteristic` | 0x10001551 | 5, 0x10014698 | 61 |
| 4 | `WFDAcceptConnectRequestAndOpenSessionInt` | 0x100015A3 | 6, 0x10026298 | 86 |
| 5 | `WFDAcceptGroupRequestAndOpenSessionInt` | 0x100015FB | 7, 0x10026310 | 81 |
| 6 | `WFDCancelConnectorPairWithOOB` | 0x10001648 | 8, 0x100248DC | 72, 77 |
| 7 | `WFDCancelListenerPairWithOOB` | 0x1000168B | 9, 0x10024718 | 77 |
| 8 | `WFDCancelOpenSessionInt` | 0x100016C8 | 11, 0x10022FA0 | 77 |
| 9 | `WFDCloseHandleInt` | 0x100016FA | 13, 0x10020308 | 1 |
| 10 | `WFDCloseLegacySessionInt` | 0x1000172D | 14, 0x10020218 | 94 |
| 11 | `WFDCloseOOBPairingSession` | 0x10001768 | 15, 0x1001FD8C | 78 |
| 12 | `WFDCloseSessionInt` | 0x1000179D | 17, 0x10023018 | 78 |
| 13 | `WFDConfigureFirewallForSessionInt` | 0x100017DA | 18, 0x10022F80 | 76 |
| 14 | `WFDDeclineConnectRequestInt` | 0x10001820 | 19, 0x10020258 | 87 |
| 15 | `WFDDeclineGroupRequestInt` | 0x1000185E | 20, 0x10020298 | 82 |
| 16 | `WFDDiscoverDevicesInt` | 0x10001896 | 21, 0x100202F8 | 62 |
| 17 | `WFDFlushVisibleDeviceListInt` | 0x100018D1 | 22, 0x100201F8 | 100 |
| 18 | `WFDForceDisconnectInt` | 0x1000190C | 23, 0x10020278 | 79 |
| 19 | `WFDForceDisconnectLegacyPeerInt` | 0x1000194A | 24, 0x10020268 | 80 |
| 20 | `WFDFreeMemoryInt` | 0x10001983 | 25, 0x1000EBF4 | – |
| 21 | `WFDGetDefaultGroupProfileInt` | 0x100019B9 | 26, 0x10013D8C | 89 |
| 22 | `WFDGetOOBBlob` | 0x100019EC | 27, 0x10025D18 | – |
| 23 | `WFDGetProfileKeyInfoInt` | 0x10001A1A | 28, 0x10013D78 | 90 |
| 24 | `WFDGetVisibleDevicesInt` | 0x10001A52 | 29, 0x100202E8 | 63 |
| 25 | `WFDIsInterfaceWiFiDirect` | 0x10001A8B | 30, 0x10010B64 | 95 |
| 26 | `WFDIsWiFiDirectRunningOnWiFiAdapter` | 0x10001AD0 | 31, 0x10010AA4 | 96 |
| 27 | `WFDLowPrivCancelOpenSessionInt` | 0x10001B1B | 32, 0x10022F70 | L10 |
| 28 | `WFDLowPrivCloseHandleInt` | 0x10001B5B | 33, 0x10020208 | L1 |
| 29 | `WFDLowPrivCloseSessionInt` | 0x10001B96 | 34, 0x10022F60 | L11 |
| 30 | `WFDLowPrivConfigureFirewallForSessionInt` | 0x10001BE1 | 35, 0x10022F40 | L13 |
| 31 | `WFDLowPrivGetSessionEndpointPairsInt` | 0x10001C37 | 36, 0x10022F50 | L12 |
| 32 | `WFDLowPrivIsWfdSupportedInt` | 0x10001C80 | 37, 0x10013D68 | L7 |
| 33 | `WFDLowPrivOpenHandleInt` | 0x10001CBC | 38, 0x1001E550 | L8 |
| 34 | `WFDLowPrivRegisterNotificationInt` | 0x10001CFE | 39, 0x10023028 | L2, L3 |
| 35 | `WFDLowPrivStartOpenSessionByInterfaceIdInt` | 0x10001D53 | 40, 0x10026270 | L9 (async) |
| 36 | `WFDOpenHandleInt` | 0x10001D97 | 42, 0x1000A338 | 65 |
| 37 | `WFDOpenLegacySessionInt` | 0x10001DC8 | 44, 0x10020228 | 93 |
| 38 | `WFDPairCancelByDeviceAddressInt` | 0x10001E08 | 45, 0x10020288 | 73 |
| 39 | `WFDPairCancelInt` | 0x10001E41 | 46, 0x10022FB0 | 72 |
| 40 | `WFDPairEnumerateCeremoniesInt` | 0x10001E78 | 47, 0x100262F8 | 69 |
| 41 | `WFDPairSelectCeremonyInt` | 0x10001EB7 | 48, 0x10023008 | 70 |
| 42 | `WFDPairWithDeviceAndOpenSessionExInt` | 0x10001EFD | 49, 0x10022FC0 | 71 |
| 43 | `WFDPairWithDeviceAndOpenSessionInt` | 0x10001F4D | 50, 0x10022FE4 | 71 |
| 44 | `WFDParseOOBBlob` | 0x10001F88 | 51, 0x1002259C | – |
| 45 | `WFDParseProfileXmlInt` | 0x10001FB6 | 52, 0x100281E8 | – |
| 46 | `WFDQueryPropertyInt` | 0x10001FE8 | 53, 0x100202C8 | 66 |
| 47 | `WFDRegisterNotificationInt` | 0x1000201F | 54, 0x1000A318 | 16, 17 |
| 48 | `WFDSetAdditionalIEsInt` | 0x10002059 | 55, 0x10013D48 | 97 |
| 49 | `WFDSetPropertyInt` | 0x1000208A | 56, 0x100202B8 | 67 |
| 50 | `WFDSetSecondaryDeviceTypeListInt` | 0x100020C5 | 57, 0x100202A8 | 68 |
| 51 | `WFDStartConnectorPairWithOOB` | 0x1000210B | 58, 0x100279CC | 69, 70, 72, 74 |
| 52 | `WFDStartListenerPairWithOOB` | 0x1000214C | 59, 0x10027678 | 74, 81 |
| 53 | `WFDStartOpenSessionInt` | 0x10002187 | 61, 0x100262B8 | 74 (async) |
| 54 | `WFDStartUsingGroupInt` | 0x100021BC | 62, 0x10020248 | 91 |
| 55 | `WFDStopDiscoverDevicesInt` | 0x100021F4 | 63, 0x100202D8 | 64 |
| 56 | `WFDStopUsingGroupInt` | 0x1000222B | 64, 0x10020238 | 92 |
| 57 | `WlanCancelPlap` | 0x10002257 | 67, 0x10011D9C | 42 |
| 58 | `WlanConnectWithInput` | 0x10002283 | 71, 0x10011874 | 54 |
| 59 | `WlanDeinitPlapParams` | 0x100022B5 | 72, 0x1000DEF4 | – |
| 60 | `WlanDoPlap` | 0x100022DD | 75, 0x1002956C | 40 (async) |
| 61 | `WlanDoesBssMatchSecurity` | 0x10002309 | 76, 0x1001EE3C | – |
| 62 | `WlanEnumAllInterfaces` | 0x10002340 | 77, 0x100115E0 | 60 |
| 63 | `WlanGenerateProfileXmlBasicSettings` | 0x10002382 | 81, 0x10027D0C | – |
| 64 | `WlanGetMFPNegotiated` | 0x100023C3 | 85, 0x10010C5C | 111 |
| 65 | `WlanGetProfileEapUserDataInfo` | 0x100023FE | 89, 0x10011CC0 | 52 |
| 66 | `WlanGetProfileIndex` | 0x10002438 | 90, 0x10010D1C | 110 |
| 67 | `WlanGetProfileKeyInfo` | 0x1000246A | 91, 0x10012338 | 39 |
| 68 | `WlanGetProfileMetadata` | 0x1000249F | 93, 0x10011048 | 103 |
| 69 | `WlanGetProfileSsidList` | 0x100024D5 | 94, 0x1002834C | – |
| 70 | `WlanGetRadioInformation` | 0x1000250C | 95, 0x10010DE8 | 109 |
| 71 | `WlanGetStoredRadioState` | 0x10002544 | 97, 0x10010EB4 | 108 |
| 72 | `WlanHostedNetworkFreeWCNSettings` | 0x10002585 | 100, 0x10013050 | – |
| 73 | `WlanHostedNetworkHlpQueryEverUsed` | 0x100025D0 | 101, 0x10011AE8 | 46 |
| 74 | `WlanHostedNetworkQueryWCNSettings` | 0x1000261C | 106, 0x10011C28 | 50 |
| 75 | `WlanHostedNetworkSetWCNSettings` | 0x10002666 | 110, 0x10011B90 | 51 |
| 76 | `WlanInitPlapParams` | 0x100026A1 | 114, 0x1000DF0C | – |
| 77 | `WlanInternalScan` | 0x100026CD | 115, 0x100116D0 | 56 |
| 78 | `WlanIsNetworkSuppressed` | 0x100026FE | 117, 0x10012090 | 35 |
| 79 | `WlanIsUIRequestPending` | 0x10002735 | 118, 0x100124E0 | 33 |
| 80 | `WlanLowPrivCloseHandle` | 0x1000276B | 119, 0x100186AC | L1 |
| 81 | `WlanLowPrivEnumInterfaces` | 0x100027A4 | 120, 0x1001820C | L6 |
| 82 | `WlanLowPrivFreeMemory` | 0x100027DC | 121, 0x1000EBF4 | – |
| 83 | `WlanLowPrivOpenHandle` | 0x10002810 | 122, 0x10016C1C | L0 |
| 84 | `WlanLowPrivQueryInterface` | 0x10002848 | 123, 0x1001839C | L5 |
| 85 | `WlanLowPrivSetInterface` | 0x10002882 | 124, 0x10018540 | L4 |
| 86 | `WlanNotifyVsIeProviderInt` | 0x100028BC | 125, 0x10013D20 | 101 |
| 87 | `WlanParseProfileXmlBasicSettings` | 0x100028FF | 127, 0x100284D4 | – |
| 88 | `WlanPrivateGetAvailableNetworkList` | 0x1000294B | 128, 0x10007640 | 11 |
| 89 | `WlanQueryCreateAllUserProfileRestricted` | 0x1000299E | 130, 0x100215D0 | 0, 44, 1 |
| 90 | `WlanQueryPlapCredentials` | 0x100029E7 | 132, 0x10011E4C | 41 |
| 91 | `WlanQueryPreConnectInput` | 0x10002A21 | 133, 0x10011998 | 53 |
| 92 | `WlanQueryVirtualInterfaceType` | 0x10002A60 | 134, 0x100114D0 | 61 |
| 93 | `WlanRefreshConnections` | 0x10002A9D | 136, 0x100117A4 | 55 |
| 94 | `WlanRemoveUIForwardingNetworkList` | 0x10002ADE | 139, 0x100121C0 | 36 |
| 95 | `WlanSendUIResponse` | 0x10002B1B | 143, 0x1001242C | 38 |
| 96 | `WlanSetAllUserProfileRestricted` | 0x10002B56 | 144, 0x10021804 | 0, 43, 1 |
| 97 | `WlanSetProfileMetadata` | 0x10002B95 | 154, 0x10011134 | 102 |
| 98 | `WlanSetUIForwardingNetworkList` | 0x10002BD3 | 158, 0x10012270 | 34 |
| 99 | `WlanStartAP` | 0x10002C06 | 161, 0x10022C68 | 91, 49 |
| 100 | `WlanStopAP` | 0x10002C25 | 162, 0x10022BC0 | 92 |
| 101 | `WlanStoreRadioStateOnEnteringAirPlaneMode` | 0x10002C62 | 163, 0x10010F7C | 107 |
| 102 | `WlanTryUpgradeCurrentConnectionAuthCipher` | 0x10002CBE | 165, 0x10028E14 | 7, 12, 10, 25, 19, 26 |
| 103 | `WlanUpdateProfileWithAuthCipher` | 0x10002D10 | 166, 0x10028668 | – |
| 104 | `WlanWcmGetInterface` | 0x10002D4C | 168, 0x1000B190 | 106 |
| 105 | `WlanWcmGetProfileList` | 0x10002D7E | 169, 0x10009A78 | 104 |
| 106 | `WlanWcmSetInterface` | 0x10002DB0 | 170, 0x1000B0B8 | 105 |
| 107 | `WlanWfdGOSetWCNSettings` | 0x10002DE4 | 171, 0x10011350 | 83 |
| 108 | `WlanWfdGetPeerInfo` | 0x10002E17 | 172, 0x100113EC | 88 |
| 109 | `WlanWfdStartGO` | 0x10002E41 | 173, 0x100112B8 | 84 |
| 110 | `WlanWfdStopGO` | 0x10002E66 | 174, 0x10011220 | 85 |

The export RVAs point inside the export directory (0x1040…0x2E7C), which is what makes them forwarders. For the forwarders at an odd address (ordinals 3, 4, 5, 7, 10, 12, 17, 20, 21, 25, 27, 28, 30, 31, 35, 36, 39, 41…43, 47, 48, 50, 51, 53, 56…61, 64, 68, 69, 72, 76, 77, 79, 80, 87, 88, 90, 91, 93, 95, 97, 98, 100, 108, 109) IDA puts the name one byte earlier, on the data item that holds the terminating zero of the previous name; there is no function in the database.

Of the `WLANAPI.DLL` exports, `WLANHLP.DLL` leaves out the public SDK functions (`WlanOpenHandle`, `WlanCloseHandle`, `WlanEnumInterfaces`, `WlanScan`, `WlanConnect(Ex)`, the profile, filter, security, auto-config and hosted network property / status / start / stop functions, `WlanRegisterNotification`, `WlanReasonCodeToString`, `WlanAllocateMemory` / `WlanFreeMemory`, `WlanExtractPsdIEDataList`…), the non-`Int` Wi-Fi Direct names (`WFDOpenHandle`, `WFDCloseHandle`, `WFDStartOpenSession`, `WFDCancelOpenSession`, `WFDCloseSession`, `WFDOpenLegacySession`) and `WFDUpdateDeviceVisibility`, the five functions forwarded by [WLANUTIL.DLL](./wlanutil.md), and the COM exports `DllGetClassObject` / `DllCanUnloadNow`.

### COM

Resource `REGISTRY` 100 (language 1033, 609 bytes) is an ATL registrar script, byte for byte the same as resource `REGISTRY` 100 of [WLANAPI.DLL](./wlanapi.md#com):

| Key | Value |
|-----|-------|
| `HKCR\WlanHlp.WlanSSODialogSink.1` | `WlanSSODialogSink Class`, `CLSID` = `{20681160-0CED-4040-A88C-A3618CD829E9}` |
| `HKCR\WlanHlp.WlanSSODialogSink` | `WlanSSODialogSink Class`, `CLSID` = same, `CurVer` = `WlanHlp.WlanSSODialogSink.1` |
| `HKCR\CLSID\{20681160-0CED-4040-A88C-A3618CD829E9}` | `WlanSSODialogSink Class`; `ProgID`, `VersionIndependentProgID`, `InprocServer32` = `%MODULE%`, `ThreadingModel` = `Apartment` |

Nothing uses it in this DLL: there is no code, no `DllRegisterServer` and no `DllGetClassObject`. The class is `CWlanSSODialogSink` of `WLANAPI.DLL`, created directly (`CreateObject`) by its [interactive UI thread](./wlanapi.md#interactive-ui-plap) and not served by its `DllGetClassObject`; the ProgID prefix `WlanHlp.` shows that it was implemented in `WLANHLP.DLL` before the code moved to `WLANAPI.DLL` (as the `WlanHlp…` function names there, e.g. `WlanHlpInitializeInteractiveUI`, also suggest).
