$ErrorActionPreference = 'Stop'
$packageMql5 = Join-Path $PSScriptRoot 'MQL5'
$destination = Join-Path $env:APPDATA 'MetaQuotes\Terminal\<TERMINAL_ID>\MQL5'

if ($destination -match '<TERMINAL_ID>') {
    throw 'Edit <TERMINAL_ID> to the target terminal folder name first, or copy MQL5 contents manually.'
}
if (-not (Test-Path -LiteralPath $packageMql5)) {
    throw "Package MQL5 folder not found: $packageMql5"
}
if (-not (Test-Path -LiteralPath (Split-Path -Parent $destination))) {
    throw "Terminal folder not found: $destination"
}

Write-Host "Copying package files into $destination"
Copy-Item -Path (Join-Path $packageMql5 '*') -Destination $destination -Recurse -Force
Write-Host 'Done. Presets remain in the separate Presets folder: load them through Strategy Tester -> Inputs -> Load.'
