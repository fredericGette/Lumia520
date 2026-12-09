# Electrical power

Main source of power is the BL-5J battery.  

![battery](battery.jpg)

Looking at the front side of the battery, the 3 pins of the connector are from left to right:  
- VBAT
- GND
- BSI (Battery Size Indicator)

This battery comes in at least three different variants:    

| Name | Resistance between BSI and GND |
|------|--------------------------------|
| Nokia 1320mAh | 100K&Omega; |
| Nokia 1430mAh | 110K&Omega; |
| Third party 1430mAh | 101K&Omega; |

The battery can be recharged through the USB port.

When in power off state, the phone can be started by applying the following current to the USB port (Vcc and Gnd pins)

| Voltage | Duration | Current |
|---------|----------|---------|
| min/max 4.3v / 6.0v | min 250ms | 1.5mA |

> [!Note]
> The RTC of the phone (in the PM8038 PMIC) does have an alarm wake function: when the alarm expires, it turns on the phone even from the power off state (tested).  
> It's not exposed by the ACPI time driver (see [acpitime driver](https://github.com/fredericGette/Lumia520/blob/main/content/drivers/acpitime.md): no wake alarm capability), but it can be armed through the PMIC driver with `IOCTL_PM_RTC_ENABLE_ALARM` (0x800A0FB4): PMIC index, alarm id and a delay in seconds relative to the current RTC time (see [qcpmic8930 driver](https://github.com/fredericGette/Lumia520/blob/main/content/drivers/qcpmic8930.md#ioctl-0x800axxxx--rtc)).  
> __We can also use the USB port to periodically start the phone.__  
> See this example of [an electronic pulse generator](https://github.com/fredericGette/Lumia520/blob/main/content/power/pulse_generator/README.md) to start the phone every few hours.

In the power off state, the resistance mesured between Vcc and Gnd at the USB port is ~43K&Omega;

At start the % of charge of the battery is partially determined by it's voltage.  

| Voltage | Charge % | Notes |
|---------|----------|-------|
| 3.5v | 0% | Phone doesn't start |
| 3.6v | 0% | Phone doesn't start |
| 3.7v | 3-4% | Critical level. Can display the discharged battery image and refuse to start. |
| 3.8v | 45-47% | |
| 3.9v | 42%-70% | I guess it uses some other parameters to determine the charge % |
| 4.0v | 88-89% | |
| 4.1v | 100% |
| 4.2v | 100% |

> [!Note]
> Even under a constant voltage supply (e.g., substituting the battery with a bench power supply), the phone's displayed battery percentage steadily decreases.  
> Once it drops to 3–4%, the device automatically shuts down.  
> See this example of [a fake battery](https://github.com/fredericGette/Lumia520/blob/main/content/power/fake_battery/README.md) to power the phone without a battery.

> [!Note]
> As this is a standard Li-Ion battery, you can use any electronical tool to test its charge.  
> See this example of [battery tester](https://github.com/fredericGette/Lumia520/blob/main/content/power/battery_tester/README.md)

Image displayed when trying to start with a nearly depleted battery:  
![red battery](red_battery.jpg)

Example of power consumption when the phone starts (screen time-out configuration is 30s):  

![power at startup](power_at_startup.png)

| 0-40s | 40-60s | 60-90s | 90-130s |
|-------|--------|--------|---------|
| PBL, SBL1, SBL2, SBL3, UEFI, Windows boot. | Windows UI avaible, end of initialisation of the services. | Idle with low brightness. | Sleep mode, screen off. |

