param([switch]$Amostra)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$py = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
function Step([string[]]$a) {
    & $py @a
    if ($LASTEXITCODE -ne 0) { throw "Falhou: $($a -join ' ')" }
}
Step @('-m', 'pytest', '-q')
if ($Amostra) { Step @('src/ingest.py', '--years', '2025', '--ufs', '53', '52', '31') }
else { Step @('src/ingest.py') }
Step @('src/transform.py')
Step @('src/report.py')
Step @('src/liquidez.py')
Step @('src/painel.py')
