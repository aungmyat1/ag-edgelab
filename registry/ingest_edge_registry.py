#!/usr/bin/env python3
"""Ingest MT5 Tester cache, TPB files, and Markdown audit reports into edge_registry.db."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

MMT = ZoneInfo("Asia/Rangoon")

DEFAULT_TERMINAL = Path(
    r"C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\9BB124B7D418C7FB69DF2865535BA9BF"
)

EMPTY_4PART = {
    "entry_window": {"status": "unmapped"},
    "trigger": {"status": "unmapped"},
    "confirmation": {"status": "unmapped"},
    "trade_management": {"status": "unmapped"},
}


def now_mmt_iso() -> str:
    return datetime.now(MMT).isoformat(timespec="seconds")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def infer_split_role(name: str, text: str = "") -> str:
    hay = f"{name} {text[:4000]}".upper()
    if "WALK" in hay or "WF_" in hay or "FOLD" in hay:
        return "WALK_FORWARD"
    if "OOS" in hay or "OUT_OF_SAMPLE" in hay or "OUT-OF-SAMPLE" in hay:
        return "OOS"
    if "1Y" in hay or "FULL_YEAR" in hay or "365" in hay:
        return "FULL_YEAR"
    return "IS"


def infer_edge_verified(name: str, text: str) -> int:
    hay = f"{name} {text}".upper()
    if "EDGE_VERIFIED=TRUE" in hay or "EDGE_VERIFIED: TRUE" in hay:
        return 1
    if "QUARANTINE" in hay or "EDGE_VERIFIED=FALSE" in hay or "NO VERIFIED EDGE" in hay:
        return 0
    return 0


def _find_float(patterns: list[str], clean: str) -> float | None:
    for pat in patterns:
        m = re.search(pat, clean, flags=re.IGNORECASE)
        if m:
            raw = m.group(1).replace(",", "").replace("−", "-").strip()
            try:
                return float(raw)
            except ValueError:
                continue
    return None


def _read_text_lenient(path: Path) -> str:
    raw = path.read_bytes()
    if raw[:2] == b"\xff\xfe":
        return raw.decode("utf-16-le", errors="ignore")
    if raw[:2] == b"\xfe\xff":
        return raw.decode("utf-16-be", errors="ignore")
    for enc in ("utf-8", "utf-16", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def extract_metrics_from_text(text: str) -> dict[str, float | int | None]:
    # MT5 Tester HTML reports store label/value pairs in adjacent <td> cells:
    #   <td>Profit Factor:</td><td>1.23</td>
    # Handle that natively BEFORE any tag stripping, then fall back to text regex.
    def cell_after(label_re: str) -> float | None:
        cell_pattern = re.compile(
                r"<td[^>]*>\s*" + label_re + r"\s*:?\s*</td>\s*<td[^>]*>(.*?)</td>",
                flags=re.IGNORECASE | re.DOTALL,
        )
        m = cell_pattern.search(text)
        if not m:
            return None
        raw = re.sub(r"<[^>]+>", "", m.group(1)).replace(",", "").replace("−", "-").strip()
        try:
            return float(raw)
        except ValueError:
            return None

    net = cell_after(r"Total\s+Net\s+Profit")
    pf = cell_after(r"Profit\s+Factor")
    trades_val = cell_after(r"Total\s+Trades")
    if pf is None:
        pf = cell_after(r"Recovery\s+Factor")  # some MT5 skins omit PF; recovery is not PF — keep None
    dd = cell_after(r"Balance\s+Drawdown\s+Relative")  # e.g. "3.45%"
    if dd is None:
        dd = cell_after(r"Maximal\s+Drawdown")

    if net is None or pf is None or trades_val is None:
        # Fallback: plain-text markdown/CSV style reports
        clean = re.sub(r"<[^>]+>", " ", text)
        clean = re.sub(r"\s+", " ", clean)
        if net is None:
            net = _find_float([r"\btotal\s+net\s+profit\s*[:=]?\s*([+-−]?\d+(?:\.\d+)?)", r"\bnet\s+profit\s*[:=]?\s*([+-−]?\d+(?:\.\d+)?)"], clean)
        if pf is None:
            pf = _find_float([r"\bprofit\s+factor\s*[:=]?\s*(-?\d+(?:\.\d+)?)", r"\bPF\s*[:=]\s*(-?\d+(?:\.\d+)?)"], clean)
        if trades_val is None:
            trades_val = _find_float([r"\btotal\s+trades?\s*[:=]?\s*(\d+)", r"\btrades?\s*[:=]?\s*(\d+)"], clean)
        if dd is None:
            dd = _find_float([r"\bmaximal\s+drawdown\s*.*?\((\d+(?:\.\d+)?)%\)", r"\bmax\s+dd\s*[:=]?\s*(\d+(?:\.\d+)?)%?"], clean)

    exp_r = cell_after(r"Expectancy") or _find_float([r"\bexpectancy\s*(?:\(r\))?\s*[:=]?\s*([+-−]?\d+(?:\.\d+)?)"],
                                                     re.sub(r"<[^>]+>", " ", re.sub(r"\s+", " ", text)))

    return {
        "total_trades": int(trades_val) if trades_val is not None else 0,
        "profit_factor": pf,
        "net_profit": net,
        "max_dd_pct": dd,
        "expectancy_r": exp_r,
    }


def parse_cache_filename(path: Path) -> tuple[str, str, str, str, str]:
    # Typical MT5 cache pattern: EA.SYMBOL.PERIOD.YYYYMMDD_YYYYMMDD.ext
    parts = path.stem.split(".")
    ea = parts[0] if len(parts) >= 1 else path.stem
    symbol = parts[1] if len(parts) >= 2 else "UNKNOWN"
    tf = parts[2] if len(parts) >= 3 else "UNK"
    date_range = "UNSPECIFIED"
    for p in parts[3:]:
        if re.fullmatch(r"\d{8}_\d{8}", p):
            date_range = p
            break
    start_utc, end_utc = ("1970-01-01", "1970-01-01")
    if "_" in date_range:
        s, e = date_range.split("_", 1)
        start_utc = f"{s[:4]}-{s[4:6]}-{s[6:8]}"
        end_utc = f"{e[:4]}-{e[4:6]}-{e[6:8]}"
    return ea, symbol, tf, start_utc, end_utc


def parse_tpb_filename(path: Path) -> tuple[str, str, str]:
    # Example: TPB_ADMIT_EURUSD_20250101_20260930.html, TPB_COUNT_XAUUSD_...
    # Pattern: TPB_<PREFIX>_<SYMBOL>_<YYYYMMDD>_<YYYYMMDD>[-suffix].ext
    m = re.search(r"TPB_([A-Z]+)_([A-Z0-9]+)_\d{8}_\d{8}", path.name, re.I)
    if m:
        return m.group(2).upper(), "UNK", f"TPB_{m.group(1).upper()}"
    return "UNKNOWN", "UNK", "TPB_REPORT"


def ensure_parent_records(
    conn: sqlite3.Connection,
    version_id: str,
    strategy_id: str,
    mq5_sha256: str,
    dataset_id: str,
    symbol: str,
    timeframe: str,
    start_utc: str,
    end_utc: str,
    ts_mmt: str,
) -> None:
    conn.execute(
        """
        INSERT OR IGNORE INTO strategies (strategy_id, name, asset_class, primary_symbol, primary_tf, created_at_mmt)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (strategy_id, strategy_id, "MULTI", symbol, timeframe, ts_mmt),
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO strategy_versions (
            version_id, strategy_id, parent_version_id, semver_or_tag, mq5_path, mq5_sha256,
            entry_window_json, trigger_json, confirmation_json, trade_management_json,
            status, created_at_mmt
        )
        VALUES (?, ?, NULL, ?, NULL, ?, ?, ?, ?, ?, 'IMPORTED', ?)
        """,
        (
            version_id,
            strategy_id,
            version_id,
            mq5_sha256,
            json.dumps(EMPTY_4PART["entry_window"]),
            json.dumps(EMPTY_4PART["trigger"]),
            json.dumps(EMPTY_4PART["confirmation"]),
            json.dumps(EMPTY_4PART["trade_management"]),
            ts_mmt,
        ),
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO datasets (
            dataset_id, source_venue, symbol, timeframe, tick_quality,
            range_start_utc, range_end_utc, artifact_sha256, median_spread_pts
        )
        VALUES (?, 'MT5_VTMARKETS', ?, ?, 'UNKNOWN', ?, ?, ?, NULL)
        """,
        (dataset_id, symbol, timeframe, start_utc, end_utc, mq5_sha256),
    )


