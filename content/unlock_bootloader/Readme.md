# Unlock the bootloader

Use [WPinternals](https://github.com/ReneLergner/WPinternals)

![](Unlock01.jpg)
![](Unlock02.jpg)
![](Unlock03.jpg)
![](Unlock03b.jpg)

Reboot the phone as indicated (volume-down + power >10s).  
Then check the bootloader is unlocked.
![](Unlock04.jpg)

Basically, WPInternals upates the content of the GUID Partition Table (GPT) to unlock the bootloader:  
It creates a new partition named "HACK".  
This partition has the same "attributes" and the same "type GUID" and "GUID" as the partition SBL2.  
The HACK partition is placed in the last sector of the partition SBL1 with a size of 1 sector (the size of the partition SBL1 is reduced by 1 sector).  
The new "type GUID" and "GUID" of the partition SBL2 are 0x74 16 times.  
The partition table is rewritten with these new information.  

How this works is explained in the [wpi README](https://github.com/fredericGette/wpi#the-hack-partition): on a secure-boot phone SBL1 finds the `SBL2` image **by its type GUID**. Moving that GUID onto the 1-sector `HACK` partition makes the lookup resolve to `HACK`, and the payload flashed into `HACK` clears SBL1's `GlobalIsSecurityEnabled` flag so the patched `SBL2`/`SBL3` are loaded without signature checks.  

And optionally, the content of the SBL3 partition is rewritten with an "engineering" version of this partition to activate the "mass storage" mode.  
