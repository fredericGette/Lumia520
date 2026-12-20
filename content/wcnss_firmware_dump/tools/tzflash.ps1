<#
    tzflash.ps1 - read / patch / write the Lumia 520 TZ partition over raw eMMC.

    Run as Administrator, with the phone ALREADY in mass-storage mode
    (05C6:9006, "Qualcomm MMC Storage USB Device" showing up as a disk).
    You manage the NOKR/NOKM switch to and from mass-storage yourself.

    TZ partition : sectors 0xE000 .. 0xE3E7  (0x3E8 sectors = 0x7D000 = 512000 bytes)
    The scrub patch is one byte at image file offset 0xB84 : 0x01 -> 0x00
    (tzbsp_pil_unlock_xpu_zero: MOVS R1,#1 -> MOVS R1,#0).

    USAGE
      # 1. identify the phone's disk (look for Qualcomm / MMC, size ~ a few GB):
      .\tzflash.ps1 -Action list

      # 2. dump the live TZ partition (safe, read-only):
      .\tzflash.ps1 -Action read  -DriveNumber N -Out TZ-live.img

      # 3. make the patched image (file-only, no device):
      .\tzflash.ps1 -Action patch -In TZ-live.img -Out TZ-live-patched.img

      # 4. flash it (auto-backs-up current TZ first, verifies header, reads back):
      .\tzflash.ps1 -Action write -DriveNumber N -In TZ-live-patched.img

      # to roll back, just write the backup it made:
      .\tzflash.ps1 -Action write -DriveNumber N -In TZ-live.img

    Nothing is written unless -Action write, and even then only after the
    target-sector header check passes and you confirm (unless -Force).
#>
[CmdletBinding()]
param(
    [ValidateSet('list','read','patch','write')]
    [string]$Action = 'list',
    [int]$DriveNumber = -1,
    [string]$In,
    [string]$Out,
    [string]$Backup,
    [switch]$Force
)

$ErrorActionPreference = 'Stop'

# ---- TZ partition geometry -------------------------------------------------
$SECTOR      = 512
$TZ_SECTOR   = 0xE000           # start sector of the TZ partition
$TZ_SECTORS  = 0x3E8            # 1000 sectors
$TZ_BYTES    = $TZ_SECTORS * $SECTOR   # 0x7D000 = 512000
$TZ_OFFSET   = [int64]$TZ_SECTOR * $SECTOR
$PATCH_OFF   = 0xB84            # file offset of the scrub-selector byte
$PATCH_FROM  = 0x01
$PATCH_TO    = 0x00

# ---- Win32 raw-disk access -------------------------------------------------
if (-not ('Native.Disk' -as [type])) {
Add-Type -Namespace Native -Name Disk -MemberDefinition @'
    [DllImport("kernel32.dll", SetLastError=true, CharSet=System.Runtime.InteropServices.CharSet.Unicode)]
    public static extern Microsoft.Win32.SafeHandles.SafeFileHandle CreateFileW(
        string lpFileName, uint dwDesiredAccess, uint dwShareMode, System.IntPtr lpSecurityAttributes,
        uint dwCreationDisposition, uint dwFlagsAndAttributes, System.IntPtr hTemplateFile);

    [DllImport("kernel32.dll", SetLastError=true)]
    public static extern bool ReadFile(Microsoft.Win32.SafeHandles.SafeFileHandle h, byte[] buf,
        uint n, out uint read, System.IntPtr ov);

    [DllImport("kernel32.dll", SetLastError=true)]
    public static extern bool WriteFile(Microsoft.Win32.SafeHandles.SafeFileHandle h, byte[] buf,
        uint n, out uint written, System.IntPtr ov);

    [DllImport("kernel32.dll", SetLastError=true)]
    public static extern bool SetFilePointerEx(Microsoft.Win32.SafeHandles.SafeFileHandle h,
        long dist, out long newptr, uint method);

    [DllImport("kernel32.dll", SetLastError=true)]
    public static extern bool FlushFileBuffers(Microsoft.Win32.SafeHandles.SafeFileHandle h);
'@
}

$GENERIC_READ  = [uint32]2147483648   # 0x80000000
$GENERIC_WRITE = [uint32]1073741824   # 0x40000000
$FILE_SHARE_RW = [uint32]3
$OPEN_EXISTING = [uint32]3
$WRITE_THROUGH = [uint32]2147483648   # 0x80000000 FILE_FLAG_WRITE_THROUGH

function Resolve-OutPath([string]$p) {
    if ([IO.Path]::IsPathRooted($p)) { return $p }
    return [IO.Path]::GetFullPath((Join-Path (Get-Location).Path $p))
}
function Resolve-InPath([string]$p) {
    return (Resolve-Path -LiteralPath $p).Path
}

function Assert-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    $p  = New-Object Security.Principal.WindowsPrincipal($id)
    if (-not $p.IsInRole([Security.Principal.WindowsBuiltinRole]::Administrator)) {
        throw "Run this script from an elevated (Administrator) PowerShell."
    }
}

