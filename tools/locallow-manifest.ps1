# locallow-manifest.ps1: tools/run-game.sh's list of what a folder holds: path, size and date (whole seconds, UTC) of every
# file and folder under -Root, tab-separated, "/" in paths, in ordinal order. Its top-level Logs/ is left out.
# In PowerShell because WSL takes 10 s to reach the same 2,000 entries through /mnt/c, twice a run (r164).
# Any error (a folder it cannot read, no such root) is exit 1: a short list must never pass for a whole one.
# The last line is END: a list cut short has none.
param([Parameter(Mandatory = $true)][string]$Root)
$ErrorActionPreference = 'Stop'
try {
  [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
  $lines = New-Object Collections.Generic.List[string]
  $todo = New-Object Collections.Generic.Stack[IO.DirectoryInfo]
  # \\?\ : no 260-character limit. LocalLow is a local drive, never a \\server path.
  $todo.Push((New-Object IO.DirectoryInfo ('\\?\' + $Root.TrimEnd('\'))))
  $skip = $todo.Peek().FullName.Length + 1
  while ($todo.Count) {
    foreach ($e in $todo.Pop().GetFileSystemInfos()) {
      $path = $e.FullName.Substring($skip).Replace('\', '/')
      if ($path -eq 'Logs') { continue }
      $size = 'dir'
      if ($e -is [IO.FileInfo]) { $size = $e.Length }
      # A link is listed, never entered: it may lead out of the folder, or round in a ring.
      elseif (-not ($e.Attributes -band [IO.FileAttributes]::ReparsePoint)) { $todo.Push($e) }
      $lines.Add("$path`t$size`t$(([DateTimeOffset]$e.LastWriteTimeUtc).ToUnixTimeSeconds())")
    }
  }
  $lines.Sort([StringComparer]::Ordinal)
  $lines.Add('END')
  [Console]::Out.Write(($lines -join "`n") + "`n")
} catch { [Console]::Error.WriteLine("locallow-manifest: $_"); exit 1 }
