# UEFI modules

Reference pages of the modules (drivers and applications) of the [UEFI](../boot/uefi.md) firmware of the Lumia 520. The numbered modules are the PE32 files of the [DXE volume](../boot/uefi.md#dxe-volume); the number is their position in that volume. The others are UEFI applications stored on the EFIESP partition.

## Nokia
[#52 ChargerDxe.efi](./chargerdxe.md) — battery charger: Charger protocol for the boot manager, temperature table, current ramp, `USBNoCurrentDraw.txt` / `maxcurrent.txt` on the DPP

[#68 NokiaBootMgrApp.efi](./nokiabootmgrapp.md) — boot manager: start flag, emergency boot, USB `NOK…` commands, then Windows, flashing mode, mass storage, MMOS or power off

[NokiaUefiHotkeyApp.efi](./nokiauefihotkeyapp.md) (EFIESP) — camera key handler: download mode cookie, then reset

## Microsoft
[mobilestartup.efi](./mobilestartup.md) (EFIESP) — runs before Windows at each boot: threshold and off-mode charging, FFU flashing mode, partition table repair
