# Family Assistant - stop project backend / H5 dev processes started from this workspace.
# Only processes whose command line matches this project's backend or frontend path, or listeners
# on the project ports whose command line matches project markers, are terminated.
$ErrorActionPreference = 'SilentlyContinue'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$backendDir = Join-Path $root 'source\backend'
$frontendDir = Join-Path $root 'source\frontend\app'
$backendPort = 5000
$h5Port = 5173

$envFile = Join-Path $backendDir '.env'
if (Test-Path $envFile) {
  $line = Get-Content $envFile -Encoding UTF8 | Where-Object { $_ -match '^\s*PORT\s*=' } | Select-Object -First 1
  if ($line) {
    $v = ($line -split '=', 2)[1].Trim()
    if ($v -match '^\d+$') { $backendPort = [int]$v }
  }
}

$stopped = New-Object System.Collections.Generic.List[int]
$seen = New-Object System.Collections.Generic.HashSet[int]

function Stop-ProjectProc([int]$procId, [string]$reason) {
  if ($procId -le 0 -or $procId -eq $PID) { return }
  if (-not $seen.Add($procId)) { return }
  $p = Get-CimInstance Win32_Process -Filter "ProcessId=$procId"
  if (-not $p) { return }
  Write-Output ("Stopping PID {0} ({1}) [{2}]" -f $procId, $p.Name, $reason)
  & taskkill.exe /PID $procId /T /F | Out-Null
  $stopped.Add($procId)
}

# 1) Processes whose command line clearly points into this project's backend or frontend directory.
$all = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine }
foreach ($p in $all) {
  $cmd = $p.CommandLine
  $name = $p.Name
  if ($name -match '^(python|pythonw|node|npm|npx|cmd)') {
    $escapedBackend = [regex]::Escape($backendDir)
    $escapedFrontend = [regex]::Escape($frontendDir)
    if ($cmd -match $escapedBackend -or $cmd -match $escapedFrontend) {
      Stop-ProjectProc -procId $p.ProcessId -reason 'project path in command line'
    }
  }
}

# 2) Port listeners on backend / H5 ports (guarded by command line markers).
foreach ($pair in @(@{ Port = $backendPort; Kind = 'backend' }, @{ Port = $h5Port; Kind = 'h5' })) {
  $port = $pair.Port
  $kind = $pair.Kind
  $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
  foreach ($c in $conns) {
    $procId = [int]$c.OwningProcess
    if ($procId -le 0 -or $procId -eq $PID) { continue }
    $p = Get-CimInstance Win32_Process -Filter "ProcessId=$procId"
    if (-not $p) { continue }
    $cmd = [string]$p.CommandLine
    if ($kind -eq 'backend' -and ($cmd -match 'run\.py' -or $cmd -match 'create_app' -or $cmd -match 'flask')) {
      Stop-ProjectProc -procId $procId -reason ("listener on port {0}" -f $port)
    } elseif ($kind -eq 'h5' -and $p.Name -match '^node' -and ($cmd -match 'uni|vite|npm|frontend\\app|frontend/app')) {
      Stop-ProjectProc -procId $procId -reason ("listener on port {0}" -f $port)
    } else {
      Write-Output ("Skip PID {0} ({1}) on port {2}: command line does not match project markers" -f $procId, $p.Name, $port)
    }
  }
}

Start-Sleep -Milliseconds 800
$remain = @()
foreach ($port in @($backendPort, $h5Port)) {
  if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) { $remain += $port }
}
if ($stopped.Count -eq 0) {
  Write-Output "No project processes needed to be stopped."
} else {
  Write-Output ("Stopped {0} process(es)." -f $stopped.Count)
}
if ($remain.Count -gt 0) {
  Write-Output ("Ports still listening (not owned by project markers): {0}" -f ($remain -join ', '))
}
exit 0
