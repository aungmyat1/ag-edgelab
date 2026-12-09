"""Bounded raw-acquisition audit for LSR. Offline; no MT5, no network, no repair.

Scope: raw per-day CSV written by ``LSR_BoundedAcquisition.mq5``. Those files
carry RAW BROKER TIME (naive wall-clock seconds), not UTC. This module therefore
never converts, shifts or labels time as UTC. It also never deduplicates ticks,
interpolates bars, or infers completeness from a filename.

It enforces the owner's authorized bounds, including END_EXCLUSIVE, and it
classifies every record as WARMUP_ONLY or DEVELOPMENT_ALREADY_INSPECTED or
rejects it as out of scope. Out-of-scope records are a hard failure, not a
filtered count, because silently dropping them would hide an over-broad export.
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

from ag_edgelab.data.fingerprint import sha256_file

BAR_HEADER = ("broker_time_seconds", "open", "high", "low", "close",
              "tick_volume", "real_volume", "spread_points")
TICK_HEADER = ("raw_time_seconds", "raw_time_msc", "bid", "ask", "last",
               "volume", "volume_real", "flags")
REQUEST_HEADER = ("segment", "from_broker", "to_broker_end_exclusive", "role",
                  "m1_count", "m1_error", "tick_count", "tick_error", "status")
WARMUP = "WARMUP_ONLY"
DEVELOPMENT = "DEVELOPMENT_ALREADY_INSPECTED"


class AcquisitionError(ValueError):
    """Malformed, out-of-scope or internally inconsistent acquisition evidence."""


@dataclass(frozen=True)
class Segment:
    segment_id: str
    start: datetime
    warmup_end: datetime
    finish: datetime

    def role(self, moment: datetime) -> str:
        return WARMUP if moment < self.warmup_end else DEVELOPMENT

    def contains(self, moment: datetime) -> bool:
        return self.start <= moment < self.finish  # end is exclusive


def _naive(text: str) -> datetime:
    if not isinstance(text, str) or not text:
        raise AcquisitionError("Missing broker-time value")
    try:
        parsed = datetime.fromisoformat(text.strip())
    except ValueError:
        raise AcquisitionError(f"Unparseable broker time: {text!r}") from None
    if parsed.tzinfo is not None:
        raise AcquisitionError(
            "Broker-time value carries a timezone; raw acquisition must stay naive")
    return parsed


def load_window_map(path: str | Path) -> tuple[list[Segment], dict]:
    """Load the authorized window map. Boundaries are broker time, end exclusive."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if raw.get("schema") != "LSR_AUTHORIZED_ACQUISITION_WINDOWS_V1":
        raise AcquisitionError("Unknown authorized-window schema")
    if raw.get("end_semantics") != "END_EXCLUSIVE":
        raise AcquisitionError("This audit requires END_EXCLUSIVE semantics")
    if raw.get("clock_mapping_verified") is not False:
        raise AcquisitionError("Window map must not claim a verified clock mapping")
    segments = []
    for entry in raw.get("segments", []):
        bounds = entry["acquisition_bounds"]
        segment = Segment(
            segment_id=entry["segment_id"],
            start=_naive(bounds["start_inclusive"]),
            warmup_end=_naive(entry["warmup"]["end_exclusive"]),
            finish=_naive(bounds["end_exclusive"]),
        )
        if not (segment.start < segment.warmup_end <= segment.finish):
            raise AcquisitionError(f"Non-monotonic bounds in {entry['segment_id']}")
        segments.append(segment)
    if len(segments) != 2:
        raise AcquisitionError("Expected exactly two authorized segments")
    ordered = sorted(segments, key=lambda s: s.start)
    for earlier, later in zip(ordered, ordered[1:]):
        if later.start < earlier.finish:
            raise AcquisitionError("Authorized segments overlap")
    return ordered, raw


def _number(text: str, *, positive: bool = False, optional: bool = False):
    if text == "" and optional:
        return None
    try:
        value = Decimal(text)
    except (InvalidOperation, TypeError):
        raise AcquisitionError(f"Invalid numeric value: {text!r}") from None
    if not value.is_finite() or value < 0 or (positive and value == 0):
        raise AcquisitionError(f"Non-finite, negative or nonpositive value: {text!r}")
    return value


def _rows(path: Path, header: tuple, budget: int):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != header:
            raise AcquisitionError(f"Unsupported header in {path.name}")
        for index, row in enumerate(reader, 1):
            if index > budget:
                raise AcquisitionError(f"Row budget exceeded in {path.name}")
            if None in row or any(v is None for v in row.values()):
                raise AcquisitionError(f"Malformed row in {path.name}")
            yield row


