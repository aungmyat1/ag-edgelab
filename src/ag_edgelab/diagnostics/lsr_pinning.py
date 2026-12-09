"""Offline LSR input diagnostics. No MT5 connection, import, repair or admission."""
from __future__ import annotations

import csv
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

from ag_edgelab.data.fingerprint import sha256_file
from ag_edgelab.diagnostics.backtestloop import IntakeError, strict_json

MINUTE = timedelta(minutes=1)
BAR_COLUMNS = ("timestamp_utc", "open", "high", "low", "close", "tick_volume", "real_volume", "spread_points")
TICK_COLUMNS = ("timestamp_utc", "bid", "ask", "last", "volume")


def utc_time(value):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        raise IntakeError("Invalid timestamp") from None
    if parsed.utcoffset() != timedelta(0):
        raise IntakeError("Explicit UTC-normalized timestamp required; no clock shift inferred")
    return parsed


def number(value, *, positive=False, optional=False):
    if value == "" and optional:
        return None
    try:
        n = Decimal(value)
    except (InvalidOperation, TypeError):
        raise IntakeError("Missing/invalid numeric observation") from None
    if not n.is_finite() or n < 0 or (positive and n == 0):
        raise IntakeError("Non-finite, negative or nonpositive observation")
    return n


def read_rows(path, columns, *, max_rows=100_000_000):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != columns:
            raise IntakeError("Unsupported CSV header; explicit normalization is required")
        for index, row in enumerate(reader, 1):
            if index > max_rows:
                raise IntakeError("Diagnostic row budget exceeded")
            if None in row or any(v is None for v in row.values()):
                raise IntakeError("Malformed CSV row")
            yield row


def audit_m1(path: Path, tick_size=None):
    tick_size = number(str(tick_size), positive=True) if tick_size is not None else None
    before = sha256_file(path)
    count, duplicate_n, previous, first = 0, 0, None, None
    minutes = set()
    duplicates = set()
    missing_optional = {key: 0 for key in BAR_COLUMNS[5:]}
    for row in read_rows(path, BAR_COLUMNS, max_rows=2_000_000):
        count += 1
        time = utc_time(row["timestamp_utc"])
        if time.second or time.microsecond:
            raise IntakeError("M1 timestamp is not on a minute-open boundary")
        if previous is not None and time < previous:
            raise IntakeError("M1 timestamps are out of order")
        if time in minutes:
            duplicate_n += 1
            duplicates.add(time)
        minutes.add(time)
        values = [number(row[k], positive=True) for k in ("open", "high", "low", "close")]
        op, hi, lo, close = values
        if not lo <= op <= hi or not lo <= close <= hi:
            raise IntakeError("OHLC containment failed")
        if tick_size is not None and any(value % tick_size != 0 for value in values):
            raise IntakeError("Bar price is off the declared tick grid; no rounding performed")
        for key in missing_optional:
            if number(row[key], optional=True) is None:
                missing_optional[key] += 1
        if first is None:
            first = time
        previous = time
    if not count:
        raise IntakeError("Empty M1 dataset")
    if before != sha256_file(path):
        raise IntakeError("M1 source changed during audit")
    return {"path": str(path), "sha256": before, "rows": count,
            "first_utc": first.isoformat(), "last_utc": previous.isoformat(),
            "duplicate_bar_timestamps": duplicate_n, "duplicate_timestamp_groups": len(duplicates),
            "missing_optional_observations": missing_optional,
            "bar_timestamp_uniqueness_pass": duplicate_n == 0,
            "tick_grid_checked": tick_size is not None}, minutes


def audit_ticks(path: Path, tick_size=None):
    tick_size = number(str(tick_size), positive=True) if tick_size is not None else None
    before = sha256_file(path)
    count, same_time, repeated_payload = 0, 0, 0
    previous, first = None, None
    payloads_at_time = set()
    minutes = set()
    absent_last, absent_volume = 0, 0
    for row in read_rows(path, TICK_COLUMNS):
        count += 1
        time = utc_time(row["timestamp_utc"])
        if time.microsecond % 1000:
            raise IntakeError("Tick precision exceeds MT5 millisecond representation")
        if previous is not None and time < previous:
            raise IntakeError("Tick timestamps are out of order")
        bid, ask = number(row["bid"], positive=True), number(row["ask"], positive=True)
        last, volume = number(row["last"], optional=True), number(row["volume"], optional=True)
        absent_last += last is None
        absent_volume += volume is None
        if ask < bid:
            raise IntakeError("Crossed bid/ask quote")
        if tick_size is not None and (bid % tick_size != 0 or ask % tick_size != 0):
            raise IntakeError("Quote is off the declared tick grid; no rounding performed")
        payload = (bid, ask, last, volume)
        if time == previous:
            same_time += 1
            repeated_payload += payload in payloads_at_time
        else:
            payloads_at_time.clear()
        payloads_at_time.add(payload)
        minutes.add(time.replace(second=0, microsecond=0))
        if first is None:
            first = time
        previous = time
    if not count:
        raise IntakeError("Empty tick dataset")
    if before != sha256_file(path):
        raise IntakeError("Tick source changed during audit")
    return {"path": str(path), "sha256": before, "rows": count,
            "first_utc": first.isoformat(), "last_utc": previous.isoformat(),
            "additional_ticks_sharing_timestamp": same_time,
            "repeated_payloads_at_same_timestamp": repeated_payload,
            "missing_last_observations": absent_last, "missing_volume_observations": absent_volume,
            "tick_minutes": len(minutes), "deduplication_performed": False,
            "tick_grid_checked": tick_size is not None,
            "note": "Same-time and identical ticks can be valid; inventory only, no deletion"}, minutes


