$ErrorActionPreference = "Stop"
$BackendDir = Split-Path $PSScriptRoot -Parent
$PytestExe = Join-Path $BackendDir ".venv\Scripts\pytest.exe"
$RuffExe = Join-Path $BackendDir ".venv\Scripts\ruff.exe"

Push-Location $BackendDir
try {
    & $RuffExe check app tests alembic
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    & $RuffExe format --check app tests alembic
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    & $PytestExe --cov=app --cov-report=term-missing
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally {
    Pop-Location
}
