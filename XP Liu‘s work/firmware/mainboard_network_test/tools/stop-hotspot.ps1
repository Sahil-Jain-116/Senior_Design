$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[Windows.Networking.Connectivity.NetworkInformation, Windows.Networking.Connectivity, ContentType=WindowsRuntime] | Out-Null
[Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager, Windows.Networking.NetworkOperators, ContentType=WindowsRuntime] | Out-Null
[Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult, Windows.Networking.NetworkOperators, ContentType=WindowsRuntime] | Out-Null
$profile = [Windows.Networking.Connectivity.NetworkInformation]::GetInternetConnectionProfile()
$manager = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager]::CreateFromConnectionProfile($profile)
$configuration = $manager.GetCurrentAccessPointConfiguration()
if ($configuration.Ssid -ne 'Group55') { throw 'The active hotspot is not the expected Group55 network.' }
if ($manager.ClientCount -gt 1) { throw 'Other hotspot clients are connected; leave the hotspot running.' }
$operation = $manager.StopTetheringAsync()
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethodDefinition -and $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters().Count -eq 1
} | Select-Object -First 1
$task = $asTask.MakeGenericMethod([Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult]).Invoke($null, @($operation))
if (-not $task.Wait(15000)) { throw 'Hotspot stop timed out' }
'Stop result: ' + $task.Result.Status
if ($task.Result.Status.ToString() -ne 'Success') { throw 'Hotspot stop failed' }
'Hotspot state: ' + $manager.TetheringOperationalState
