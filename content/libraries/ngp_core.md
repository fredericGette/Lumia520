## ngp_core.dll

Engine of the Nokia/Microsoft GNSS service ("Next Generation Positioning" ?): it decodes the requests of the location clients, starts and stops the GPS of the modem, and prepares the assistance data.  
It's a C library without any thread, driver or network access of its own. It implements a **message bus**, and a set of [modules](#modules) that register handlers on this bus. Everything outside (modem, driver, files, sensors, network) is done by adapters of the host, which exchange messages with it.  
It's loaded by [ngp_svc.exe](../applications/ngp_svc.md#core), whose page describes the adapters. The requests come from [GnssAdapter.dll](./gnssadapter.md) through [Qcgnss.sys](../drivers/qcgnss.md).

Location on the phone: `C:\Windows\System32\ngp_core.dll`  

Version string `R14w19.0:3058.51000.4130.98`, build date `Jan 28 2015`. The names of the modules are the names of the source files (`ngp_core\<folder>\<file>.c`), which remain in the binary. The texts of the WPP traces don't, so the names of the messages are descriptions.

### Imports

| DLL | Functions |
|-----|-----------|
| api-ms-win-core-registry-l1-1-0 | `RegCreateKeyExW`, `RegQueryValueExW`, `RegSetValueExW`, `RegCloseKey` |
| api-ms-win-core-sysinfo-l1-2-2 | `GetSystemTimeAsFileTime`, `GetTickCount64` |
| api-ms-win-eventing-classicprovider-l1-1-0 | `RegisterTraceGuidsW`, `UnregisterTraceGuids`, `GetTraceLoggerHandle`, `GetTraceEnableLevel`, `GetTraceEnableFlags`, `TraceMessage` |
| MSVCR120 | Mathematics (`sin`, `cos`, `atan2`, `pow`, `ldexp`…), `rand`, `srand`, `sprintf_s`, `strncpy_s` |