def audit_bars(path: Path, segments: list[Segment]) -> dict:
    before = sha256_file(path)
    rows = duplicates = 0
    seen: set[datetime] = set()
    previous = None
    role_counts = {WARMUP: 0, DEVELOPMENT: 0}
    first = last = None
    missing_optional = {k: 0 for k in BAR_HEADER[5:]}
    for row in _rows(path, BAR_HEADER, 2_000_000):
        moment = datetime.fromtimestamp(int(row["broker_time_seconds"]))
        owner = next((s for s in segments if s.contains(moment)), None)
        if owner is None:
            raise AcquisitionError(
                f"Out-of-scope M1 record at {moment.isoformat()} (end-exclusive bound violated)")
        rows += 1
        if moment.second or moment.microsecond:
            raise AcquisitionError("M1 timestamp is not on a minute-open boundary")
        if previous is not None and moment < previous:
            raise AcquisitionError("M1 timestamps are out of order")
        if moment in seen:
            duplicates += 1
        seen.add(moment)
        o, h, l, c = (_number(row[k], positive=True) for k in ("open", "high", "low", "close"))
        if not l <= o <= h or not l <= c <= h:
            raise AcquisitionError("OHLC containment failed")
        for key in missing_optional:
            if _number(row[key], optional=True) is None:
                missing_optional[key] += 1
        role_counts[owner.role(moment)] += 1
        first = first or moment
        last = previous = moment
    if before != sha256_file(path):
        raise AcquisitionError("M1 source changed during audit")
    return {
        "file": path.name, "sha256": before, "rows": rows,
        "first_broker": first.isoformat() if first else None,
        "last_broker": last.isoformat() if last else None,
        "duplicate_minute_timestamps": duplicates,
        "minute_uniqueness_pass": duplicates == 0,
        "role_rows": role_counts,
        "missing_optional": missing_optional,
        "broker_time_preserved_naive": True,
    }


def audit_ticks(path: Path, segments: list[Segment]) -> dict:
    before = sha256_file(path)
    rows = same_ms = repeated = 0
    zero_flags = 0
    previous_msc = None
    payloads: set = set()
    role_counts = {WARMUP: 0, DEVELOPMENT: 0}
    first = last = None
    for row in _rows(path, TICK_HEADER, 100_000_000):
        msc = int(row["raw_time_msc"])
        seconds = int(row["raw_time_seconds"])
        if msc // 1000 != seconds:
            raise AcquisitionError("Tick second/ms fields disagree")
        moment = datetime.fromtimestamp(seconds)
        owner = next((s for s in segments if s.contains(moment)), None)
        if owner is None:
            raise AcquisitionError(
                f"Out-of-scope tick at {moment.isoformat()} (end-exclusive bound violated)")
        rows += 1
        if previous_msc is not None and msc < previous_msc:
            raise AcquisitionError("Tick time_msc is out of order")
        bid, ask = _number(row["bid"], positive=True), _number(row["ask"], positive=True)
        if ask < bid:
            raise AcquisitionError("Crossed bid/ask quote")
        flags = int(row["flags"])
        if flags == 0:
            zero_flags += 1
        payload = (msc, bid, ask, row["last"], row["volume"], flags)
        if msc == previous_msc:
            same_ms += 1
            repeated += payload in payloads
        else:
            payloads.clear()
        payloads.add(payload)
        role_counts[owner.role(moment)] += 1
        first = first or moment
        last = moment
        previous_msc = msc
    if before != sha256_file(path):
        raise AcquisitionError("Tick source changed during audit")
    return {
        "file": path.name, "sha256": before, "rows": rows,
        "first_broker": first.isoformat() if first else None,
        "last_broker": last.isoformat() if last else None,
        "ticks_sharing_millisecond": same_ms,
        "identical_payloads_at_same_ms": repeated,
        "zero_flag_ticks": zero_flags,
        "role_rows": role_counts,
        "deduplication_performed": False,
        "flags_preserved": "flags" in TICK_HEADER,
        "broker_time_preserved_naive": True,
    }


