# Converts a PDF to a Word document (.docx) using the copy of Microsoft Word on this PC.
# Started by pdf_editor_app.py (Windows only, beta):
#   powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File word_export.ps1 -In a.pdf -Out b.docx
#
# It starts its own hidden Word, never one the user has open, and quits only that one.
# Its first line of output is "PID <n>": the process id of that Word (0 if unknown), so
# the app can end it on Cancel or after a timeout. Errors go to stderr, with exit code 1.
# The app turns off Word's "Word will now convert your PDF..." notice (in the registry)
# before starting this, and turns it back on afterwards.
param(
    [Parameter(Mandatory = $true)][string]$In,
    [Parameter(Mandatory = $true)][string]$Out
)
$ErrorActionPreference = 'Stop'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class JppWindows {
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern IntPtr FindWindow(string className, string title);
    [DllImport("user32.dll")]
    public static extern uint GetWindowThreadProcessId(IntPtr window, out uint processId);
}
"@

$word = $null
$doc = $null
$ours = $false       # true once we know this Word was started for us
$exitCode = 0
$before = @(Get-Process WINWORD -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })

try {
    # New-Object starts a new Word for automation; it doesn't take over the user's.
    $word = New-Object -ComObject Word.Application
    if ($word.Visible -or $word.Documents.Count -gt 0) {
        # Safety net: this is a Word someone is using. Don't touch it.
        throw "Word is busy in a way that can't be used for converting. Close Word and try again."
    }
    $ours = $true

    # Find this Word's process: give its (hidden) window a unique title and look it up.
    $wordPid = [uint32]0
    $tag = "JustPlainPDF-" + [guid]::NewGuid().ToString()
    $word.Caption = $tag
    $window = [JppWindows]::FindWindow("OpusApp", $tag)
    if ($window -ne [IntPtr]::Zero) { [void][JppWindows]::GetWindowThreadProcessId($window, [ref]$wordPid) }
    if ($wordPid -eq 0) {
        $new = @(Get-Process WINWORD -ErrorAction SilentlyContinue | Where-Object { $before -notcontains $_.Id })
        if ($new.Count -eq 1) { $wordPid = [uint32]$new[0].Id }
    }
    [Console]::Out.WriteLine("PID $wordPid")
    [Console]::Out.Flush()

    $word.Visible = $false
    $word.DisplayAlerts = 0          # wdAlertsNone
    $word.ScreenUpdating = $false

    # Documents.Open(FileName, ConfirmConversions, ReadOnly, AddToRecentFiles)
    $doc = $word.Documents.Open($In, $false, $true, $false)
    $doc.SaveAs2($Out, 12)           # wdFormatXMLDocument = .docx
    $doc.Close($false)               # SaveChanges = False
    $doc = $null
    [Console]::Out.WriteLine("DONE")
}
catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    $exitCode = 1
}
finally {
    if ($doc) { try { $doc.Close($false) } catch {} }
    if ($word) {
        if ($ours) { try { $word.Quit($false) } catch {} }
        try { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) } catch {}
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
exit $exitCode
