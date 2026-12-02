## WLANUTIL.DLL

Windows Wireless LAN 802.11 Utility DLL (version resource: `6.3.9651.0 (winbluephone_gdr1.150113-1731)`).  
`WLANUTIL.DLL` contains no code: it's a 12 288-byte forwarder DLL (one 488-byte `.text` section holding the debug and export directories, plus a `.rsrc` section), whose five exports all forward to [WLANAPI.DLL](./wlanapi.md#exports). It keeps the small helper functions (SSID ↔ display name conversions, signal bars, console user check) callable under their older DLL name.  
No client was found: none of the other extracted binaries names `wlanutil` (ASCII search); the users would link to it by name and land in `WLANAPI.DLL`.

Location on the phone: `C:\Windows\System32\WLANUTIL.DLL` ? (extracted with `WLANAPI.DLL`, `WLANSVC.DLL`, [WLANHLP.DLL](./wlanhlp.md), [WLANMSM.DLL](./wlanmsm.md), [WLANSEC.DLL](./wlansec.md), [wlancsp.dll](./wlancsp.md), [WlanCountrySvc.exe](../applications/wlancountrysvc.md) and `WlanProxyDriver.sys`).  

### Imports

None: the DLL has no import directory, and no entry point (`AddressOfEntryPoint` = 0, so no `DllMain`).

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| [WLANAPI.DLL](./wlanapi.md) | Export forwarders `wlanapi.<name>` (resolved by the loader when a client imports or `GetProcAddress`es an export) | Implements every export |
| `en-US\wlanutil.dll.mui` ? | `MUI` resource (language `en-US`) | Resource satellite declared by the MUI configuration; the DLL itself has no string, dialog or message resources besides the version, and the `.mui` file isn't in the extracted files |

### Exports

All exports are forwarded by name; the table gives the forwarder string (in `.text`) and the target export of [WLANAPI.DLL](./wlanapi.md#exports), where the parameters are documented.

| Ordinal | Name | Forwarder (address) | WLANAPI.DLL target | Parameters |
|---------|------|---------------------|--------------------|------------|
| 1 | `WlanIsActiveConsoleUser` | `wlanapi.WlanIsActiveConsoleUser` (0x100010BF) | ordinal 116, 0x1000D760 | none; TRUE if the caller's session is the active console session |
| 2 | `WlanSignalValueToBar` | `wlanapi.WlanSignalValueToBar` (0x100010F4) | ordinal 159, 0x1000D734 | `ULONG quality` → number of bars (0…5) |
| 3 | `WlanSsidToDisplayName` | `wlanapi.WlanSsidToDisplayName` (0x10001127) | ordinal 160, 0x100156D8 | SSID → display string |
| 4 | `WlanStringToSsid` | `wlanapi.WlanStringToSsid` (0x10001156) | ordinal 164, 0x1000D7C8 | string → SSID |
| 5 | `WlanUtf8SsidToDisplayName` | `wlanapi.WlanUtf8SsidToDisplayName` (0x10001189) | ordinal 167, 0x100155B0 | UTF-8 SSID → display string |

The export RVAs point inside the export directory (0x10BF, 0x10F4, 0x1127, 0x1156, 0x1189), which is what makes them forwarders. IDA puts the names of ordinals 1, 3 and 5 one byte earlier (0x100010BE, 0x10001126, 0x10001188), on the data item that holds the terminating zero of the previous name; there is no function in the database.
