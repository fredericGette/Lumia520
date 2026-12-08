## AgHostSvcs.dll

The execution model library of the Silverlight applications packaged as AppX (Silverlight 8.1) ?: it keeps the *task instances* of the host process and drives their life cycle (start, pause, resume, cancel, completion).  
`AgHostSvcs.dll` (75 360 bytes, 396 functions, PDB name `aghostsvcs.pdb`) replaces the phone execution manager inside a modern application process. It doesn't talk to the execution manager at all: the state is local to the process, in one global object created by [InitializeEmClientEx](#initializeemclientex-0x10002a90). The requests come from [AgHost.exe](../applications/aghost.md) (foreground) or from the WinRT background task classes of the DLL itself (background, in `BackgroundTaskHost.exe`), and are forwarded to callbacks of the task host framework. The DLL is also a COM server: it creates the window of the application ([CoreWindow factory](#corewindow-factory)) and carries the parameters of the background tasks ([Background event details](#background-event-details)).  
Used by [AgHost.exe](../applications/aghost.md) (the `Em…` functions and `OnModernContractActivation`). The other exports (`InitializeEmClientEx`, `Task…`, `Register…Callback`) are meant for the task host framework (`TaskHostCore.dll` ?, not analysed).

Location on the phone: `C:\Windows\System32\AgHostSvcs.dll` ? (the name is next to the path of `aghost.exe` in [pacmanserver.dll](./pacmanserver.md))  

### Imports

| DLL | Functions |
|-----|-----------|
| TaskHostCore.dll (delay-load) | `ThInitialize`, `ThCreateNavigationWindow` |
| PhoneBrokerClient.dll | `CreatePhoneBrokerClientLegacyPublic` |
| api-ms-win-appmodel-runtime-l1-1-1.dll | `GetCurrentApplicationUserModelId`, `ParseApplicationUserModelId` |
| api-ms-win-appmodel-state-l1-1-1.dll | `OpenState`, `GetStateFolder`, `CloseState` |
| api-ms-win-core-com-l1-1-1.dll | `CoCreateInstance`, `CoGetStdMarshalEx`, `CoReleaseMarshalData`, `CoCreateFreeThreadedMarshaler`, `CoGetMalloc`, `CoTaskMemAlloc`, `CoTaskMemFree`, `IIDFromString` |
| api-ms-win-core-winrt-l1-1-0.dll | `RoGetActivationFactory` |
| api-ms-win-core-winrt-string-l1-1-0.dll | `WindowsCreateString`, `WindowsCreateStringReference`, `WindowsGetStringRawBuffer`, `WindowsIsStringEmpty`, `WindowsStringHasEmbeddedNull` |
| api-ms-win-core-winrt-error-l1-1-1.dll | `RoOriginateError`, `RoOriginateErrorW` |
| ext-ms-win-rtcore-ntuser-dc-access-l1-1-0.dll (delay-load) | `GetDC`, `ReleaseDC` |
| ext-ms-win-rtcore-gdi-devcaps-l1-1-0.dll (delay-load) | `GetDeviceCaps` |
| api-ms-win-shcore-stream-l1-1-0.dll | `SHCreateMemStream`, `IStream_Read`, `IStream_ReadStr`, `IStream_Reset`, `IStream_Write` |
| api-ms-win-core-path-l1-1-0.dll, api-ms-win-core-file-l1-2-1.dll | `PathCchCombine`, `GetFileAttributesW` |
| OLEAUT32.dll | `SysAllocString`, `SysFreeString` |
| api-ms-win-core-synch-l1-2-0.dll, api-ms-win-core-kernel32-legacy-l1-1-1.dll | SRW locks, critical sections, `CreateEventW`, `SetEvent`, `CreateSemaphoreW`, `ReleaseSemaphore`, `WaitForSingleObject`, `Sleep` |
| api-ms-win-core-handle-l1-1-0.dll | `CloseHandle` |
| api-ms-win-core-libraryloader-l1-2-0.dll | `LoadLibraryExW`, `GetProcAddress`, `DisableThreadLibraryCalls` |
| api-ms-win-eventing-provider-l1-1-0.dll | `EventRegister`, `EventUnregister`, `EventWrite` |
| api-ms-win-core-util-l1-1-0.dll | `EncodePointer`, `DecodePointer` |
| api-ms-win-core-delayload-l1-1-1.dll | `ResolveDelayLoadedAPI`, `DelayLoadFailureHook` |
| api-ms-win-core-errorhandling-l1-1-2.dll | `GetLastError`, `RaiseException`, `SetUnhandledExceptionFilter`, `UnhandledExceptionFilter` |
| api-ms-win-core-processthreads-l1-1-2.dll, api-ms-win-core-rtlsupport-l1-2-0.dll | `GetCurrentProcess`, `TerminateProcess`, `RtlCaptureContext`, `RtlLookupFunctionEntry`, `RtlVirtualUnwind` |
| msvcrt.dll | CRT, `wcsstr`, `_wcsnicmp`, `_vsnwprintf`, … |

