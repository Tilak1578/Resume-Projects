# Day 1 setup: run from the Equity folder in a VS Code PowerShell terminal:
#   powershell -ExecutionPolicy Bypass -File .\setup.ps1
$ErrorActionPreference = "Stop"

Write-Host "== Checking installed software =="
foreach ($cmd in @("python", "git", "docker", "java", "node", "aws", "terraform")) {
    $found = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($found) {
        $v = & $cmd --version 2>&1 | Select-Object -First 1
        Write-Host ("  [ok]      {0,-10} {1}" -f $cmd, $v)
    } else {
        Write-Host ("  [missing] {0}" -f $cmd)
    }
}

$pyver = python -c "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')"
if ([version]$pyver -lt [version]"3.11") { throw "Python 3.11+ is required, found $pyver" }

Write-Host "`n== Creating virtual environment (.venv) =="
if (-not (Test-Path ".venv")) { python -m venv .venv }
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt

Write-Host "`n== Git =="
if (-not (Test-Path ".git")) { git init; git branch -M main }

Write-Host "`n== Running Day 1 profile and tests =="
& .\.venv\Scripts\python.exe src\ingestion\profile_data.py | Out-Null
& .\.venv\Scripts\python.exe -m pytest -q
Write-Host "`nDone. Profile report: reports\day1_data_profile.md"
