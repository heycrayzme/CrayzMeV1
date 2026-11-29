$ErrorActionPreference = "Stop"
$BackendDir = Split-Path $PSScriptRoot -Parent
$EnvExample = Join-Path $BackendDir ".env.example"
$EnvFile = Join-Path $BackendDir ".env"

if (-not (Test-Path $EnvFile)) {
    Copy-Item $EnvExample $EnvFile
    Write-Host "Created backend/.env from backend/.env.example"
} else {
    Write-Host "backend/.env already exists"
}
