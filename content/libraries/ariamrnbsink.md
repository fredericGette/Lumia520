## AriAMRNBSink.dll

Media Foundation sink that writes AMR-NB voice recordings to a `.amr` file or stream, made by Aricent for Windows Phone 8.1.  
`AriAMRNBSink.dll` is a small in-process COM server (36 864 bytes, 129 functions, about a third of them CRT). Its only class, `{B0271158-70D2-4C5B-9F94-76F549D90FDF}` ("Aricent AMR Sink"), is a media sink with one fixed stream that accepts the subtype `MFAudioFormat_AMR_NB` (0x7361). It doesn't encode anything: it writes the bytes of the samples it receives to an `IMFByteStream`, and puts the 6-byte header `#!AMR\n` in front of them when the recording is finalized. Its structure (clock states, asynchronous operations, marker object) is the one of Microsoft's WavSink SDK sample ?  
It's used by `captureservice.dll` (not documented here) for the audio-only AMR recordings, see [Client](#client-captureservicedll). It comes with three other Aricent DLLs, not documented here: `AriAMRNBEncoder.dll` ("Aricent AMRNB Encoder MFT", `{2FAE8AFE-04A3-423A-A814-85DB454712B0}`), `AriAMRNBDecoder.dll` ("Aricent AMR NB Decoder", `{265011AE-5481-4F77-A295-ABB6FFE8D63E}`) and `AriAMRNBSource.dll` ("AMR-NB Media Source ByteStreamHandler").

Location on the phone: ?  

### Imports

| DLL | Functions |
|-----|-----------|
| MFPlat.dll | `MFAllocateWorkQueue`, `MFUnlockWorkQueue`, `MFPutWorkItem`, `MFCreateEventQueue`, `MFCreateMediaType`, `MFCreateAsyncResult`, `MFInvokeCallback` |
| api-ms-win-core-com-l1-1-1.dll | `PropVariantCopy`, `PropVariantClear` |
| api-ms-win-core-registry-l1-1-0.dll | `RegCreateKeyExW`, `RegSetValueExW`, `RegCloseKey`, `RegDeleteTreeW` |
| api-ms-win-core-synch-l1-2-0.dll | `InitializeCriticalSection`, `DeleteCriticalSection`, `EnterCriticalSection`, `LeaveCriticalSection`, `Sleep` |
| api-ms-win-core-libraryloader-l1-2-0.dll | `GetModuleFileNameW`, `DisableThreadLibraryCalls` |
| api-ms-win-core-errorhandling-l1-1-2.dll | `GetLastError`, `SetUnhandledExceptionFilter`, `UnhandledExceptionFilter` |
| api-ms-win-core-processthreads-l1-1-2.dll | `GetCurrentProcess`, `TerminateProcess` |
| api-ms-win-core-rtlsupport-l1-2-0.dll | `RtlCaptureContext`, `RtlLookupFunctionEntry`, `RtlVirtualUnwind` |
| msvcrt.dll | `malloc`, `free`, `operator new`/`delete`, `memcmp`, `wcslen`, `_initterm`, `_amsg_exit`, `_XcptFilter`, `__CxxFrameHandler3`, `__C_specific_handler` |

