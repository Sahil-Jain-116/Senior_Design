# Optional Windows helper. Reads the ignored local header without printing the password.
$ErrorActionPreference = 'Stop'
$headerPath = Join-Path $PSScriptRoot '../wifi_credentials.h'
$header = Get-Content -LiteralPath $headerPath -Raw
function Read-StringDefine([string]$name) {
    $pattern = '(?m)^\s*#define\s+' + [regex]::Escape($name) + '\s+("(?:[^"\\]|\\.)*")'
    $match = [regex]::Match($header, $pattern)
    if (-not $match.Success) { throw "Missing string definition: $name" }
    return ConvertFrom-Json -InputObject $match.Groups[1].Value
}
$hotspotSsid = Read-StringDefine 'WIFI_SSID'
$hotspotPassword = Read-StringDefine 'WIFI_PASSWORD'
if ($hotspotSsid -ne 'Group55') { throw 'This bench helper expects Group55.' }
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[Windows.Networking.Connectivity.NetworkInformation, Windows.Networking.Connectivity, ContentType=WindowsRuntime] | Out-Null
[Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager, Windows.Networking.NetworkOperators, ContentType=WindowsRuntime] | Out-Null
[Windows.Networking.NetworkOperators.NetworkOperatorTetheringSessionAccessPointConfiguration, Windows.Networking.NetworkOperators, ContentType=WindowsRuntime] | Out-Null
[Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult, Windows.Networking.NetworkOperators, ContentType=WindowsRuntime] | Out-Null
$profile = [Windows.Networking.Connectivity.NetworkInformation]::GetInternetConnectionProfile()
if ($null -eq $profile) { throw 'No Internet connection profile available; configure Mobile hotspot in Windows Settings.' }
$manager = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager]::CreateFromConnectionProfile($profile)
if ($manager.TetheringOperationalState.ToString() -eq 'On') {
    if ($manager.GetCurrentAccessPointConfiguration().Ssid -ne $hotspotSsid) {
        throw 'A different hotspot is active; leave it unchanged.'
    }
} else {
    $config = New-Object Windows.Networking.NetworkOperators.NetworkOperatorTetheringSessionAccessPointConfiguration
    $config.Ssid = $hotspotSsid
    $config.Passphrase = $hotspotPassword
    $config.Band = 'TwoPointFourGigahertz'
    $config.AuthenticationKind = 'Wpa2'
    $operation = $manager.StartTetheringAsync($config)
    $asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.IsGenericMethodDefinition -and $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters().Count -eq 1
    } | Select-Object -First 1
    $task = $asTask.MakeGenericMethod([Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult]).Invoke($null, @($operation))
    if (-not $task.Wait(30000)) { throw 'Timed out waiting for hotspot start' }
    'Start result: ' + $task.Result.Status
    if ($task.Result.Status.ToString() -ne 'Success') { throw $task.Result.AdditionalErrorMessage }
}
'Hotspot state: ' + $manager.TetheringOperationalState
