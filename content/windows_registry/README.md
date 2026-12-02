# Windows registry

Interesting registry values of Windows Phone 8.1 on the Lumia 520.

| Key | Value | Type | Comment |
|-----|-------|------|---------|
| `HKLM\Software\Microsoft\Phone\Test` | `SuppressInvalidSimDialog` | REG_DWORD | `1` hides the *SIM error* dialog ("The SIM card is missing or invalid…") displayed at boot when the phone has no SIM card. Read at boot (a reboot is needed) by `SimSecurityController` of PhoneShellUI.dll (`PhoneTestHookConfig`): for the SIM states "no SIM" and "invalid SIM", `_GetDialogTypeFromSimState` chooses no dialog instead of `SimSecDialog_SimInvalid` when this value isn't 0 (or when the phone is in retail demo mode). The key exists but is empty by default. See [Developer device configuration](../developer_device/README.md#suppress-the-sim-error-dialog). |
