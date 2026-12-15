# ChargerDxe.efi (Nokia battery charger driver)

`ChargerDxe` is the Nokia driver of the [UEFI](../boot/uefi.md) that controls charging before Windows starts. It installs the **Charger protocol** (`840CB643-…`) used by [NokiaBootMgrApp](./nokiabootmgrapp.md#charging) and by [mobilestartup.efi](./mobilestartup.md#charging). The protocol drives the PMIC charger protocol of `PmicDxe`: it picks the charging voltage and current from a battery-temperature table, raises the charge current in 50 mA steps, stops when the battery is full, too hot or too cold, and signals the caller when charging stops. Two files on the DPP partition change its behaviour: `\Microsoft\USBNoCurrentDraw.txt` turns charging off, and `\maxcurrent.txt` sets the input current limit.

It's file #52 of the [DXE volume](../boot/uefi.md#dxe-volume): GUID `2F0E56B0-3921-4133-9BB8-46F99889D046`, type DRIVER, name `ChargerDxe`. It's entry 52 of the APRIORI file, so the DXE core starts it in that order and ignores its DEPEX (see [Start-up](#start-up)). Its status log gives its version: **"Version(3.10)"**.

This page is reverse-engineered from the PE32 section of that file (`52_ChargerDxe.efi`, 42,072 bytes). Nothing has been tested on a phone. A `?` marks a guess.

## Image

| Field | Value |
|-------|-------|
| Format | PE32, machine `0x1C2` (code in ARM mode), subsystem 11 (boot service driver) |
| Image base / size | `0x0` / `0x9CE0` (relocated by the DXE core) |
| Entry point | `0x7CDC` (`_ModuleEntryPoint`) |
| Build | EDK2, `RELEASE_RVCT41`, `e:\build_e\subtask\67db9b52_98\src\uefi\edk2\NokiaPkg\ChargerDxe\Charger.c` |
| Authenticode signature | `0x9CE0`, `0x778` bytes, "Nokia Windows Phone UEFI Application Signing Authority" issued by "Nokia Software Signing CA" (valid 2012-08-28 → 2017-08-23) |

| Section | Address | Size |
|---------|---------|------|
| `.text` | `0x240` | `0x9510` |
| `.data` | `0x9750` | `0x270` |
| `.reloc` | `0x99C0` | `0x260` |
| `.debug` | `0x9C20` | `0xC0` (path of `ChargerDxe.dll`) |

The binary has no symbols and its log strings don't use `__FUNCTION__`. The names below come from the log messages ("ChooseChargingParameters") or describe what the function does.

> [!NOTE]
> The log function never prints anything: its gate (`sub_3078`) reads the IMEM word `0x2A03F658` and compares it with `0x534B4950` (`"PIKS"`), but returns 0 in both cases. All the messages quoted on this page are in the binary but are not displayed by a retail phone.

### Functions

| Address | Name | Role |
|---------|------|------|
| `0x7CDC` | `_ModuleEntryPoint` | Library constructors (`sub_696C`), then the entry function through the thunk `0x6B7C`. Destructors (`sub_6AF0`) if it fails |
| `0x2158` | — | [Entry function](#start-up): `USBNoCurrentDraw.txt`, protocol install, PMIC init, VREG L14, settings |
| `0x3610` | — | Charger protocol `+0x00`: [GetStatus](#getstatus), one charging step |
| `0x3274` | — | Charger protocol `+0x04`: [StartCharging](#startcharging) |
| `0x5A84` | — | [Reads the battery](#battery-reading) (PMIC + ADC) and corrects the values |
| `0x2A3C` | `ChooseChargingParameters` | Picks the entry of the [temperature table](#temperature-tables) |
| `0x60BC` | — | Charging voltage and current from the table entry, voltage reduced when the battery is low |
| `0x2990` | — | Input voltage limit by [charger path](#charger-path-and-current-ramp), returns 1 if there's no charger |
| `0x70D4` | — | [Current ramp](#charger-path-and-current-ramp): 225 mA, then +50 mA per step |
| `0x54CC` | — | Writes input voltage min, charging voltage, charging current, enables charging |
| `0x7244` | — | Writes the trickle current and the maximum input current |
| `0x619C` | — | Reads [`maxcurrent.txt`](#files) |
| `0x2838` | — | [Signals the caller's event](#completion-token) with a status code |
| `0x596C` / `0x59FC` | — | Reads the ADC channel `BATT_THERM` / `VBATT` |
| `0x64BC` | — | Locates the ADC protocol |
| `0x4BE4` | — | `EfiOpen` of the EDK2 `EfiFileLib` (`fs0:\…` paths) |

## Protocols and GUIDs

| GUID | Name | Usage |
|------|------|-------|
| `840CB643-8198-428A-A8B3-A072CE57CDB9` | Charger protocol ("Charger Protocol" in the logs) | **Installed** on the image handle (`InstallProtocolInterface`, native interface at `.data:0x9870`), see [Charger protocol](#charger-protocol) |
| `21BFB78B-02EA-4AB7-9940-B58A2AD65829` | PMIC charger protocol ("PMIC Charger Protocol", from `PmicDxe` ?) | Located. Members in [PMIC charger protocol](#pmic-charger-protocol) |
| `61740CC4-916F-4471-B0DC-00C6F43A7FC6` | ADC protocol (from `AdcDxe` ?) | `+0x04` get a channel by name (name, name length with the 0, *channel), `+0x08` read a channel (channel, *result: `+0` valid, `+4` value). Channels `BATT_THERM` (°C) and `VBATT` (mV) |
| `22D38D3D-E8B6-4F8F-9C26-BCEB07D6CB68` | VREG protocol ("VREG Protocol", from `PmicDxe` ?) | `+0x08` configure (`13`, `1800`), `+0x04` enable (`13`, `1`): turns on the regulator **L14** at 1.8 V ? |

The other GUIDs are used by the EDK2 libraries linked in: file system and file info, block I/O, disk I/O, firmware volume 2 and its block protocol, load file, device path, PXE base code (`EfiFileLib`), loaded image (`DriverEntryPoint`), HOB list, exit boot services and virtual address change (`UefiRuntimeLib`), and the HOB `BEDAEABC-5E70-4D66-9733-213D072B9D04` read by the serial port library (`sub_7050`, "SerialPort Lib").

### Charger protocol

The interface is a table at `.data:0x9870`:

| Offset | Member | Arguments |
|-------:|--------|-----------|
| `+0x00` | [GetStatus](#getstatus) (`0x3610`) | `This`, `*StateOfCharge` (%), `*RatedCapacity`, `*BatteryCurrent` (mA) |
| `+0x04` | [StartCharging](#startcharging) (`0x3274`) | `This`, `MaxCurrent` (mA), `TargetStateOfCharge` (%, capped at 100), `*Token` |
| `+0x08` | `0x00010001` | Protocol revision. Not read by this driver, but by [mobilestartup.efi](./mobilestartup.md#protocols-and-guids), which expects one more member at `+0x0C` with the revision `0x00010002` |

[NokiaBootMgrApp](./nokiabootmgrapp.md#charging) calls `StartCharging(This, 500, 100, &Token)` when the state of charge is below 20 %, then `GetStatus` every 8 s from its charging watchdog timer. [mobilestartup.efi](./mobilestartup.md#charging-loop) calls `StartCharging` with 500 or 1500 mA and a target of 100 % or the boot threshold, then `GetStatus` every second.

### PMIC charger protocol

Members of `21BFB78B-…` called by this driver. The names come from the log strings next to the calls.

| Offset | Use |
|-------:|-----|
| `+0x04` | Initialise the charger (no argument). Called once at start-up |
| `+0x08` | Enable (`1`) / disable (`0`) charging |
| `+0x0C` | Battery status: `*StateOfCharge`, `*RatedCapacity`, `*BatteryCurrent`, `*BatteryStatus`. The same member is used by [NokiaBootMgrApp](./nokiabootmgrapp.md#protocols-and-guids) |
| `+0x10` | Set the maximum (input) current, mA |
| `+0x18` | Set the input voltage minimum, mV ("InputVoltageMin") |
| `+0x1C` | Get the charger path (0 none, 1 USB, 2 DC / wireless, 3 DC ?) |
| `+0x20` | Is the battery present (byte) |
| `+0x38` | Set the charging voltage, mV ("ChargingVoltage") |
| `+0x3C` | Set the charging current, mA ("ChargingCurrent") |
| `+0x44` | Set the trickle current, mA ("SetItrickle") |
| `+0x48` | Get the charge state (values 1, 3, 7, 8 are tested) |

The values are cached: a setter is called only when the value changes.

`BatteryStatus` values used: 1 good ?, 2 `Pmic_BatteryChargingStatusOverheat`, 8 `Pmic_BatteryChargingStatusTooCold` (always turned into 2), 11 no charger ?.

## Start-up

DEPEX (`52_ChargerDxe.depex`): the Charger protocol `840CB643-…` AND the PMIC charger protocol AND the ADC protocol AND the VREG protocol AND `157A5C45-21B2-43C5-BA7C-822FEE5FE599` (also in the DEPEX of `ButtonsDxe` and `PmicDxe`). The first one is the protocol the driver installs itself, so this DEPEX can never be true. The driver runs anyway because it's in the APRIORI file (entry 52 of 64, after `ButtonsDxe` and `AdcDxe`, and `PmicDxe` at entry 38): the DXE core starts the APRIORI drivers in order without checking their DEPEX.

The entry function (`0x2158`):

1. Opens `fs0:\Microsoft\USBNoCurrentDraw.txt` (read). If it exists, reads at most 2 bytes:
   - `U` as the first or the second byte: "Skipping charging (U in USBNoCurrentDraw.txt found)".
   - The file is empty, 3 bytes or more, or the read fails: "Skipping charging (empty USBNoCurrentDraw.txt found)".
   - In both cases the driver **returns at once without installing the Charger protocol**. `NokiaBootMgrApp` then fails to locate it, and nothing charges in the UEFI.
   - 1 or 2 bytes without a `U`: goes on as if the file was missing.
2. Installs the Charger protocol on its image handle.
3. Locates the PMIC charger protocol and calls its `+0x04` (initialise).
4. Reads the settings, all fixed at build time (PCDs in `.text`):

| Setting | Address | Value | Use |
|---------|---------|-------|-----|
| ConfFlags | `0x9518` | `0x13` | Bit 0 = flags valid, bit 1 `UEFI_CHG_L14` = turn on VREG L14, bit 2 `UEFI_CHG_PMA` = wireless (PMA) charging = 0, bits 4–7 `UEFI_CHG_TABLE` = [temperature table](#temperature-tables) 1 |
| MaxUsageTemp | `0x9514` | 0 → **70 °C** | Battery temperature from which charging stops and the state of charge is reported as 1 % |
| Termination current ? | `0x9520` | **90 mA** (minimum 15) | Battery current below which the battery is [full](#getstatus) |
| DCVinMin | `0x950C` | 0 → **6700 mV** | Input voltage minimum on a DC / wireless path |
| VoltageTreshold | `0x951C` | **3600 mV** | Used by a state of charge correction (`HACK2`, see [Battery reading](#battery-reading)) |
| Start `ChargerTaskDxe` | `0x9510` | 0 | When not 0, the driver would load and start the file `ChargerTaskDxe` from the firmware volume. There's no such file in the DXE volume |

5. Since bit 1 is set, locates the VREG protocol and turns on L14 ("VREG 14 ENABLED").

The driver creates no event or timer: it only acts when `NokiaBootMgrApp` (or another caller) calls the protocol.

## StartCharging

`StartCharging(This, MaxCurrent, TargetStateOfCharge, Token)` (`0x3274`):

1. `MaxCurrent` is replaced by the value of [`maxcurrent.txt`](#files) if that file is larger.
2. Keeps the `Token` pointer, only the first time. The [completion token](#completion-token) is signalled when charging stops.
3. Keeps the target state of charge (capped at 100 %).
4. [Reads the battery](#battery-reading) and chooses the [temperature table](#temperature-tables) entry.
5. Decides whether charging can start. The status code given to the token when it can't:

| Code | Cause |
|-----:|-------|
| 10 | No battery (PMIC `+0x20` = 0) |
| `BatteryStatus` | The battery status read failed |
| 2 | Temperature outside the table (charging voltage or current 0): "StatusOverheat" |
| 11 | No charger: "ERROR No Charger, Do not start" |

6. If charging can't start, or `MaxCurrent` is 0: disables charging (PMIC `+0x08(0)`) and signals the token with the code. With code 2 and a non-zero `MaxCurrent`, it first writes the input current limit and a charging voltage of max(`VBATT`, 4100 mV) with 0 mA, without enabling.
7. Otherwise writes the trickle current and the maximum input current, then the input voltage minimum, the charging voltage and current, and enables charging. If the battery was already reported full, the current is only kept for later.

## GetStatus

`GetStatus(This, *StateOfCharge, *RatedCapacity, *BatteryCurrent)` (`0x3610`) returns the [corrected battery values](#battery-reading) and runs one step of the charging control. It's meant to be called periodically (every 8 s by `NokiaBootMgrApp`). While charging:

| Condition | Count | Action |
|-----------|------:|--------|
| Battery current < 10 mA and charge state 7: "Not charging, even it should" | 10 calls in a row | Stops, code **6** |
| Same, with the PMA flag, on path 2, after 4 calls | — | DC input minimum set to 4700 mV: "Not charging wirelesly, check if PMA cover" (not used: the PMA flag is 0) |
| Table entry flag set, battery current < 90 mA, charge state 7 or 1, target 100 %, `VBATT` > 3500 mV: "Low charging" | 10 calls in a row | "*** BATTERY FULL ***": stops charging, the state of charge is reported as **100 %** from then on |
| Wireless charger lost (status 11 after path 2) | 8 calls | Stops with the battery status as code |
| Temperature outside the table | — | Stops, code **2** |
| No charger, battery status 1 or 3 | — | "No Charger, Good Battery", code **1** |
| No charger, other status | — | Stops, code **11** |
| `VBATT` ≥ 3500 mV and state of charge ≥ target | — | "Reached Target State of Charge": charging marked off, code **1** |
| Battery full and `VBATT` < 3900 mV | — | Starts charging again ("SOC(%d) Start charging"), still reported as 100 % |
| Otherwise | — | Updates the trickle current, the input current, the voltage and the current (the [ramp](#charger-path-and-current-ramp)), keeps charging |

When it stops, it calls PMIC `+0x08(0)` and signals the token. The counters are reset when the condition goes away.

### Completion token

The `Token` given to `StartCharging` points to `{EFI_EVENT Event; UINT32 Status}`. `sub_2838` writes the code to `+0x04` and calls `SignalEvent(Event)`. `NokiaBootMgrApp` creates the event as `EVT_NOTIFY_SIGNAL`, and its `ChargerEventHandler` treats a status other than 0 or 1 as "Charger Error Detected".

| Code | Meaning |
|-----:|---------|
| 1 | Target reached, or no charger with a good battery |
| 2 | Temperature outside the table, or battery above 70 °C |
| 6 | Charging enabled but no current flows |
| 10 | No battery |
| 11 | No charger |
| other | Battery status returned by the PMIC |

## Temperature tables

`ChooseChargingParameters` (`0x2A3C`) works like the [charging table of NokiaEnergyDriver.sys](../drivers/nokiaenergydriver.md#charging-tables) under Windows. Each table is `{n, n × 5 words}`. An entry is `{lower temperature (K), upper temperature (K), charging voltage (mV), charging current (mA), flag}`. The current entry follows `BATT_THERM` + 273, with hysteresis: entry i is kept while the temperature stays between its lower bound and the upper bound of entry i + 1. Below the first entry, or in the last entry (0 mV, 0 mA), there's no charging. A temperature ≤ −273 or ≥ 727 °C gives no charging too.

ConfFlags selects table 1 (`.text:0x8A7C`). In °C:

| Entry | Lower / upper (°C) | Kept from … to (°C) | Voltage (mV) | Current (mA) | Flag |
|------:|-------------------|---------------------|-------------:|-------------:|-----:|
| — | — | below −1 (until > −1) | 0 | 0 | — |
| 0 | −3 / −1 | −3 … 9 | 3900 | 325 | 0 |
| 1 | 7 / 9 | 7 … 31 | 4100 | 875 | 1 |
| 2 | 17 / 31 | 17 … 43 | 4200 | 875 | 1 |
| 3 | 41 / 43 | 41 … 52 | 4100 | 825 | 1 |
| 4 | 49 / 52 | 49 … 58 | 4100 | 225 | 1 |
| 5 | 56 / 58 | from 56 | 0 | 0 | — |

The flag allows the ["battery full" check](#getstatus). Tables 0 (`0x89EC`, default), 2 (`0x8B0C`) and 3 (`0x8B9C`) have 7 entries and allow up to 1500 mA (1375 mA in table 3) in their fourth entry, from 24–29 °C up to 43 °C. They aren't used with ConfFlags `0x13`.

When `VBATT` is below 3600 mV, the charging voltage is not the table one but 6700 − `VBATT`, kept between 3500 and 3900 mV (`sub_60BC`).

## Charger path and current ramp

`sub_2990` sets the input voltage minimum from the charger path (PMIC `+0x1C`):

| Path | Input voltage min |
|-----:|-------------------|
| 0 | No charger: returns 1 |
| 1 (USB) | 4300 mV, or 4400 mV when the current is ≤ 550 mA and the charge state 7 latch is set |
| 2, 3 (DC / wireless ?) | DCVinMin, 6700 mV (4700 mV after the PMA fallback) |

`sub_70D4` ramps the charging current. It starts at **225 mA**. At each step, if the table current is more than 50 mA above the last value and the battery current is within 115 mA of the last value, it goes up by 50 mA. If the battery current lags behind, the current stays the same. It starts again from 225 mA on the first step, when the input voltage minimum changes (new path) or when the battery current is below 10 mA.

`sub_7244` sets the trickle current to 200 mA in charge state 7, 100 mA otherwise. It caps the maximum input current at **500 mA**, except while the charge state 7 latch is set.

## Battery reading

`sub_5A84` collects the values and corrects them. The corrections are logged as "HACK":

1. PMIC `+0x0C` (state of charge, rated capacity, battery current, battery status). `EFI_INVALID_PARAMETER` becomes `EFI_DEVICE_ERROR`. Status 8 (too cold) becomes 2 (overheat).
2. PMIC `+0x20` (battery present), `+0x1C` (charger path), `+0x48` (charge state).
3. No charger, status 11, no target set, state of charge ≥ 5 %: status 1 and success ("No charger, no need to charge").
4. `BATT_THERM` from the ADC (100 °C if the read fails). `VBATT` (0 if the read fails, then it returns).
5. The charge state 7 latch: set when the charge state is 7, cleared when it's 8.
6. If `maxcurrent.txt` was read and `VBATT` < 3300 mV: state of charge 0 ("IEEE-1725 test case").
7. If `VBATT` ≤ 3500 mV and the state of charge has reached the target: state of charge 1 %. If the gauge reports 0 % with a target ≤ 10 %, while `VBATT` ≥ 3800 mV and charging, or ≥ 3500 mV without a charger: state of charge = target.
8. `HACK2`: target < 10 %, state of charge below it, `VBATT` > 3600 mV, battery current > 200 mA, temperature > 5 °C, current ramp running: state of charge = target. That value then becomes the minimum (`HACK3`): the reported state of charge never goes below it.
9. Temperature ≥ 70 °C: "Extremely hot". `EFI_DEVICE_ERROR`, status 2 (charger connected) or 8, state of charge 1 %.

## Files

`fs0:` is the first file system found by `EfiFileLib`. The Windows driver [Cad.sys](../drivers/cad.md) reads the same `UsbNoCurrentDraw.txt` as `C:\Dpp\Microsoft\UsbNoCurrentDraw.txt`, so `fs0:` is the **DPP** partition.

| File | Read by | Effect |
|------|---------|--------|
| `fs0:\Microsoft\USBNoCurrentDraw.txt` | Entry function | A `U` in the first 2 bytes, an empty file or a file of 3 bytes or more: the Charger protocol isn't installed, so there's no UEFI charging. Under Windows the same file turns off USB charging in [Cad.sys](../drivers/cad.md) |
| `fs0:\maxcurrent.txt` | `StartCharging`, first call | Up to 4 ASCII digits: the input current limit in mA ("maxCurrent(%d)"), used instead of the requested one if larger; after the first call, always used. Its presence also turns on the IEEE-1725 test in [Battery reading](#battery-reading). It still goes through the 500 mA cap of `sub_7244` |

## Open questions

- The meaning of the charge state values (1, 3, 7, 8) and of the battery status values of the PMIC charger protocol. `PmicDxe` (not analysed) would answer.
- The GUID `157A5C45-21B2-43C5-BA7C-822FEE5FE599` of the DEPEX, also required by `ButtonsDxe` and `PmicDxe`.
- What the regulator L14 powers (1.8 V ?).
- Whether `PmicBattChg.cfg` (#66) is read by `PmicDxe`: `ChargerDxe` doesn't read it and has its own settings.

## See also

- [UEFI](../boot/uefi.md) — the firmware volume and the other modules.
- [NokiaBootMgrApp](./nokiabootmgrapp.md#charging) — a caller of the Charger protocol.
- [mobilestartup.efi](./mobilestartup.md#charging) — the other caller: charging before Windows, up to 100 %.
- [NokiaEnergyDriver.sys](../drivers/nokiaenergydriver.md#charging-tables) — the Windows charging driver, with the same kind of temperature table.
- [Cad.sys](../drivers/cad.md) — reads the same `UsbNoCurrentDraw.txt` under Windows.
