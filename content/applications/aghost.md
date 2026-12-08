## AgHost.exe

The host process of the Silverlight applications packaged as AppX (Silverlight 8.1) ?: it makes such an application look like a modern (`CoreApplication`) application to the system.  
`AgHost.exe` is a small adapter (32 768 bytes, 98 functions, PDB name `aghost.pdb`). It implements a WinRT view (`AgHost.FrameworkView`) and translates the events of the modern application model (activation, suspension, resume) into calls on a *task instance* of the phone execution model, done by [AgHostSvcs.dll](../libraries/aghostsvcs.md). It contains no code that loads or runs the application itself.  
Related binary not analysed here: `TaskHostCore.dll` (the task host framework, also used by [HeadlessHost.exe](./headlesshost.md)). The Silverlight engine that displays the application is [AGCore.dll](../libraries/agcore.md), hosted by `NPCtrl.dll`.

Location on the phone: `C:\Windows\System32\AgHost.exe` (path found in [pacmanserver.dll](../libraries/pacmanserver.md))  

### Imports

| DLL | Functions |
|-----|-----------|
| [AgHostSvcs.dll](../libraries/aghostsvcs.md) | `EmSetTaskInstanceApplicationUri`, `EmSetTaskInstanceNavigationPage`, `EmSetTaskInstanceArguments`, `EmStartTaskInstance`, `EmPauseTaskInstance`, `EmResumeTaskInstance`, `OnModernContractActivation` |
| TaskHostCore.dll | `ThInitialize`, `ThUninitialize` |
| api-ms-win-core-winrt-l1-1-0.dll | `RoInitialize`, `RoUninitialize`, `RoGetActivationFactory` |
| api-ms-win-core-winrt-string-l1-1-0.dll | `WindowsCreateString`, `WindowsCreateStringReference`, `WindowsDeleteString`, `WindowsConcatString`, `WindowsGetStringRawBuffer` |
| api-ms-win-core-winrt-error-l1-1-1.dll | `RoOriginateError` |
| api-ms-win-core-com-l1-1-1.dll | `CoCreateInstance`, `CoMarshalInterface`, `CoTaskMemAlloc`, `CoTaskMemFree` |
| api-ms-win-appmodel-runtime-l1-1-1.dll | `GetCurrentPackageFamilyName` |
| api-ms-win-shcore-stream-l1-1-0.dll | `SHCreateMemStream`, `IStream_Size`, `IStream_Read`, `IStream_Reset` |
| OLEAUT32.dll | `SysAllocString`, `SysFreeString` |
| api-ms-win-eventing-provider-l1-1-0.dll | `EventRegister`, `EventUnregister`, `EventWrite` |
| api-ms-win-core-errorhandling-l1-1-2.dll | `RaiseException`, `SetUnhandledExceptionFilter`, `UnhandledExceptionFilter` |
| api-ms-win-core-processthreads-l1-1-2.dll | `GetCurrentProcess`, `TerminateProcess` |
| api-ms-win-core-synch-l1-2-0.dll | `Sleep` |
| api-ms-win-core-libraryloader-l1-2-0.dll | `GetModuleHandleA` |
| api-ms-win-core-rtlsupport-l1-2-0.dll | `RtlCaptureContext`, `RtlLookupFunctionEntry`, `RtlVirtualUnwind` |
| msvcrt.dll | CRT startup, `??2@YAPAXI@Z`, `??3@YAXPAX@Z`, `_purecall`, `__CxxFrameHandler3`, `wcslen`, `memset` |

The last five rows are CRT startup and `/GS` code, except `RaiseException` (WRL string helper). There are no exports other than the entry point.

### Dependencies

