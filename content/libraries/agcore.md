## AGCore.dll

The native core of Silverlight for Windows Phone 8.1: XAML parser, object tree, layout, text, animation, input and composition of the Silverlight applications.  
`AGCore.dll` (3 629 056 bytes, 12 713 functions, version 4.1.60221.0, PDB name `agcore.pdb`; the symbols are present in the analysed database) contains almost no call to the operating system: memory, threads, files, network, graphics, fonts and registry all go through one interface given by its host, [IPlatformServices](#platform-services). It starts the CLR ([CRuntimeHost](#managed-runtime)), and most of its exports are the native half of the managed assembly `System.Windows`.  
It has two users, neither of them analysed here (only their strings were read): `NPCtrl.dll`, the host (names `agcore.dll`, `ObtainCoreServices` and `VerifyVersion`), itself named in `TaskHostCore.dll`, the task host framework used by [AgHost.exe](../applications/aghost.md), [AgHostSvcs.dll](./aghostsvcs.md) and [HeadlessHost.exe](../applications/headlesshost.md); and `System.Windows.ni.dll`, the native image of `System.Windows` (P/Invoke to `agcore` / `agcore.dll`).

```mermaid
flowchart TD
    TH["TaskHostCore.dll"] -.-> NP["NPCtrl.dll (host)"]
    NP -->|"VerifyVersion, ObtainCoreServices"| AG["AGCore.dll"]
    AG -->|"IPlatformServices"| NP
    AG -->|"ICLRRuntimeHost, delegates"| CLR["CoreCLR"]
    CLR --- SW["System.Windows.ni.dll"]
    SW -->|"P/Invoke"| AG
```

Location on the phone: `C:\Windows\System32\AGCore.dll` ?  

### Imports

| DLL | Functions |
|-----|-----------|
| zlib_dynlink.dll | `inflateInit2_`, `inflate`, `inflateEnd` |
| api-ms-win-core-libraryloader-l1-2-0.dll | `GetModuleFileNameW`, `DisableThreadLibraryCalls` |
| api-ms-win-core-com-l1-1-1.dll | `CoTaskMemAlloc`, `CoTaskMemRealloc`, `CoTaskMemFree` |
| msvcrt.dll | `swprintf_s`, `wcsstr`, `wcsrchr`, `_wcsicmp`, `memcpy`, `memmove`, `memset`, `memcmp`, `ceil` |
| api-ms-win-core-errorhandling-l1-1-2.dll | `GetLastError`, `SetUnhandledExceptionFilter`, `UnhandledExceptionFilter` |
| api-ms-win-core-processthreads-l1-1-2.dll | `GetCurrentProcess`, `TerminateProcess` |
| api-ms-win-core-rtlsupport-l1-2-0.dll | `RtlCaptureContext`, `RtlLookupFunctionEntry`, `RtlVirtualUnwind`, `RtlRaiseException` |

zlib is used only by `InflateForPackaging` (0x10216BD8), which decompresses the raw deflate entries of a ZIP (XAP) package. `CoTaskMem…` is the allocator of the Deep Zoom engine (`SD…` functions, `MultiScaleImage`). `GetModuleFileNameW` is used only to fill the [error report data](#clr-start). The last three rows are essentially exception and `/GS` code.

### Dependencies

Files used other than the static imports. No `LoadLibrary`, file, registry or COM activation API is imported.

| File | How | Use |
|------|-----|-----|
| `NPCtrl.dll` ? | [IPlatformServices](#platform-services) passed to `ObtainCoreServices` | All the operating system services |
| CoreCLR (file loaded by the host) | `ICLRRuntimeHost` ? returned by the platform services (+0x3C, method 0x04) | [Managed runtime](#managed-runtime) |
| Assemblies `System.Windows.RuntimeHost`, `System.Windows`, `System.Windows.Browser` (2.0.6.0) | Delegates on static methods | [Managed runtime](#managed-runtime) |
| `AppManifest.xaml` | Read in the package, by `CApplicationPackage` (XAP) or `CExplodedXapPackage` (extracted XAP) `::GetAppManifest` | Manifest of the application |
| `*.xbfcontainer` in a directory given by the host | Platform services | [Binary XAML](#binary-xaml) |

`AGCore.debug.dll` (36 864 bytes) holds the texts of the error messages. Its name isn't in AGCore.dll: it's in `NPCtrl.dll`.

### Exports

630 exports. Those that aren't simple wrappers for the managed code:

| Ordinal | Name | Address | Parameters |
|---------|------|---------|------------|
| 93 | `ObtainCoreServices` | 0x101CBCBC | `IPlatformServices *, ICoreServices **`; see [Startup](#startup) |
| 94 | `ObtainProcessServices` | 0x1020CCC8 | `IProcessServices **`; not implemented: NULL and `E_NOTIMPL` |
| 95 | `VerifyVersion` | 0x101CD7EC | `UINT major, minor, build, revision`; `S_OK` only for exactly 4.1.60221.0, otherwise `E_FAIL` |
| 92 | `OSTerminateOnOutOfMemory` | 0x10247E54 | none; terminates through the platform services (+0x14, method 0x2C, parameter 0) |
| 270 | `ExitProcess` | 0x10247F40 | not the Win32 function: same call as `OSTerminateOnOutOfMemory` |
| 495 | `SetFrameworkCallbacks` | 0x101CAE24 | `CCoreServices *, LPCWSTR osCulture`, 165 function pointers; see [Framework callbacks](#framework-callbacks) |
| 629 | `XcpStartup` | 0x10246334 | `DWORD flags`; starts Media Foundation ?: platform services method 0x9C → object, method 0x04 (0x10070 = `MF_VERSION` ?, `flags`) |
| 628 | `XcpShutdown` | 0x102462E4 | none; the same object, method 0x08 |

The C++ exports (mangled names) are those of the namespace `Ptls5` (Line Services, line layout) and ordinals 92 to 95 above. The other exports are flat C functions returning an HRESULT; most have this form: check the pointers (`E_UNEXPECTED` 0x8000FFFF, `E_INVALIDARG` or `E_POINTER` if NULL), then call the method of a `C…` class or of an interface of the host. Their first parameter is usually the `CCoreServices` or the native object.

#### Functions by class

Ordinal 1 is `CValue_FreeValuePointer`.

| Ordinals | Prefix | Functions |
|---|---|---|
| 98-102 | `Analytics_` | `GetAverageProcessLoad`, `GetAverageProcessorLoad`, `GetGpuInformation`, `Start`, `Stop` |
| 103-112 | `Application_` | `GetAllowNavigation`, `GetCurrent`, `GetInitParams`, `GetResourceFromApplication`, `GetResourceStream`, `GetResourceStreamEx`, `GetVisualRoot`, `GetWindow`, `LoadComponent`, `SetVisualRoot` |
| 113-117 | `AudioCaptureDevice_` | `GetDesiredFormat`, `GetSupportedFormatCount`, `GetSupportedFormats`, `HasDesiredFormat`, `SetDesiredFormat` |
| 118-119 | `AudioSink_` | `GetSource`, `SetSource` |
| 123 | `BitmapSource_` | `SetSource` |
| 125-132 | `CaptureGraph_` | `GetAvailableAudioCaptureDevices`, `GetAvailableVideoCaptureDevices`, `GetHasDeviceAccess`, `GetState`, `RequestDeviceAccess`, `SetFileSinkName`, `Start`, `Stop` |
| 136-139 | `Clipboard_` | `AccessAllowed`, `ContainsText`, `GetText`, `SetText` |
| 140-147 | `Collection_` | `Add`, `Clear`, `GetItem`, `IndexOf`, `Insert`, `Move`, `Remove`, `RemoveAt` |
| 148 | `Compositor_` | `SetShouldSendWindowRegion` |
| 149-157 | `ContentControl_` | `NotifyDirectManipulationComplete`, `NotifyFocusedTextBoxOfScrollingComplete`, `SetContentIsNotLogical`, `SetContentIsTemplateBoundManaged`, `SetDirectManipulationHandled`, `SetDirectManipulationScrollThumbs`, `SetDirectManipulationStopAnimation`, `SetDirectManipulationTransform`, `SetManipulationMode` |
| 158 | `ContentPresenter_` | `GetExternalAnimationElement` |
| 159 | `ControlHost_` | `GetDefaultThemeResourceDictionary` |
| 160-166 | `Control_` | `AllowSetManipulationRouting`, `AllowTextInput`, `Focus`, `GetImplementationRoot`, `Raise`, `SetDirectManipulationTarget`, `SetLongListSelectorDirectManipulationControl` |
| 176-178 | `DMLongListSelector_` | `AddHeader`, `RemoveHeader`, `UpdateCurrentHeader` |
| 179-216 | `DOM_` | `AttachEvent`, `CreateElement`, `CreateFunction`, `CreateManagedObject`, `DetachEvent`, `Eval`, `Focus`, `GetAttribute`, `GetBrowserInfo`, `GetChildren`, `GetControlElement`, `GetCookiesEnabled`, `GetDocument`, `GetDocumentUri`, `GetElementByID`, `GetElementCollectionCount`, `GetElementCollectionItem`, `GetElementsByTagName`, `GetEventInfo`, `GetIdentity`, `GetParent`, `GetProperty`, `GetWindow`, `InCustomHost`, `InPrivateMode`, `InsertChild`, `Invoke`, `InvokeBrowserFunction`, `PreventDefault`, `ReferenceEquals`, `ReferenceObject`, `ReleaseObject`, `RemoveAttribute`, `RemoveChild`, `SetAttribute`, `SetProperty`, `StopPropagation`, `TogglePopupBlocker` |
| 217 | `DataTemplate_` | `LoadContent` |
| 218-231 | `DependencyObject_` | `AddRef`, `ClearValue`, `ControlsManagedPeerLifetime`, `Enter`, `GetMentor`, `GetTypeIndex`, `IsPropertyDefault`, `IsPropertyLocal`, `Leave`, `ReadLocalValue`, `SetBlocksRoutedEventsFromBubblingToParent`, `SetIsManagedPeerPeggedNoRef`, `SetParentForInheritanceContextOnly`, `ShouldCreatePeerWithStrongRef` |
| 232-233 | `Deployment_` | `GetCurrent`, `SetCurrentApplication` |
| 234 | `DesignerProperties_` | `SetIsInDesignMode` |
| 244-245 | `DispatcherTimer_` | `Start`, `Stop` |
| 246-249 | `Downloader_` | `Abort`, `GetSize`, `GetTotalSize`, `Send` |
| 250-251 | `DrawingSurfaceBackgroundGrid_` | `SetBackgroundContentProvider`, `SetBackgroundManipulationHandler` |
| 252-254 | `DrawingSurface_` | `RaiseManipulationEvent`, `SetContentProvider`, `SetManipulationHandler` |
| 255-260 | `DrmDomainAcquirer_` | `Abort`, `Initialize`, `JoinDomainAsync`, `LeaveDomainAsync`, `SendDomainOpChallange`, `SetResponseDomainOp` |
| 261 | `DrmException_` | `GetErrorDataFromHResult` |
| 262-268 | `DrmLicenseAcquirer_` | `Abort`, `AcquireAsync`, `GenerateChallengeByHeaderAsync`, `GenerateChallengeByHeaderBytesAsync`, `GenerateChallengeByHeaderComponentsAsync`, `Initialize`, `SetLicenseResponse` |
| 269 | `EasingFunction_` | `EaseInCoreNative` |
| 271-272 | `ExternalAnimations_` | `GetIdentifier`, `SetParameters` |
| 276-278 | `FocusManager_` | `ClearFocus`, `GetFocusedElement`, `SetFocusedElement` |
| 279 | `FontFamily_` | `GetFamilyName` |
| 280 | `Font_` | `GetSystemGlyphTypefaces` |
| 282 | `Frame_` | `UpdateMargin` |
| 283 | `FrameworkElementProxy_` | `SetTarget` |
| 284-288 | `FrameworkElement_` | `ApplyTemplate`, `ArrangeOverride`, `MeasureOverride`, `OnApplyTemplate`, `SkipMeasureArrangeApplyTemplate` |
| 348-380 | `Host_` | `GetActualHeight`, `GetActualScaleFactor`, `GetActualWidth`, `GetBackground`, `GetEnableCacheVisualization`, `GetEnableFrameRateCounter`, `GetEnableGPUAcceleration`, `GetEnableHTMLAccess`, `GetEnableRedrawRegions`, `GetFileSystemAccessAllowed`, `GetFinalSource`, `GetFullScreenOptions`, `GetIsFullScreen`, `GetIsLoaded`, `GetIsWindowless`, `GetMaxFrameRate`, `GetNavigationState`, `GetNetworkingUnrestricted`, `GetScaleFactor`, `GetSource`, `HasNavigationStateChanged`, `IsVersionSupported`, `ProcessKeyEvent`, `ReplaceTextInputEndpoint`, `ReplaceTouchInputEndpoint`, `SetBackgroundColorTransparency`, `SetEnableCacheVisualization`, `SetEnableFrameRateCounter`, `SetEnableRedrawRegions`, `SetFullScreenOptions`, `SetIsFullScreen`, `SetMaxFrameRate`, `SetNavigationState` |
| 381 | `Hyperlink_` | `FindHostFrameworkElement` |
| 382-383 | `InlineCollection_` | `IsInHyperlink`, `IsInTextBlock` |
| 384 | `InputManager_` | `GetLastMousePosition` |
| 385 | `Input_` | `GetKeyboardModifiers` |
| 386-388 | `InternalTransform_` | `Inverse`, `Transform`, `TransformBounds` |
| 392-394 | `ItemsControl_` | `CreatePanoramaDirectManipulationControl`, `CreatePivotDirectManipulationControl`, `SetDirectManipulationHandled` |
| 395-396 | `LayoutInformation_` | `GetLayoutExceptionElement`, `SetLayoutExceptionElement` |
| 397-398 | `LayoutManager_` | `ClearErrorOccurredDuringLayout`, `DidErrorOccurDuringLayout` |
| 400 | `ManipulationDeltaEventArgs_` | `GetPinchManipulation` |
| 401 | `ManipulationEventArgs_` | `Complete` |
| 402-410 | `MediaElement_` | `AcquireLicenseComplete`, `NotifyIndivStatusChanged`, `Pause`, `Play`, `RequestInternalLog`, `RequestLog`, `SetMediaStreamSource`, `ShouldDisplayInternalLog`, `Stop` |
| 411-422 | `MediaStreamSource_` | `OnBeginDrmSetupDecryptor`, `OnGetDiagonosticCompleted`, `OnGetMaxDecryptorCount`, `OnGetSampleCompleted`, `OnGetSampleProgress`, `OnMediaStreamError`, `OnOpenMediaCompleted`, `OnSeekCompleted`, `OnSwitchMediaStreamCompleted`, `SetMediaOpenAttribute`, `SetMediaOpenStreamCount`, `SetMediaOpenStreamDescription` |
| 423 | `MessageBox_` | `ShowCore` |
| 426 | `NetworkInterface_` | `GetIsNetworkAvailable` |
| 427-429 | `NodeStreamCache_` | `Flush`, `HasCacheForUri`, `SetCacheEnabled` |
| 430-431 | `NotificationCallback_` | `GetPauseState`, `SetIsActivated` |
| 434-446 | `Panorama_` | `AnimateTo`, `PlayEntranceAnimation`, `SetBackgroundLayerIsStatic`, `SetBackgroundLayerTarget`, `SetBackgroundLayerWidth`, `SetItemStops`, `SetItemsLayerTarget`, `SetItemsLayerWidth`, `SetItemsWidth`, `SetPanoramaItems`, `SetTitleLayerTarget`, `SetTitleLayerWidth`, `SetViewportWidth` |
| 448 | `PathGeometry_` | `ToString` |
| 449 | `PivotHeaderControl_` | `SetItemPosition` |
| 450-456 | `Pivot_` | `HeaderSelectionChanged`, `SetDirectManipulationTarget`, `SetHeaderTarget`, `SetLockMode`, `SetPivotHeaderItems`, `SetPivotItems`, `UpdateSelectedIndex` |
| 457 | `PopupRoot_` | `GetOpenPopups` |
| 459-461 | `PrintDocument_` | `LaunchPrintDialog`, `ProcessPrintRequest`, `Reset` |
| 474-480 | `ResourceDictionary_` | `Add`, `Clear`, `Count`, `GetItem`, `GetKey`, `NotifyKeyChanged`, `Remove` |
| 481 | `RichTextBoxView_` | `SetScrollOffset` |
| 482-484 | `RichTextBox_` | `GetDocumentEdge`, `GetRichTextView`, `GetTextPositionFromPoint` |
| 485-491 | `RichTextSelection_` | `GetEdge`, `GetPropertyValue`, `GetText`, `Insert`, `Select`, `SetPropertyValue`, `SetText` |
| 500 | `Socket_` | `RecvMsg` |
| 501-509 | `Storyboard_` | `Begin`, `Pause`, `PauseOnThreadOnly`, `Resume`, `SeekAlignedToLastTick`, `SetTarget`, `SetTargetDependencyProperty`, `SkipToFill`, `Stop` |
| 510 | `Stroke_` | `GetBounds` |
| 511 | `Style_` | `Seal` |
| 512-516 | `StylusPointCollection_` | `AddItem`, `GetItem`, `IndexOfItem`, `InsertItem`, `RemoveItem` |
| 518 | `SystemSetting_` | `GetIsHighContrastEnabled` |
| 519 | `TextBoxBase_` | `SelectAll` |
| 520-521 | `TextBoxView_` | `EnableInternalScrolling`, `SetScrollOffset` |
| 522-530 | `TextBox_` | `DeleteBoundingRectanglesArray`, `GetBoundingRectangles`, `GetNextInsertionPosition`, `GetNextLineBoundaryPosition`, `GetNextWordBoundaryPosition`, `GetRectFromCharacterIndex`, `GetTextBoxView`, `GetTextPositionFromPixelPosition`, `IsAtInsertionPosition` |
| 531 | `TextElement_` | `GetEdge` |
| 532-542 | `TextPointer_` | `CompareTo`, `GetCharacterRect`, `GetLogicalDirection`, `GetNextInsertionPosition`, `GetNextWordBoundaryPosition`, `GetNormalizedPosition`, `GetOffset`, `GetParent`, `GetPositionAtOffset`, `GetRichTextBox`, `IsAtInsertionPosition` |
| 543 | `TextRange_` | `GetText` |
| 544 | `Text_` | `GetBaselineOffset` |
| 545 | `TileHostV2_` | `SetNativeContentProvider` |
| 546-547 | `Timeline_` | `GetClockState`, `GetCurrentTime` |
| 550-552 | `Transform_` | `Inverse`, `Transform`, `TransformBounds` |
| 553-557 | `UIATextRange_` | `DeleteBoundingRectanglesArray`, `DeleteChildrenArray`, `GetBoundingRectangles`, `GetChildren`, `GetEnclosingElement` |
| 558-573 | `UIElement_` | `AddChild`, `Arrange`, `BringIntoView`, `CaptureMouse`, `DeleteList`, `GetDesiredSize`, `GetOffThreadAnimatedPropertyValue`, `HitTestPoint`, `HitTestRect`, `InvalidateArrange`, `InvalidateMeasure`, `Measure`, `Measure_WithDesiredSize`, `ReleaseMouseCapture`, `SetAutomaticBitmapCache`, `UpdateLayout` |
| 574-579 | `UI_` | `CloseSavedFile`, `GetBrowserHandle`, `GetOpenFileName`, `GetSaveFileName`, `IsIEProtectedMode`, `RequestQuota` |
| 580-582 | `VideoBrush_` | `SetCaptureGraphSource`, `SetExternalVideoPortSource`, `SetMediaElementSource` |
| 583-588 | `VideoCaptureDevice_` | `GetCameraSource`, `GetDesiredFormat`, `GetSupportedFormatCount`, `GetSupportedFormats`, `HasDesiredFormat`, `SetDesiredFormat` |
| 589-590 | `VideoSink_` | `GetSource`, `SetSource` |
| 591-593 | `ViewportControl_` | `AnimateTo`, `Link`, `Unlink` |
| 596-606 | `WebRequest_` | `Abort`, `AddUploadDataChunk`, `EndUploadData`, `GetConnectionDetails`, `GetResponseHeaders`, `GetShouldEnableMemoryAsIPALStream`, `GetSize`, `GetTotalSize`, `Send`, `SetAutomaticDecompression`, `SetHeaders` |
| 607-613 | `Window_` | `Activate`, `Close`, `DragMove`, `DragResize`, `Maximize`, `Minimize`, `Restore` |
| 614-620 | `WriteableBitmap_` | `CalculateSize`, `CopyPixels`, `Create`, `CreateFromSource`, `CreateFromUIElement`, `Invalidate`, `Render` |
| 621-623 | `XamlSchemaContext_` | `AddAssembly`, `AddAssemblyXmlnsDefinition`, `ResolvePropertyName` |
| 624-627 | `XbfGenerator_` | `AddPathName`, `FinalizeCurrentAssembly`, `FinalizePathList`, `ProcessResourceStream` |
| 630 | `Xml_` | `ValidateXmlLanguage` |

`MFUnwrapMediaType`, `CreateMediaSourceFromStream` and `UIElement_AddChild` all point to the same code, which returns `E_NOTIMPL`. The `DOM_…`, `Host…` (without `_`) and `UI_…` functions come from the browser plug-in version of Silverlight.

#### Other functions

| Ordinals | Functions |
|---|---|
| 1, 92-97, 120-122, 124, 133-135, 167-168 | `CValue_FreeValuePointer`, `OSTerminateOnOutOfMemory`, `ObtainCoreServices`, `ObtainProcessServices`, `VerifyVersion`, `AddEventListener`, `AllocateNativeBuffer`, `AutomationListenerExists`, `AutomationRaiseAutomationEvent`, `AutomationRaiseAutomationPropertyChanged`, `CallAutomationPeerMethod`, `CheckSocketPolicy`, `CleanupNativePeers`, `ClearCustomTypeFactoryCache`, `ConvertStringToTypedCValue`, `CreateFromXaml` |
| 169-175, 235-243 | `CreateFromXamlBytes`, `CreateMediaSource`, `CreateMediaSourceFromStream`, `CreateNativeErrorObject`, `CreateNativeInteropWrapper`, `CreateObjectByTypeIndex`, `CreateObjectByTypeIndexWithDO`, `DirectRenderingEnd`, `DirectRenderingInitialize`, `DirectRenderingPostBegin`, `DirectRenderingPreBegin`, `DirectRenderingPresent`, `DirectRenderingTextureDeinitialize`, `DirectRenderingTextureInitialize`, `DirectRenderingTextureRender`, `DisconnectManagedPeer` |
| 270, 273-275, 281, 289-299 | `ExitProcess`, `ExtractFirstHeaderValueFromPackedString`, `FinalizerReleaseM`, `FindName`, `ForceReleaseMouseCapture`, `FreeSocketPolicy`, `GetAllowUdpMulticastClients`, `GetAnimationBaseValue`, `GetAppVersion`, `GetAutomationPeerValue`, `GetClassFullName`, `GetClassFullNameByIndex`, `GetClientInfo`, `GetConnectionPriority`, `GetConnectorInfo`, `GetCoreDependencyPropertyNameAndTypeByIndex` |
| 300-315 | `GetCurrentState`, `GetDefaultThemeBinaryAndCreateFromHost`, `GetDefaultThemeXamlFromHost`, `GetDefaultValue`, `GetDownloaderBytes`, `GetErrorDetails`, `GetHoverMaximumZ`, `GetInheritanceParent`, `GetIsActive`, `GetIsCellularDisabled`, `GetIsNativeHosted`, `GetIsoStoreSettingsFileName`, `GetIsolatedStorageInnerExceptionsAllowed`, `GetManagedPropertyValueFromStyle`, `GetMotionParameters`, `GetNativePropertyInfo` |
| 316-331 | `GetProductId`, `GetPropertyName`, `GetPropertyUsingCurrentOWContext`, `GetRequestStream`, `GetResourceString`, `GetStreamPosition`, `GetTemplatedParent`, `GetValue`, `GetVisualRelative`, `GetXcpTraceState`, `GoToState`, `GoToStateInternal`, `HasNetworkingCapability`, `HostAddReference`, `HostAllocMemory`, `HostAllocateQualifiedMutexNameIfAllowed` |
| 332-347 | `HostAllowHtmlPopupWindow`, `HostCreateCallback`, `HostDisallowPopupWindow`, `HostFreeMemory`, `HostGetAvailableFreeSpace`, `HostGetBrowserService`, `HostGetIsoStoreFolderName`, `HostGetIsoStoreLocation`, `HostGetIsoStoreQuota`, `HostIsCrossDomainSource`, `HostNotifyError`, `HostRaiseAsyncCallback`, `HostRegisterScriptableObject`, `HostReleaseIUnknownReference`, `HostReleaseReference`, `HostUnregisterScriptableObject` |
| 389-391, 399, 424-425, 432-433, 447, 458, 462-467 | `IsHoverSupported`, `IsInPortraitMode`, `IsUserInitiatedAction`, `MFUnwrapMediaType`, `MethodEx`, `NavigateToSafeURI`, `NotifyHasManagedPeer`, `OnCreateAutomationPeer`, `ParseSocketPolicy`, `PostGCCollectMessage`, `ReadInternalMemory`, `ReadInternalStream`, `RefreshXamlSchemaContext`, `ReleaseInternalMemory`, `ReleaseInternalStream`, `ReleaseM` |
| 468-473, 492-499, 517, 548 | `RemoveEventListener`, `RenderTargetBitmapCreate`, `RenderTargetBitmapDestroy`, `RenderTargetBitmapRender`, `ReportUnhandledExceptionToHost`, `ResolveXamlPrefix`, `SL3GetManagedPropertyValueFromStyle`, `SeekInternalStream`, `SetAutomationPeerParent`, `SetFrameworkCallbacks`, `SetManagedCallbackCount`, `SetManagedCallbackFunction`, `SetParticipatesInManagedTreeDefault`, `SetValue`, `SuppressIsEnabled`, `TraceXcpEvent` |
| 549, 594-595, 628-629 | `TraceXcpEventVerbose`, `WantsEvent`, `WantsEventStatic`, `XcpShutdown`, `XcpStartup` |

#### Line Services

Ordinals 2-91: `LsAppendRunToCurrentSubline`, `LsCompressSubline`, `LsCreateBreakRecordSubline`, `LsCreateContext`, `LsCreateLine`, `LsCreateLineGivenBreak`, `LsCreateStartOppInsideSubline`, `LsCreateSubline`, `LsCreateSublineFragment`, `LsDestroyBreakOppSubline`, `LsDestroyBreakRecord`, `LsDestroyBreakRecordSubline`, `LsDestroyContext`, `LsDestroyLine`, `LsDestroyStartOppSubline`, `LsDestroySubline`, `LsDestroySublineFragment`, `LsDisplayLine`, `LsDisplaySubline`, `LsDoSpacingSubline`, `LsDuplicateBreakRecord`, `LsDuplicateBreakRecordSubline`, `LsEnumSubline`, `LsExpandSubline`, `LsFetchAppendToCurrentSubline`, `LsFetchAppendToCurrentSublineResume`, `LsFindBreakOppAfterCpTruncateSubline`, `LsFindBreakOppBeforeCpTruncateSubline`, `LsFindForceBreakOppBeforeCpTruncateSubline`, `LsFindMasterSubline`, `LsFindNextBreakOppInsideSubline`, `LsFindPrevBreakOppInsideSubline`, `LsFindPrevForceBreakOppInsideSubline`, `LsFinishCurrentSubline`, `LsGetMinMaxDurUntilHardBreak`, `LsGetReverseLsimethods`, `LsGetSpecialEffectsSubline`, `LsGetSpecialEffectsSublineFragment`, `LsGetStretchabilityForLine`, `LsLwMultDivR`, `LsMatchPresSubline`, `LsModifyLineHeight`, `LsPointUV2FromPointUV1`, `LsPointXYFromPointUV`, `LsProposeBreakAfterSubline`, `LsProposeBreakBeforeSubline`, `LsQueryEnumAutonum`, `LsQueryEnumBorderDnode`, `LsQueryEnumDnode`, `LsQueryEnumFrontierDnode`, `LsQueryEnumLine`, `LsQueryEnumPenDnode`, `LsQueryEnumRealDnode`, `LsQueryEnumReverse`, `LsQueryLineCpPpoint`, `LsQueryLineDown`, `LsQueryLineDup`, `LsQueryLineMaxDepth`, `LsQueryLinePointPcp`, `LsQueryLineUp`, `LsQueryLineVisibleRectangle`, `LsQueryNumberSpanBoxes`, `LsQuerySpanBoxes`, `LsQuerySpanInfo`, `LsQueryTextCellDetails`, `LsResetRMInCurrentSubline`, `LsSetBreakSubline`, `LsSetDebugFlags`, `LsSqueezeSubline`, `LsTransformRectangle`, `LsTruncateSubline`, `LsUpdateBreakRecord`, `LsUpdateBreakRecordSubline`, `LsZaFromZq`, `LsZqFromZa`, `LsdnCloseObjectMasterSpan`, `LsdnEsureFetchWord`, `LsdnFinishByPen`, `LsdnFinishRegular`, `LsdnFinishRegularAddAdvancePen`, `LssbFDoneDisplay`, `LssbFDonePresSubline`, `LssbFIsSublineEmpty`, `LssbGetDupSubline`, `LssbGetDurTrailInSubline`, `LssbGetDurTrailWithPensInSubline`, `LssbGetNumberDnodesInSubline`, `LssbGetObjDimSubline`, `LssbGetPlsrunsFromSubline`, `LssbGetVisibleDcpInSubline`

### Startup

`DllMain` (0x10217AA8): on `DLL_PROCESS_ATTACH`, `DisableThreadLibraryCalls` and initialisation of the `/GS` cookie. Nothing else is done until the host calls `ObtainCoreServices`:

1. Keeps the `IPlatformServices` pointer in the global `gps` (0x103294B8), XORed with the `/GS` cookie (`EncodedPtr`). NULL returns `E_UNEXPECTED`.
2. Gets the tracing service from the platform services (method 0x24) in the global `gts` (0x103294C0), encoded the same way.
3. Resets the character class table (`CCharTypes::s_types`).
4. `CCoreServices::Create(1, …)` (0x101A311C): allocates the 0x550-byte `CCoreServices` object, initialises the known types and colours (`InitializeKnownInfo`), the XAML schema, the value tables and the elevated trust services, and the locks of the media and CLR starts. The CLR isn't started yet.

#### CCoreServices

The object returned as `ICoreServices` (vtable 0x100ABC54). Some of its fields:

| Offset | Size | Comment |
|--------|------|---------|
| 0x000 | 4 | vtable |
| 0x0D0 | 4 | `CDeployment` |
| 0x0F8, 0x0FC | 4 each | Interfaces of the host (host site, browser host ?); used by the `Host_…` exports |
| 0x1B8, 0x1BC | 4 each | Version of the application, cached from the host |
| 0x1C0, 0x1C4 | 4 each | Version of the application, has priority over the cached one |
| 0x1F4 | 4 | 1 when the [framework callbacks](#framework-callbacks) are set |
| 0x23C | 4 | `CTickManager` |
| 0x240 | 4 | `CPauseManager` |
| 0x248 | 4 | `CRuntimeHost` ([managed runtime](#managed-runtime)) |
| 0x24C | 0x294 | The 165 framework callbacks |
| 0x530 | 4 | Extracted XAP (`CExplodedXapPackage` is used instead of `CApplicationPackage`) |
| 0x534 | 4 | First parameter of `Create` |
| 0x544 | 4 | CLR paused |

Main methods of the vtable:

| Offset | Method |
|--------|--------|
| 0x84, 0x88 | `LoadXaml`, `LoadXamlFromAppPackage` |
| 0xD4, 0xD8 | `Draw`, `Tick` (one frame of the UI thread) |
| 0x104 | `ProcessInput` |
| 0x120, 0x12C, 0x134 | `RegisterHostSite`, `RegisterBrowserHost`, `RegisterDownloadSite` |
| 0x158, 0x15C | `CLR_Startup`, `CLR_Shutdown` |
| 0x218 | `GetAppVersion` |
| 0x254 | `CreateCompositor` |
| 0x288, 0x290 | `SetThemeResourcesXaml`, `SetCustomManifest` |
| 0x294, 0x298, 0x29C, 0x2A0 | `Pausing`, `Paused`, `Resuming`, `Resumed` |

`Paused` and `Resuming` also suspend and resume the CLR (`CCLRHost::PauseCLR` / `ResumeCLR`, `ICLRExecutionManager`) when the requested activity includes threading.

### Platform services

`IPlatformServices` is an object with several vtables, one per group of services. The names are those of the accessors of AGCore.dll (`GetPAL…Services`); the others are unnamed and described by their callers:

| Offset | Interface | Use in AGCore.dll |
|--------|-----------|-------------------|
| 0x00 | `IPlatformServices` (also `IPALDebuggingServices`) | 0x24 tracing service, 0x4C graphics device of the compositor, 0x50…0x60 content providers and manipulation handlers of `DrawingSurface`, `DrawingSurfaceBackgroundGrid` and `TileHostV2`, 0x64 GPU information, 0x70 XML reader, 0x9C Media Foundation / DRM |
| 0x04 | `IPALMemoryServices` | 0x00 allocate, 0x04 reallocate, 0x08 free |
| 0x08 | ? | 0x04 URI |
| 0x0C | `IPALThreadingServices` | 0x1C create a critical section, 0x20 create a thread, 0x24 create an event, 0x4C wait for objects, 0x50 sleep |
| 0x10 | ? | 0x0C network, 0x10 stream over a memory block ? |
| 0x14 | `IPALCoreServices` | 0x00 open a file, 0x14 number of processors, 0x2C terminate the process |
| 0x18 | `IPALRegkeyServices` | Settings from the registry |
| 0x1C | `IPALStringServices` | Strings |
| 0x28 | `IPALMathServices` | Mathematical functions |
| 0x38 | ? | Clipboard, file pickers, mouse double click and caret settings |
| 0x3C | ? | 0x04 CLR host and its default paths ([CLR start](#clr-start)) |
| 0x48 | ? | 0x04 decode an image, 0x10 create a media source |
| 0x4C | ? | Fonts, IME and keyboard input |
| 0x50 | ? | Audio and video capture devices, webcam access |
| 0x54 | ? | Printing |

### Managed runtime

`CCoreServices::CLR_Startup` (0x101A0674) creates the `CRuntimeHost` and calls `CRuntimeHost::Initialize` (0x1019EC80). If it fails, the error returned is 0x800F08CB.

1. Gets the version of the application (`GetAppVersion`). If its major version is lower than 4, the AppDomain request is marked with the text `APP_EARLIER_THAN_SL4.0`.
2. If the host supports it, asks it for the values of 10 properties: `TRUSTED_PLATFORM_ASSEMBLIES`, `APPDOMAIN_SECURITY_FLAGS`, `PLATFORM_RESOURCE_ROOTS`, `APP_PATHS`, `APP_NI_PATHS`, `AppDomainSetTestKey`, `SLAppManifestPath`, `THEME_RESOURCES`, `PLATFORM_ASSEMBLY_STRONG_NAMES` and `AppDomainCompatSwitch`. `THEME_RESOURCES` and `SLAppManifestPath` are for AGCore.dll itself (`SetThemeResourcesXaml`, `SetCustomManifest`), and `PLATFORM_ASSEMBLY_STRONG_NAMES` is used in step 6.
3. Starts the CLR ([below](#clr-start)), once per process.
4. Creates the [AppDomain](#appdomain).
5. Creates the delegates of the table below.
6. Calls `InitializeHost` with its `IManagedRuntimeHost`, then `SetContext` with the `ICoreServices`, then `SetKnownPlatformAssemblies`.

Any failure closes the AppDomain (`CloseManagedRuntime`, 0x10190A28, also used at the end: `RequestShutdown`, `DisposeHost`, then unloads the AppDomain).

| Assembly | Class | Method | `CRuntimeHost` offset |
|----------|-------|--------|-----------------------|
| `System.Windows.RuntimeHost` | `System.Windows.RuntimeHost.ManagedHost` | `DisposeHost` | 0x28 |
| | | `RequestShutdown` | 0x2C |
| | | `InitializeHost` | 0x30 |
| | | `ReleaseHandle` | 0x38 |
| | | `InvokeDelegate` | 0x44 |
| `System.Windows` | `MS.Internal.JoltHelper` | `SetContext` | not kept |
| `System.Windows` | `MS.Internal.FrameworkCallbacks` | `SetKnownPlatformAssemblies` | not kept |
| `System.Windows.Browser` (only if HTML access is enabled ?) | `System.Windows.Hosting.ManagedHost` | `SetHtmlAccessEnabled` | 0x34 |
| | | `GetScriptableMemberInfo` | 0x3C |
| | | `InvokeScriptableMember` | 0x40 |

All the assemblies have the version 2.0.6.0 and the public key token `7cec85d7bea7798e`. The other fields of `CRuntimeHost` (0x50 bytes): 0x00 and 0x04 vtables (`IManagedRuntime`, `IManagedRuntimeHost`), 0x08 `CCoreServices`, 0x0C runtime information, 0x14 reference count, 0x1C closing, 0x20 AppDomain ID.

#### CLR start

`CCLRHost::Initialize` (0x101C26F8). The vtable offsets match the public `ICLRRuntimeHost2` and the meanings of the constants are those of the public CoreCLR `mscoree.h` (not checked against the phone build):

1. Gets the host interface and four default values from the platform services; the properties of the host replace them. `AppDomainSetTestKey` = `TRUE` adds the AppDomain flag 0x20. The value of `APPDOMAIN_SECURITY_FLAGS` isn't used.
2. `Authenticate(0x01C6CA6F94025800)`.
3. `SetStartupFlags(0x800000)` (`STARTUP_SINGLE_APPDOMAIN`), plus 1 (`STARTUP_CONCURRENT_GC`) if the major version of the application is at least 6.
4. `SetHostControl` with a `CCLRHostControl`, which implements `IHostControl` `{02CA073C-7079-4860-880A-C2F7A449C991}` and `IHostNetCFDebugControlManager` `{F2833A0C-F944-48D8-940E-F59425EDBFCF}` (`NotifyPause` / `NotifyResume`, debugger). First start only.
5. `GetCLRControl`, then `ICLRGCManager::SetGCStartupLimits(0x800000, 0x199800)` (8 MB segments, generation 0 limited to 1.6 MB) for the versions lower than 6, and `ICLRPolicyManager::SetActionOnFailure(5, 8)` (access violation → immediate end of the process ?).
6. `ICLRErrorReportingManager2`: gives the data of the crash reports (product identifiers of the application, text `XAML`, executable name).
7. `Start`.

#### AppDomain

`CCLRHost::CreateAppDomain` (0x1019E518): method 0x30 of the CLR host (`CreateAppDomainWithManager`), name `Silverlight AppDomain`, manager `System.Windows.RuntimeHost.HostAppDomainManager` of `System.Windows.RuntimeHost`.

- Flags: 0x04 (major version ≥ 6) or 0x0C (< 6), plus the 0x20 above.
- Properties, the empty ones being skipped: `TRUSTED_PLATFORM_ASSEMBLIES`, `PLATFORM_RESOURCE_ROOTS`, `PRODUCTID`, `MEDIAINSTANCEID`, `APPBASE`, `APP_PATHS`, `APP_NI_PATHS`, `AppDomainCompatSwitch`.

[MSCOREE.DLL](./mscoree.md) does the same job for the managed executables and WinRT components, without AGCore.dll.

#### Framework callbacks

`System.Windows` calls `SetFrameworkCallbacks` to give the managed functions that the core calls back. The pointers are copied in `CCoreServices` from 0x24C to 0x4DC; a NULL pointer is refused (`E_UNEXPECTED`). It then sets the culture of the deployment and registers `NotifyManagedDebuggerOnNativeOOM` in the platform services (method 0x94).

### Application version

The behaviour depends on the major version of the Silverlight application (`CQuirksMode::GetAppMajorVersion`, 0x101C11DC; 1 if unknown):

| Major version | Behaviour |
|---------------|-----------|
| < 4 | Old XAML parser (`CSL3Parser`), duplicate setters accepted, no `TextInput` event |
| < 5 | Vector scaling on the other resolutions can be disabled by a registry setting (`IPALRegkeyServices` method 0x50, name known only by the host) |
| ≥ 5 | Corrected hit test of the cached elements in popups, text properties inherited from `TextBoxView` |
| < 6 | `ShouldBlockHttpTraceVerb`: HTTP `TRACE` refused |
| ≥ 6 | Concurrent GC, high resolutions in the designer |

Independently of the version, large textures are tiled on 1080×1920 and 1440×2560 screens.

### Binary XAML

The XAML files can be read in a compiled form (XBF) to avoid parsing the text. `XamlNodeStreamCacheManager` (`GetXamlReader`, 0x101AFD5C) keeps the parsed node lists by URI, and looks for the compiled files in `.xbfcontainer` files; their directory is given by the host (`GetXbfContainerDirectoryPath`, 0x1019AEB4).

A container starts with two serialised vectors: the names of the resources, and their offsets (`XBFContainerInfo::PopulateResourceMap`, 0x1014DFC0). Both must have the same number of items, and the last resource ends at the end of the file. The names are searched in lower case. The containers are written by the `XbfGenerator_…` exports (`XbfContainerWriter`).

### Threads

Created through `IPALThreadingServices`:

| Thread | Function | Use |
|--------|----------|-----|
| Render thread | `CCompositor::RenderThreadStatic` (0x102ED7A4) | Runs the off-thread animations, uploads the textures and draws the frame, independently of the UI thread |
| Image decoder | `CBitmapCacheManager::StaticDecodeThread` (0x10276130) | Decodes the images, created on first use |
| Multicore tasks | `CMulticoreTaskScheduler::WorkerThread` (0x10145410) | One thread per processor |
| Deep Zoom | `SDWorkQueueThread` (0x1018F1CC) | Work queue of `MultiScaleImage` |

There is no ETW provider in the DLL: the trace events go to the tracing service of the host (`gts`).
