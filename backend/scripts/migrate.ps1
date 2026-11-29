$ErrorActionPreference = "Stop"
$BackendDir = Split-Path $PSScriptRoot -Parent
$AlembicExe = Join-Path $BackendDir ".venv\Scripts\alembic.exe"

Push-Location $BackendDir
try {
    & $AlembicExe upgrade head
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally {
    Pop-Location
}
