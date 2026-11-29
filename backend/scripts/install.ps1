$ErrorActionPreference = "Stop"
$BackendDir = Split-Path $PSScriptRoot -Parent
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    $Py312 = "C:\Users\DELL\AppData\Local\Programs\Python\Python312\python.exe"
    if (Test-Path $Py312) {
        & $Py312 -m venv (Join-Path $BackendDir ".venv")
    } else {
        python -m venv (Join-Path $BackendDir ".venv")
    }
}

& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -e "$BackendDir[dev]"
