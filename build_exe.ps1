# Builds the Windows .exe. Everything (PyInstaller's own cache, its work folder,
# and the final output) is routed to D: because C: has almost no free space -
# PyInstaller's default onefile mode also self-extracts to %TEMP% (on C:) on every
# launch, which would fail under that constraint, so this builds --onedir instead
# (a folder next to the .exe, no runtime extraction step).
$ErrorActionPreference = "Stop"

$venvPython = "D:\venvs\cme-trading-bot\Scripts\python.exe"
$distPath = "D:\CME_Trading_Bot_dist"
$workPath = "D:\pyinstaller-build\work"
$specPath = "D:\pyinstaller-build"
$env:PYINSTALLER_CONFIG_DIR = "D:\pyinstaller-cache"

if (-not (Test-Path "D:\venvs\cme-trading-bot\Scripts\pyinstaller.exe")) {
    uv pip install --python $venvPython "pyinstaller>=6.10"
}

& $venvPython -m PyInstaller `
    --noconfirm `
    --onedir `
    --windowed `
    --name "CME-Trading-Bot" `
    --paths src `
    --collect-all curl_cffi `
    --distpath $distPath `
    --workpath $workPath `
    --specpath $specPath `
    entrypoint.py

Write-Output ""
Write-Output "Build complete: $distPath\CME-Trading-Bot\CME-Trading-Bot.exe"
Write-Output "Copy the WHOLE 'CME-Trading-Bot' folder together if you move it (not just the .exe)."
