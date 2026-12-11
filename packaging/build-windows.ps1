param([switch]$OneFolder)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$mode = if ($OneFolder) { '--onedir' } else { '--onefile' }
$output = if ($OneFolder) { 'onedir' } else { 'onefile' }

Push-Location $repoRoot
try {
    uv run --locked --group build --no-dev python -m PyInstaller $mode --windowed --noconfirm `
        --name 'Icon Maker' --distpath "dist/$output" --workpath "build/$output" `
        --specpath "build/$output" src/nc_icon_maker/__main__.py
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller failed with exit code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}
