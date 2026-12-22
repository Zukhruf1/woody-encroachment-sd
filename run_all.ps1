# Replicate the study on Windows with one command (tools to install first: see README.md, Instructions to Replicators):
#   powershell -ExecutionPolicy Bypass -File run_all.ps1
# First run: creates the Python environment, installs the packages and downloads the data (about 450 MB). Then rebuilds
# everything from raw data, compares it with the published tables, runs the checks and prints the main results. Arguments, if any, are stages of
# src/run_all.py, for example:  run_all.ps1 verify
Set-Location $PSScriptRoot
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$py = '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) {
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { Write-Host 'uv is not installed: see README.md'; exit 1 }
    uv venv --python 3.12 .venv
    uv pip install --python $py -r requirements.txt
    if ($LASTEXITCODE -ne 0) { Write-Host 'Python packages failed to install'; exit 1 }
    & $py src\run_all.py setup_r
    if ($LASTEXITCODE -ne 0) { exit 1 }
}
& $py src\run_all.py @args
exit $LASTEXITCODE
