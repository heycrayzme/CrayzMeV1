$ErrorActionPreference = "Stop"
$BackendDir = Split-Path $PSScriptRoot -Parent
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"

Push-Location $BackendDir
try {
    & $VenvPython -m app.seeds.cli
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally {
    Pop-Location
}
