# RPM (Qualcomm Resource Power Manager firmware)

The `RPM` image is the firmware of the **Resource Power Manager**, the small **ARM7TDMI** processor that also ran the PBL and [SBL1](./sbl1.md). It is loaded by [SBL2](./sbl2.md#boot-configuration) from the [`RPM` partition](../windows_partitions/README.md) (sectors `0xD000`–`0xD3E7`, partition type GUID `098DF793-D712-413D-9D4E-89D711772228`), and started by the ARM7 when SBL2 [signals it](./sbl1.md#hand-off-to-sbl2) just before jumping to [SBL3](./sbl3.md). See [Boot](./README.md) for the overall chain.

From then on the RPM runs alone on the ARM7, from the **RPM code RAM** (`0x20000`–`0x44000`). It owns the resources that several processors share: the PMIC regulators (PM8038), the XO clocks, the bus fabrics, the DDR clock, and the chip-wide low power modes (**XO shutdown** and **VDD min**). The other processors ("masters": the Krait/apps, the modem, the LPASS Hexagon and the RIVA/WCNSS) can't touch these resources directly. They send **requests** through the [message RAM](#message-ram) and an interrupt, and the RPM aggregates the votes of all masters.

This page is reverse-engineered from a dump of the `RPM` partition of the Lumia 520. Nothing has been tested on a phone. Most function names come from a symbolized **APQ8064 / PM8921** RPM image (its source paths are `8064`) that was matched against this one (`apply_rpm_symbols.py`), so a few names still say `PM8921` where the code is the PM8038 version. The names `rbcpr_init`, `rbcpr_process_recommendation`, `clk_regime_init` and `vddcx_corner_fuse_adjust` were given by hand: the APQ8064 image has no equivalent. The structures and the resource ids below were also checked against the symbolized `RPM.elf` of an **MSM8960** release (build `0x010100A4`): the two reference images only differ in a few resource slots.

## Loading the image in IDA

As for [SBL2](./sbl2.md#loading-the-image-in-ida) and [TZ](./tz.md#loading-the-image-in-ida), the raw `RPM.img` is wrapped in a minimal ELF (`python mbn2elf.py RPM.img RPM.elf`). The code is **ARM / Thumb (ARMv4T)**, loaded at **`0x20000`**, which is also the entry point. Most of the C code is Thumb; the vector table, the start-up code and the exception stubs are ARM.

To convert between a code address and a file offset in the **original `RPM.img`**:

> **file offset = address − `0x20000` + `0x28`**

## Image layout

| Segment | File range (`RPM.img`) | Load range | Content |
|---------|-----------|------------|---------|
| `.header` | `0x0`–`0x28` | — | 40-byte boot image header |
| `.text` | `0x28`–`0x1F5FC` | `0x20000`–`0x3F5D4` | Code, read-only data and the initial `RW` data (`0x1F5D4` bytes) |
| `.signature` | `0x1F5FC`–`0x1F6FC` | `0x3F5D4` | Signature (`0x100` bytes) |
| `.certificates` | `0x1F6FC`–`0x20EFC` | `0x3F6D4` | Certificate chain (`0x1800` bytes) |
| padding | `0x20EFC`–`0x7D000` | — | Fill |

### Boot image header (`0x0`)

| Offset | Value | Meaning |
|-------:|-------|---------|
| 0x00 | `0x00000017` | Image id (`0x17`, RPM) |
| 0x04 | `0x00000003` | Header version |
| 0x08 | `0x00000000` | Image source |
| 0x0C | `0x00020000` | Image destination / load address |
| 0x10 | `0x00020ED4` | Image size (code + signature + certificates) |
| 0x14 | `0x0001F5D4` | Code size |
| 0x18 | `0x0003F5D4` | Signature pointer |
| 0x1C | `0x00000100` | Signature size |
| 0x20 | `0x0003F6D4` | Certificate chain pointer |
| 0x24 | `0x00001800` | Certificate chain size |

The `RPM` partition is `0x3E8` sectors (`0x7D000` bytes) — see the [eMMC partitions](../windows_partitions/README.md).

### Code RAM at run time

The linker symbols in the literal pool (`Image__RPM_DATA_RW__Base`, `Image__RPM_STACK__Base`, …) give the run-time layout of the code RAM:

| Range | Size | Content |
|-------|-----:|---------|
| `0x20000`–`0x38F20` | `0x18F20` | Code and read-only data |
| `0x38F20`–`0x3B9B0` | `0x2A90` | `RW` data. Load address = run address, so the copy done by `rpm_ram_init` changes nothing |
| `0x3B9B0`–`0x3F44B` | `0x3A9B` | `ZI` data (already zero in the image) |
| `0x3F44C`–`0x3F5D4` | `0x188` | Init-only code (`vddcx_corner_fuse_adjust`, `sleep_early_init`), run once at start-up |
| `0x3F44C`–`0x43950` | `0x4504` | DAL heap, set up by `DALSYS_InitMod` **over** the init-only code once it has run |
| `0x43950`–`0x43E50` | `0x500` | Stack (filled with `0xCCCCCCCC` at reset) |
| `0x43FE0`–`0x44000` | `0x20` | Exception vector redirection table (see [Start-up](#start-up)) |

The stack covers the SBL1 [mailbox](./sbl1.md#hand-off-to-sbl2) at `0x43C00` and the start of the SBL1 hand-off stub at `0x43E00`. Both are dead once the RPM firmware runs.

The whole code RAM (`CODERAM.BIN`) and the message RAM (`RPM_MSG.BIN`) are part of the [SBL3 RAM dump](./sbl3.md#memory-regions), and of the crash dump registered by [qccdi8930.sys](../drivers/qccdi8930.md) (subsystem `RPM`).

## Start-up

The image starts with the ARM exception vector table at `0x20000` (reset, undefined, SWI, prefetch abort, data abort, reserved, IRQ, FIQ). The ARM7 boot ROM doesn't jump to these vectors directly: its vectors go through the table at **`0x43FE0`**, which SBL1 had [filled with its own handlers](./sbl1.md#hand-off-to-sbl2). The first thing `rpm_ram_init` does is to rewrite the 8 entries with `0x20000 + 4 × i`, so the exceptions now land in the RPM vector table.

The reset vector (`0x20020`, ARM):

1. Switches to SVC mode with interrupts masked and fills the stack `0x43950`–`0x43E50` with `0xCCCCCCCC`.
2. Sets the stack pointers: `0x43E50` for SVC, undefined, abort and FIQ, `0x43DD0` for IRQ and `0x43D50` for System.
3. Branches to `rpm_main_ctl` (`0x36304`, Thumb), which never returns:

| Step | Function | Role |
|------|----------|------|
| 1 | `rpm_ram_init` (`0x3633C`) | Redirects the vectors (`0x43FE0`), sets bit 6 of the clock register `0x9027E0` (`RPM_MSG_RAM_HCLK_CTL`), **clears the whole message RAM** (`0x108000`, `0x6000` bytes), copies the `RW` data |
| 2 | `xpu_init` | Empty |
| 3 | `sleep_early_init` (`0x3F53C`) | Writes the [sleep statistics](#sleep-statistics) header at `0x10DD00`, and picks the VDD min sleep voltage of rail 0 from the QFPROM (`0x7000C0` bits 29–31: 500 mV for values 1–4, else 650 mV) |
| 4 | `vddcx_corner_fuse_adjust` (`0x3F44C`) | Applies the [VDDCX corner fuses](#vddcx-corners-and-rbcpr) |
| 5 | `rpm_start` (`0x363AC`) | Sets `dalInitFcn = rpm_init` and `dalIdleFcn = sleep_perform_lpm`, then `DALSYS_InitMod` sets up the DAL heap, the interrupt "trampoline" (`tramp_init`) and starts the **REX** scheduler (`rex_init`) |

REX runs `rpm_init` (`0x360C8`) once, then loops in the idle task (`"REX Idle Task"`) on `sleep_perform_lpm`.

`rpm_init`, with interrupts locked:

1. Checks the chip version (TLMM `0x802054`, bits 28–31 ≥ 2), starts the log (`rpm_log_init`, see [Log](#log)), the watchdog (`dog_init`), the error handler (`err_init`) and NPA (`npa_init`).
2. Attaches the RPM firmware DAL driver (`DAL_RPMFWDeviceAttach`, device id `0x2000080`). Its `DalRPMFW_DriverInit` clears the status sequence, initialises the 4 [masters](#masters), writes the RPM version in the message RAM and creates the request handlers.
3. Calls the 9 init functions of the table at `0x38F24`, kicking the watchdog before each one:

| # | Function | Role |
|--:|----------|------|
| 0 | `rpm_ctl_init` | Driver of the `RPM_CTL` resource (RPM feature flags) |
| 1 | `ddr_init` | DDR (EBI1) controller state, DDR self refresh / clock switching |
| 2 | `pm_init` | PMIC (PM8038) over SSBI, then the PMIC resource drivers (`pm_rpm_npa_init`) |
| 3 | `railway_init` | VDDCX / VDDMX rails and their corners |
| 4 | `clk_regime_init` | Clocks: PLLs 7 and 8, clock sources, fabric clocks (`clk_regime_msmc_init`) |
| 5 | `icb_ll_init` | Bus fabric arbitration (ICB): `HAL_AXIFAB_SYSFAB_2_0`, `HAL_AXIFAB_APPSSFAB_2_0`, `HAL_AXIFAB_MMSSFAB_2_0` |
| 6 | `svs_init` | RPM processor speed (`"rpm svs"`): 32 MHz or 64 MHz |
| 7 | `rbcpr_init` | [RBCPR](#vddcx-corners-and-rbcpr), adaptive VDDCX voltage |
| 8 | `sleep_init` | Sleep NPA nodes, low power resources, MPM / vMPM (`sleep_target_init`) |

4. Injects a request on behalf of the apps master: `PXO_CLK` = 1 in the active set (`RPMFW_Debug_SoftRequest(0, 0, 6, 4, &1)`), then writes `0x400` to `0x63040` and `0x63060`: the "message" interrupt to the apps processor (see [Interrupts](#interrupts)).

## Masters

The firmware serves **4 masters** (the MSM8960 and APQ8064 layouts reserve 5: the fifth one is the DSPS, the sensor processor, on the MSM8960). Each one has a request handler and a "set changer" (the object that switches between the active and the sleep set), created by `RPMFW_TargetCfg_CreateRequestHandlers` / `RPMFW_TargetCfg_CreateSetChangers`:

| Master | Name | Handler / changer | Interrupt from the master | Interrupt to the master (`0x63040`) | Wake-up interrupt (`0x63040`) |
|-------:|------|-------------------|--------------------------:|-------------------------------------|-------------------------------|
| 0 | Apps (Krait) | `apps handler` / `apps changer` | 11 | `0x63040` bit 10 | `0x63040` bit 13 |
| 1 | Modem (`MPSS_SW`) | `modem handler` / `modem changer` | 12 | `0x63040` bit 26 | `0x63040` bit 29 |
| 2 | LPASS (audio DSP) | `lpass handler` / `lpass changer` | 13 | `0x63040` bit 22 | `0x63040` bit 25 |
| 3 | RIVA (WCNSS) | `riva handler` / `riva changer` | 27 | `0x63044` bit 6 | `0x63044` bit 9 |

Each master gives two **configuration sets**: the **active** set (0, `Primary_Active`) and the **sleep** set (1). The RPM applies a master's sleep set when all its cores have gone down, and the active set again when one comes back. It learns this from the SPM shutdown / bring-up interrupts of each core (`RPMFW_SPM_InitMaster`, `RPMFW_SPM_BringupISR`). The shutdown count and the active core mask of each master are kept in the message RAM at `0x10B100 + 32 × master`.

## Message RAM

The message RAM is at **`0x108000`–`0x10E000`** (24 KB). The RPM clears it at reset. The layout matches the `RPMMessageRAMLayout` type of the MSM8960 and APQ8064 images, except that this firmware has 4 masters (they have 5), an 8 KB log buffer (6 KB there) and its own [request offsets](#resources):

| Range | Content |
|-------|---------|
| `0x108000`–`0x108400` | [Status](#status-area): RPM version, supported resources, resource status |
| `0x108400 + 0xA00 × m` | [Master `m`](#per-master-area) (`m` = 0–3): control, request, acknowledge |
| `0x10AC00`–`0x10B100` | Statistics (`ResourceStats1/2`, `OtherStats1/2`), used by the request time estimator (`theEstimator`) |
| `0x10B100`–`0x10B180` | Per-master statistics: `NumShutdowns`, `ActiveCores` (32 bytes each) |
| `0x10B600`–`0x10D808` | [Log](#log) (header, write core, buffer, read core) |
| `0x10DB00`–`0x10DB9C` | [RBCPR statistics](#vddcx-corners-and-rbcpr) |
| `0x10DD00`–`0x10DD4C` | [Sleep statistics](#sleep-statistics) |

[qcpep8930.sys](../drivers/qcpep8930.md#physical-memory) maps the first `0x4000` bytes (status, masters, statistics and the log header), the RBCPR statistics and the sleep statistics.

### Status area

Written by the RPM, read by the masters:

| Offset | Size | Content |
|-------:|-----:|---------|
| 0x00 | 12 | RPM version: major **3**, minor **0**, build **`0x010100C1`** (`RPM_SetLocalVersion` with master 4 = the RPM itself). The reference images have builds `0x010100A4` (MSM8960) and `0x010100A8` (APQ8064) |
| 0x0C | 12 | Supported resources: one bit per [resource id](#resources) (96 bits) |
| 0x1C | 4 | Status sequence number |
| 0x20… | | Status of each resource, at the offset of the table `0x3A52E` (`RPM_CTL` at 0x20, `CXO_CLK` 0x24, …, PM8038 `S1` at 0x7C, …, `VDDCX_CORNER` at 0x1B4) |

### Per-master area

Each master block is `0xA00` bytes, at `0x108400 + 0xA00 × m`:

| Offset | Size | Content |
|-------:|-----:|---------|
| 0x000 | 12 | Version requested by the master (major, minor, build) |
| 0x00C | 4 | `Change_Req`: bit 0 = active set, bit 1 = sleep set, bit 30 = notification, bit 31 = rejected |
| 0x02C | 12 | `Resource_Ind_Req`: one bit per resource changed in the request |
| 0x03C | 4 | `Change_Ack` (same bits as `Change_Req`) |
| 0x05C | 12 | `Resource_Ind_Ack` |
| 0x200 | 0x2A4 | **Request** data: one slot per resource, at the offset of the table `ResourceOffsetTable` (`0x3A478`) |
| 0x5D0 | 8 | vMPM wake-up time and sleep duration of the master (`RPM_GetWakeupTime`) |
| 0x5D8 | 32 | vMPM masks written by the master, 8 bytes each: `vmpm_enable`, `vmpm_detect_ctl` (0x5E0), `vmpm_polarity` (0x5E8), `vmpm_clear` (0x5F0) |
| 0x600 | 0x2A4 | **Acknowledge** data (same layout as the request) |
| 0x9D8 | 24 | vMPM acknowledge of `vmpm_enable`, `vmpm_detect_ctl` (0x9E0) and `vmpm_polarity` (0x9E8) |
| 0x9F8 | 8 | `vmpm_status`: the pending wake-up interrupts, given by the RPM |

The vMPM addresses of each master are in the table at `0x38398` (`vmpm_masters_info`, 44 bytes per master).

A request goes like this. The master writes the new values in its request slots, sets the matching `Resource_Ind_Req` bits and `Change_Req`, then raises its interrupt to the RPM. `RPMFW_ISR` queues the master's request handler. The handler hands each resource to its driver, writes the acknowledge, then raises the master's interrupt. `RPM_ReqIsClear` / `RPM_AckIsClear` test that `Change_*` and the 3 `Resource_Ind_*` words are 0.

## Resources

The resource ids are those of the `DAL_rpm_ResourceType` enum, which is identical in the MSM8960 and APQ8064 images (91 ids here, 90 there) and contains the PM8038 names used below. Only the ids that have a slot in `ResourceOffsetTable` are valid:

| Id | Resource | Request size | Driver |
|---:|----------|-----:|--------|
| 0 | `NOTIFICATIONS` | 32 | RPMFW |
| 1 | `REQUEST_INVALIDATE` | 32 | `RPMFW_Invalidate_Init` |
| 2 | `TRIGGER_TIMED` | 8 | `RPMFW_Trigger_Init` |
| 3 | `RPM_CTL` | 4 | `rpm_ctl_init`. The votes of all masters are ORed (7 bits). Bit 0 disables the RPM halt, bit 4 disables the full CXO/PXO split (`RPM_is_halt_enabled`, `RPM_is_full_cxo_pxo_split_enabled`), see `DisableRpmHalt` / `DisablePxoCxoSplit` in [qcpep8930.sys](../drivers/qcpep8930.md) |
| 4 | `TRIGGER_CLEAR` | 24 | `RPMFW_Trigger_Init` |
| 5, 6 | `CXO_CLK`, `PXO_CLK` | 4 | NPA `/xo/cxo`, `/xo/pxo` |
| 7 | `QDSS_CLK` | 4 | NPA `/clk/qdss` |
| 8–14 | `APPS_FABRIC_CLK`, `SYSTEM_FABRIC_CLK`, `MM_FABRIC_CLK`, `DAYTONA_FABRIC_CLK`, `SFPB_CLK`, `CFPB_CLK`, `MMFPB_CLK` | 4 | NPA `/clk/bus/afab`, `sfab`, `mmfab`, `dfab`, `sfpb`, `cfpb`, `mmfpb` |
| 16 | `EBI1_CLK` | 4 | NPA `/clk/mem/ebi1` (DDR clock) |
| 18–29 | `APPS_`/`SYS_`/`MMSS_FABRIC_CFG_HALT`, `_CFG_CLKMOD`, `_CFG_IOCTL`, `_ARB` | 8, 12, 4, then 24 / 80 / 44 for `_ARB` | ICB (`icb_ll_init_cb`) |
| 30–35 | PM8038 `S1`–`S6` | 8 | `S1` = NPA `/legacy/railway/vddcx`; `S2`, `S4` = PMIC NPA nodes; others = PMIC driver |
| 36–62 | PM8038 `L1`–`L27` | 8 | `L23` = PMIC NPA node; `L24` = NPA `/legacy/railway/vddmx`; others = PMIC driver |
| 63, 64 | PM8038 `CLK1`, `CLK2` | 8 | No driver registration found |
| 65, 66 | PM8038 `LVS1`, `LVS2` | 4 | PMIC driver |
| 80 | `NCP` | 8 | No driver registration found |
| 81 | `CXO_BUFFERS` | 4 | PMIC NPA node |
| 82, 83 | `USB_OTG_SWITCH`, `HDMI_SWITCH` | 4 | No driver registration found |
| 87 | `VDDCX_CORNER` | 4 | NPA `/vreg/vddcx` (railway corner) |

The other ids (`RBCPR_CLK` 15 — registered for NPA `/clk/rbcpr`, but the registration fails since the id has no slot —, `APPS_L2_CACHE_CTL` 17, `DDR_DMM` 84, `EBI1_CH0/1_RANGE` 85/86, `LOW_POWER_LED` 88, `LOW_POWER_GPIO` 89, and 90) have no slot. Their offset is `0xFFFF` in the table, except 88–90 where it is 0 (not filled in). A driver registers its resources with `DalRPMFW_RegisterDriver` (a callback per request) or `DalRPMFW_RegisterNPADriver`. The latter forwards each master's vote to an NPA resource through one NPA client per master (`RPMFW_Drivers_RegisterNPADriver`).

The ids 30–66 follow the PM8038 numbering (`DAL_RPM_RESOURCE_PM8038_*`): they are what [qcpep8930.sys](../drivers/qcpep8930.md#pmic-requests) produces with `MapVRegPppToRpmResourceId_Pm8038_01`.

The request offsets are specific to this firmware. They are the same as on the MSM8960 only for the ids 0–6 and 8–21: the `_ARB` slots are smaller here (24, 80 and 44 bytes, instead of 48, 116 and 92), which moves all the next ones. The status offsets are the same for the ids 3–65, except `QDSS_CLK`. `VDDCX_CORNER` has no slot at all in the MSM8960 and APQ8064 tables.

## Low power modes

`sleep_perform_lpm` is the REX idle loop. It kicks the watchdog, runs the pending NPA events and the scheduled work (`sched_run`). When nothing is left before the next deadline, it chooses a mode:

- If the sleep is "limited", the RPM only **halts** (`rpm_halt_enter`, if `RPM_CTL` allows it): it freezes the watchdog, programs the timer block at `0x62040` with the time left, clears and enables QGIC interrupt 17 (`0x60280`, `0x60100`), writes 1 to `0x63004`, then disables interrupt 17 again when it wakes up.
- Otherwise the **sleep solver** (`sleep_solver`) picks the deepest low power resource mode (LPRM) allowed by the time left and by the votes on `/sleep/uber` (`xo_shutdown`, `vdd_min`, `rpm_halt`), then calls the enter / exit functions of the chosen modes.

| Mode | Enter / exit | What it does |
|------|--------------|--------------|
| XO shutdown | `xo_shutdown_enter` / `xo_shutdown_exit` | Sets up the MPM to turn the XOs off (XO 1 always, XO 0 only when the full CXO/PXO split is disabled), keeps both rails at 1150 mV, arms the MPM sleep timer |
| VDD min | `vdd_min_enter` / `sub_37BF8` | Same, plus lowers the rails: rail 0 to 650 mV (or 500 mV, see [Start-up](#start-up)), rail 1 to 750 mV (both 1150 mV when active) |
| RPM halt | `rpm_halt_enter` | ARM7 halt only |

The MPM ("MSM Power Manager", `mpm_*`, `HAL_MPM_V1`) does the actual XO and rail sequencing while the RPM is asleep. The vMPM (`vmpm_*`) gives each master a virtual copy of the MPM wake-up interrupts in its message RAM area (`0x5D8…` for the masks, `0x9F8` for the status, see [Per-master area](#per-master-area)). It forwards the wake-up interrupts to the apps processor with `0x800` written to `0x63040` (`send_apss_vmpm_interrupt`).

### Sleep statistics

`sleep_early_init` writes a small table at **`0x10DD00`**. The names point into the same block:

| Address | Content |
|---------|---------|
| `0x10DD04` | Number of records: 4 |
| `0x10DD08` | Record 0: name `"xo shutdown"`, type 0 (count), value = number of XO shutdowns |
| `0x10DD14` | Record 1: name `"xo shutdown"`, type 1 (time), value = time in XO shutdown (32768 Hz ticks) |
| `0x10DD20` | Record 2: name `"vdd min"`, type 0 (count), value = number of VDD mins |
| `0x10DD2C` | Record 3: name `"vdd min"`, type 1 (time), value = time in VDD min (32768 Hz ticks) |
| `0x10DD38` | String `"xo shutdown"` |
| `0x10DD44` | String `"vdd min"` |

Each record is `{name pointer, type, value}`. The counts are incremented by `xo_shutdown_enter` / `vdd_min_enter`, and the times are added by the exit functions. This is the `0x34`-byte block at `0x10DD04` that [qcpep8930.sys](../drivers/qcpep8930.md#9e50a259--f1923a9a-xo-statistics-and-debug-control) copies (type and value of each record) and [qcsysdef8930.sys](../drivers/qcsysdef8930.md) turns into its XO shutdown / VDD min test.

## VDDCX corners and RBCPR

The VDDCX rail (PM8038 `S1`) has 3 voltage corners. `vddcx_corner_fuse_adjust` lowers each one by a fuse value read from the QFPROM:

| Corner | Default voltage | Fuse |
|-------:|----------------:|------|
| 1 | 1 050 000 µV | `0x700430` bits 3–7 |
| 2 | 1 162 500 µV | `0x70042C` bits 3–7 |
| 3 | 1 287 500 µV | `0x700428` bits 3–7 |

The fuse value is a 5-bit signed number of 12.5 mV steps. Only negative values are accepted: a positive one is a fatal error.

The Lumia 520 RPM also runs **RBCPR** (Rapid Bridge Core Power Reduction): a hardware block that measures the silicon speed and recommends a higher or lower VDDCX voltage. `rbcpr_init` reads the per-corner calibration, registers railway callbacks on `/vreg/vddcx` (before / after each corner change) and enables it. `rbcpr_process_recommendation` applies a recommendation within the corner limits, and logs it (event `0x32`). In the MSM8960 and APQ8064 images RBCPR is only a stub (`rbcpr_is_enabled`, `rbcpr_update`).

RBCPR keeps statistics in the message RAM at **`0x10DB00`** (`0x9C` bytes, the block that [qcpep8930.sys](../drivers/qcpep8930.md#physical-memory) maps):

| Address | Content |
|---------|---------|
| `0x10DB00` | Number of recommendations, number of corners (3), … |
| `0x10DB0C + 44 × corner` | Per corner: last recommendations and their time stamps, number of recommendations, at the floor, at the ceiling |
| `0x10DB80` | Current corner (`+0x10`), current voltage (`+0x14`), enabled (`+0x18`) |

## Log

`rpm_log_init` creates a ULog log, `"RPM External Log"`, in the message RAM:

| Address | Size | Content |
|---------|-----:|---------|
| `0x10B600` | 116 | Log header |
| `0x10B680` | 16 | Write core (write offset, …) |
| `0x10B6A0` | `0x2000` | Buffer |
| `0x10D800` | 8 | Read core |

`rpm_log_event_id4` appends 32-byte records: the MPM time tick, an event id, 4 arguments and the value of `0x62004`. Events seen: 2 (driver registered), `0x1D` (XO shutdown enter/exit), `0x1E` (VDD min), `0x21` (sleep aborted), `0x26` (RPM halt), `0x32` (RBCPR). Interrupt 18 sets `rpm_log_silent_mode` (`rpm_log_go_silent`), which stops the log.

## Watchdog and errors

- **Watchdog** (`dog_*`, registers at `0x62040`): started by `dog_init`, which writes 700 in the low 14 bits of `0x62074`. Its bark is interrupt 1 (`dog_bark_isr`). It is kicked by the idle loop and before each init function, and frozen around the halt and the sleep modes.
- **Errors**: `err_fatal_handler` is always called after `rpm_jettison_core` (`0x20854`), which saves all the ARM7 registers of every mode in the `rpm_coredump` block. `err_init` registers an empty handler for interrupt 17, the wake-up source of the RPM halt.

## Interrupts

The RPM has its own QGIC at `0x60000` (`HAL_qgic_*`, used through the `tramp_*` functions). Interrupts registered with `tramp_register_isr`, by their number in the firmware:

| Interrupt | Handler |
|----------:|---------|
| 1 | Watchdog bark |
| 11, 12, 13, 27 | Request from apps, modem, LPASS, RIVA (`RPMFW_ISR`) |
| 17 | Empty handler (`err_init`). Wake-up source of the halt |
| 18 | Log silent mode |
| per core | SPM shutdown / bring-up handshake of each master core (`RPMFW_SPM_InitMaster`) |
| MPM | vMPM (`vmpm_isr`) |

These are not the numbers of the QGIC. `tramp_qgic_init` reads the match, 8 bytes per interrupt, from a table at `0x3B8A8`:

| Firmware | QGIC | Trigger |
|---------:|-----:|---------|
| 1 | 16 | Edge |
| 11, 12, 13, 27 (requests) | 47, 49, 50, 82 | Edge |
| 17 | 57 | Edge |
| 18 | 59 | Edge |

The Krait sends its request with the bit 2 of `0x02011008` (`APCS_IPC`), and receives the acknowledgement as the interrupt 51 of its own GIC (shared interrupt 19). Both come from the device tree of Linux. With these connections in [QEMU](./qemu/README.md#what-is-emulated), the firmware answers to the regulator requests of U-Boot.

The interrupts *to* the masters are bits of `0x63040` (and `0x63044` for the RIVA). `RPMFW_SendMsgIntToMaster` writes the bit at both `+0` and `+0x20`. `RPMFW_SetWakeupIntToMaster` writes it at `+0` when its second argument is non-zero, at `+0x20` otherwise.

## Hardware registers

| Address | Use |
|---------|-----|
| `0x60000` | RPM QGIC (interrupt controller) |
| `0x62004` | Timer (`RPM_TMR0_CNT`), recorded in each log entry |
| `0x62040` | Second RPM timer (`RPM_TMR1_MTCH`), followed by the RPM watchdog (`RPM_WDOG_RESET` at `0x62060`) (also programmed with the sleep time before a halt) |
| `0x63004` | `RPM_PROC_BUS_CLK_OFF_CTL`. Halt: written 1 by `rpm_halt_enter` |
| `0x63008` | `RPM_TIMERS_CLK_OFF_CTL`. Control bits changed around the halt and by `dog_init` |
| `0x63040`, `0x63044` | `RPM_GPO_WDSET0`, `RPM_GPO_WDSET1`: interrupts to the masters (IPC). `0x63060` and `0x63064` are the matching clear registers (`RPM_GPO_WDCLR0`, `RPM_GPO_WDCLR1`) |
| `0x108000` | [Message RAM](#message-ram) |
| `0x700428`–`0x700430`, `0x7000C0` | QFPROM: VDDCX corner fuses (`QFPROM_RAW_SPARE_REG24_ROW0`, `QFPROM_RAW_SPARE_REG25_ROW0`), VDD min voltage selection (`QFPROM_RAW_PTE_ROW1_LSB`) |
| `0x802054` | TLMM hardware revision (`HW_REVISION_NUMBER`) |
| `0x900000`… | Clock controller (GCC): PLLs, fabric clock muxes (`HAL_clk_*`) |

## See also

- [Boot](./README.md) — the overall boot chain.
- [SBL1](./sbl1.md#hand-off-to-sbl2) — the ARM7 stub that jumps to the RPM firmware.
- [SBL2](./sbl2.md#boot-configuration) — loads the RPM image and gives the start signal.
- [SBL3](./sbl3.md#memory-regions) — dumps the RPM code RAM and message RAM.
- [qcpep8930.sys](../drivers/qcpep8930.md) — the Windows side of the RPM: message RAM requests, sleep and RBCPR statistics.
- [Physical Memory Mapping](../memory/README.md#internal-memories) — RPM code RAM and message RAM.
