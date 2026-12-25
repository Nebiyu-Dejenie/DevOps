<#
.SYNOPSIS  Read-only health report for Windows Server. Changes nothing.
.EXAMPLE   .\Get-ServerHealth.ps1 -Service W32Time,MSSQLSERVER -Port db01.bank.lab:1433 -JsonPath C:\Reports\health.json
.NOTES     Exit code: number of FAIL results. Windows-only checks are skipped on other systems, so the logic can be tested everywhere.
#>
[CmdletBinding()]
param([string[]]$Service = @(), [string[]]$Port = @(), [int]$MinFreePercent = 15, [int]$MaxMemoryPercent = 90, [string]$JsonPath)
Set-StrictMode -Version Latest; $ErrorActionPreference = 'Stop'
$Service = @($Service -split ',' -ne ''); $Port = @($Port -split ',' -ne '')      # with 'pwsh -File' (Task Scheduler) a list arrives as ONE text
$onWindows = $PSVersionTable.PSEdition -eq 'Desktop' -or $IsWindows
$results = [System.Collections.Generic.List[object]]::new()
function Add-Result([string]$Check, [ValidateSet('PASS', 'FAIL', 'SKIP')][string]$State, [string]$Detail) { $results.Add([pscustomobject]@{ Check = $Check; State = $State; Detail = $Detail }) }
function Test-Tcp([string]$Target, [int]$TimeoutMs = 2000) {
    $name, $number = $Target -split ':(?=\d+$)'; $client = [System.Net.Sockets.TcpClient]::new()
    try { $client.ConnectAsync($name, [int]$number).Wait($TimeoutMs) -and $client.Connected } catch { $false } finally { $client.Dispose() }
}
foreach ($d in [System.IO.DriveInfo]::GetDrives() | Where-Object { $_.IsReady -and $_.DriveType -eq 'Fixed' -and $_.TotalSize -gt 1GB } | Sort-Object Name -Unique) {
    $free = [math]::Round(100 * $d.AvailableFreeSpace / $d.TotalSize, 1)
    Add-Result "Disk $($d.Name)" $(if ($free -ge $MinFreePercent) { 'PASS' } else { 'FAIL' }) "$free% free of $([math]::Round($d.TotalSize / 1GB)) GB"
}
foreach ($p in $Port) { $open = Test-Tcp $p; Add-Result "Port $p" $(if ($open) { 'PASS' } else { 'FAIL' }) $(if ($open) { 'connection accepted' } else { 'no connection' }) }
if ($onWindows) {
    $os = Get-CimInstance Win32_OperatingSystem
    $used = [math]::Round(100 * (1 - $os.FreePhysicalMemory / $os.TotalVisibleMemorySize), 1)
    Add-Result 'Memory' $(if ($used -le $MaxMemoryPercent) { 'PASS' } else { 'FAIL' }) "$used% used, started $($os.LastBootUpTime)"
    foreach ($s in $Service) { $x = Get-Service -Name $s -ErrorAction SilentlyContinue; Add-Result "Service $s" $(if ($x -and $x.Status -eq 'Running') { 'PASS' } else { 'FAIL' }) $(if ($x) { "$($x.Status)" } else { 'not found' }) }
    $auto = @(Get-CimInstance Win32_Service -Filter "StartMode='Auto' AND State<>'Running' AND DelayedAutoStart=FALSE" | Where-Object ExitCode -ne 0)
    Add-Result 'Automatic services' $(if ($auto.Count) { 'FAIL' } else { 'PASS' }) $(if ($auto.Count) { "stopped with an error: $($auto.Name -join ', ')" } else { 'all running or ended normally' })
    $events = @(Get-WinEvent -FilterHashtable @{ LogName = 'System'; Level = 1, 2; StartTime = (Get-Date).AddHours(-24) } -ErrorAction SilentlyContinue)
    Add-Result 'System log, 24 h' 'PASS' "$($events.Count) errors. Most frequent: $(($events | Group-Object ProviderName | Sort-Object Count -Descending | Select-Object -First 3 | ForEach-Object { "$($_.Name) x$($_.Count)" }) -join ', ')"
} else { foreach ($n in @('Memory', 'Automatic services', 'System log, 24 h') + $Service) { Add-Result $n 'SKIP' 'needs Windows' } }
$results | Format-Table -AutoSize -Wrap | Out-String -Width 160 | Write-Output
if ($JsonPath) { [pscustomobject]@{ Computer = [Environment]::MachineName; Time = (Get-Date).ToString('o'); Results = $results } | ConvertTo-Json -Depth 4 | Set-Content -Path $JsonPath -Encoding utf8 }
exit @($results | Where-Object State -eq 'FAIL').Count