def coverage(m1_minutes, tick_minutes, declared_windows):
    """Measure against explicit UTC quote-session windows, never assume 24/7."""
    expected = set()
    previous_end = None
    budget = 0
    if not isinstance(declared_windows, list) or not declared_windows:
        raise IntakeError("Explicit expected UTC quote-session windows are required")
    for window in declared_windows:
        start, end = utc_time(window["start"]), utc_time(window["end_exclusive"])
        if start >= end or start.second or end.second or start.microsecond or end.microsecond:
            raise IntakeError("Invalid session window/minute alignment")
        if previous_end is not None and start < previous_end:
            raise IntakeError("Session windows overlap or are out of order")
        size = int((end-start).total_seconds() // 60)
        budget += size
        if budget > 2_000_000:
            raise IntakeError("Expected-minute diagnostic budget exceeded")
        expected.update(start + i*MINUTE for i in range(size))
        previous_end = end
    missing_bars, missing_ticks = expected - m1_minutes, expected - tick_minutes
    return {"expected_quote_minutes": len(expected), "missing_m1_minutes": len(missing_bars),
            "expected_minutes_without_ticks": len(missing_ticks),
            "m1_minutes_without_ticks": len((m1_minutes & expected) - tick_minutes),
            "observed_m1_minutes_outside_windows": len(m1_minutes - expected),
            "observed_tick_minutes_outside_windows": len(tick_minutes - expected),
            "first_missing_m1_utc": min(missing_bars).isoformat() if missing_bars else None,
            "first_missing_tick_minute_utc": min(missing_ticks).isoformat() if missing_ticks else None,
            "real_tick_fraction_in_tester": None,
            "note": "Coverage measures declared expectations; it does not prove tick completeness or source authority"}


def _local_file(value, root):
    if not value:
        return None
    path = (root / value).resolve()
    if not path.is_relative_to(root.resolve()):
        raise IntakeError("History path escapes the explicitly selected evidence root")
    if not path.is_file():
        raise IntakeError("Declared history file is missing")
    return path


def inspect_inputs(template_path: Path, evidence_root: Path, windows_path: Path | None = None):
    """Audit an explicit local template; never manufacture pins or readiness."""
    if not evidence_root.is_dir():
        raise IntakeError("Evidence root must be an explicitly selected existing directory")
    template = strict_json(template_path.read_text(encoding="utf-8"))
    if template.get("schema") != "LSR_ENVIRONMENT_PIN_TEMPLATE_V1":
        raise IntakeError("Unknown input template schema")
    missing = []
    for group in ("specification", "cost_model", "history", "tester_ini", "cost_settings"):
        record = template.get(group)
        if not isinstance(record, dict) or not record:
            missing.append(group)
        else:
            missing.extend(f"{group}.{key}" for key, value in record.items() if value is None or value == "")
    # These additional fields were missing from the earlier template; do not infer them.
    for group, keys in {"specification": ("chart_mode", "execution_mode"),
                        "cost_model": ("margin_mode",),
                        "history": ("duplicate_tick_policy", "outlier_review_policy")}.items():
        for key in keys:
            if template.get(group, {}).get(key) is None:
                missing.append(f"{group}.{key}")
    history = template.get("history", {})
    size = template.get("specification", {}).get("tick_size")
    size = number(str(size), positive=True) if size is not None else None
    reports, seen_minutes = {}, {}
    for kind, key, routine in (("m1", "m1_path", audit_m1), ("ticks", "tick_path", audit_ticks)):
        path = _local_file(history.get(key), evidence_root)
        if path:
            report, minutes = routine(path, size)
            expected_hash = history.get("m1_sha256" if kind == "m1" else "tick_sha256")
            if expected_hash and report["sha256"] != expected_hash:
                raise IntakeError("History content differs from the declared pin")
            reports[kind], seen_minutes[kind] = report, minutes
    measured = None
    window_ref = None
    if windows_path:
        windows = strict_json(windows_path.read_text(encoding="utf-8"))
        window_ref = {"path": str(windows_path), "sha256": sha256_file(windows_path)}
        if set(seen_minutes) == {"m1", "ticks"}:
            measured = coverage(seen_minutes["m1"], seen_minutes["ticks"], windows)
    return {"schema": "LSR_PINNING_INPUT_AUDIT_V1", "status": "OBSERVATIONS_ONLY_REPLAY_BLOCKED",
            "template": {"path": str(template_path), "sha256": sha256_file(template_path)},
            "missing_fields": sorted(set(missing)), "data": reports, "coverage": measured,
            "declared_windows": window_ref, "evidence_admitted": False,
            "mt5_import_performed": False, "runtime_tests_executed": 0,
            "pin_generation_allowed": False, "smoke_allowed": False, "official_edge_verdict": None,
            "limitations": ["No file repair, time shifting or tick deduplication",
                            "Expected sessions, warm-up and outlier policy need independent authority",
                            "Spec/cost field presence does not establish their historical applicability",
                            "No symbol or fee-settings persistence/import round-trip has been verified"]}
