## ARLens.dll

Tells whether the "ARLens" visual search lens (Bing Vision ?) of the search application is available, and launches it.  
`ARLens.dll` is a tiny DLL (24 576 bytes, 33 functions, most of them CRT) with two exports. `ARLens_GetEnabled` reads two flags of the Bing locale configuration (`BingConfigurationClient.dll`), and `ARLens_Launch` navigates to the page `ARLens` of the application `{5B04B775-356B-4AA0-AAF8-6491FFEA5685}` through [UIXMobile.dll](./uixmobile.md). The lens itself isn't in this DLL: its pages are probably in `VisualSearchCM.dll` / `SearchCM.dll` ? (not analysed, they contain many `ARLens` strings).  
[ShellChrome.dll](./shellchrome.md) imports `ARLens_GetEnabled` only, and contains its own copy of the URI of the lens. None of the extracted binaries imports `ARLens_Launch`.

Location on the phone: `C:\Windows\System32\ARLens.dll` ? (the extracted file has no notes).  

### Imports

| DLL | Functions |
|-----|-----------|
| [UIXMobile.dll](./uixmobile.md#exports) | `NavigationLaunchSession` |
| BingConfigurationClient.dll | `BingConfigurationClient_GetBrowserLocaleConfiguration` |
| api-ms-win-core-kernel32-legacy-l1-1-1.dll | `LoadLibraryW` |
| api-ms-win-core-libraryloader-l1-2-0.dll | `GetProcAddress`, `DisableThreadLibraryCalls` |
| api-ms-win-core-synch-l1-2-0.dll | `Sleep` |
| api-ms-win-core-processthreads-l1-1-2.dll | `GetCurrentProcess`, `TerminateProcess` |
| api-ms-win-core-errorhandling-l1-1-2.dll | `SetUnhandledExceptionFilter`, `UnhandledExceptionFilter` |
| api-ms-win-core-rtlsupport-l1-2-0.dll | `RtlCaptureContext`, `RtlLookupFunctionEntry`, `RtlVirtualUnwind` |
| msvcrt.dll | `malloc`, `free`, `operator delete`, `_initterm`, `_amsg_exit`, `_XcptFilter`, `__C_specific_handler`, `__CxxFrameHandler3` |

The msvcrt, synch, rtlsupport, processthreads and errorhandling imports are the Visual C++ DLL CRT startup, C++ exception and `/GS` security cookie code.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| `RealWorldTrace.dll` (not analysed) | `LoadLibraryW`, `GetProcAddress` | Traces, optional (see [Traces](#traces)) |
| Application `{5B04B775-356B-4AA0-AAF8-6491FFEA5685}` (search ?) | `NavigationLaunchSession` on `app://5B04B775-356B-4AA0-AAF8-6491FFEA5685/ARLens` | Page of the lens ([ARLens_Launch](#arlens_launch-0x10001494)) |

### Exports

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 1 | `ARLens_GetEnabled` | 0x100013C0 | `bool *enabled` (1 byte) |
| 2 | `ARLens_Launch` | 0x10001494 | `DWORD task` (task instance ID of the page stack of the caller) |

Both return an HRESULT.

### Startup

`DllEntryPoint` (`_DllMainCRTStartup`, 0x10001B5C): `__security_init_cookie` on `DLL_PROCESS_ATTACH`, then the usual `dllmain_dispatch` (0x10001868).  
`DllMain` (`sub_10001324`) loads `RealWorldTrace.dll`, calls its `ZTraceInit` and disables the thread notifications on `DLL_PROCESS_ATTACH`; calls `ZTraceClose` on `DLL_PROCESS_DETACH` (after loading the DLL if it isn't loaded yet). It always returns TRUE, even without the trace DLL.

### ARLens_GetEnabled (0x100013C0)

1. Sets `*enabled` to 0.
2. `BingConfigurationClient_GetBrowserLocaleConfiguration(&config)` returns a COM-like configuration object. On failure, the error is traced (propagation, line 32) and returned.
3. Reads the two booleans `L"SearchEnabled"` and `L"VisionServicesEnabled"` with the method +0x14 of the object (`this, LPCWSTR name, bool *value`, returns an HRESULT). A failure is only traced (ignored error, lines 47 and 53).
4. If both reads succeed, `*enabled` = `SearchEnabled` and `VisionServicesEnabled`.
5. Releases the object (method +0x08) and returns `S_OK`.

A failure to read a flag therefore gives `S_OK` with `*enabled` = 0: the caller sees a disabled lens, not an error.

### ARLens_Launch (0x10001494)

Calls `NavigationLaunchSession(task, L"app://5B04B775-356B-4AA0-AAF8-6491FFEA5685/ARLens", NULL, 0, NULL)`: no data and no session instance name. Returns `S_OK`, or the error after tracing it (origination, line 68). It doesn't check that the lens is enabled.

### Traces

There's no ETW provider in the DLL. The traces go through `RealWorldTrace.dll`, whose module handle (0x10002210) and functions are resolved on first use and kept in global variables. If the DLL or a function is missing, the trace is skipped and the HRESULT is unchanged. The library is never freed.

| Function of RealWorldTrace.dll | Pointer | Called by | Use |
|--------------------------------|---------|-----------|-----|
| `ZTraceInit` | 0x10002214 | `DllMain` | Start, with the ANSI string `*** starting ztrace:src\realworld\dev\ar\arlensdll\dllmain.cpp***` |
| `ZTraceClose` | 0x1000221C | `DllMain` | End |
| `ZTraceReportIgnoreC` | 0x10002208 | `sub_100014C4` | Error ignored by `ARLens_GetEnabled` |
| `ZTraceReportPropagationC` | 0x10002218 | `sub_10001594` | Error returned by `ARLens_GetEnabled` |
| `ZTraceReportOriginationC` | 0x10002220 | `sub_10001528` | Error returned by `ARLens_Launch` |

The three `ZTraceReport*C` functions take the return address of the export, the HRESULT, the name of the export (ANSI), the source line and -1 (?). The HRESULT returned by `ZTraceReportPropagationC` and `ZTraceReportOriginationC` is the one returned by the export.
