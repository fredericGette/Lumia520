using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;
using Microsoft.Win32.SafeHandles;

static class Native
{
    [DllImport("setupapi.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    public static extern IntPtr SetupDiGetClassDevs(ref Guid ClassGuid, IntPtr Enumerator, IntPtr hwndParent, Int32 Flags);
    [DllImport("setupapi.dll", SetLastError = true)]
    public static extern Int32 SetupDiDestroyDeviceInfoList(IntPtr DeviceInfoSet);
    [DllImport("setupapi.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    public static extern bool SetupDiEnumDeviceInterfaces(IntPtr DeviceInfoSet, IntPtr DeviceInfoData, ref Guid InterfaceClassGuid, Int32 MemberIndex, ref SP_DEVICE_INTERFACE_DATA DeviceInterfaceData);
    [DllImport("setupapi.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    public static extern bool SetupDiGetDeviceInterfaceDetail(IntPtr DeviceInfoSet, ref SP_DEVICE_INTERFACE_DATA DeviceInterfaceData, IntPtr DeviceInterfaceDetailData, Int32 DeviceInterfaceDetailDataSize, ref Int32 RequiredSize, IntPtr DeviceInfoData);
    [StructLayout(LayoutKind.Sequential)]
    public struct SP_DEVICE_INTERFACE_DATA { public Int32 cbSize; public Guid InterfaceClassGuid; public Int32 Flags; public IntPtr Reserved; }

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    public static extern SafeFileHandle CreateFile(string lpFileName, UInt32 dwDesiredAccess, Int32 dwShareMode, IntPtr lpSecurityAttributes, Int32 dwCreationDisposition, Int32 dwFlagsAndAttributes, Int32 hTemplateFile);
    [DllImport("winusb.dll", SetLastError = true)]
    public static extern bool WinUsb_Initialize(SafeFileHandle DeviceHandle, ref IntPtr InterfaceHandle);
    [DllImport("winusb.dll", SetLastError = true)]
    public static extern bool WinUsb_Free(IntPtr InterfaceHandle);
    [StructLayout(LayoutKind.Sequential)]
    public struct USB_INTERFACE_DESCRIPTOR { public byte bLength; public byte bDescriptorType; public byte bInterfaceNumber; public byte bAlternateSetting; public byte bNumEndpoints; public byte bInterfaceClass; public byte bInterfaceSubClass; public byte bInterfaceProtocol; public byte iInterface; }
    [StructLayout(LayoutKind.Sequential)]
    public struct WINUSB_PIPE_INFORMATION { public Int32 PipeType; public byte PipeId; public ushort MaximumPacketSize; public byte Interval; }
    [DllImport("winusb.dll", SetLastError = true)]
    public static extern bool WinUsb_QueryInterfaceSettings(IntPtr InterfaceHandle, Byte AlternateInterfaceNumber, out USB_INTERFACE_DESCRIPTOR UsbAltInterfaceDescriptor);
    [DllImport("winusb.dll", SetLastError = true)]
    public static extern bool WinUsb_QueryPipe(IntPtr InterfaceHandle, Byte AlternateInterfaceNumber, Byte PipeIndex, out WINUSB_PIPE_INFORMATION PipeInformation);
    [DllImport("winusb.dll", SetLastError = true)]
    public static extern unsafe bool WinUsb_WritePipe(IntPtr InterfaceHandle, byte PipeID, byte* pBuffer, uint BufferLength, out uint LengthTransferred, IntPtr Overlapped);

    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern bool ReadFile(SafeFileHandle hFile, byte[] lpBuffer, uint nNumberOfBytesToRead, out uint lpNumberOfBytesRead, IntPtr lpOverlapped);
    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern bool WriteFile(SafeFileHandle hFile, byte[] lpBuffer, uint nNumberOfBytesToWrite, out uint lpNumberOfBytesWritten, IntPtr lpOverlapped);
    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern uint SetFilePointer(SafeFileHandle hFile, int lDistanceToMove, IntPtr lpDistanceToMoveHigh, uint dwMoveMethod);
}

static class LumiaTool
{
    const string GUID_APOLLO = "{7EAFF726-34CC-4204-B09D-F95471B873CF}";
    const string GUID_CARE = "{0FD3B15C-D457-45D8-A779-C2B2C9F9D0FD}";
    const string GUID_DISK = "{53F56307-B6BF-11D0-94F2-00A0C91EFB8B}";
    const string QUALCOMM_MARKER = "ven_qualcomm&prod_mmc_storage";
    const long SBL3_SECTOR = 0xA000;
    const int SBL3_PARTITION_SECTORS = 0x1000;

    static List<string> FindDevicePaths(string guidStr)
    {
        var list = new List<string>();
        Guid guid = new Guid(guidStr);
        IntPtr devInfoSet = Native.SetupDiGetClassDevs(ref guid, IntPtr.Zero, IntPtr.Zero, 2 | 0x10);
        if (devInfoSet == new IntPtr(-1)) return list;
        try
        {
            int idx = 0;
            while (true)
            {
                var iface = new Native.SP_DEVICE_INTERFACE_DATA();
                iface.cbSize = Marshal.SizeOf(iface);
                if (!Native.SetupDiEnumDeviceInterfaces(devInfoSet, IntPtr.Zero, ref guid, idx, ref iface))
                {
                    if (Marshal.GetLastWin32Error() == 259) break;
                    return list;
                }
                int needed = 0;
                Native.SetupDiGetDeviceInterfaceDetail(devInfoSet, ref iface, IntPtr.Zero, 0, ref needed, IntPtr.Zero);
                IntPtr detail = Marshal.AllocHGlobal(needed);
                try
                {
                    Marshal.WriteInt32(detail, IntPtr.Size == 4 ? 4 + Marshal.SystemDefaultCharSize : 8);
                    if (Native.SetupDiGetDeviceInterfaceDetail(devInfoSet, ref iface, detail, needed, ref needed, IntPtr.Zero))
                        list.Add(Marshal.PtrToStringUni(new IntPtr(detail.ToInt64() + 4)));
                }
                finally { Marshal.FreeHGlobal(detail); }
                idx++;
            }
        }
        finally { Native.SetupDiDestroyDeviceInfoList(devInfoSet); }
        return list;
    }

    static List<string> FindCarePaths()
    {
        var l = new List<string>();
        l.AddRange(FindDevicePaths(GUID_APOLLO));
        l.AddRange(FindDevicePaths(GUID_CARE));
        return l;
    }

    static void SendOnPath(string path, string cmd4)
    {
        SafeFileHandle h = Native.CreateFile(path, 0xC0000000, 3, IntPtr.Zero, 3, 0x40000080, 0);
        if (h.IsInvalid) { Console.WriteLine("ERROR: CreateFile failed (" + Marshal.GetLastWin32Error() + ")"); Environment.Exit(1); }
        IntPtr winusb = IntPtr.Zero;
        if (!Native.WinUsb_Initialize(h, ref winusb)) { Console.WriteLine("ERROR: WinUsb_Initialize failed"); Environment.Exit(1); }
        try
        {
            Native.USB_INTERFACE_DESCRIPTOR desc;
            Native.WinUsb_QueryInterfaceSettings(winusb, 0, out desc);
            byte outPipe = 0;
            for (byte p = 0; p < desc.bNumEndpoints; p++)
            {
                Native.WINUSB_PIPE_INFORMATION pi;
                Native.WinUsb_QueryPipe(winusb, 0, p, out pi);
                if ((pi.PipeId & 0x80) == 0) outPipe = pi.PipeId;
            }
            byte[] cmd = { (byte)cmd4[0], (byte)cmd4[1], (byte)cmd4[2], (byte)cmd4[3] };
            uint written;
            unsafe { fixed (byte* p = cmd) { if (!Native.WinUsb_WritePipe(winusb, outPipe, p, 4, out written, IntPtr.Zero)) { Console.WriteLine("WritePipe: device gone (expected on reboot)."); return; } } }
            Console.WriteLine(cmd4 + " sent (" + written + " bytes).");
        }
        finally { Native.WinUsb_Free(winusb); h.Dispose(); }
    }

    static void SendNok(string cmd4)
    {
        var paths = FindCarePaths();
        if (paths.Count == 0) { Console.WriteLine("ERROR: no CareConnectivity/Apollo device found."); Environment.Exit(1); }
        Console.WriteLine("device: " + paths[0]);
        SendOnPath(paths[0], cmd4);
    }

    // NOKR (reboot to bootloader) then catch the brief 066E window and send NOKM.
    static void MassStorage()
    {
        var paths = FindCarePaths();
        if (paths.Count == 0) { Console.WriteLine("ERROR: no CareConnectivity/Apollo device found (phone in WP8.1, USB connected?)."); Environment.Exit(1); }
        Console.WriteLine("sending NOKR via " + paths[0] + " ...");
        Thread t = new Thread(() => { try { SendOnPath(paths[0], "NOKR"); } catch (Exception) { } });
        t.IsBackground = true;
        t.Start();

        // poll for 066E bootloader mode
        string p66 = null;
        for (int i = 0; i < 60; i++)
        {
            Thread.Sleep(500);
            foreach (var p in FindCarePaths())
            {
                if (p.IndexOf("066E", StringComparison.OrdinalIgnoreCase) >= 0) { p66 = p; break; }
            }
            if (p66 != null) break;
            if (i % 4 == 0) Console.Write(".");
        }
        Console.WriteLine();
        if (p66 == null) { Console.WriteLine("ERROR: did not observe 066E bootloader mode within 30s."); Environment.Exit(1); }
        Console.WriteLine("bootloader (066E) detected: " + p66);
        Console.WriteLine("sending NOKM ...");
        SendOnPath(p66, "NOKM");
        Console.WriteLine("Phone should now switch to mass-storage (05C6:9006).");
    }

    static string FindQualcommDiskPath()
    {
        foreach (var p in FindDevicePaths(GUID_DISK))
            if (p.IndexOf(QUALCOMM_MARKER, StringComparison.OrdinalIgnoreCase) >= 0) return p;
        return null;
    }

    static void FindDisk()
    {
        for (int i = 0; i < 30; i++)
        {
            string p = FindQualcommDiskPath();
            if (p != null) { Console.WriteLine("FOUND: " + p); return; }
            Console.Write("."); Thread.Sleep(1000);
        }
        Console.WriteLine("\nERROR: Qualcomm MMC Storage disk not found.");
        Environment.Exit(1);
    }

    static SafeFileHandle OpenDisk()
    {
        string path = FindQualcommDiskPath();
        if (path == null) { Console.WriteLine("ERROR: Qualcomm MMC Storage disk not found."); Environment.Exit(1); }
        Console.WriteLine("Disk path: " + path);
        SafeFileHandle h = Native.CreateFile(path, 0xC0000000, 3, IntPtr.Zero, 3, 0x80, 0);
        if (h.IsInvalid) { Console.WriteLine("ERROR: CreateFile(disk) failed (" + Marshal.GetLastWin32Error() + "). Run as Administrator?"); Environment.Exit(1); }
        return h;
    }

    const int CHUNK = 64 * 1024;

    static void ReadSbl3(string outFile)
    {
        using (var h = OpenDisk())
        {
            Native.SetFilePointer(h, unchecked((int)(SBL3_SECTOR * 512)), IntPtr.Zero, 0);
            byte[] buf = new byte[SBL3_PARTITION_SECTORS * 512];
            byte[] chunk = new byte[CHUNK];
            int total = 0;
            while (total < buf.Length)
            {
                uint n;
                if (!Native.ReadFile(h, chunk, (uint)Math.Min(CHUNK, buf.Length - total), out n, IntPtr.Zero) || n == 0)
                { Console.WriteLine("ERROR: ReadFile failed after " + total + " bytes (" + Marshal.GetLastWin32Error() + ")"); Environment.Exit(1); }
                Array.Copy(chunk, 0, buf, total, (int)n);
                total += (int)n;
            }
            File.WriteAllBytes(outFile, buf);
            Console.WriteLine("Read " + total + " bytes -> " + outFile);
        }
    }

    static void WriteSbl3(string inFile)
    {
        byte[] data = File.ReadAllBytes(inFile);
        Console.WriteLine("Input: " + inFile + " (" + data.Length + " bytes)");
        if (data.Length > SBL3_PARTITION_SECTORS * 512) { Console.WriteLine("ERROR: image too large"); Environment.Exit(1); }
        if (data.Length % 512 != 0) { Console.WriteLine("ERROR: image size is not a multiple of 512 bytes (pad it, see patch_bootrom.py)"); Environment.Exit(1); }
        using (var h = OpenDisk())
        {
            Native.SetFilePointer(h, unchecked((int)(SBL3_SECTOR * 512)), IntPtr.Zero, 0);
            byte[] chunk = new byte[CHUNK];
            int written = 0;
            while (written < data.Length)
            {
                int len = Math.Min(CHUNK, data.Length - written);
                Array.Copy(data, written, chunk, 0, len);
                uint n;
                if (!Native.WriteFile(h, chunk, (uint)len, out n, IntPtr.Zero) || n == 0)
                { Console.WriteLine("ERROR: WriteFile failed after " + written + " bytes (" + Marshal.GetLastWin32Error() + ")"); Environment.Exit(1); }
                written += (int)n;
            }
            Console.WriteLine("Wrote " + written + " bytes at sector 0x" + SBL3_SECTOR.ToString("X"));
        }
    }

    static int Main(string[] args)
    {
        if (args.Length < 1)
        {
            Console.WriteLine("lumiatool nokm|nokr|massstorage|find|read <out>|write <in>");
            return 1;
        }
        try
        {
            switch (args[0])
            {
                case "nokm": SendNok("NOKM"); break;
                case "nokr": SendNok("NOKR"); break;
                case "massstorage": MassStorage(); break;
                case "find": FindDisk(); break;
                case "read": ReadSbl3(args[1]); break;
                case "write": WriteSbl3(args[1]); break;
                default: Console.WriteLine("Unknown command: " + args[0]); return 1;
            }
            return 0;
        }
        catch (Exception e) { Console.WriteLine("EXCEPTION: " + e.Message); return 1; }
    }
}
