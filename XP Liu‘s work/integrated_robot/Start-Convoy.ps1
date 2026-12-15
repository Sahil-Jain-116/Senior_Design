param([string]$Leader, [string]$Follower, [string]$Camera, [string]$Calibration)
$ErrorActionPreference = 'Stop'
if (-not $Leader) { $Leader = Read-Host 'IP of the leader A motor board (Enter for follower-only)' }
if (-not $Follower) { $Follower = Read-Host 'IP of the follower B motor board' }
if (-not $Camera) { $Camera = Read-Host 'IP of the forward camera on B' }
$interpreter = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
$station = Join-Path $PSScriptRoot 'convoy_web.py'
$stationArgs = @('--open', '--bot', $Follower, '--camera', $Camera)
if ($Leader) { $stationArgs += @('--leader', $Leader) }
if ($Calibration) { $stationArgs += @('--calibration', $Calibration) }
& $interpreter -B $station @stationArgs
exit $LASTEXITCODE

