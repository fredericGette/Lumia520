## RotationTool.exe

Test tool that simulates a rotation of the phone: it injects a device orientation change, or resets the cached landscape orientation, from the command line.  
`RotationTool.exe` is a Microsoft internal console tool (28 672 bytes, 26 functions, PDB `rotationtool.pdb`, no symbols). It contains no rotation logic: it connects to the CoreMessaging endpoint `System\TestRotationManager` and calls two methods of its interface. The server of that endpoint (the rotation manager of the shell, whose regular endpoint `System\RotationManager` is used by [MobileUI.exe](./mobileui.md#coremessaging-endpoints) and [UIXRender.dll](../libraries/uixrender.md)) wasn't analysed.  

Location on the phone: ? (not found in the phone image; probably deployed like [TestNavigationApi.exe](./testnavigationapi.md) in `C:\Data\Test\bin\` ?)  

### Imports

| DLL | Functions |
|-----|-----------|
| CoreMessaging | `CoreUICreate` |
| CoreUIComponents | `CoreUIFactoryCreate` |
| msvcrt | `printf`, `_wcsicmp`, `??2@YAPAXI@Z` (`operator new`), `??3@YAXPAX@Z` (`operator delete`), `memcmp`, `__wgetmainargs`, `_initterm`, `_amsg_exit`, `_exit`, `_cexit`, `exit`, `__set_app_type`, `__setusermatherr`, `_fmode`, `_commode`, `_XcptFilter`, `__C_specific_handler`, `?terminate@@YAXXZ` |
| api-ms-win-core-synch-l1-2-0 | `Sleep` |
| api-ms-win-core-errorhandling-l1-1-2 | `UnhandledExceptionFilter`, `SetUnhandledExceptionFilter` |
| api-ms-win-core-libraryloader-l1-2-0 | `GetModuleHandleA` |
| api-ms-win-core-processthreads-l1-1-2 | `GetCurrentProcess`, `TerminateProcess` |
| api-ms-win-core-rtlsupport-l1-2-0 | `RtlCaptureContext`, `RtlVirtualUnwind`, `RtlLookupFunctionEntry` |

Except `CoreUICreate`, `CoreUIFactoryCreate`, `printf`, `_wcsicmp`, `operator new` / `delete` and `memcmp` (used by `QueryInterface`), the imports are the Visual C++ console CRT startup and `/GS` security cookie code. There are no exports.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| Server of `System\TestRotationManager` (? process) | `CoreUIFactoryCreate`, factory method 5 (CoreMessaging) | Test rotation manager, interface `{227765B0-CD12-4D41-B785-2115F0325225}`, see [Connection](#connection) |

No DLL is loaded at run time, and no process, COM server, file, registry value or device is used.

### Parameters

`wmain` (`sub_1001504`, 0x1001504) compares the arguments with `_wcsicmp` (case is ignored). Any other command line (no argument, unknown command, `Inject` without or with an unknown orientation) prints the usage text and exits without connecting:

```
Usage: RotationTool [Command] [Parameters]

    Command:     Inject [Orientation/Angles] | Reset

    Orientation: PortraitUp, LandscapeLeft, PortraitDown, LandscapeRight
    Angles:      0, 90, 180, 270
```

| Command line | Usage | Exit code |
|---|---|---|
| `RotationTool Inject PortraitUp` or `RotationTool Inject 0` | Orientation 1 passed to `SetCurrentDeviceOrientation` (method 8, see [Connection](#connection)); prints `Injecting an orientation change event: 1` | 0 |
| `RotationTool Inject LandscapeLeft` or `RotationTool Inject 90` | Orientation 2 | 0 |
| `RotationTool Inject PortraitDown` or `RotationTool Inject 180` | Orientation 4 | 0 |
| `RotationTool Inject LandscapeRight` or `RotationTool Inject 270` | Orientation 8 | 0 |
| `RotationTool Reset` | `ResetLastLandscapeOrientation` (method 9), prints `Resetting cached landscape orientation value`, then also injects orientation 1 (`PortraitUp`) like `Inject PortraitUp` | 0 |

Extra arguments are ignored. The exit code is always 0: the failures of the two methods only print `ERROR: Failed in SetCurrentDeviceOrientation()` / `ERROR: Failed in ResetLastLandscapeOrientation()`. The orientation values are flags (1, 2, 4, 8), same values as `DisplayOrientations` `Landscape`, `Portrait`, `LandscapeFlipped`, `PortraitFlipped`, but here relative to the portrait phone ?. The method names come from the error strings.

### Connection

After parsing, `wmain`:

1. `CoreUICreate(&g_coreUI)` (global 0x1002230), then creates the [listener object](#listener-object).
2. `CoreUIFactoryCreate(&factory)`, factory method 3 (+0x0C) with `{227765B0-CD12-4D41-B785-2115F0325225}` (description of the interface ?), factory method 5 (+0x14) opens the message proxy `L"System\\TestRotationManager"` (listener +0x08).
3. Proxy method 7 (+0x1C) registers the listener as connection listener; `QueryInterface` `{227765B0-…}` on the proxy gives the test rotation manager (listener +0x0C). The factory is released.
4. Stores the command (+0x10) and the orientation (+0x14), then runs the CoreMessaging loop (`CoreUICreate` object method 30, +0x78).

Any failed HRESULT in steps 2–3 is a crash on purpose (write to address 0).

The listener's `OnConnected` (`sub_1001474`, slot 3) does the work when the connection is up: for `Reset`, method 9 (+0x24) of the test rotation manager with no argument; then (both commands) method 8 (+0x20) with the orientation. It then ends the loop (`CoreUICreate` object method 31, +0x7C). Slots 4 and 5 (`sub_10014F8`) do nothing and return 0, so if the server never connects the tool waits forever.

At the end the listener is unregistered (proxy method 8, +0x20), the proxy, the rotation manager, the listener and the `CoreUICreate` object are released.

### Listener object

24 bytes, `operator new`.

| Offset | Size | Value | Comment |
|--------|------|-------|---------|
| 0x00 | 4 | vtable 0x10012F8 | `IUnknown` (`QueryInterface` `sub_100142C` accepts `IUnknown` and `{01863EA3-981D-4590-9F5D-4D4A6A42E6B5}`), connection listener `{01863EA3-…}`: `OnConnected` (`sub_1001474`), `OnDisconnected` and slot 5 (`sub_10014F8`, empty) |
| 0x04 | 4 | 1 | References |
| 0x08 | 4 | | Message proxy of `System\TestRotationManager` |
| 0x0C | 4 | | Test rotation manager `{227765B0-CD12-4D41-B785-2115F0325225}` |
| 0x10 | 4 | 0 / 1 | Command: 0 `Inject`, 1 `Reset` |
| 0x14 | 4 | 1, 2, 4, 8 | Orientation |
