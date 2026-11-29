$ErrorActionPreference = "Stop"
$FrontendDir = Split-Path $PSScriptRoot -Parent

Push-Location $FrontendDir
try {
    npm run dev
} finally {
    Pop-Location
}
