## WiFiConnSvc.dll

Wi-Fi connection service (`WiFiConnSvc`): the Wi-Fi brain of the phone, above the Connection Manager and the WLAN AutoConfig service.  
`WiFiConnSvc.dll` is a C++ svchost service DLL (696 320 bytes, 2261 functions, the database has its full symbols). It serves the [RPC interface](#rpc-server) `WiFiUser*` (70 procedures) and implements: the on / off state and the power management of the radio, the scans, the choice and the configuration of the networks, the credential prompts, the detection of the captive portals ("hijacked" connections), the mobile-operator hotspot offload, the static IP settings, and Wi-Fi Sense (automatic connection to public hotspots, passwords shared with the contacts, crowdsourcing).  
It doesn't connect by itself: the networks are Connection Manager connections ([CmNet.dll](./cmnet.md)), handled by [wlancsp.dll](./wlancsp.md), which drives the Native Wi-Fi API. The service calls [WLANAPI.DLL](./wlanapi.md) (served by [WLANSVC.DLL](./wlansvc.md)) directly only for the scans, the radio state, the notifications, the disconnection, the credential responses and the offload list. Its state is published through [WNF](#wnf-states), e.g. `WNF_WIFI_CONNECTION_STATUS` for the status bar of [MobileUI.exe](../applications/mobileui.md).  

Location on the phone: `C:\Windows\System32\WiFiConnSvc.dll` ?  

### Imports

| DLL | Functions |
|-----|-----------|
| [CmNet.dll](./cmnet.md) | `CmApiInit`, `CmApiDeinit`, `CmCreateSession`, `CmCloseSession`, `CmSetCustomClientId`, `CmSetRequirements`, `CmSetPriority`, `CmGetFirstCandidateConnection`, `CmGetNextCandidateConnection`, `CmAcquireConnection`, `CmReleaseConnection`, `CmRegisterNotificationsListener`, `CmUnregisterNotificationsListener`, `CmGetNotification`, `CmGetConnectionDetailsByHandle`, `CmGetConnectionDetailsByName`, `CmEnumConnectionsConfigByType`, `CmGetToUpdateConnectionConfig`, `CmUpdateConnectionConfig`, `CmDeleteConnectionConfig`, `CmPostRetryNotification`, `CmRaiseAutoConnectPriority`, `CmSetDataActivityState` |
| `WiFiHelper.dll` | `GetCMConnectionConfig`, `GetCMConnectionList`, `GetCMConnectionDetails`, `SetCmConnectionConfig`, `CmUpdateConnectionConfigByName`, `DeleteCmConnection`, `UpdateCMPolicy`, `CreateWlanProfile`, `SyncCmConnectionToWlanSvc`, `GetWLANPassword`, `GetNetworkSharingState`, `SetNetworkSharingState`, `IsNetworkSharable`, `UpdateDwellStatistics`, `GetDwellStatistics`, `FirewallBlockWiFiPrivateNet`, `Dot11SsidToHexString`, `SsidToString`, … |
| [wlanapi.dll](./wlanapi.md) | `WlanOpenHandle`, `WlanCloseHandle`, `WlanEnumInterfaces`, `WlanRegisterNotification`, `WlanQueryInterface`, `WlanSetInterface`, `WlanScan`, `WlanInternalScan`, `WlanGetAvailableNetworkList`, `WlanGetNetworkBssList`, `WlanGetProfile`, `WlanDisconnect`, `WlanSetProfileListForOffload`, `WlanSendUIResponse`, `WlanIsUIRequestPending`, `WlanStringToSsid`, `WlanFreeMemory` |
| `eappcfg.dll` | `EapHostPeerConfigXml2Blob`, `EapHostPeerConfigBlob2Xml`, `EapHostPeerInvokeIdentityUI`, `EapHostPeerInvokeInteractiveUI`, `EapHostPeerQueryCredentialInputFields`, `EapHostPeerQueryInteractiveUIInputFields`, `EapHostPeerQueryUserBlobFromCredentialInputFields`, `EapHostPeerQueryUIBlobFromInteractiveUIInputFields`, `EapHostPeerFreeMemory`, `EapHostPeerFreeErrorMemory` |
| [SecRuntime.dll](./secruntime.md) | `CapabilityCheck`, `QueryTransientObjectSecurityDescriptor`, `FreeTransientObjectSecurityDescriptor`, `LocalRpcBindingCreateWithSecurity`, `GetChamberSidFromId`, `CreateProcessInChamber` |
| `RPCRT4.dll` | server: `RpcServerUseProtseqW`, `RpcServerRegisterIf3`, `RpcServerUnregisterIf`, `RpcEpRegisterW`, `RpcServerInqBindings`, `RpcImpersonateClient`, `RpcRevertToSelfEx`, `NdrServerCall2`, `I_RpcBindingInqLocalClientPID`; client: `RpcBindingCreateW`, `RpcBindingBind`, `NdrClientCall2`, `NdrAsyncClientCall`, `RpcAsync*`; `Uuid*` |
| `policymanager.dll` | `PolicyManager_GetWiFiPolicy_AllowWiFi`, `…_AllowInternetSharing`, `…_AllowAutoConnectToWiFiSenseHotspots`, `…_AllowManualWiFiConfiguration`, `…_AllowWiFiHotSpotReporting` |
| [winhttp.dll](./winhttp.md) | `WinHttpOpen`, `WinHttpConnect`, `WinHttpOpenRequest`, `WinHttpSendRequest`, `WinHttpReceiveResponse`, `WinHttpReadData`, `WinHttpSetOption`, … |
| `IPHLPAPI.DLL`, `NSI.dll`, `WINNSI.DLL`, `WS2_32.dll`, `DNSAPI.dll` | `GetAdaptersAddresses`, `CreateUnicastIpAddressEntry`, `DeleteUnicastIpAddressEntry`, `NotifyUnicastIpAddressChange`, …; `NsiSetAllParameters`; `NsiConnectToServer`, `NsiRpcRegisterChangeNotification`; `sendto`, …; `DnsFlushResolverCacheEntry_W` |
| `ntdll.dll` | WNF (`RtlSubscribeWnfStateChangeNotification`, `RtlPublishWnfStateData`, `RtlTestAndPublishWnfStateData`, `NtQueryWnfStateData`, `RtlWaitForWnfMetaNotification`, …), ALPC (`ZwAlpcConnectPort`, `ZwAlpcSendWaitReceivePort`, …), `WinSqm*` |
| `IcsClient.dll` | `IcsInitApi`, `IcsDeinitApi`, `IcsGetSharingState`, `IcsRegisterNotification`, `IcsUnregisterNotification` |
| `DEVOBJ.dll`, api-ms-win-devices-config | `DevObj*`; `CM_Enable_DevNode`, `CM_Disable_DevNode` |
| `Epd.dll` | `GetServiceEndpoint`, `GetServiceEndpointAsync`, `CancelGetServiceEndpoint`, `ReleaseEndpoint`, `GetClientContext`, `ReleaseClientContext` |
| `GwpCPC.dll` | `GetGWPCert` |
| `CRYPT32.dll`, `CRYPTSP.dll`, `bcrypt.dll` | `CryptProtectMemory`, `CryptUnprotectMemory`, `CryptBinaryToStringA`, `CryptStringToBinaryA`; `CryptGenRandom`; `BCryptGenRandom` |
| `SystemEventsBrokerClient.dll` | `SebCreateNetOperatorHotSpotAuthEvent`, `SebQueryEventData`, `SebEnumerateEvents`, `SebDeleteEvent` |
| [EMSVCS.dll](./emsvcs.md) | `CreateExecutionManager` (`RegisterHotspotApp`) |
| `ProxyDBS.dll` | `PsInit`, `PsDeInit`, `PsGetProxy` |
| `PHONEINFO.dll`, `WPCOREUTIL.dll` | `QueryPhoneInformation`, `GetPhoneVersion`, `GetPhoneBuildString`; `SHGetKnownFolderPath`, `RecursiveCreateDirectory`, `GetDeviceUniqueID` |
| `eventsnd.dll` | `PlayEventSound` |
| api-ms-win-service-core | `RegisterServiceCtrlHandlerExW`, `SetServiceStatus` |
| api-ms-win-core-com, api-ms-win-core-winrt, `OLEAUT32.dll` | `CoCreateInstance`, `CoRegisterClassObject`, `RoActivateInstance`, … |

The other imports (`msvcrt.dll`, synchronisation, thread pool, registry, file, ETW, `errorhandlingext.dll`) are standard.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| `WiFiUxRes.dll` | `LoadLibraryExW` (data file), `LoadStringW` | Strings of the notifications ([plugins](#plugins)) |
| `iphlpapi.dll` | `GetProcAddress("GetWPAOACSupportLevel")` ? | Always-on (AOAC) support of the Wi-Fi chip |
| `WwanExt.dll` | `LoadLibraryExW`; `MbnVectorsLibInit`, `GetMiniports`, `GetDeviceAlgoCaps`, … | SIM vectors for the EAP-SIM / AKA hotspots |
| `C:\programs\WiFiCPAssist\WiFiCPAssist.exe` | `CreateProcessInChamber`, chamber {5B04B775-356B-4AA0-AAF8-6491FFEA564A} | [Automatic login on a captive portal](#captive-portal-hijackedplugin) |
| `C:\data\shareddata\WiFiCPAssist\instructions.xml`, `results.json`, `<guid>.json` | `fopen` | Script given to `WiFiCPAssist.exe` and its results |
| `%SystemDrive%\PROGRAMS\HotspotHost\hotspothost.exe` | `CreateProcessInChamber`, chamber {5B04B775-356B-4AA0-AAF8-6491FFEA562E} | Hosts the [operator hotspot plugins](#hotspot-offload-hotspotplugin) |
| DLLs named by `HotspotOffload\Plugins\<name>\PluginPath` ([registry](#registry)) | loaded by `hotspothost.exe` | Operator hotspot plugins |
| `<LocalAppData>\HotspotOffload\Apps\…` | files | Provisioning data of the hotspot applications |
| `%WINDIR%\schemas\Provisioning\*.xsd`, `%WINDIR%\l2schemas\onex_v1.xsd`, `%WINDIR%\schemas\EapHost\*.xsd` | MSXML6 schemas | Validation of the hotspot provisioning XML |
| `<LocalAppData>\AutoConnect\WiFi_BlackList.acbl` | file | Networks temporarily refused by the [automatic connection](#automatic-connection-autoconnectmanager) |
| `<known folder>\NetworkTiles\Wifi_*.actile` | files | Cache of the [network tiles](#network-tiles) |
| `C:\test\WifiCsTestData{Connected,Disconnected,Collector}.log`, `C:\Data\Test\CredSharingLog`, `C:\data\test\FriendsTile.json` | files | Test logs and data |
| MSXML6 {88d96a05-f192-11d4-a65f-0040963251e5}, {88d96a07-f192-11d4-a65f-0040963251e5} | `CoCreateInstance` | DOM document and schema cache |
| `CLSID_Cellular` {3f9a55b0-8355-4ce4-b6d6-a65cac63db67} | `CoCreateInstance` (`CCellcoreAPI::Init`, 0x1006FAC8) | SIM and modem data; server not identified |
| WinRT `Geolocator` ([Geolocation.dll](./geolocation.md#geolocator)) | `RoActivateInstance` | Position, for the network tiles |
| [TaskSchedulerSvc.dll](./taskschedulersvc.md), Cortana rules service, Microsoft account tickets, `hotspothost.exe` | [RPC](#rpc-clients) | |

### Exports

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 1 | `ServiceMain` | 0x1002E948 | `DWORD argc`, `LPWSTR *argv` |
| 2 | `SvchostPushServiceGlobals` | 0x1002E7A4 | `SVCHOST_GLOBAL_DATA *`: stored |

### Startup

`ServiceMain` registers `ServiceHandler` (0x1002E8AC), reports `SERVICE_START_PENDING`, calls `WiFiUserHostInitialize` then `RpcManager::Initialize`, reports `SERVICE_RUNNING` (type 0x20, accepted controls 0x401) and asks svchost to call `StopService` (0x1002E7B8) when the terminate event is set. `ServiceHandler` sets this event on `SERVICE_CONTROL_STOP`.

`WiFiUserHostInitialize` (0x1002EAE8) registers the ETW provider, starts a SQM session ({c6cf0920-a353-48c5-82d0-0640c6f09d94}), creates the 13 manager singletons (pointers in the array `managers`, 0x1009B778), then calls the `Initialize` method (vtable +4) of each. If one fails, all are uninitialised in reverse order (`WiFiUserHostUninitialize`, 0x1002EEA4).

| # | Manager | Size | Role |
|---|---------|------|------|
| 0 | `NotifManager` | 0x24 | [Notifications](#notifications) to the plugins and to the clients; reaction to the policies |
| 1 | `CspManager` | 0x14 | Enables / disables the station mode of [wlancsp.dll](./wlancsp.md) (`WNF_WIFI_CSP_STATE`) |
| 2 | `WlanManager` | 0x250 | Native Wi-Fi handle, notifications, scans, radio, NIC sleep state |
| 3 | `UiRequestManager` | 0x4D0 | [Credential requests](#credential-requests) |
| 4 | `RadioManager` | 0x74 | [On / off state](#radio-and-power) |
| 5 | `PowerManager` | 0x5C | [Power triggers](#radio-and-power) |
| 6 | `AutoConnectManager` | 0x2E0 | [Wi-Fi Sense automatic connection](#automatic-connection-autoconnectmanager) |
| 7 | `ScanManager` | 0x98 | [Scans](#scans), list of visible networks |
| 8 | `CmManager` | 0xAC | [Connections](#connections) |
| 9 | `ProfileSharingUploadManager` | 0x20 | [Upload of the shared networks](#password-sharing) |
| 10 | `CredSharingManager` | 8 | [Shared passwords](#password-sharing) |
| 11 | `ConnectionOrderingManager` | 0x2C | Order of the networks: values of the `ConnOrdering` [key](#registry), then `WNF_WIFI_CONNECTION_ORDER_CHANGE` |
| 12 | `PluginManager` | 0x708 | [Plugins](#plugins) |

Two static objects complete them: `RpcManager::Instance` and `WiFiConnection::Instance` (0x1009F648, the current connection).

### Radio and power

`PowerManager` (constructor 0x10034ECC, `Initialize` 0x10035030) decides the state of the radio from a mask of active "triggers" (+0x2C, initially 0x101). A released trigger can stay active for a delay ([registry](#registry)).

| Trigger | Set by | Release delay |
|---------|--------|---------------|
| 0x1 | Wi-Fi switch of the user (`Config\Power`), refused by the `AllowWiFi` policy | |
| 0x2 | Internet sharing (SoftAP): the station mode is disabled | |
| 0x100 | Screen on (`WNF_OS_MONITOR_ON`) | `PowerDelayBacklight`, 30 s |
| 0x200 | External power (`WNF_OS_BATTERY_AC_ONLINE` = 0) | `PowerDelayAC`, 10 s |
| 0x400 | Network activity: set by `WNF_WIFI_CONNECTION_ACTIVE` = 0, released by 1 (quiet) | `PowerDelayActivity`, 500 ms |
| 0x800 | Scan | `PowerDelayScan`, 3 s |
| 0x1000 | Periodic scan in low power, every `PowerDelayLowPowerScan` (1 h) | `PowerDelayPeriodicScan`, 5 s |
| 0x2000 | Battery saver turned on, if `ActivePowerMgmt` = 0: set, then released after the delay | `PowerDelayBatterySaver`, 30 s |
| 0x4000 | Network available (ACM notification 19) | `PowerDelayNetworkAvailable`, 2 s |
| 0x10000 | HTTP probe of the [captive portal detection](#captive-portal-hijackedplugin) | |

- Neither 0x1 nor 0x2: the radio is turned off.
- Only 0x1: low power. If the chip supports AOAC, `WlanManager::SetWiFiNICState` (0x10032B4C) publishes 0 to `WNF_WIFI_CSP_POWER_DEEPSLEEP_STATUS` ([wlancsp.dll](./wlancsp.md) then releases the NIC reference); otherwise the radio is turned off. 1 is published to wake the NIC up. The service waits up to 30 s for the result.
- Another trigger: the radio is on and the NIC awake.

`PowerWnfCallback` (0x10035A0C) handles the WNF states. For `WNF_WIFI_CONNECTION_ACTIVE` it publishes the acknowledgement that `CmCspSetNetworkQuietMode` of [wlancsp.dll](./wlancsp.md) waits for: 2 after 0, 3 after 1.

The AOAC level comes from `GetWPAOACSupportLevel`; it's 0 if the phone model (`QueryPhoneInformation(4)`) is a subkey of `LowPowerExclusionList`, and can be forced by `Config\AoAcOverrideLevel`. At level 2 the preferred networks are also given to the chip with `WlanSetProfileListForOffload` (`SetNLOInternal`, 0x10032950).

`RadioManager` does the transitions with the radio state opcode (4) of `WlanSetInterface` (`SetRadioStateInternal`, 0x100327C4). Before turning off, `CspManager` publishes 1 to `WNF_WIFI_CSP_STATE` and waits up to 15 s for 2; after turning on, it publishes 0 and a passive scan is started (unless the SoftAP is on). When Wi-Fi is off, it's turned back on according to `Config\PowerBackOnOption`:

| Option | Meaning |
|--------|---------|
| 0 | Manually |
| 1 | After `PowerBackOnTimer` seconds (default option, 3600 s) |
| 2 | By a Cortana rule, near a favourite place ([RPC](#rpc-clients), rule {4f5a900e-e7ba-45fc-abb4-a20cd2b33352}) |

### Scans

`WlanManager` starts the scans and registers for the ACM and MSM notifications (sources 0x18); they are forwarded to the plugins. `ScanManager` (0x10035F64) keeps the list of visible networks: it smooths the signal strength (`Smooth*` values), clears the list after 3 failed scans and, after each scan, gives the list to `AutoConnectManager::ConfigureAutoConnectNetworksInternal` (0x10078534), to the plugins and to the clients (notification 2). Scan mode 1 is a periodic active scan.

### Connections

`CmManager` (0x100379B4) handles the two [connection types](./wlancsp.md#connection-types) of Wi-Fi: {8568b401-858e-4b7b-b3df-0fd4927f131b} (configured by the user) and {98af6531-6f64-4796-9719-1fd9a850dc1b} (automatic connection).

1. Configuration (`ConfigureNetwork`): builds the WLAN XML profile (with the EAP configuration, built in for EAP-TLS, type 13, and MSCHAPv2, type 26) and stores it in the Connection Manager.
2. Connection: `CmCreateSession`, `CmGetFirstCandidateConnection` / `CmGetNextCandidateConnection`, `CmAcquireConnection`, with the client id `WiFiConnSvc`.
3. When the Connection Manager reports the connection as up (state 200), `PluginManager::PerformAuthInternal` (0x100474A4) runs the additional authentication and the captive portal check; the state becomes `CONNECTED` afterwards.

A network that the user disconnects is put in a temporary blacklist. A daily task `wifi_daily_sqm` of [TaskSchedulerSvc.dll](./taskschedulersvc.md) reports statistics.

| Connection state | Name |
|------------------|------|
| 0 | `DISCONNECTED` |
| 1 | `CONNECTING` |
| 2 | `WAITINGFORIP` |
| 3 | `EXT_AUTH` |
| 4 | `HIJACKED` |
| 5 | `CONNECTED` |
| 6 | `DISCONNECTING` |
| 7 | `DISCONNECTING_HIJACKED` |
| 8 | `DISCONNECTING_NO_INTERNET` |

Static IP (`WiFiUserSetStaticAdapterProperties`, 0x1004B0D4): writes `EnableDHCP`, `IpAddress`, `SubnetMask`, `DefaultGateway`, `NameServer` and `Domain` in the `Tcpip\Parameters\Interfaces\{interface GUID}` key, then disables and enables the Wi-Fi device (`WiFiDevNodeOff`, 0x1007F2DC, called twice). The device is found in the class `GUID_NDIS_LAN_CLASS` by its instance id: `VID_0070`, `QCOM0E50` (the WLAN device of the Lumia 520, see [qcwcn8930.sys](../drivers/qcwcn8930.md)) or `NETVMP`.

### Credential requests

`UiRequestManager` subscribes to the WLAN media UI request state of the interface (derived from `WNF_MUR_MEDIA_UI_REQUEST_WLAN`, see [media UI requests](./wlansvc.md#media-ui-requests)). A request (WEP key, PSK, 802.1X / EAP, IHV) is announced by notification 6; the client reads it (`WiFiUserGetRequestDetails`) and answers (`WiFiUserSendRequestedCredentials`), then the service calls `WlanSendUIResponse`. The EAP types offered are the subkeys of `Config\EAP`.

### Notifications

`NotifManager::SendNotifInternal` (0x1003123C) informs `AutoConnectManager` and the plugins, then publishes `WNF_WIFI_SERVICE_NOTIFICATIONS` (0x8C bytes):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Type (below) |
| 0x04 | 4 | Value |
| 0x08 | 130 | `WCHAR[65]`: connection name; for type 7, a BSSID (6 bytes) |

| Type | Name | Value |
|------|------|-------|
| 0 | `POWER` | 0 off, 1 on, 2 turning off, 3 turning on |
| 1 | `CONNECTION` | [Connection state](#connections) |
| 2 | `AVAILABLE` | The list of visible networks changed |
| 3 | `PREFERRED` | The list of configured networks changed ? |
| 4 | `CONN_COMPLETE` | Result: 0 success, 1 generic failure, 2 invalid credentials ?, 3 invalid IP address ? |
| 5 | `INTERFACE` | 0 down, 1 up (internal, not published) |
| 6 | `UI_REQUEST` | [Credential request](#credential-requests) |
| 7 | roaming | 0 start, 1 end |

`NotifManager` also handles `WNF_ENTR_WIFI_POLICY_VALUE_CHANGED` (bit mask of the changed policies): 0x1 `AllowWiFi` (activates or releases trigger 0x1), 0x2 `AllowInternetSharing` (releases trigger 0x2), 0x4 automatic connection (`SetAutoConnectStatus` 3 or 0), 0x10 manual configuration.

### Plugins

`PluginManager` (0x10046390) has room for 5 plugins, all in this DLL: `AuthPlugins` (a container for `HotspotPlugin` then `HijackedPlugin`), `WiFiUxPlugin` and `CrowdsrcPlugin`. A plugin is a `_WIFI_USER_PLUGIN` structure of 0xD8 bytes:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 128 | `WCHAR[64]`: name |
| 0x80 | 12 | Pointers to `Initialize`, `Uninitialize`, `PostInitialize` |
| 0x8C | 40 | `InterfaceStateChanged`, `PowerStateChanged`, `ConnectionStateChanged`, `AvailableNetworkListChanged`, `RoamingStateChanged`, `ConnectivityStateChanged`, `WlanNotificationCallback`, `ActionRequiredStateChanged`, `SignalStrengthChanged`, `PreprocessList` |
| 0xB4 | 20 | `ConfigureNetwork`, `ClaimConnectionAuthentication`, `HandleCredentialRequest`, `PerformAdditionalAuthentication`, `GetAuthenticationState` |
| 0xC8 | 16 | `GetAuthPluginsStatus`, `SetAuthPluginsStatus`, `GetAuthPluginStatusString`, `ProvisionHotspotApp` |

`Initialize` receives a `_WIFI_USER_INTERFACE`, a table of 21 pointers to functions of the service (interface, power and connection states, network lists, strings, `StartScan`, `UpdatePendingAuthentication`, `IndicateConnectivityState`, `SetActionRequiredState`, …).

#### WiFiUxPlugin

Publishes `WNF_WIFI_CONNECTION_STATUS`, a bit mask (`WiFiUxPluginPublishWiFiState`):

| Bits | Meaning |
|------|---------|
| 0x1 | Wi-Fi interface present |
| 0x2 | Radio on |
| 0x4 | Networks available |
| 0x8 | Connecting |
| 0x10 | Waiting for an IP address |
| 0x20 | Connected |
| 0x40 | Internet sharing (SoftAP) on |
| 0x80 | Action required on a network (toast) |
| 0x300 | Signal strength: 0, 0x100, 0x200 or 0x300 |
| 0x400 | Limited connectivity; removed unless `Config\PublishLimitedConnectivity` is 1 |
| 0x800 | Connected to a network with a dwell time of 1 h or more (average ?), or with flag 0x40 |
| 0x1000 | `Config\Power` is 1 (Wi-Fi turned on by the user) |

It also plays the sounds `WiFiConnected` / `WiFiDisconnected` (`PlayEventSound`), shows toasts that open the Wi-Fi settings (`app://5B04B775-356B-4AA0-AAF8-6491FFEA5623/…`) and keeps the Internet sharing settings (`ICSSVC` [keys](#registry), default SSID `Windows Phone`). `BluetoothStateChanged` (0x1005830C) tests bit 0x2 of `WNF_BLTH_BLUETOOTH_STATUS` ([BtConnectionManagerService.dll](./btconnectionmanagerservice.md#wnf-states)): when it's clear, the time is stored in `BlueToothOffTime` (if not already done); when it's set, this value is zeroed.

#### Captive portal (HijackedPlugin)

A thread (`ProbeThreadStart`, 0x1005A54C) checks whether the connected network gives access to the Internet, unless the network is in the ignore list. `CHijackedProbe::ProbeNCSI` (0x1005C2F4) requests `http://www.msftncsi.com/ncsi.txt` (`ipv6.msftncsi.com` in IPv6) with WinHTTP and the Connection Manager client id `WiFiConnSvcProbe`, and compares the answer with `Microsoft NCSI`. Status 301, 302 and 307 are handled as redirections by a captive portal, any status other than 200 as a failure. The server, the path and the expected text can be replaced by the cloud settings `PinholeDefaults`.

When a captive portal is found, the state becomes `HIJACKED` and its URL is available through `WiFiUserGetHijackedUrl`.

The probe is repeated after 1, 3 or 6 s according to the state (`UpdateProbeWait`, 0x1005BDF8), and also when the screen turns on, on `WNF_SYNC_REQUEST_PROBE`, and when the TCP stack reports a retransmission timeout on the Wi-Fi address while the NIC is awake (NSI notification).

On a captive portal, `StartCPAssist` (0x1005AE40) can run `WiFiCPAssist.exe` to log in automatically. Parameters: `-id <n> -ip <ip> -mac <mac> [-output <file>] [-name "…"] [-email "…"] [-phone "…"]`; the name, email and phone are those of the `CPCredential*` [values](#registry). With `Config\BruteForceCaptivePortal` = 1, a built-in script is written in `instructions.xml` first.

#### Hotspot offload (HotspotPlugin)

Connects to the Wi-Fi hotspots of the mobile operators. The networks come from:

- **hosted plugins**: the subkeys of `HotspotOffload\Plugins` (except `aaa`), run in `hotspothost.exe`. `LaunchHostProcess` (0x100651B8) starts it with a GUID as parameter and waits up to 8 s for `WNF_WIFI_HOTSPOT_HOST_READY`, whose data is this GUID in text; the calls then go through [RPC](#rpc-clients);
- **hotspot applications**: provisioned with an XML document by `WiFiUserProvisionHotspotApp`, woken by a System Events Broker event (`SebCreateNetOperatorHotSpotAuthEvent`). The service registers the COM class `CLSID_HotspotAuthEngine` {fc5eeaf6-2001-11df-adb9-f4ce462d9137} and the task `WiFi-Hotspot-App-Servicing`.

The plugin follows the SIM and the modem through the cellular [WNF states](#wnf-states).

#### CrowdsrcPlugin

Collects statistics on the connections and the scans (BSSID, SSID, authentication, signal, …) in JSON and uploads them through a data collection COM object (`DcpUploader`).

### Automatic connection (AutoConnectManager)

`AutoConnectManager` (0x10077834) is Wi-Fi Sense. After each scan it looks up the visible networks in the [network tiles](#network-tiles) and the [shared passwords](#password-sharing), computes weights (`ComputeNetworkWeights`), adds the chosen networks to the Connection Manager as connections of type {98af6531-…}, publishes `WNF_WIFI_PROFILE_LIST_UPDATED` and connects. The user settings are the bits 0x1, 0x2 and 0x4 of `AutoConnectUserSettings` (meaning ?). A network that fails is refused for a time that depends on the cause (`AutoConnect` [values](#registry)).

The global parameters (`WifiAutoConnectConfig`) come from the cloud settings under `HKLM\Software\Microsoft\DataCollection`.

#### Network tiles

`NetworkTileManager` downloads the known public hotspots around the phone, by map tile. The server is the endpoint `SCMFrontEndWebRole` of `Epd.dll`, with the requests `v2/api/tileinfo/quadkeys`, `v2/api/tileinfo/locations`, `v2/api/tile` and `v1/api/networkinfo`, the client certificate of `GwpCPC!GetGWPCert` and a Microsoft account ticket. The download is scheduled by the task `SCM-Fast-Tile-Download` (every 180 min by default). A change is announced by `WNF_WIFI_TILE_UPDATE`. The transfers hold an activation of the [power dependency coordinator](./wptimesvc.md#pdc-activation) (`\PdcPort`, client 55; 61 for the password sharing).

#### Password sharing

`ProfileSharingUploadManager` and `CredSharingManager` exchange the Wi-Fi passwords with the contacts of Outlook.com (`ABCH`), Skype (`ABCH-SKYPE`) and Facebook (`FACEBOOK`), through the endpoint `Network.WifiCredShare.SocialProfiler` (`v1/connect/?b=…`, `v1/net/status`; headers `X-WP-Device-ID` and `X-WP-MSA-Token`). The task `WiFi-Social-Network-Sync` runs every `SocialNetworkSyncPeriod` minutes, with the condition `WNF_CNET_NON_CELLULAR_CONNECTED`.

### RPC server

`RpcManager::Initialize` (0x1002F278) uses `ncalrpc` with a dynamic endpoint (security descriptor `DefaultRpcAccess`) and registers the interface `{af7fead8-c34a-461f-8894-6d6f0e5eddcd}` version 1.0 (0x100036A0, dispatch table 0x10002700) with `RpcServerRegisterIf3`: flags 0x29, at most 1234 calls, security descriptor `WiFiUserApi\Interface` of [SecRuntime.dll](./secruntime.md).

Each procedure checks a capability of the caller (`VerifyCapability`, 0x1002F46C: impersonation then `CapabilityCheck`; error 5 if missing). All return a `DWORD`: 21 = manager not ready, 5023 = invalid state, 1460 = timeout, 1260 = refused by a policy, 87 = invalid parameter.

Capability: **B** = `ID_CAP_WIFI_BASIC` or `ID_CAP_WIFI_ADMIN`, **A** = `ID_CAP_WIFI_ADMIN`, **W** = `ID_CAP_WIFI_BROWSER` or `ID_CAP_WIFI_ADMIN`, **T** = `ID_CAP_BUILTIN_TCB`.

| Opnum | Procedure | Address | Capability | Parameters | Use |
|-------|-----------|---------|------------|------------|-----|
| 0 | `WiFiUserGetInterface` | 0x1002F5A4 | B | out `_WIFI_INTERFACE_INFO` (0x214 bytes) | Wi-Fi interface |
| 1 | `WiFiUserSetAlwaysSendUIRequests` | 0x1002FE78 | B | DWORD | ? |
| 2 | `WiFiUserSetPowerState` | 0x1002F608 | A | enum state (0 / 1), DWORD trigger | Activates / releases a [power trigger](#radio-and-power) |
| 3 | `WiFiUserSetPowerStateAsync` | 0x1002F684 | A | same | Same, asynchronous |
| 4 | `WiFiUserGetPowerBackOnOption` | 0x1002F750 | B | out enum option, out DWORD | [Turn back on option](#radio-and-power) |
| 5 | `WiFiUserSetPowerBackOnOption` | 0x1002F7B8 | A | enum option, DWORD seconds |  |
| 6 | `WiFiUserSetPromptingState` | 0x1002F7EC | A | state | `Config\Prompting` |
| 7 | `WiFiUserSetScanMode` | 0x1002F5D8 | A | mode |  |
| 8 | `WiFiUserStartScan` | 0x1002F890 | B | DWORD | Passive scan |
| 9 | `WiFiUserScanForHidden` | 0x1002F8C4 | A | `DOT11_SSID *` | Scan for a hidden network |
| 10 | `WiFiUserConfigureNetwork` | 0x1002FA00 | A | `WIFI_NETWORK *`, DWORD, EAP configuration | Adds or changes a network |
| 11 | `WiFiUserStartConnectingToNetwork` | 0x1002FA40 | A | connection name, DWORD, DWORD, credentials (optional) |  |
| 12 | `WiFiUserStopConnecting` | 0x1002FA78 | A | – |  |
| 13 | `WiFiUserStopHijackedConnection` | 0x1002FAA8 | W | – | Deletes the captive portal connection |
| 14 | `WiFiUserSkipHijackedState` | 0x1002FB20 | W | – | Leaves the captive portal state |
| 15 | `WiFiUserDeleteNetwork` | 0x1002FB5C | A | connection name, DWORD, DWORD |  |
| 16 | `WiFiUserGetNetworkExtensibleConnectionState` | 0x1002FD5C | B | out state | State of the additional authentication |
| 17 | `WiFiUserGetNetworkExtensibleConnectionString` | 0x1002FD8C | B | connection name, out DWORD |  |
| 18 | `WiFiUserGetHijackedUrl` | 0x1002FDC0 | B | out URL | URL of the captive portal |
| 19 | `WiFiUserPreProcessNetwork` | 0x1002FF80 | B | in/out `WIFI_NETWORK *` | Completes the data of a network |
| 20 | `WiFiUserGetPowerState` | 0x1002F700 | B | out enum state, out DWORD |  |
| 21 | `WiFiUserGetPromptingState` | 0x1002F814 | B | out state |  |
| 22 | `WiFiUserGetConnectionState` | 0x1002FB88 | B | out state, out connection name | [Connection state](#connections) |
| 23 | `WiFiUserGetScanMode` | 0x1002F858 | B | out mode |  |
| 24 | `WiFiUserGetAvailableNetworkList` | 0x1002F9A0 | B | out count, out list | Visible networks |
| 25 | `WiFiUserGetNetworkBssList` | 0x1002F8F4 | B | `DOT11_SSID *`, DWORD, DWORD, out count, out list |  |
| 26 | `WiFiUserGetSocialNetworkList` | 0x1003009C | B | out count, out list | [Password sharing](#password-sharing) |
| 27 | `WiFiUserSetSocialNetworkStatus` | 0x100300E4 | A | string, DWORD, string (optional), string (optional) |  |
| 28 | `WiFiUserGetExchangeOptInState` | 0x10030120 | B | out state |  |
| 29 | `WiFiUserSetExchangeOptInState` | 0x10030154 | A | state |  |
| 30 | `WiFiUserSetNetworkExchangeState` | 0x10030178 | A | connection name, enum, string (optional) |  |
| 31 | `WiFiUserGetNetworkBssidList` | 0x100301A4 | A | connection name, out count, out list |  |
| 32 | `WiFiUserSendSharedNetworks` | 0x10030208 | A | – | Uploads the shared networks |
| 33 | `WiFiUserGetSharedPassword` | 0x10030224 | T | string, string, out string | Shared password |
| 34 | `WiFiUserGetOptInStatusTestHook` | 0x10030280 | T | out string | Test |
| 35 | `WiFiUserGetCurrentBssEntry` | 0x1002F964 | B | out BSS entry |  |
| 36 | `WiFiUserGetSupportedEapTypes` | 0x10030050 | B | out count, out list |  |
| 37 | `WiFiUserGetRequestDetails` | 0x1002FC28 | A | request id, out DWORD, out DWORD, out data | [Credential request](#credential-requests) |
| 38 | `WiFiUserSendRequestedCredentials` | 0x1002FC94 | A | request id, credentials | Answer to the request |
| 39 | `WiFiUserGetHotspotStatus` | 0x1002FDF0 | B | out status |  |
| 40 | `WiFiUserSetHotspotStatus` | 0x1002FEB4 | B | status |  |
| 41 | `WiFiUserGetHotspotStatusString` | 0x1002FEF0 | B | out string |  |
| 42 | `WiFiConnSendUiRequest` | 0x1002FCC8 | A | DWORD, DWORD, data, out credentials | Creates a credential request and waits for the answer |
| 43 | `WiFiUserGetAdapterInfo` | 0x1004B03C | A | out adapter information |  |
| 44 | `WiFiUserSetStaticAdapterProperties` | 0x1004B0D4 | A | two structures | [Static IP](#connections) |
| 45 | `WiFiUserGetStaticAdapterProperties` | 0x1004B46C | A | out ? |  |
| 46 | `WiFiAddAdapterIpAddressEntry` | 0x1004B6FC | A | GUID, address, BYTE, BYTE, DWORD, DWORD | `CreateUnicastIpAddressEntry` |
| 47 | `WiFiRemoveAdapterIpAddressEntry` | 0x1004B770 | A | ? | `DeleteUnicastIpAddressEntry` |
| 48 | `WiFiGetAdapterIpAddressEntries` | 0x1004B7C8 | A | ? |  |
| 49 | `WiFiUserGetDecryptedWlanProfile` | 0x100302CC | `ID_CAP_WIFI_PROFILE_ADMIN` | connection name, out XML | `WlanGetProfile` with `WLAN_PROFILE_GET_PLAINTEXT_KEY`: gives the password in clear |
| 50 | `WiFiTestSetActionRequired` | 0x10030AA0 | T | ? | Test |
| 51 | `WiFiTestGetAutoConnectNetworksList` | 0x10030AC8 | T | ? | Test |
| 52 | `WiFiUserForceLowPowerState` | 0x10030B00 | T | state | NIC sleep state |
| 53 | `WiFiUserGetAutoConnectStatus` | 0x10030300 | `ID_CAP_WIFI_BASIC`, `_BROWSER` or `_ADMIN` | out status | Wi-Fi Sense settings |
| 54 | `WiFiUserSetAutoConnectStatus` | 0x10030694 | B | status | `AutoConnectUserSettings` |
| 55 | `WiFiUserFreeTileManagerMemory` | 0x100306C4 | B | – |  |
| 56 | `WiFiUserProvisionHotspotApp` | 0x10030724 | `ID_CAP_CSP_WIFI_HOTSPOT` | 3 strings, out string | [Hotspot application](#hotspot-offload-hotspotplugin) |
| 57 | `WiFiUserGetAutomaticState` | 0x10030778 | B | ? | Automatic connection of a network |
| 58 | `WiFiUserSetAutomaticState` | 0x10030750 | A | ? |  |
| 59 | `WiFiUserRequestLocalAccess` | 0x100307AC | A | – |  |
| 60 | `WiFiUserGetProvideCaptivePortalDetailsStatus` | 0x100307C8 | B | out status |  |
| 61 | `WiFiUserSetProvideCaptivePortalDetailsStatus` | 0x10030820 | A | status |  |
| 62 | `WiFiUserGetCaptivePortalSetting` | 0x10030864 | B | ? | Name, email, phone |
| 63 | `WiFiUserSetCaptivePortalSetting` | 0x1003089C | A | ? |  |
| 64 | `WiFiUserDisconnect` | 0x100308C8 | A | – | Temporary blacklist + `WlanDisconnect` |
| 65 | `WiFiUserGetNetworkFavoriteState` | 0x1003097C | B | connection name, out state |  |
| 66 | `WiFiUserSetNetworkFavoriteState` | 0x10030954 | A | connection name, state |  |
| 67 | `WiFiUserSendTurnOnHint` | 0x100309B0 | A | ? | Cortana rule ? |
| 68 | `WiFiUserSendEncourageHint` | 0x10030A00 | A | GUID | Cortana rule ? |
| 69 | `WiFiUserGetMediaStreamingState` | 0x10030B2C | A | ? |  |

### RPC clients

| Interface | Server (security object) | Opnums used |
|-----------|--------------------------|-------------|
| `{33d84484-3626-47ee-8c6f-e7e98b113be1}` 2.0 | [TaskSchedulerSvc.dll](./taskschedulersvc.md#rpc) (`ITaskSchedulerSvcRpc\Server`) | 0 `TaskSchedulerCreateSchedule`, 1 `TaskSchedulerDeleteSchedule`, 11 `TaskSchedulerGetPublishStateName`. Binding: `TaskSchedulerInit` (0x10053568), up to 3 retries 500 ms apart |
| `{8886fd68-c4db-4890-b133-6c5c276d0b2b}` | Cortana rules service (`IRulesService\Server`), binary not identified | 2 `CreateCortanaRuleId`, 5 `CancelCortanaRuleInstance`, 7 `SuspendCortanaRuleInstance`, 11 `GetCortanaRuleInstances` (methods of `WiFiConnection`) |
| `{8e7abfd2-75c6-44d6-acb4-54dac7e87bd6}` 1.0 | Microsoft account tickets (`MSATicket\Server`), binary not identified | 4 `MSAGetTickets` (0x100567EC) |
| `{5b165a04-4c9b-4221-b0a2-90711f428dd2}` 1.0 | `hotspothost.exe` (`HotspotHost\Server`) | 0 `RegisterForNotifications` / `UnregisterFromNotifications`, 1 wait for a notification (asynchronous), 2 `OpenHostControlHandle`, 3 `CloseHostControlHandle`, 4 `HostedPluginLoad`, 5 `HostedPluginUnload`, 7 `HostedPluginQuerySupportedSIMs`, 8 `HostedPluginQueryCellularExceptionHosts`, 9 `HostedPluginQueryHiddenNetwork`, 10 `HostedPluginQueryNetwork`, 11 `HostedPluginPreConnectInit`, 12 `HostedPluginStartPostConnectAuth`, 13 `HostedPluginStopPostConnectAuth`, 14 `HostedPluginDisconnectFromNetwork`, 15 `HostedPluginReset`, 16 `HostedPluginPeriodicSendKeepAlive`, 17 `HostedPluginPeriodicCheckForUpdates` |

### WNF states

All well-known, version 1, system scope. The symbolic names come from the symbols of the DLL.

| Name | Owner, sequence | Data | Action |
|------|-----------------|------|--------|
| 0x0880073AA3BC0875 `WNF_WIFI_CONNECTION_STATUS` | `WIFI`, 1 | 4: [bit mask](#wifiuxplugin) | Published; subscribed by [MobileUI.exe](../applications/mobileui.md) |
| 0x0880073AA3BC1075 `WNF_WIFI_CPL_STATUS` | `WIFI`, 2 | 4: bit 0x2 = Wi-Fi settings displayed (`UxInFocus`) | Subscribed and read; publisher not identified |
| 0x0880073AA3BC1875 `WNF_WIFI_CSP_POWER_DEEPSLEEP_STATUS` | `WIFI`, 3 | 4: 0 sleep, 1 wake up (requests), 2 / 3 (status) | Published 0 / 1, subscribed 2 / 3 ([wlancsp.dll](./wlancsp.md#wnf-states)) |
| 0x0880073AA3BC2075 `WNF_WIFI_SERVICE_NOTIFICATIONS` | `WIFI`, 4 | 0x8C: [notification](#notifications) | Published |
| 0x0880073AA3BC2875 `WNF_WIFI_HOTSPOT_HOST_READY` | `WIFI`, 5 | 0x50: GUID in text | Subscribed; published by `hotspothost.exe` ? |
| 0x0880073AA3BC3075 `WNF_WIFI_CSP_STATE` | `WIFI`, 6 | 4: 0 enable, 1 disable, 2 disabled | Published 0 / 1, waits for 2 ([wlancsp.dll](./wlancsp.md#wnf-states)) |
| 0x0880073AA3BC3875 `WNF_WIFI_CONNECTION_ORDER_CHANGE` | `WIFI`, 7 | ? | Published when `ConnOrdering` changes |
| 0x0880073AA3BC4075 `WNF_WIFI_CONNECTION_ACTIVE` | `WIFI`, 8 | 4: 0 active, 1 quiet, 2 / 3 acknowledgements | Subscribed 0 / 1 (trigger 0x400), published 2 / 3 |
| 0x0880073AA3BC4875 `WNF_WIFI_AOAC_STATUS` | `WIFI`, 9 | 4: 0 managed, 1 always on, 2 AOAC hardware | Published by `SetWiFiAlwaysOnWnf` (0x10035420); subscribed: bit 0 clear → `ActivePowerMgmt` = 1 |
| 0x0880073AA3BC5075 `WNF_WIFI_PROFILE_LIST_UPDATED` | `WIFI`, 10 | ? | Published by `AutoConnectManager` for [wlancsp.dll](./wlancsp.md#wnf-states) |
| 0x0880073AA3BC5875 `WNF_WIFI_CONNECTION_SCORE` | `WIFI`, 11 | ? | Published by `SendConnectionUpdateNotification` (0x1007B63C) |
| 0x0880073AA3BC6075 `WNF_WIFI_TILE_UPDATE` | `WIFI`, 12 | 4: counter | Published when the tiles change, subscribed by `AutoConnectManager` |
| 0x41C61D22A3BC3875 `WNF_OS_MONITOR_ON` | `OS`, 7 | 4: 1 = on | Subscribed: trigger 0x100, captive portal probe |
| 0x41C61D22A3BC2875 `WNF_OS_BATTERY_AC_ONLINE` | `OS`, 5 | 4: 0 = external power | Subscribed: trigger 0x200 |
| 0x41C61D22A3BC3075 `WNF_OS_USER_PRESENCE` | `OS`, 6 | ? | Subscribed by `PowerManager`, used by the tile download schedule |
| 0x41C61D22A3BC4075 `WNF_OS_BATTERY_SAVINGS_STATE` | `OS`, 8 | 4: 0 = off | Subscribed: trigger 0x2000 |
| 0x13920028A3BC1075 `WNF_ENTR_WIFI_POLICY_VALUE_CHANGED` | `ENTR`, 2 | 4: bit mask | Subscribed ([policies](#notifications)) |
| 0x418A063EA3BC3875 `WNF_SHL_START_READY` | `SHL`, 7 | 4: 1 = ready | Subscribed |
| 0x0992022FA3BC0875 `WNF_BLTH_BLUETOOTH_STATUS` | `BLTH`, 1 | 4 | Subscribed by `WiFiUxPlugin` |
| 0x41950821A3BC1875 `WNF_LFS_MASTERSWITCH_STATE` | `LFS`, 3 | 4: non-zero = location on ([Geolocation.dll](./geolocation.md#wnf-states)) | Subscribed by `ProfileSharingUploadManager`: location switch |
| 0x41C6193FA3B95C75 `WNF_RW_CA_ENABLED` | `RW`, 171 | 4 | Subscribed once the shell is ready: Cortana enabled (this one is permanent) |
| 0x0288173EA3BC0875 `WNF_SYNC_REQUEST_PROBE` | `SYNC`, 1 | ? | Subscribed: captive portal probe |
| 0x41941B20A3BC0875 `WNF_MUR_MEDIA_UI_REQUEST_WLAN` | `MUR`, 1 | ≥ 0x30 | Base name of the state of the interface, subscribed by `UiRequestManager` |
| 0x1583002EA3BC1875 `WNF_CNET_DPU_GLOBAL_STATE_OFF_TRACK` | `CNET`, 3 | ? | Read before a tile request |
| 0x1583002EA3BC6875 `WNF_CNET_NON_CELLULAR_CONNECTED` | `CNET`, 13 | ? | Condition of the scheduled tasks |
| 0x0D8A0B2EA3BCF875 `WNF_CELL_CSP_WWAN_PLUS_READYNESS` | `CELL`, 31 | ? | Subscribed by `HotspotPlugin` |
| 0x0D8A0B2EA3BC1875 `WNF_CELL_SYSTEM_TYPE_CAN0`, 0x0D8A0B2EA3BD1875 `…_CAN1` | `CELL`, 3 and 35 | ? | Subscribed by `HotspotPlugin` |
| 0x0D8A0B2EA3BC6875 `WNF_CELL_PHONE_NUMBER_CAN0`, 0x0D8A0B2EA3BD7075 `…_CAN1` | `CELL`, 13 and 46 | ? | Subscribed by `HotspotPlugin` |
| 0x0D8A0B2EA3BCC075 `WNF_CELL_HOME_OPERATOR_CAN0`, 0x0D8A0B2EA3BDA875 `…_CAN1` | `CELL`, 24 and 53 | ? | Subscribed by `HotspotPlugin` |
| 0x0D8A0B2EA3BC5875 `WNF_CELL_DEVICE_INFO_CAN0`, 0x0D8A0B2EA3BD6075 `…_CAN1` | `CELL`, 11 and 44 | ? | Subscribed by `HotspotPlugin` |
| 0x0D8A0B2EA3BCA875 `WNF_CELL_REGISTRATION_STATUS_DETAILS_CAN0`, 0x0D8A0B2EA3BD9875 `…_CAN1` | `CELL`, 21 and 51 | ? | Subscribed by `HotspotPlugin` |
| 0x0D8A0B2EA3BE2075 `WNF_CELL_IMSI_CAN0`, 0x0D8A0B2EA3BE2875 `…_CAN1` | `CELL`, 68 and 69 | ? | Subscribed by `HotspotPlugin` |
| 0x0D8A0B2EA3BDF475 `WNF_CELL_CONFIGURED_LINES_CAN0`, 0x0D8A0B2EA3BDFC75 `…_CAN1` | `CELL`, 62 and 63 | ? | Subscribed by `HotspotPlugin` |
| 0x0D8A0B2EA3BC2875 `WNF_CELL_UICC_STATUS_SLOT0`, 0x0D8A0B2EA3BD2875 `…1` | `CELL`, 5 and 37 | ? | Subscribed by `HotspotPlugin` |
| 0x0D8A0B2EA3BE0075 `WNF_CELL_UICC_STATUS_DETAILS_SLOT0`, 0x0D8A0B2EA3BE0875 `…1` | `CELL`, 64 and 65 | ? | Subscribed by `HotspotPlugin` |

### ETW

| Provider symbol | GUID | Use |
|-----------------|------|-----|
| `MICROSOFT_WINDOWSPHONE_CONNECTIVITY_WIFIUSERSVC` | {e5c16d49-2464-4382-bb20-97a4b5465db9} | Service (events below) |
| `MICROSOFT_WINDOWSPHONE_TILEMGRSERVICE` | {9b694f87-000e-4be6-91ac-fe2e50d61a6f} | Network tiles |
| `MICROSOFT_WINDOWSPHONE_CONNECTIVITY_WINJSON` | {4637124c-1d40-4b4d-892f-2aaecf24ff06} | JSON library |
| `MICROSOFT_WINDOWSPHONE_Shell_WpnProxy` | {a6270e87-076e-4b23-b2b5-b11b5a377007} | Toasts |
| `MICROSOFT_WINDOWSPHONE_WiFiHotspotService` | {814182fe-58f7-11e1-853c-78e7d1ca7337} | Hotspot offload |

Events of the service (level 2 = error, 4 = information): 0–44 Connection Manager, 106–109 notifications, 201–232 power, 300–336 scan (keyword 1), 500–522 plugins, 600–610 RPC, 700–718 `WiFiUxPlugin`, 800–811 `AuthPlugins`, 900–961 `HijackedPlugin`, 1000–1047 credential requests, 1100–1164 `CrowdsrcPlugin`, 1200–1217 connection ordering, 1300–1305 `CspManager`, 1400–1408 `PowerManager`, 1500–1513 `RadioManager` (keyword 2), 1601 and above automatic connection.

### Registry

Below `HKLM\System\CurrentControlSet\Services\WiFiConnSvc` (default value in brackets):

| Key | Value | Use |
|-----|-------|-----|
| `Parameters\Config` | `Power` | Wi-Fi switch of the user: 1 = on |
| | `PowerBackOnOption` (1), `PowerBackOnTimer` (3600 s), `PowerBackOnTimestamp` (REG_QWORD) | [Turn Wi-Fi back on](#radio-and-power) |
| | `Prompting` | Prompting state (opnums 6 and 21) |
| | `PowerDelayBacklight` (30000), `PowerDelayAC` (10000), `PowerDelayActivity` (500), `PowerDelayScan` (3000), `PowerDelayPeriodicScan` (5000), `PowerDelayBatterySaver` (30000), `PowerDelayNetworkAvailable` (2000), `PowerDelayConnecting` (100), `PowerDelayLowPowerScan` (3600000) | [Power](#radio-and-power) delays in ms |
| | `ActivePowerMgmt`, `KeepWiFiOnOverride`, `AoAcOverrideLevel` | `ActivePowerMgmt` = 0 or `KeepWiFiOnOverride`: Wi-Fi always on (`WNF_WIFI_AOAC_STATUS` = 1) |
| | `ScanTimer`, `SignalStrengthDelta` (≤ 25), `SmoothZeroPercent` (30), `SmoothPersistPercent` (50), `SmoothResetFactor` (10), `StaleNetworkDetectIntervalInSeconds` | [Scans](#scans) |
| | `EnableWEPDiscovery`, `PublishLimitedConnectivity`, `BruteForceCaptivePortal` | |
| | `SocialNetworkFirstSyncDone`, `SocialNetworkFirstSyncDelay` (3600 s), `SocialNetworkSyncPeriod` (1440 min) | [Password sharing](#password-sharing) |
| `Parameters\Config` ? | `ConnID`, `FavoriteNetworksList`, `EncourageCount`, `EncourageCountMax` | State of `WiFiConnection` |
| | `UseCPCredentials`, `CPCredentialName`, `CPCredentialEmail`, `CPCredentialPhone` and `…State` | [Captive portal](#captive-portal-hijackedplugin) |
| `Parameters\Config\EAP\<name>` | `Supported`, `Method`, `CredType`, `Name`, `Flags` | EAP types offered |
| `Parameters\LowPowerExclusionList\<phone model>` | – | Models without AOAC |
| `Parameters\AutoConnect` | `AutoConnectUserSettings` (0), `ACNetworkCannotBecomeUserConfigured` (1), `HotSpotFastConnect` (1), `AutoConnectAllowedOEM` | [Automatic connection](#automatic-connection-autoconnectmanager) |
| | `L2FailureBackOffTimeMinSecs` (480) and `…RangeSecs` (240), `IpAddressFailureBackOffTimeMinSecs` (600) and `…RangeSecs` (300), `CaptivePortalBackOffTimeMinSecs` (3600) and `…RangeSecs` (3600), `NoInternetBackOffTimeSecs` (3600), `DisconnectedBackOffTimeSecs` (60), `UserActionBackOffTimeSecs` (21600), `LocalAccessBackOffTimeSecs` (300), `UnknownFailureBackOffTimeSecs` (600), `NoCredentialsBackOffTimeSecs` (3600), and the `…Retries` values | Time during which a network is refused, by cause |
| | `ConfirmationScanTimeoutSeconds` (60), `ScannedNetworkCacheTimeSeconds` (120), `CredentialsQueryLifetimeSeconds` (300), `CredentialsCacheLifetimeSeconds` (259200), `CredentialsRequestWaitTimeSeconds` (5) | |
| | `OffloadEnabled` (1), `LogToFile` (read, then forced to 0), `ProvidersList` | [Hotspot offload](#hotspot-offload-hotspotplugin) |
| `Parameters\NetworkTileManager` | `TileDownloadMaxQueueCount` (50), `TileDownloadDistanceInMeters` (500), `TileDownloadForceMinutes` (1440), `TileDownloadScheduleMinutes` (180), `TileDownloadScheduleNonCell` (1), `TileDownloadScheduleAC` (0), `TileDownloadScheduleScreenOff` (0), `UseLocationOverride`, `OverrideLatitude`, `OverrideLongitude`, … | [Network tiles](#network-tiles) |
| `Parameters\NetworkTileManager\WebProxy` | `AlternateEndpointUrl`, `DisableMSAToken`, `DisableSecurity`, `UseINTWPGenuineCert`, `AdditionalHeaders` | Test server |
| `Parameters\SocialNetworks\<network>` | `Name`, `OptInStatus`, `Disabled`, `TokenNeeded`, `ExchangeOptInStatus` | [Password sharing](#password-sharing) |
| `Parameters\CrowdsrcPlugin` | `EnableWifiCrowdsourcing`, `UploadDefaults`, `DailyConnectionLimitPerNetwork`, `WiFiCSRecordCount`, `WifiCSTestEnabled` | [CrowdsrcPlugin](#crowdsrcplugin) |
| `Parameters\BUL` | SSID in hexadecimal | Flags of the network, see [wlancsp.dll](./wlancsp.md#registry) |
| `ConnOrdering` | `1`, `2`, … (REG_SZ) | Order of the networks, read by [wlancsp.dll](./wlancsp.md#registry) |
| `Test` | `HijackedSrvName`, `HijackedObjPath`, `HijackedSpoof`, `EnableTestLogging`, `DisableSecurity`, … | Test hooks |

Others, below `HKLM`:

| Key | Value | Use |
|-----|-------|-----|
| `Software\Microsoft\Windows Phone\HotspotOffload\Plugins\<name>` | `PluginPath`, `PluginRank` | Hosted hotspot plugins; their state is in `…\HotspotOffload\Parameters\Hosted\<name>` |
| `Software\Microsoft\WcmSvc\HotspotAuth\Extensions` | `EventId`, `WnfName`, `Flags` | Events of the hotspot applications |
| `Software\Microsoft\DataCollection\Cloud\Default`, `…\Default` | `WifiAutoConnectConfig`, … | Cloud settings |
| `Software\Microsoft\Shell\SoundsSettings` | `WiFiConnectSoundEnabled` (1) | Connection sounds |
| `System\ControlSet001\Services\ICSSVC\Roaming\Profile` | `SSID`, `Key`, `BtAddr`, `BlueToothOffTime` (REG_QWORD) | Internet sharing: `Key` is 128 random bytes |
| `System\CurrentControlSet\Services\IcsSvc\Settings` | ? | Internet sharing settings |
| `System\CurrentControlSet\Services\Tcpip\Parameters\Interfaces\{GUID}` | `EnableDHCP`, `IpAddress`, `SubnetMask`, `DefaultGateway`, `NameServer`, `Domain` | [Static IP](#connections) |
| `Software\Microsoft\Shell\Oobe` | `Done`, `OobeHeadless`, `NextSection` | State of the first-start wizard |

The name `EnableStaticIP` (value of `Parameters\Config` that [nrsdriver.sys](../drivers/nrsdriver.md) can write) doesn't appear in this DLL.