function Open-Disk([int]$n, [bool]$write) {
    $path = "\\.\PhysicalDrive$n"
    $access = if ($write) { [uint32]($GENERIC_READ -bor $GENERIC_WRITE) } else { $GENERIC_READ }
    $flags  = if ($write) { $WRITE_THROUGH } else { [uint32]0 }
    $h = [Native.Disk]::CreateFileW($path, $access, $FILE_SHARE_RW, [IntPtr]::Zero,
                                    $OPEN_EXISTING, $flags, [IntPtr]::Zero)
    if ($h.IsInvalid) {
        throw "CreateFile($path) failed, Win32 error $([Runtime.InteropServices.Marshal]::GetLastWin32Error()) (admin? correct drive?)."
    }
    return $h
}

function Seek-Disk($h, [int64]$offset) {
    $np = [int64]0
    if (-not [Native.Disk]::SetFilePointerEx($h, $offset, [ref]$np, 0)) {
        throw "SetFilePointerEx failed, Win32 error $([Runtime.InteropServices.Marshal]::GetLastWin32Error())."
    }
}

# read $count bytes (must be a multiple of $SECTOR) from current position
function Read-Chunked($h, [int]$count) {
    $buf = New-Object byte[] $count
    $chunk = 65536                      # 128 sectors
    $done = 0
    while ($done -lt $count) {
        $want = [math]::Min($chunk, $count - $done)
        $tmp  = New-Object byte[] $want
        $read = [uint32]0
        if (-not [Native.Disk]::ReadFile($h, $tmp, [uint32]$want, [ref]$read, [IntPtr]::Zero)) {
            throw "ReadFile failed at +$done, Win32 error $([Runtime.InteropServices.Marshal]::GetLastWin32Error())."
        }
        if ($read -eq 0) { throw "ReadFile returned 0 bytes at +$done." }
        [Array]::Copy($tmp, 0, $buf, $done, $read)
        $done += $read
    }
    return $buf
}

# write $buf (length must be a multiple of $SECTOR) at current position
function Write-Chunked($h, [byte[]]$buf) {
    $count = $buf.Length
    $chunk = 65536
    $done = 0
    while ($done -lt $count) {
        $want = [math]::Min($chunk, $count - $done)
        $tmp  = New-Object byte[] $want
        [Array]::Copy($buf, $done, $tmp, 0, $want)
        $written = [uint32]0
        if (-not [Native.Disk]::WriteFile($h, $tmp, [uint32]$want, [ref]$written, [IntPtr]::Zero)) {
            throw "WriteFile failed at +$done, Win32 error $([Runtime.InteropServices.Marshal]::GetLastWin32Error())."
        }
        if ($written -eq 0) { throw "WriteFile returned 0 bytes at +$done." }
        $done += $written
    }
    [void][Native.Disk]::FlushFileBuffers($h)
}

function Get-U32([byte[]]$b, [int]$off) { return [BitConverter]::ToUInt32($b, $off) }

# returns $true if the buffer's first 0x28 bytes look like a TZ boot image
function Test-TzHeader([byte[]]$b) {
    if ($b.Length -lt 0x28) { return $false }
    $id   = Get-U32 $b 0x00
    $load = Get-U32 $b 0x0C
    return (($id -eq 0x19) -and ($load -eq 0x2A000000))
}

