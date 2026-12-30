## Oempanel.sys

Nokia Panel Driver (service `NOKIA_PANEL`, ACPI device `ACPI\NOKIA_PANEL\0` = `\_SB.DISP` (`_CID` `ACPINOKIA_PANEL`, `_DEP` on `\_SB.PEP0`, `\_SB.PRXY`, `\_SB.HWN0`, `\_SB.PMIC`, `\_SB.GPU0`), KMDF, build `E:\build_e\subtask\BE09332C_98\output\display\fre\oempanel.pdb`, "Jan 28 2015").  
It is the display "brain" of the Nokia phones: it knows the panel models, builds the MIPI DCS command sequences (power on/off, brightness, CABC, gamma/colour) that the Qualcomm display driver [qcdxkm8930.sys](./qcdxkm8930.md) sends to the panel, and it computes the backlight level from the ambient light sensor (auto-brightness, Lux→Nit tables), the user settings and the battery/power-save state.  
It also drives a few GPIOs (through the resource hub), the capacitive key LEDs (through [hwnled.sys](./hwnled.md)) and, on some panels only, the PMIC WLED backlight block of [qcpmic8930.sys](./qcpmic8930.md). The colour calibration is read from `C:\Windows\System32\DRIVERS\ColorData.bin`.  
Most of the work is done by a dedicated system thread: IOCTLs, timers, registry notifications and power events are posted to it as internal "messages" (`process_ioctl` → `PanelWorkerThread` 0x417434 → `process_type` 0x416C14) and the caller waits for the result.

There's no named `\Device\` object and no symbolic link: the device is opened through its device interface, e.g. `\\?\ACPI#NOKIA_PANEL#0#{0d4a3f63-0d08-49a1-b91c-c60576894174}` (see [Interface GUID](#interface-guid)).

