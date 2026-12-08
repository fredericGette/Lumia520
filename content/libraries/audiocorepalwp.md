## AudiocorePalWp.dll

The Windows Phone "platform abstraction layer" of the core audio (audiocore PAL): the phone-specific functions that the common Windows audio and media code calls for the audio categories, the camera sounds and the audio effects settings.  
`AudiocorePalWp.dll` (62 960 bytes, 197 functions, mostly CRT and STL, PDB name `audiocorepalwp.pdb`) exports 12 flat functions:
- six of them are [constant answers](#constant-exports) that tell the caller how the audio of the phone differs from the desktop;
- the [category endpoint](#category-endpoint-exports) functions give the default device of a phone audio category (`AudioRtgClient.dll`) and signal its changes (`AUD` [WNF states](#wnf-states));
- `CreateCameraSoundPlaybackWrapper` creates the [camera sound player](#camera-sounds), which plays the `.wav` files of `System32` and mutes the background audio during a recording;
- `LaunchAudioEffectsSettings` [opens a settings page](#launchaudioeffectssettings-0x1000319c), `ActivateAudioInterfacePal` is forwarded to `PhoneAudioSes.dll`.

It's the audio counterpart of [MFPalWP.dll](./mfpalwp.md), and contains the same [background audio stream](#background-audio-stream) code.  
It implements the API set `ext-ms-win-audiocore-pal-l1-1-0` ? (the names of the exports and the interface of the camera sounds match, the API set schema wasn't checked). [MFCaptureEngine.dll](./mfcaptureengine.md#camera-sound) delay-loads `IsAudioPlayerSupported` and `CreateCameraSoundPlaybackWrapper` from this API set. The callers of the other exports aren't known.

Location on the phone: ?  

### Imports

| DLL | Functions |
|-----|-----------|
| AudioRtgClient.dll (delay-load) | `GetDeviceIdFromPhoneAudioCategory`, `GetStreamClassGain`, `SetStreamClassGain`, `GetNumActiveStreams` |
| PhoneAudioSes.dll (delay-load) | `ActivateAudioInterface` |
| [PhoneAudio.dll](./phoneaudio.md) (delay-load) | `PhoneCallAudioGetEndpoint` |
| WINMMBASE.dll (delay-load) | `PlaySoundExW` |
| EMCLIENT.dll (delay-load) | `GetTaskInstanceIDs` |
| TASKHOSTSVCS.dll (delay-load) | `LaunchSession` |
| [SecRuntime.dll](./secruntime.md) (delay-load) | `QueryTransientObjectSecurityDescriptor`, `FreeTransientObjectSecurityDescriptor` |
| ntdll.dll | `RtlQueryWnfStateData`, `RtlSubscribeWnfStateChangeNotification`, `RtlUnsubscribeWnfStateChangeNotification`, `RtlUnsubscribeWnfNotificationWaitForCompletion` |
| api-ms-win-core-winrt-l1-1-0.dll, api-ms-win-core-winrt-string-l1-1-0.dll | `RoGetActivationFactory`, `WindowsCreateStringReference` |
| api-ms-win-core-com-l1-1-1.dll | `CoInitializeEx`, `CoUninitialize`, `CoCreateInstance`, `CoTaskMemFree` |
| api-ms-win-core-registry-l1-1-0.dll | `RegOpenKeyExW`, `RegQueryValueExW`, `RegCloseKey` |
| api-ms-win-core-path-l1-1-0.dll | `PathCchCombine` |
| api-ms-win-core-threadpool-l1-2-0.dll | `CreateThreadpoolWait`, `SetThreadpoolWait`, `WaitForThreadpoolWaitCallbacks`, `CloseThreadpoolWait` |
| api-ms-win-core-synch-l1-2-0.dll | `CreateEventW`, `SetEvent`, `CreateMutexW`, `ReleaseMutex`, `WaitForSingleObject`, `Sleep`, critical sections |
| api-ms-win-core-handle-l1-1-0.dll | `CloseHandle` |
| api-ms-win-eventing-provider-l1-1-0.dll | `EventWrite` (see [ETW](#etw)) |
| api-ms-win-core-libraryloader-l1-2-0.dll | `DisableThreadLibraryCalls`, `GetModuleHandleExW`, `GetModuleFileNameA` |
| api-ms-win-core-errorhandling-l1-1-2.dll | `GetLastError`, `RaiseException`, `SetUnhandledExceptionFilter`, `UnhandledExceptionFilter` |
| api-ms-win-core-delayload-l1-1-1.dll | `ResolveDelayLoadedAPI`, `DelayLoadFailureHook` |
| api-ms-win-core-processthreads-l1-1-2.dll, api-ms-win-core-rtlsupport-l1-2-0.dll, msvcrt.dll | CRT |

The msvcrt, rtlsupport, processthreads and unhandled exception imports are the Visual C++ CRT startup, C++ exception and `/GS` security cookie code.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| `AudioRtgClient.dll`, `PhoneAudioSes.dll`, [PhoneAudio.dll](./phoneaudio.md), `WINMMBASE.dll`, `EMCLIENT.dll`, `TASKHOSTSVCS.dll`, [SecRuntime.dll](./secruntime.md) | delay-load | See [imports](#imports) |
| `C:\Windows\System32\shutter.wav`, `videostart.wav`, `videostop.wav` | `PlaySoundExW` | [Camera sounds](#camera-sounds) |
| MMDevice API (`CLSID_MMDeviceEnumerator` `{BCDE0395-E52F-467C-8E3D-C4579291692E}`) | `CoCreateInstance(CLSCTX 0x17, IID_IMMDeviceEnumerator {A95664D2-9614-4F35-A746-DE8DB63617E6})` | [Background audio stream](#background-audio-stream) |
| WinRT class `Windows.UI.Core.CoreWindow` | `RoGetActivationFactory` | Window of the current thread ([LaunchAudioEffectsSettings](#launchaudioeffectssettings-0x1000319c)) |
| Page given by the caller | Navigation window or `LaunchSession` | Audio effects settings |

### Exports

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 1 | `ActivateAudioInterfacePal` | 0x10002D68 | those of `PhoneAudioSes!ActivateAudioInterface`, to which it's forwarded |
| 2 | `CreateCameraSoundPlaybackWrapper` | 0x10003308 | `UINT level, ICameraSoundPlayback **player` |
| 3 | `GetDefaultEndpointForCategory` | 0x10002D78 | `UINT category, EDataFlow flow, ?, ?` (device id buffer and its size ?) |
| 4 | `IsAudioPlayerSupported` | 0x10002D50 | none; returns 0 |
| 5 | `IsEndpointDeterminedByCategory` | 0x10002D5C | none; returns 1 |
| 6 | `IsHardwareResourceManagedByAudioClient` | 0x10002D50 | none; returns 0 |
| 7 | `IsMuxSelectionSupported` | 0x10002D50 | none; returns 0 |
| 8 | `IsProtectedAudioOffloadSupported` | 0x10002D5C | none; returns 1 |
| 9 | `IsUsingActivateAudioInterfacePal` | 0x10002D5C | none; returns 1 |
| 10 | `LaunchAudioEffectsSettings` | 0x1000319C | `PCWSTR page` |
| 11 | `RegisterForCategoryEndpointChangeNotification` | 0x10003234 | `UINT category, HANDLE *event` |
| 12 | `UnregisterForCategoryEndpointChangeNotification` | 0x10003244 | `HANDLE event` |

The functions that aren't constant return an HRESULT. `category` is a phone audio category, 0–21 (see the [WNF states](#wnf-states)); `flow` is 0 (render) or 1 (capture).

Global state:

| Address | Comment |
|---------|---------|
| 0x100096C4 | `std::map` event handle → registration of [RegisterForCategoryEndpointChangeNotification](#category-endpoint-exports) (no lock); size at 0x100096C8 |
| 0x100096D0 | Critical section of the sound player |
| 0x100096BC | Number of camera sound objects |
| 0x100096C0 | [Sound player](#sound-player), shared by the camera sound objects of the process |

### Startup

`DllEntryPoint` (`_DllMainCRTStartup`, 0x100062F8): CRT. The C++ initialisers build the map and the critical section. `DllMain` (`sub_10002D34`) only calls `DisableThreadLibraryCalls` on `DLL_PROCESS_ATTACH`.

### Constant exports

Six exports share two functions:

| Export | Returns | Meaning |
|--------|---------|---------|
| `IsAudioPlayerSupported` | 0 | [MFCaptureEngine.dll](./mfcaptureengine.md#camera-sound) doesn't use the `AudioPlayerFacade` of `audioses.dll` and calls `CreateCameraSoundPlaybackWrapper` instead |
| `IsHardwareResourceManagedByAudioClient` | 0 | ? |
| `IsMuxSelectionSupported` | 0 | ? |
| `IsEndpointDeterminedByCategory` | 1 | The device of a stream depends on its audio category (`GetDefaultEndpointForCategory`) |
| `IsProtectedAudioOffloadSupported` | 1 | ? |
| `IsUsingActivateAudioInterfacePal` | 1 | Audio interfaces must be activated with `ActivateAudioInterfacePal` |

### Category endpoint exports

**GetDefaultEndpointForCategory** (0x10002D78): `E_INVALIDARG` (0x80070057) if `category` > 21, `flow` > 1, or if the third or fourth parameter is 0. Otherwise calls `AudioRtgClient!GetDeviceIdFromPhoneAudioCategory(flow, category, …)` (the first two parameters are swapped, the others unchanged) and returns its result.

**RegisterForCategoryEndpointChangeNotification** (0x10003234 → `sub_100035F4`):
1. `E_INVALIDARG` if `category` > 21 or `event` is NULL.
2. Creates an unnamed auto-reset event and a 12-byte registration: vtable (+0x00), event (+0x04), WNF subscription (+0x08).
3. `sub_10003834`: `RtlQueryWnfStateData` then `RtlSubscribeWnfStateChangeNotification` on the [WNF state](#wnf-states) of the category. Both use the callback `sub_10003908`, which ignores the data and only signals the event. The query calls it too, so the event is already signalled at the return if the query calls back.
4. Adds the registration to the map and returns the event. The caller waits on it, then asks for the new device with `GetDefaultEndpointForCategory` ?

On success it returns 0x10000000 (the NTSTATUS with bit 28 set), not `S_OK`: test it with `SUCCEEDED`. Every change of the state signals the event, for both data flows.

**UnregisterForCategoryEndpointChangeNotification** (0x10003244): looks for the event in the map, removes it, unsubscribes and closes the event (the caller must not close it). `E_INVALIDARG` if it isn't in the map.

### LaunchAudioEffectsSettings (0x1000319C)

Opens the page given by the caller (the DLL has no URI of its own), in two ways:

1. `sub_10002EA8`, navigation from the current window:
   - `ICoreWindowStatic` `{4D239005-3C2A-41B1-9022-536BB9CFB193}`, `GetForCurrentThread`; `E_OUTOFMEMORY` if the thread has no `CoreWindow`;
   - QueryInterface `{0764019B-52C1-41F9-B6F2-9CC205973692}` on it, method +0x18: the navigation window of the task host (the same access as in [AgHost.exe](../applications/aghost.md#view-methods); it's attached by [AgHostSvcs.dll](./aghostsvcs.md#corewindow-factory));
   - QueryInterface `{5C07CE95-02BC-4E04-BE29-07977AED5186}` on the navigation window, method 15 (+0x3C) with the page as an `HSTRING` and three zeros.
2. If it fails, `sub_10002DFC`: `GetTaskInstanceIDs` must report exactly one task instance in the process (otherwise `E_UNEXPECTED`), then `TASKHOSTSVCS!LaunchSession(taskInstance, page, 0, 0, 0)`.

### Camera sounds

`CreateCameraSoundPlaybackWrapper(level, &player)` (0x10003308 → `sub_100044BC`) creates the object and, for the first one, the [sound player](#sound-player). The object is in **forced mode** if `level` ≠ 0, or if `ShutterSoundUnlocked` is 0 in the [registry](#registry) (`sub_100047E0`; a missing value doesn't force). In forced mode, the sound is played whatever the settings of the user.  
`level` is only tested: the volume that [MFCaptureEngine.dll](./mfcaptureengine.md#camera-sound) passes (0–100) isn't applied. As the engine plays its sounds only if the level isn't 0, its sounds are always in forced mode.

Object, 0x2C bytes, interface `ICameraSoundPlayback` `{6AE0038B-C4D8-4FBF-9931-B0EC2DB17423}`:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | vtable (0x100024BC): `IUnknown`, `Play`, `MuteBackgroundAudio` |
| 0x04 | 4 | vtable of the inner `IUnknown` (0x100024AC) |
| 0x08 | 4 | Reference count |
| 0x0C | 4 | Forced mode |
| 0x10 | 4 | [Background audio stream](#background-audio-stream), NULL if not muted |
| 0x14 | 0x18 | Critical section of `MuteBackgroundAudio` |

**Play(type, async)** (method 3, `sub_10004724`):
1. If not in forced mode, returns `S_OK` without playing when:
   - the key `EventSounds\Sounds\Camera` doesn't exist, or its value `Disabled` is a DWORD ≠ 0 (a missing value means enabled);
   - or `RingerVibrateState` is 0 or 1.
2. Chooses the file: 0 `shutter.wav`, 1 `videostart.wav`, 2 `videostop.wav` (in `C:\Windows\System32`); another type returns `E_INVALIDARG`.
3. Gives it to the sound player (`sub_10004C88`).

**MuteBackgroundAudio(mute)** (method 4, `sub_100049C0`): TRUE creates the [background audio stream](#background-audio-stream) with the constant 0xDFFFF (audio category 17) and starts it, FALSE stops and releases it. Nothing is done if it's already in the requested state. The destructor calls it with FALSE.

### Sound player

Object of 0x4C bytes (`sub_10004DD0`, initialised by `sub_10004E80`), deleted with the last camera sound object:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | vtable (0x100024F0, destructor only) |
| 0x04 | 0x18 | Critical section: file to play, playback |
| 0x1C | 0x18 | Critical section: shutdown flag |
| 0x34 | 4 | Mutex `Global\SharedObjectDirectory\PlaySounds_CameraSoundMutex` |
| 0x38 | 4 | File to play |
| 0x3C | 4 | Forced mode |
| 0x40 | 4 | Shutting down: the thread pool wait isn't armed again |
| 0x44 | 4 | Thread pool wait (callback `sub_10004F54`) |
| 0x48 | 4 | Auto-reset event that starts an asynchronous playback |

The security descriptor of the mutex comes from `QueryTransientObjectSecurityDescriptor(0, name, &sd)` ([SecRuntime.dll](./secruntime.md#querytransientobjectsecuritydescriptor-0x10003c20)). `eventsnd.dll` (not analysed) has a string containing `CameraSoundMutex`: it probably uses the same mutex ?

`sub_10004C88` stores the file and the mode, then plays at once (`async` = 0) or sets the event (the thread pool callback initialises COM in the multithreaded apartment, plays and arms the wait again). Only one file is stored: an asynchronous sound requested before the previous one starts replaces it.

**Playback** (`sub_10004FC0`):
1. Waits for the mutex, 2 s at most (`HRESULT_FROM_WIN32(ERROR_TIMEOUT)`, 0x800705B4).
2. In forced mode only:
   - if the stream class 9 has active streams (`GetNumActiveStreams(0, 9, &n)`), saves its gain and sets it to 0;
   - if the endpoint given by [PhoneCallAudioGetEndpoint](./phoneaudio.md#exports) isn't 1 (speakerphone ?, if it has the same values as [WNF_AUD_ACTIVE_CALL_ENDPOINT](./btagservice.md#wnf-states)), starts a silent stream of audio category 14 (constant 0xAFFFF), with the same code as the [background audio stream](#background-audio-stream). Probably to route the sound to the speaker even if a headset is connected ?
3. `PlaySoundExW(file, NULL, SND_FILENAME, type, -1)` (synchronous), `type` = 0xAFFFF in forced mode, 0x3FFFF otherwise; then `Sleep(200)`. `E_FAIL` if it returns FALSE.
4. Stops the silent stream, restores the gain of the stream class and releases the mutex.

An error in step 2 cancels the sound.

### Background audio stream

The byte 2 of the sound type constant (0xDFFFF → 13, 0xAFFFF → 10) is an index in the table at 0x10002268, which gives the audio category (`sub_100051AC`; an index above 15 counts as 0):

| Index | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|-------|---|---|---|---|---|---|---|---|---|---|----|----|----|----|----|----|
| Category | 0 | 4 | 8 | 9 | 3 | 10 | 11 | 12 | 13 | 2 | 14 | 15 | 16 | 17 | 19 | 20 |

`sub_100053A0` then creates a stream of this category that is started without being given any data. The table, the object and the private interface are the same as in [MFPalWP.dll](./mfpalwp.md#background-audio), whose page describes the steps (activation of the `IAudioClient2`, WNF subscription). Functions here: audio client `sub_1000580C`, subscription `sub_100055E4`, WNF callback `sub_10005560`, new audio client `sub_10005684`.

Object, 0x240 bytes, interface `{53E42E39-A1A2-4D4B-B083-2F6CE396FC16}` (method 3 starts the stream, `sub_100054A0`; method 4 stops it, `sub_100054E4`):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00, 0x04 | 4 each | vtables (0x10002518, inner `IUnknown` 0x10002508) |
| 0x08 | 4 | Reference count |
| 0x0C | 4 | Data flow (always 0, render) |
| 0x10 | 4 | Audio category |
| 0x14 | 0x18 | Critical section |
| 0x2C | 4 | 8-byte object holding the `IAudioClient2` (+0x04) |
| 0x30 | 4 | Started |
| 0x34 | 0x208 | Last data of the [WNF state](#wnf-states) of the category |
| 0x23C | 4 | WNF subscription |

The audio client is created again when the device id of the data flow changes, except if bit 0 of its flags is set in both the old and the new data.

### WNF states

Table at 0x10008018, one 28-byte entry per audio category:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 8 | WNF state name |
| 0x08 | 12 | Three DWORDs, not used by this DLL |
| 0x14, 0x18 | 4 each | Pointers to two lists (count, pointer) of signal processing modes, not used by this DLL: default `{C18E2F7E-933D-4965-B7D1-1EEF228D2AF3}`, and for a few categories communications, speech, media or movie |

All the states are well-known, system scope, not permanent, owner tag `AUD`:

| Category | Name | Sequence |
|----------|------|----------|
| 0–19 | 0x41821B2CA3BF3875 … 0x41821B2CA3BFD075 (+0x800 per category) | 103–122 (103 + category) |
| 20 | 0x41821B2CA3BFF075 | 126 |
| 21 | 0x41821B2CA3BFF875 | 127 |

Category 2 is 0x41821B2CA3BF4875, `WNF_AUD_CATEGORY_BACKGROUNDCAPABLEMEDIA` (name from [BTAGService.dll](./btagservice.md#wnf-states)). Category 3 is the only one with the communications mode in its lists.

Data, 0x208 bytes (checked by the background audio stream, which returns `STATUS_INVALID_PARAMETER` for another size):

| Offset | Size | Comment |
|--------|------|---------|
| 0x000 | 4 | Flags of the capture device (bit 0: ?) |
| 0x004 | 4 | Flags of the render device |
| 0x008 | 0x100 | Id of the capture device (string) |
| 0x108 | 0x100 | Id of the render device (string) |

### Registry

Everything is read, under `HKLM`.

| Key | Value | Use |
|-----|-------|-----|
| `Software\Microsoft\Photos\OEM` | `ShutterSoundUnlocked` (DWORD) | 0: camera sounds always played (forced mode). Missing or ≠ 0: the user can disable them |
| `Software\Microsoft\EventSounds\Sounds\Camera` | `Disabled` (DWORD) | ≠ 0: no camera sound, except in forced mode |
| `Software\Microsoft\EventSounds\Sounds` | `RingerVibrateState` (DWORD) | 0 or 1: no camera sound (silent / vibrate ?), except in forced mode |

### ETW

The errors are traced with `EventWrite` (`sub_100034A8`: return address, 0xDEC00002, base and size of the module, its PDB GUID and age, its name, then the HRESULT), but the trace is never active: nothing in the DLL registers the provider (no `EventRegister`) or sets the enable bits (`dword_10009580`).

| Event | Level | Opcode, task | Keyword | Enable bit | Written when |
|-------|-------|--------------|---------|------------|--------------|
| 10000 | 4 (info) | 0, 10000 | 0x200000 | 0x1 | Error returned by a called function |
| 10001 | 2 (error) | 0, 10000 | 0x400000 | 0x2 | Error at its origin |