function Show-TzHeader([byte[]]$b, [string]$label) {
    Write-Host ("  {0}: id=0x{1:X} load=0x{2:X8} imgsize=0x{3:X} codesize=0x{4:X}" -f `
        $label, (Get-U32 $b 0x00), (Get-U32 $b 0x0C), (Get-U32 $b 0x10), (Get-U32 $b 0x14))
    Write-Host ("        scrub byte @0x{0:X} = 0x{1:X2}  ({2})" -f `
        $PATCH_OFF, $b[$PATCH_OFF], $(if ($b[$PATCH_OFF] -eq $PATCH_TO) {'PATCHED / no scrub'} elseif ($b[$PATCH_OFF] -eq $PATCH_FROM) {'original / scrubs'} else {'UNEXPECTED'}))
}

function Sha1([byte[]]$b) {
    $sha = [Security.Cryptography.SHA1]::Create()
    return ([BitConverter]::ToString($sha.ComputeHash($b)) -replace '-','').ToLower()
}

# ---------------------------------------------------------------------------
switch ($Action) {

  'list' {
    Write-Host "Physical disks (identify the phone: Qualcomm / MMC, small size):`n"
    Get-CimInstance Win32_DiskDrive | Sort-Object Index | ForEach-Object {
        "{0,-4} {1,-32} {2,8} MB  {3}" -f `
            $_.Index, $_.Model, [math]::Round($_.Size/1MB), $_.PNPDeviceID
    }
    Write-Host "`nThen:  .\tzflash.ps1 -Action read -DriveNumber <Index> -Out TZ-live.img"
  }

  'read' {
    Assert-Admin
    if ($DriveNumber -lt 0) { throw "-DriveNumber is required for read (use -Action list first)." }
    if (-not $Out) { throw "-Out <file> is required for read." }
    $Out = Resolve-OutPath $Out
    $h = Open-Disk $DriveNumber $false
    try {
        Seek-Disk $h $TZ_OFFSET
        $buf = Read-Chunked $h $TZ_BYTES
    } finally { $h.Dispose() }
    Write-Host "Read 0x$($TZ_BYTES.ToString('X')) bytes from PhysicalDrive$DriveNumber sector 0x$($TZ_SECTOR.ToString('X'))."
    Show-TzHeader $buf 'on-disk'
    if (-not (Test-TzHeader $buf)) {
        Write-Warning "That sector does NOT look like a TZ image. Wrong drive? (This was only a read - nothing was written to the phone.)"
    }
    [IO.File]::WriteAllBytes($Out, $buf)
    Write-Host "Saved -> $Out   sha1 $(Sha1 $buf)"
  }

  'patch' {
    if (-not $In)  { throw "-In <TZ image> is required for patch." }
    if (-not $Out) { throw "-Out <file> is required for patch." }
    $In = Resolve-InPath $In; $Out = Resolve-OutPath $Out
    $buf = [IO.File]::ReadAllBytes($In)
    if ($buf.Length -ne $TZ_BYTES) { throw "Input is $($buf.Length) bytes, expected 0x$($TZ_BYTES.ToString('X')) ($TZ_BYTES)." }
    if (-not (Test-TzHeader $buf)) { throw "Input does not have a valid TZ header (id 0x19 / load 0x2A000000)." }
    Show-TzHeader $buf 'input '
    if ($buf[$PATCH_OFF] -eq $PATCH_TO) {
        Write-Host "Already patched (byte @0x$($PATCH_OFF.ToString('X')) is 0x00). Writing a copy anyway."
    } elseif ($buf[$PATCH_OFF] -ne $PATCH_FROM) {
        throw "Byte @0x$($PATCH_OFF.ToString('X')) is 0x$("{0:X2}" -f $buf[$PATCH_OFF]), expected 0x01. Wrong image/revision - aborting."
    }
    $buf[$PATCH_OFF] = $PATCH_TO
    [IO.File]::WriteAllBytes($Out, $buf)
    Write-Host "Patched byte @0x$($PATCH_OFF.ToString('X')): 0x01 -> 0x00"
    Write-Host "Saved -> $Out   sha1 $(Sha1 $buf)"
  }

  'write' {
    Assert-Admin
    if ($DriveNumber -lt 0) { throw "-DriveNumber is required for write." }
    if (-not $In) { throw "-In <image to flash> is required for write." }
    $In = Resolve-InPath $In
    if ($Backup) { $Backup = Resolve-OutPath $Backup }
    $img = [IO.File]::ReadAllBytes($In)
    if ($img.Length -ne $TZ_BYTES) { throw "Image is $($img.Length) bytes, expected 0x$($TZ_BYTES.ToString('X')) ($TZ_BYTES). Refusing." }
    if (-not (Test-TzHeader $img)) { throw "Image does not have a valid TZ header. Refusing." }

    # 1. read what is on the target now, and PROVE it is the TZ partition
    $rh = Open-Disk $DriveNumber $false
    try { Seek-Disk $rh $TZ_OFFSET; $cur = Read-Chunked $rh $TZ_BYTES } finally { $rh.Dispose() }
    Write-Host "Target PhysicalDrive$DriveNumber sector 0x$($TZ_SECTOR.ToString('X')):"
    Show-TzHeader $cur 'current'
    if (-not (Test-TzHeader $cur)) {
        throw "SAFETY STOP: target sector is NOT a TZ image. Wrong drive/offset. Nothing written."
    }

    # 2. auto-backup current contents
    if (-not $Backup) { $Backup = Resolve-OutPath ("TZ-live-backup-{0:yyyyMMdd-HHmmss}.img" -f (Get-Date)) }
    [IO.File]::WriteAllBytes($Backup, $cur)
    Write-Host "Backed up current TZ -> $Backup   sha1 $(Sha1 $cur)"

    # 3. show how the new image differs from what is there now
    $diff = @(); for ($i=0; $i -lt $TZ_BYTES; $i++) { if ($cur[$i] -ne $img[$i]) { $diff += $i } }
    Write-Host ("New image differs from current in {0} byte(s): {1}" -f $diff.Count, (($diff | ForEach-Object { "0x{0:X}" -f $_ }) -join ', '))
    Show-TzHeader $img 'to-flash'
    if ($img[$PATCH_OFF] -ne $PATCH_TO) {
        Write-Warning "Image to flash is NOT patched (scrub byte @0x$($PATCH_OFF.ToString('X')) != 0x00)."
    }
    if ($diff.Count -eq 0) { Write-Host "Image is identical to what is on the device. Nothing to do."; return }
    if ($diff.Count -gt 1 -and -not $Force) {
        throw "Image differs by more than the single scrub byte ($($diff.Count) bytes). If intentional (e.g. restoring a backup), re-run with -Force."
    }

    # 4. confirm
    if (-not $Force) {
        $ans = Read-Host "Write $($img.Length) bytes to PhysicalDrive$DriveNumber at sector 0x$($TZ_SECTOR.ToString('X'))? type YES"
        if ($ans -ne 'YES') { Write-Host "Aborted by user. Nothing written."; return }
    }

    # 5. write
    $wh = Open-Disk $DriveNumber $true
    try { Seek-Disk $wh $TZ_OFFSET; Write-Chunked $wh $img } finally { $wh.Dispose() }
    Write-Host "Wrote 0x$($TZ_BYTES.ToString('X')) bytes."

    # 6. read back and verify
    $vh = Open-Disk $DriveNumber $false
    try { Seek-Disk $vh $TZ_OFFSET; $rb = Read-Chunked $vh $TZ_BYTES } finally { $vh.Dispose() }
    $wantSha = Sha1 $img; $gotSha = Sha1 $rb
    Write-Host "read-back sha1 $gotSha"
    Write-Host "image     sha1 $wantSha"
    if ($gotSha -eq $wantSha) {
        Write-Host "FLASH OK - read-back matches. Reboot the phone out of mass-storage to run the patched TZ."
    } else {
        Write-Warning "READ-BACK MISMATCH. Do NOT reboot blind. Re-flash, or restore the backup: -Action write -In $Backup -Force"
    }
  }
}
