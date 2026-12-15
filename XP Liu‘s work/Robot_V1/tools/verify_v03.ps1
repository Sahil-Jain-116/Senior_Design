# Repeat checks against saved native files; no schematic or PCB generation.
param([string]$KiCadBin='C:/Program Files/KiCad/10.0/bin',[string]$Python='python')
$ErrorActionPreference='Stop'
$projectPath=(Resolve-Path (Join-Path $PSScriptRoot '../v0.3')).Path
$cliPath=Join-Path $KiCadBin 'kicad-cli.exe'
function Run-Checked([string]$Exe,[string[]]$Arguments) {
    & $Exe @Arguments
    if($LASTEXITCODE -ne 0){throw "Check failed: $Exe (exit $LASTEXITCODE)"}
}
Run-Checked $cliPath @('sch','export','netlist','--format','kicadxml','-o',"$projectPath/review/Netlist.xml","$projectPath/Robot_V1.kicad_sch")
Run-Checked $cliPath @('sch','erc','--exit-code-violations','--format','json','-o',"$projectPath/review/ERC.json","$projectPath/Robot_V1.kicad_sch")
Run-Checked $Python @("$PSScriptRoot/check_v03.py")
Run-Checked $Python @("$PSScriptRoot/check_v03_power.py")
Run-Checked $cliPath @('pcb','drc','--schematic-parity','--exit-code-violations','--format','json','-o',"$projectPath/review/PCB_DRC.json","$projectPath/Robot_V1.kicad_pcb")
Run-Checked (Join-Path $KiCadBin 'python.exe') @("$PSScriptRoot/audit_v03_pcb.py")
Write-Output 'Digital checks passed. Physical release gates remain in PCB_Review_Report.txt.'
