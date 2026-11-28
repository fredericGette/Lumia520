## wpsaver.exe

A console test tool that drives the `saver.sys` driver (device `\\.\SAVER`): it makes the driver allocate memory, or crash the phone on purpose.  
`wpsaver.exe` is a very small program (28 392 bytes with its test signature `CN=Windows Phone Buildlab`): `wmain` parses the command line and sends one IOCTL to `\\.\SAVER`. It calls itself `saver` in its usage text. `saver.sys` wasn't available, so what the driver does is only seen from the client side; from the strings it looks like a memory-pressure / crash-dump test driver ?.  
[CompServer.dll](../libraries/compserver.md#forced-crash) sends the same crash IOCTL when the GPU can't be initialised.

Location on the phone: ?  

### Imports

| DLL | Functions |
|-----|-----------|
| api-ms-win-core-file-l1-2-1.dll | `CreateFileW` |
| api-ms-win-core-io-l1-1-1.dll | `DeviceIoControl` |
| api-ms-win-core-handle-l1-1-0.dll | `CloseHandle` |
| api-ms-win-core-errorhandling-l1-1-2.dll | `GetLastError`, `SetUnhandledExceptionFilter`, `UnhandledExceptionFilter` |
| msvcrt.dll | `printf`, `_wcsicmp`, `_wtoi`, `memset`, `__wgetmainargs`, `_initterm`, `exit`, `_exit`, `_cexit`, `_amsg_exit`, `_XcptFilter`, `__C_specific_handler`, `__set_app_type`, `__setusermatherr`, `_fmode`, `_commode`, `?terminate@@YAXXZ` |
| api-ms-win-core-synch-l1-2-0.dll | `Sleep` |
| api-ms-win-core-libraryloader-l1-2-0.dll | `GetModuleHandleA` |
| api-ms-win-core-processthreads-l1-1-2.dll | `GetCurrentProcess`, `TerminateProcess` |
| api-ms-win-core-rtlsupport-l1-2-0.dll | `RtlCaptureContext`, `RtlLookupFunctionEntry`, `RtlVirtualUnwind` |

Everything except `CreateFileW`, `DeviceIoControl`, `CloseHandle`, `GetLastError`, `printf`, `_wcsicmp`, `_wtoi` and `memset` is the standard Visual C++ CRT startup and `/GS` security cookie code. There are no exports and no resources.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| `saver.sys` (`\\.\SAVER`) | `CreateFileW`, `DeviceIoControl` | Driver that does the allocation / crash, see [Devices and IOCTLs](#devices-and-ioctls). Not part of a retail image ?: without it the tool prints `... Error 2` |

### Parameters

`wmain` (`sub_10013E8`, 0x10013E8; IDA doesn't decompile it) compares `argv[1]` with `_wcsicmp` (case-insensitive, only `-`, not `/`). Anything else, including no argument or a wrong argument count, prints the usage text (`Usage: saver -setblock <bytes>` / `saver -setMDL <bytes>` / `saver -crashsystem`, `sub_10013B4`, 0x10013B4) and exits with 1.

| Command line | Usage | Exit code |
|---|---|---|
| `wpsaver.exe -setblock <bytes>` | Sends [IOCTL 0xCFC42000](#ioctl-0xcfc42000--allocate) with type 1 (block). `<bytes>` is parsed with `_wtoi` (decimal, signed 32-bit, 0 if not a number, not checked) | driver response, see below |
| `wpsaver.exe -setMDL <bytes>` | Same with type 2 (MDL) | driver response |
| `wpsaver.exe -crashsystem` | Must be alone. Sends [IOCTL 0xCFC42004](#ioctl-0xcfc42004--crash): the phone bug checks ? | driver response (if it returns) |

`\\.\SAVER` is opened with `GENERIC_READ | GENERIC_WRITE`, no sharing, `OPEN_EXISTING`, synchronous. The 4-byte output of the driver gives the result:

| Case | Message | Exit code |
|---|---|---|
| `CreateFileW` fails | `saver.sys driver is not loaded or could not be accessed. Error %d` | 1 |
| `DeviceIoControl` returns FALSE | `DeviceIoControl failed (or pending..?). Error %x` | `GetLastError()` |
| Returned size ≠ 4 | `Failed to read response from driver (response:%d) [dwBytesReturned=%d, expected:%d]` (`response` is always printed as the constant 0) | 1 |
| Response 0 | `Saver allocation has succeeded.` (no newline) | 0 |
| Response 1 | `Saver.sys (driver) has encountered an unexpected error.` | 1 |
| Response 2 | `Saver allocation has failed.` | 2 |
| Other response | `Unexpected response from Saver.sys (driver) (0x%8.8lx).` | 1 |

The same messages ("allocation") are used for `-crashsystem`. If `CreateFileW` fails but `GetLastError()` returns 0, the tool goes on with `INVALID_HANDLE_VALUE` and `DeviceIoControl` fails.

### Devices and IOCTLs

#### IOCTL 0xCFC42000 – Allocate

| Property | Value |
|----------|-------|
| Device | 0xCFC4 |
| Function | 0x800 |
| Access | FILE_ANY_ACCESS |
| Method | METHOD_BUFFERED |

Input (8 bytes):

| Offset | Size | Value | Comment |
|--------|------|-------|---------|
| 0x00 | 4 | 1 / 2 | Allocation type: 1 = block (`-setblock`), 2 = MDL (`-setMDL`) |
| 0x04 | 4 | `<bytes>` | Number of bytes (`_wtoi`, signed) |

Output (4 bytes): `ULONG` result, 0 = success, 1 = driver error, 2 = allocation failed.

Whether a second call adds to, replaces or frees (`0`) the previous allocation is decided by the driver (unknown).

#### IOCTL 0xCFC42004 – Crash

| Property | Value |
|----------|-------|
| Device | 0xCFC4 |
| Function | 0x801 |
| Access | FILE_ANY_ACCESS |
| Method | METHOD_BUFFERED |

Input (20 bytes, `memset` to 0 then the first field set):

| Offset | Size | Value | Comment |
|--------|------|-------|---------|
| 0x00 | 4 | 0xDEADDEAD | Bug check code ? (`MANUALLY_INITIATED_CRASH1`) |
| 0x04 | 0x10 | 0 | Bug check parameters 1…4 ? |

Output: 4 bytes, same values as above (only seen if the driver returns). [CompServer.dll](../libraries/compserver.md#forced-crash) sends the same IOCTL with code 0x1000F008 and the process id, thread id and HRESULT in the next fields, and no output buffer: the layout code + 4 parameters (like `KeBugCheckEx`) fits both callers.
