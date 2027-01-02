# Run the boot chain in QEMU

This page explains how to run the **real boot images of a Lumia 520** on a PC, from the first instruction of the Boot ROM to the loading of the Windows kernel, with [QEMU](https://www.qemu.org/). There is nothing to patch in the images: they are read from a dump of the eMMC, checked and started by each other, as on the phone.

It's useful to follow the boot step by step in a debugger, to see which registers a stage uses, or to try a modified image without risking the phone.

![Nokia logo displayed by the emulated phone](./nokia-logo.png)

QEMU doesn't know the MSM8227 / MSM8930. The [patch](./tools/lumia520-qemu-11.2.0.patch) adds a `lumia520` machine with two processors on one bus:

| CPU | Runs |
|-----|------|
| `msm-arm7` | [PBL](../pbl.md), [SBL1](../sbl1.md), then the [RPM firmware](../rpm.md) |
| `krait` (a Cortex-A15 with the registers specific to the Krait) | [SBL2](../sbl2.md), [TZ](../tz.md), [SBL3](../sbl3.md), [UEFI](../uefi.md), Windows boot manager |

## How far it goes

| Stage of `run.py` | What runs | Reached after (4-core PC) |
|-------------------|-----------|--------------------------:|
| `sbl1`, `sbl2`, `tz`, `rpm`, `sbl3` | The bootloaders, TrustZone and the RPM firmware | 1 to 2 s |
| `uefi` | UEFI drivers, then [NokiaBootMgrApp](../../uefi_modules/nokiabootmgrapp.md) | 2 s |
| `bootmgr` | `bootarm.efi`, then [mobilestartup.efi](../../uefi_modules/mobilestartup.md), which checks the battery | 20 s |
| `windows` | The kernel and the boot drivers are loaded from MainOS | 40 s |

It stops there: [`MpParkDxe`](../uefi.md#second-krait-core), a UEFI driver, starts the **second Krait core** and waits for it. The emulated board has only one. **Windows itself doesn't start.**

## Prerequisites

- A PC with Python 3 and one of:
  - Windows with [Git for Windows](https://gitforwindows.org/) (the commands for Windows are for **Git Bash**),
  - Linux (tested on Ubuntu 24.04).
- About 4 GB of free disk space, plus the size of the eMMC image.
- `PBL.BIN`: the 128 KiB of the Boot ROM, see [Dump the Boot ROM](../../boot_rom_dump/README.md).
- `eMMC.img`: a raw image of the **whole eMMC** (with its GPT), read in [mass storage mode](../sbl3.md#mass-storage-mode) with a tool like [Win32DiskImager](https://sourceforge.net/projects/win32diskimager/).

> [!NOTE]
> Tested with one eMMC image only, from an [unlocked](../../unlock_bootloader/Readme.md) Lumia 520 with the [engineering SBL3](../sbl3.md#engineering-version). On such a phone, a modified SBL2 is accepted.

> [!WARNING]
> An eMMC image contains personal data and the identifiers of the phone. Don't publish it.

## Build QEMU

### On Windows

Everything stays in one folder, nothing is installed in Windows. Copy the content of [tools](./tools) to a new folder with a short path without spaces, and open Git Bash in it.

1. Download and extract the compiler ([MSYS2](https://www.msys2.org/)) and the source code of QEMU 11.2.0. Some folders that aren't needed are skipped (symbolic links in them can't be created by Git Bash):

```sh
mkdir -p toolchain src
curl -fLO https://github.com/msys2/msys2-installer/releases/download/nightly-x86_64/msys2-base-x86_64-latest.tar.xz
curl -fLO https://download.qemu.org/qemu-11.2.0.tar.xz
tar xJf msys2-base-x86_64-latest.tar.xz -C toolchain
tar xJf qemu-11.2.0.tar.xz -C src --strip-components=1 \
    --exclude='*/roms/*' --exclude='*/tests/lcitool*' --exclude='*/.gemini' --exclude='*/.claude'
```

2. Install the compiler and the libraries in this local copy of MSYS2 (the first command only initialises it):

```sh
export MSYSTEM=UCRT64 CHERE_INVOKING=1 MSYS2_PATH_TYPE=strict
toolchain/msys64/usr/bin/bash.exe -lc true
toolchain/msys64/usr/bin/bash.exe -lc 'P=mingw-w64-ucrt-x86_64
  pacman -Sy --noconfirm --needed $P-gcc $P-glib2 $P-pkgconf $P-ninja $P-dtc $P-gdb-multiarch \
         $P-python $P-python-setuptools $P-python-pip make diffutils patch'
```

3. Apply the patch and build `build/qemu-system-arm.exe`:

```sh
patch -d src -p1 --binary < lumia520-qemu-11.2.0.patch
bash build.sh
```

The first build takes about 20 minutes on a 4-core PC. `build.sh` configures QEMU the first time only. After a change in `src`, run it again: only the changed files are compiled.

### On Linux

`build.sh` is for Windows only: on Linux, QEMU is built with the compiler and the libraries of the distribution. Copy the content of [tools](./tools) to a new folder and open a terminal in it.

1. Install the compiler and the libraries (Ubuntu or Debian):

```sh
sudo apt install build-essential curl ninja-build pkg-config python3-venv libglib2.0-dev libfdt-dev
```

2. Download and extract the source code of QEMU 11.2.0, then apply the patch:

```sh
mkdir -p src build
curl -fLO https://download.qemu.org/qemu-11.2.0.tar.xz
tar xJf qemu-11.2.0.tar.xz -C src --strip-components=1
patch -d src -p1 --binary < lumia520-qemu-11.2.0.patch
```

3. Configure and build `build/qemu-system-arm`:

```sh
cd build
../src/configure --target-list=arm-softmmu --without-default-features \
    --enable-system --enable-tcg --without-default-devices --with-devices-arm=lumia520 --disable-docs
ninja qemu-system-arm
cd ..
```

After a change in `src`, run only `ninja -C build qemu-system-arm` again.

## Run

```sh
python run.py PBL.BIN eMMC.img
```

On Linux, the command is `python3`, and the path of QEMU must be given (`run.py` looks for the Windows one by default):

```sh
python3 run.py PBL.BIN eMMC.img --qemu build/qemu-system-arm
```

On Linux, `QMP: [Errno 104] Connection reset by peer` at the end is harmless: QEMU has closed.

The eMMC image is **never modified**: what the phone writes goes to a temporary file, lost at the end. The changes made during a run (UEFI variables, charge log…) are therefore forgotten.

`run.py` prints the boot logs, compares the loaded images with the ones of the eMMC, and lists the stages reached. The exit code is 0 if the stage given by `--until` was reached.

| Option | Role |
|--------|------|
| `--until STAGE` | Stops at this stage (default `windows`) |
| `--seconds N` | Time limit (default 120) |
| `--keep` | Runs until the time limit, even once the stage is reached |
| `--screenshot FILE.png` | Saves the screen of the phone at the end |
| `--machine OPTIONS` | [Options of the machine](#machine-options), separated by commas |
| `--log-regs` | Prints the first access to each register without a model, with the address of the code |
| `--peek ADDRESS:SIZE` | Shows some physical memory at the end |
| `--gdb` | Waits for a [debugger](#debug-with-gdb) |
| `--icount` | One thread, time counted in instructions: slower but repeatable (tested up to `uefi`) |
| `-- …` | Other options, given to QEMU. The options of `run.py` must then be before `PBL.BIN` |

### Machine options

| Option | Default | Role |
|--------|---------|------|
| `secure` | `on` | Secure boot fuses blown, with the root key hash of Nokia. `off`: as if the phone had never been locked |
| `battery` | 4000 | Battery voltage in mV, 0 = no battery |
| `charger` | 0 | Charger detected by the PMIC, 0 = none |
| `dload` | `off` | `on`: SBL3 starts its [download mode](../sbl3.md#download-mode), once, as after a reset with the cookie |
| `boot-option` | 3 | [Boot option](../pbl.md#boot-options) in the fuses. 3 boots from the eMMC; the real value on a Lumia 520 is not known |
| `camera`, `volume-up`, `volume-down` | `off` | `on`: this key is [held](#keys) |

For example, `--machine battery=3300` shows the reaction of [SBL1](../sbl1.md) to a weak battery: it powers the phone off.

## Debug with GDB

```sh
python run.py PBL.BIN eMMC.img --gdb --seconds 3600
```

The phone is stopped before its first instruction. In another Git Bash, start `toolchain/msys64/ucrt64/bin/gdb-multiarch.exe` (add its folder to the `PATH`). On Linux, add `--qemu build/qemu-system-arm` to the command above, and start `gdb-multiarch` (package of the same name) in another terminal. Each CPU is an _inferior_: 1 = Krait, 2 = ARM7. This stops at the first instruction of SBL1:

```
set architecture armv7
target extended-remote 127.0.0.1:1234
add-inferior
inferior 2
attach 2
set schedule-multiple on
hbreak *0x2a000000
continue
```

The addresses are the ones of the pages of the [boot stages](../README.md#bootloader-stages).

> [!TIP]
> Several stages use the same addresses one after the other (SBL1 then TZ at `0x2A000000`). To debug TZ or the UEFI, first stop at the start of the wanted stage, then set the other breakpoints.

## Keys

The camera and volume keys are held from the start with the [machine options](#machine-options), for example `--machine camera=on`. They can also be pressed (`true`) and released (`false`) while the phone runs, with a QMP command:

```json
{"execute": "qom-set", "arguments": {"path": "/machine", "property": "camera", "value": true}}
```

`run.py` uses its QMP connection itself: add another one, such as `-- -qmp tcp:127.0.0.1:4521,server=on,wait=off`, and send `{"execute": "qmp_capabilities"}` first.

The keys are GPIOs of the PMIC, counted from 0: 2 volume up, 7 volume down, 9 camera (10 is probably its half press, and follows it). Their level is read in the real-time status `0x1C3`, after the choice of the block in `0x1C0`: `0x18` for the GPIOs 0 to 7, `0x19` for the next ones. **A key held reads 0.** The levels without any key (`0x68D`) are the ones [read on a phone](../../drivers/qcpmic8930.md).

With the camera key, [NokiaUefiHotkeyApp](../../uefi_modules/nokiauefihotkeyapp.md) writes the download mode cookie, as on the phone, but the reset that should follow never comes: `MpParkDxe` waits for the second core first. After a `system_reset` by QMP (with `-- -action reboot=reset`), SBL3 starts its mass storage.

## Run U-Boot

U-Boot can run [in place of the UEFI](../uefi.md#other-code-in-place-of-the-uefi), written in the `UEFI` partition of a copy of the eMMC image. Tested with the branch `nokia-fame` of [samcday/u-boot](https://github.com/samcday/u-boot), with changes that are not in this repository:

- The prompt, on the serial port. `run.py` only saves its output: to type commands, start QEMU with `-serial tcp:127.0.0.1:4800,server=on,wait=off`.
- The eMMC.
- `fastboot` by USB/IP (`18D1:4EE0`): variables and a download. `fastboot boot` starts [Linux](#run-linux); `flash` was not tested.

The screen and the keys don't work in U-Boot: it stops at the version of the display controller, which has no model, and the cause is not known for the keys.

## Run Linux

U-Boot starts Linux with `fastboot boot`. Tested with the branch `b4/msm8930-bring-up` of [samcday/linux](https://github.com/samcday/linux) (7.1-rc6), with changes that are not in this repository: shell on the serial port, eMMC, network over USB, watchdog and reboot.

> [!IMPORTANT]
> Add `nr_cpus=1` to the command line of the kernel. Only one Krait core is emulated: without this option, the kernel waits about one second for the second one, then works, but hangs at reboot, when it stops the eMMC.

## Reset the phone

`run.py` gives `-no-reboot` to QEMU, which therefore stops at the first reset. To let the phone start again:

```sh
python run.py --keep PBL.BIN eMMC.img -- -action reboot=reset
```

The two CPUs start again from the Boot ROM, and the IMEM is kept. With the [download mode cookie](../sbl3.md#download-mode) in the IMEM before a reset, SBL3 clears it and doesn't start the UEFI.

## Connect the phone to the PC by USB

QEMU can export the emulated phone by [USB/IP](https://docs.kernel.org/usb/usbip_protocol.html): Linux then sees it as a real USB device. For example, with the [mass storage of the engineering SBL3](../sbl3.md#usb-mass-storage):

```sh
python3 run.py --qemu build/qemu-system-arm --keep --seconds 600 --machine dload=on PBL.BIN eMMC.img \
    -- -chardev socket,id=usb,host=127.0.0.1,port=3240,server=on,wait=off
```

The connection must have the id `usb`. When QEMU prints `USB: the phone is ready to be attached`, in another terminal:

```sh
sudo modprobe -a vhci-hcd usb-storage
echo 05c6:9006:m | sudo tee /sys/module/usb_storage/parameters/quirks
sudo usbip attach -r 127.0.0.1 -b 1-1
```

The whole eMMC appears as a disk. What is written to it is lost at the end, like the other changes. To disconnect it, unmount its partitions, then `sudo usbip detach -p 0`.

> [!WARNING]
> The `quirks` setting (lost at reboot) limits the size of the transfers. SBL3 has a buffer of 64 KB for the reads, followed by the status it sends to the PC. A larger read overwrites this status with data of the disk: Linux, which reads up to 120 KB at once, then gets only I/O errors until SBL3 restarts. A real phone should do the same, as it runs the same code (not checked). See [Limit of 64 KB per read](../sbl3.md#limit-of-64-kb-per-read).

> [!NOTE]
> - Linux may mount the partitions, and write to `MainOS` and `Data`, as soon as the disk appears. See [Use with Linux](../sbl3.md#use-with-linux).
> - The mass storage of SBL3 can be attached only once: after a second USB reset, it doesn't answer anymore. Restart QEMU.
> - The [USB interface of NokiaBootMgrApp](../../uefi_modules/nokiabootmgrapp.md#usb-interface) doesn't work: the UEFI starts the controller, but doesn't answer to the PC, even with the `charger` option. The cause is not known, maybe the detection of the cable, which is not modelled.
> - Only tested on Linux.

### Emergency download mode

With `--machine boot-option=13` instead of `dload=on`, the Boot ROM starts its [emergency download mode](../pbl.md#emergency-download-mode-edl) (`05C6:9008`) and doesn't read the eMMC. `run.py` then shows no stage. The PBL answers to its commands, but the [emergency programmer](../programmer.md) was not tested.

## What is emulated

All the registers are in `src/hw/arm/lumia520.c`, except the ones of the USB controller, in `src/hw/arm/lumia520-usb.c`. A register without a model returns the last value written, 0 at first: that's enough for most of the clock and pin settings.

| Block | Model |
|-------|-------|
| eMMC (SDC1) | Reads and writes, through the FIFO or the DMA (BAM). Interrupts 104 (controller) and 98 (DMA). The DMA pipes are the ones given by the driver at `0x1240081C`, 0 and 1 by default. RPMB partition |
| Crypto engines | SHA-1, SHA-256, AES ECB/CBC/CTR, through the registers or the data mover (ADM) |
| PMIC (PM8038) | Registers, battery and charger detection, ADC, battery gauge, camera and volume [keys](#keys) (level only: no interrupt). The banks of the GPIO registers `0x150`–`0x15B` are kept, but this configuration has no effect on the level |
| Timers | ARM7, Krait and TZ timers, slow clock. The Krait timers raise their interrupts: 17 (DGT) and 18 (GPT) |
| Watchdog of the Krait | At `0x0200A038` and `0x0208A038`. The bark raises the interrupt 20, the bite [resets the phone](#reset-the-phone) |
| Display | Answers of the panel (DSI) only. The screen is the memory at `0x80400000` (480 × 800, 32 bits) |
| USB | Controller in device mode, [connected to the PC](#connect-the-phone-to-the-pc-by-usb) by USB/IP. Without this connection, no cable |
| RPM requests | The RPM has its own interrupt controller. Connected: the request of the Krait (bit 2 of `0x02011008`, [interrupt 47](../rpm.md#interrupts)) and its acknowledgement (bit 10 of `0x63040`, interrupt 51 of the Krait). Not the other masters, nor the timers and the watchdog of the RPM |
| Clocks | The status bits say if a clock is stopped, from its enable bit. The list comes from the Linux drivers (`gcc-msm8960.c`, `mmcc-msm8960.c`). The clocks shared by votes always run |
| Others | Interrupt controller, serial port (interrupt 154), random number generator, frequency meter |

### Differences with a phone

- Made-up values: hardware AES key (zeroes), most of the fuses, registers of the PMIC at power-on, manufacturer of the SDRAM, number of BAM pipes, EXT_CSD of the eMMC (except its size).
- PLL locks, SDRAM calibration and similar status bits are always "done". The watchdog of the ARM7 never expires.
- The bite of the Krait watchdog always resets the phone, and the memories (SDRAM, IMEM) keep their content after any reset. Not checked on a phone. A bark or bite time of 0 is ignored.
- USB: no host mode, no isochronous transfers, high speed only. The PHY, the clocks and the detection of the cable are not modelled. The number of endpoints (16) is an assumption.
- The RPMB partition is blank, without a key, at each start: an eMMC image doesn't include it.
- The panel always answers with the ID `E3 85 C0`, the one [read on a Lumia 520](../../drivers/oempanel.md).
- The battery ID (730 mV) and the thermistor (20 to 25 °C) are values accepted by the drivers.
- The times in the boot logs aren't those of a phone.

## Files

- [lumia520-qemu-11.2.0.patch](./tools/lumia520-qemu-11.2.0.patch) — all the changes to QEMU 11.2.0.
- [build.sh](./tools/build.sh) — configures and builds QEMU on Windows.
- [run.py](./tools/run.py) — boots the phone and reports the stages reached.

## See also

- [Boot](../README.md)
- [Physical Memory Mapping](../../memory/README.md)
- [Dump the Boot ROM (PBL)](../../boot_rom_dump/README.md)