The processthreads and rtlsupport imports, `Sleep`, the exception filters and most of msvcrt are the Visual C++ DLL CRT startup and `/GS` security cookie code.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| Output `.amr` file or stream | `IMFByteStream` given by the client at the creation of the sink | Where the recording is written, see [AMR file](#amr-file) |

The DLL opens no file itself, loads no DLL at run time, and starts no process or other COM server.

### Exports

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 1 | `DllCanUnloadNow` | 0x10003458 | none |
| 2 | `DllGetClassObject` | 0x10003474 | `REFCLSID, REFIID, void **` |
| 3 | `DllRegisterServer` | 0x10003518 | none |
| 4 | `DllUnregisterServer` | 0x10003650 | none |

The four standard exports of a COM server.

`DllCanUnloadNow` returns `S_FALSE` while the global counter `dword_10005220` isn't 0. Only the class factories and `IClassFactory::LockServer` (`sub_100033F8`) change this counter. The sinks aren't counted, so the function can return `S_OK` while a sink is still in use.

`DllGetClassObject` looks for the CLSID in a table of (CLSID, creation function) pairs at `off_10001338`, which has one entry: `{B0271158-70D2-4C5B-9F94-76F549D90FDF}` → `CreateSink` (`sub_1000172C`). Another CLSID returns `CLASS_E_CLASSNOTAVAILABLE` (0x80040111). It creates a class factory (12 bytes, vtable `off_100015A8`, reference count at +4, creation function at +8) and queries it for the requested interface. The factory's `QueryInterface` (`sub_10003320`) only knows `IClassFactory`: asking for `IUnknown` returns `E_NOINTERFACE`.

#### Creation of the sink

`IClassFactory::CreateInstance(outer, riid, ppv)` (`sub_100033DC`) forwards its three parameters to `CreateSink` (`sub_1000172C`), which **uses the outer object as the output `IMFByteStream`**. This isn't an aggregation: it's how the client passes the byte stream.
1. `E_INVALIDARG` if the outer object or `ppv` is NULL: a normal `CoCreateInstance` with a NULL outer object always fails.
2. Creates the [media sink](#media-sink), then its [stream sink](#stream-sink) (`sub_10001EDC` / `sub_10002734`).
3. Queries the sink for `riid`.

### Startup

`DllEntryPoint` (`_DllMainCRTStartup`, 0x10003C50): the usual CRT startup with `__security_init_cookie`. `DllMain` (`sub_10003434`) saves the module handle (`dword_1000521C`) on `DLL_PROCESS_ATTACH` and calls `DisableThreadLibraryCalls`.

### Registry

`DllRegisterServer` gets the path of the DLL (`GetModuleFileNameW`) and writes 3 `REG_SZ` values under `HKEY_LOCAL_MACHINE`:

| Key | Value | Data |
|-----|-------|------|
| `Software\Classes\CLSID\{B0271158-70D2-4C5B-9F94-76F549D90FDF}` | (default) | `Aricent AMR Sink` |
| `Software\Classes\CLSID\{B0271158-70D2-4C5B-9F94-76F549D90FDF}\InProcServer32` | (default) | Path of the DLL |
| `Software\Classes\CLSID\{B0271158-70D2-4C5B-9F94-76F549D90FDF}\InProcServer32` | `ThreadingModel` | `Both` |

`DllUnregisterServer` deletes the CLSID key with `RegDeleteTreeW` (`ERROR_FILE_NOT_FOUND` is ignored). Nothing is registered under the Media Foundation keys: the sink can only be found by its CLSID.

### Media sink

Object of 52 bytes implementing `IMFMediaSink` and `IMFFinalizableMediaSink` (vtable `off_10001138`), and `IMFClockStateSink` (vtable `off_10001394`, at +4):

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | vtable `IMFFinalizableMediaSink` |
| 0x04 | 4 | vtable `IMFClockStateSink` |
| 0x08 | 4 | Reference count |
| 0x0C | 0x18 | Critical section |
| 0x24 | 4 | Shut down: the methods then return `MF_E_SHUTDOWN` (0xC00D3E85) |
| 0x28 | 4 | [Stream sink](#stream-sink) |
| 0x2C | 4 | Presentation clock |
| 0x30 | 4 | [AMR writer](#amr-writer), NULL once the file is finalized |

| Method | Function | Comment |
|--------|----------|---------|
| `GetCharacteristics` | sub_100018DC | 5 = `MEDIASINK_FIXED_STREAMS` \| `MEDIASINK_RATELESS` |
| `AddStreamSink`, `RemoveStreamSink` | sub_10001928 | `MF_E_STREAMSINKS_FIXED` (0xC00D4A3B) |
| `GetStreamSinkCount` | sub_10001938 | 1 |
| `GetStreamSinkByIndex` | sub_10001984 | Index 0, else `MF_E_INVALIDINDEX` (0xC00D36BF) |
| `GetStreamSinkById` | sub_100019E0 | Identifier 1, else `MF_E_INVALIDSTREAMNUMBER` (0xC00D36B3) |
| `SetPresentationClock` | sub_10001A40 | Removes the sink from the old clock (`RemoveClockStateSink`) and adds it to the new one (`AddClockStateSink`); NULL is accepted |
| `GetPresentationClock` | sub_10001AC0 | `MF_E_NO_CLOCK` (0xC00D36D7) if there's none |
| `Shutdown` | sub_10001B20 | Shuts down the event queue, releases the work queue, drops the queued samples and releases every object. The header isn't written if the sink wasn't finalized |
| `BeginFinalize` | sub_10001BFC | See [Finalization](#finalization) |
| `EndFinalize` | sub_10001C9C | Returns the status of the `IMFAsyncResult` |
| `OnClockStart` | sub_10001CBC | Stores the start offset as the start time of the stream, unless it's `PRESENTATION_CURRENT_POSITION`; state started, operation 1 |
| `OnClockStop` | sub_10001D50 | State stopped, operation 4 |
| `OnClockPause` | sub_10001DD0 | State paused, operation 3 |
| `OnClockRestart` | sub_10001E50 | State started, operation 2 |
| `OnClockSetRate` | 0x10001ED0 | Does nothing, `S_OK` |

### Stream sink

Object of 120 bytes (created by `sub_10001EDC`) implementing `IMFStreamSink` (vtable `off_100013D8`) and `IMFMediaTypeHandler` (vtable `off_10001340`, at +4). Its identifier is 1.

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | vtable `IMFStreamSink` |
| 0x04 | 4 | vtable `IMFMediaTypeHandler` |
| 0x08 | 4 | Reference count |
| 0x0C | 0x18 | Critical section |
| 0x24 | 4 | [State](#states-and-operations) |
| 0x28 | 4 | Shut down |
| 0x2C | 4 | Work queue identifier (`MFAllocateWorkQueue`): one private queue per sink |
| 0x30 | 0x10 | Embedded `IMFAsyncCallback` (vtable `off_100013C4`): stream sink at +4, method called by `Invoke` at +8 (`sub_100028B0`) |
| 0x40 | 8 | Start time (100 ns): earlier samples are dropped |
| 0x48 | 4 | Number of bytes written, without the header (never read) |
| 0x4C | 4 | Media sink |
| 0x50 | 4 | Event queue (`MFCreateEventQueue`) |
| 0x54 | 4 | Current media type |
| 0x58 | 0x14 | FIFO list of the samples and markers to process (vtable `off_1000142C`, number of items at +0x10) |
| 0x6C | 4 | `IMFAsyncResult` of the finalization |
| 0x70 | 4 | Output `IMFByteStream` |

| Method | Function | Comment |
|--------|----------|---------|
| `GetEvent`, `BeginGetEvent`, `EndGetEvent`, `QueueEvent` | sub_100021EC, sub_1000214C, sub_1000219C, sub_10002254 | Forwarded to the event queue |
| `GetMediaSink` | sub_100022AC | `E_FAIL` once the file is finalized |
| `GetIdentifier` | sub_10002310 | 1 |
| `GetMediaTypeHandler` | sub_1000235C | The object itself |
| `ProcessSample` | sub_100023B8 | Adds the sample to the list, then queues operation 5 unless the state is paused |
| `PlaceMarker` | sub_10002444 | Creates a marker (`sub_10002D68`: type, copies of the value and of the context), adds it to the list, then queues operation 6 unless the state is paused |
| `Flush` | sub_100024EC | Drops the queued samples; each queued marker is reported with `E_ABORT` |

#### Media type

The initial type is built at the creation (`sub_10002734`): `MF_MT_MAJOR_TYPE` = `MFMediaType_Audio`, `MF_MT_SUBTYPE` = `MFAudioFormat_AMR_NB` `{00007361-0000-0010-8000-00AA00389B71}`, `MF_MT_AUDIO_NUM_CHANNELS` = 1, `MF_MT_AUDIO_SAMPLES_PER_SECOND` = 8000, `MF_MT_AUDIO_BITS_PER_SAMPLE` = 16.

| Method | Function | Comment |
|--------|----------|---------|
| `IsMediaTypeSupported` | sub_10002534 | Only checks the major type and the subtype, else `MF_E_INVALIDTYPE` (0xC00D36BD). The number of channels and the sample rate aren't checked |
| `GetMediaTypeCount` | sub_10002F28 | 1 |
| `GetMediaTypeByIndex` | sub_10002F44 | The current type for index 0, else `MF_E_NO_MORE_TYPES` (0xC00D36B9). The pointer is returned without `AddRef` (bug: a client that releases it, as the COM rules require, releases one reference too many) |
| `SetCurrentMediaType` | sub_1000260C | Only before the first start; replaces the type, state ready |
| `GetCurrentMediaType` | sub_100026A4 | The current type |
| `GetMajorType` | 0x10002708 | `MFMediaType_Audio` |

`SetCurrentMediaType` must be called even though a type exists from the start: the clock can't start in state 0.

#### States and operations

Every operation is checked against the table `dword_10001278` (6 states × 8 operations); a refused one returns `MF_E_INVALIDREQUEST` (0xC00D36B2):

| State | Set type (0) | Start (1) | Restart (2) | Pause (3) | Stop (4) | Sample (5) | Marker (6) | Finalize (7) |
|-------|---|---|---|---|---|---|---|---|
| 0: type not set | yes | | | | | | | |
| 1: ready | yes | yes | | yes | yes | | yes | yes |
| 2: started | | yes | | yes | yes | yes | yes | yes |
| 3: stopped | | yes | yes | yes | yes | yes | yes | yes |
| 4: paused | | yes | | | yes | | yes | yes |
| 5: finalized | | | | | | | | |

The rows of the states 3 and 4 look swapped: a paused sink refuses `OnClockRestart` and new samples, while a stopped sink accepts both. A paused recording can only be resumed with `OnClockStart`.

An accepted operation (except 0) is queued as a 12-byte object (vtable `off_10001218`, operation at +4) with `MFPutWorkItem` on the private work queue (`sub_10002860`). The queue calls `DispatchOperation` (`sub_100028B0`), which works under the lock of the stream sink:

| Operation | Action |
|-----------|--------|
| 1, 2 (start, restart) | Events `MEStreamSinkStarted` (301) and twice `MEStreamSinkRequestSample` (305), then [processes the list](#processing-of-the-samples) |
| 3 (pause) | Event `MEStreamSinkPaused` (303) |
| 4 (stop) | Drops the list, event `MEStreamSinkStopped` (302) |
| 5 (sample) | Processes the list, then `MEStreamSinkRequestSample`: one new sample is requested for each one received. On failure, `MEError` (1) with the HRESULT |
| 6 (marker) | Processes the list. On failure, `MEError` |
| 7 (finalize) | [Finalization](#finalization) |

#### Processing of the samples

`ProcessList` (`sub_100029E0`) takes the items in order, then empties the list. At the first error the rest of the list is dropped.
- Marker (recognised by its private interface `{C64A03E0-C985-4A0C-8470-2DD49A761D16}`): event `MEStreamSinkMarker` (306) with the context of the marker; status `S_OK`, or `E_ABORT` when the list is being dropped.
- `IMFSample`: `WriteSample` (`sub_10002B24`), or nothing when the list is being dropped.

`WriteSample`:
1. If the sample has a time before the start time (+0x40), it's ignored.
2. For each buffer: `Lock`, then writes its content to the byte stream with the [AMR writer](#amr-writer), `Unlock`. The write is synchronous (`IMFByteStream::Write`), on the work queue.

The data isn't checked or changed: each frame must already have its AMR frame header byte.

#### Finalization

1. `BeginFinalize(callback, state)`: `MF_E_INVALIDREQUEST` if a finalization has already been requested. Creates the `IMFAsyncResult`, state finalized, operation 7.
2. On the work queue, `Finalize` (`sub_10002C54`) writes the samples left in the list, goes back to the start of the byte stream, writes the header, frees the AMR writer, and closes the byte stream (`IMFByteStream::Close`).
3. The status is stored in the `IMFAsyncResult`, and the callback is called with `MFInvokeCallback`.

If a step fails, the callback is **never called**: the client that waits for it isn't told about the failure.

### AMR writer

Object of 12 bytes (`malloc`), created with the stream sink and stored at +0x30 of the media sink:

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | `IMFByteStream` |
| 0x04 | 4 | Codec: 0 = AMR-NB, 1 = AMR-WB. Always 0 |
| 0x08 | 4 | 1 until the first write |

The first write moves the byte stream to offset 6 (9 for AMR-WB) to leave room for the header (`sub_10003688`: `IMFByteStream::Seek` from the beginning, with `MFBYTESTREAM_SEEK_FLAG_CANCEL_PENDING_IO`). The byte stream must therefore be seekable, which isn't checked at the creation.

The writer has its own error codes, returned as they are in place of an HRESULT (for instance in `MEError`):

| Code | HRESULT value | Meaning |
|------|---------------|---------|
| -6002 | 0xFFFFE88E | Out of memory |
| -6009 | 0xFFFFE887 | Invalid parameter |
| -6010 | 0xFFFFE886 | Fewer bytes written than requested |
| -6012 | 0xFFFFE884 | Seek failed |

### AMR file

The file is the single-channel AMR storage format (RFC 4867, section 5):

| Offset | Size | Content |
|--------|------|---------|
| 0x00 | 6 | `23 21 41 4D 52 0A` = `#!AMR\n`, written at the finalization (`.data:0x10005008`) |
| 0x06 | … | AMR-NB frames, as received |

Until the finalization the first 6 bytes aren't written: an interrupted recording has no valid header. The AMR-WB header `#!AMR-WB\n` (9 bytes, `.data:0x10005014`) is also in the DLL, but the code that uses it can't be reached.

### Client (captureservice.dll)

`CaptureSessionAudioVideoImpl::StartRecordingToStream` (0x10016380 in `captureservice.dll`) uses the sink when the audio format is 3 and the video format is 0 (no video, any other value with audio format 3 returns `E_INVALIDARG`):
1. `ConfigureSinkForAudio` (0x100155BC) adds an audio stream of subtype `MFAudioFormat_AMR_NB` to the record sink of the capture engine (`IMFCaptureRecordSink`, see [MFCaptureEngine.dll](./mfcaptureengine.md)). The other audio formats are 1 = AAC and 2 = PCM.
2. `MFCreateMFByteStreamOnStream` makes a byte stream from its `CrossProcessStreamSender` object, which sends the recording to another process.
3. `CoCreateInstance({B0271158-70D2-4C5B-9F94-76F549D90FDF}, byteStream, CLSCTX_INPROC_SERVER, IID_IMFMediaSink)`, with the byte stream as outer object (see [Creation of the sink](#creation-of-the-sink)).
4. `IMFCaptureRecordSink::SetCustomSink(sink)`.

For the AAC recordings, it calls `SetOutputByteStream` with the MPEG-4 container instead. The encoder used is chosen by Media Foundation, probably `AriAMRNBEncoder.dll` ?

### COM

| GUID | Use |
|------|-----|
| `{B0271158-70D2-4C5B-9F94-76F549D90FDF}` | CLSID of the AMR sink (`CLSID_AriAmrSink` in `captureservice.dll`) |
| `{00000001-0000-0000-C000-000000000046}` | `IClassFactory` |
| `{6EF2A660-47C0-4666-B13D-CBB717F2FA2C}` | `IMFMediaSink` |
| `{EAECB74A-9A50-42CE-9541-6A7F57AA4AD7}` | `IMFFinalizableMediaSink` |
| `{F6696E82-74F7-4F3D-A178-8A5E09C3659F}` | `IMFClockStateSink` |
| `{0A97B3CF-8E7C-4A3D-8F8C-0C843DC247FB}` | `IMFStreamSink` |
| `{2CD0BD52-BCD5-4B89-B62C-EADC0C031E7D}` | `IMFMediaEventGenerator` |
| `{E93DCF6C-4B07-4E1E-8123-AA16ED6EADF5}` | `IMFMediaTypeHandler` |
| `{A27003CF-2354-4F2A-8D6A-AB7CFF15437E}` | `IMFAsyncCallback` |
| `{C40A00F2-B93A-4D80-AE8C-5A1C634F58E4}` | `IMFSample` |
| `{C64A03E0-C985-4A0C-8470-2DD49A761D16}` | Private interface of the markers |
