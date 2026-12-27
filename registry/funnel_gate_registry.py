"""Fail-closed funnel gate verdicts for the ag-edgelab pipeline.

Tracks sequential funnel gate verdicts (S0_TRIGGER -> S1_CONFIRM -> S2_EXEC_FILL)
per run_id / strategy_version_id. Blocks downstream stage writes if the
immediately preceding stage is not PASSED (UNIQUE constraint + explicit
precondition check inside a transaction). Computes delta_r relative to the
prior passed stage and enforces minimum sample-size / win-rate gates.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import sqlite3
from typing import Iterable

STAGE_ORDER: tuple[str, ...] = ("S0_TRIGGER", "S1_CONFIRM", "S2_EXEC_FILL")

PREV_STAGE: dict[str, str | None] = {
    "S0_TRIGGER": None,
    "S1_CONFIRM": "S0_TRIGGER",
    "S2_EXEC_FILL": "S1_CONFIRM",
}


@dataclass(frozen=True)
class GatePolicy:
    stage: str
    min_n: int
    min_wr: float
    max_wr: float | None = None
    require_positive_delta_r: bool = False


DEFAULT_POLICIES: dict[str, GatePolicy] = {
    "S0_TRIGGER": GatePolicy("S0_TRIGGER", min_n=100, min_wr=0.32, max_wr=0.38),
    "S1_CONFIRM": GatePolicy("S1_CONFIRM", min_n=50, min_wr=0.42, max_wr=0.55, require_positive_delta_r=True),
    "S2_EXEC_FILL": GatePolicy("S2_EXEC_FILL", min_n=30, min_wr=0.40, max_wr=None),
}

POLICY_PROFILES: dict[str, dict[str, GatePolicy]] = {
    "DEV": DEFAULT_POLICIES,
    "SMOKE": {
        "S0_TRIGGER": GatePolicy("S0_TRIGGER", min_n=1, min_wr=0.0, max_wr=None),
        "S1_CONFIRM": GatePolicy("S1_CONFIRM", min_n=1, min_wr=0.0, max_wr=None, require_positive_delta_r=False),
        "S2_EXEC_FILL": GatePolicy("S2_EXEC_FILL", min_n=0, min_wr=0.0, max_wr=None),
    },
    "DIAGNOSTIC": {
        "S0_TRIGGER": GatePolicy("S0_TRIGGER", min_n=10, min_wr=0.20, max_wr=None),
        "S1_CONFIRM": GatePolicy("S1_CONFIRM", min_n=5, min_wr=0.25, max_wr=None, require_positive_delta_r=False),
        "S2_EXEC_FILL": GatePolicy("S2_EXEC_FILL", min_n=0, min_wr=0.0, max_wr=None),
    },
}


class FunnelGateBlockedError(RuntimeError):
    """Raised when a downstream funnel stage is attempted before its prerequisite passes."""


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS funnel_gate_verdicts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    strategy_version_id TEXT NOT NULL,
    stage TEXT NOT NULL CHECK (stage IN ('S0_TRIGGER', 'S1_CONFIRM', 'S2_EXEC_FILL')),
    evaluation_mode TEXT NOT NULL DEFAULT 'DEV'
        CHECK (evaluation_mode IN ('DEV', 'SMOKE', 'DIAGNOSTIC')),
    n_trades INTEGER NOT NULL CHECK (n_trades >= 0),
    win_rate REAL NOT NULL CHECK (win_rate >= 0.0 AND win_rate <= 1.0),
    exp_r REAL NOT NULL,
    delta_r REAL,
    verdict TEXT NOT NULL CHECK (verdict IN ('PASSED', 'FAILED', 'BLOCKED')),
    block_reason TEXT,
    recorded_at_utc TEXT NOT NULL,
    UNIQUE (run_id, stage)
);

CREATE INDEX IF NOT EXISTS idx_funnel_run_stage
    ON funnel_gate_verdicts (run_id, stage);
"""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def connect_registry(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    conn.executescript(SCHEMA_SQL)
    _ensure_evaluation_mode_column(conn)
    return conn


def _ensure_evaluation_mode_column(conn: sqlite3.Connection) -> None:
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(funnel_gate_verdicts)").fetchall()}
    if "evaluation_mode" not in cols:
        conn.execute(
            "ALTER TABLE funnel_gate_verdicts "
            "ADD COLUMN evaluation_mode TEXT NOT NULL DEFAULT 'DEV' "
            "CHECK (evaluation_mode IN ('DEV', 'SMOKE', 'DIAGNOSTIC'))"
        )


def get_policies_for_mode(mode: str) -> dict[str, GatePolicy]:
    key = mode.upper()
    if key not in POLICY_PROFILES:
        raise ValueError(f"Unknown evaluation mode: {mode}")
    return POLICY_PROFILES[key]


def get_stage_verdict(conn: sqlite3.Connection, run_id: str, stage: str) -> sqlite3.Row | None:
    cur = conn.execute(
        """
        SELECT run_id, strategy_version_id, stage, n_trades, win_rate, exp_r, delta_r, verdict, block_reason
        FROM funnel_gate_verdicts
        WHERE run_id = ? AND stage = ?
        """,
        (run_id, stage),
    )
    return cur.fetchone()


def can_execute_stage(conn: sqlite3.Connection, run_id: str, stage: str) -> tuple[bool, str]:
    if stage not in PREV_STAGE:
        return False, f"UNKNOWN_STAGE:{stage}"

    prev = PREV_STAGE[stage]
    if prev is None:
        return True, "ROOT_STAGE"

    prev_row = get_stage_verdict(conn, run_id, prev)
    if prev_row is None:
        return False, f"MISSING_PREREQUISITE:{prev}"
    if prev_row["verdict"] != "PASSED":
        return False, f"PREREQUISITE_NOT_PASSED:{prev}={prev_row['verdict']}"
    return True, "OK"


def evaluate_policy(
    policy: GatePolicy,
    n_trades: int,
    win_rate: float,
    delta_r: float | None,
) -> tuple[str, str | None]:
    reasons: list[str] = []
    if n_trades < policy.min_n:
        reasons.append(f"n_trades={n_trades}<{policy.min_n}")
    if win_rate < policy.min_wr:
        reasons.append(f"win_rate={win_rate:.4f}<{policy.min_wr:.4f}")
    if policy.max_wr is not None and win_rate > policy.max_wr:
        reasons.append(f"win_rate={win_rate:.4f}>{policy.max_wr:.4f}")
    if policy.require_positive_delta_r and (delta_r is None or delta_r <= 0.0):
        val = "None" if delta_r is None else f"{delta_r:.4f}"
        reasons.append(f"delta_r={val}<=0")

    if reasons:
        return "FAILED", "; ".join(reasons)
    return "PASSED", None


def record_funnel_gate(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    strategy_version_id: str,
    stage: str,
    n_trades: int,
    win_rate: float,
    exp_r: float,
    evaluation_mode: str = "DEV",
    policies: dict[str, GatePolicy] | None = None,
    raise_on_block: bool = True,
) -> dict:
    """
    Fail-closed gate writer.
    - Blocks downstream stages if the prior stage is missing or not PASSED.
    - Computes delta_r from the prior stage's exp_r when available.
    - evaluation_mode selects the policy profile (DEV / SMOKE / DIAGNOSTIC).
    """
    mode = evaluation_mode.upper()
    active_policies = policies if policies is not None else get_policies_for_mode(mode)
    if stage not in active_policies:
        raise ValueError(f"No policy configured for stage: {stage}")

    policy = active_policies[stage]
    now_iso = _utc_now_iso()

    with conn:
        _ensure_evaluation_mode_column(conn)
        allowed, reason = can_execute_stage(conn, run_id, stage)
        prev_stage = PREV_STAGE[stage]
        prev_row = get_stage_verdict(conn, run_id, prev_stage) if prev_stage else None
        delta_r = (exp_r - float(prev_row["exp_r"])) if prev_row is not None else None

        if not allowed:
            verdict = "BLOCKED"
            block_reason = reason
        else:
            verdict, block_reason = evaluate_policy(policy, n_trades, win_rate, delta_r)

        conn.execute(
            """
            INSERT INTO funnel_gate_verdicts (
                run_id, strategy_version_id, stage, evaluation_mode, n_trades, win_rate,
                exp_r, delta_r, verdict, block_reason, recorded_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(run_id, stage) DO UPDATE SET
                strategy_version_id = excluded.strategy_version_id,
                evaluation_mode = excluded.evaluation_mode,
                n_trades = excluded.n_trades,
                win_rate = excluded.win_rate,
                exp_r = excluded.exp_r,
                delta_r = excluded.delta_r,
                verdict = excluded.verdict,
                block_reason = excluded.block_reason,
                recorded_at_utc = excluded.recorded_at_utc
            """,
            (
                run_id,
                strategy_version_id,
                stage,
                mode,
                n_trades,
                win_rate,
                exp_r,
                delta_r,
                verdict,
                block_reason,
                now_iso,
            ),
        )

    result = {
        "run_id": run_id,
        "strategy_version_id": strategy_version_id,
        "stage": stage,
        "evaluation_mode": mode,
        "n_trades": n_trades,
        "win_rate": win_rate,
        "exp_r": exp_r,
        "delta_r": delta_r,
        "verdict": verdict,
        "block_reason": block_reason,
    }

    if verdict == "BLOCKED" and raise_on_block:
        raise FunnelGateBlockedError(f"{run_id} {stage} blocked: {block_reason}")
    return result


def list_run_verdicts(conn: sqlite3.Connection, run_id: str) -> list[dict]:
    cur = conn.execute(
        """
        SELECT stage, n_trades, win_rate, exp_r, delta_r, verdict, block_reason, recorded_at_utc
        FROM funnel_gate_verdicts
        WHERE run_id = ?
        """,
        (run_id,),
    )
    rows = [dict(r) for r in cur.fetchall()]
    order_map = {s: i for i, s in enumerate(STAGE_ORDER)}
    rows.sort(key=lambda r: order_map.get(r["stage"], 999))
    return rows


def assert_stages_passed(
    conn: sqlite3.Connection,
    run_id: str,
    stages: Iterable[str],
    require_mode: str = "DEV",
) -> None:
    _ensure_evaluation_mode_column(conn)
    cur = conn.execute(
        "SELECT stage, verdict, evaluation_mode FROM funnel_gate_verdicts WHERE run_id = ?",
        (run_id,),
    )
    rows = {r["stage"]: r for r in cur.fetchall()}
    expected_mode = require_mode.upper()
    for st in stages:
        row = rows.get(st)
        if not row or row["verdict"] != "PASSED":
            raise FunnelGateBlockedError(f"{run_id} missing PASSED verdict for {st}")
        if row["evaluation_mode"] != expected_mode:
            raise FunnelGateBlockedError(
                f"{run_id} stage {st} mode={row['evaluation_mode']} != required {expected_mode}"
            )