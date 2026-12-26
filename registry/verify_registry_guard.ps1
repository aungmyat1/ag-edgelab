#requires -Version 5.1
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = "C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\9BB124B7D418C7FB69DF2865535BA9BF\edge lab\ag-edgelab"
$RegistryDir = Join-Path $RepoRoot "registry"
$TestsDir = Join-Path $RegistryDir "tests"
$DbPath = Join-Path $RegistryDir "edge_registry.db"

Write-Host "[guard] 1/4 Running pytest on $TestsDir ..." -ForegroundColor Cyan
python -m pytest $TestsDir -v
if ($LASTEXITCODE -ne 0) {
    Write-Error "[guard] BLOCKED: registry pytest suite failed (exit=$LASTEXITCODE)."
    exit 1
}

if (-not (Test-Path -LiteralPath $DbPath)) {
    Write-Error "[guard] BLOCKED: registry DB not found at $DbPath"
    exit 1
}

Write-Host "[guard] 2/4 Checking v_eligible_for_demo quarantine invariants ..." -ForegroundColor Cyan
$pyCheck = @'
import json
import sqlite3
import sys

db_path = sys.argv[1]
conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
try:
    violations = conn.execute(
        """
        SELECT
            v.version_id,
            v.strategy_id,
            COALESCE(ev.verdict, 'MISSING') AS verdict,
            COALESCE(ev.edge_verified, 0) AS verdict_verified,
            COALESCE(v.fail_closed_passed, 0) AS fail_closed_passed
        FROM v_eligible_for_demo v
        LEFT JOIN edge_verdicts ev ON ev.version_id = v.version_id
        WHERE
            ev.verdict = 'QUARANTINE'
            OR COALESCE(ev.edge_verified, 0) != 1
            OR COALESCE(v.fail_closed_passed, 0) != 1
            OR v.version_id LIKE 'PivotEmaRsiScalper%'
            OR v.version_id LIKE 'PivotEmaRsiGuard%'
            OR v.version_id LIKE 'PivotDailyScalper%'
        """
    ).fetchall()

    eligible_count = conn.execute("SELECT COUNT(*) FROM v_eligible_for_demo").fetchone()[0]
    quarantine_count = conn.execute(
        "SELECT COUNT(*) FROM edge_verdicts WHERE verdict = 'QUARANTINE'"
    ).fetchone()[0]
finally:
    conn.close()

result = {
    "eligible_count": eligible_count,
    "quarantine_count": quarantine_count,
    "violations": [
        {
            "version_id": r[0],
            "strategy_id": r[1],
            "verdict": r[2],
            "verdict_verified": r[3],
            "fail_closed_passed": r[4],
        }
        for r in violations
    ],
}
print(json.dumps(result))
sys.exit(1 if violations else 0)
'@

$jsonOut = $pyCheck | python - $DbPath
$exitCode = $LASTEXITCODE
$parsed = $jsonOut | ConvertFrom-Json

if ($exitCode -ne 0 -or @($parsed.violations).Count -gt 0) {
    Write-Error "[guard] BLOCKED: Quarantined or non-compliant strategy found in v_eligible_for_demo:"
    $parsed.violations | Format-Table -AutoSize | Out-String | Write-Error
    exit 1
}

Write-Host "[guard] 3/4 PASS (eligible=$($parsed.eligible_count), quarantined=$($parsed.quarantine_count))." -ForegroundColor Green

# 4/4 Adaptive-edge guard views (research tables must stay non-compliant-free)
Write-Host "[guard] 4/4 Checking adaptive-edge guard views ..." -ForegroundColor Cyan
$pyAe = @'
import json
import sqlite3
import sys

db_path = sys.argv[1]
conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
try:
    non_hyp = conn.execute("SELECT COUNT(*) FROM v_noncompliant_hypotheses").fetchone()[0]
    non_health = conn.execute("SELECT COUNT(*) FROM v_noncompliant_health").fetchone()[0]
    perm_mismatch = conn.execute("SELECT COUNT(*) FROM v_health_permission_mismatch").fetchone()[0]
finally:
    conn.close()
print(json.dumps({"noncompliant_hypotheses": non_hyp, "noncompliant_health": non_health, "health_permission_mismatch": perm_mismatch}))
bad = non_hyp + non_health + perm_mismatch
sys.exit(1 if bad else 0)
'@
$aeOut = $pyAe | python - $DbPath
$aeCode = $LASTEXITCODE
$ae = $aeOut | ConvertFrom-Json

if ($aeCode -ne 0 -or ($ae.noncompliant_hypotheses + $ae.noncompliant_health + $ae.health_permission_mismatch) -gt 0) {
    Write-Error "[guard] BLOCKED: adaptive-edge guard views report non-compliance:"
    Write-Error ($ae | Out-String)
    exit 1
}

Write-Host "[guard] 4/4 Adaptive-edge guard PASS (hyp=$($ae.noncompliant_hypotheses), health=$($ae.noncompliant_health), perm=$($ae.health_permission_mismatch))." -ForegroundColor Green
exit 0