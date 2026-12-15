# Regenerate deliverables from the checked native v0.3 design. No order submission.
param([string]$KiCadBin='C:/Program Files/KiCad/10.0/bin')
$ErrorActionPreference='Stop'
$projectPath=(Resolve-Path (Join-Path $PSScriptRoot '../v0.3')).Path
$cliPath=Join-Path $KiCadBin 'kicad-cli.exe'
$boardPath=Join-Path $projectPath 'Robot_V1.kicad_pcb'
$reviewPath=Join-Path $projectPath 'review'
$manufacturingPath=Join-Path $projectPath 'manufacturing_PROTO1'
# Use a task-local English export configuration without changing the user's UI.
$exportConfigPath=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../temp/pcb-v03/english-export-config'))
New-Item -ItemType Directory -Force -Path "$exportConfigPath/10.0" | Out-Null
[IO.File]::WriteAllText("$exportConfigPath/10.0/kicad_common.json", '{"system":{"language":"English"}}')
$previousConfigHome=$env:KICAD_CONFIG_HOME
$env:KICAD_CONFIG_HOME=$exportConfigPath
function Run-Export([string[]]$Arguments) {
    & $cliPath @Arguments
    if($LASTEXITCODE -ne 0){throw "Export failed (exit $LASTEXITCODE)"}
}
try {
Run-Export @('sch','export','pdf','--exclude-pdf-property-popups','-o',"$reviewPath/Robot_V1_v0.3_large_print.pdf","$projectPath/Robot_V1.kicad_sch")
Copy-Item -LiteralPath "$reviewPath/Robot_V1_v0.3_large_print.pdf" -Destination "$reviewPath/Robot_V1_v0.3.pdf"
Run-Export @('pcb','export','pdf','--layers','F.Cu,B.Cu,F.Silkscreen,F.Fab','--common-layers','Edge.Cuts','--black-and-white','--include-border-title','--mode-multipage','--scale','1','--crossout-DNP-footprints-on-fab-layers','-o',"$reviewPath/PCB_Layers_PROTO1.pdf",$boardPath)
Run-Export @('pcb','export','gerbers','--layers','F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts','--disable-aperture-macros','-o',"$manufacturingPath/",$boardPath)
Run-Export @('pcb','export','drill','--format','excellon','--excellon-separate-th','--generate-map','--map-format','pdf','--generate-report','--report-path',"$reviewPath/Drill_Report.txt",'-o',"$manufacturingPath/",$boardPath)
Run-Export @('pcb','export','pos','--format','csv','--units','mm','--side','front','--smd-only','--exclude-dnp','-o',"$reviewPath/Placement_PROTO1.csv",$boardPath)
foreach($side in @('top','bottom')) {
    $sideLabel=$side.ToUpperInvariant()
    Run-Export @('pcb','render','--width','1600','--height','1600','--side',$side,'--quality','high','--zoom','0.8','--background','opaque','-o',"$reviewPath/PCB_3D_${sideLabel}_PROTO1.png",$boardPath)
}
Run-Export @('pcb','render','--width','1800','--height','1500','--side','top','--quality','high','--zoom','0.7','--rotate','-25,0,25','--background','opaque','-o',"$reviewPath/PCB_3D_PROTO1.png",$boardPath)
Write-Output 'PROTO1 exports regenerated. Run independent manufacturing/stencil checks and visual review before packaging.'
} finally {
    $env:KICAD_CONFIG_HOME=$previousConfigHome
}