def upsert_run(
    conn: sqlite3.Connection,
    run_id: str,
    version_id: str,
    dataset_id: str,
    source_type: str,
    split_role: str,
    artifact_path: Path,
    artifact_sha256: str,
    metrics: dict[str, float | int | None],
    edge_verified: int,
    notes: str,
    ts_mmt: str,
) -> bool:
    cur = conn.execute(
        """
        INSERT OR IGNORE INTO backtest_runs (
            run_id, version_id, dataset_id, source_type, split_role,
            artifact_path, artifact_sha256, total_trades, profit_factor,
            net_profit, max_dd_pct, expectancy_r, spread_sl_ratio,
            edge_verified, notes, ingested_at_mmt
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?)
        """,
        (
            run_id,
            version_id,
            dataset_id,
            source_type,
            split_role,
            str(artifact_path),
            artifact_sha256,
            metrics["total_trades"] or 0,
            metrics["profit_factor"],
            metrics["net_profit"],
            metrics["max_dd_pct"],
            metrics["expectancy_r"],
            edge_verified,
            notes,
            ts_mmt,
        ),
    )
    return cur.rowcount > 0


def seal_edge_verdicts(conn: sqlite3.Connection, ts_mmt: str) -> int:
    """Mirror every version into edge_verdicts (INSERT OR IGNORE keeps prior human verdicts)."""
    cur = conn.execute(
        """
        INSERT OR IGNORE INTO edge_verdicts (version_id, edge_verified, verdict, updated_at_mmt)
        SELECT version_id, 0, 'CANDIDATE', ? FROM strategy_versions
        """,
        (ts_mmt,),
    )
    return cur.rowcount


