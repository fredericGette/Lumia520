## PhoneAudio.dll

The client library of the phone audio policy: routing and mute of the calls (`PhoneCallAudio*` exports), volume and mute of the phone (`PhoneAudio*` exports).  
`PhoneAudio.dll` (36 864 bytes, 85 functions) holds no audio code and no state other than an RPC connection:
- the commands, and the questions about the calls, are sent to the audio service by [RPC](#rpc), one opnum per export;
- the volumes and the mute state are read from the [WNF state](#wnf-states) `WNF_AUD_VOLUME_CHANGED`, with a little RPC to know [which volume applies](#phoneaudiogetcontextualvolume-0x10002a30).

The RPC server is probably `AudioSrvPolicyManager.dll` ? (not analysed: it contains the interface GUID, the endpoint name and the WNF state name). `AudioRtgClient.dll` and `audioclassfader.dll` contain the same GUID and endpoint: other clients ?

Users of the DLL, from their import tables:

| DLL | Functions |
|-----|-----------|
| `PhoneService.dll` | `PhoneCallAudioEnableRouting`, `PhoneCallAudioDisableRouting`, `PhoneCallAudioSetEndpoint`, `PhoneCallAudioEnableCellular`, `PhoneCallAudioMuteCellularTx`, `PhoneCallAudioMuteCellularRx`, `PhoneCallAudioIsCellularRxMuted`, `PhoneCallAudioMuteVOIP` |
| [ShellChrome.dll](./shellchrome.md) | The five `PhoneAudio*` functions (volume buttons) |
| `Windows.Phone.Media.Devices.dll` | `PhoneCallAudioSetEndpoint` |
| [AudiocorePalWp.dll](./audiocorepalwp.md#sound-player) (delay-load), `eventsnd.dll`, `AssistUX.dll`, `SpeechUX.dll`, `Windows.Speech.dll` | `PhoneCallAudioGetEndpoint` |
| `SpeechUXStub.dll` | `PhoneCallAudioGetEndpoint`, `PhoneAudioIsMuted` |
| `MediaServiceRemote.dll` (delay-load) | `PhoneAudioGetVolumeByType` |

Location on the phone: ?  

### Imports

| DLL | Functions |
|-----|-----------|
| RPCRT4.dll | `RpcStringBindingComposeW`, `RpcBindingFromStringBindingW`, `RpcStringFreeW`, `RpcBindingFree`, `NdrClientCall2` |
| ntdll.dll | `RtlQueryWnfStateData` |
| ZTrace.dll | `ZTraceReportOrigination`, `ZTraceReportOriginationNoThis`, `ZTraceReportPropagationNoThis` |
| api-ms-win-core-synch-l1-2-0.dll | `InitOnceBeginInitialize`, `InitOnceComplete`, critical sections, `Sleep` (CRT) |
| api-ms-win-eventing-provider-l1-1-0.dll | `EventRegister`, `EventUnregister`, `EventWrite` (see [ETW](#etw)) |
| api-ms-win-core-libraryloader-l1-2-0.dll | `DisableThreadLibraryCalls` |
| api-ms-win-core-errorhandling-l1-1-2.dll | `GetLastError`, `SetUnhandledExceptionFilter`, `UnhandledExceptionFilter` |
| api-ms-win-core-processthreads-l1-1-2.dll, api-ms-win-core-rtlsupport-l1-2-0.dll, msvcrt.dll | CRT |

The msvcrt, rtlsupport, processthreads and unhandled exception imports are the Visual C++ CRT startup and `/GS` security cookie code. The errors go through the `ZTraceReport*` functions (HRESULT, name of the function, source line), which return the HRESULT.

### Exports

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 1 | `PhoneAudioGetContextualVolume` | 0x10002A30 | `AudioUvcVolumeEndpointData *endpoint, UVCVolumeType *type, float *volume` |
| 2 | `PhoneAudioGetVolumeByType` | 0x1000295C | `UVCVolumeType type, AudioUvcVolumeEndpointData *endpoint, float *volume` |
| 3 | `PhoneAudioIsMuted` | 0x10002BD4 | `BOOL *muted` |
| 4 | `PhoneAudioSetContextualVolume` | 0x100028D4 | `AudioUvcVolumeEndpointData endpoint` (by value, R0–R3), `UVCVolumeType type` (stack), `float volume` (S0) |
| 5 | `PhoneAudioSetMute` | 0x10002B70 | `BOOL mute` |
| 6 | `PhoneCallAudioDisableRouting` | 0x100023EC | none |
| 7 | `PhoneCallAudioEnableCellular` | 0x100024E8 | `TelephonyInstanceData *instance, BOOL enable` |
| 8 | `PhoneCallAudioEnableRouting` | 0x10002348 | `PhoneCallAudioActiveEndpointType endpoint` |
| 9 | `PhoneCallAudioGetEndpoint` | 0x100024A8 | `PhoneCallAudioActiveEndpointType *endpoint` |
| 10 | `PhoneCallAudioIsCellularEnabled` | 0x10002550 | `TelephonyInstanceData *instance, BOOL *enabled` |
| 11 | `PhoneCallAudioIsCellularRxMuted` | 0x100026A8 | `TelephonyInstanceData *instance, BOOL *muted` |
| 12 | `PhoneCallAudioIsCellularTxMuted` | 0x100025FC | `TelephonyInstanceData *instance, BOOL *muted` |
| 13 | `PhoneCallAudioIsRoutingEnabled` | 0x100023AC | `BOOL *enabled` |
| 14 | `PhoneCallAudioIsVOIPMuted` | 0x10002750 | `BOOL *muted` |
| 15 | `PhoneCallAudioMuteCellularRx` | 0x10002640 | `TelephonyInstanceData *instance, BOOL mute` |
| 16 | `PhoneCallAudioMuteCellularTx` | 0x10002594 | `TelephonyInstanceData *instance, BOOL mute` |
| 17 | `PhoneCallAudioMuteVOIP` | 0x100026EC | `BOOL mute` |
| 18 | `PhoneCallAudioSetEndpoint` | 0x10002444 | `PhoneCallAudioActiveEndpointType endpoint` |

All return an HRESULT, `S_OK` on success. Tx is the microphone and Rx the received voice ?

The `PhoneCallAudio*` exports, `PhoneAudioSetContextualVolume` and `PhoneAudioSetMute` only write an [ETW event](#etw) (the ones that change something), connect to the service and call the [opnum](#rpc) of the same name. They don't check their parameters.

Global object `g_AudioSrvRpcSingleton` (0x10005294, class `AudioSrvPolicyMgrRpcConnection`), initialised at the first use (`InitOnceBeginInitialize` on 0x100052B4):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | 1 if connected, otherwise 0 |
| 0x04 | 0x18 | Critical section of the connection and disconnection |
| 0x1C | 4 | RPC binding handle |

### Startup

`_DllMainCRTStartup` (0x10003B5C): CRT; a C++ initialiser registers the destructor of the global object (0x10003F04), which frees the binding. `DllMain` (0x10002320) registers the [ETW](#etw) provider and calls `DisableThreadLibraryCalls` on `DLL_PROCESS_ATTACH`, unregisters it on `DLL_PROCESS_DETACH`.

### Reading the volume

`PhoneAudioGetVolumeByType`, `PhoneAudioGetContextualVolume` and `PhoneAudioIsMuted` read `WNF_AUD_VOLUME_CHANGED` with `RtlQueryWnfStateData`. The callback (`WnfVolumeQueryCallback`, 0x100028A0) copies the [32 bytes](#volume-data); it returns `STATUS_INVALID_PARAMETER` for any other size, which the exports return as 0xD000000D. A NULL output pointer gives `E_POINTER`.

#### PhoneAudioGetVolumeByType (0x1000295C)

Gives the volume of the type 0, 1 or 2. `endpoint` is the one of the WNF data for the types 1 and 2, zeros for the type 0. Another type returns `E_INVALIDARG` (`endpoint` is written, `volume` isn't).

#### PhoneAudioGetContextualVolume (0x10002A30)

Gives the volume that the volume buttons must change now, its type and the endpoint of the WNF data:
1. `PhoneAudioIsInCall` (RPC opnum 16) is true: type 2.
2. Otherwise, the endpoint type of the WNF data isn't 0: type 1.
3. Otherwise, `PhoneAudioIsStreamActiveForVolumeType(1)` (RPC opnum 15) is true: type 1.
4. Otherwise: type 0.

An error of the RPC calls is returned.

#### PhoneAudioIsMuted (0x10002BD4)

Gives the mute field of the WNF data.

### Structures

#### Volume data

Data of the WNF state `WNF_AUD_VOLUME_CHANGED`, 0x20 bytes:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Volume of the type 0 (float) |
| 0x04 | 4 | Volume of the type 2 (float) |
| 0x08 | 4 | Volume of the type 1 (float) |
| 0x0C | 4 | Muted (BOOL) |
| 0x10 | 0x10 | [AudioUvcVolumeEndpointData](#audiouvcvolumeendpointdata) |

The range of the volumes isn't known: the DLL doesn't check or convert them.

#### AudioUvcVolumeEndpointData

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Endpoint type (enum). 0: default ? Any other value makes the volume buttons change the type 1 outside of a call (headset, Bluetooth… ?) |
| 0x04 | 4 | Padding |
| 0x08 | 8 | 64-bit integer: id of the endpoint (Bluetooth address ?) |

#### UVCVolumeType

| Value | Meaning |
|-------|---------|
| 0 | Volume used when nothing else applies: ringer and notifications ? |
| 1 | Volume used when a stream of this type is active: media ? |
| 2 | Volume used during a call |

#### TelephonyInstanceData

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | Enum ? |
| 0x04 | 4 | 32-bit integer ? |

Only passed to the service. Selects the cellular line (SIM) ?

#### PhoneCallAudioActiveEndpointType

Enum, only passed to and from the service. Probably the values of [WNF_AUD_ACTIVE_CALL_ENDPOINT](./btagservice.md#wnf-states) (0 default, 1 speakerphone, 2 handset…) ?

### RPC

Binding: `ncalrpc`, endpoint `AudioSrvPolicyMgrRpc`, no authentication setting (`ConnectToServiceHelp`, 0x10002CB4). The binding is made once per process (`ConnectToService`, 0x10002C60). There is no retry: an RPC exception is converted to an HRESULT (`HRESULT_FROM_WIN32`) and returned. The exceptions that aren't RPC errors (access violation, stack overflow, breakpoint…) aren't caught (`ZRpcExceptionFilter`, 0x10003560).

Interface `{EB731546-8468-4C00-9273-DCD0D78CA4CF}` version 1.0. Every procedure takes the binding handle first and returns a 32-bit integer (HRESULT). The stubs are methods of `AudioSrvPolicyMgrRpcConnection`, called by the export of the same name unless noted.

| Opnum | Method | Address | Parameters |
|-------|--------|---------|------------|
| 0 | `PhoneCallAudioEnableRouting` | 0x10002E88 | `[in]` enum endpoint |
| 1 | `PhoneCallAudioDisableRouting` | 0x10002E24 | |
| 2 | `PhoneCallAudioIsRoutingEnabled` | 0x10002DBC | `[out]` long |
| 3 | `PhoneCallAudioSetEndpoint` | 0x10002EF0 | `[in]` enum endpoint |
| 4 | `PhoneCallAudioGetEndpoint` | 0x10002F58 | `[out]` enum endpoint |
| 5 | `PhoneCallAudioEnableCellular` | 0x10002FC0 | `[in]` [TelephonyInstanceData](#telephonyinstancedata), `[in]` long |
| 6 | `PhoneCallAudioIsCellularEnabled` | 0x10003034 | `[in]` TelephonyInstanceData, `[out]` long |
| 7 | `PhoneCallAudioMuteCellularTx` | 0x100030A8 | `[in]` TelephonyInstanceData, `[in]` long |
| 8 | `PhoneCallAudioIsCellularTxMuted` | 0x1000311C | `[in]` TelephonyInstanceData, `[out]` long |
| 9 | `PhoneCallAudioMuteCellularRx` | 0x10003190 | `[in]` TelephonyInstanceData, `[in]` long |
| 10 | `PhoneCallAudioIsCellularRxMuted` | 0x10003204 | `[in]` TelephonyInstanceData, `[out]` long |
| 11 | `PhoneCallAudioMuteVOIP` | 0x10003278 | `[in]` long |
| 12 | `PhoneCallAudioIsVOIPMuted` | 0x100032E4 | `[out]` long |
| 13 | `PhoneAudioSetContextualVolume` | 0x10003350 | `[in]` [AudioUvcVolumeEndpointData](#audiouvcvolumeendpointdata) (by value), `[in]` enum [UVCVolumeType](#uvcvolumetype), `[in]` float |
| 14 | `PhoneAudioSetMute` | 0x100033F0 | `[in]` long |
| 15 | `PhoneAudioIsStreamActiveForVolumeType` | 0x1000345C | `[in]` enum UVCVolumeType (always 1), `[out]` long. Called by `PhoneAudioGetContextualVolume` |
| 16 | `PhoneAudioIsInCall` | 0x100034CC | `[out]` long. Called by `PhoneAudioGetContextualVolume` |

### WNF states

| Name | Owner, sequence | Data | Action |
|------|-----------------|------|--------|
| 0x41821B2CA3BFE075 `WNF_AUD_VOLUME_CHANGED` (`.text:0x10001248`) | `AUD`, 124 | 0x20 bytes: [volume data](#volume-data) | Queried, not subscribed (see [reading the volume](#reading-the-volume)). Also subscribed by [ShellChrome.dll](./shellchrome.md#wnf-states) |

### ETW

Provider `{3742BE72-99A9-42E6-9FD5-C01A330E3625}` (`Microsoft-WindowsPhone-PhoneAudio` ?), registered in `DllMain`. All the events have the level 4 (info), the opcode 0, a task equal to the event id, the keyword 0x4 and the enable bit 0x10. They're written at the start of the export, before the RPC call.

| Event | Written by | Data |
|-------|------------|------|
| 100 | `PhoneCallAudioEnableRouting` | endpoint |
| 101 | `PhoneCallAudioDisableRouting` | |
| 102 | `PhoneCallAudioSetEndpoint` | endpoint |
| 103 | `PhoneCallAudioEnableCellular` | enable |
| 104 | `PhoneCallAudioMuteCellularTx` | mute |
| 105 | `PhoneCallAudioMuteVOIP` | mute |
| 106 | `PhoneCallAudioMuteCellularRx` | mute |
| 200 | `PhoneAudioSetContextualVolume` | endpoint type, volume type, volume (float) |
| 201 | `PhoneAudioSetMute` | mute |

Each value is 4 bytes.
