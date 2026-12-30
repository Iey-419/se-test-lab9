# sample_cpu.ps1 -- sample one process's CPU usage for experiment 6 (Windows).
#
# Usage (run in lab_kit\lab6):
#   $serverPid = (Get-NetTCPConnection -LocalPort 5001 -State Listen).OwningProcess
#   powershell -ExecutionPolicy Bypass -File .\sample_cpu.ps1 -ProcessId $serverPid -Seconds 55 -Label r1
#
# Output:
#   raw\cpu_<Label>.csv  with columns: time,cpu_pct_single_core,cpu_pct_whole_machine
#   a summary line on the console.
#
# cpu_pct_single_core: 100% means the process used one full logical CPU.
# cpu_pct_whole_machine: cpu_pct_single_core / logical processor count (Task Manager style).
# The script only reads TotalProcessorTime; it does not change the target process.

param(
    [Parameter(Mandatory = $true)]
    [int]$ProcessId,
    [int]$Seconds = 60,
    [double]$IntervalSeconds = 1,
    [string]$Label = "cpu"
)

$ErrorActionPreference = "Stop"

try {
    $proc = Get-Process -Id $ProcessId
} catch {
    Write-Error ("Process {0} not found: {1}" -f $ProcessId, $_.Exception.Message)
    exit 2
}

$nproc = [Environment]::ProcessorCount
$rawDir = Join-Path $PSScriptRoot "raw"
if (-not (Test-Path $rawDir)) {
    New-Item -ItemType Directory -Path $rawDir | Out-Null
}
$outFile = Join-Path $rawDir ("cpu_{0}.csv" -f $Label)
"time,cpu_pct_single_core,cpu_pct_whole_machine" | Set-Content -Encoding UTF8 -Path $outFile

$start = Get-Date
$prevTime = $start
$prevCpu = $proc.TotalProcessorTime.TotalSeconds
$samples = @()

while (((Get-Date) - $start).TotalSeconds -lt $Seconds) {
    Start-Sleep -Milliseconds ([int]($IntervalSeconds * 1000))
    try {
        $proc.Refresh()
        $nowTime = Get-Date
        $nowCpu = $proc.TotalProcessorTime.TotalSeconds
    } catch {
        Write-Output ("Process {0} is gone; sampling stopped." -f $ProcessId)
        break
    }

    $dt = ($nowTime - $prevTime).TotalSeconds
    if ($dt -le 0) { continue }

    $single = (($nowCpu - $prevCpu) / $dt) * 100
    $whole = $single / $nproc
    $samples += $single

    $line = "{0},{1:F1},{2:F1}" -f $nowTime.ToString("HH:mm:ss"), $single, $whole
    Add-Content -Encoding UTF8 -Path $outFile -Value $line

    $prevTime = $nowTime
    $prevCpu = $nowCpu
}

$sorted = @($samples | Sort-Object)
$count = $sorted.Count
if ($count -eq 0) {
    $median = 0.0
    $max = 0.0
    $min = 0.0
} else {
    $mid = [int][math]::Floor($count / 2)
    if (($count % 2) -eq 1) {
        $median = [double]$sorted[$mid]
    } else {
        $median = ([double]$sorted[$mid - 1] + [double]$sorted[$mid]) / 2.0
    }
    $max = [double]$sorted[$count - 1]
    $min = [double]$sorted[0]
}

Write-Output ("PID={0} samples={1} interval={2}s; single-core CPU%: median={3:F1} min={4:F1} max={5:F1}; whole-machine median={6:F1}% (logical processors={7})" -f $ProcessId, $count, $IntervalSeconds, $median, $min, $max, ($median / $nproc), $nproc)
Write-Output ("file: {0}" -f $outFile)
