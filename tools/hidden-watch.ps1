# hidden-watch.ps1: started by tools/run-game.sh beside a RUN_GAME_HIDDEN run (rimworld-miningworld r98), and proves that nothing
# of the game showed on Simon's desktop. Windows tells it of every window shown or brought to the front (SetWinEventHook, which
# keeps what came between two looks), and it looks at every window itself some 50 times a second. At the first window of this run's
# game that is visible or in front it stops that game, by PID: the RimWorld.exe started with our data folder, never Simon's own.
# The game's windows being created, hidden, reach it by the same road: "created" above 0 in END is the proof that it hears.
# Writes READY once it watches, HIT for each window seen, then END with its counts, into -Log. Ends when the file -Stop appears.
# -Control <process>: watch that program instead, stop nothing: proves the eyes work, on a window that is already open.
param([string]$Data, [string]$Log, [string]$Stop, [int]$MaxSeconds = 1200, [string]$Control = '')
$ErrorActionPreference = 'Stop'
Add-Type -ReferencedAssemblies System.Management -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Management;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

public static class HiddenWatch
{
    delegate void EventProc(IntPtr hook, uint ev, IntPtr hwnd, int idObject, int idChild, uint thread, uint time);
    delegate bool EnumProc(IntPtr hwnd, IntPtr l);
    [StructLayout(LayoutKind.Sequential)] struct MSG { public IntPtr hwnd; public uint message; public IntPtr w, l; public uint time; public int x, y; }
    [StructLayout(LayoutKind.Sequential)] struct RECT { public int l, t, r, b; }
    [DllImport("user32.dll")] static extern IntPtr SetWinEventHook(uint min, uint max, IntPtr mod, EventProc proc, uint pid, uint thread, uint flags);
    [DllImport("user32.dll")] static extern bool UnhookWinEvent(IntPtr hook);
    [DllImport("user32.dll")] static extern bool PeekMessage(out MSG m, IntPtr hwnd, uint min, uint max, uint remove);
    [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc proc, IntPtr l);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr hwnd, uint flags);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr hwnd, StringBuilder s, int max);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr hwnd, StringBuilder s, int max);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr hwnd, out RECT r);

    static string data, log, image;
    static bool control;
    static readonly Dictionary<uint, bool> ours = new Dictionary<uint, bool>(); // each process of that name: is it this run's?
    static readonly HashSet<string> hits = new HashSet<string>(), hidden = new HashSet<string>();
    static int events, created, polls;
    static long maxGap;

    static void Write(string line) { File.AppendAllText(log, line + "\n"); }

    static bool Ours(uint pid)
    {
        bool known;
        if (ours.TryGetValue(pid, out known)) return known;
        string name;
        try { using (Process p = Process.GetProcessById((int)pid)) name = p.ProcessName; }
        catch (Exception) { return false; }
        if (!name.Equals(image, StringComparison.OrdinalIgnoreCase)) return false;
        if (control) return ours[pid] = true;
        string line = null;
        using (var s = new ManagementObjectSearcher("SELECT CommandLine FROM Win32_Process WHERE ProcessId=" + pid))
            foreach (ManagementObject o in s.Get()) line = o["CommandLine"] as string;
        if (line == null) return false; // not told yet: asked again at the next look
        return ours[pid] = (line.Replace("\"", "") + " ").Contains("-savedatafolder=" + data + " ");
    }

    static string Describe(IntPtr h)
    {
        var title = new StringBuilder(200); var cls = new StringBuilder(200); RECT r;
        GetWindowText(h, title, 200); GetClassName(h, cls, 200); GetWindowRect(h, out r);
        return "'" + title + "' class " + cls + " at " + r.l + "," + r.t + " " + (r.r - r.l) + "x" + (r.b - r.t);
    }

    static void Hit(string how, IntPtr h, uint pid)
    {
        if (!hits.Add(how + h)) return;
        Write("HIT " + how + " pid " + pid + " " + (control ? "" : Describe(h) + " ") + DateTime.Now.ToString("HH:mm:ss.fff"));
        if (control) return;
        try { using (Process p = Process.GetProcessById((int)pid)) p.Kill(); Write("STOPPED pid " + pid); }
        catch (Exception e) { Write("STOP FAILED pid " + pid + " " + e.Message); }
    }

    static void OnEvent(IntPtr hook, uint ev, IntPtr h, int idObject, int idChild, uint thread, uint time)
    {
        if (idObject != 0 || idChild != 0 || h == IntPtr.Zero) return; // the window itself, not a part of it
        events++;
        uint pid; GetWindowThreadProcessId(h, out pid);
        if (ev == 0x8000) { if (pid != 0 && Ours(pid)) created++; return; }
        if (ev == 0x8001 || GetAncestor(h, 2) != h) return; // gone; or a child, which shows only if its parent does
        if (pid != 0 && Ours(pid)) Hit(ev == 3 ? "in front" : "shown", h, pid);
    }

    static bool OnWindow(IntPtr h, IntPtr l)
    {
        uint pid; GetWindowThreadProcessId(h, out pid);
        bool mine;
        if (!ours.TryGetValue(pid, out mine) || !mine) return true;
        if (IsWindowVisible(h)) Hit("visible", h, pid);
        else if (hidden.Add(h.ToString()) && !control) Write("hidden window " + Describe(h));
        return true;
    }

    public static void Run(string dataFolder, string logFile, string stopFile, int maxSeconds, string controlImage)
    {
        data = dataFolder; log = logFile; control = controlImage != ""; image = control ? controlImage : "RimWorld";
        EventProc onEvent = OnEvent; EnumProc onWindow = OnWindow;
        IntPtr shown = SetWinEventHook(0x8000, 0x8002, IntPtr.Zero, onEvent, 0, 0, 0), front = SetWinEventHook(3, 3, IntPtr.Zero, onEvent, 0, 0, 0);
        if (shown == IntPtr.Zero || front == IntPtr.Zero) { Write("FAILED: Windows refused the hook"); return; }
        Write("READY");
        Stopwatch clock = Stopwatch.StartNew();
        long last = 0;
        while (!File.Exists(stopFile) && clock.Elapsed.TotalSeconds < maxSeconds)
        {
            MSG m;
            while (PeekMessage(out m, IntPtr.Zero, 0, 0, 1)) { }
            if (polls % 5 == 0)
                foreach (Process p in Process.GetProcessesByName(image)) { Ours((uint)p.Id); p.Dispose(); }
            EnumWindows(onWindow, IntPtr.Zero);
            uint pid; IntPtr f = GetForegroundWindow(); GetWindowThreadProcessId(f, out pid);
            bool mine;
            if (ours.TryGetValue(pid, out mine) && mine) Hit("in front", f, pid);
            polls++;
            long now = clock.ElapsedMilliseconds;
            maxGap = Math.Max(maxGap, now - last); last = now;
            Thread.Sleep(15);
        }
        UnhookWinEvent(shown); UnhookWinEvent(front);
        GC.KeepAlive(onEvent); GC.KeepAlive(onWindow);
        int games = 0; foreach (bool b in ours.Values) if (b) games++;
        Write("END games " + games + " hidden-windows " + hidden.Count + " hits " + hits.Count + " looks " + polls + " widest-gap-ms " + maxGap + " created " + created + " events " + events);
    }
}
'@
try { [HiddenWatch]::Run($Data, $Log, $Stop, $MaxSeconds, $Control) }
catch { Add-Content -Path $Log -Value "FAILED: $_" }
# Not "exit": PowerShell never ended after its last line (seen, r98), and run-game.sh waits for it, holding the game lock.
[Diagnostics.Process]::GetCurrentProcess().Kill()
