$ErrorActionPreference = "Stop"
$path = "D:\KiểmThửPhầnMềm\Bao_cao_kiem_thu_v13.docx"
$pdf = "C:\Users\ADMIN\AppData\Local\Temp\opencode\preview_v13_final.pdf"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($path, $false, $false)
    $doc.Fields.Update() | Out-Null
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    $doc.Repaginate()
    $doc.Save()
    $doc.ExportAsFixedFormat($pdf, 17)
    $bad = 0
    foreach ($f in $doc.Fields) {
        if ($f.Result.Text -match "Error!|Bookmark not defined") { $bad++ }
    }
    Write-Output ("PAGES=" + $doc.ComputeStatistics(2))
    Write-Output ("FIELD_ERRORS=" + $bad)
    $doc.Close($false)
} finally {
    $word.Quit()
}
Write-Output ("PDF=" + (Test-Path $pdf))
