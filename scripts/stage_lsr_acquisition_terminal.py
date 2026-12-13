"""
Stage a **separate acquisition terminal** for bounded BTCUSD history export.

What this does
--------------
1. Locates the pinned MT5 build and creates a NEW portable installation outside
   the research repository.
2. Copies only the engine binaries (terminal64, metatester64, MetaEditor64).
3. Writes ``portable.txt`` so the instance keeps its data under its own folder.
4. Installs the pinned ``LSR_BoundedAcquisition.ex5`` (hash-checked) into
   ``MQL5/Scripts``.
5. Pins the acquisition ``.set`` with the two authorized segments pre-filled.
6. Emits an INI for the launch, plus a manifest of every pinned file.

What this deliberately does NOT do
----------------------------------
* It does not launch the terminal. There is no launcher, by design.
* It does not copy credentials, server lists, chart profiles or caches.
* It does not perform the broker login. **That is the explicit manual step.**

Why a broker connection is unavoidable
--------------------------------------
``CopyRates``/``CopyTicksRange`` read the terminal's server-side history cache.
A portable instance with no login returns zero rows for every request, which is
indistinguishable from "the broker has no data". Producing a *bounded, populated*
export therefore requires one authenticated session against the broker's history
server. That session must be isolated from the offline tester: different
data directory, no EA, no charts, trading disabled, and it is destroyed after use.

Exit codes: 0 staged, 1 refused/failed.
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
CANDIDATE_DIR = ROOT / "config/research/liquidity_sweep_reclaim_v010"
ACQ_EX5 = Path(r"C:\lsr_acq_build_01\MQL5\Scripts\LSR_BoundedAcquisition.ex5")
WINDOW_MAP = CANDIDATE_DIR / "authorized_acquisition_windows.json"

ENGINES = ("terminal64.exe", "metatester64.exe", "MetaEditor64.exe")


class StagingError(ValueError):
    """Refusing to stage an unsafe or unverifiable acquisition package."""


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


def set_text(window_map: dict) -> str:
    """Acquisition inputs. Two jobs, one per authorized segment, offline guard off."""
    lines = [
        "; LSR bounded acquisition — ACQUISITION TERMINAL ONLY.",
        "; Never load into the offline BTCUSD_PINNED tester.",
        "; InpIsolatedDataPath MUST equal this portable instance's TERMINAL_DATA_PATH.",
        "; InpRequireOffline=0 is correct here: this terminal is deliberately connected",
        ";   because bounded history exists only behind a broker session.",
        "; It refuses the live 9BB124B7 profile, the tester and any existing folder.",
        "",
    ]
    for index, segment in enumerate(window_map["segments"]):
        bounds = segment["acquisition_bounds"]
        lines += [
            f"; --- job {index}: {segment['segment_id']} ---",
            f";   warm-up  {segment['warmup']['start_inclusive']} .. "
            f"{segment['warmup']['end_exclusive']}  (INITIALIZATION ONLY)",
            f";   dev      {segment['development']['start_inclusive']} .. "
            f"{segment['development']['end_exclusive']}  (already inspected)",
            f";   output   LSRACQ_{segment['segment_id']}_01   (must not exist)",
            "",
        ]
    lines += [
        "InpIsolatedDataPath=",
        "InpFreshOutputFolder=LSRACQ_Y2025_01",
        "InpSegment=0",
        "InpRequireOffline=0",
        "",
    ]
    return "\n".join(lines)


def ini_text(window_map: dict) -> str:
    segments = " / ".join(
        f"{s['segment_id']} {s['acquisition_bounds']['start_inclusive']}"
        f"..{s['acquisition_bounds']['end_exclusive']}"
        for s in window_map["segments"])
    return "\n".join([
        "; ACQUISITION SESSION ONLY. Not a tester job. No expert attached.",
        "; Launch: terminal64.exe /portable   (this INI is a reminder, not an auto-run)",
        "[Common]",
        "NewsEnable=0",
        "CertInstall=0",
        "[Experts]",
        "Enabled=0",
        "AllowLiveTrading=0",
        "AllowDllImport=0",
        "[Charts]",
        "ProfileLast=",
        "[Tester]",
        "; intentionally absent: this instance never runs a tester job",
        f"; authorized segments: {segments}",
        "; authorized end semantics: END_EXCLUSIVE (broker time, unmapped)",
        "; run LSR_BoundedAcquisition twice, InpSegment=0 then InpSegment=1",
        "; destroy this instance's data directory after the export is hashed",
        "",
    ])


def stage(package: Path, *, require_ex5: bool = True) -> dict:
    package = package.resolve()
    if package.is_relative_to(ROOT.resolve()):
        raise StagingError("Acquisition runtime must live outside the research repository")
    if package.exists():
        raise StagingError("Refusing to overwrite an existing package")
    for name in ENGINES:
        if not (INSTALL / name).is_file():
            raise StagingError(f"Pinned engine missing: {name}")
    if digest(INSTALL / "terminal64.exe") != EXPECTED_BUILD_SHA:
        raise StagingError("terminal64.exe does not match the pinned build; stop")
    window_map = json.loads(WINDOW_MAP.read_text(encoding="utf-8"))
    if window_map.get("schema") != "LSR_AUTHORIZED_ACQUISITION_WINDOWS_V1":
        raise StagingError("Unknown authorized-window schema")
    if window_map.get("clock_mapping_verified") is not False:
        raise StagingError("Window map must not claim a verified clock mapping")

    pins: list[dict] = []

    def pin(path: Path, role: str, source: Path | None = None) -> None:
        record = {"relative_path": path.relative_to(package).as_posix(),
                  "sha256": digest(path), "size_bytes": path.stat().st_size, "role": role}
        if source is not None:
            record["source_path"] = str(source)
        pins.append(record)

    def copy(source: Path, relative: str, role: str) -> Path:
        destination = package / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        expected = digest(source)
        shutil.copyfile(source, destination)
        if digest(destination) != expected:
            raise StagingError(f"Copy verification failed for {relative}")
        pin(destination, role, source)
        return destination

    package.mkdir(parents=True, exist_ok=False)
    terminal = package / "terminal"
    # Portable marker: forces the data directory to stay inside this folder.
    _write(terminal / "portable.txt", "")
    pin(terminal / "portable.txt", "PORTABLE_MARKER")
    for name in ENGINES:
        copy(INSTALL / name, f"terminal/{name}", "MT5_ENGINE_BINARY")
    (terminal / "MQL5" / "Scripts").mkdir(parents=True)
    (terminal / "MQL5" / "Profiles" / "Tester").mkdir(parents=True)
    (terminal / "acq-output").mkdir()

    ex5_status = "NOT_INSTALLED"
    if ACQ_EX5.is_file():
        copy(ACQ_EX5, "terminal/MQL5/Scripts/LSR_BoundedAcquisition.ex5", "ACQUISITION_BINARY")
        source_mq5 = CANDIDATE_DIR / "LSR_BoundedAcquisition.mq5"
        if source_mq5.is_file():
            copy(source_mq5, "terminal/MQL5/Scripts/LSR_BoundedAcquisition.mq5",
                 "ACQUISITION_SOURCE")
        ex5_status = "INSTALLED_HASH_PINNED"
    elif require_ex5:
        raise StagingError(
            f"Pinned acquisition binary missing at {ACQ_EX5}; build it first "
            "(see the headless-compile note: paths must not contain spaces)")

    copy(WINDOW_MAP, "evidence/authorized_acquisition_windows.json", "WINDOW_MAP")
    _write(package / "run-configs" / "acquire.set", set_text(window_map))
    pin(package / "run-configs" / "acquire.set", "ACQUISITION_SET_DRAFT_NOT_RUN")
    _write(package / "run-configs" / "acquire.ini", ini_text(window_map))
    pin(package / "run-configs" / "acquire.ini", "ACQUISITION_INI_DRAFT_NOT_RUN")

    manifest = {
        "schema": "LSR_ACQUISITION_TERMINAL_PACKAGE_V1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "STAGED_NOT_LAUNCHED_BROKER_SESSION_REQUIRED",
        "package_root": str(package),
        "portable_installation": str(terminal),
        "expected_data_path": str(terminal),
        "role": "ACQUISITION_ONLY_SEPARATE_FROM_OFFLINE_TESTER",
        "engine_build": {"terminal64_sha256": EXPECTED_BUILD_SHA, "version": "5.0.0.6380"},
        "acquisition_binary": ex5_status,
        "window_map_sha256": digest(WINDOW_MAP),
        "pinned_files": pins,
        "excluded": [
            "All account credentials, server lists and authentication stores",
            "All chart profiles, templates and running terminal state",
            "All market-data caches (this instance starts with no history)",
            "Global variables, Common/Files, remote/cloud agent configuration",
        ],
        "runtime_launches": 0,
        "broker_sessions": 0,
        "tester_jobs": 0,
        "offline_tester_contacted": False,
        "prerequisite_manual_step": (
            "One authenticated login to the VTMarkets-Demo server is required inside "
            "this portable instance, because CopyRates/CopyTicksRange only return "
            "server-side history. Nothing else may be enabled: no trading, no EA, "
            "no charts, no cloud/remote agents."),
        "post_export_requirement": (
            "Move the two output folders out, hash them, then delete this package's "
            "MQL5/Files and bases directories so no unadmitted history persists."),
        "launch_policy": (
            "No automatic launcher. Run terminal64.exe /portable by hand, log in, run "
            "LSR_BoundedAcquisition twice with a fresh folder each time, then close."),
        "official_edge_verdict": None,
    }
    _write(package / "package_manifest.json", json.dumps(manifest, indent=2) + "\n")
    _write(package / "package_manifest.sha256", digest(package / "package_manifest.json") + "\n")
    return {"package": str(package), "pinned_files": len(pins),
            "acquisition_binary": ex5_status,
            "manifest_sha256": digest(package / "package_manifest.json")}


def check(package: Path) -> dict:
    package = package.resolve()
    manifest_path = package / "package_manifest.json"
    expected = (package / "package_manifest.sha256").read_text(encoding="ascii").strip()
    if digest(manifest_path) != expected:
        raise StagingError("Manifest bytes changed")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for record in manifest["pinned_files"]:
        path = (package / record["relative_path"]).resolve()
        if not path.is_relative_to(package):
            raise StagingError(f"Path escapes package root: {record['relative_path']}")
        if digest(path) != record["sha256"]:
            raise StagingError(f"Hash mismatch: {record['relative_path']}")
    for forbidden in ("terminal/Config", "terminal/Profiles/Charts",
                      "terminal/bases", "terminal/MQL5/Files"):
        if (package / forbidden).exists():
            raise StagingError(f"Unexpected runtime state present: {forbidden}")
    return {"status": "PACKAGE_INTEGRITY_PASS", "pinned_files": len(manifest["pinned_files"]),
            "runtime_started": False, "broker_session": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        result = check(args.output) if args.check else stage(args.output)
        print(json.dumps(result, indent=2))
        return 0
    except (StagingError, ValueError, OSError) as exc:
        print(json.dumps({"status": "REFUSED", "reason": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())