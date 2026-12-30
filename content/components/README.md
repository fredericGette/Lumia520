# Electronic components

| Device Name | Code Name | Model | Comment |
|-------------|-----------|-------|---------|
| Lumia 520 | fame_cmmc | RM-913 | China |
| Lumia 520 | fame_row | RM-914 | International |
| Lumia 520 | fame_lta | RM-915 | US |
| Lumia 521 | fame_tmo | RM-917 | US (T-Mobile) |
| Lumia 525 | glee_row | RM-998 | RAM 1Go - International |
| Lumia 526 | glee_cmmc | RM-997 | RAM 1Go - China Mobile |


Soc (System on a Chip) MSM8227 (Mobile Station Modem, 8=premium smartphones(>7 mass market smartphones >6  feature phones), 2=UMTS(6=UMTS+CDMA, 9=4G), 27=30 but without HDMI support)  
  
MSM8227 = MSM8930 without 4G and HDMI and limited to 1GHz vs 1.2GHz  
A-Family chip. 
  
32bits 28nm Qualcomm Snapdragon S4 Plus   
2x 1GHz Krait 200 (armv7, Cortex A15 compatible, neon 128bits, FPU VFPv4-D32)  
L2 cache 1MB  
L1 data cache 16KB / core  
3x Hexagon QDSP6v4: one for the audio ([ADSP](../adsp_firmware/README.md), 500MHz) and two dedicated to the modem subsystem ([AMSS software](../amss/software/README.md#processors) and [AMSS firmware](../amss/firmware/README.md))  
GPU Qualcomm Adreno 305  
PM8038 		Power Management  
WTR1605		UMTS/GSM/GPS  
WCD9304		Audio   
WCN3660		Wifi/Bluetooth/FM  (WCNSS = Wireless Connectivity Subsystem, code name = "RIVA")  
512Mo 32-bit LPDDR2  (2x512Mo in case of Lumia 525 and Lumia 526)  
eMMC 8GB  
SD (Secure Digital) Card max 64GB microSD, microSDXC  
BL-5J 1430 mAh battery  
4-inch IPS LCD, 480x800 resolution  
Rear camera 5 MP (2592 x 1944 pixels) autofocus, f/2.4, 28mm (wide), 1/4.0", autofocus. Two models of sensor, see [Rear camera sensors](#rear-camera-sensors)  
720p@30fps  
Bluetooth 4.0, A2DP, LE/ aptX (Windows Phone 8.1 Denim update)  
Micro-USB 2.0  
Wi-Fi :802.11b/g/n, WiFi Hotspot (2.4 GHz only, see [5 GHz test](../drivers/qcwlan8930.md#5-ghz))  
Multi-touch capacitive touchscreen, ambient light sensor, proximity sensor  
FM radio  
2G:Quad band GSM/EDGE (850/900/1800/1900 MHz)  
3G:850/1900/2100 MHz  
GPS A-GPS, CellID, GLONASS, SA-GPS  

| OS | code name |
|----|-----------|
| Windows Phone 8.0 | Apollo |
| Windows Phone 8.0 GDR 1 | Portico ?	|
| Windows Phone 8.0 GDR 2 | ?	|
| Windows Phone 8.0 GDR 2 | Lumia Amber	|
| Windows Phone 8.0 GDR 3 | ?	|
| Windows Phone 8.0 GDR 3 | Lumia Black	|
| Windows Phone 8.1 | Blue |
| Windows Phone 8.1 | Lumia Cyan |
| Windows Phone 8.1 Update 1 | Lumia Denim |

## Board

![back](DSC00516.JPG)

### Tests points

A:
|             |              |           |        |
|-------------|--------------|-----------|--------|
| DBG_UART_RX	|	DBG_UART_TX	 |	PS_HOLD	 | SRST_N |
| TRST_N			| TCK				   |  TDO			 | RTCK   |
| GROUND			| VREG_L11_IO<br>1.8V	 |	TDI			 | TMS    |

![front without shields](DSC01015.JPG)

![back without shields](DSC01016.JPG)

## Registers

One page per component, with the list of its registers:

| Component | Role | Registers known |
|-----------|------|-----------------|
| [MSM8227](msm8227.md) | SoC | 27,077 names and addresses |
| [PM8038](pm8038.md) | Power management | Names, addresses, some bits |
| [WCD9304](wcd9304.md) | Audio codec | 426 names, addresses, reset values |
| [WCN3660](wcn3660.md) | Wi-Fi / Bluetooth / FM transceiver | Addresses used by the firmware, almost no names |
| [WTR1605](wtr1605.md) | 2G / 3G / GPS transceiver | Addresses used by the modem, default values, no names |

For these components, the registers are in the page of the driver:

| Component | Role | Registers |
|-----------|------|-----------|
| LTR-554ALS-02 | Ambient light and proximity sensor | [ltr554als02.sys](../drivers/ltr554als02.md#chip-registers) |
| KXTNK-1000 | Accelerometer | [acckxtnk1000.sys](../drivers/acckxtnk1000.md#chip-registers) |
| Synaptics S2202B | Touchscreen controller | [synapticstouch.sys](../drivers/synapticstouch.md) (RMI4 protocol: the addresses are read from the chip at start) |
| Rear camera sensor | | [Rear camera sensors](#rear-camera-sensors) and [sensor firmware](../sensor_firmware/README.md) |

## WCD9304

Registers: [WCD9304](wcd9304.md)

![WCD9304](WCD9304.jpg)

## PM8038

Registers: [PM8038](pm8038.md)

![PM8038](PM8038.jpg)

## LPDDR2

![LPDDR2](LPDDR2.jpg)

## eMMC

![eMMC](eMMC.jpg)

## WCN3660

Registers: [WCN3660](wcn3660.md)

![WCN3660](WCN3660.jpg)  

Back:  
![back WCN3660](BehindWCN3660.jpg)  

## Cellular Power Amplifier

![PowerAmplifier](PowerAmplifier.jpg)

## WTR1605

Registers: [WTR1605](wtr1605.md)

![WTR1605](WTR1605.jpg)

## CST726 (Non genuine - Capacitive Touch Controller)  
![front](CST726_front.JPG)  
![back](CST726_back.JPG)  

## Synaptics S2202B Touchscreen Controller (genuine)
![front](DSC00518.JPG)  
![back](DSC00517.JPG)  

## Rear camera sensors

The rear camera of the Lumia 520 has one of two models of sensor. Both have been seen on a Lumia 520, the second one on a RM-914:

| | Sensor A ("Raisu_ST") | Sensor B ("Tata_Sharp") |
|---|---|---|
| Model id (SMIA register `0x0000`) | `0x07A3` (1955) | `0x03BB` (955) |
| Revision (`0x0002`) | 2 | 3 |
| Manufacturer id (`0x0003`) | `0x01` | `0x0A` |
| Tuning label in the configuration file | `Raisu_ST CS2.1` | `Tata_Sharp es2.1` |
| Configuration file ([CDCC data](../drivers/qccamsensor8930.md#cdcc-data-dcc-files)) | `0107A302.dcc` | `0A03BB03.dcc` |
| Raw output size | 2600 x 1948 | 2600 x 1948 |
| Image orientation (`0x0101`) set by the driver | 3 (mirrored and flipped) | 0 |
| Pixel order (`0x0006`) with this orientation | 3 | 0 |
| Bayer order of the raw frames | GBRG | GRBG |

The name of the configuration file is the manufacturer id, the model id and the revision. The tuning labels suggest that the manufacturer `0x01` is ST and `0x0A` is Sharp (not confirmed).

The Bayer order is the one seen in still mode with [wp81RawCamDump](https://github.com/fredericGette/wp81RawCamDump). It follows the orientation: the sensor `0x07A3` also has the pixel order 0 when its orientation is 0. [qccamsensor8930.sys](../drivers/qccamsensor8930.md) rotates the models `0x07A3` and `0x03BB` only when the manufacturer id is 1, so not the sensor B ("Tata_Sharp"). Red and blue are exchanged when the raw frames of one sensor are read with the order of the other: read the register `0x0006` (0 = GRBG, 1 = RGGB, 2 = BGGR, 3 = GBRG) after the configuration of the resolution, instead of assuming the order.

The [firmware documentation](../sensor_firmware/README.md) is about the sensor `0x07A3`.

# Similar phones:  
Nokia Lumia 720 (MSM8227)  
Nokia Lumia 620 (MSM8227)  
Sony Xperia M (MSM8227)  
HTC Windows Phone 8S A620t (MSM8227)  
HTC Windows Phone 8S A620e (MSM8627)  
HTC Windows Phone 8S A620d (MSM8927)  
Huawei Ascend G6 LTE (MSM8927)  
Huawei Ascend W1 (MSM8230)  
Huawei Ascend W2 (MSM8230)  
BlackBerry Z3 (MSM8230)  
Gigabyte GSmart Simba SX1 (MSM8230)  
LG Optimus L9 II (MSM8230)  
Nokia Lumia 1320 (MSM8230)  
Sony Xperia L (MSM8230)  
