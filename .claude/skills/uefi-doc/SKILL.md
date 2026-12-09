---
name: uefi-doc
description: Reverse-engineer a module of the Lumia 520 UEFI firmware (a DXE driver or application `.efi` extracted from the DXE volume, e.g. `68_NokiaBootMgrApp.efi`, `52_ChargerDxe.efi`, `69_NokiaFlashApp.efi`) in IDA and write its reference page in content/uefi_modules/<name>.md, matching the existing pages (role, file GUID and position in the DXE volume, image and signature, functions named from their __FUNCTION__ strings, protocols consumed and installed with the member offsets used, main flow and exit codes, UEFI variables, files, USB descriptors and message formats, hardware addresses and IMEM cookies, TrustZone/SCM calls, timers), then add it to content/uefi_modules/README.md and propagate new findings to content/boot/uefi.md and to the boot, driver, library and application pages. Use when the user asks to document, describe, or write up a UEFI module / DXE driver / UEFI application, or names an .efi file from the UEFI firmware volume.
---

# Document a UEFI module

Produce `content/uefi_modules/<basename>.md` for one module of the UEFI firmware
(`content/boot/uefi.md`), in the same style as the existing pages. Read `content/uefi_modules/nokiabootmgrapp.md`
first if you haven't in this session: it's the reference example (application, start flags, UEFI
variables, USB protocol with byte-level message tables, IMEM cookie, SCM calls). Also read
`content/boot/uefi.md` (the DXE volume table gives the module's number, GUID, size and a first
guess of its role) and the pages of the stages it talks to (grep `content` for its name and its
file GUID).

The pages are reverse-engineering notes for the Lumia 520 (MSM8930, WP8.1). Their value is concrete,
verifiable facts: GUIDs, protocol member offsets, variable names and attributes, file paths,
message layouts, addresses, constants with their units. Prefer "?" over a guess; mark tentative
interpretations with a trailing "?", and say when something comes from a module that wasn't
analysed. Nothing is tested on a phone: say so in the intro.

## 1. Locate the input

- The modules are extracted in `C:\Users\frede\Documents\Boot\UEFI\FV_main\02_DxeVolume_FV\`
  as `<nn>_<UIName>.efi` (+ `.depex`). `<nn>` is the position in the DXE volume table of
  `content/boot/uefi.md`.
- File name of the page = lowercase UI name + `.md` (`68_NokiaBootMgrApp.efi` → `nokiabootmgrapp.md`).
- Load the `mcp__ida__*` tools with ToolSearch, then `mcp__ida__list_databases`; open the `.efi`
  with `mcp__ida__open_database` if it isn't open. The PE32 loader works as is (ARM, base 0).
- Keep the names the user already set in IDA. For the `sub_` functions, give the name from the
  module's `__FUNCTION__` strings (or a descriptive one) *and* the address; don't rename in the
  database unless asked.
- Modules named in the code (`fv1:NokiaFlashApp`, protocols of other drivers) are only mentioned,
  not analysed, unless the user asks.

## 2. First pass

Run `scripts/efi_scan.py`: paste it as `code` of `mcp__ida__execute_python`, after a first line
`OUT_DIR = r"<session scratchpad>"`. It prints the segments and entry point, maps the identifier
strings used as `%a` arguments to their functions (EDK2 `DEBUG ((…, "%a: …", __FUNCTION__))` —
that's how the binary names its own functions), lists the GUIDs referenced by code with their
names when known, the UTF-16 strings (variable names, USB strings), the `fsN:` / `fvN:` paths
and the build path, and writes the whole decompilation to `OUT_DIR/<module>_all.c`. Then read the
decompilation with Bash (`awk` per function) instead of decompiling function by function.

Limits of the scan:
- Vendor GUIDs built on the stack from four constants (Hex-Rays shows `v3[0] = -1597905599; …`)
  aren't found: rebuild them with `uuid.UUID(bytes_le=struct.pack('<iiii', a, b, c, d))`.
- GUIDs referenced only from a literal pool outside a function, or from a pointer table
  (`DCD 0xC338` next to a variable name) are missed: check the `DCD` words next to the UTF-16 names.
- A false positive is possible on 16-byte binary data (USB descriptors): check it's used as a GUID.
- Hex-Rays often shows table offsets as fake symbols (`&word_28[4]`, `&off_AC`) and mangles
  functions that use a base register (`JUMPOUT`, "write access to const memory"): read the
  disassembly of those spots (`idc.GetDisasm` over `idc.next_head`) rather than trusting it.

Use `reference.md` (next to this file) to turn table offsets into `gBS` / `gRT` / protocol
functions, event and timer parameters into words, and signed numbers into `EFI_STATUS` names.

Also read with Python, outside IDA: the PE header (machine, subsystem, entry point, image size,
sections, security directory = Authenticode signature, its signer from the certificate strings).

## 3. What to extract

1. **Role and start-up** — `_ModuleEntryPoint` → library constructors (`gImageHandle`, `gST`, `gBS`,
   `gRT`, HOB list, runtime events: EDK2 boilerplate, one line) → the module's entry function
   (named in the `__FUNCTION__` strings). For a driver: the DEPEX (`.depex` file next to the
   `.efi`), the protocols it installs (`InstallProtocolInterface` / `InstallMultipleProtocolInterfaces`
   — GUID + the function table, one row per member with its role), driver binding
   (Supported / Start / Stop), events (exit boot services, virtual address change), runtime parts.
   For an application: the main flow and what it returns (`Exit` / return value, `ResetSystem`).
2. **Protocols consumed** — every `LocateProtocol` / `HandleProtocol` / `OpenProtocol` /
   `LocateHandleBuffer`: GUID, producer module (from `uefi.md` or the other pages; same GUID as a
   file GUID is a strong hint), and the members called as `+0xNN` with what they do and their
   arguments. Name unknown protocols after their log strings, with `?`.
3. **UEFI variables** — name, vendor GUID, size, attributes, who reads / writes them, one-shot
   resets, flushes. Cross-check with the Windows side (`npetsec.md`, `nokia_sec_driver.md`, …).
4. **Files** — `EfiOpen` paths (`fsN:` → which partition, from the file name or the Windows page
   that writes it; `fvN:` → module started), modes, what is read or written.
5. **Decisions** — every flag, cookie, GPT/size check, button or charger state that changes the
   boot path: the condition (exact constant and its unit) and the action, as a table.
6. **Interfaces** — USB (descriptors byte by byte, VID/PID, strings, Microsoft OS descriptors and
   WinUSB GUID, endpoints, max transfer size; then every message with `| Offset | Size | Meaning |`
   tables for request and reply, endianness, reply length), hardware registers and IMEM addresses
   (link the boot pages that use the same address/cookie), TrustZone calls (SCM command id →
   handler in `tz.md`, request words), timers and watchdog (units: `SetTimer` 100 ns,
   `SetWatchdogTimer` s, `Stall` µs).
7. **Logs** — check the debug-print gate once (`DebugPrintEnabled`-like function). Quote the log
   strings that explain a branch; say if they're never printed on a retail phone.
8. **Dead code** — globals never written (check with the disassembly xrefs) make features
   unreachable: mention them in one sentence at most, or leave them out.

Don't document the linked EDK2 libraries (`BaseLib`, `PrintLib`, `EfiFileLib`, `DevicePathLib`, …)
beyond naming the one function the module uses (`EfiOpen`).

## 4. Page structure

Follow `template.md` (next to this file):

- H1 title `# <Name>.efi (<role>)`, H2 sections, H3/H4 for sub-parts (one H4 per USB message).
- Intro: role, position in the DXE volume (number, GUID, type, UI name), who starts it, version;
  then the "reverse-engineered from… nothing tested… `?` marks a guess" sentence.
