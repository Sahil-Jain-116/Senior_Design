$ErrorActionPreference = 'Stop'
$documentPath = 'C:\Users\XP\ECE445\design-review\ECE445_Design_Document_2026-10-02.docx'
$pdfPath = 'C:\Users\XP\ECE445\design-review\ECE445_Design_Document_2026-10-02.pdf'
$wordApp = New-Object -ComObject Word.Application
$wordApp.Visible = $false
$wordApp.DisplayAlerts = 0
try {
    $wordDoc = $wordApp.Documents.Open($documentPath, $false, $false)
    $wordDoc.Fields.Update() | Out-Null
    foreach ($toc in $wordDoc.TablesOfContents) { $toc.Update() }
    $wordDoc.Repaginate()
    $wordDoc.Save()
    $wordDoc.ExportAsFixedFormat($pdfPath, 17)
    Write-Output ('Pages: ' + $wordDoc.ComputeStatistics(2))
    $wordDoc.Close(0)
} finally {
    $wordApp.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($wordApp) | Out-Null
}
