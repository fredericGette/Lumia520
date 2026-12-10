# Flash the patched SBL3 to an unlocked Lumia 520 through mass-storage mode.
#
# Run this in an ELEVATED PowerShell (raw disk access requires Administrator;
# a low-integrity sandbox cannot do it and cannot trigger UAC):
#
#     Win+X -> "Windows PowerShell (Admin)" -> approve UAC
#     powershell -ExecutionPolicy Bypass -File flash_sbl3.ps1
#
# Prerequisite: the phone is already in mass-storage mode (hold the CAMERA button
# during boot, black screen; the phone enumerates as VID_05C6&PID_9006 with a
# "Qualcomm MMC Storage" disk).
#
# What it does (it stops at the first failed step, before anything is written
# if the backup or the patch fails):
#   1. Backs up the current SBL3 partition (sectors 0xA000-0xAFFF, 2 MiB) to
#      SBL3-backup.bin (an existing backup is never overwritten)
#   2. Patches the backup with patch_bootrom.py (adds the BOOTROM region, keeps
#      the wpi unlock patch) -> SBL3-patched.bin
#   3. Writes SBL3-patched.bin back to sector 0xA000
#   4. Reads the partition back and checks it is identical to SBL3-patched.bin
#
# Python 3 must be on the PATH (python.exe or the py launcher).

$ErrorActionPreference = 'Continue'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$log = Join-Path $here "flash_sbl3.log"
$tool = Join-Path $here "lumiatool.exe"
$patch = Join-Path $here "patch_bootrom.py"
$partSize = 0x200000

$backup = Join-Path $here "SBL3-backup.bin"
$patched = Join-Path $here "SBL3-patched.bin"
$verify = Join-Path $here "SBL3-verify.bin"

"=== $(Get-Date) - Lumia SBL3 back up + patch + flash ===" | Set-Content $log

function Log($msg) { $msg | Out-File $log -Append }
function Fail($msg) {
    Log "ABORT: $msg"
    Log "=== done (aborted) ==="
    Get-Content $log
    exit 1
}
function Sha1Of($path) {
    return (Get-FileHash -Algorithm SHA1 $path).Hash.ToLower()
}

# Python 3: python.exe, else the py launcher
$python = $null; $pyArgs = @()
if (Get-Command python -ErrorAction SilentlyContinue) { $python = "python" }
elseif (Get-Command py -ErrorAction SilentlyContinue) { $python = "py"; $pyArgs = @("-3") }
else { Fail "Python 3 not found on the PATH" }

# 1. Back up
Log "--- back up SBL3 ---"
if (Test-Path $backup) {
    Log "$backup already exists: kept as is (delete it to take a new backup)"
} else {
    & $tool read $backup *>> $log
    Log "read exit=$LASTEXITCODE"
    if ($LASTEXITCODE -ne 0) { Remove-Item $backup -ErrorAction SilentlyContinue; Fail "backup failed" }
}
if ((Get-Item $backup).Length -ne $partSize) { Fail "backup is not $partSize bytes" }
Log "backup sha1 = $(Sha1Of $backup)"

# 2. Patch
Log "--- patch ---"
Remove-Item $patched -ErrorAction SilentlyContinue
& $python @pyArgs $patch $backup $patched *>> $log
Log "patch exit=$LASTEXITCODE"
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $patched)) { Fail "patch failed, nothing was written to the phone" }
if ((Get-Item $patched).Length -ne $partSize) { Fail "patched image is not $partSize bytes" }
$patSha = Sha1Of $patched
Log "patched sha1 = $patSha"

# 3. Flash
Log "--- flash ---"
& $tool write $patched *>> $log
Log "write exit=$LASTEXITCODE"
if ($LASTEXITCODE -ne 0) {
    Fail "write failed: the SBL3 partition may be damaged. Do NOT reboot; restore it with: lumiatool write `"$backup`""
}

# 4. Verify
Log "--- verify ---"
Remove-Item $verify -ErrorAction SilentlyContinue
& $tool read $verify *>> $log
Log "read exit=$LASTEXITCODE"
if ($LASTEXITCODE -ne 0) { Fail "read-back failed: check again before rebooting" }
$vSha = Sha1Of $verify
Log "verify sha1 = $vSha"
if ($vSha -ne $patSha) {
    Fail "read-back does not match the patched image. Do NOT reboot; restore with: lumiatool write `"$backup`""
}
Log "FLASH OK (read-back matches)"

Log "=== done ==="
Get-Content $log
