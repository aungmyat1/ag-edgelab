# Verify terminal EAs/indicators/presets are unchanged since the recorded manifest.
# Run after any account login change to confirm no EA/indicator/config drift.
# Checks BOTH the demo terminal (9BB1...) and the live terminal (AB68...).
# Usage: powershell -File verify_terminal_artifacts.ps1

$demoTerm = "C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\9BB124B7D418C7FB69DF2865535BA9BF"
$liveTerm = "C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\AB68C0F94E5D36DCE8B3EA4E0FB9CA19"
$registry = "$demoTerm\edge lab\ag-edgelab\registry"

$manifests = @(
    @{ Name = "DEMO"; Term = $demoTerm; File = "$registry\terminal_artifacts_manifest.sha256" },
    @{ Name = "LIVE"; Term = $liveTerm; File = "$registry\terminal_artifacts_manifest_LIVE.sha256" }
)

$allChanged = @()
$allMissing = @()
$totalOk = 0

foreach ($m in $manifests) {
    if (-not (Test-Path $m.File)) {
        Write-Host "SKIP: manifest not found for $($m.Name): $($m.File)"
        continue
    }

    $expected = @{}
    Get-Content $m.File | ForEach-Object {
        if ($_ -match '^([0-9A-F]{64})\s+(.+)$') {
            $expected[$matches[2]] = $matches[1]
        }
    }

    $missing = @()
    $changed = @()
    $ok = 0

    foreach ($rel in $expected.Keys) {
        # LIVE manifest paths carry a LIVE\ prefix; strip it for the live root
        $full = Join-Path $m.Term ($rel -replace '^LIVE\\', '')
        if (-not (Test-Path $full)) {
            $missing += $rel
            continue
        }
        $h = (Get-FileHash $full -Algorithm SHA256).Hash
        if ($h -ne $expected[$rel]) {
            $changed += $rel
        } else {
            $ok++
        }
    }

    Write-Host "=== $($m.Name) Terminal Artifact Verification ==="
    Write-Host "  unchanged: $ok"
    Write-Host "  changed:   $($changed.Count)"
    Write-Host "  missing:   $($missing.Count)"

    if ($changed.Count -gt 0) {
        Write-Host "`nCHANGED FILES ($($m.Name)):"
        $changed | ForEach-Object { Write-Host "  $_" }
    }
    if ($missing.Count -gt 0) {
        Write-Host "`nMISSING FILES ($($m.Name)):"
        $missing | ForEach-Object { Write-Host "  $_" }
    }

    $totalOk += $ok
    $allChanged += $changed
    $allMissing += $missing
}

if ($allChanged.Count -eq 0 -and $allMissing.Count -eq 0) {
    Write-Host "`nPASS: All EAs, indicators, and presets match the recorded manifests ($totalOk files)."
    exit 0
} else {
    Write-Host "`nFAIL: Artifact drift detected. Investigate before trading."
    exit 1
}