def ingest(
    db_path: Path,
    schema_path: Path | None,
    terminal_dir: Path,
    dry_run: bool,
) -> dict[str, int]:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")

    if schema_path and schema_path.exists():
        conn.executescript(schema_path.read_text(encoding="utf-8"))

    ts_mmt = now_mmt_iso()
    counts = {"cache_inserted": 0, "tpb_inserted": 0, "md_inserted": 0, "skipped_dupes": 0}

    cache_dir = terminal_dir / "Tester" / "cache"
    tester_dir = terminal_dir / "Tester"
    files_dir = terminal_dir / "MQL5" / "Files"

    # 1. MT5 Tester cache artifacts
    if cache_dir.exists():
        for path in sorted(cache_dir.rglob("*")):
            if not path.is_file():
                continue
            digest = sha256_file(path)
            ea, symbol, tf, start_utc, end_utc = parse_cache_filename(path)
            strategy_id = re.sub(r"_v\d+.*$", "", ea, flags=re.I) or ea
            dataset_id = f"DS_{symbol}_{tf}_{start_utc}_{end_utc}"
            split_role = infer_split_role(path.name)
            run_id = f"RUN_CACHE_{digest[:16]}"

            ensure_parent_records(
                conn, ea, strategy_id, digest, dataset_id, symbol, tf, start_utc, end_utc, ts_mmt
            )
            inserted = upsert_run(
                conn,
                run_id=run_id,
                version_id=ea,
                dataset_id=dataset_id,
                source_type="TESTER_CACHE",
                split_role=split_role,
                artifact_path=path,
                artifact_sha256=digest,
                metrics={"total_trades": 0, "profit_factor": None, "net_profit": None, "max_dd_pct": None, "expectancy_r": None},
                edge_verified=0,
                notes="Binary/cache artifact; metrics pending .tst/.htm decoder",
                ts_mmt=ts_mmt,
            )
            if inserted:
                counts["cache_inserted"] += 1
            else:
                counts["skipped_dupes"] += 1

    # 2. Tester TPB* report files (HTML only; the .png/-hst/-mfemae are chart exports)
    if tester_dir.exists():
        for path in sorted(tester_dir.glob("TPB*")):
            if not path.is_file() or path.suffix.lower() != ".html":
                continue
            digest = sha256_file(path)
            symbol, tf, prefix = parse_tpb_filename(path)
            version_id = f"{prefix}_{symbol}_{tf}"
            dataset_id = f"DS_{symbol}_{tf}_TPB"
            text = _read_text_lenient(path)
            metrics = extract_metrics_from_text(text)
            split_role = infer_split_role(path.name, text)
            verified = infer_edge_verified(path.name, text)
            run_id = f"RUN_TPB_{digest[:16]}"

            ensure_parent_records(
                conn, version_id, prefix, digest, dataset_id, symbol, tf, "1970-01-01", "1970-01-01", ts_mmt
            )
            inserted = upsert_run(
                conn,
                run_id=run_id,
                version_id=version_id,
                dataset_id=dataset_id,
                source_type="TPB_HTML",
                split_role=split_role,
                artifact_path=path,
                artifact_sha256=digest,
                metrics=metrics,
                edge_verified=verified,
                notes="TPB admission/report artifact",
                ts_mmt=ts_mmt,
            )
            if inserted:
                counts["tpb_inserted"] += 1
            else:
                counts["skipped_dupes"] += 1

    # 3. Markdown audit & research reports
    if files_dir.exists():
        for path in sorted(files_dir.rglob("*.md")):
            if not path.is_file():
                continue
            digest = sha256_file(path)
            text = _read_text_lenient(path)
            stem = path.stem
            strategy_id = stem.split("_")[0] if "_" in stem else stem
            dataset_id = f"DS_AUDIT_{stem[:32]}"
            metrics = extract_metrics_from_text(text)
            split_role = infer_split_role(path.name, text)
            verified = infer_edge_verified(path.name, text)
            run_id = f"RUN_MD_{digest[:16]}"

            ensure_parent_records(
                conn, stem, strategy_id, digest, dataset_id, "MULTI", "MULTI", "1970-01-01", "1970-01-01", ts_mmt
            )
            inserted = upsert_run(
                conn,
                run_id=run_id,
                version_id=stem,
                dataset_id=dataset_id,
                source_type="AUDIT_MD",
                split_role=split_role,
                artifact_path=path,
                artifact_sha256=digest,
                metrics=metrics,
                edge_verified=verified,
                notes=f"Markdown audit report: {path.name}",
                ts_mmt=ts_mmt,
            )
            if inserted:
                counts["md_inserted"] += 1
            else:
                counts["skipped_dupes"] += 1

    counts["verdicts_sealed"] = seal_edge_verdicts(conn, ts_mmt)

    if dry_run:
        conn.rollback()
    else:
        conn.commit()
    conn.close()
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest MT5 artifacts into edge_registry.db")
    parser.add_argument("--db", type=Path, default=Path("edge_registry.db"))
    parser.add_argument("--schema", type=Path, default=Path("edge_registry.sql"))
    parser.add_argument("--terminal", type=Path, default=DEFAULT_TERMINAL)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    summary = ingest(args.db, args.schema, args.terminal, args.dry_run)
    print(json.dumps({"dry_run": args.dry_run, **summary}, indent=2))


if __name__ == "__main__":
    main()