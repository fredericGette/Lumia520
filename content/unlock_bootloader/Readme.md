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

How this works is explained in [SBL1](../boot/sbl1.md#how-the-wpinternals-hack-partition-works): on a secure-boot phone SBL1 finds the `SBL2` image **by its type GUID**. Moving that GUID onto the 1-sector `HACK` partition makes the lookup resolve to `HACK`; the bounded read of the full `SBL2` image from a single sector fails, so SBL1 drops into **EDL mode**. Because only the partition table is changed (the real `SBL2` is untouched), the break is recoverable, and WPInternals uses that EDL mode to upload its own emergency programmer and continue the unlock.  

And optionally, the content of the SBL3 partition is rewritten with an "engineering" version of this partition to activate the "mass storage" mode.  
