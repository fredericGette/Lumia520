# Boot

```
        Resource Power    │                                        
        Manager (RPM)     │                                        
        ARM7 processor    │    Krait processor                     
                          │                                        
                          │                                        
                          │                                        
           ┌─────────┐    │                                        
           │  Power  │    │                                        
           │   on    │    │                                        
           └────┬────┘    │                                        
                │         │                                        
                ▼         │                                        
          ┌───────────┐   │                                        
          │ Primary   │   │                                        
          │ Bootloader│   │                                        
          │ Loader    │   │                                        
          │   (PBL)   │   │                                        
          └─────┬─────┘   │                                        
                │         │                                        
                ▼         │                                        
          ┌───────────┐   │  ┌───────────┐                         
          │ Secondary │   │  │ Secondary │                         
  Start   │ Bootloader├───┼─►│ Bootloader│ Start                   
1st Krait │     1     │   │  │     2     │ ARM TrustZone           
processor │  (SBL1)   │   │  │  (SBL2)   │ (TZ)                    
          └───────────┘   │  └─────┬─────┘                         
                          │        │                               
                          │        ▼                               
                          │  ┌───────────┐                         
                          │  │ Secondary │                         
                          │  │ Bootloader│ Increase processor frequency            
                          │  │     3     │ Mass Storage Mode                    
                          │  │  (SBL3)   │                         
                          │  └─────┬─────┘                         
                          │        │                               
                          │        ▼                               
                          │    ┌──────┐                            
                          │    │ UEFI │    Choose MainOS           
                          │    └───┬──┘    Flash Application       
                          │        │                               
                          │        ▼                               
                          │   ┌────────┐                           
                          │   │ MainOS │   Start 2nd Krait         
                          │   └────────┘   Start other subsystems  
                          │                (modem, Bluetooth, etc.)
```

Made with [asciiflow.com](https://asciiflow.com)

## Notes
The PBL and the SBL1 run on an ARM7TDMI processor because the Krait processor is not ready yet (the first Krait processor is started by the SBL1).  
PBL is executed from the "Boot ROM" (128 KiB at `0x00000000`); see [PBL](./pbl.md) and [Dump the Boot ROM](../boot_rom_dump/README.md) to read it.  
When the PBL is not able to find or start the SBL1, it enters in Emergency Download Mode (EDL mode). In this mode a host can use USB to push a programmer (see [Emergency programmer](./programmer.md)).  
SBL1 is executed in the Internal MEMory (IMEM) because the main memory (SDRAM) is not ready yet (the SDRAM is initialized by SBL2).  
TZ is also running in IMEM.  
SBL2 is running in the multimedia internal memory (MM IMEM) and can also use Graphics internal MEMory (GMEM) if needed.  
SBL3, UEFI and MainOS are running in SDRAM.

The addresses of these memories are in [Physical Memory Mapping](../memory/README.md).

## Bootloader stages

- [PBL (Primary Bootloader)](./pbl.md) — the Boot ROM, on the ARM7. Reads the fuses, finds SBL1 on the eMMC (or the microSD card) through the GPT, authenticates it against the root key hash blown in the fuses and starts it. Otherwise enters EDL mode (USB `05C6:9008`, DLOAD protocol).
- [SBL1 (Secondary Bootloader 1)](./sbl1.md) — the first bootloader loaded from eMMC; brings up the clocks and eMMC, then loads and starts SBL2. Can also charge a weak battery.
- [SBL2 (Secondary Bootloader 2)](./sbl2.md) — runs on the Krait processor; initializes the SDRAM, then loads TrustZone, the RPM firmware and SBL3.
- [SBL3 (Secondary Bootloader 3)](./sbl3.md) — runs from the SDRAM, authenticates and loads the UEFI. Has a [download mode](./sbl3.md#download-mode) to dump the RAM. Generates the [quick vibration](./sbl3.md#vibration-at-start-up) at start-up.
- [UEFI](./uefi.md) — the Nokia/Qualcomm EDK2 firmware loaded by SBL3: a signed firmware volume with the Qualcomm drivers and the Nokia boot manager, flashing and phone info applications. Chooses between the MainOS and the flashing mode.

## TrustZone

- [TZ (TrustZone / TZBSP)](./tz.md) — loaded by SBL2, runs in the secure world from System IMEM. Serves the later stages and the MainOS through SMC calls: the PIL (bring up the modem/DSP), QFPROM fuses and anti-rollback, SSD image decryption, secure channels, XPU memory protection and DCVS.

## RPM firmware

- [RPM (Resource Power Manager)](./rpm.md) — loaded by SBL2, started on the ARM7 at the end of SBL2. Runs from the RPM code RAM for the whole life of the phone: arbitrates the requests of the apps, modem, LPASS and RIVA processors (via the RPM message RAM) for the PMIC regulators, XO clocks, bus fabrics and DDR clock, and puts the chip in XO shutdown / VDD min.

## Emergency programmer

The image loaded over USB when the phone is in EDL mode is documented in [Emergency programmer (QHSUSB_ARMPRG)](./programmer.md).

## Run the boot chain in QEMU

The boot images of the phone also run on a PC, in an emulator: see [Run the boot chain in QEMU](./qemu/README.md). A patched QEMU emulates the ARM7 and one Krait core, and starts the PBL with an image of the eMMC. It goes through all the stages above, up to the loading of the Windows kernel. It can be used to debug a stage with GDB or to try a modified image without a phone.
