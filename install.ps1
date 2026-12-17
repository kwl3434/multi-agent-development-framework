# MADF (formerly ai-setup) installer for Windows. Run from a reviewed checkout: powershell -File ./install.ps1
$ErrorActionPreference = 'Stop'
if (!$PSScriptRoot) { throw 'Run this installer from a local checkout.' }
& python -I (Join-Path $PSScriptRoot 'verify.py')
if ($LASTEXITCODE -ne 0) { throw 'Integrity check failed' }
& python -I (Join-Path $PSScriptRoot 'install.py')
exit $LASTEXITCODE