def audit_requests(path: Path, segments: list[Segment]) -> dict:
    """Verify the exporter's own request ledger against the authorized bounds."""
    rows = 0
    final_seen = False
    failures = []
    empty_days = 0
    for row in _rows(path, REQUEST_HEADER, 400_000):
        if row["segment"] == "FINAL":
            final_seen = True
            continue
        if final_seen:
            raise AcquisitionError("Rows after the FINAL ledger line")
        rows += 1
        owner = next((s for s in segments if s.segment_id == row["segment"]), None)
        if owner is None:
            raise AcquisitionError(f"Unknown segment in request ledger: {row['segment']}")
        start = datetime.strptime(row["from_broker"], "%Y.%m.%d %H:%M:%S")
        end = datetime.strptime(row["to_broker_end_exclusive"], "%Y.%m.%d %H:%M:%S")
        if end <= start:
            raise AcquisitionError("Non-positive request interval")
        if start < owner.start or end > owner.finish:
            raise AcquisitionError(
                f"Request outside authorized bounds: {row['from_broker']} -> {row['to_broker_end_exclusive']}")
        if owner.role(start) != row["role"]:
            raise AcquisitionError("Request role disagrees with the window map")
        if row["status"].startswith("FAILED"):
            failures.append(row["from_broker"])
        if row["status"] == "EMPTY_FEED_NO_DATA_REPORTED":
            empty_days += 1
    if not rows:
        raise AcquisitionError("Empty request ledger")
    return {
        "file": path.name, "sha256": sha256_file(path), "request_rows": rows,
        "final_marker_present": final_seen,
        "failed_days": failures,
        "empty_days_reported": empty_days,
        "all_requests_inside_authorized_bounds": not failures,
    }


def audit_export(root: str | Path, window_map: str | Path) -> dict:
    """Audit a complete export folder. Any anomaly fails the whole admission."""
    root = Path(root)
    if not root.is_dir():
        raise AcquisitionError("Export root must be an existing directory")
    segments, raw_map = load_window_map(window_map)
    ledger = root / "requests.csv"
    if not ledger.is_file():
        raise AcquisitionError("Missing requests.csv; cannot prove requested bounds")
    requests = audit_requests(ledger, segments)
    bars, ticks, skipped = [], [], []
    for path in sorted(root.glob("*.csv")):
        if path.name == "requests.csv":
            continue
        if path.name.endswith("_m1_raw.csv"):
            bars.append(audit_bars(path, segments))
        elif path.name.endswith("_ticks_raw.csv"):
            ticks.append(audit_ticks(path, segments))
        else:
            skipped.append(path.name)
    if not bars and not ticks:
        raise AcquisitionError("No raw acquisition files found")
    totals = {
        "m1_rows": sum(b["rows"] for b in bars),
        "tick_rows": sum(t["rows"] for t in ticks),
        "duplicate_minute_timestamps": sum(b["duplicate_minute_timestamps"] for b in bars),
        "ticks_sharing_millisecond": sum(t["ticks_sharing_millisecond"] for t in ticks),
        "identical_payloads_at_same_ms": sum(t["identical_payloads_at_same_ms"] for t in ticks),
        "zero_flag_ticks": sum(t["zero_flag_ticks"] for t in ticks),
    }
    boundaries = []
    for segment in segments:
        for table in (bars, ticks):
            inside = [r for r in table
                      if r["first_broker"] and segment.segment_id
                      and segment.start <= datetime.fromisoformat(r["first_broker"]) < segment.finish]
            boundaries.append({
                "segment": segment.segment_id,
                "kind": "bars" if table is bars else "ticks",
                "start_inclusive": segment.start.isoformat(),
                "end_exclusive": segment.finish.isoformat(),
                "observed_first": min((r["first_broker"] for r in inside), default=None),
                "observed_last": max((r["last_broker"] for r in inside), default=None),
                "end_exclusive_respected": all(
                    datetime.fromisoformat(r["last_broker"]) < segment.finish
                    for r in inside if r["last_broker"]),
            })
    return {
        "schema": "LSR_BOUNDED_ACQUISITION_AUDIT_V1",
        "status": "STRUCTURALLY_VALID_STILL_NOT_ADMITTED",
        "window_map": {"path": str(window_map), "sha256": sha256_file(window_map),
                       "clock_mapping_verified": raw_map["clock_mapping_verified"]},
        "requests": requests,
        "totals": totals,
        "boundaries": boundaries,
        "skipped_files": skipped,
        "bar_files": bars,
        "tick_files": ticks,
        "coverage_claim": None,
        "coverage_note": ("Structural validity is not coverage. Expected quote-session "
                          "intervals and the broker session contract are still unpinned, "
                          "so no missing-minute or real-tick-fraction claim is made."),
        "clock_mapping_verified": False,
        "utc_label_permitted": False,
        "evidence_admitted": False,
        "pin_generation_allowed": False,
        "smoke_allowed": False,
    }