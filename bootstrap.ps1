$ErrorActionPreference = 'Stop'

# Run this from the AnimeForge project folder. No third-party packages are required.
$PythonLauncher = Get-Command py -ErrorAction SilentlyContinue
if (-not (Test-Path '.venv\Scripts\python.exe')) {
    if ($PythonLauncher) {
        py -3 -m venv .venv
    } else {
        python -m venv .venv
    }
}

$VenvPython = Join-Path $PWD '.venv\Scripts\python.exe'
if (-not (Test-Path $VenvPython)) {
    throw 'Python 3 was not found. Install Python 3.10+ and try again.'
}

Write-Host "`n=== CHECKING ANIMEFORGE ===" -ForegroundColor Cyan
& $VenvPython --version
& $VenvPython -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'AnimeForge tests failed. The Drawing Studio was not started.' }

Write-Host "`n=== STARTING ANIMEFORGE DRAWING STUDIO ===" -ForegroundColor Green
Write-Host 'No external Python packages or AI API keys are needed for this alpha.' -ForegroundColor Gray
Write-Host 'Keep this window open while using the Studio. Press Ctrl+C to stop it.' -ForegroundColor Yellow
& $VenvPython -m stickmotion.cli studio
