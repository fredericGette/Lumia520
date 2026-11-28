## wpshutdown.exe

A console tool that shuts down or restarts the phone.  
`wpshutdown.exe` is a very small program (24 576 bytes): `wmain` parses one option and calls `Shell_RequestShutdown` of [ShellChromeAPI.dll](../libraries/shellchromeapi.md), which forwards the request to the shell (`Shell_RequestShutdownEx`, RPC 60). The shutdown itself is done by the shell.

Location on the phone: ?  

### Imports

| DLL | Functions |
|-----|-----------|
| [ShellChromeAPI.dll](../libraries/shellchromeapi.md) | `Shell_RequestShutdown` |
| api-ms-win-core-crt-l2-1-0.dll | `wprintf`, `_initterm`, `_initterm_e`, `exit`, `__wgetmainargs` |
| api-ms-win-core-processthreads-l1-1-2.dll | `GetCurrentProcess`, `TerminateProcess` |
| api-ms-win-core-errorhandling-l1-1-2.dll | `SetUnhandledExceptionFilter`, `UnhandledExceptionFilter` |
| api-ms-win-core-rtlsupport-l1-2-0.dll | `RtlCaptureContext`, `RtlLookupFunctionEntry`, `RtlVirtualUnwind` |

Everything except `Shell_RequestShutdown` and `wprintf` is the standard CRT startup and `/GS` security cookie code. There are no exports, no resources, and no strings other than the messages below.

### Parameters

`wmain` (0x10012B0) accepts exactly one argument of exactly 2 characters: `-` or `/` followed by the option letter (case-insensitive). It prints the request it sends, then calls `Shell_RequestShutdown`; its return value is ignored.

| Command line | Usage | Exit code |
|---|---|---|
| `wpshutdown.exe -r` | Prints `Shell_RequestShutdown(SHELL_REBOOT_REQUEST)` and calls `Shell_RequestShutdown(1)`: restart | 0 |
| `wpshutdown.exe -s` | Prints `Shell_RequestShutdown(SHELL_SHUTDOWN_REQUEST)` and calls `Shell_RequestShutdown(2)`: shutdown | 0 |
| anything else (no argument, several arguments, other option) | Prints `Usage:` / `  -r: Full shutdown and restart the computer.` / `  -s: Shutdown the computer.` | 0 |

The names `SHELL_REBOOT_REQUEST` (1) and `SHELL_SHUTDOWN_REQUEST` (2) come from the printed messages. The same value 1 is used for a restart by [npetsec.dll](../libraries/npetsec.md) (reboot method 2).

The binary does no privilege check of its own; the shell checks the caller (`ID_CAP_BUILTIN_SHUTDOWN` for RPC 60, see [ShellChrome.dll](../libraries/shellchrome.md)).
