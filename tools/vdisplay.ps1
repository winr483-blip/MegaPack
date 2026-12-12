# Virtual monitor (Virtual Display Driver by MikeTheTech): attach/detach without admin rights.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File vdisplay.ps1 status|on|off [-Width 1920] [-Height 1080]
# "on" puts the virtual monitor diagonally below-right of the primary one, so the mouse does not wander there.
# Exit code: 0 = requested state reached, 1 = not reached, 2 = virtual adapter not found.
param(
    [Parameter(Position = 0)][ValidateSet('status', 'on', 'off')][string]$Action = 'status',
    [int]$Width = 1920,
    [int]$Height = 1080
)

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

public static class VDisp
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    public struct DISPLAY_DEVICE
    {
        public int cb;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string DeviceName;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 128)] public string DeviceString;
        public int StateFlags;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 128)] public string DeviceID;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 128)] public string DeviceKey;
    }

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    public struct DEVMODE
    {
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string dmDeviceName;
        public short dmSpecVersion, dmDriverVersion, dmSize, dmDriverExtra;
        public int dmFields, dmPositionX, dmPositionY, dmDisplayOrientation, dmDisplayFixedOutput;
        public short dmColor, dmDuplex, dmYResolution, dmTTOption, dmCollate;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string dmFormName;
        public short dmLogPixels;
        public int dmBitsPerPel, dmPelsWidth, dmPelsHeight, dmDisplayFlags, dmDisplayFrequency;
        public int dmICMMethod, dmICMIntent, dmMediaType, dmDitherType, dmReserved1, dmReserved2, dmPanningWidth, dmPanningHeight;
    }

    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern bool EnumDisplayDevices(string device, int index, ref DISPLAY_DEVICE dd, int flags);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern bool EnumDisplaySettings(string device, int mode, ref DEVMODE dm);
    [DllImport("user32.dll", CharSet = CharSet.Unicode, EntryPoint = "ChangeDisplaySettingsExW")] public static extern int Change(string device, ref DEVMODE dm, IntPtr hwnd, int flags, IntPtr param);
    [DllImport("user32.dll", CharSet = CharSet.Unicode, EntryPoint = "ChangeDisplaySettingsExW")] public static extern int Apply(IntPtr device, IntPtr dm, IntPtr hwnd, int flags, IntPtr param);
    [DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr value);
}
'@

[void][VDisp]::SetProcessDpiAwarenessContext([IntPtr](-4))   # physical pixels, not scaled ones

function Get-Adapters {
    $i = 0
    while ($true) {
        $dd = New-Object VDisp+DISPLAY_DEVICE
        $dd.cb = [Runtime.InteropServices.Marshal]::SizeOf($dd)
        if (-not [VDisp]::EnumDisplayDevices([NullString]::Value, $i, [ref]$dd, 0)) { break }   # $null would become ""
        $dd
        $i++
    }
}

function New-Mode {
    $dm = New-Object VDisp+DEVMODE
    $dm.dmSize = [Runtime.InteropServices.Marshal]::SizeOf($dm)
    $dm
}

function Get-Mode($name) {
    $dm = New-Mode
    if ([VDisp]::EnumDisplaySettings($name, -1, [ref]$dm)) { $dm }
}

function Show-State {
    foreach ($a in Get-Adapters) {
        if (-not ($a.StateFlags -band 1)) { continue }
        $m = Get-Mode $a.DeviceName
        $kind = if ($a.DeviceString -like '*Virtual Display*') { 'virtual' } else { 'physical' }
        $prim = if ($a.StateFlags -band 4) { ' primary' } else { '' }
        "$($a.DeviceName) $kind$prim $($m.dmPelsWidth)x$($m.dmPelsHeight)@$($m.dmDisplayFrequency) at $($m.dmPositionX),$($m.dmPositionY)"
    }
}

$virtual = Get-Adapters | Where-Object { $_.DeviceString -like '*Virtual Display*' } | Select-Object -First 1
if (-not $virtual) { 'virtual adapter not found (driver missing or disabled)'; exit 2 }

if ($Action -ne 'status') {
    $dm = New-Mode
    $dm.dmFields = 0x20 -bor 0x80000 -bor 0x100000          # position, width, height
    if ($Action -eq 'on') {
        $primary = Get-Adapters | Where-Object { $_.StateFlags -band 4 } | Select-Object -First 1
        $p = Get-Mode $primary.DeviceName
        $dm.dmFields = $dm.dmFields -bor 0x400000           # refresh rate
        $dm.dmPositionX = $p.dmPelsWidth
        $dm.dmPositionY = $p.dmPelsHeight
        $dm.dmPelsWidth = $Width
        $dm.dmPelsHeight = $Height
        $dm.dmDisplayFrequency = 60
    }
    # CDS_UPDATEREGISTRY | CDS_NORESET, then one apply call
    $r1 = [VDisp]::Change($virtual.DeviceName, [ref]$dm, [IntPtr]::Zero, 0x10000001, [IntPtr]::Zero)
    $r2 = [VDisp]::Apply([IntPtr]::Zero, [IntPtr]::Zero, [IntPtr]::Zero, 0, [IntPtr]::Zero)
    "change=$r1 apply=$r2 (0 = ok)"
    Start-Sleep -Seconds 2
}

Show-State
$attached = [bool]((Get-Adapters | Where-Object { $_.DeviceName -eq $virtual.DeviceName }).StateFlags -band 1)
"virtual attached: $attached"
if (($Action -eq 'on' -and -not $attached) -or ($Action -eq 'off' -and $attached)) { exit 1 }
exit 0