The msvcrt, processthreads, rtlsupport and unhandled exception imports are the Visual C++ CRT startup and `/GS` code; `EncodePointer` / `DecodePointer` protect the WRL class factory cache.

### Dependencies

Files used other than the static imports.

| File | How | Use |
|------|-----|-----|
| `TaskHostCore.dll` | delay-load | `ThInitialize(3)` in a background task, `ThCreateNavigationWindow` for the window |
| `windows.ui.dll` | `LoadLibraryExW`, `GetProcAddress` of ordinal 1500 | `PrivateCreateCoreWindow` ? ([CoreWindow factory](#corewindow-factory)) |
| PacMan server [pacmanserver.dll](./pacmanserver.md#com-server), CLSID `{B9E511FC-E364-497A-A121-B7B3612CEDCE}` (`CLSID_PMSvc`) | `CoCreateInstance(CLSCTX_ALL (0x17))`, `IPMEnumerationManager2` and `IPMEnumerationManager` | Description of the application ([Host information](#host-information)) |
| CLSID `{E97D552D-9AE9-46AA-9151-D2DA4BBB5E96}` (DLL ?) | `CoCreateInstance(CLSCTX_INPROC_SERVER, {CA0BB5E4-4374-4898-B1AE-3AA55CCE2FD0})` | [Location tracking](#location-tracking) applications |
| Implementation of `Windows.ApplicationModel.Core.CoreApplication` (DLL ?) | `RoGetActivationFactory`, `ICoreApplicationExit` `{CF86461D-261E-4B72-9ACD-44ED2ACE6A29}` | Exit of the process when the last task instance is completed |
| Implementation of `Windows.System.MemoryManager` (DLL ?) | `RoGetActivationFactory`, `{5C6C279C-D7CA-4779-9188-4057219CE64C}` (`IMemoryManagerStatics`) | `AppMemoryUsageIncreased` event |
| `<install folder>\AppManifest.xaml`, `<install folder>\<application>_manifest.xaml` | `GetFileAttributesW` (existence only) | Silverlight manifest of the application ([Host information](#host-information)) |

`AgHost.exe` and `BackgroundTaskHost.exe` are only names written in the [host information](#host-information): no process is started. The registry isn't used.

### Exports

Except the COM functions, the exports call a method of the global object ([EM client](#em-client-object)) and return an HRESULT. `taskInstance` is a DWORD identifier. Only `GetTaskHostInfo` works before `InitializeEmClientEx` (it returns a structure filled with zeros); the others would crash.

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 13 | `DllCanUnloadNow` | 0x100024DC | none |
| 14 | `DllGetActivationFactory` | 0x1000252C | `HSTRING classId, IActivationFactory **` ([classes](#com-and-winrt-classes)) |
| 15 | `DllGetClassObject` | 0x1000261C | `REFCLSID, REFIID, void **` ([classes](#com-and-winrt-classes)) |
| 16 | `EmPauseTaskInstance` | 0x10002808 | `DWORD taskInstance` |
| 17 | `EmResumeTaskInstance` | 0x10002854 | `DWORD taskInstance` |
| 18 | `EmSetTaskInstanceApplicationUri` | 0x100028EC | `DWORD taskInstance, LPCWSTR uri` |
| 19 | `EmSetTaskInstanceArguments` | 0x1000293C | `DWORD taskInstance, DWORD size, void *buffer` |
| 20 | `EmSetTaskInstanceNavigationPage` | 0x1000298C | `DWORD taskInstance, LPCWSTR page` |
| 21 | `EmStartTaskInstance` | 0x100029DC | `DWORD taskInstance` |
| 29 | `OnModernContractActivation` | 0x100028A0 | `DWORD taskInstance` |
| 25 | `InitializeEmClientEx` | 0x10002A90 | see [InitializeEmClientEx](#initializeemclientex-0x10002a90) |
| 22 | `GetTaskHostInfo` | 0x10002A28 | `BYTE info[0xC7C]` ([Host information](#host-information)) |
| 23 | `GetTaskInstanceIDs` | 0x10002A54 | `DWORD *ids, DWORD *count`; `ids` NULL: only returns the count |
| 24 | `GetTaskInstanceInformation` | 0x10002A70 | `DWORD taskInstance, BYTE info[0x278]` ([Task instance information](#task-instance-information)) |
| 26 | `IsHostPaused` | 0x10002B74 | none; returns a `BOOL`: no running task instance |
| 27 | `NotifyHostError` | 0x10002B9C | `HRESULT`: `TaskCompleted` for every task instance |
| 41 | `TaskCompleted` | 0x10002C28 | `DWORD taskInstance, ?, ?, HRESULT` (parameters 2 and 3 are ignored) |
| 42 | `TaskPaused` | 0x10002D28 | `DWORD taskInstance` |
| 43 | `TaskRunning` | 0x10002D74 | `DWORD taskInstance` |
| 31, 33…36, 38, 39 | `Register…Callback` | 0x10002EAC… | `callback, void *context` ([Host callbacks](#host-callbacks)) |
| 37 | `RegisterReduceMemoryHostCallback` | 0x10002F4C | `callback, void *context, DWORD`; `E_NOTIMPL` if the third parameter is 0 |
| 5…8, 10, 11 | `Deregister…Callback` | 0x10002DC0… | `callback` |
| 9 | `DeregisterReduceMemoryHostCallback` | 0x10002E40 | `callback, DWORD`; `E_NOTIMPL` if the second parameter is 0 |
| 4, 12, 28, 30, 32, 40, 44 | `DeregisterFreezeHostCallback`, `DeregisterResumingTaskCallback`, `OnAgentRequestInvoked`, `RegisterDehydrateHostCallback`, `RegisterFreezeHostCallback`, `RegisterResumingTaskCallback`, `WaitForSiblingsToExit` | 0x10002C1C | Not implemented: the same function, returns `S_OK` |
| 1 | `ExecutionModel::ApplicationUri::APP_URI_PRODUCTID_TASKNAME_SEPARATOR` | 0x1000230C | Data: `L'/'` |
| 2 | `ExecutionModel::ApplicationUri::CCH_APP_URI_PREFIX_LENGTH` | 0x10002308 | Data: 6 (length of `app://`) |
| 3 | `ExecutionModel::ApplicationUri::CCH_PRODUCTID_STR_LENGTH` | 0x10002304 | Data: 36 (length of a GUID without braces) |

### Startup

`DllEntryPoint` (0x1000AB40) is the CRT startup. `DllMain` (`sub_100026B0`) registers the [ETW](#etw) provider and calls `DisableThreadLibraryCalls`; on `DLL_PROCESS_DETACH` (only when caused by `FreeLibrary`) it releases the global object.

### InitializeEmClientEx (0x10002A90)

| Parameter | Type | Comment |
|-----------|------|---------|
| 1 | `void *callbacks[7]` | [Task callbacks](#task-callbacks) (copied) |
| 2 | BYTE | Host type: 1 = background task host, other = foreground |
| 3 | ? | Ignored |
| 4 | `BYTE *` | Receives 1 for a background host, 0 otherwise |
| 5 | `{85A258FC-BDAB-459D-80F1-77B36110349E} **` | Receives the [dispatcher](#background-dispatcher) |

It releases the previous global object, creates a new one (0xE70 bytes, `sub_10006E80`) and initialises it (`sub_10007204`):

1. Copies the callbacks and builds the [host information](#host-information) (`sub_10007C8C`).
2. Subscribes to `MemoryManager.AppMemoryUsageIncreased`. The handler (`sub_100084E0`) reads `AppMemoryUsageLevel` and runs the `ReduceMemoryHost` callbacks if it's 2 (`High`).
3. Background host: creates the dispatcher. Foreground host: the dispatcher returned is the global object itself, with stub methods (no wait handle, `E_NOTIMPL`).

The global pointer (0x1000C35C) is only set if everything succeeded.

#### EM client object

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | vtable 0x10002228 (its methods 0x1C…0xD8 implement the exports) |
| 0x04 | 4 | `IWeakReferenceSource` |
| 0x08 | 4 | `{85A258FC-BDAB-459D-80F1-77B36110349E}` (dispatcher, stub) |
| 0x0C | 4 | `{283CC78A-4FD3-4F5C-9E3A-AA991C1E5BE4}` ([location tracking](#location-tracking)) |
| 0x14 | 4 | WRL weak reference (holds the reference count) |
| 0x18 | 0x1C | [Task callbacks](#task-callbacks) |
| 0x34 | 0xC7C | [Host information](#host-information) |
| 0xCB0 | 0x14 | Hash map identifier → [task instance](#task-instance) |
| 0xCC4 | 0x18 | Critical section protecting the map |
| 0xCDC | 4 | Number of running task instances |
| 0xCE0 | 1 | Running in background |
| 0xCE4 | 4 | Location tracking object |
| 0xCE8 | 4 | Identifier of the task instance of the location tracking |
| 0xCEC | | String passed to the location tracking object |
| 0xD00 | 8 | Token of `AppMemoryUsageIncreased` |
| 0xD08 | 4 | Dispatcher (background host only) |
| 0xD0C… | 8 × 0x2C | [Host callbacks](#host-callbacks) lists |

#### Task callbacks

Functions given to `InitializeEmClientEx`, called with the identifier of the task instance:

| Index | Called by | Comment |
|-------|-----------|---------|
| 0 | Start | `(taskInstance, buffer, size)` with the arguments of `EmSetTaskInstanceArguments` |
| 1 | Pause | |
| 2 | Resume | |
| 3 | Cancel | |
| 4 | | Not used |
| 5 | Background transition | [Location tracking](#location-tracking) |
| 6 | Contract activation | `OnModernContractActivation` |

A start, pause or resume callback which is NULL or returns 0 (`S_OK`) means that the transition is complete: the DLL calls `TaskRunning` or `TaskPaused` itself. A positive value means that the host will call it later. A failure ends the task instance (`TaskCompleted` with the HRESULT).

#### Background dispatcher

In a background host, the start and cancel requests arrive on the thread of the WinRT background task, but must run on the thread of the task host. The dispatcher (0x24 bytes, `sub_10009658`) does a synchronous call between both, with a semaphore (+0x18, one request at a time) and two events (+0x1C request ready, +0x20 request done):

- Sender (`sub_10006214`): waits for the semaphore, stores the request (an object with one `Invoke` method, `{9A9B8A9B-1354-48DF-A07B-868BAF464992}`), signals the first event and waits for the second one.
- Task host, through the interface `{85A258FC-BDAB-459D-80F1-77B36110349E}`: method 3 returns the handle of the first event (to wait on), method 4 (`sub_100061AC`) runs the request, signals the second event and releases the semaphore.

There is no timeout.

### Task instance

Object of 0x3148 bytes (`sub_1000653C`). An unknown identifier gives `E_INVALIDARG` in all the functions, as does the creation of an identifier that already exists.

| Offset | Size | Comment |
|--------|------|---------|
| 0x00 | 4 | vtable 0x10001F08 |
| 0x10 | 4 | Identifier |
| 0x14 | 0x1C | Copy of the [task callbacks](#task-callbacks) |
| 0x30 | 4 | State: 0 = created, 1 = running, 2 = paused, 3 = completed |
| 0x34 | 0x2000 | Application URI |
| 0x2034 | 0x208 | Navigation page |
| 0x223C | 16 | GUID of the background task (`IBackgroundTaskRegistration::TaskId`) |
| 0x224C | 4 | Completion event (created by the thread that waits for the end) |
| 0x2250 | 4 | HRESULT of `TaskCompleted` |
| 0x2254 | 0xC7C | Copy of the [host information](#host-information) |
| 0x2ED0 | 0x278 | [Task instance information](#task-instance-information) |

| Transition | Function | From state | Host callbacks run before |
|------------|----------|------------|---------------------------|
| Create | `sub_10007494` | | |
| Start (`EmStartTaskInstance`) | `sub_1000840C` | 0 | `ResumingHost` if no instance is running |
| Pause (`EmPauseTaskInstance`) | `sub_10007820` | 1 | `PausingHost` if exactly one instance is running |
| Resume (`EmResumeTaskInstance`) | `sub_1000787C` | 0 or 2 | `ResumingHost` if no instance is running |
| Contract (`OnModernContractActivation`) | `sub_10007674` | 1 | |
| Cancel | `sub_100073C4` | 1 or 2 | |
| Complete (`TaskCompleted`) | `sub_100076CC` | 0, 1 or 2 | |

A transition from another state returns `E_UNEXPECTED` (0x8000FFFF). There is no export to create an instance: it's done by the [CoreWindow factory](#corewindow-factory) and by the [background tasks](#background-tasks).

**EmSetTaskInstanceApplicationUri** (`sub_100078D4`) parses the URI (`sub_100098D4`) and stores the URI and the task name. The format is `app://<product ID>/<task name>[/<segment>][?<query>][#<fragment>]`, where the product ID is a GUID without braces, the prefix is case-insensitive, the length is less than 4096 characters, and the query is a list of `name=value` separated by `&`. Anything else returns `E_INVALIDARG`. The product ID isn't compared with the one of the application.

**EmSetTaskInstanceArguments** (`sub_1000795C`) frees the previous buffer and keeps the new one, which must come from `CoTaskMemAlloc`. In a foreground host, the buffer is considered as a marshalled interface (see [AgHost.exe](../applications/aghost.md#marshalled-event-arguments)) and `CoReleaseMarshalData` is called before freeing it.

**TaskRunning** / **TaskPaused** only increment / decrement the number of running instances. `ResumedHost` callbacks are run when it becomes 1, `PausedHost` when it becomes 0. The identifier isn't checked.

**TaskCompleted**:

1. Background host: `CreatePhoneBrokerClientLegacyPublic`, then method +0x0C of the broker with the GUID of the background task (by value) and the HRESULT.
2. Sets the state to 3, stores the HRESULT, signals the completion event and removes the instance from the map. If it was running, decrements the number of running instances; when it becomes 0 in a background host, runs `PausingHost` then `PausedHost`.
3. Foreground host without any instance left: exits (`sub_10002740`), by running the `ExitHost` callbacks then `ICoreApplicationExit::Exit`.

### Host callbacks

Eight lists of `(callback, context)`, protected by their own critical section. The order is the order of registration, or the reverse one:

| Export suffix | List | Order | Run when |
|---------------|------|-------|----------|
| `OnAfterHostRunningInBackgroundCallback` | 0xD0C | direct | After the background transition 1 |
| `OnBeforeHostRunningInBackgroundCallback` | 0xD38 | direct | Before the background transition 1 |
| `ExitHostCallback` (no deregistration) | 0xD64 | reverse | Before the exit of the process |
| `PausedHostCallback` | 0xD90 | reverse | Last running instance paused, or completed in a background host |
| `PausingHostCallback` | 0xDBC | reverse | Last running instance about to be paused, or completed in a background host |
| `ReduceMemoryHostCallback` | 0xDE8 | direct | Memory usage level of the application is `High`; stops at the first callback that returns a non-zero value |
| `ResumedHostCallback` | 0xE14 | direct | First instance running, or background transition 2 |
| `ResumingHostCallback` | 0xE40 | direct | First instance about to start or resume, or background transition 2 |

The callbacks receive `(taskInstance, 0, context)`, except `ExitHost` `(0, context)` and `ReduceMemoryHost` `(0, context)`. Deregistering an unknown callback returns `E_INVALIDARG`.

#### Location tracking

If the default task of a foreground application has the `LocationTracking` execution type ([host information](#host-information) +0xC6C), the application can continue to run in background. When a task instance is created, the DLL creates the object `{E97D552D-9AE9-46AA-9151-D2DA4BBB5E96}` and calls its method 3 with a string.  
This string is given by method 3 of the interface `{283CC78A-4FD3-4F5C-9E3A-AA991C1E5BE4}` of the EM client. Method 4 of this interface receives a notification `(DWORD *data, type)`, ignored unless `type` is 12; the *background transition* is then `*data` (`sub_10008464`):

| Transition | Meaning | Action |
|------------|---------|--------|
| 1 | Enters background | `OnBeforeHostRunningInBackground`, task callback 5, `OnAfterHostRunningInBackground` |
| 2 | Leaves background | `ResumingHost` (if it was in background), task callback 5, `ResumedHost` |

The last step is only done if the task callback is NULL or returns 0. Who calls this interface isn't known.

### Host information

0xC7C bytes, built by `sub_10007C8C`. The application is found from the AppUserModelID of the process (`GetCurrentApplicationUserModelId`, `IPMEnumerationManager2` method 3). "Method" is the index in `IPMApplicationInfo` `{50AFB58A-438C-4088-9789-F8C4899829C7}`, see [PacManClient.dll](./pacmanclient.md):

| Offset | Size | Comment |
|--------|------|---------|
| 0x000 | 1 | 1 = background host |
| 0x004 | 16 | Product ID (method 3) |
| 0x014 | 16 | GUID (method 4), instance ID ? |
| 0x024 | 0x208 | String (method 24) ? |
| 0x22C | 0x208 | `BackgroundTaskHost.exe` (background host) or `AgHost.exe` |
| 0x434 | 0x208 | Empty string |
| 0x63C | 4 | 1 = background host, 0 otherwise |
| 0x640 | 4 | 4 |
| 0x644 | 4 | Enumeration (method 10) ? |
| 0x648 | 1 | Method 26 ? |
| 0x649 | 1 | Method 27 ? |
| 0x64C | 4 | 1 |
| 0x650 | 0x208 | Install folder (method 18) |
| 0x858 | 0x208 | Data folder of the application (`GetStateFolder` with the value 1) |
| 0xA60 | 0x208 | Name of the alternate manifest, or empty |
| 0xC68 | 4 | 1 |
| 0xC6C | 4 | 1 = `LocationTracking` found in the string given by `IPMTaskInfo` method 22 of the default task |
| 0xC74 | 4 | 1 = alternate manifest |
| 0xC78 | 4 | Method 13 of the interface returned by `IPMEnumerationManager2` (`IPMApplicationInfo2`) ? |

Alternate manifest (`sub_10008124`): if `AppManifest.xaml` doesn't exist in the install folder, but `<application>_manifest.xaml` does, where `<application>` is the package relative application ID of the AppUserModelID.

### Task instance information

0x278 bytes, built by `sub_10006AF8` when the instance is created. The pointers refer to the [task instance](#task-instance) object:

| Offset | Size | Comment |
|--------|------|---------|
| 0x000 | 4 | Identifier |
| 0x004 | 4 | Pointer: application URI |
| 0x008 | 16 | Product ID |
| 0x018 | 4 | Host information +0x640 (4) |
| 0x020 | 4 | Pointer: name of the host executable |
| 0x024 | 4 | 1 = foreground host |
| 0x028 | 4 | Host information +0xC68 (1) |
| 0x02C | 4 | 1 = alternate manifest |
| 0x030, 0x034 | 4 each | Pointers: data folder |
| 0x038 | 4 | Pointer: install folder |
| 0x03C | 4 | Pointer: arguments buffer |
| 0x040 | 4 | Size of the arguments |
| 0x048 | 4 | Pointer: navigation page |
| 0x04C | 0x208 | Task name (from the application URI) |
| 0x254 | 4 | Pointer: name of the alternate manifest |
| 0x258 | 16 | Host information +0x014 (GUID) |
| 0x268, 0x26C | 4 each | Host information +0x648 and +0x649 |
| 0x270 | 2 | 16 |
| 0x274 | 4 | Pointer: host information +0x024 (string) |

### COM and WinRT classes

| Class | Factory | Use |
|-------|---------|-----|
| CLSID `{4921DED2-3AA5-42BD-999F-69DA2DFB9F8D}` | `IClassFactory` | [CoreWindow factory](#corewindow-factory) |
| CLSID `{37769CC2-C3EE-47EB-9150-8EA99DB0C4D6}` | `{853D138C-29CA-42D1-8287-1B797D86F21A}` | [Background event details](#background-event-details) |
| `AgHost.BackgroundTask` | `IActivationFactory` | [Background tasks](#background-tasks) |
| `AgHost.BackgroundAudioTask` | `IActivationFactory` | [Background tasks](#background-tasks) |
| `AgHost.BackgroundVoipTask` | `IActivationFactory` | [Background tasks](#background-tasks) |

#### CoreWindow factory

An in-process handler (the part of a remote COM object that runs in the client process, built on `CoGetStdMarshalEx`) that implements `ICoreWindowFactory` `{CD292360-2763-4085-8A9F-74B224A29175}`: the remote object is in the process that starts the application (which one ?), and the window is created locally. When the handler is unmarshalled, `sub_10005418` reads its parameters from the stream:

| Offset in the object | Size | Comment |
|----------------------|------|---------|
| 0x2C | 1 | ? |
| 0x30 | 4 | Identifier of the task instance |
| 0x34 | 4 | ? (passed to the navigation window) |
| 0x38 | 4 | String (pointer), ? (passed to the navigation window) |
| 0x44 | 4 | ? |

`CreateCoreWindow` (`sub_10005160`):

1. Creates the task instance in the EM client.
2. Gets the size of the screen (`GetDeviceCaps` `HORZRES` and `VERTRES`).
3. Calls the ordinal 1500 of `windows.ui.dll` (`PrivateCreateCoreWindow` ?) with `(0, title, 0, 0, width, height, 0, IID_ICoreWindow, &window)`.
4. Gets the window handle (`ICoreWindowInterop` `{45D64A29-A63E-4CB6-B498-5781D298CB4F}`) and calls `ThCreateNavigationWindow(taskInstance, hwnd, &navigationWindow)`.
5. Gives the string and the DWORD at +0x34 to the navigation window (`{4A3AACF9-EBAC-4103-AB27-706D1E14FC96}`, method +0x10).
6. Attaches the navigation window to the `CoreWindow` (`{0764019B-52C1-41F9-B6F2-9CC205973692}`, method +0x1C). This is where [AgHost.exe](../applications/aghost.md#view-methods) finds its task instance.
7. Sends the window handle to the remote object (`{087CA5A4-8CFC-4264-B39D-DA2BB2583A11}`, method +0x0C).

`WindowReuseAllowed` always returns true.

#### Background event details

`AgHost.BackgroundEventDetails` object, the trigger details of a background task. It's created by the method 3 of its factory, `(?, data, outer, iid, object)` (aggregation isn't supported); the caller isn't in this DLL. The data isn't copied:

| Offset | Size | Comment |
|--------|------|---------|
| 0x000 | 4 | Identifier of the task instance |
| 0x004 | 0x208 | Application URI |
| 0x20C | 4 | Size of the arguments |
| 0x210 | | Arguments |

Its interface `{6E2E7FE8-7C5B-4642-B66E-89C80D478AD1}` has three methods: 3 `(DWORD *taskInstance)`, 4 `(DWORD cch, WCHAR *uri)` and 5 `(DWORD *size, void **arguments)` (copy allocated by `CoTaskMemAlloc`).

#### Background tasks

The three classes have the same implementation of `IBackgroundTask` `{7D13D534-FD12-43CE-8C22-EA1FF13C06DF}`. `Run` (`sub_1000438C`):

1. `ThInitialize(3)` ([AgHost.exe](../applications/aghost.md#view-methods) passes 2, [HeadlessHost.exe](../applications/headlesshost.md) passes 1).
2. Reads the identifier, the URI and the arguments from the [event details](#background-event-details) (`IBackgroundTaskInstance::TriggerDetails`).
3. Creates the task instance, stores the GUID of the background task (`IBackgroundTaskRegistration::TaskId`), the URI and the arguments.
4. Starts the task instance, then registers the `Canceled` event, whose handler (`sub_10004648`) cancels the task instance.
5. Waits without timeout for the completion of the task instance, and returns the HRESULT of `TaskCompleted` (an instance that's already completed isn't an error).

There is no deferral: `Run` returns at the end of the task.

### ETW

Provider `{3C42000F-CC27-48C3-A005-48F6E38B131F}`, shared with [AgHost.exe](../applications/aghost.md#etw) (events 8100…8108), [pacmanserver.dll](./pacmanserver.md) and [TH.exe](../applications/th.md). All the events have the level 4 (information) and are written at the end of the function, with its HRESULT:

| Event | Keyword | Enable bit | Written by | Data before the HRESULT |
|-------|---------|------------|------------|-------------------------|
| 8110 (0x1FAE) | 0xA20000 | 0x200 | Cancel of a background task (`sub_10004648`) | task instance |
| 8111 (0x1FAF) | 0xA20000 | 0x200 | Creation of a task instance (`sub_100026F4`) | task instance |
| 8112 (0x1FB0) | 0xA20000 | 0x200 | Exit of the host (`sub_10002740`) | |
| 8113 (0x1FB1) | 0xA20000 | 0x200 | `EmPauseTaskInstance` | task instance |
| 8114 (0x1FB2) | 0xA20000 | 0x200 | `EmResumeTaskInstance` | task instance |
| 8115 (0x1FB3) | 0xA20000 | 0x200 | `EmSetTaskInstanceApplicationUri` | task instance, URI |
| 8116 (0x1FB4) | 0xA20000 | 0x200 | `EmSetTaskInstanceArguments` | task instance |
| 8117 (0x1FB5) | 0xA20000 | 0x200 | GUID of the background task set (`sub_1000438C`) | task instance, GUID |
| 8118 (0x1FB6) | 0xA00000 | 0x100 | `EmSetTaskInstanceNavigationPage` | task instance, page |
| 8119 (0x1FB7) | 0xA20000 | 0x200 | `EmStartTaskInstance` | task instance |
| 8120 (0x1FB8) | 0xA20000 | 0x200 | `TaskCompleted` | task instance, HRESULT of the task |
| 8121 (0x1FB9) | 0xA20000 | 0x200 | `TaskPaused` | task instance |
| 8122 (0x1FBA) | 0xA20000 | 0x200 | `TaskRunning` | task instance |
| 8123 (0x1FBB) | 0xA20000 | 0x200 | Background transition 1 done (`sub_100068DC`) | task instance |
| 8124 (0x1FBC) | 0xA20000 | 0x200 | Background transition 2 done (`sub_100068DC`) | task instance |
| 8125 (0x1FBD) | 0xA00000 | 0x100 | End of the wait of a background task (`sub_1000438C`) | task instance, HRESULT of the task |
| 8126 (0x1FBE) | 0xA00000 | 0x100 | `OnModernContractActivation` | task instance |
