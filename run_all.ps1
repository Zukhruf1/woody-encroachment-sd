# run_all.ps1: one-command pipeline for Windows PowerShell (equivalent to `make all` then `make verify`).
# Usage:  powershell -ExecutionPolicy Bypass -File run_all.ps1 [-FetchRelease] [-Download] [-CleanRoom]
param([switch]$Download, [switch]$CleanRoom, [switch]$FetchRelease)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$py = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$rs = 'C:\Program Files\R\R-4.5.3\bin\Rscript.exe'

function Invoke-Step([string]$exe, [string[]]$argList) {
    Write-Host ">> $exe $($argList -join ' ')"
    & $exe @argList
    if ($LASTEXITCODE -ne 0) { throw "Step failed (exit $LASTEXITCODE): $exe $($argList -join ' ')" }
}

if ($Download) {
    Push-Location src\01_download
    foreach ($s in 'download_static.py','download_wlfw_counties.py','download_nass.py','download_rap.py','download_nlcd.py','download_landfire_bps.py') {
        Invoke-Step $py @($s)
    }
    Pop-Location
}
if ($FetchRelease) { Invoke-Step $py @('src\01_download\fetch_release.py') }
if ($CleanRoom) { Invoke-Step $py @('src\cleanroom.py'); exit 0 }

$steps = @(
  @($py, 'src\01_download\check_sources.py'),
  @($py, 'src\02_clean\clean_tiger.py'), @($py, 'src\02_clean\clean_nass.py'),
  @($py, 'src\02_clean\clean_nrcs_payment.py'), @($py, 'src\02_clean\clean_deflator.py'), @($py, 'src\02_clean\clean_nrcs_fa.py'),
  @($py, 'src\02_clean\clean_wlfw.py'), @($py, 'src\02_clean\clean_regions.py'), @($py, 'src\02_clean\clean_landfire_bps.py'),
  @($py, 'src\02_clean\clean_rap_nlcd_zonal.py'), @($py, 'src\02_clean\build_panel.py'), @($py, 'src\02_clean\write_codebook.py'),
  @($py, 'src\03_analysis\accounting_identities.py'), @($py, 'src\03_analysis\partA_spatial.py'),
  @($py, 'src\03_analysis\partB_budget.py'), @($rs, 'src\03_analysis\partB_check.R'),
  @($py, 'src\04_models\partC_ppml.py'), @($rs, 'src\04_models\partC_ppml.R'), @($py, 'src\04_models\partC_compare.py'),
  @($py, 'src\04_models\partD_adoption.py'), @($py, 'src\06_report\assemble_hypotheses.py'),
  @($py, 'src\05_figures\maps.py'), @($py, 'src\05_figures\fig0_overview.py'), @($py, 'src\05_figures\figs_partA.py'),
  @($py, 'src\05_figures\figs_partB.py'), @($rs, 'src\05_figures\figs_partC.R'), @($rs, 'src\05_figures\figs_partD.R'),
  @($py, 'src\06_report\build_report.py'),
  @($py, 'src\06_report\url_recheck.py'), @($py, 'src\06_report\scorecard.py')
)
foreach ($s in $steps) { Invoke-Step $s[0] @($s[1]) }
& $py src\verify.py
exit $LASTEXITCODE