> [!NOTE]
> Until the display driver has registered itself with [IOCTL 0x83214000](#ioctl-0x83214000--display-driver-registration), every other IOCTL fails with `0xC00000A3` STATUS_DEVICE_NOT_READY.

Registries of the driver:  
`HKEY_LOCAL_MACHINE\SYSTEM\ControlSet001\services\NOKIA_PANEL`  
`HKEY_LOCAL_MACHINE\SYSTEM\ControlSet001\Enum\ACPI\NOKIA_PANEL\0`  
`HKEY_LOCAL_MACHINE\SYSTEM\ControlSet001\Control\Class\{4d36e97d-e325-11ce-bfc1-08002be10318}\0081`  

Registry key `HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\NOKIA_PANEL\Parameters\Settings` (opened by `settings` 0x417C34, read by `ReadPanelSettingsFromRegistry` 0x423AF4 and `RegReadAlcRegistries` 0x424190). The first six values are written back with their default when they are missing (`WdfRegistryAssignULong`). Values observed on a Lumia 520 unless stated otherwise:  
| Registry value | value | comment |
|----------------|-------|---------|
| EsdEnabled | 1 | REG_DWORD, default 1. Periodic ESD check of the panel (reset/re-init when it fails) |
| EsdInterval | 0x1388 | REG_DWORD, default 3000. ESD check period in ms |
| EsdFailLimit | 3 | REG_DWORD, default 3 |
| IsUpsideDown | 0 | REG_DWORD, default 0 |
| HwPlatform | 1 | REG_DWORD, default 0. Device context `+0x38AC` |
| Flags | 0 | REG_DWORD, default 0. Device context `+0x38B0`. Bit 0: pulse `Touch\Improved\Enabled` to 0 while the key lights are switched on (see [Key lights and improved touch](#key-lights-and-improved-touch)). Bit 1: ? (tested in `_sub_408DD0`). Bit 2: drive the backlight current through the PMIC WLED (`IOCTL_PM_WLED_*`, see [IOCTLs sent to qcpmic8930.sys](#ioctl-0x80140fa0--ioctl_pm_wled_config)) |
| LIGHT_SRELimitLow/Med/High_Vendor_0/1 | e.g. `0xE3004E20`, `0x88B8`, `0xC350` | Sunlight Readability Enhancement lux thresholds, per panel vendor. Bits 0–23 = lux. The top byte of `SRELimitLow_Vendor_N` is the panel vendor ID (Vendor_0: a value of 0 is replaced by 0xE3). Defaults when missing: Vendor_0 = 5000 / 20000 / 35000 lux with vendor 0xE3, Vendor_1 = 0 |
| LIGHT_CAbcLevel_Vendor_0/1 | 0 | CABC level per panel vendor: bits 0–2 = level, top byte also kept (purpose unknown). `CAbcLevel_Vendor_0` is written back with 2 when it is missing |
| LIGHT_GlassDampingCompensationFactor | 0x64 | Percent applied to the ALS reading ? |
| LIGHT_LedBoostBrightness_1 | 0x16D | ? |
| LIGHT_LedGroup0_Pct … LIGHT_LedGroup3_Pct | 0 | Intensity of the 4 key-LED groups. All 0 on a Lumia 520 (no lit keys), so nothing is sent to [hwnled.sys](./hwnled.md) |
| LIGHT_LedBackButton, LIGHT_LedWinButton, LIGHT_LedSearchButton | 0xF | Key → LED group mapping ? |
| LIGHT_AssertiveDisplayEnabled | (absent) | Assertive Display on/off. When 0 (or when `AD_RegsInUse` is 0) the `AD_*` values are not read. Forced off when `ManufacturingOS\ManufacturingMode` can be read |
| AD_RegsInUse, AD_MaxIterations, AD_TFilterControl, AD_StrengthLimit, AD_CalibrationA…D | e.g. 0, 0x40, 5, 0x80, 0x12, 0x5F, 0, 0 | Assertive Display parameters, each kept as one byte |
| LIGHT_LuxToNitD_LuxIn0…11, LIGHT_LuxToNitD_NitOut0…11 | 0 → 12 nit … 100000 lux → 800 nit | Auto-brightness curve ("D" = day ?), 12 points. Indexes are read from 0 until a value is missing (`read_indexed_ulong_array` 0x424B4C). If the LuxIn and NitOut counts differ or are 0, a built-in 5-point curve is used: 3→20, 10→50, 450→150, 1200→500, 30000→700 (lux→nit) |
| LIGHT_LuxToNitK_LuxIn0…3, LIGHT_LuxToNitK_NitOut0…3 | 0 → 10 nit … | Second curve ("K" = ?), 4 points. Same reading and same fallback as the D curve. Its last non-zero LuxIn is kept as the maximum lux |
| DevicePanelCalibParam | 0xFFFFFF | REG_DWORD. Converged refresh-rate trimming value of the panel ("RRparam", device context `+0xD08`), written by `DevicePanelCalibParam_Save` (0x418BD0). `0xFF` in the low byte = not calibrated. See [Refresh-rate calibration](#refresh-rate-calibration) |

Other registry keys read (and, for the first five and `MotionClarity`, watched with `ZwNotifyChangeKey` by `RegisterRegistryChangeNotify` 0x423D40; the notification is one-shot and is re-armed by `arm_registry_change_notify` 0x423E5C: asynchronous, whole tree, `REG_NOTIFY_CHANGE_LAST_SET`, completion through a work item):  
| Key | Values | Comment |
|-----|--------|---------|
| `HKLM\System\ControlSet001\services\powernotif\Estimations` | ? | Battery estimations |
| `HKLM\Software\Microsoft\Autobrightness` | `ABSManualBrightness` (3 = low, 4 = medium, 5 = high), `ABSMonitorControl` (0 = manual, 1 = auto), `ABSAutoMaxBrightness` | Brightness setting of the Settings app |
| `HKLM\Software\OEM\Nokia\Display` | `PowerSaveState`, `BatteryChargePercent` | |
| `HKLM\Software\OEM\Nokia\BrightnessInterface` | `BrightnessPct` | |
| `HKLM\Software\OEM\Nokia\Display\ColorAndLight` | `UserSettingSreEnabled`, `UserSettingBsmDimmingEnabled`, `UserSettingKeyLightsEnabled`, `UserSettingFingerFilterEnabled`, `UserSettingDarkConditionBrightness`, `UserSettingWhitePoint`, `UserSettingColorSaturation` | Lumia "Display settings" |
| `HKLM\Software\OEM\Nokia\Display\MotionClarity` | `Enabled`, `WindowSize`, `Framecount`, `Overdrive` | Created at panel init if the panel supports MotionClarity, seeded with the driver defaults (except `Overdrive`), then read back and watched for changes. Deleted at init if the panel does not support it. See [MotionClarity](#motionclarity) |
| `HKLM\Software\OEM\Nokia\Display\Lpm` | `OPR_Low`, `OPR_Med` | Low Power Mode (glance screen). Read once at panel init by `init_motionclarity_lpm_registry` (0x423EC8) into device context `+0x38DC` / `+0x38E0` (not watched) |
| `HKLM\Software\OEM\Nokia\lpm` | `Mode` | |
| `HKLM\SOFTWARE\OEM\Nokia\Touch\Improved` | `Enabled` | "Improved touch" setting of the touch screen (glove / high sensitivity mode ?). The key is created (`Enabled` = 1 if missing) and watched by the touch driver [synapticstouch.sys](./synapticstouch.md#hklmsoftwareoemnokiatouch), which writes the value to the controller on each change. Not watched by oempanel.sys: read and written by `_sub_418700` (0x418700) only, see [Key lights and improved touch](#key-lights-and-improved-touch) |
| `HKLM\Software\Microsoft\ManufacturingOS` | `ManufacturingMode` | Read by `RegReadAlcRegistries` (not watched). If the value can be read, Assertive Display is disabled and a flag records whether it is non-zero |
| `HKLM\System\ControlSet001\services\Sensors\ALS\TestInterface`, `…\Sensors\PS\TestInterface` | `Enable`, `Value` | Written by `IOCTL_SET_REGISTRY_VALUE2`. Test override watched by the light/proximity sensor drivers [ltr554als02.sys](./ltr554als02.md) and [qpdst900.sys](./qpdst900.md): `Enable` ≠ 0 replaces the ALS samples by `Value` (milli-lux) / the proximity samples by `Value` ≠ 0 = detected |
| `HKLM\Software\OEM\Nokia\Display` ? | `AidRegistryExist`, `AidRegistry1_1` … `AidRegistry3_9` | ? |

There's no ETW provider: the driver only prints with `DbgPrint` (assertions are printed as `e_DISP_CRASH 1;Assert…` by `Nokia_Panel_Drv_Assert` 0x418C3C).

It communicates with the following devices:  
| Device | Driver | Comment |
|--------|--------|---------|
| — | [qcdxkm8930.sys](./qcdxkm8930.md) | Display miniport. Registers itself with [IOCTL 0x83214000](#ioctl-0x83214000--display-driver-registration) (sent as `0x4000`) and exchanges function-pointer tables: oempanel sends its DCS command sequences through them (`call_qcdxkm8930` 0x405FAC) |
| Interface `{5B9DF049-70D3-4698-8E48-85B26C1AA59F}` | [qcpmic8930.sys](./qcpmic8930.md) | PMIC. `IOCTL_PM_WLED_CONFIG`, `IOCTL_PM_WLED_ENABLE`, `IOCTL_PM_WLED_CONFIG_ADDITIONAL_PARAM` (see below). Opened on interface arrival (`plugPlayCallbackDeviceInterfaceChange_qcpmic8930` 0x417828) |
| Interface `{6B2A25E2-AAF5-482C-99A5-6205CDCC176A}` (`ACPI\QCOM0D50\0`) | [hwnled.sys](./hwnled.md) | Hardware-notification LED driver, used for the key LEDs (IOCTL 0x228000). ACPI node `\_SB.HWN0`: its method `HWNL` returns `Package (10) { 0, 3, 0x0F, 0x14, 0, 3, 1, 4, 2, 5 }` (PMIC index, number of LEDs, 2 LUT parameters, then the RGB LED and LPG channels of each LED: see [hwnled.sys](./hwnled.md#initialization)) |
| `\Device\RESOURCE_HUB\<connection id>` | GPIO controller | Two GPIO lines from the ACPI resources (IOCTL 0x480004 `IOCTL_GPIO_WRITE_PINS`) |
| Interface `{30EBFBF8-DF5F-4D4D-9FC5-A26C7FD1DF4A}` | [msgpiowinphone.sys](./msgpiowinphone.md) | "GPIO Buttons" raw PDO ("TEST_PROXY"). Opened with `ZwOpenFile`; 2-byte button events are written to it with `ZwWriteFile` (see [Test proxy](#test-proxy)) |
| `\BaseNamedObjects\AlsListenerOnOffEvent` | — | Notification event set when the ALS listening starts/stops (`IoCreateNotificationEvent`) |

Power setting callback (`PoRegisterPowerSettingCallback`, `my_PowerSettingCallback` 0x41750C) on `GUID_CONSOLE_DISPLAY_STATE` `{6FE69556-704A-47A0-8F24-C28D936FDA47}`: the 4-byte value (0 = off, 1 = on, 2 = dimmed) is posted to the worker thread as message 0x2C.

### Start-up

1. `DriverEntry` (0x426000) → `WdfDriverCreate` with `EvtDriverDeviceAdd` (0x423560) and `NopEvtDriverUnload` (0x423800, empty).
2. `PanelDeviceCreate` (0x423570, device add): PnP/power callbacks (`EvtDeviceD0Entry` 0x40650C, `EvtDeviceD0Exit` 0x406574, `EvtDevicePrepareHardware` 0x4237E0, `EvtDeviceReleaseHardware` 0x405FA0), an in-caller-context callback (`receive_ioctl_from_wdf_DispathToInCallerContextCallback` 0x406724), `WdfDeviceCreate`, a 0x3938-byte device context, `ReadPanelSettingsFromRegistry`, the 3 device interfaces, the worker thread, timers and work items (`InitWorkerResources` 0x416854), the [thermal cooling interface](#thermal-cooling-interface) (`AddPanelQueryInterface` 0x4234C0), the power setting callback, power capabilities / S0 idle settings, and the default queue (`CreateDefaultIoQueue` 0x423834, `EvtIoDeviceControl` 0x406974).
3. `EvtDevicePrepareHardware` → `ParseGpioConnectionResources` (0x423954): walks the translated resources and keeps the connection resources (type 0x84) of class 1 / type 2 (GPIO I/O, up to 16) at device context `+0x08 + 8*n`. GPIO connection #1 is opened as I/O target `+0x88` and connection #2 as `+0x8C` (`OpenResourceHubIoTarget` 0x4084F8 builds `\Device\RESOURCE_HUB\` + 16-digit hex connection id). Connection #0 is kept but not opened here.

### GPIO lines

Both are written with `GpioWritePin` (0x4238E8), which sends `IOCTL_GPIO_WRITE_PINS` (0x480004) with a 1-byte input buffer:  
| Context | Connection | Use |
|---------|------------|-----|
| `+0x88` | #1 | Panel power/reset sequence (`lcdPanelSwitch_OFF`, `type_0x01`), and `IOCTL_UNKNOWN_7` (`write_pins_IoTarget_GPIO2` 0x409180, the value is **inverted**) |
| `+0x8C` | #2 | Written by `ComputeBacklightLevel` (0x403098) with 1 when the brightness mode has bits `0xC0` set (High Brightness Mode ? `ConfHbmGpio`), cleared on panel off. Only used when `Flags` bit 2 is clear |

GPIO connections of `\_SB.DISP` on the Lumia 520 (`_CRS` from the DSDT, all on the TLMM `\_SB.GIO0`):  
| Connection | Descriptor | Pins | Use by the driver |
|------------|------------|------|-------------------|
| #0 | `GpioIo (Exclusive, PullNone, IoRestrictionNone)` | 0, 100, 101, 102 | Kept, not opened |
| #1 | `GpioIo (Shared, PullUp, IoRestrictionNone)` | 58 | `+0x88`, panel power/reset. GPIO 58 is the `DSI_PANEL_RESET` resource of `\_SB.GPU0` ([qcdxkm8930.sys](./qcdxkm8930.md#lumia-520-acpi-node)), hence `Shared` |
| #2 | `GpioIo (Shared, PullDown, IoRestrictionNone)` | 1 | `+0x8C`, HBM ? |

### Backlight

`ComputeBacklightLevel` (0x403098) computes a 0–255 level (ALS lux → nit curves, user settings, minimum `ctx+0xDFD`, dimming, LPM). Between two points of a curve the value is interpolated linearly by `LinearInterpolate` (0x423494): `y = y0 + (x - x0) × (y1 - y0) / (x1 - x0)` (a zero `x1 - x0` is replaced by 1). The same helper is used when reading the curves (`read_registry`), in `UpdateWledCurrent` and in `process_type`. Then:
* the level is sent to the panel by `call_CreateDisplaySequence_18` (0x41147C) as MIPI DCS commands: `0x51` (set display brightness), `0x53` = `0x24` or `0x2C` (display control: backlight control on, backlight on, + dimming), `0x55` (CABC mode) and the vendor command `0xD7`. The panel controller then dims the backlight (on a Lumia 520 the PM8038 WLED is never touched at run time);
* if `Flags` bit 2 is set, `UpdateWledCurrent` (0x417BD0) also sets the PMIC WLED string current through `sendIoctlQcpmic8930_LedCurrentMilliAmp` (0x41789C);
* otherwise the HBM GPIO (`+0x8C`) is updated.

### Key lights and improved touch

Worker message 0x21 (`process_type` → `_sub_402A2C` 0x402A2C) applies a pending light level. The level slots are 200 bytes apart from `ctx+0x1178` (pending flag `+0x1178`, level `+0x1194`):
* slot 0: the level is posted as message `0x80000017` (display backlight ?);
* the other slots: key lights ? The level is forced to 0 when `ctx+0x13AB` is clear, or `ctx+0x12F0` bit 0 is set, or one of `ctx+0x12E9`, `+0x13FE`, `+0x13F4` is 0. Then `call_KeWaitForSingleObject` (0x402DB8, misleading IDA name) applies it: under a mutex (`.data:0x4212A0`), and only when the hwnled I/O target is open (`ctx+0x12A8`), it rewrites the settings of the [HWN set state buffer](#ioctl-0x228000--hwn-set-state-) (`ctx+0x129C`) for each LED group whose `LIGHT_LedGroupN_Pct` (`ctx+0x13EC`, words) is not 0: level ≠ 0 → mode 1 (on), intensity = `LIGHT_LedGroupN_Pct`, duty cycle = level; level 0 → mode 0 (off), intensity, period and duty cycle = 0. The work item (`EvtWdfWorkitem_sendHwnLedConfiguration`) is queued only when one of these fields changed. The level is also forced to 0 when `ctx+0x13FE` is 0, or when `ctx+0x12F0` bit 1 is set and `ctx+0x13FD` is 0.

When `Flags` bit 0 is set and the key lights go from off to on (previous level 0, kept in `.data:0x421171`):
1. `_sub_418700` reads `HKLM\SOFTWARE\OEM\Nokia\Touch\Improved\Enabled` and writes 0;
2. if the old value was ≠ 0: wait 1 ms (`KeDelayExecutionThread`) and clear `.data:0x421194`;
3. the key lights are switched on;
4. if the old value was ≠ 0, `_sub_418700` writes it back.

So the improved-touch mode is briefly turned off while the key lights come on. [synapticstouch.sys](./synapticstouch.md#hklmsoftwareoemnokiatouch) watches this key and writes each change to the touch controller. Turning the lights on may disturb the capacitive buttons ?  
This doesn't happen with the default `Flags` = 0. A Lumia 520 has no key lights anyway (`HKLM\SYSTEM\TOUCH\BUTTONS\BACKLIGHT` `LedCount` = 0).

### Panels

The panel identity comes from the ACPI method `DPID` of the panel device. At init, `initDeviceContext` calls `AcpiEvalDPID` (0x423A1C). It sends `IOCTL_ACPI_EVAL_METHOD` (0x32C004) to the device's default I/O target and expects an integer result. `init_values` (0x40B930) splits that integer into three bytes:  
| Byte | Device context | Meaning |
|------|----------------|---------|
| 0 | `+0xD70` | Panel model id (table below) |
| 1 | `+0xD78` | Panel revision |
| 2 | `+0xD74` | Panel vendor (`0xC1`, `0xE3` or `0xFE` = Samsung) |

If the method fails or does not return an integer, the driver uses `0xE380B0`: model 0xB0 (Jessica), revision 0x80, vendor 0xE3.

On the Lumia 520 `\_SB.DISP.DPID` returns `Package (1) { 0x00E380C0 }`: model 0xC0 (Race), revision 0x80, vendor 0xE3 (CMI). That's a package, not a plain integer, and its revision (0x80) differs from the 0x85 reported by `IOCTL_DISPLAY_ID_QUERY` (see below). So the revision seen at run time doesn't come from `DPID` alone. It's not known whether the driver accepts the package, or falls back to its default and later reads the real ID from the panel ? (`DisplayDxe`, the display driver of the [UEFI](../boot/uefi.md), does read it from the panel, with the DSI commands `DAh`, `DBh` and `DCh`.)

When `init_values` reports a new panel, its callers (`type_0x80000007` 0x409714, i.e. `IOCTL_DISPLAY_ID_QUERY`, and `_sub_40B32C`) call `_sub_408DD0`, then `init_motionclarity_lpm_registry` (0x423EC8, see [MotionClarity](#motionclarity)) and `load_colordata_bin`. For Herwood (182) with revision ≤ 0x85 and Jasmine (188) with revision < 0x88, both from vendor `0xFE` (Samsung), they also clear the dword at device context `+0x10E0` (meaning ?). `type_0x80000007` then returns the id as `model | revision << 8 | vendor << 16`.

The panel model id is at device context `+0xD70`. `findDisplayCodeName` (0x4146CC) gives the code names; many functions (`call_CreateDisplaySequence_*`) switch on it:  
| Id | Code name |
|----|-----------|
| 176 (0xB0) | Jessica |
| 177 (0xB1) | Wendy |
| 179 (0xB3) | Teisko |
| 180 (0xB4) | Wavehouse |
| 182 (0xB6) | Herwood |
| 186 (0xBA) | Watson |
| 188 (0xBC) | Jasmine |
| 191 (0xBF) | Suvi |
| 192 (0xC0) | Race |
| 193 (0xC1) | Aurora |
| 194 (0xC2) | Tanya |
| 195 (0xC3) | Barclay |
| 196 (0xC4) | Smokey |
| 198 (0xC6) | Jaywalk |
| 202 (0xCA) | Tara |
| 204 (0xCC) | Barbie |
| other | "UNKNOWN display" |

Panel vendor (`find_vendor` 0x404734, byte at `+0x13C4`): `0xC1` = LgDisplay, `0xE3` = CMI, `0xFE` = Samsung, other = "Unkown vendor".  
On a Lumia 520 `IOCTL_DISPLAY_ID_QUERY` returns `C0 85 E3 00` (ID `0xE385C0`): model 0xC0 = 192 **Race**, vendor 0xE3 **CMI** (confirmed by `IOCTL_PRINT_PANEL_INFO`: `ID: 0xE385C0, CMI - Race`). Race is not one of the panels whose power-on sequence programs the PMIC WLED (198, 204).

### Panel info

Excerpt of the `IOCTL_PRINT_PANEL_INFO` report on a Lumia 520 (`wp81powertool -q oempanel`, auto-brightness off, brightness "high"):
```
Ver: Jan 28 2015, 15:58:07. Runtime 12 mins. Rel

DISPLAY:
 * ID: 0xE385C0, CMI - Race
 * Size: 480x800 pxl, 52x86 mm
 * ESD resets: 0, reasons 0x0, 146 cnt
 * Refresh avg:   16629 us & 1900 vsyncs
 * RRparam 0xffffff Updates 3057
 * Disp ON: 12 mins (=731 secs), 1 cnt
 * DSI errors: 0x0 (0x0 0x0), 0 cnt

LPM:
 * Settings: 0-0, 0lux, 0%, 0 sec
 * Backlight: 0/255, 0lux, 0 gets
 * Content: 0 OPR, 150 OPRlow 400 OPRmed

LIGHTS:
 * Illuminance: 1 lux, change cnt: 1, 1
 * Brightness: 255/255, 100% = 325 nits
 * SRE: param 0x0, 100% (setting ON)
 * HBM: param 0x0, GPIO 0x0
 * Keyleds: 0%, err 0x0, sett 1, 2 cnt
 * Proximity: Not detected
 * UseCases: 0x0, ABS cnt 1 5%, Man, 1 cnt
 * Reg IF scaler: 100%, 0 cnt
 * Dark end setting: 50
 * Transitions: Display ready, Keys ready
 * Service errs: 0x0, ret 0x0 0x0, 1 instance
 * Scalers: userS 120% glass 100%, disp 100%
 * Conf (nit): l/m/h=70/180/325, max 325
 * Conf HBM (nit): l/m/h=0/0/0 (GPIO=365)
 * Conf SRE (lux): l/m/h=20000/35000/50000 (20000/35000/50000)
 * Conf keys: 1=0%, 2=0%, 3=0%, 4=0%

COLOR MGMT:
 * Gfx: Sat 110% (110%), WP 100.00% (100.00%)
 * ADisp registry: Disabled
 * ADisp: Inactive, 0 luxes, 0 light-%
 * ADisp: Disp: streL 255, A:18, B:95, C:0, D:0
 * ILut: red[0] 0x0, green 0x0, blue 0x0
 * Matrix: [0][0] 0x0
 * OLut: red[0].start   0, offset 9056, gain 0 1
           green[0].start 0, offset 7195, gain 0 1
           blue[0].start  0, offset 8906, gain 0 1

MISC:
 * Thermal: 100 %, 0 cnt
 * BattSaver: Inactive (setting ON 0) 0 cnt
 * Batt: 100 %, charger is not attached, 0 cnt
 * AID: 0 Current Level 0
```
(followed by three 36-entry "AID curve" tables, all 0).

Notes on this output:
* "Conf (nit) l/m/h=70/180/325" are the nit targets of the low/medium/high manual brightness settings (`ABSManualBrightness` 3/4/5), max 325 nit (same value as `IOCTL_DISPLAY_SIZE_QUERY`).
* "Conf SRE (lux)" matches the `LIGHT_SRELimit*` registry values (0x4E20 = 20000, 0x88B8 = 35000, 0xC350 = 50000).
* "ADisp: … A:18, B:95, C:0, D:0" matches `AD_CalibrationA…D` (0x12, 0x5F, 0, 0); Assertive Display is disabled.
* "HBM … GPIO 0x0" and "Conf HBM (nit) 0/0/0": High Brightness Mode is not configured, so the GPIO `+0x8C` stays low.
* "Keyleds 0%", "Conf keys 0%": no key LEDs (`LIGHT_LedGroupN_Pct` = 0).

### Refresh-rate calibration

`CalibrateRefreshRate` (0x415520) trims a panel-specific parameter ("RRparam", device context `+0xD08`) so that the measured frame period (`+0xD68`, average in µs over `+0xD64` vsyncs, "Refresh avg" in the [panel info](#panel-info)) gets close to **16667 µs (60.00 Hz)**. It switches on the panel model (`+0xD70`):  
| Model | Panel | Routine | Default | Range | Step |
|-------|-------|---------|---------|-------|------|
| 0xB0 | Jessica | `RrCalib_Jessica` 0x414C68 | ? | ? | ? |
| 0xB1, 0xB4 | Wendy, Wavehouse | `RrCalib_WendyWavehouse` 0x414F94 | 132 | 84–196 | 10 × error / 177, multiple of 4. Only for vendor `0xFE` (Samsung) with panel revision (`+0xD78`) > `0x83`, otherwise `0xC00000BB` |
| 0xB3 | Teisko | `RrCalib_Teisko` 0x415030 | 28 | 14–56 | 100 × error / 3890 |
| 0xBA | Watson | `RrCalib_Watson` 0x415114 | 16 \| 96 << 8 | low byte 16–254, high byte 92–96 | error / 20, carried into the high byte |
| 0xBC, 0xBF, 0xC2 | Jasmine, Suvi, Tanya | `RrCalib_JasmineSuviTanya` 0x4150AC | 221 | 214–240 | error / 75 |
| 0xC4 | Smokey | `RrCalib_Smokey` 0x4151E4 | ? | ? | ? |
| 0xCC | Barbie | `RrCalib_Barbie` 0x415490 | 0x2000 | 2–176 (both bytes) | error / 16, dead band 16640–16667 µs |
| other | — | — | — | — | Nothing done (returns 0) |

"error" is the difference between the measured period and 16667 µs; the default is used when the low byte of the parameter is `0xFF`. The routine returns `0xC00000A3` when the parameter changed (used as "measure again", not as an error) and 0 when it is unchanged.

It is called, once more than 1200 vsyncs (`+0xD64` > 0x4B0) have been measured, by:
* `type_0x8000001C` (periodic message): parameter changed → the vsync count and average are reset to measure with the new value; unchanged → converged, saved to the registry value `DevicePanelCalibParam` (`DevicePanelCalibParam_Save`);
* `type_0x2B` (sent at LCD off): same, then the panel is switched off (`type_0x02`).

The parameter is presumably sent to the panel (oscillator / frame-rate register) in the power-on sequences (not traced).  
On a Lumia 520 the panel (Race, 0xC0) is not calibrated: `DevicePanelCalibParam` stays `0xFFFFFF` ("RRparam 0xffffff") with a measured period of 16629 µs (≈ 60.1 Hz).

### MotionClarity

MotionClarity is a panel feature set by a vendor DCS register; it seems to reduce motion blur (`Overdrive`, a window of frames ?). Its state is a block of 5 bytes in the device context:  
| Device context | Registry value | Meaning |
|----------------|----------------|---------|
| `+0x1055` | — | Panel supports MotionClarity (set at panel init; where ?) |
| `+0x1056` | `Enabled` | On/off |
| `+0x1057` | `WindowSize` | |
| `+0x1058` | `Framecount` | |
| `+0x1059` | `Overdrive` | Read only, never written back by the driver |

`init_motionclarity_lpm_registry` (0x423EC8), called after the panel id is known:
* panel without MotionClarity: deletes `HKLM\Software\OEM\Nokia\Display\MotionClarity` if it exists;
* otherwise creates the key (creating `Software\OEM\Nokia\Display` one level at a time if needed). If the key is new, it writes `Enabled`, `WindowSize` and `Framecount` with the driver defaults. It then reads the four values (`read_motionclarity_settings` 0x4189DC) and registers a change notification (`on_motionclarity_registry_change` 0x42380C). On a change, it re-arms the notification and posts message 0x1A to the worker thread;
* in both cases it then reads `Display\Lpm` `OPR_Low` / `OPR_Med`.

Message 0x1A (`process_type`): returns `0xC00000BB` STATUS_NOT_SUPPORTED if the panel has no MotionClarity. Otherwise it re-reads the registry values and, if `+0xCC3` is set (display on ?), sends them to the panel with `call_CreateDisplaySequence_36` (0x413BD4). The same sequence is also appended to the power-on sequences built by `call_CreateDisplaySequence_5`, `_6` and `_7`:
1. if `WindowSize` ≠ 0: DSI long write (data type 0x39) of vendor command `0xDF` with 2 parameters `WindowSize`, `Framecount`;
2. DSI short write (data type 0x15) of vendor command `0xDD` with 1 parameter: `0x11` (`0x19` if `Overdrive` ≠ 0), `| 0x04` if `Enabled`, `| 0x02` if `WindowSize` = 0 and `Framecount` ≠ 0. If neither `WindowSize` nor `Framecount` is set, the parameter is 0.

Nothing is sent when `+0x1055` is 0. The command buffers are static: `0xDF` at `.data:0x420448`, `0xDD` at `.data:0x42055C`. They lie in the `.data` area 0x420000–0x422000, where IDA found false functions (named `bad_*` in the database).

### ColorData.bin

`load_colordata_bin` (0x404D2C) opens `\??\C:\Windows\System32\DRIVERS\ColorData.bin`, reads a 20-byte header (magic `0x6E646264`, "dbdn" ?) then 12-byte records, and looks up the entry of the current panel (`+0xD70`, `+0xD74`). Format otherwise ?

### Test proxy

`TestProxyPulse` (0x4175E0), run from a work item (`EvtWdfWorkitem_calledBy_WorkItem1`), opens the first interface `{30EBFBF8-DF5F-4D4D-9FC5-A26C7FD1DF4A}` (`TestGetDeviceName`; DbgPrint prefix `TEST_PROXY`) and writes the 2-byte records `00 01` then, 100 ms later, `00 00` (a pulse). It then waits up to 5 s on a semaphore, retries once, and pulses again.  
The interface is the "GPIO Buttons" raw PDO of [msgpiowinphone.sys](./msgpiowinphone.md#raw-pdo-gpio-buttons). A write is an injected button event (byte 0 = button, byte 1 = 1 pressed / 0 released), so the pulse is a press and release of button 0: a simulated **power key** press (to turn the screen on or off ?).

### Thermal cooling interface

`AddPanelQueryInterface` (0x4234C0) registers the query interface `GUID_THERMAL_COOLING_INTERFACE` `{ECBE47A8-C498-4BB9-BD70-E867E0940D22}` (`WdfDeviceAddQueryInterface`), i.e. a `THERMAL_COOLING_INTERFACE`: Size 0x1C, Version 1, Context = device, reference/dereference = `QueryInterfaceNop` (0x406500), Flags 0, `ActiveCooling` NULL, `PassiveCooling` = `QueryInterfaceCb_PostMsg1B` (0x4065E0). It is the same layout as the interface exposed by [monitor.sys](./monitor.md#thermal-throttling) and [acpipagr.sys](./acpipagr.md); the consumer is the thermal manager (thermal-zone passive cooling).

`PassiveCooling(Context, Percentage)` posts message 0x1B with the percentage to the worker thread. Message 0x1B (`process_type`, case 27 at 0x4170EA) increments a counter at `ctx+0x12E0`, stores the percentage clamped to 1–100 at `ctx+0xD00` (thermal brightness limit, 100 at init in `initDeviceContext`) and calls `call_startTransitionDisplay` to recompute the backlight. `ComputeBacklightLevel` (0x403098) reduces the level when `ctx+0xD00` < 100, and at ≤ 95 % also selects another mode value (3 or 0x12 instead of 2 or 0x11, purpose ?).

---

### IOCTL list

Every IOCTL is **METHOD_BUFFERED** / **FILE_ANY_ACCESS**, device type `0x8321` (except `0x83203E84`). They are processed by `call_HandleNokiaIoCtlRequest` (0x406A6C) → `HandleNokiaIoCtlRequest` (0x407730), which checks minimum lengths and posts a message to the worker thread. Names and buffer layouts come from the wp81powertool notes (`wp81powertool/src/oempanel.cpp`); `IOCTL_UNKNOWN_n` are placeholders.

NTSTATUS returned by `HandleNokiaIoCtlRequest`:  
| Value | Comment |
|-------|---------|
| 0xC0000010 STATUS_INVALID_DEVICE_REQUEST | Unknown code |
| 0xC00000A3 STATUS_DEVICE_NOT_READY | Display driver not registered, or LCD off (e.g. `IOCTL_DISPLAY_ID_QUERY` → Win32 error 21 `ERROR_NOT_READY`) |
| 0xC0000206 STATUS_INVALID_BUFFER_SIZE, 0xC0000023 STATUS_BUFFER_TOO_SMALL, 0xC000000D STATUS_INVALID_PARAMETER | Bad length / content |

| IOCTL | Fn | Name | In | Out | Message | Comment |
|-------|----|------|----|-----|---------|---------|
| 0x83203E84 | 0xFA1 | IOCTL_RESTART_DEVICE | ≥8 | ≥20 | 0x80000009 | LCD off then on |
| 0x83214000 | 0x000 | (display driver registration) | 32 | 0 | — | Kernel mode only, see below |
| 0x83212004 | 0x801 | IOCTL_UNKNOWN_6 | ≥1 | ≥4 | 0x81000001 | `00` stop / `01` start timer 1 (ESD check ?); output = input byte |
| 0x83212008 | 0x802 | IOCTL_SET_USECASES_0 | 4 | 0 | 0x80000005 | Brightness use case: 1 = one level darker, 3 = low, 4 = medium, 5 = high (re-read from the registry) |
| 0x8321200C | 0x803 | IOCTL_DISPLAY_ID_QUERY | 0 | 4 | 0x80000007 | Panel id, e.g. `C0 85 E3 00`. Fails when the LCD is off |
| 0x83212010 | 0x804 | IOCTL_UNKNOWN_12 | 28 | 0 | 0x80000003 / 0x80000004 | Byte 0 ≥ 1 → partial-display/LPM on (0x80000003), else off (0x80000004) ? |
| 0x83212014 | 0x805 | IOCTL_DISPLAY_SIZE_QUERY | 0 | 16 | 0x0C | e.g. `00 00 00 00 E0 01 20 03 34 00 56 00 45 01 00 00`: 480×800 px, 52×86 mm, max 325 nit |
| 0x83212018 | 0x806 | IOCTL_UNKNOWN_9 | 4 | 12 | 0x0E / 0x8000000D | |
| 0x8321201C | 0x807 | IOCTL_UNKNOWN_13 | 12 | 0 | 0x8000000F | Partial display area ? |
| 0x83212020 | 0x808 | IOCTL_LCD_POWER_ON_OFF | 4 | 4 | 0x01 / 0x02 | `01` on, `00` off. Output `01` if the state changed |
| 0x83212024 | 0x809 | IOCTL_UNKNOWN_4A | 2 | 0 | 0x81000004 | |
| 0x83212028 | 0x80A | IOCTL_UNKNOWN_5A | 2 | >0 | 0x81000005 | |
| 0x8321202C | 0x80B | IOCTL_ALS_ON_OFF_LISTENING | 1 | 0 | 0x18 | `01` start / `00` stop listening to the ALS |
| 0x83212030 | 0x80C | IOCTL_LCD_STATUS_QUERY_2 | 0 | 1 | 0x14 | `01` LCD on |
| 0x83212034 | 0x80D | IOCTL_AUTO_BRIGHTNESS_STATUS_QUERY | 0 | 1 | 0x14 | `01` when auto-brightness on and LCD on |
| 0x83212038 | 0x80E | IOCTL_LIGHT_ADAPTATION_CONTROL_SETTINGS_QUERY | 0 | 28 | 0x40000029 | `LightAdaptationControlSettings`, size checked by an assertion |
| 0x8321203C | 0x80F | IOCTL_SET_ALS_AND_PS | 24 | 0 | 0x16 | Lux ×1000 at `08` and `0C` (max 2000000), proximity at `10`. Only when auto-brightness is on |
| 0x83212040 | 0x810 | IOCTL_SET_AUTO_BRIGHTNESS | 1 | 0 | 0x19 | |
| 0x83212044 | 0x811 | IOCTL_ALS_ON_OFF_LISTENING_QUERY | 0 | 1 | 0x14 | |
| 0x83212048 | 0x812 | IOCTL_UNKNOWN_14 | 12 | 0 | 0x01000006 | |
| 0x8321204C | 0x813 | IOCTL_UNKNOWN_15 | 12 | ? | — | Service error flags (`ServiceErrs`) |
| 0x83212050 | 0x814 | IOCTL_GET_PANEL_INFO_SIZE | 0 | 4 | — | Size of the text below |
| 0x83212054 | 0x815 | IOCTL_PRINT_PANEL_INFO | 0 | n | — | Text report (`display_infos` 0x406BE8), see [Panel info](#panel-info) |
| 0x83212058 | 0x816 | IOCTL_RESET_REFRESH_AVG | 0 | 0 | 0x30 | |
| 0x8321205C | 0x817 | IOCTL_GET_FPS | 0 | 4 | — | Frames per 100 s, e.g. `71 17 00 00` = 6001 |
| 0x83212060 | 0x818 | IOCTL_LIGHT_STATUS_QUERY | 0 | 72 | 0x1D | `LightAdaptationStatusQuery` (lux, auto, proximity, brightness 0–255, nits, SRE, HBM, key LEDs…) |
| 0x83212064 | 0x819 | IOCTL_SET_REGISTRY_VALUE2 | 12 | 0 | — | Writes the ALS/PS `TestInterface` values (test override of [ltr554als02.sys](./ltr554als02.md) and [qpdst900.sys](./qpdst900.md)) |
| 0x83212068 | 0x81A | IOCTL_SET_REGISTRY_VALUE | 8 | 0 | — | `00-03` key index 0–0xB, `04-07` value (see below) |
| 0x8321206C | 0x81B | IOCTL_UNKNOWN_4C | 2 | 0 | 0x81000004 | |
| 0x83212070 | 0x81C | IOCTL_UNKNOWN_4B | 2 | 0 | 0x81000004 | |
| 0x83212074 | 0x81D | IOCTL_UNKNOWN_4D | 2 | 0 | 0x81000004 | |
| 0x83212078 | 0x81E | IOCTL_UNKNOWN_5B | 2 | >0 | 0x81000005 | |
| 0x8321207C | 0x81F | IOCTL_UNKNOWN_2 | 0 | 2080 | — | Calibration data ? (`copy_deviceContext_to_buffer2080`) |
| 0x83212080 | 0x820 | IOCTL_UNKNOWN_16 | 2080 | 0 | — | Calibration data ? |
| 0x83212084 | 0x821 | IOCTL_LCD_STATUS_QUERY | 0 | 2 | 0x1E | `01 00` LCD on |
| 0x83212088 | 0x822 | IOCTL_SET_BATTERY_CHARGER_ATTACHED | 1 | 0 | 0x1F | |
| 0x8321208C | 0x823 | IOCTL_SET_BATTERY_CHARGE | 4 | 0 | 0x15 | Battery charge percent |
| 0x83212094 | 0x825 | IOCTL_PIXEL_QUERY | 4 | 4 | 0x8100000C | `00-01` Y, `02-03` X → pixel colour ? (`0x0BADBAD0` on error) |
| 0x83212098 | 0x826 | IOCTL_UNKNOWN_7 | 4 | 0 | 0x8100000D | Writes GPIO `+0x88` (inverted) |
| 0x8321209C | 0x827 | IOCTL_LPM_STATUS_QUERY | 0 | 32 | 0x20 | Low Power Mode status |
| 0x832120A0 | 0x828 | IOCTL_UNKNOWN_10 | 8 | 0 | 0x26 | White point / saturation ? |
| 0x832120A4 | 0x829 | IOCTL_UNKNOWN_17 | 124 | 0 | 0x27 | |
| 0x832120A8 | 0x82A | IOCTL_UNKNOWN_8 | n×16 | 0 | 0x28 | |
| 0x832120AC | 0x82B | IOCTL_UNKNOWN_18 | 20 | 0 | 0x8100000E | Does nothing ? |
| 0x832120B0 | 0x82C | IOCTL_DO_NOTHING | 0 | 4 | — | Returns `00 00 00 00` |

Key index of `IOCTL_SET_REGISTRY_VALUE` (`set_registry_values` 0x418860):  
| Index | Key | Value |
|-------|-----|-------|
| 0x0 | `Software\OEM\Nokia\Display` | PowerSaveState |
| 0x1 | `Software\OEM\Nokia\Display` | BatteryChargePercent |
| 0x2 | `Software\OEM\Nokia\Display\ColorAndLight` | UserSettingSreEnabled |
| 0x3 | `Software\OEM\Nokia\Display\ColorAndLight` | UserSettingBsmDimmingEnabled |
| 0x4 | `Software\OEM\Nokia\Display\ColorAndLight` | UserSettingKeyLightsEnabled |
| 0x5 | `Software\OEM\Nokia\Display\ColorAndLight` | UserSettingFingerFilterEnabled |
| 0x6 | `Software\OEM\Nokia\BrightnessInterface` | BrightnessPct |
| 0x7 | `Software\OEM\Nokia\Display\ColorAndLight` | UserSettingDarkConditionBrightness |
| 0x8 | `Software\Microsoft\Autobrightness` | ABSManualBrightness, ABSMonitorControl |
| 0x9 | `Software\OEM\Nokia\Display\ColorAndLight` | UserSettingColorSaturation |
| 0xA | `Software\OEM\Nokia\Display\ColorAndLight` | UserSettingWhitePoint |
| 0xB | `Software\OEM\Nokia\lpm` | nokia_lpm_mode |

---

### IOCTL 0x83214000 — display driver registration

This IOCTL is processed by Oempanel.sys. It is sent by [qcdxkm8930.sys](./qcdxkm8930.md#ioctl-0x4000--panel-driver-registration) with the short code `0x4000` (`sub_4417F0`, at display init), to the first interface `{0D4A3F63-0D08-49A1-B91C-C60576894174}`

| Property | Value |
|----------|-------|
| Device | 0x8321 |
| Function | 0x0 |
| Access | FILE_READ_ACCESS |
| Method | METHOD_BUFFERED |

| Name | InputBufferLength | OutputBufferLength |
|------|-------------------|--------------------|
| ? | 32 | 0 |

`call_HandleNokiaIoCtlRequest` accepts it with code `0x83214000` or `0x4000`, before the device is ready. The input buffer is a table of 8 function pointers of the display driver, copied to device context `+0x94` (`RegisterDisplayDriverCallbacks` 0x405760; any other length → `0xC000000D`). Entry `+0x04` (`ctx+0x98`) sends a command sequence to the panel, entry `+0x0C` (`ctx+0xA0`) returns its status. oempanel then calls entry 0 with its own callback table (version `0x02010005`, 6 callbacks: `sub_408A44`, `sub_408D68`, `sub_408A64`, `sub_408AC8`, `sub_408D80`, `query_process_thread_interruptTime`) and fills a second table at `ctx+0xC8` (`call_qcdxkm8930`, `call_qcdxkm8930_2`, `sub_406184`, `sub_4061CC`, …).  
The 8 entries on the qcdxkm8930 side (`sub_44A794` case 0, see [qcdxkm8930.sys](./qcdxkm8930.md#panel-driver-interface)):  
| Offset | qcdxkm8930 | Comment |
|--------|------------|---------|
| 00 | sub_44AD38 | `Register(display, context, table)`: stores oempanel's context and the 6 callbacks that follow the version `0x02010005` |
| 04 | sub_44ADB4 | Sends a command sequence to the panel (`call_qcdxkm8930`) |
| 08 | sub_44AE40 | Same with output buffers: panel read ? |
| 0C | sub_44AEE8 | Panel status ? |
| 10 | sub_44AF38 | Copies 80 bytes of display information |
| 14 | sub_44AF7C | ? |
| 18 | sub_44B2C0 | Colour tables (272, 776 and 3080 bytes) ? |
| 1C | sub_44B3D4 | ? |

`DisplayCb_StoreInfo20` (0x405F60) copies a 20-byte structure from the display driver to `ctx+0xB4`, just after the 8-pointer table. It returns 0, or 3 on a NULL argument. It has no static reference, so it is presumably an entry of one of these callback tables. The content of the structure is unknown.

> [!NOTE]
> The buffer contains kernel function pointers: this IOCTL can only come from a kernel-mode driver.

---

### IOCTL 0x83203E84 — IOCTL_RESTART_DEVICE

This IOCTL is processed by Oempanel.sys

| Property | Value |
|----------|-------|
| Device | 0x8320 |
| Function | 0xFA1 |
| Access | FILE_ANY_ACCESS |
| Method | METHOD_BUFFERED |

| Name | InputBufferLength | OutputBufferLength |
|------|-------------------|--------------------|
| IOCTL_RESTART_DEVICE | 8 | 20 |

Inputbuffer:  
| Bytes | Value | Comment |
|-------|-------|---------|
| 00-03 | 01 00 00 00 | 1 or 2, otherwise `0xC0000011` |
| 04-07 | 00 00 00 00 | Must be 0, otherwise `STATUS_UNSUCCESSFUL` |

Outputbuffer (examples):  
| Bytes | Value | Comment |
|-------|-------|---------|
| 00-07 | 00 00 00 00 00 00 00 00 | ? |
| 08-0B | 01 00 00 00 | ? |
| 0C-0F | 0C 00 00 00 | ? |
| 10-13 | 58 BA 17 00 | Duration ? |

Shorter buffers → `STATUS_UNSUCCESSFUL`; NULL buffers → `0xC000090B`. Message 0x80000009: the LCD is switched off then on.

---

### IOCTL 0x80140FA0 — IOCTL_PM_WLED_CONFIG

This IOCTL is sent by Oempanel.sys to [qcpmic8930.sys](./qcpmic8930.md#ioctl-0x8014xxxx--wled-display-backlight)

| Property | Value |
|----------|-------|
| Device | 0x8014 |
| Function | 0x3E8 |
| Access | FILE_ANY_ACCESS |
| Method | METHOD_BUFFERED |

| Name | Device name | InputBuffer size | OutputBuffer Size |
|------|-------------|------------------|-------------------|
| IOCTL_PM_WLED_CONFIG | interface `{5B9DF049-70D3-4698-8E48-85B26C1AA59F}` | 56 | 4 |

Sent only if the qcpmic8930 target is open (`ctx+0x12B4`), from two places:
* `sendIoctlQcpmic8930_LedCurrentMilliAmp` (0x41789C), when `Flags` bit 2 is set: on panel on (`type_0x80000003`, `type_0x80000004`) and on each backlight update (`UpdateWledCurrent`). Sent for string 0, then for the panel's string (`ctx+0xE07`), each retried once on failure.
* `WledPanelPowerOnConfig`, from the panel power-on sequence (`call_CreateDisplaySequence_16`) of panels 198 (Jaywalk) and 204 (Barbie) only, **whatever `Flags`**, followed by `IOCTL_PM_WLED_CONFIG_ADDITIONAL_PARAM`.

Inputbuffer (field meanings from the qcpmic8930 page):  
| Bytes | `sendIoctl…` | `WledPanelPowerOnConfig` | Comment |
|-------|--------------|---------------|---------|
| 00-03 | 00 00 00 00 | 00 00 00 00 | PMIC index |
| 04-07 | 0, then `ctx+0xE07` | 0, then `ctx+0xE07` | WLED string |
| 08 | 01 | 01 | `0x25A` flag |
| 09 | 01 | 01 | `0x25A` flag |
| 0C-0F | current, clamped to 1–25 | `ctx+0xE02` | Full-scale current in mA |
| 10-13 | FF 0F 00 00 | FF 0F 00 00 | Brightness, always maximum |
| 14 | 00 | 00 | |
| 15 | 01 | 01 | |
| 16 | 01 | 01 | Not used by qcpmic8930 |
| 17-23 | 0 | `18`=2, `1C`=3, others 0 | `0x265` fields |
| 24-27 | 01 00 00 00 | 01 00 00 00 | OVP ? |
| 28-2B | 05 00 00 00 | 04 00 00 00 | Boost current limit ? |
| 2C-2F | 00 00 00 00 | 00 00 00 00 | |
| 30-33 | 03 00 00 00 | 03 00 00 00 | |
| 34-37 | 02 00 00 00 | 02 00 00 00 | |

The backlight is then dimmed by changing the string current, not the WLED brightness.

### IOCTL 0x80140FA4 — IOCTL_PM_WLED_ENABLE

This IOCTL is sent by Oempanel.sys to [qcpmic8930.sys](./qcpmic8930.md)

8-byte input: `00-03` = 0 (PMIC index), `04` = enable. Sent with 1 at the end of the panel power-on sequence (`call_CreateDisplaySequence_16`) and with 0 in `lcdPanelSwitch_OFF`, both only when `Flags` bit 2 is set and the qcpmic8930 target is open.

### IOCTL 0x80140FAC — IOCTL_PM_WLED_CONFIG_ADDITIONAL_PARAM

This IOCTL is sent by Oempanel.sys to [qcpmic8930.sys](./qcpmic8930.md)

Sent by `WledPanelPowerOnConfig` (panels 198 and 204). 56-byte input: `10` = 7, `1C` = 1, `20` = 2, `24` = 3, `28` = 0xF, `30` = 3, all other bytes 0.

---

### IOCTL 0x228000 — HWN set state ?

This IOCTL is sent by Oempanel.sys to [hwnled.sys](./hwnled.md#set-state) (received by its class extension [mshwnclx.sys](./mshwnclx.md), see [HWN set state](./mshwnclx.md#ioctl-0x228000--hwn-set-state))

| Property | Value |
|----------|-------|
| Device | 0x22 |
| Function | 0x0 |
| Access | FILE_WRITE_ACCESS |
| Method | METHOD_BUFFERED |

Sent by `EvtWdfWorkitem_sendHwnLedConfiguration` (0x4088FC) to the interface `{6B2A25E2-AAF5-482C-99A5-6205CDCC176A}`, only when at least one `LIGHT_LedGroupN_Pct` is not 0 (`create_IoTarget_hwnled` 0x4086D8). The buffer looks like `HWN_HEADER` / `HWN_SETTINGS` of `hwn.h` ?:  
| Bytes | Value | Comment |
|-------|-------|---------|
| 00-03 | 12 + 36×n | Size |
| 04-07 | 01 00 00 00 | Version ? |
| 08-0B | n | Number of LED groups with a non-zero percentage |
| 0C + 36×i | | Group: `+00` LED group index (0–3) = HwN Id, `+04` = 1 (type LED), `+08` intensity, `+10` duty cycle, `+20` mode. Initial values (`create_IoTarget_hwnled`): intensity 100, duty cycle 100 when `ctx+0x38AC` (`HwPlatform`) = 1, other settings 0. Before each send `call_KeWaitForSingleObject` (0x402DB8) sets mode 1, intensity = `LIGHT_LedGroupN_Pct` and duty cycle = key-light level, or mode 0 and all 0 when the level is 0 (see [Key lights and improved touch](#key-lights-and-improved-touch)) |

---

### IOCTL 0x480004 — IOCTL_GPIO_WRITE_PINS

This IOCTL is sent by Oempanel.sys to the GPIO controller (through `\Device\RESOURCE_HUB\…`)

| Property | Value |
|----------|-------|
| Device | 0x48 |
| Function | 0x1 |
| Access | FILE_ANY_ACCESS |
| Method | METHOD_BUFFERED |

1-byte input buffer: pin value 0 or 1 (`GpioWritePin` 0x4238E8). See [GPIO lines](#gpio-lines).

---

### Interface GUID

Nokia panel interface (used by user-mode clients for the `0x8321xxxx` IOCTLs)  
`{0D4A3F63-0D08-49A1-B91C-C60576894174}`

Second device interface (purpose ?)  
`{6CEEEBB6-C8A9-484F-A4E2-64D7E01AA333}`

Third device interface, created after the power settings (purpose ?)  
`{CE15E056-96CB-4F7D-A6B0-8C485D29D84E}`

### Other GUID

Thermal cooling interface exposed (`GUID_THERMAL_COOLING_INTERFACE`, `WdfDeviceAddQueryInterface`)  
`{ECBE47A8-C498-4BB9-BD70-E867E0940D22}`

qcpmic8930 interface (target of the `IOCTL_PM_WLED_*` controls)  
`{5B9DF049-70D3-4698-8E48-85B26C1AA59F}`

[hwnled.sys](./hwnled.md) interface  
`{6B2A25E2-AAF5-482C-99A5-6205CDCC176A}`

"TEST_PROXY" interface ("GPIO Buttons" raw PDO of [msgpiowinphone.sys](./msgpiowinphone.md))  
`{30EBFBF8-DF5F-4D4D-9FC5-A26C7FD1DF4A}`

`GUID_DEVICE_INTERFACE_ARRIVAL` (PnP notifications)  
`{CB3A4004-46F0-11D0-B08F-00609713053F}`

`GUID_CONSOLE_DISPLAY_STATE` (power setting callback)  
`{6FE69556-704A-47A0-8F24-C28D936FDA47}`
