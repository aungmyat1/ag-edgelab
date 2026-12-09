"""
Stage the OFFLINE ``BTCUSD_PINNED`` tester package for LSR v010.

Kept strictly separate from the acquisition terminal:

    acquisition terminal  ->  broker session, raw bounded export, gets destroyed
    offline tester        ->  no login, no network, imported data only

Staged contents: pinned engine binaries, the pinned candidate source/EX5/SET,
the admitted M1 import view, the tester INIs, and the engineering fixtures.
No credentials, no server lists, no caches, no chart profiles.

The stage function refuses when the pins are unresolved, because launching a
tester that will `INIT_FAILED` on unpinned values produces noise, not evidence.
Use ``--stage-inert`` to prepare the tree without admitting anything.

Exit codes: 0 staged/checked, 1 refused.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

INSTALL = Path(r"C:\Program Files\VT Markets (Pty) MT5 Terminal")
EXPECTED_BUILD_SHA = "b647454e42cdb56fb750738f2f1497577e71cf9dd9593ac37f500048b688e67f"
CANDIDATE = ROOT / "config/research/liquidity_sweep_reclaim_v010"
EXPECTED_ARTIFACTS = {
    "LiquiditySweepReclaim_v010_RegimeON.mq5":
        "b9978a3ac4fcb9d702022b02e549d66ce1dcb3c0211754e1febb306a8a1aecea",
    "LiquiditySweepReclaim_v010_RegimeON.set":
        "600f3442bdf012c2a9d5de71f537834e3f3895cf3bbb502a4ba17b4dca630554",
    "D1PivotGuard.mqh":
        "179b52e0d34edc7cb76ff752774528f41064430b57e7809ab9749ff57f404495",
    "LSR_V010_Guards.mqh":
        "765de4f1273c9ac93ffb2b7da2bae8b66fe3750d45ae684a7bc80e16404e33f3",
}
EXPECTED_EX5 = {
    "path": Path(r"D:\edge lab bybit\lsr-v010-build\build-20261210-03"
                 r"\MQL5\Experts\LiquiditySweepReclaim_v010_RegimeON.ex5"),
    "sha256": "69e1d16ff7ff3d20acdf27cdb718e75d99857b662b3dae6ae73124ecc5740fbf",
}
ENGINES = ("terminal64.exe", "metatester64.exe", "MetaEditor64.exe")
SMOKE_START, SMOKE_END = "2025.01.05", "2025.01.07"


class StageError(ValueError):
    """Refusing to produce an unsafe or unpinned tester package."""


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def smoke_ini() -> str:
    """Narrow smoke slice INSIDE the inspected 2025 development window."""
    return "\n".join([
        "; OFFLINE TESTER — BTCUSD_PINNED. No broker session. Imported data only.",
        "; Smoke slice is inside the inspected 2025 development window.",
        "; Warm-up before 2025-01-01 is imported but is initialization only.",
        "[Common]",
        "NewsEnable=0",
        "CertInstall=0",
        "[Experts]",
        "Enabled=0",              # the EA is started by the tester, not by the UI
        "AllowLiveTrading=0",
        "AllowDllImport=0",
        "[Tester]",
        r"Expert=LiquiditySweepReclaim_v010_RegimeON.ex5",
        "ExpertParameters=LiquiditySweepReclaim_v010_RegimeON.set",
        "Symbol=BTCUSD_PINNED",
        "Period=M5",
        "Model=4",                # Every tick based on real ticks
        "Optimization=0",
        "ForwardMode=0",
        f"FromDate={SMOKE_START}",
        f"ToDate={SMOKE_END}",
        "Deposit=10000",
        "Currency=USD",
        "Leverage=1:100",
        "ProfitInPips=0",
        "ExecutionMode=0",
        "Visual=0",
        "UseLocal=1",
        "UseRemote=0",            # remote agents disabled
        "UseCloud=0",             # cloud agents disabled
        "Port=39302",
        r"Report=reports\lsr_v010_smoke",
        "ReplaceReport=1",
        "ShutdownTerminal=1",
        "",
    ])


def fixture_ini() -> str:
    return "\n".join([
        "; ENGINEERING FIXTURE — three-net-loss halt. Not the candidate, not evidence.",
        "[Common]", "NewsEnable=0", "CertInstall=0",
        "[Experts]", "Enabled=0", "AllowLiveTrading=0", "AllowDllImport=0",
        "[Tester]",
        r"Expert=fixtures\LSR_LossHaltFixture.ex5",
        "Symbol=BTCUSD_PINNED",
        "Period=M5",
        "Model=4",
        "Optimization=0", "ForwardMode=0",
        f"FromDate={SMOKE_START}", f"ToDate={SMOKE_END}",
        "Deposit=10000", "Currency=USD", "Leverage=1:100",
        "ProfitInPips=0", "ExecutionMode=0", "Visual=0",
        "UseLocal=1", "UseRemote=0", "UseCloud=0",
        "Port=39303",
        r"Report=reports\lsr_v010_losshalt_fixture",
        "ReplaceReport=1",
        "ShutdownTerminal=1",
        "",
    ])


def verify_pins() -> dict:
    pins = (CANDIDATE / "LSR_V010_Pins.mqh").read_text(encoding="utf-8")
    flags = {name: f"const bool {name}=true;" in pins
             for name in ("LSR_SPEC_PIN_READY", "LSR_COST_PIN_READY", "LSR_HISTORY_PIN_READY")}
    sentinels = pins.count("=-1;")
    return {"all_three_ready": all(flags.values()), "flags": flags,
            "sentinel_count": sentinels,
            "admissible": all(flags.values()) and sentinels == 0}


def stage(package: Path, *, admit: bool) -> dict:
    package = package.resolve()
    if package.is_relative_to(ROOT.resolve()):
        raise StageError("Tester runtime must live outside the research repository")
    if package.exists():
        raise StageError("Refusing to overwrite an existing package")

    pin_state = verify_pins()
    if not admit:
        if pin_state["admissible"]:
            raise StageError("Pins look admissible; --stage-inert is the wrong mode")
    elif not pin_state["admissible"]:
        raise StageError(
            "Pins are unresolved: LSR_V010_Pins.mqh still holds sentinels or a false "
            "readiness flag. The EA would INIT_FAILED. Generate pins from admitted "
            "evidence first; do not flip flags by hand.")
    for name, expected in EXPECTED_ARTIFACTS.items():
        if digest(CANDIDATE / name) != expected:
            raise StageError(f"Candidate artifact changed since it was pinned: {name}")
    if not EXPECTED_EX5["path"].is_file() or digest(EXPECTED_EX5["path"]) != EXPECTED_EX5["sha256"]:
        raise StageError("Pinned EX5 is missing or altered")
    if digest(INSTALL / "terminal64.exe") != EXPECTED_BUILD_SHA:
        raise StageError("Engine build does not match the pinned build")

    pins: list[dict] = []

    def pin(path: Path, role: str, source: Path | None = None) -> None:
        record = {"relative_path": path.relative_to(package).as_posix(),
                  "sha256": digest(path), "size_bytes": path.stat().st_size, "role": role}
        if source:
            record["source_path"] = str(source)
        pins.append(record)

    def copy(source: Path, relative: str, role: str) -> Path:
        destination = package / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        before = digest(source)
        shutil.copyfile(source, destination)
        if digest(destination) != before:
            raise StageError(f"Copy verification failed for {relative}")
        pin(destination, role, source)
        return destination

    package.mkdir(parents=True, exist_ok=False)
    terminal = package / "terminal"
    _write(terminal / "portable.txt", "")
    pin(terminal / "portable.txt", "PORTABLE_MARKER")
    for name in ENGINES:
        copy(INSTALL / name, f"terminal/{name}", "MT5_ENGINE_BINARY")
    (terminal / "reports").mkdir(parents=True)
    (terminal / "MQL5/Experts/fixtures").mkdir(parents=True)
    (terminal / "MQL5/Profiles/Tester").mkdir(parents=True)
    # An empty chart profile: guarantees no inherited chart state.
    (terminal / "MQL5/Profiles/Charts/LSR_EMPTY").mkdir(parents=True)

    experts = terminal / "MQL5/Experts"
    copy(CANDIDATE / "LiquiditySweepReclaim_v010_RegimeON.mq5",
         "terminal/MQL5/Experts/LiquiditySweepReclaim_v010_RegimeON.mq5", "STRATEGY_SOURCE")
    copy(EXPECTED_EX5["path"], "terminal/MQL5/Experts/LiquiditySweepReclaim_v010_RegimeON.ex5",
         "STRATEGY_EX5")
    for header in ("D1PivotGuard.mqh", "LSR_V010_Guards.mqh", "LSR_V010_Pins.mqh"):
        copy(CANDIDATE / header, f"terminal/MQL5/Experts/{header}", "STRATEGY_INCLUDE")
    copy(CANDIDATE / "LiquiditySweepReclaim_v010_RegimeON.set",
         "terminal/MQL5/Profiles/Tester/LiquiditySweepReclaim_v010_RegimeON.set", "STRATEGY_SET")
    copy(CANDIDATE / "authorized_acquisition_windows.json",
         "evidence/authorized_acquisition_windows.json", "WINDOW_MAP")

    fixture_ex5 = Path(r"C:\lsr_fixture_build_01\MQL5\Experts\LSR_LossHaltFixture.ex5")
    if fixture_ex5.is_file():
        copy(fixture_ex5, "terminal/MQL5/Experts/fixtures/LSR_LossHaltFixture.ex5",
             "ENGINEERING_FIXTURE_EX5")
        copy(CANDIDATE / "fixtures/LSR_LossHaltFixture.mq5",
             "terminal/MQL5/Experts/fixtures/LSR_LossHaltFixture.mq5",
             "ENGINEERING_FIXTURE_SOURCE")

    _write(package / "run-configs/smoke.ini", smoke_ini())
    pin(package / "run-configs/smoke.ini", "TESTER_INI_DRAFT_NOT_RUN")
    _write(package / "run-configs/loss_halt_fixture.ini", fixture_ini())
    pin(package / "run-configs/loss_halt_fixture.ini", "FIXTURE_INI_DRAFT_NOT_RUN")

    manifest = {
        "schema": "LSR_OFFLINE_TESTER_PACKAGE_V1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": ("STAGED_ADMISSION_PENDING_IMPORT" if admit
                   else "STAGED_INERT_PINS_UNRESOLVED"),
        "package_root": str(package),
        "portable_installation": str(terminal),
        "role": "OFFLINE_TESTER_SEPARATE_FROM_ACQUISITION",
        "engine_build": {"terminal64_sha256": EXPECTED_BUILD_SHA, "version": "5.0.0.6380"},
        "pin_state": pin_state,
        "smoke_slice": {"from": SMOKE_START, "to": SMOKE_END,
                        "symbol": "BTCUSD_PINNED", "period": "M5", "model": 4,
                        "model_meaning": "Every tick based on real ticks",
                        "inside_inspected_window": "2025-01-01..2025-08-13"},
        "pinned_files": pins,
        "excluded": [
            "All account credentials, server lists and authentication stores",
            "All chart profiles, templates and running terminal state",
            "All broker market-data caches",
            "Global variables, Common/Files, remote and cloud agent configuration",
        ],
        "network_policy": "no login, no server connection; data arrives only by import",
        "runtime_launches": 0, "tester_jobs": 0, "imports": 0,
        "broker_sessions": 0, "live_or_demo_orders_sent": False,
        "holdout_accessed": False, "official_edge_verdict": None,
    }
    _write(package / "package_manifest.json", json.dumps(manifest, indent=2) + "\n")
    _write(package / "package_manifest.sha256",
           digest(package / "package_manifest.json") + "\n")
    return {"package": str(package), "status": manifest["status"],
            "pinned_files": len(pins), "pin_state": pin_state,
            "manifest_sha256": digest(package / "package_manifest.json")}


def check(package: Path) -> dict:
    package = package.resolve()
    manifest_path = package / "package_manifest.json"
    expected = (package / "package_manifest.sha256").read_text(encoding="ascii").strip()
    if digest(manifest_path) != expected:
        raise StageError("Manifest bytes changed")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for record in manifest["pinned_files"]:
        path = (package / record["relative_path"]).resolve()
        if not path.is_relative_to(package):
            raise StageError(f"Path escapes package root: {record['relative_path']}")
        if digest(path) != record["sha256"]:
            raise StageError(f"Hash mismatch: {record['relative_path']}")
    for forbidden in ("terminal/Config", "terminal/bases", "terminal/MQL5/Files"):
        if (package / forbidden).exists():
            raise StageError(f"Unexpected runtime/account/data state: {forbidden}")
    return {"status": "PACKAGE_INTEGRITY_PASS", "declared_status": manifest["status"],
            "pinned_files": len(manifest["pinned_files"]),
            "runtime_started": False, "tester_jobs": manifest["tester_jobs"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--stage-inert", action="store_true",
                        help="Prepare the tree with unresolved pins; nothing is admitted")
    args = parser.parse_args()
    try:
        if args.check:
            result = check(args.output)
        else:
            result = stage(args.output, admit=not args.stage_inert)
        print(json.dumps(result, indent=2))
        return 0
    except (StageError, ValueError, OSError, KeyError) as exc:
        print(json.dumps({"status": "REFUSED", "reason": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())