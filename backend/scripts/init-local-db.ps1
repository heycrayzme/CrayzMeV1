param(
    [int]$Port = 5434,
    [string]$DataDir = (Join-Path $PSScriptRoot "..\.pgdata"),
    [string]$LogFile = (Join-Path $PSScriptRoot "..\.pgdata\postgres.log")
)

$ErrorActionPreference = "Stop"
$PgBin = Split-Path (Get-Command psql.exe).Source -Parent
$InitDb = Join-Path $PgBin "initdb.exe"
$PgCtl = Join-Path $PgBin "pg_ctl.exe"
$Psql = Join-Path $PgBin "psql.exe"

$ResolvedDataDir = [System.IO.Path]::GetFullPath($DataDir)

if (-not (Test-Path (Join-Path $ResolvedDataDir "PG_VERSION"))) {
    New-Item -ItemType Directory -Force -Path $ResolvedDataDir | Out-Null
    & $InitDb -D $ResolvedDataDir -U postgres -A trust --encoding=UTF8 --locale=C | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "initdb failed with exit code $LASTEXITCODE" }
}

$statusOutput = & $PgCtl -D $ResolvedDataDir status 2>&1
if ($LASTEXITCODE -ne 0) {
    $PgOpts = "`"-h 127.0.0.1 -p $Port`""
    $proc = Start-Process -FilePath $PgCtl -ArgumentList @("-D", $ResolvedDataDir, "-l", $LogFile, "-o", $PgOpts, "-w", "start") -WindowStyle Hidden -Wait -PassThru
    if ($proc.ExitCode -ne 0) { throw "pg_ctl start failed with exit code $($proc.ExitCode)" }
}

$sql = @'
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'crayzme_app') THEN
        CREATE ROLE crayzme_app LOGIN PASSWORD 'crayzme_local_dev_only';
    END IF;
END
$$;
SELECT 'CREATE DATABASE crayzme_v1_dev OWNER crayzme_app'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'crayzme_v1_dev')\gexec
SELECT 'CREATE DATABASE crayzme_v1_test OWNER crayzme_app'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'crayzme_v1_test')\gexec
'@

$sql | & $Psql -h 127.0.0.1 -p $Port -U postgres -d postgres -v ON_ERROR_STOP=1 | Out-Host
if ($LASTEXITCODE -ne 0) { throw "Database role/database bootstrap failed" }

Write-Host "Local PostgreSQL ready on 127.0.0.1:$Port (crayzme_v1_dev, crayzme_v1_test)."