- `## Image` (PE facts, sections, signature) and `### Functions` (address, name, role with link).
- `## Protocols and GUIDs` — one row per GUID the module itself uses.
- Main flow as a numbered list, then one section per feature, then `## Open questions` and
  `## See also`.
- **Never print decompiled or pseudocode functions**; decompile to understand, then describe calls,
  arguments, branches and constants in prose, lists and tables.
- Link sections of the same page as `[x](#anchor)`; boot pages as `../boot/x.md`, drivers
  `../drivers/x.md`, libraries `../libraries/x.md`, applications `../applications/x.md`, other
  modules `./x.md`. Check every anchor you link exists (`grep -n "^#" <page>`).
- Include only sections that have content.

## 5. Finish

1. Write `content/uefi_modules/<basename>.md`.
2. Add `[#<nn> <Name>.efi](./<basename>.md) — <short role>` to `content/uefi_modules/README.md`
   under the right vendor heading (`## Nokia`, `## Qualcomm`, `## EDK2`), in DXE-volume order. Check
   that the root `README.md` has `## [UEFI modules](content/uefi_modules/README.md)` after "Boot".
3. In `content/boot/uefi.md`: link the module's row of the DXE volume table to the new page, replace
   its `?` role if the analysis proves it, update "Boot flow" and "Open questions" with what it
   answers. Also fill in the role of the other modules whose protocol GUID the analysis identified
   (e.g. a protocol GUID equal to a driver's file GUID).
4. Propagate: grep `content` for the module name, its GUIDs (any case, with and without braces),
   variable names, file names, VID/PID, addresses and cookies, and turn mentions into links /
   fill "?" cells the module proves (e.g. the meaning of a boot flag written by a Windows library).
   Same rules as `.claude/skills/driver-doc/SKILL.md` §5: edit only the concerned lines, keep each
   page's line endings, don't upgrade a "?" without proof, list ambiguous matches for the user
   instead of editing.
5. If the scan met GUIDs you identified, add them to `KNOWN` in `scripts/efi_scan.py`.
6. Tell the user what remains unknown (and which module would answer it) and every other page you
   changed. Commit only if asked (convention: `add <basename>`).
