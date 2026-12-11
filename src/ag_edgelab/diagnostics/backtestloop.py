"""Read-only BacktestLoop evidence intake, never a simulator or edge authority.

API shapes: https://backtestloop.com/api-reference (reviewed 2026-12-10).
Reuse EdgeLab fingerprints; retain incomplete vendor evidence as observations.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation
import json
import math
from pathlib import Path
import re
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from ag_edgelab.data.fingerprint import sha256_file, sha256_json

BASE = "https://api.backtestloop.com/dev"
ROUTES = re.compile(
    r"/(?:health|v1/market-data/(?:providers|symbols|symbol-types|timeframes|broker-fee-models)"
    r"|v1/jobs/[1-9][0-9]*(?:/results(?:/[1-9][0-9]*/(?:trades|orders))?)?)\Z"
)
QUERY_FIELDS = {"provider_id", "symbol_type_id", "search", "limit", "offset",
                "order_by_popularity", "asset_type", "page"}


class IntakeError(ValueError):
    """Malformed, incomplete or unsupported external evidence."""


def strict_json(text: str):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise IntakeError("Duplicate JSON field")
            result[key] = value
        return result
    def invalid(_):
        raise IntakeError("Non-finite JSON constant")
    return json.loads(text, object_pairs_hook=pairs, parse_constant=invalid)


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise IntakeError("Redirect refused; authentication stays on the fixed API host")


def _network(request: Request):
    try:
        with build_opener(_NoRedirect()).open(request, timeout=10) as response:
            raw = response.read(8 * 1024 * 1024 + 1)
            if len(raw) > 8 * 1024 * 1024:
                raise IntakeError("API response exceeds byte limit")
        return strict_json(raw.decode("utf-8"))
    except HTTPError as exc:
        # Do not echo headers, URLs, provider bodies or credentials in errors.
        raise IntakeError(f"BacktestLoop GET failed: HTTP {exc.code}") from None
    except (URLError, TimeoutError, UnicodeError):
        raise IntakeError("BacktestLoop GET transport failed") from None


def _positive_id(value):
    if type(value) is not int or value <= 0:
        raise IntakeError("Expected a positive integer identifier")
    return value


def _same_id(actual, expected):
    return type(actual) is int and actual == expected


class BacktestLoopReader:
    """GET-only allowlisted client. No create/run/upload/delete methods."""
    def __init__(self, api_key: str = "", *, transport: Callable = _network):
        self._key = api_key
        self._transport = transport

    def __repr__(self):
        return "BacktestLoopReader(credentials=REDACTED, mode=GET_ONLY)"

    def get(self, path: str, **query):
        if not ROUTES.fullmatch(path) or set(query) - QUERY_FIELDS:
            raise IntakeError("Route/query not in read-only allowlist")
        if any(not isinstance(v, (str, int, bool)) for v in query.values()):
            raise IntakeError("Unsupported query value")
        if path != "/health" and not self._key:
            raise IntakeError("BACKTESTLOOP_API_KEY is required for authenticated reads")
        headers = {"Accept": "application/json"}
        if self._key and path != "/health":
            headers["Authorization"] = "Bearer " + self._key
        suffix = "?" + urlencode(query) if query else ""
        request = Request(BASE + path + suffix, headers=headers, method="GET")
        try:
            return self._transport(request)
        except IntakeError:
            raise
        except Exception:
            raise IntakeError("BacktestLoop transport failed; details suppressed") from None

    def catalog(self):
        return {name: self.get("/v1/market-data/" + route) for name, route in (
            ("providers", "providers"), ("symbol_types", "symbol-types"),
            ("timeframes", "timeframes"), ("fee_models", "broker-fee-models"))}

    def pages(self, job_id: int, result_id: int, kind: str, *, max_pages=100):
        _positive_id(job_id)
        _positive_id(result_id)
        if kind not in ("trades", "orders") or type(max_pages) is not int or not 1 <= max_pages <= 100:
            raise IntakeError("Invalid page request or resource bound")
        rows, fingerprints, total = [], set(), None
        for number in range(1, max_pages + 1):
            page = self.get(f"/v1/jobs/{job_id}/results/{result_id}/{kind}", page=number, limit=500)
            if not isinstance(page, dict) or not isinstance(page.get(kind), list):
                raise IntakeError("Unexpected page shape")
            for field in ("total", "page", "limit", "total_pages"):
                if type(page.get(field)) is not int:
                    raise IntakeError("Invalid pagination metadata")
            n = page["total"]
            expected_pages = max(1, math.ceil(n / 500))
            if n < 0 or page["page"] != number or page["limit"] != 500 or page["total_pages"] not in (
                (0, 1) if n == 0 else (expected_pages,)
            ):
                raise IntakeError("Inconsistent pagination")
            if total is not None and total != n:
                raise IntakeError("Result population changed between pages")
            total = n
            if expected_pages > max_pages:
                raise IntakeError("Result exceeds declared page budget; no partial export")
            expected_rows = min(500, max(0, n - len(rows)))
            if len(page[kind]) != expected_rows:
                raise IntakeError("Missing or excess page rows")
            fingerprint = sha256_json(page[kind])
            if fingerprint in fingerprints and page[kind]:
                raise IntakeError("Repeated page population")
            fingerprints.add(fingerprint)
            rows.extend(page[kind])
            if number == expected_pages:
                return rows
        raise IntakeError("Page budget exhausted")

    def export_result(self, job_id: int, result_id: int):
        _positive_id(job_id)
        _positive_id(result_id)
        job = self.get(f"/v1/jobs/{job_id}")
        results = self.get(f"/v1/jobs/{job_id}/results")
        if not isinstance(job, dict) or not _same_id(job.get("id"), job_id) or not isinstance(results, list):
            raise IntakeError("Invalid job/result identity")
        matches = [r for r in results if isinstance(r, dict) and _same_id(r.get("id"), result_id)]
        if len(matches) != 1 or not _same_id(matches[0].get("job_id"), job_id):
            raise IntakeError("Result does not belong uniquely to the selected job")
        result = matches[0]
        if result.get("status") != "complete":
            raise IntakeError("Selected result is not complete")
        return {"schema": "BACKTESTLOOP_READ_ONLY_EXPORT_V1", "job_id": job_id,
                "result_id": result_id, "job": job, "result": result,
                "trades": self.pages(job_id, result_id, "trades"),
                "orders": self.pages(job_id, result_id, "orders"),
                "authority": "EXTERNAL_OBSERVATION_NOT_VERIFICATION"}


def _money(value):
    if value is None or isinstance(value, bool):
        raise IntakeError("Missing/invalid reported amount; never defaulted to zero")
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        raise IntakeError("Invalid reported number") from None
    if not result.is_finite():
        raise IntakeError("Non-finite reported number")
    return result


def _time(value):
    if not isinstance(value, str):
        raise IntakeError("Missing trade timestamp")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise IntakeError("Invalid trade timestamp") from None
    if result.tzinfo is None or result.utcoffset() is None:
        raise IntakeError("Naive timestamp cannot establish event ordering")
    return result


def inspect_export(document: dict, candidate: dict):
    """Validate observations without guessing fees, risk, venue or native IDs."""
    if document.get("schema") != "BACKTESTLOOP_READ_ONLY_EXPORT_V1":
        raise IntakeError("Unsupported export schema")
    jid, rid = document.get("job_id"), document.get("result_id")
    _positive_id(jid)
    _positive_id(rid)
    job, result = document.get("job"), document.get("result")
    if not isinstance(job, dict) or not isinstance(result, dict) or not _same_id(job.get("id"), jid) or not _same_id(result.get("id"), rid) or not _same_id(result.get("job_id"), jid):
        raise IntakeError("Export identities do not reconcile")
    if result.get("status") != "complete":
        raise IntakeError("Incomplete result")
    trades, orders = document.get("trades"), document.get("orders")
    if not isinstance(trades, list) or not isinstance(orders, list):
        raise IntakeError("Missing trade/order population")
    # Bind configuration to the selected result, not a possibly edited current job.
    params = result.get("params")
    if not isinstance(params, dict):
        raise IntakeError("Selected result parameters are missing")
    symbol = params.get("symbol")
    if not isinstance(symbol, str) or not symbol:
        raise IntakeError("Result instrument is missing")
    reported_pnl, reported_commission, missing_commission, open_n = Decimal(0), Decimal(0), 0, 0
    for row in trades:
        if not isinstance(row, dict) or row.get("symbol") != symbol or row.get("side") not in ("long", "short"):
            raise IntakeError("Invalid trade instrument/side")
        entry = _time(row.get("entry_time"))
        if _money(row.get("size")) <= 0 or _money(row.get("entry_price")) <= 0:
            raise IntakeError("Invalid trade size/entry price")
        if row.get("exit_time") is None:
            open_n += 1
        else:
            if _time(row["exit_time"]) < entry or _money(row.get("exit_price")) <= 0:
                raise IntakeError("Invalid exit chronology/price")
            reported_pnl += _money(row.get("pnl"))
        if row.get("commission") is None:
            missing_commission += 1
        else:
            reported_commission += _money(row["commission"])
    reasons = ["ENGINE_PARITY_UNPROVEN", "VENUE_CONTRACT_UNPROVEN", "DATA_EXPOSURE_UNRESOLVED",
               "PNL_COST_SIGN_AND_INCLUSION_UNSPECIFIED", "NATIVE_FILL_POSITION_INITIAL_RISK_MISSING"]
    expected = candidate.get("pinned_evidence", {}).get("symbol")
    if symbol != expected:
        reasons.append("INSTRUMENT_MISMATCH")
    if params.get("timeframe") not in ("5m", "M5"):
        reasons.append("TIMEFRAME_MISMATCH")
    if open_n:
        reasons.append("OPEN_TRADES_PRESENT")
    if missing_commission:
        reasons.append("COMMISSION_MISSING")
    return {"schema": "EXTERNAL_BACKTEST_OBSERVATION_V1", "job_id": jid, "result_id": rid,
            "source_document_sha256": sha256_json(document), "candidate_id": candidate.get("strategy_id"),
            "observed_symbol": symbol, "trades": len(trades), "orders": len(orders),
            "open_trades": open_n, "reported_closed_pnl_sum": str(reported_pnl),
            "reported_commission_sum": None if missing_commission else str(reported_commission),
            "net_profit": None, "net_r": None, "profit_factor": None,
            "verification_admissible": False, "blockers": reasons,
            "official_edge_verdict": None, "promotion_allowed": False}


def candidate_preflight(path: Path):
    """Read candidate pins and expose blockers; cannot grant authority or run jobs."""
    candidate = strict_json(path.read_text(encoding="utf-8"))
    checksum = path.with_suffix(".sha256")
    if not checksum.is_file() or checksum.read_text().strip() != sha256_file(path):
        raise IntakeError("Candidate detached checksum missing or mismatched")
    checked = []
    blockers = []
    for name, record in candidate.get("artifacts", {}).items():
        if not isinstance(record, dict) or not record.get("path") or not record.get("sha256"):
            blockers.append("ARTIFACT_UNPINNED:" + name)
            continue
        artifact = Path(record["path"])
        if not artifact.is_file() or sha256_file(artifact) != record["sha256"]:
            raise IntakeError("Candidate artifact missing or hash-mismatched: " + name)
        checked.append(name)
    for key in ("m1_or_tick_history", "broker_clock_dst_session_spec", "symbol_commission_swap_spec"):
        record = candidate.get("pinned_evidence", {}).get(key, {})
        if not record.get("path") or not record.get("sha256"):
            blockers.append("EVIDENCE_UNPINNED:" + key)
        elif not Path(record["path"]).is_file() or sha256_file(record["path"]) != record["sha256"]:
            raise IntakeError("Evidence file missing or hash-mismatched: " + key)
    blockers.extend("CONTRACT_UNRESOLVED:" + s for s in candidate.get("unresolved_before_freeze", []))
    blockers.extend(["EVIDENCE_ADMISSION_AND_ENGINE_PARITY_NOT_ESTABLISHED",
                     "RUNTIME_FIXTURES_AND_SMOKE_NOT_PROVEN"])
    return {"schema": "LSR_EXTERNAL_RESEARCH_PREFLIGHT_V1", "status": "BLOCKED",
            "candidate_id": candidate.get("strategy_id"), "candidate_version": candidate.get("candidate_version"),
            "candidate_manifest_sha256": sha256_file(path), "verified_artifact_pins": checked,
            "blockers": blockers, "backtestloop_runtime": "PYTHON_BACKTRADER_NOT_NATIVE_MQL5",
            "mt5_pin_generation_allowed": False, "external_job_run_allowed": False,
            "official_edge_verdict": None, "promotion_allowed": False}
