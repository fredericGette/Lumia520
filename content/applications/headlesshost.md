## HeadlessHost.exe

The host process of the headless (UI-less) tasks of the applications: background tasks / background workers ?.  
`HeadlessHost.exe` is only a small launcher (24 576 bytes, 24 functions, PDB name `headlesshost.pdb`): it has no logic of its own. It initialises the task host framework of `TaskHostCore.dll`, runs it, and uninitialises it; everything else (which task to run, how it's loaded, how it communicates with the execution manager) is done inside `TaskHostCore.dll`.  
Related binaries not analysed here: `TaskHostCore.dll` (the task host framework), `TaskHost.exe` (the host of the phone applications with UI ?), `TaskHostSvcs.dll`, `Microsoft-WindowsPhone-TaskHostProvider.dll`. The processes appear as children of the `svchost.exe -k WPTCBCritical` host of [TaskSchedulerSvc.dll](../libraries/taskschedulersvc.md), which starts the background workers through [EMSVCS](../libraries/emsvcs.md#createbackgroundworkermanager-0x100040b8)`!CreateBackgroundWorkerManager`.

Location on the phone: `C:\Windows\System32\HeadlessHost.exe` ?  

### Imports

| DLL | Functions |
|-----|-----------|
| TaskHostCore.dll | `ThInitialize`, `ThRun`, `ThUninitialize` |
| msvcrt.dll | `__wgetmainargs`, `_initterm`, `_amsg_exit`, `_exit`, `_cexit`, `exit`, `__set_app_type`, `__setusermatherr`, `_fmode`, `_commode`, `_XcptFilter`, `__C_specific_handler`, `??3@YAXPAX@Z`, `?terminate@@YAXXZ` |
| api-ms-win-core-processthreads-l1-1-2.dll | `GetCurrentProcess`, `TerminateProcess` |
| api-ms-win-core-synch-l1-2-0.dll | `Sleep` |
| api-ms-win-core-errorhandling-l1-1-2.dll | `SetUnhandledExceptionFilter`, `UnhandledExceptionFilter` |
| api-ms-win-core-libraryloader-l1-2-0.dll | `GetModuleHandleA` |
| api-ms-win-core-rtlsupport-l1-2-0.dll | `RtlCaptureContext`, `RtlLookupFunctionEntry`, `RtlVirtualUnwind` |

Everything except the three `TaskHostCore.dll` functions is the standard Visual C++ CRT startup (console `wmain` startup, `__wgetmainargs`) and `/GS` security cookie code. There are no exports.

### Dependencies

No file other than the static imports is used directly: there is no `LoadLibrary`, `CreateProcess`, `CoCreateInstance`, registry or file API in the binary, and no string other than the import names and the PDB name. The task code that the process runs is loaded by `TaskHostCore.dll` (not analysed).

### Parameters

The command line isn't read by HeadlessHost.exe: `wmain` (`sub_100113C`, 0x100113C) receives `argc` / `argv` / `envp` from the CRT but doesn't use them, and `ThRun` takes no parameter. `TaskHostCore.dll` may read the command line itself (`GetCommandLineW` ?, not verified).

`wmain`:

1. `ThInitialize(1)`: the meaning of the value 1 isn't known (host type "headless" ?; [AgHost.exe](./aghost.md#view-methods) passes 2, the background tasks of [AgHostSvcs.dll](../libraries/aghostsvcs.md) pass 3).
2. If it fails (HRESULT < 0): exit code 1, `ThRun` and `ThUninitialize` aren't called.
3. `ThRun()`: runs the task host until the end of the task; its HRESULT is kept.
4. `ThUninitialize()`.
5. Exit code 0 if `ThRun` succeeded (HRESULT ≥ 0), 1 otherwise.

| Exit code | Meaning |
|---|---|
| 0 | `ThInitialize` and `ThRun` succeeded |
| 1 | `ThInitialize` or `ThRun` returned a failure HRESULT |
