$ErrorActionPreference = "Stop"
$FrontendDir = Split-Path $PSScriptRoot -Parent
$EnvExample = Join-Path $FrontendDir ".env.example"
$EnvLocal = Join-Path $FrontendDir ".env.local"

if (-not (Test-Path $EnvLocal)) {
    Copy-Item $EnvExample $EnvLocal
    Write-Host "Created frontend/.env.local from frontend/.env.example"
} else {
    Write-Host "frontend/.env.local already exists"
}
