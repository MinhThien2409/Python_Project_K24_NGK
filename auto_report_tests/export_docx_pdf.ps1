param(
    [Parameter(Mandatory = $true)][string]$Docx,
    [Parameter(Mandatory = $true)][string]$Pdf
)

$ErrorActionPreference = "Stop"
$doc = $null
$word = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $doc = $word.Documents.Open($Docx, $false, $false)
    $doc.Fields.Update() | Out-Null
    $doc.Repaginate()
    $doc.Save()
    $doc.ExportAsFixedFormat($Pdf, 17)
    Write-Output ("PAGES=" + $doc.ComputeStatistics(2))
    $bad = 0
    foreach ($f in $doc.Fields) {
        if ($f.Result.Text -match "Error!|Bookmark not defined") { $bad++ }
    }
    Write-Output ("FIELD_ERRORS=" + $bad)
} finally {
    if ($doc -ne $null) {
        $doc.Close(0)
        [System.Runtime.InteropServices.Marshal]::ReleaseComObject($doc) | Out-Null
    }
    if ($word -ne $null) {
        try { $word.Quit() } catch { Write-Output ("WARN_QUIT=" + $_.Exception.Message) }
        try { [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null } catch { }
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
Write-Output ("PDF=" + $Pdf)
