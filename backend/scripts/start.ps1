$ErrorActionPreference = "Stop"
$BackendDir = Split-Path $PSScriptRoot -Parent
$UvicornExe = Join-Path $BackendDir ".venv\Scripts\uvicorn.exe"

Push-Location $BackendDir
try {
    & $UvicornExe app.main:app --host 127.0.0.1 --port 8000
} finally {
    Pop-Location
}