| File | How | Use |
|------|-----|-----|
| PacMan server [pacmanserver.dll](../libraries/pacmanserver.md#com-server), CLSID `{B9E511FC-E364-497A-A121-B7B3612CEDCE}` (`CLSID_PMSvc`) | `CoCreateInstance(CLSCTX_ALL (0x17), {D83400E1-A7A6-4990-9B84-10490AFF2063})` (`IPMEnumerationManager2`) | Default task of the application ([Application lookup](#application-lookup)) |
| Implementation of `Windows.ApplicationModel.Core.CoreApplication` (DLL ?) | `RoGetActivationFactory`, `ICoreApplication` `{0AACF7A4-5E1D-49DF-8034-FB6A68BC5ED1}` | Run the view, receive the application events |

There is no `LoadLibrary`, `CreateProcess`, registry or file API in the binary.

### Parameters

The command line isn't used: `wmain` (`sub_10018CC`, 0x10018CC) ignores `argc` / `argv`. The application to run is the package of the process (`GetCurrentPackageFamilyName`), and the launch arguments arrive with the [Activated](#activated) event.

`wmain` registers the [ETW](#etw) provider, calls `RoInitialize(RO_INIT_MULTITHREADED)`, gets `ICoreApplication`, creates the `AgHost.FrameworkViewSource` object (`sub_10019A8`) and calls `ICoreApplication::Run` with it, which lasts as long as the application.

| Exit code | Meaning |
|---|---|
| 0 | `ICoreApplication::Run` succeeded |
| 1 | `RoInitialize`, `RoGetActivationFactory`, the creation of the view source or `Run` returned a failure HRESULT |

### WinRT classes

Both are created directly by AgHost.exe and can't be activated from outside.

| Class | Interface | Use |
|-------|-----------|-----|
| `AgHost.FrameworkViewSource` | `IFrameworkViewSource` `{CD770614-65C4-426C-9494-34FC43554862}` | `CreateView` (`sub_100314C`): creates the view and does the [Application lookup](#application-lookup) |
| `AgHost.FrameworkView` | `IFrameworkView` `{FAAB5CD0-8924-45AC-AD0F-A08FAE5D0324}` | [View methods](#view-methods) |

`AgHost.FrameworkView` object (0x48 bytes):

| Offset | Size | Value | Comment |
|--------|------|-------|---------|
| 0x00 | 4 | vtable 0x10016E8 | `IFrameworkView` |
| 0x04 | 4 | vtable 0x10016D8 | `IWeakReferenceSource` |
| 0x08 | 4 | 0 | ? |
| 0x0C | 4 | pointer | WRL weak reference (holds the reference count) |
| 0x10 | 4 | pointer | `ICoreApplicationView` |
| 0x14 | 4 | pointer | `ICoreWindow` |
| 0x18 | 4 | task instance | First parameter of all the `Em…` functions and of `OnModernContractActivation` (0 until `SetWindow`, and after `Exiting`) |
| 0x1C | 4 | `HSTRING` | Application URI (first string of the invocation info of the default task) |
| 0x20 | 4 | `HSTRING` | Navigation page of the default task |
| 0x28 | 8 | token | `Activated` event |
| 0x30 | 8 | token | `Exiting` event |
| 0x38 | 8 | token | `Resuming` event |
| 0x40 | 8 | token | `Suspending` event |

### Application lookup

Done by `sub_1001E54` when the view is created. A failure makes `CreateView` fail. The method indices are those of [PacManClient.dll](../libraries/pacmanclient.md):

1. `CoCreateInstance(CLSID_PMSvc)` → `IPMEnumerationManager2`.
2. `GetCurrentPackageFamilyName` (buffer of 64 characters).
3. `IPMEnumerationManager2` method 5 with the package family name → enumerator of the applications of the package; only its first `IPMApplicationInfo` is used.
4. `IPMApplicationInfo` method 3 (product ID) and method 6 (a `BSTR`, the ID of the default task).
5. QueryInterface `IPMEnumerationManager` `{698D57C2-292D-4CF3-B73C-D95A6922ED9A}`, method 11 (product ID, task ID) → `IPMTaskInfo`.
6. `IPMTaskInfo` method 10 (invocation info ?): the first string is stored as the application URI (+0x1C), the second one is discarded.
7. `IPMTaskInfo` method 5 (navigation page): stored at +0x20.

A NULL string in steps 6 or 7 gives `E_POINTER`.

### View methods

| Method | Function | Use |
|--------|----------|-----|
| `Initialize` | `sub_10020CC` | Registers the events: `ICoreApplicationView::Activated`, `ICoreApplicationExit::Exiting` (`{CF86461D-261E-4B72-9ACD-44ED2ACE6A29}`), `ICoreApplication::Resuming` and `Suspending`; then `ThInitialize(2)` ([HeadlessHost.exe](./headlesshost.md) passes 1, the background tasks of [AgHostSvcs.dll](../libraries/aghostsvcs.md) pass 3) |
| `SetWindow` | `sub_1002358` | Gets the task instance (+0x18) from the `CoreWindow` (see below), then `ICoreWindow::Activate` |
| `Load` | `sub_100247C` | `EmSetTaskInstanceNavigationPage(taskInstance, navigation page)`; the entry point parameter is ignored |
| `Run` | `sub_10024C4` | `ICoreWindow::Dispatcher`, `ProcessEvents(CoreProcessEventsOption_ProcessUntilQuit)` |
| `Uninitialize` | `sub_100252C` | `ThUninitialize`, removes the events and releases the window and the view |

`SetWindow` finds the task instance with two undocumented interfaces: QueryInterface `{0764019B-52C1-41F9-B6F2-9CC205973692}` on the `CoreWindow`, method at +0x18 of its vtable → object, QueryInterface `{4A3AACF9-EBAC-4103-AB27-706D1E14FC96}` on this object, method at +0x0C → value stored at +0x18. The first object is the navigation window created by `TaskHostCore!ThCreateNavigationWindow`, attached to the `CoreWindow` by the [CoreWindow factory](../libraries/aghostsvcs.md#corewindow-factory) of AgHostSvcs.dll, which also creates the task instance; the value is its identifier.

### Events

#### Activated

`sub_1002694`. Two values of `IActivatedEventArgs` are used: `Kind` and `PreviousExecutionState`.

First, `Kind` selects how the arguments are given to the task instance:

| `Kind` | Action |
|--------|--------|
| 0 (`Launch`) | `sub_10027A4`: `EmSetTaskInstanceApplicationUri(taskInstance, application URI + ILaunchActivatedEventArgs::Arguments)`, the two strings being simply concatenated |
| 2 (`ShareTarget`), 5 (`FileOpenPicker`), 6 (`FileSavePicker`), 7 (`CachedFileUpdater`), 13 (`AppointmentsProvider` ?), 1002 (`PickFileContinuation`), 1003 (`PickSaveFileContinuation`), 1004 (`PickFolderContinuation`), 1005 (`WebAuthenticationBrokerContinuation`) | `sub_100285C`: `EmSetTaskInstanceApplicationUri(taskInstance, application URI)`, then passes the [marshalled event arguments](#marshalled-event-arguments) |
| other, including 3 (`File`) and 4 (`Protocol`) | `E_UNEXPECTED` (0x8000FFFF), the task instance isn't started |

Then `PreviousExecutionState` selects the transition:

| `PreviousExecutionState` | Action |
|--------------------------|--------|
| 0 (`NotRunning`), 4 (`ClosedByUser`) | `EmStartTaskInstance(taskInstance)` |
| 1 (`Running`), 2 (`Suspended`) | `OnModernContractActivation(taskInstance)` if `Kind` isn't `Launch`, nothing otherwise |
| 3 (`Terminated`) | `EmResumeTaskInstance(taskInstance)`, then `OnModernContractActivation(taskInstance)` if `Kind` isn't `Launch` (called even if the resume failed) |
| other | `E_UNEXPECTED` |

#### Marshalled event arguments

For the contract activations, the event arguments object itself is made available to the task instance (`sub_100285C`):

1. `CoMarshalInterface` of its `IInspectable` interface in a memory stream (`SHCreateMemStream`), with `MSHCTX_INPROC` (3) and `MSHLFLAGS_TABLESTRONG` (1): the object can only be unmarshalled inside the AgHost.exe process, and several times.
2. The stream is copied in a buffer allocated by `CoTaskMemAlloc`.
3. `EmSetTaskInstanceArguments(taskInstance, size, buffer)`. On success, the buffer isn't freed by AgHost.exe (it belongs to [AgHostSvcs.dll](../libraries/aghostsvcs.md)).

#### Suspending, Resuming, Exiting

| Event | Function | Action |
|-------|----------|--------|
| `Suspending` | `sub_10029F0` | `EmPauseTaskInstance(taskInstance)`, `E_INVALIDARG` is considered as a success. No deferral is requested |
| `Resuming` | `sub_10029A0` | `EmSetTaskInstanceArguments(taskInstance, 0, NULL)`, then `EmResumeTaskInstance(taskInstance)` |
| `Exiting` | `sub_1002770` | Clears the task instance (+0x18) |

`Suspending` and `Resuming` do nothing if there is no task instance.

### ETW

Provider `{3C42000F-CC27-48C3-A005-48F6E38B131F}`, shared with [pacmanserver.dll](../libraries/pacmanserver.md) and [TH.exe](./th.md). All the events have the level 4 (information) and are written at the end of the function, with its HRESULT:

| Event | Keyword | Function | Data |
|-------|---------|----------|------|
| 8100 (0x1FA4) | 0xA00000 | `Initialize` | HRESULT |
| 8101 (0x1FA5) | 0xA00000 | `SetWindow` | HRESULT |
| 8102 (0x1FA6) | 0xA00000 | `Load` | HRESULT |
| 8103 (0x1FA7) | 0xA00000 | `Run` | HRESULT |
| 8104 (0x1FA8) | 0xA00000 | `Uninitialize` | HRESULT |
| 8105 (0x1FA9) | 0xA20000 | `Activated` | `PreviousExecutionState`, `Kind`, HRESULT |
| 8106 (0x1FAA) | 0xA20000 | `Exiting` | HRESULT (always 0) |
| 8107 (0x1FAB) | 0xA20000 | `Resuming` | HRESULT |
| 8108 (0x1FAC) | 0xA20000 | `Suspending` | HRESULT |
