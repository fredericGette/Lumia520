# <Name>.efi (<one-line role>)

`<Name>` is the <Nokia / Qualcomm / EDK2> <driver / application> of the [UEFI](../boot/uefi.md) that <what it does, in one or two sentences, with the decisions or services that matter>.

It's file #<n> of the [DXE volume](../boot/uefi.md#dxe-volume): GUID `<file GUID>`, type <DRIVER / APPLICATION>, name `<UI name>`. <Who starts it: DXE dispatcher (DEPEX: …) / `BdsDxe` / another module.> <Version string if any.>

This page is reverse-engineered from the PE32 section of that file (`<nn>_<Name>.efi`, <size> bytes). Nothing has been tested on a phone. A `?` marks a guess.

## Image

| Field | Value |
|-------|-------|
| Format | PE32 / TE, machine `0x1C2` (code in ARM / Thumb mode), subsystem <10 application / 11 boot service driver / 12 runtime driver> |
| Image base / size | `0x<base>` / `0x<size>` |
| Entry point | `0x<addr>` (`_ModuleEntryPoint`) |
| Build | EDK2, `<RELEASE_RVCT41>`, `<source path of the module's own .c>` |
| Authenticode signature | <offset, size, signer / "none"> |

| Section | Address | Size |
|---------|---------|------|
| `.text` | `0x<addr>` | `0x<size>` |

<One sentence: where the function names come from (`__FUNCTION__` strings, none).>

> [!NOTE]
> <Only if true: the log function never prints anything on a retail phone.>

### Functions

| Address | Name | Role |
|---------|------|------|
| `0x<addr>` | `<name from __FUNCTION__ or —>` | <role, link to its section> |

## Protocols and GUIDs

| GUID | Name | Usage |
|------|------|-------|
| `<GUID>` | `<protocol name>` (from `<producing module>`) / <name in the logs> ? | <located / installed / consumed; the members used, as `+0xNN` offsets with their role> |

<One sentence listing the GUIDs used only by the linked EDK2 libraries.>

## <Entry point / Main flow / Driver binding>

1. <first step: calls, arguments that matter, results>
2. <next step / branch>

<Table of exit codes / return values / installed protocols if any.>

## <One section per feature>

<Prose and numbered lists. Tables for: UEFI variables (name, vendor GUID, size, attributes, use),
files (`fsN:` / `fvN:` path, partition, use), USB descriptors and messages (byte-level
`| Offset | Size | Meaning |`, endianness stated), hardware addresses and cookies (with links to
the boot pages that use the same address), timers and timeouts (with their units),
TrustZone / SCM calls (command id → handler in tz.md).>

## Open questions

- <what remains unknown, and which module would answer it>

## See also

- [UEFI](../boot/uefi.md) — the firmware volume and the other modules.
- <links to the boot, driver, library and application pages that are the other side of something on this page>