The rest (`EncodePointer`, `QueryPerformanceCounter`, `RaiseException`, `_initterm`…) is the C runtime and the `/GS` cookie. The memory, the locks and the clock are supplied by the host, see [ngp_api_init](#ngp_api_init-0x100047b0).

### Dependencies

The library doesn't open any file itself. It asks its host to read and write them, with messages 0xC000 (see [Files](#files)).

### Exports

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 1 | `ngp_api_clear` | 0x10004F4C | `int satellite`. Marks the predicted orbit of a satellite as invalid. Returns 0 |
| 2 | `ngp_api_create` | 0x10004AB4 | `WORD type`, `size`, `DWORD origin`. Allocates a message filled with 0 and writes its [header](#message-header) |
| 3 | `ngp_api_decode` | 0x10004EF4 | `int satellite`, `?`, `int size` (must be 32), `void *data`. Stores the correction data of a predicted orbit. Returns 0 |
| 4 | `ngp_api_free` | 0x100048C0 | - |
| 5 | `ngp_api_get_ephemeris` | 0x10004EAC | `int satellite`, `DWORD time` (rounded down to 16 s), `void *ephemeris`, … Returns 0, or 1 when there's no valid orbit |
| 6 | `ngp_api_get_ephemeris_glo` | 0x10004ED0 | Same code as ordinal 5 |
| 7 | `ngp_api_get_file` | 0x10004F40 | Not implemented, returns 0 |
| 8 | `ngp_api_handler_add` | 0x10004B04 | `WORD type`, `char priority`, `callback`, `void *context` |
| 9 | `ngp_api_handler_clean` | 0x10004D10 | `callback`, `void *context`. Removes the callback from all the message types |
| 10 | `ngp_api_handler_pop` | 0x10004BE8 | `WORD type`, `callback`, `void *context`. Removes one handler |
| 11 | `ngp_api_init` | 0x100047B0 | `void **hostCallbacks` |
| 12 | `ngp_api_send` | 0x10004980 | `void *message`. The library frees the message |
| 13 | `ngp_api_set_data_glo` | 0x10004EA0 | Not implemented, returns 1 |
| 14 | `ngp_api_set_data_gps` | 0x10004E80 | Not implemented, returns 1 |
| 15 | `ngp_api_set_ephemeris` | 0x10004E28 | `DWORD result[3]`, `void *ephemeris`. Computes a predicted orbit from an ephemeris. Returns 0 if successful, otherwise 1. `result`: start of the validity, duration (240 h by default) and age in seconds |
| 16 | `ngp_api_set_ephemeris_glo` | 0x10004E48 | Always fails (returns 1): the prediction only exists for GPS |

### Startup

`DllMain` (0x1003CAF4) only calls `DisableThreadLibraryCalls`.

#### ngp_api_init (0x100047B0)

1. Registers the WPP provider.
2. Keeps the table of callbacks of the host (`dword_100432B0`), and creates the locks 0 (bus) and 1 (orbits).
3. Allocates the [global object](#global-object) and the [timers](#timers), and adds the handlers of the messages 0x3008 and 0x0001.

The modules only start when the host posts the message 0x0001 with the current time (`sub_10009E38`). Until then the other messages have no handler.

Table of the host:

| Offset | Function |
|--------|----------|
| 0x00 | Free (`memory`) |
| 0x04 | Allocate (`size`, `source file`, `line`) |
| 0x08 | Trace a message: called for each message, before its handlers |
| 0x0C | Text log. Only returned by `sub_10004F7C`, which isn't used |
| 0x10 | Tick count in ms |
| 0x14 | Create the lock `n` |
| 0x18 | Enter the lock `n` |
| 0x1C | Leave the lock `n` |

### Message bus

#### Message header

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 2 | Type |
| 0x02 | 2 | Size, header included |
| 0x04 | 4 | Tick count at the creation of the message |
| 0x08 | 4 | Origin: third parameter of `ngp_api_create`. 1 = message of the library, 0 = message that also advances the clock and the timers of the library |
| 0x0C | | Content |

The content is often a count of elements followed by the elements (WORD type, WORD size with these 4 bytes included, data).

#### Handlers

A handler has 20 bytes: type (+0x00), priority (+0x02), callback (+0x04), context (+0x08), previous (+0x0C) and next (+0x10). The handlers are in 32 lists (`dword_10043230`). The index is made of the bits 0, 1, 8, 9 and 14 of the type. The handlers of a type are called in the order of their priority, the lowest first. A callback receives the global object, the message and its context.

#### ngp_api_send (0x10004980)

1. Enters the lock 0. If the library isn't initialised, the message is freed.
2. If the origin of the message is 0, its tick count becomes the current time, and the expired timers are called.
3. If a message is already being processed, the new one is added at the end of the queue and the function returns. So a message sent by a handler is processed after the current one.
4. Otherwise it processes the queue until it's empty: trace callback, handlers, free.
5. When the queue is empty, it posts one message 0x3000 if the delay of the next timer has changed.

All the handlers run in the thread that posts the message, with the lock held.

#### Timers

`ngp_timer.c` keeps 32 timers (delay, tolerance, callback). A callback has only one timer: setting it again (`sub_10012CE0`) replaces the delay. The minimum is 10 ms. The host waits for the delay of the message 0x3000 (+0x0C delay, −1 = none, +0x10 tolerance) and answers with 0x3008.

#### Global object

`dword_10043224`, 368 bytes. Main fields:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 2 | Operation mode (4 by default) |
| 0x02 | 1 | Type of the running session, 5 = none |
| 0x08 | 4 | Distance session |
| 0x0C | 4 | List of the [sessions](#sessions) |
| 0x10 | 1 | Number of sessions |
| 0x11 | 1 | Location service enabled |
| 0x12 | 1 | Network-initiated requests allowed |
| 0x1A | 1 | 1 = the modules are started |
| 0x20 | 4 | Current time (tick count) |
| 0x38 | 1 | Power source: 2 = external |
| 0x39 | 3 | Battery |
| 0x3E | 2 | Activity of the user (mask) |
| 0x48, 0x4A | 2, 2 | Call state, emergency call ? |
| 0x4C | 2 | Monitor: 1 = on, 2 = off |
| 0x50 | 2 | State: 1 = waits for the driver, 0 = ready, 2 = session running, 3 = no more session, 8 = stopped |
| 0x5C | 2 | State of the GPS of the modem: 1 = on, 2 = off |
| 0x62 | 2 | State requested, 0xFFFF = none |
| 0xD4 … 0xE4 | | Version of the driver |
| 0x104 … 0x118 | | Version of the modem |
| 0x138 … 0x16C | 4 each | Objects of the [modules](#modules) |

### Modules

| Source | Object | Constructor | Role |
|--------|--------|-------------|------|
| `astnc\ngp_astnc.c`, `ngp_astnc_slp.c` | 0x138 | `sub_10005440` | [Assistance data](#assistance-data) |
| `aiding\ngp_aiding.c`, `ngp_aiding_cwp.c` | 0x13C | `sub_10001CE4` | [Approximate position](#approximate-position), state of the phone |
| `gnss\ngp_gnss.c`, `ngp_gnss_gps.c` | 0x140 | `sub_10026B54` | List of the satellites and their ephemerides |
| `common\ngp_time.c` | 0x144 | `sub_10012034` | GPS time and its uncertainty, leap seconds |
| `common\ngp_timer.c` | 0x148 | `ngp_api_init` | [Timers](#timers) |
| `orbits\ngp_orbits_keplerian.c`, `ngp_orbits_control.c` | 0x14C | `sub_1002D3C8` | [Orbit prediction](#orbit-prediction) |
| `control\ngp_insomnia.c` | 0x150 | `sub_1001B4E4` | [Background refresh](#background-refresh) |
| `common\ngp_location.c` | 0x154 | `sub_1000AE44` | Last position |
| `common\ngp_nvd.c` | 0x158 | `sub_1000FDE8` | Saves and restores the state |
| `sensor\ngp_sensor.c` | 0x15C | `sub_1003B67C` | [Sensors](#sensors) |
| `engine\ngp_highrate.c` | 0x160 | `sub_100261D8` | [Fast positions](#fast-positions) |
| `control\ngp_geofence.c` | 0x164 | `sub_1001A170` | [Geofences](#geofences) |
| `context\ngp_context.c`, `ngp_history.c`, `ngp_semantic.c` | 0x168 | `sub_100135C4` | [Places and tracks](#places-and-tracks) |
| `context\ngp_tracks.c` | 0x16C | `sub_10016AD4` | Same |
| `control\ngp_control.c`, `ngp_distance.c` | - | `sub_10018308` | [Sessions](#sessions) |
| `engine\ngp_engine.c`, `ngp_engine_data_gnss.c`, `ngp_engine_data_glonass.c` | - | `sub_1001C660` | [GPS of the modem](#gps-of-the-modem) |
| `engine\ngp_engine_ioctl.c` | - | `sub_100224A4` | [Client requests](#client-requests) |

`common\ngp_igrf.c` (model of the magnetic field), `ngp_nmea.c` (NMEA sentences GGA, GLL, GSA, GSV, RMC, VTG), `ngp_ntf.c` (list of elements of a position) and `ngp_math.c` (matrices) are helpers.

### Messages

Internal events, 12 bytes, header only:

| Type | Meaning |
|------|---------|
| 0x0002 | First session started |
| 0x0003 | No more session (sent 10 s after the end of the last one) |
| 0x0004 | New position |
| 0x0005 | The position can be given to the clients |
| 0x0100, 0x0200, 0x0300 | The battery, the power source, the monitor changed |
| 0x0B00 | Refresh the assistance data |
| 0x0C00 | Approximate position known |
| 0x0D00 | Session started in a mode that uses the assistance data (bits 1 and 2 of the operation mode) |

Exchanged with the adapters of the host ("In" = received by the library):

| Type | Direction | Comment |
|------|-----------|---------|
| 0x0001 | In | Start, +0x0C = time |
| 0x0F00 | In | Stop: every module saves its data |
| 0x0E00 | Out | Stop of the service: the driver never answered |
| 0x1100 | Out | Asks for the cells |
| 0x1101, 0x1102 | In | Serving network, cells |
| 0x1200 / 0x1202 | In / Out | [Fast positions](#fast-positions) |
| 0x1300 … 0x130E | Both | [Sessions and settings](#sessions) |
| 0x1500 | In | Elements 0x1500, 0x1501: calibration data of the sensors ? |
| 0x1800 / 0x1801 | In / Out | Injects time (0xD8), position (0xF8), ephemerides (0x108, 0x118) or a part of a file (0x1D0) |
| 0x1900 … 0x1905 | Both | [Geofences](#geofences) |
| 0x1A00 … 0x1A08, 0x1A0B … 0x1A0E | Both | [Places and tracks](#places-and-tracks) |
| 0x1A09 / 0x1A0A | In / Out | Asks for one altitude of the barometer (timeout 2 s) |
| 0x2000 / 0x2003 | Out / In | [Assistance data](#assistance-data) asked, received |
| 0x3000 / 0x3008 | Out / In | [Timers](#timers) |
| 0x4000, 0x4014, 0x4015 | Out | Driver: version, answer, event |
| 0x4004, 0x4008, 0x4010 … 0x4013 | In | Driver: lost, version, clients, request. 0x4010 to 0x4012 are received but have no effect |
| 0x5000 … 0x504A | Both | [GPS of the modem](#gps-of-the-modem) |
| 0x6000 / 0x6008 | Out / In | Network positioning. The library also posts 0x6008 itself, with a position of its [cell database](#approximate-position) |
| 0x8000 / 0x8008 | Out / In | State of the phone, mask 0x1C1C |
| 0x9000 / 0x9004 | Out / In | Ephemerides, see [Orbit prediction](#orbit-prediction) |
| 0xA000 / 0xA004 | In / Out | Reads the [configuration](#configuration) |
| 0xA008 | In | Changes the configuration |
| 0xC000 / 0xC004 | Out / In | [Files](#files) |
| 0xE000 / 0xE004, 0xE008 | Out / In | SLP gateway ([ngp_slp.dll](./ngp_slp.md)), used to download [assistance data](#assistance-data) |
| 0xF000 / 0xF00A, 0xF00E, 0xF010 | Out / In | [Sensors](#sensors): start and stop / motion, pressure, activity |
| 0xF00F | Out | Altitude of the barometer, for the modem |

### Client requests

The handler of the message 0x4013 is `sub_10024628`. The message is described with [Qcgnss.sys](../drivers/qcgnss.md#messages-exchanged-with-the-engine). The answer is a message 0x4014 with an NTSTATUS at +0x14. The events are messages 0x4015 with 2736 bytes of data (`GNSS_EVENT`).

| IOCTL | Handler | Action |
|-------|---------|--------|
| [0x220004](../drivers/qcgnss.md#ioctl-0x220004--ioctl_gnss_send_platform_capability) | `sub_10022644` | Only checks the size (532) and traces the content |
| [0x22000C](../drivers/qcgnss.md#ioctl-0x22000c--ioctl_gnss_send_drivercommand) | `sub_1002271C` | See [Driver commands](#driver-commands) |
| [0x220040](../drivers/qcgnss.md#ioctl-0x220040--ioctl_gnss_start_fixsession) | `sub_10022CEC` | Message 0x1300. The answer is sent when 0x1301 comes |
| [0x220044](../drivers/qcgnss.md#ioctl-0x220044--ioctl_gnss_modify_fixsession) | - | Not implemented: returns success without changing the session |
| [0x220048](../drivers/qcgnss.md#ioctl-0x220048--ioctl_gnss_stop_fixsession) | `sub_10022FA8` | Message 0x1302, answer with 0x1303 |
| [0x220080](../drivers/qcgnss.md#ioctl-0x220080--ioctl_gnss_inject_agnss) | `sub_100235C4` | Puts the fragments together, then: time → 0x2003 element 0x2006; position → 0x2003 element 0x2007; blob → sent to the modem in parts of 1024 bytes (0x5000, element 0x1D0) |
| [0x220104](../drivers/qcgnss.md#ioctl-0x220104--ioctl_gnss_set_supl_hslp) | `sub_100237A4` | Message 0x5022 with the two addresses, answer with 0x5023 |
| [0x220108](../drivers/qcgnss.md#ioctl-0x220108--ioctl_gnss_config_supl_cert) | `sub_10023968` | Message 0x5020, answer with 0x5021. `STATUS_BUFFER_OVERFLOW` if the certificate is bigger than the message |
| [0x22010C](../drivers/qcgnss.md#ioctl-0x22010c--ioctl_gnss_respond_ni) | `sub_10023DC0` | Message 0x5029. The request id isn't checked |
| [0x220120](../drivers/qcgnss.md#ioctl-0x220120--ioctl_gnss_set_v2upl_config) | `sub_10023BF4` | Message 0x5032, answer with 0x5033 |
| [0x220140](../drivers/qcgnss.md#ioctl-0x220140--ioctl_gnss_create_geofence) | `sub_100253F0` | Message 0x1900, answer with 0x1901 |
| [0x220144](../drivers/qcgnss.md#ioctl-0x220144--ioctl_gnss_delete_geofence) | `sub_10025584` | Message 0x1902, answer with 0x1903 |
| [0x22080C](../drivers/qcgnss.md#ioctl-0x22080c--get-the-version) | `sub_10024454` | See [Versions](#versions) |
| Others | - | `STATUS_NOT_IMPLEMENTED` (0xC0000002) |

When the modem refuses a SUPL setting, the status is 0xC00000E5 (`STATUS_INTERNAL_ERROR`). The other failures are 0xC0000001 (`STATUS_UNSUCCESSFUL`).

Events sent to the listeners:

| IOCTL | Event | Sent by |
|-------|-------|---------|
| 0x22004C | 1, fix | `sub_10025010`, from the message 0x1304. Horizontal accuracy = 0.76 × (sum of the two axes of the ellipse), the axes being doubled first when they're given at one sigma |
| 0x2200C0 | 2, assistance data request | `sub_100257F4`. Always asks for a blob, format 2 (XTRA2 ?), after a download that didn't contain ephemerides |
| 0x220100 | 12, network-initiated request | `sub_10024114`, from the message 0x5028 |
| 0x220148 | 14, geofence alert | `sub_10025B7C`, from the message 0x1904 |
| 0x22014C | 15, state of the geofence tracking | `sub_10025DC0`, from the message 0x1905 |

The listener of `0x2200C4` never gets an answer: nothing in the library sends this code.

#### Driver commands

`sub_1002271C`, command type at +0x08 of the request. Its size must be at least 535 bytes, otherwise `STATUS_BUFFER_OVERFLOW`.

| Command | Action |
|---------|--------|
| 1 `SetLocationServiceEnabled` | Message 0x130C |
| 2 `SetLocationNIRequestAllowed` | Message 0x130D |
| 4 `ForceOperationMode` | Message 0x130A: 1 MSA, 2 MSB, 4 MSS. Any other value → 0, which becomes 4 |
| 9 `ResetEngine` | Message 0x1306, mask 0x20807. The answer waits for the modem (0x5044 → 0x1307) |
| 10 `ClearAgnssData` | Message 0x1306: time → mask 1, position → 2, blob → 0x20004. Same answer |
| 12 `SetSuplVersion` | Message 0x5024 (major, minor) |
| 15 `SetNiTimeoutInterval` | Message 0x5030, in ms |
| 16 `ResetGeofencesTracking` | Message 0x1902, all the geofences of the driver |
| Others, among them 6 `SetEngineWarm`, 7 `SetEngineCold`, 8 `SetEngineHot` and 14 `SetUplServerAccessInterval` | Nothing, but returns success |

Mask of the message 0x1306 (`sub_1001996C`): 0x1 time, 0x2 position, 0x4 ephemerides, 0x8 data at +0x18 of each satellite (almanac ?), 0x800 cell database and network positioning, 0x20000 files of the ephemerides. The mask is also sent to the modem (0x5008).

#### Network-initiated requests

`sub_10024114` handles one request at a time: a new one is ignored while the user hasn't answered, except the notification type 5. The type 2 (notification without question ?) is accepted at once. The others get the answer 3 (timeout) at the end of the delay given by the modem.  
When the registry value `SuplEmergency` isn't 0, a request with the byte +0x13 = 1 (emergency ?) is refused (answer 2) if there's no emergency call, and the other requests are refused during an emergency call.

#### Versions

Answer to `0x22080C`, 448 bytes. Offsets in the output buffer:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Size = 448 |
| 0x04 | 4 | 2 |
| 0x08 | 4 | 1 |
| 0x0C | 4 | Modem: number (WORD at 0x10A of the global object, 1 when its version is known) |
| 0x10, 0x14 | 4, 4 | Version of the core: 2, 4 |
| 0x18 | 12 | Core: build date, `Jan 28 2015` |
| 0x24 | 32 | Core: version, `R14w19.0:3058.51000.4130.98` |
| 0x44, 0x48 | 4, 4 | Version of the driver |
| 0x4C | 12 | Driver: build date |
| 0x58 | 32 | Driver: version |
| 0x78, 0x7C | 4, 4 | Version of the modem |
| 0x80 | 4 | −1 |
| 0x84 | 12 | Modem: build date |
| 0x90 | 32 | Modem: version |
| 0xB0 | 4 | Number of times a first session was started |
| 0xB4, 0xB8 | 4, 4 | [Background refresh](#background-refresh): number of sessions, total duration ? |
| 0xBC | 4 | −1 |

At startup (`sub_1002484C`), the version is sent to the driver (0x4000) every 20 s until it answers (0x4008). After 150 tries, the library posts 0x0E00.

### Sessions

`ngp_control.c`. A session is identified by a client and a session id. Message 0x1300 (start, 36 bytes), built from the [`GNSS_FIXSESSION_PARAM`](./gnssadapter.md#gnss_fixsession_param):

| Offset | Size | Comment |
|--------|------|---------|
| 0x0C | 4 | Client (file object of the driver) |
| 0x10 | 4 | Session id |
| 0x14 | 1 | Type: 1 single shot, 2 distance, 3 periodic, 4 = gives the current position at once, without starting the GPS |
| 0x15 | 1 | Origin: 1 driver, 5 background refresh |
| 0x16 | 2 | 1 if the DWORD at +0x34 of the request is 0. Meaning ? |
| 0x18 | 2 | Interval in units of 0.1 s. 10 for a single shot, −1 (= 1 s) for a distance |
| 0x1C | 4 | Distance |
| 0x20 | 2 | Response time (3000 if 0) |
| 0x22 | 2 | 10 × the DWORD at +0x10 of the request, 300 at least (accuracy ?) |

1. `sub_10019130` refuses the session if the location service is disabled. This is the case until the first command `SetLocationServiceEnabled`.
2. The first session gives its interval to the engine, starts the GPS (0x5003), then posts 0x0002 and 0x0D00.
3. For each new position (0x0004), 0x0005 is posted. `sub_1000F9F8` then sends a message 0x1304 to every session whose interval has elapsed (with a margin of 200 ms).
4. The end of the last session (0x1302) stops the GPS 10 s later.

The GPS is stopped between two positions when the interval is longer than the WORD at 0x56 of the global object (30 s), and started again at 90 % of the interval. It's also stopped when the user hasn't moved for 3 minutes, according to the activity detection, if the position is better than 100 m, or older than 240 s. It starts again when the user moves (`sub_10018AAC`).

**Distance sessions** create an internal geofence around the position (0x1900, origin 7) and should send a position when the user leaves it. The function that does it (`sub_10019FC0`) isn't registered as a handler of the message 0x1904, so this type of session never gives a position. The driver declares `SupportDistanceTracking` = 0, and only one distance session can exist.

Settings: 0x130A (operation mode, answer 0x130B), 0x130C (location service, answer 0x1308), 0x130D (network-initiated requests, answer 0x130E). They're written in the [registry](#registry) and sent to the modem: 0x5009 for the mode, and 0x5007 for the lock of the engine:

| Location service | Network-initiated requests | Value of 0x5007 |
|------------------|----------------------------|-----------------|
| on | on | 0 |
| off | on | 1 |
| on | off | 2 |
| off | off | 0xFFFF |

### GPS of the modem

`ngp_engine.c`. The messages are translated to QMI by the [modem adapter](../applications/ngp_svc.md#modem-gps).

- 1 s after the start, asks for the version of the modem (0x5000, element 0x1A0).
- Start and stop (`sub_1001C788`): message 0x5003. The state changes with the answer 0x5006, or after 2 s without answer. A command that comes in the meantime is tried again every 500 ms.
- Assistance data (`sub_1001FCFC`), sent at each start, after a download, and when the modem asks for it (element 0x1E0, once every 5 s at most): time (0xE8), ionospheric model (0x128), UTC model (0x148), position (0xF8, uncertainty of 10 km at least), GPS (0x108) and GLONASS (0x118) ephemerides that the modem doesn't have yet.
- Positions (0x5002, `sub_1001FA68`): elements 0x198 (position), 0x158 (satellites), 0x178 (speed), 0x188 (dilutions of precision), 0xD8 (time), 0xF8, 0x108 and 0x118.
- Positions of the inertial navigation (0x5040, `sub_1001E640`): only used if both axes are at most 50 m. They replace the position of the GPS.
- Data of the satellites (0x5042): the ephemerides are decoded from the navigation messages of GPS (`sub_10021508`) and GLONASS (`sub_1002093C`).

### Assistance data

`ngp_astnc.c`. `sub_100055BC` makes a mask of the missing data, when a session starts (0x0D00) or for the background refresh (0x0B00):

| Bit | Missing data |
|-----|--------------|
| 0x0001 | Time, if its uncertainty is over 5 s |
| 0x0002 | Position |
| 0x0004 | Ephemerides |
| 0x1000 | Predicted orbits ? |
| Others | Ionosphere, UTC, almanac… ? |

If something is missing, `sub_10006D08` asks for it in two ways at the same time:  
- A message 0x2000 with the mask at +0x0E. The answer is a message 0x2003 (`sub_10006AF8`): elements 0x2006 (time), 0x2007 (position), 0x2009 (orbits), 0x108 and 0x118 (ephemerides).
- A download from the server of Nokia with the SLP gateway [ngp_slp.dll](./ngp_slp.md) (`sub_1000750C`): message 0xE000, element 0xE030 with the strings `download`, `gnss`, `1.000`, `binary`, `application/octet-stream` and the maximum size 0x2000. The request (`sub_1000826C`) and the answer (`sub_10009C9C`) are in a binary, big-endian format: a header of 16 bytes for the answer, then blocks with a WORD type and a DWORD size. Blocks 0x2000, 0x2010 and 0x2020 contain data of the satellites, and 0x6001 a position.

The next request is only allowed after a delay: 900 s after a session, 14400 s (4 hours) after a background refresh. These are the values `astncTimer` and `astncTimerBg` of the service.

### Approximate position

`ngp_aiding.c` gets a first position, which helps the GPS to start, from the network:

1. 2.5 s after the start, then when the cell changes or after 90 s, it asks for the cells (0x1100).
2. When a session starts, it asks for a position (0x6000, operation 3).
3. The position (0x6008, `sub_100026A0`) replaces the current one if there's none, or if the new one is clearly better. It's ignored while a position of the inertial navigation is in use. Then 0x0C00 is posted.

`ngp_aiding_cwp.c` learns the position of the cells from the GPS: when the position is known to better than 20 km, the serving cell is added to a database, or its record is corrected. The next time, the library posts itself a message 0x6008 with the position of this cell. Records older than 7 days aren't used that way.  
For an unknown cell, the position is the centre of the country, from a table of 235 mobile country codes (`word_1003E240`: code, latitude and longitude in 0.1°, radius in km).  
A cell is found in one of 16 files, selected by a CRC of its identity (4 bits), with 1000 cells per file at most. Record of the files, 52 bytes:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 2 | 3 at the creation |
| 0x02 | 2 | Technology (1 = GSM) |
| 0x04 | 12 | Identity of the cell: cell id, network and area codes, big-endian |
| 0x10, 0x14 | 4, 4 | Latitude (180° / 2^31), longitude (360° / 2^32) |
| 0x18, 0x1A | 2, 2 | Altitude, uncertainty of the altitude, in units of 0.5 m |
| 0x1C, 0x20, 0x24 | 4 each | Covariance matrix of the position (m²): two variances (6400 at least) and covariance |
| 0x28 | 4 | −1048576, meaning ? |
| 0x30 | 4 | Time: days << 17 \| seconds of the day |

The files are written in clear, with a CRC of 16 bits at the end of the file.

### Orbit prediction

`ngp_orbits_*.c` computes the orbits of the GPS satellites several days in advance, from one ephemeris (`ngp_api_set_ephemeris`: numerical integration over 37 points, 5 minutes apart, then adjustment). `ngp_api_get_ephemeris` makes an ephemeris for a given time from this orbit. The files and the threads are handled by the [ephemeris adapter](../applications/ngp_svc.md#messages) of the service, with the message 0x9000 (WORD at +0x0C):

| Operation | Function | Comment |
|-----------|----------|---------|
| 0 | `sub_1002CA1C` | Gives the new GPS ephemerides (elements 0x108). This is the message that the service can send to its [HTTP server](../applications/ngp_svc.md#http-assistance-data) |
| 1 | `sub_1002D074` | Asks for the ephemerides of the satellites that have none (elements 0x9010: satellite, time) |
| 2 | `sub_1002C820` | Gives downloaded data (elements 0x9011) |
| 3 | `sub_1002C7BC` | Deletes the data |
| 4 | `sub_1002BE88` | Stop |

The answer is a message 0x9004 (`sub_1002C704`) with elements 0x108, 0x118 and 0x9010.  
The operations 0 and 2 are only done with external power, or when the battery is at 20 % at least (`sub_1002BF80`).

### Background refresh

`ngp_insomnia.c` turns the GPS on without any client, to keep the ephemerides and the position recent. `sub_1001BBC8` runs after a session, 1 s after a change of the power source or of the monitor, and when an approximate position is found. It needs:  
- the location service enabled, and no refresh in progress
- 15 minutes since the last check (skipped when external power is connected before the first refresh)
- 2 hours since the start, for the first refresh. Then only the failures add a delay: 10 minutes, 30 minutes, 70 minutes… up to 5 hours

It posts 0x0B00 (assistance data), then starts a session if one of these is true (`sub_1001B89C`):  
- the uncertainty of the time is over 10 s, or there's no recent position (result 3)
- less than 6 satellites have an ephemeris, or the ephemerides are too old (result 2). The start is delayed by up to 24 s, to be aligned with the frames of the navigation message

The session has the client 131274 and the origin 5, and ends after 30 s without new position (2 minutes in all at most to get the ephemerides, 1 minute for a position, 16 s if a counter of satellites ? is below 4).

### Geofences

`ngp_geofence.c`. The geofences are handled by the modem, the library only keeps their list (196 at most, radius 10 m at least).

| Message | Comment |
|---------|---------|
| 0x1900 | Creates a geofence: +0x0C origin (1 driver, 7 distance session), +0x0D type (0), +0x0E 3 = enter and exit ?, +0x12 alerts, +0x13 initial state, +0x14 latitude, +0x18 longitude (180° / 2^31), +0x1C radius (cm) → 0x5045 |
| 0x1901 | Answer, after 0x5046: +0x0C origin, +0x0D status, +0x10 id |
| 0x1902 | Deletes: +0x0D 1 = one geofence (id at +0x10), 2 = all those of the origin → 0x5047 |
| 0x1903 | Answer, after 0x5048 |
| 0x1904 | Alert (from 0x5049), with the position. Only sent if the state of the geofence has changed |
| 0x1905 | State of the tracking (from 0x504A): 0 = working |

Record of a geofence (40 bytes): id (+0x00), id of the modem (+0x04), origin (+0x08), type (+0x09), alerts (+0x0A), created again (+0x0E), state (+0x10), latitude, longitude, radius (+0x14, +0x18, +0x1C), next and previous (+0x20, +0x24).  
When all the geofences of the modem have been deleted, those of the other origins are created again.

### Fast positions

`ngp_highrate.c` gives positions at a higher rate than the GPS, by extrapolation. A client sends 0x1200 with the operation at +0x0E (2 start, 3 stop) and the interval at +0x12 in units of 0.1 s (0 = 100 ms). While a session is running, a message 0x1202 is sent at each interval, with the elements time, speed and position. The clients are counted, but share the last interval requested. No client is known: the message can only come from the [RPC interface](../applications/ngp_svc.md#rpc) of the service.

### Sensors

`ngp_sensor.c` starts the [sensors of the service](../applications/ngp_svc.md#sensors) with a session, and stops them 60 s after its end. It first sends their rates (0xF000, elements 0xF028) and the calibration of the motion sensors (0xF038).  
The mask of the sensors depends on the values `sensors`, `barometricAltimeter` and `sensorEnhancedGNSS` of the service:

| Setting = 1 | Mask |
|-------------|------|
| `sensors` | Required for the others. 1 by default |
| `barometricAltimeter` | 0x0400 (1 by default, but the mask is only changed when the setting is received) |
| `sensorEnhancedGNSS` | 0x0001, 0x0010, 0x0020, 0x0200 |

The pressure (0xF00E) is smoothed and calibrated with the altitude of the GPS (`sub_1003AD0C`). Once calibrated, the altitude is sent to the modem (0xF00F).

### Places and tracks

`ngp_context.c` and `ngp_tracks.c` can record where the user stays and goes. Both are **disabled by default**. They're enabled by the elements 0xA029 (places) and 0xA02A (tracks) of the message 0xA008, which [ngp_svc.exe](../applications/ngp_svc.md) doesn't send. So they can only be enabled by a client of its RPC interface, and none is known.

- **Places** (`sub_100151D4`): for each position better than 700 m, when the speed is at most 1.2 m/s, the library looks for a known place at less than 500 m, or creates one. A place (108 bytes) contains the position, the first and last times, the total time spent, and the time spent by activity (still, walking…), with the monitor on, in a call, with a headset and on external power.
- **Type of a place** (`ngp_semantic.c`): the times are divided by the age of the place, and compared to three statistical models. The result is a category: 1 or 2 for a single place each (home and work ?), 4 for the others. The category 0 is given to the places where the user spends less than 10 minutes per day. These aren't saved.
- **Tracks** (`sub_10017930`): one point every 5 minutes, if the user has moved by 500 m.

| Messages | Places | Tracks |
|----------|--------|--------|
| Read: request / answer | 0x1A00 / 0x1A01 | 0x1A05 / 0x1A06 |
| Delete | 0x1A02 / 0x1A03 | 0x1A07 / 0x1A08 |
| Import | 0x1A0B / 0x1A0C | 0x1A0D / 0x1A0E |
| Event: arrival or departure ? | 0x1A04 | - |

The read operation is at +0x0D: 1 last, 2 between two `FILETIME` (+0x10, +0x18), and for the places 3 all, 4 statistics.

### Configuration

Elements of the message 0xA008 (count at +0x0C, elements at +0x10). The message 0xA000 reads them again: count at +0x0C, then a list of WORD types.

| Element | Content |
|---------|---------|
| 0xA008 | Assistance data: 4 bytes of options (+0x04 … +0x07), interval after a session (+0x08) and after a background refresh (+0x0C), in ms |
| 0xA028 | Sensors: count at +0x07, then pairs of WORD (id, value): 0 `sensors`, 1 `barometricAltimeter`, 2 `sensorEnhancedGNSS` |
| 0xA029 | Bit 0 of +0x04: enables the [places](#places-and-tracks) |
| 0xA02A | Bit 0 of +0x04: enables the tracks |
| 0xA02B | Read only, +0x04 = location service enabled |

### Files

Message 0xC000: id at +0x0C, operation at +0x0E (5 read, 6 write: bit 0 = read, bit 1 = write, bit 2 = ?). The paths are chosen by the [service](../applications/ngp_svc.md#files). Each file ends with, or contains, a CRC of 16 bits.

| Id | Content | Read | Written |
|----|---------|------|---------|
| 1 | State of the engine (`ngp_nvd.c`): time, last position, data of the satellites, calibration of the barometer, ephemerides, predicted orbits. The header has a version (8) and two CRC | 250 ms after the start | At the stop. Its header is erased after the reading, so a state is only used once |
| 5 | [Places](#places-and-tracks) | 520 ms | At the stop, and after a deletion |
| 6 | History of the visits | 530 ms | Same |
| 7 | Tracks | 525 ms | Same |
| 10 | `ngp-configuration.ngp` | 620 ms, then once a day at most | - |
| 0x101 … 0x110 | [Cells](#approximate-position), 52000 bytes at most | When a cell needs it | When another file is needed, and at the stop |

The file 10 (`sub_1002CD68`) contains a version (1 byte, must be greater than the one already read), then messages from +0x08, and a CRC. The messages are **posted on the bus** without checking their types. So a file `c:\data\shareddata\oem\public\ngp\ngp-configuration.ngp` can send any message to the service.

> [!NOTE]
> The CRC only protects from corruption. Whoever can write in this folder controls the engine (its settings, the places and tracks, the injected positions…). The access rights of the folder aren't known.

### Registry

`HKLM\Software\OEM\Nokia\GPS`:

| Value | Type | Access | Comment |
|-------|------|--------|---------|
| `Crash` | REG_DWORD | read, write | 1 while the engine is running, 0 after a normal stop. If it's 1 at the start, the settings below are restored |
| `LocationService` | REG_DWORD | read, write | Last value of the command `SetLocationServiceEnabled` |
| `NetworkService` | REG_DWORD | write | Last value of `SetLocationNIRequestAllowed` |
| `OperationMode` | REG_DWORD | read, write | Last value of `ForceOperationMode`. Written with a size of 2 bytes |
| `SuplEmergency` | REG_DWORD | read | See [Network-initiated requests](#network-initiated-requests) |

> [!NOTE]
> `sub_100181D0`, which restores the settings after a crash, reads `LocationService` twice and never `NetworkService`. So the network-initiated requests take the state of the location service.

### GUIDs

WPP control GUID (the same as `ngp_svc.exe`):  
`{953F43B6-7324-4084-9153-AD43BD21BA0B}`
