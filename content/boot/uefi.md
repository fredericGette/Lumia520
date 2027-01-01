# UEFI (Nokia / Qualcomm application bootloader)

`UEFI` is the last bootloader before Windows. [SBL3](./sbl3.md) loads and authenticates it from the [`UEFI` partition](../windows_partitions/README.md) (sectors `0xB000`–`0xC387`, partition type GUID `400FFDCD-22E0-47E7-9A23-F16ED9382388`), then [jumps to it](./sbl3.md#jump-to-the-uefi). It runs from the SDRAM on the **Krait processor**. It's a UEFI firmware built from **EDK2 (Tianocore)**, with Qualcomm drivers for the MSM8930 and Nokia applications. It chooses between starting the MainOS and the flashing mode. See [Boot](./README.md) for the overall chain.

This page is reverse-engineered from a dump of the `UEFI` partition of the Lumia 520 (`UEFI.img`, 2,560,000 bytes, the size of the partition). Nothing has been tested on a phone. A `?` marks a role guessed from the module name only.

> [!NOTE]
> This page is a first draft. It describes the structure of the image; the modules themselves have not been analysed yet.

## Image layout

The [40-byte header](./sbl2.md#boot-image-header-0x0) has the same format as the one of SBL2, with the image id `5`. SBL3 [checks the certificate](./sbl3.md#image-authentication) for the software id `9` (APPSBL).

| Offset | Field | Value |
|--------|-------|-------|
| `0x00` | Image id | `5` |
| `0x04` | Header version | `3` |
| `0x08` | Image source | `0` |
| `0x0C` | Load address | `0x80200000` |
| `0x10` | Image size | `0x101900` (code + signature + certificates) |
| `0x14` | Code size | `0x100000` |
| `0x18` | Signature address | `0x80300000` |
| `0x1C` | Signature size | `0x100` |
| `0x20` | Certificate chain address | `0x80300100` |
| `0x24` | Certificate chain size | `0x1800` |

| Segment | File range | Load range | Content |
|---------|-----------|------------|---------|
| `.header` | `0x0`–`0x28` | — | 40-byte boot image header |
| `.text` | `0x28`–`0x100028` | `0x80200000`–`0x80300000` | The [firmware volume](#firmware-volume) (`0x100000` bytes) |
| `.signature` | `0x100028`–`0x100128` | `0x80300000` | Signature (`0x100` bytes) |
| `.certificates` | `0x100128`–`0x101928` | `0x80300100` | [Certificate chain](#certificates) (`0x1800` bytes) |
| padding | `0x101928`–`0x271000` | — | `0x00` fill |

To convert between an address of the firmware volume and a file offset:

> **file offset = address − `0x80200000` + `0x28`**

### Certificates

The chain has the same shape as the one of the other boot images:

| Certificate | Subject | Valid |
|-------------|---------|-------|
| Root | Nokia Windows Bootloader Trustroot CA 000004CF KCI | 2012-10-15 → 2029-12-16 |
| Attestation | Bootloader attestation for user E00896D3 | 2015-01-28 → 2029-12-16 |

The attestation certificate carries the Qualcomm fields in its subject:

| Field | Value |
|-------|-------|
| `01 SW_ID` | `0000000000000009` (APPSBL, version 0) |
| `02 HW_ID` | `007D00E100000000` |
| `03 DEBUG` | `0000000000000000` |
| `04 OEM_ID` | `0000` |
| `05 SW_SIZE` | `00100028` |
| `06 MODEL_ID` | `0000` |
| `07` | `0001 SHA256` |

## Firmware volume

The `.text` is a single UEFI firmware volume (`_FVH`, file system GUID `8C8CE578-8A3D-4F1C-9935-896185C32DD3` = FFS2, length `0x100000`, header `0x48` bytes, attributes `0x3FEFF`, 2048 blocks of 512 bytes). The first 16 bytes of the volume header, its "zero vector", hold an ARM branch: `0xEA0001F9` at `0x80200000` jumps to `0x802007EC`, the entry point of the SEC core. This is how SBL3 starts the UEFI without knowing its format.

The volume holds two files:

| Offset (in volume) | Type | GUID | Size | Content |
|--------------------|------|------|------|---------|
| `0x48` | SEC_CORE | `2B91B5B0-DE07-4FAE-ABD4-E206B71C1691` | 63,944 | [SEC core](#sec-core), a TE image |
| `0xFA10` | FV_IMAGE | `9E21FD93-9C72-4C15-8C4B-E77F1DB2D792` | 697,687 | The [DXE volume](#dxe-volume), LZMA-compressed |

The rest of the volume is `0xFF` (free space).

### SEC core

A TE (Terse Executable) image, ARM Thumb (`0x1C2`), 4 sections, at `0x80200068` (file offset `0x90`). The entry point is `0x802007EC`. Its role, by EDK2 conventions: set up the stacks and memory, decompress the DXE volume and start the DXE core. There is no PEI phase in this image.

### DXE volume

The file `9E21FD93-…` has a GUID-defined section with the LZMA GUID `EE4E5898-3914-4259-9D6E-DC7BD79403CF`. It decompresses to 3,563,656 bytes, holding a second FFS2 firmware volume (length `0x366080`) with 72 files. Offsets are relative to the start of that volume. Every driver and application has a PE32 section and a `UI` section (its name); most drivers also have a dependency expression (`DXE_DEPEX`).

| # | Offset | Type | Name | GUID | Size | Role |
|---|--------|------|------|------|------|------|
| 1 | `0x48` | FREEFORM | *(APRIORI)* | `FC510EE7-FFDC-11D4-BD41-0080C73C8881` | 1052 | List of the drivers to start first |
| 2 | `0x468` | DXE_CORE | `DxeCore` | `D6A2CB7F-6A18-4E2F-B43B-9920A733700A` | 106056 | DXE dispatcher, boot and runtime services |
| 3 | `0x1A2B0` | DRIVER | `ArmCpuDxe` | `B8D9777E-D72A-451F-9BDB-BAFB52A68415` | 45332 | CPU architectural protocol, MMU and caches |
| 4 | `0x253C8` | DRIVER | `RuntimeDxe` | `B601F8C4-43B7-4784-95B1-F4226CB40CEE` | 19958 | Runtime architectural protocol |
| 5 | `0x2A1C0` | DRIVER | `SecurityDxe` | `5E0EAE60-EAED-4D75-B8BF-EDBBAABC3F09` | 149872 | Security architectural protocol (image verification, Secure Boot) |
| 6 | `0x4EB30` | DRIVER | `WatchdogTimer` | `F099D67F-71AE-4C36-B2A3-DCEB0EB2B7D8` | 16492 | Watchdog timer architectural protocol |
| 7 | `0x52BA0` | DRIVER | `CapsuleRuntimeDxe` | `55CE7A0C-5598-4B1F-8065-1816F40DCFF2` | 33956 | `UpdateCapsule` runtime service |
| 8 | `0x5B048` | DRIVER | `VariableDxe` | `2B0ECDCE-01AE-446E-9FFD-C4217DE0340F` | 41544 | UEFI variables (`UEFI_BS_NV`, `UEFI_NV`, `UEFI_RT_NV` partitions?) |
| 9 | `0x65290` | DRIVER | `DppDxe` | `65B852DF-355E-4946-9808-CC7EDB9BEAA6` | 20702 | DPP (Device Provisioning Partition) access? |
| 10 | `0x6A370` | DRIVER | `EmbeddedMonotonicCounter` | `37795BA0-E1CF-4ED5-BD8B-16DF6BCB1E1A` | 16210 | Monotonic counter |
| 11 | `0x6E2C8` | DRIVER | `SimpleTextInOutSerial` | `857A8741-0EEC-43BD-9482-27D14ED47D72` | 18156 | Console on the serial port |
| 12 | `0x729B8` | DRIVER | `ResetRuntimeDxe` | `18EE2360-B353-4520-83C8-45AD241055F2` | 11784 | `ResetSystem` runtime service |
| 13 | `0x757C0` | DRIVER | `RealTimeClock` | `B336F62D-4135-4A55-AE4E-4971BBF0885D` | 18812 | Real-time clock runtime services |
| 14 | `0x7A140` | DRIVER | `MetronomeDxe` | `4C6E0267-C77D-410D-8100-1495911A989D` | 17690 | Metronome (short delays) |
| 15 | `0x7E660` | DRIVER | `PrintDxe` | `79E4A61C-ED73-4312-94FE-E3E7563362A9` | 17490 | Print protocol |
| 16 | `0x82AB8` | DRIVER | `DevicePathDxe` | `9B680FCE-AD6B-4F3A-B60B-F59899003443` | 43836 | Device path utilities |
| 17 | `0x8D5F8` | DRIVER | `ConPlatformDxe` | `51CCF399-4FDF-4E55-A45B-E123F84D456A` | 22550 | Console platform |
| 18 | `0x92E10` | DRIVER | `ConSplitterDxe` | `408EDCEC-CF6D-477C-A5A8-B4844E3DE281` | 40182 | Console splitter |
| 19 | `0x9CB08` | DRIVER | `GraphicsConsoleDxe` | `CCCB0C28-4B24-11D5-9A5A-0090273FC14D` | 34398 | Text console on the frame buffer |
| 20 | `0xA5168` | DRIVER | `HiiDatabase` | `348C4D62-BFBD-4882-9ECE-C80BB1C4783B` | 87288 | HII database |
| 21 | `0xBA660` | DRIVER | `SetupBrowser` | `EBF342FE-B1D3-4EF8-957C-8048606FF671` | 103950 | HII forms browser |
| 22 | `0xD3C70` | DRIVER | `SmbiosDxe` | `F9D88642-0737-49BC-81B5-6889CD57D9EA` | 23028 | SMBIOS protocol |
| 23 | `0xD9668` | DRIVER | `FBPTDxe` | `2BD0AF07-6DE2-447A-BD24-766BA08A2099` | 16720 | Firmware Basic Boot Performance Table (FPDT)? |
| 24 | `0xDD7B8` | DRIVER | `SmBiosTableDxe` | `50A15B6F-E3A9-4192-9640-369CB367C4DE` | 30950 | Fills the SMBIOS tables |
| 25 | `0xE50A0` | DRIVER | `AcpiTableDxe` | `9622E42C-8E38-4A08-9E8F-54F784652F6B` | 42074 | ACPI table protocol |
| 26 | `0xEF500` | DRIVER | `AcpiPlatform` | `07598DFC-D5EC-4F00-8897-AB10426CB644` | 29250 | Loads the [ACPI tables](../acpi/README.md) from the `PLAT` partition |
| 27 | `0xF6748` | DRIVER | `OSConfigDxe` | `5246DCD6-1968-4BC6-B50E-620A0B629DC3` | 16472 | ? |
| 28 | `0xFA7A0` | DRIVER | `TimerDxe` | `5A6123B9-71CB-4B2E-95C7-50C1A65B85D6` | 18722 | Timer architectural protocol |
| 29 | `0xFF0C8` | DRIVER | `InterruptDxe` | `D7BD162A-E081-4550-A050-E489D5C93352` | 21946 | Interrupt controller (QGIC) |
| 30 | `0x104688` | DRIVER | `DALTLMM` | `8681CC5A-0DF6-441E-B4B8-E915C538F067` | 21984 | GPIO (TLMM) |
| 31 | `0x109C68` | DRIVER | `GSBIDXE` | `BF6EE4EE-3FAD-4194-A70F-006B6BE9212D` | 21504 | GSBI serial blocks |
| 32 | `0x10F068` | DRIVER | `SmemDxe` | `F541D663-4A48-40AA-AABF-FF158CCAE34C` | 17360 | Shared memory (SMEM) |
| 33 | `0x113438` | DRIVER | `ChipInfo` | `10E193DF-9966-44E7-B17C-59DD831E20FC` | 26342 | Chip id and version |
| 34 | `0x119B20` | DRIVER | `DiskIoDxe` | `6B38F7B4-AD98-40E9-9093-ACA2B5A253C4` | 20556 | Disk I/O |
| 35 | `0x11EB70` | DRIVER | `PartitionDxe` | `1FA1F39E-FEFF-4AAE-BD7B-38A070A3B609` | 33874 | GPT partitions |
| 36 | `0x126FC8` | DRIVER | `Fat` | `961578FE-B6B7-44C3-AF35-6BC705CD2B1F` | 47360 | FAT file system |
| 37 | `0x1328C8` | DRIVER | `EnglishDxe` | `CD3BAFB6-50FB-4FE8-8E4E-AB74D2C1A600` | 17614 | English Unicode collation |
| 38 | `0x136D98` | DRIVER | `UefiConfigDxe` | `E2887699-130B-4361-84D0-A1FD19EA010E` | 15684 | ? |
| 39 | `0x13AAE0` | DRIVER | `TzeLoaderDxe` | `48801051-C4DC-4EEC-8364-A13D4AFF737F` | 41614 | Loads the TrustZone application `WINSECAPP`, see [below](#trustzone-application) |
| 40 | `0x144D70` | DRIVER | `DALSys` | `8E9BD160-B184-11DF-94E2-0800200C9A66` | 21950 | DAL framework |
| 41 | `0x14A330` | DRIVER | `DALConfig` | `3DAF06E7-64C8-4EA6-BCD8-E20F93EF23E1` | 31508 | DAL configuration |
| 42 | `0x151E48` | DRIVER | `DALSystemCall` | `81E5E78F-79F5-492F-8838-4015C47C5211` | 15788 | DAL system calls |
| 43 | `0x155BF8` | DRIVER | `DALGlbCtxt` | `DDCAF9BB-4111-41F7-A891-78C63893556A` | 18886 | DAL global context |
| 44 | `0x15A5C0` | DRIVER | `ClockDxeDriver` | `4DB5DEA6-5302-4D1A-8A82-677A683B0D29` | 93630 | Clock controller |
| 45 | `0x171380` | DRIVER | `HWIODxeDriver` | `AF9763A2-033B-4109-8E17-56A98D380C92` | 27052 | Hardware register mapping |
| 46 | `0x177D30` | DRIVER | `I2C` | `04DE8591-D2B3-4077-BBBE-B12070094EB6` | 45760 | I2C (QUP) controller |
| 47 | `0x182FF0` | DRIVER | `MMCHS` | `2386BB10-E6E2-4F94-A14E-90834A3149E7` | 68176 | eMMC and SD card controller |
| 48 | `0x193A40` | DRIVER | `DisplayDxe` | `4138022F-06C7-4F79-9C94-7E33B511A4E7` | 209658 | Display, frame buffer (GOP). Draws nothing itself: the [boot logo](#boot-logo) is drawn by `BdsDxe` through its GOP |
| 49 | `0x1C6D40` | DRIVER | `PlatformInfoDxeDriver` | `B105211B-BBBD-4ADD-A3B0-D1CF4A52154C` | 20256 | Platform type and version |
| 50 | `0x1CBC60` | DRIVER | `ButtonsDxe` | `5BD181DB-0487-4F1A-AE73-820E165611B3` | 24334 | Hardware buttons |
| 51 | `0x1D1B70` | DRIVER | `PmicDxe` | `0C3BAB9B-D7E0-44CE-B77C-E1523BC8981D` | 108176 | PMIC (PM8038?), PMIC charger protocol `21BFB78B-…` and VREG protocol `22D38D3D-…`? (used by [ChargerDxe](../uefi_modules/chargerdxe.md#pmic-charger-protocol)) |
| 52 | `0x1EC200` | DRIVER | `ChargerDxe` | `2F0E56B0-3921-4133-9BB8-46F99889D046` | 42222 | [Battery charger](../uefi_modules/chargerdxe.md): installs the Charger protocol `840CB643-…` used by `NokiaBootMgrApp` |
| 53 | `0x1F66F0` | DRIVER | `AdcDxe` | `5A5CB8CA-9382-4E0C-B383-77FB517CD9EB` | 33506 | ADC (battery voltage, temperature), ADC protocol `61740CC4-…`? (channels `BATT_THERM`, `VBATT` read by [ChargerDxe](../uefi_modules/chargerdxe.md#protocols-and-guids)) |
| 54 | `0x1FE9D8` | DRIVER | `MpParkDxe` | `8FDADCD4-C723-4DED-AB9E-AEE4F3E0C2A2` | 21128 | Starts the second Krait core and parks it for Windows, see [below](#second-krait-core) |
| 55 | `0x203C60` | DRIVER | `UsbfnDxe` | `ACFE430E-8F2A-4DB0-9991-6F856594789F` | 54934 | USB device controller (function mode) |
| 56 | `0x2112F8` | DRIVER | `UsbConfigDxe` | `CD823A4D-7DEC-4531-AE5D-4134FA4127B8` | 24038 | USB configuration |
| 57 | `0x2170E0` | DRIVER | `EhciPciEmulation` | `5FD9A8D7-FE8F-406B-9801-D190C5FAA14B` | 22710 | Presents the USB controller as a PCI EHCI controller |
| 58 | `0x21C998` | DRIVER | `EhciDxe` | `BDFE430E-8F2A-4DB0-9991-6F856594777E` | 48296 | EHCI host controller |
| 59 | `0x228640` | DRIVER | `UsbBusDxe` | `240612B7-A063-11D4-9A3A-0090273FC14D` | 49516 | USB bus |
| 60 | `0x2347B0` | DRIVER | `DmovDxeDriver` | `EB8C87DD-8270-4224-85E1-C5934EF7B581` | 46556 | Data mover (ADM DMA) |
| 61 | `0x23FD90` | DRIVER | `HashDxe` | `3ADF8DDA-1850-44C5-8C63-BB991849BC6F` | 15928 | Hash protocol |
| 62 | `0x243BC8` | DRIVER | `RngDxe` | `B0D3689E-11F8-43C6-8ECE-023A29CEC35B` | 6422 | Random number generator |
| 63 | `0x2454E0` | DRIVER | `TrEEDxe` | `59CC11DC-1C60-11E1-A80F-A3B54824019B` | 96844 | TrEE (TPM 2.0 in TrustZone) |
| 64 | `0x25CF30` | DRIVER | `BdsDxe` | `FC5C7020-1A48-4198-9BE2-EAD5ABC8CF2F` | 301942 | Boot device selection: chooses what to start. Draws the [NOKIA boot logo](#boot-logo) |
| 65 | `0x2A6AA8` | APPLICATION | `RPMBProvisionNoPrompt` | `1470B646-B324-4744-A228-5F94A1D9FF92` | 18724 | Provisions the RPMB key of the eMMC, no confirmation |
| 66 | `0x2AB3D0` | FREEFORM | `PmicBattChg.cfg` | `45FE4B7C-150C-45DA-A021-4BEB2048EC6F` | 2347 | Text settings of the battery gauge and charger (`[PMIC Battery]`). Not read by [ChargerDxe](../uefi_modules/chargerdxe.md#start-up), which has its own build-time settings; read by `PmicDxe`? |
| 67 | `0x2ABD00` | DRIVER | `SecurityServicesDxe` | `6357E21C-F8D6-438A-8B8D-AF0C1D94EEBB` | 56924 | NokiaSecurityServices protocol (same GUID): secure FFU and RDC status, UEFI key provisioning, see [NokiaBootMgrApp](../uefi_modules/nokiabootmgrapp.md#protocols-and-guids) |
| 68 | `0x2B9B60` | APPLICATION | `NokiaBootMgrApp` | `B8BA4690-F513-409E-B153-1A77398DE0AD` | 265880 | [Nokia boot manager](../uefi_modules/nokiabootmgrapp.md): chooses MainOS, flashing, mass storage, MMOS or power off |
| 69 | `0x2FA9F8` | APPLICATION | `NokiaFlashApp` | `FAB3CBF8-C26D-42CD-B265-86D8E231C9B1` | 238932 | Flashing mode (USB) |
| 70 | `0x334F50` | APPLICATION | `NokiaPhoneInfoApp` | `F40BEFE6-3BDF-4FEB-9A5B-2535BB00854E` | 38812 | Phone information |
| 71 | `0x33E6F0` | FREEFORM | — | `B8BA4690-1551-409E-B133-1A77398DE0AD` | 160472 | Nokia TrustZone application, see [below](#trustzone-application) |
| 72 | `0x3659C8` | FREEFORM | — | `B8BA4690-1551-409E-B133-1A77398DE0AE` | 1709 | Version and public keys, see [below](#version-and-keys) |

### TrustZone application

The FREEFORM file `B8BA4690-1551-409E-B133-1A77398DE0AD` holds an ARM ELF (after a 4-byte prefix) signed like a boot image. The certificate is "Bootloader attestation for user BB3D9900", from the same Nokia root, with `SW_ID` `000000000000000C` (`0xC` is the Qualcomm id for a TrustZone application). Its strings include `qcom.tz.sampleapp`, `qsee_wait`, `ISSW v0085; rg3; OS; DNE; KCI 1231; ASIC 8227;`, `PA_SIMLOC30` and a build date `Fri May 31 13:05:52 EEST 2013`. It's most likely a Nokia application for the secure world (QSEE), started through [TrustZone](./tz.md) by `TzeLoaderDxe` or `SecurityServicesDxe`, not confirmed.

| Segment | Offset | Address | File size | Memory size | Flags |
|---------|--------|---------|-----------|-------------|-------|
| NULL | `0x0` | — | `0x94` | — | ELF and program headers (Qualcomm segment type 7, `0x07000000`) |
| LOAD | `0x1000` | `0x88E3B000` | `0x1964` | `0x2000` | Hash table of the segments (Qualcomm segment type 2, `0x02200000`) |
| LOAD | `0x3000` | `0x88E00000` | `0x242BC` | `0x3AF74` | RWX (`0x80000007`) |

The entry point is `0x88E00000`.

### Version and keys

The FREEFORM file `B8BA4690-1551-409E-B133-1A77398DE0AE` (1,685 bytes of data) starts with a version block:

```
06.02.002
    Elf2flash 11.08.000
    CMT
```

It also holds a `PAPUBKEYS` block followed by several `AP` entries with what look like public keys. It's probably the firmware version shown by the phone and the keys `NokiaBootMgrApp` or `NokiaFlashApp` use to check signed images, not confirmed. Its GUID, like the one of the TrustZone application, is close to the one of `NokiaBootMgrApp` (`B8BA4690-F513-409E-B153-1A77398DE0AD`), a hint that both files belong to that application.

## Boot flow

This sequence was seen by running the boot images in [QEMU](./qemu/README.md); the drivers are not all analysed.

1. The SEC core decompresses the DXE volume and starts `DxeCore`.
2. `DxeCore` starts the drivers of the APRIORI file first, then the others in the order their dependencies allow. The APRIORI file lists 64 drivers, from `DxeCore` itself to `AcpiPlatform`; their DEPEX is not checked, which is how [ChargerDxe](../uefi_modules/chargerdxe.md#start-up) runs although its DEPEX requires its own protocol.
3. `BdsDxe` (boot device selection) connects the consoles, draws the [NOKIA logo](#boot-logo), then runs the Nokia boot sequence (`0x120FC`): [`NokiaUefiHotkeyApp`](../uefi_modules/nokiauefihotkeyapp.md#who-starts-it) from the EFIESP partition (camera key), the TrustZone application, then `NokiaBootMgrApp`.
4. [`NokiaBootMgrApp`](../uefi_modules/nokiabootmgrapp.md) charges the battery through [ChargerDxe](../uefi_modules/chargerdxe.md) when it's below 20 %, reads the start flag, checks for an emergency boot and listens briefly on USB. Then it returns to `BdsDxe` (the boot continues to Windows), starts `NokiaFlashApp` for the flashing mode (the mode used by `thor2`, see [Android](../android/README.md)), or resets / powers off the phone.
5. The Windows boot manager (`bootarm.efi`, EFIESP) runs [`mobilestartup.efi`](../uefi_modules/mobilestartup.md) before Windows: it charges the battery if it's too low, or up to 100 % in the [off-mode charging](../uefi_modules/mobilestartup.md#off-mode-charging).
6. The Windows kernel and the boot drivers are loaded from MainOS.
7. The Windows loader ends the UEFI boot services. `MpParkDxe` then [parks the second Krait core](#second-krait-core), and the kernel starts.

### eMMC accesses

Partitions read or written by the UEFI, in the order seen in QEMU:

| Partition | Access |
|-----------|--------|
| All | First sectors of each one, looking for a file system |
| `WINSECAPP` | Read entirely: the [TrustZone application](#trustzone-application) |
| RPMB (partition 3 of the eMMC, not in the GPT) | Request 2 (read the write counter) |
| `UEFI_RT_NV`, `UEFI_BS_NV` | Read, then written several times: the UEFI variables |
| `PLAT` | ACPI tables and [logo](#boot-logo) |
| `DPP` | Files of the Nokia modules |
| `EFIESP` | Hotkey application, Windows boot manager, BCD, `mobilestartup.efi`. Also written |
| `MainOS` | Windows kernel and boot drivers |

`UEFI_NV` and `UEFI_RT_NV_RPMB` are only read during the search for a file system. In QEMU the RPMB has no key, so a phone with a provisioned RPMB may do more accesses.

### TrustZone application

`TzeLoaderDxe` reads the TrustZone application from the `WINSECAPP` partition (its type GUID `69B4201F-A5AD-45EB-9F49-45B38CCDAEF5` is in `TrEEDxe`, which uses the application as a TPM) and gives it to [TZ](./tz.md):

1. It asks TZ the version of the feature 10 (`0x1803`, `tzbsp_fver_get_version`).
2. If the version is `0x400000`, it sends the whole image to TZ with the command `0x3F001`: TZ checks and loads it itself (`sub_7B8C`). **This is the case on the Lumia 520.** The size passed is `0x7FE00`, one sector less than the partition: the code multiplies the number of the last block by the block size.
3. Otherwise it loads the segments of the ELF itself (`sub_5714`), and only gives their address and size to TZ, with the sub-command `0xFF01` of `0x3F001` (`sub_82E8`).

TZ returns the identifier of the application, or an error if it's 0 or −1. In QEMU it's 1. See [the format of the request](./tz.md#loading-an-application-0x3f001).

### Second Krait core

`MpParkDxe` (`54_MpParkDxe.efi`, analysed in IDA) starts the second core and makes it wait for Windows, with the ACPI **multiprocessor parking protocol**. It does it in a notification function (`0x253C`) run when the boot services end, not when the driver starts.

Memory used, from the start of the SDRAM + `0x300000`:

| Address | Content |
|---------|---------|
| `0x80300000` | Exception vectors, then at `+0x800` the first code run by the second core. At `+0xFFC`, the number of cores started |
| `0x80301000` | Parking page of CPU 0 |
| `0x80302000` | Parking page of CPU 1 |

The parking pages are the "parked addresses" of the [`APIC` table](../libraries/hal.md#lumia-520-tables):

| Offset | Size | Content |
|-------:|-----:|---------|
| `0x000` | 8 | Processor number, −1 at first |
| `0x008` | 8 | Address to jump to, 0 at first |
| `0x800` | | Waiting code |
| `0xFEC`–`0xFFC` | | Values given to the second core: address of its C function (`0x2A38`), `SCTLR`, `ACTLR`, `DACR`, stack |

Sequence (`MpParkProcessor`, `0x2AC4`):

1. Calls TZ (`0x401002`, `tzbsp_set_boot_addr`) to set the start addresses: flag 1 = cold boot of CPU 1, 2 = warm boot of CPU 1, 4 = warm boot of CPU 0.
2. Turns on the supply of CPU 1 (`0x2D74`, a protocol `22D38D3D-E8B6-4F8F-9C26-BCEB07D6CB68`), and waits 500 µs.
3. Takes the core out of reset (`0x2024`): writes `0x109`, `0x101`, `0x121`, `0x20`, `0`, `0x80` to `0x02098004`, with 1 µs between the main steps.
4. Waits until the second core has incremented the number of cores. After 50,000 tries it records a timeout, **but goes on waiting**: if the core doesn't start, the phone hangs here. That's where the emulation in QEMU stops, because it has only one core.

The second core sets its registers, prepares its GIC interface, increments the number of cores, then runs the waiting code of its page: `WFI` until the page holds its number and a non-zero address. It clears both address words, then jumps to that address with the address of the page in `R0`.

### Reset

`ResetSystem(EfiResetCold)` resets the phone with the [watchdog of the Krait](../components/msm8227/01000000-03000000.md), clocked at 32768 Hz. Writes, in this order:

| Address | Register | Value |
|---------|----------|-------|
| `0x0200A038` | `APCS_WDT0_RST` | 1 |
| `0x0200A040` | `APCS_WDT0_EN` | 0 |
| `0x0200A05C` | `APCS_WDT0_BITE_TIME` | `0x31F3` (0.39 s) |
| `0x0200A04C` | `APCS_WDT0_BARK_TIME` | `0x31F3` |
| `0x0200A040` | `APCS_WDT0_EN` | 3 |

The System IMEM keeps its content: the camera key uses this reset to ask for the [download mode of SBL3](./sbl3.md#download-mode) with a cookie, and it works on a phone.

## Other code in place of the UEFI

On a phone with an [unlocked bootloader](../unlock_bootloader/Readme.md), SBL3 starts any image found in the `UEFI` partition. **Tested only in QEMU**, with a small program followed by U-Boot:

- The image needs the [40-byte header](#image-layout) with the id `5`, the load address, and the same value for the image size and the code size. The signature and certificate fields can be 0: no signature is needed.
- SBL3 [jumps](./sbl3.md#jump-to-the-uefi) to the load address (`0x80200000`), with `r0` = 0, the MMU and the caches off. The header isn't loaded.
- The partition holds 2,560,000 bytes, header included.

**If this code hangs, the camera key doesn't help**: it's read by [NokiaUefiHotkeyApp](../uefi_modules/nokiauefihotkeyapp.md), started by the UEFI. A way to keep an access to the phone is to write first the cookie of the [download mode](./sbl3.md#download-mode) and to start the watchdog: a hang then ends in the mass storage of the engineering SBL3. In QEMU this works with a time of 10 s and 30 s. On a phone, only the 0.39 s of the UEFI is known to work.

## Boot logo

**The NOKIA logo shown at power-on is drawn by `BdsDxe`**, not by SBL3. [SBL3](./sbl3.md) only makes the [short vibration](./sbl3.md#vibration-at-start-up) just before it jumps to the UEFI: it has no display code. The screen is first driven by `DisplayDxe`, which provides the Graphics Output Protocol (GOP). That's why the vibration and the logo seem to come at the same time. This part was checked in IDA on `64_BdsDxe.efi`; `DisplayDxe` itself has not been analysed.

`BdsEntry` (`0x5834`, `BdsEntry.c`) calls `PlatformBdsInit` (`sub_295BC`, `QcomPkg\Library\PlatformBdsLib\BdsPlatform.c`, the name is the EDK2 one for this position). That function:

1. Reads the variable `DisableWriteProtect` and installs a configuration table and an event.
2. Connects the consoles (`sub_66A0`): every handle with `SimpleTextInput` (`387477C1-…`) goes into `ConIn`, every handle with `SimpleTextOutput` (`387477C2-…`) into `ConOut` and `ErrOut`.
3. Calls `sub_222C8`. It looks for the HOB `83E7A47A-4023-40D2-9852-05EC34CAAF87` and returns true when its first word is 1. The logo is drawn only when this is false (or when the HOB is missing). The same GUID is the vendor GUID of the offline crash dump variables of [wpcrdmp.sys](../drivers/wpcrdmp.md#uefi-dump), so 1 probably means "memory capture mode" (offline crash dump boot) ?
4. Calls the logo function (`sub_2A450`, logs `ProcessBGRT: …`), see below. Its result is ignored: the boot goes on without a logo.
5. Then the rest of the platform init. The capsules, the boot options and `NokiaBootMgrApp` come later, in `PlatformBdsPolicyBehavior` (`sub_298C8`).

The logo function:

1. **Reads the BGRT template** (`sub_28668`): the 56-byte file `\ACPI\BGRT.ACP` from the `PLAT` partition (partition type GUID `543C031A-4CB6-4897-BFFE-4B485768A8AD`). It tries the device GUID `B9251EA5-3462-4807-86C6-8948B1B36163` first, then `B615F1F5-5088-43CD-809C-A16E52487D00` (probably two kinds of eMMC area ?). It checks the signature `BGRT`, the version (1), the image type (0 = BMP), and that the 64-bit image address equals the SDRAM base + `0xC00000`. The SDRAM base comes from the "Memory Info" HOB `D9E0B333-B2CF-4BB0-9B56-AA06BB0ED6FC`, also used by [NokiaBootMgrApp](../uefi_modules/nokiabootmgrapp.md#protocols-and-guids). If any check fails, it logs `ProcessBGRT: BGRT table header corrupt or invalid!` and returns `EFI_LOAD_ERROR`.
2. **Loads `logo1.bmp`** (`sub_28874`) from the root of the same `PLAT` partition, straight to the image address of the table (`0x80C00000`). The file must be 4 MiB (`0x400000`) or smaller, or the function returns `EFI_BAD_BUFFER_SIZE`.
3. **Draws it** (`sub_2CDB0`, see below), then logs `ProcessBGRT: OEM Logo1 Successfully Loaded`.
4. **Loads `logo2.bmp`** the same way, to the same address, but doesn't draw it (log `ProcessBGRT: OEM Logo2 Successfully Loaded`). If the file exists, it replaces `logo1.bmp` in memory, so the BGRT image handed to Windows is `logo2.bmp`. On the Lumia 520 examined, `PLAT` holds both files and they are **identical**: changing only one of them gives two different logos, one drawn by the UEFI and one for Windows.

`BdsDxe` doesn't install the BGRT table: it only fills the memory the table points to. The table itself is installed by `AcpiPlatform` from the same file, see [HAL.dll](../libraries/hal.md#lumia-520-tables). Windows keeps the logo on screen through this table.

The drawing function (`sub_2CDB0`):

1. Calls `HandleProtocol(gST->ConsoleOutHandle, GOP)` (`9042A9DE-23DC-4A38-96FB-7ADED080516A`) and checks that `Mode->Info` has a non-zero horizontal and vertical resolution. The console handle is the console splitter, backed by the GOP of `DisplayDxe`.
2. Checks the bitmap: `BM` signature, compression 0 (`BI_RGB`), 24 or 32 bits per pixel. Otherwise it returns `EFI_UNSUPPORTED`. Bottom-up (positive height) and top-down (negative height) bitmaps both work; rows are padded to 4 bytes.
3. Converts it row by row (`sub_D030`) into a 32-bit BLT buffer of width × height × 4 bytes.
4. Calls `GOP->Blt(EfiBltBufferToVideo)` from source (0, 0) to destination (ImageOffsetX, ImageOffsetY) of the BGRT (offsets `0x30` and `0x34`), with the bitmap's width and height, and frees the buffer. The bitmap is not scaled or clipped by this code.

The `bgrt.acp` of the Lumia 520 (`PLAT\ACPI`):

| Offset | Field | Value |
|--------|-------|-------|
| `0x00` | Signature / length / revision | `BGRT`, 56, 1 |
| `0x0A` | OEM ID / table ID | `QCOM`, `QCOMEDK2` |
| `0x24` | Version | 1 |
| `0x26` | Status | 1 (displayed) |
| `0x27` | Image type | 0 (BMP) |
| `0x28` | Image address | `0x0000000080C00000` |
| `0x30` / `0x34` | Image offset X / Y | 0 / 0 |

Because the offset is (0, 0), `logo1.bmp` is drawn from the top-left corner. It's a full-screen picture: 480 × 800, 24 bits per pixel, 1,152,054 bytes, with the NOKIA word in the middle (see the [screenshot](./qemu/README.md)).

The same drawing function is also used by `sub_19778` (called from `sub_2D4C8`, under `PlatformBdsPolicyBehavior`) to draw the image of a pending "UX capsule" during a firmware update. That image comes from the capsule, and its BGRT is built in memory ("Unable to allocate memory for the BGRT Table", "Unable to render the image !!").

`\LOGO1.BMP` and `\FWUPDATE\LOGO1$$.BMP` are also in the `BdsDxe` list of `PLAT` files, next to the ACPI tables and their `\FWUPDATE\ACPIBCK\` backups. So a firmware update can probably replace the logo ? This has not been analysed.

## Open questions

- Why the APRIORI file has this order (64 entries, `ChargerDxe` 52nd).
- The UEFI variables (`UEFI_BS_NV`, `UEFI_NV`, `UEFI_RT_NV`, `UEFI_RT_NV_RPMB` partitions) and the drivers that use them. The Secure Boot `db` variable is updated from Windows by [UpdateUEFIDb.exe](../applications/updateuefidb.md).
- Who uses all the keys of `ButtonsDxe`. [NokiaBootMgrApp](../uefi_modules/nokiabootmgrapp.md) doesn't read the buttons, [NokiaUefiHotkeyApp](../uefi_modules/nokiauefihotkeyapp.md) reads only the camera key. `ButtonsDxe` reads three PMIC GPIOs (2 = VOL+, 7 = VOL-, 9 = `CAMERA_FULL_PRESS`) and the power key, and installs `SimpleTextInput`, `SimpleTextInputEx` and `DevicePath`: VOL+ is `SCAN_UP`, VOL- is `SCAN_DOWN`, camera + VOL+ is `SCAN_HOME`, camera + VOL- is `SCAN_DELETE`, camera alone is `Enter` (`0x0D`).
- The USB protocol of `NokiaFlashApp`.
- The TrustZone calls made by `TrEEDxe` and `SecurityServicesDxe`.
- The meaning of the HOB `83E7A47A-4023-40D2-9852-05EC34CAAF87` that turns off the [boot logo](#boot-logo), and which stage creates it. It doesn't exist in a normal boot (checked in the memory of QEMU).
- What the firmware-update code does with `\FWUPDATE\LOGO1$$.BMP`.
- The `BACKUP_UEFI` partition (sectors `0x13000`–`0x14387`), which has the same size.

## See also

- [Boot](./README.md) — the overall boot chain.
- [SBL3](./sbl3.md) — the previous stage, which loads and authenticates the UEFI.
- [TZ (TrustZone)](./tz.md) — the secure monitor the UEFI calls.
- [Windows partitions](../windows_partitions/README.md) — the `UEFI` partition and the UEFI variable partitions.
- [ACPI](../acpi/README.md) — the tables loaded by `AcpiPlatform`.
- [Run the boot chain in QEMU](./qemu/README.md) — to follow the UEFI in a debugger.
- [UEFI modules](../uefi_modules/README.md) — reference pages of the modules.
- [Physical Memory Mapping](../memory/README.md)
