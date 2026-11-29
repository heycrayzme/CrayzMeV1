$ErrorActionPreference = "Stop"
$FrontendDir = Split-Path $PSScriptRoot -Parent

Push-Location $FrontendDir
try {
    npm install
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally {
    Pop-Location
}
