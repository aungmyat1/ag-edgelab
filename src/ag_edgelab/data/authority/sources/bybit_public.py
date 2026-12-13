"""Public V5 HTTP and verified page cache; no account or research authority.

Raw response bodies and receipts use the existing CAS. Mutable request indexes
only select a receipt; every hit verifies receipt/body content and request identity.
Single-writer cache: atomic publication makes an interrupted run resumable.
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Callable, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import uuid4

from ag_edgelab.data.authority.cas import CasStore
from ag_edgelab.data.authority.rawobj import RawMember, RawObject, member_index_document, merkle_root
from ag_edgelab.data.fingerprint import canonical_json, sha256_json

BASE_URL = "https://api.bybit.com"
ENDPOINTS = {"candles": "/v5/market/kline", "mark": "/v5/market/mark-price-kline",
             "funding": "/v5/market/funding/history"}
UTC = timezone.utc


class PublicDataError(RuntimeError):
    """HTTP, API, schema, retry or cache-integrity failure; never partial success."""


def decode_document(raw: bytes) -> dict:
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                           parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))
        if not isinstance(value, dict):
            raise ValueError("object required")
        return value
    except (ValueError, UnicodeError) as exc:
        raise PublicDataError("malformed JSON response/receipt") from exc


@dataclass(frozen=True)
class HttpResponse:
    status: int
    body: bytes
    headers: Mapping[str, str]


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def public_get(url: str, timeout: float) -> HttpResponse:
    """GET only, fixed public host/routes, bounded body and socket timeout."""
    if not any(url.startswith(BASE_URL + path + "?") for path in ENDPOINTS.values()):
        raise PublicDataError("not an allowed public endpoint")
    request = Request(url, method="GET", headers={"Accept": "application/json",
                      "Accept-Encoding": "identity", "User-Agent": "AG-EdgeLab-public-data/1"})
    try:
        handle = build_opener(_NoRedirect()).open(request, timeout=timeout)
    except HTTPError as exc:
        handle = exc
    with handle:
        body = handle.read(8_000_001)
        if len(body) > 8_000_000:
            raise PublicDataError("response body exceeds page bound")
        return HttpResponse(handle.code, body, dict(handle.headers))


class PageCache:
    def __init__(self, root: Path):
        self.root = Path(root).resolve()
        if any((p / ".git").exists() for p in (self.root, *self.root.parents)):
            raise PublicDataError("raw cache must be outside Git worktrees")
        self.cas = CasStore(self.root / "objects")

    def load(self, request: dict) -> tuple[bytes, dict] | None:
        index = self.root / "requests" / (sha256_json(request) + ".json")
        if not index.exists():
            return None
        pointer = decode_document(index.read_bytes())
        try:
            receipt = decode_document(self.cas.get_bytes(pointer["receipt_sha256"]))
            if receipt["request"] != request or receipt["http_status"] != 200:
                raise PublicDataError("cache request/status mismatch")
            body = self.cas.get_bytes(receipt["body_sha256"])
            member = RawMember(sha256_json(request) + ".json", receipt["body_sha256"], len(body))
            if receipt["raw_object"]["sha256"] != merkle_root((member,)):
                raise PublicDataError("cache raw-object identity mismatch")
            if self.cas.get_text(receipt["raw_object"]["member_index_sha256"]) != member_index_document((member,)):
                raise PublicDataError("cache member index mismatch")
            return body, receipt
        except (KeyError, TypeError, ValueError) as exc:
            raise PublicDataError("malformed cache reference") from exc

    def preserve(self, request: dict, response: HttpResponse, retrieved: datetime) -> tuple[str, dict]:
        digest = self.cas.put_bytes(response.body)
        member = RawMember(sha256_json(request) + ".json", digest, len(response.body))
        raw = RawObject(raw_id="BYBIT_PAGE_" + merkle_root((member,)), source_id="BYBIT_PUBLIC_V5",
                        symbol="BTCUSDT", sha256=merkle_root((member,)),
                        byte_size=len(response.body), member_count=1, source=request["url"],
                        upstream_ref="captured-body-sha256:" + digest,
                        coverage_start=datetime.fromtimestamp(request["start_ms"] / 1000, UTC),
                        coverage_end=datetime.fromtimestamp((request["end_ms"] + 1) / 1000, UTC),
                        retrieval_timestamp=retrieved, timezone="UTC", format="BYBIT_V5_JSON_BODY",
                        local_path="cas:" + digest,
                        member_index_sha256=self.cas.put_text(member_index_document((member,))))
        receipt = {"request": request, "http_status": response.status,
                   "retrieved_at": retrieved.isoformat(), "body_sha256": digest,
                   "raw_object": raw.as_dict(),
                   "coverage_semantics": "requested page envelope, NOT proven observed coverage",
                   "rate_limit_headers": {k.lower(): v for k, v in response.headers.items()
                       if k.lower() in ("retry-after", "x-bapi-limit-status", "x-bapi-limit-reset-timestamp")}}
        return self.cas.put_text(canonical_json(receipt)), receipt

    def publish(self, request: dict, receipt_sha256: str) -> None:
        index = self.root / "requests" / (sha256_json(request) + ".json")
        index.parent.mkdir(parents=True, exist_ok=True)
        temporary = index.with_suffix("." + uuid4().hex + ".part")
        temporary.write_text(canonical_json({"receipt_sha256": receipt_sha256}), encoding="utf-8")
        temporary.replace(index)


class PublicClient:
    def __init__(self, cache: PageCache, *, transport: Callable = public_get,
                 clock: Callable = lambda: datetime.now(UTC), sleep: Callable = time.sleep,
                 timeout: float = 10, attempts: int = 3, max_delay: float = 30,
                 pacing: float = 0.25):
        if (type(attempts) is not int or not 1 <= attempts <= 5 or
                any(not math.isfinite(x) or x <= 0 for x in (timeout, max_delay)) or
                timeout > 60 or max_delay > 60 or not 0 <= pacing <= 10):
            raise ValueError("invalid bounded request policy")
        self.cache, self.transport, self.clock, self.sleep = cache, transport, clock, sleep
        self.timeout, self.attempts, self.max_delay, self.pacing = timeout, attempts, max_delay, pacing

    def wait_for_limit(self, headers: Mapping[str, str], delay: float) -> None:
        try:
            if "retry-after" in headers:
                value = headers["retry-after"]
                delay = max(delay, float(value) if value.isdigit() else
                            (parsedate_to_datetime(value) - self.clock()).total_seconds())
            if headers.get("x-bapi-limit-status") == "0":
                reset = float(headers["x-bapi-limit-reset-timestamp"]) / 1000
                if not math.isfinite(reset) or reset < 0:
                    raise ValueError("invalid reset timestamp")
                delay = max(delay, reset - self.clock().timestamp())
        except (ValueError, KeyError, TypeError) as exc:
            raise PublicDataError("malformed rate-limit header") from exc
        if not math.isfinite(delay) or delay > self.max_delay:
            raise PublicDataError("rate-limit wait exceeds bounded policy; resume later")
        if delay > 0:
            self.sleep(delay)

    @staticmethod
    def validate(body: bytes, kind: str) -> dict:
        doc = decode_document(body)
        if type(doc.get("retCode")) is not int:
            raise PublicDataError("missing/integer retCode required")
        if doc["retCode"] != 0:
            raise PublicDataError(f"Bybit API retCode={doc['retCode']}")
        if type(doc.get("time")) is not int or len(str(doc["time"])) != 13:
            raise PublicDataError("missing/malformed millisecond server time")
        result = doc.get("result")
        if not isinstance(result, dict) or not isinstance(result.get("list"), list):
            raise PublicDataError("missing result/list")
        if result.get("category") != "linear" or (kind != "funding" and result.get("symbol") != "BTCUSDT"):
            raise PublicDataError("response instrument/category differs")
        return {**result, "server_time_ms": doc["time"]}

    def page(self, kind: str, *, start_ms: int, end_ms: int, interval: str | None,
             limit: int) -> tuple[list, dict]:
        if (kind not in ENDPOINTS or type(start_ms) is not int or type(end_ms) is not int or
                len(str(start_ms)) != 13 or len(str(end_ms)) != 13 or start_ms > end_ms):
            raise PublicDataError("invalid page request")
        bound = 200 if kind == "funding" else 1000
        if type(limit) is not int or not 1 <= limit <= bound:
            raise PublicDataError("invalid page limit")
        params = {"category": "linear", "symbol": "BTCUSDT", "limit": limit}
        if kind == "funding":
            params.update(startTime=start_ms, endTime=end_ms)
        else:
            if interval not in ("1", "5", "15", "60", "240", "D"):
                raise PublicDataError("unsupported candle interval")
            params.update(start=start_ms, end=end_ms, interval=interval)
        url = BASE_URL + ENDPOINTS[kind] + "?" + urlencode(sorted(params.items()))
        request = {"url": url, "parameters": params, "start_ms": start_ms, "end_ms": end_ms}
        hit = self.cache.load(request)
        if hit is not None:
            body, receipt = hit
            result = self.validate(body, kind)
            if receipt.get("rate_limit_headers", {}).get("x-bapi-limit-status") == "0":
                self.wait_for_limit(receipt["rate_limit_headers"], 0)
            return result["list"], {**receipt, "server_time_ms": result["server_time_ms"]}
        for attempt in range(self.attempts):
            headers = {}
            try:
                self.sleep(self.pacing)
                response = self.transport(url, self.timeout)
                headers = {k.lower(): v for k, v in response.headers.items()}
                receipt_hash, receipt = self.cache.preserve(request, response, self.clock())
                if response.status == 403:
                    raise PublicDataError("HTTP 403: stop requests; possible IP ban/region restriction")
                if response.status not in (200, 429, 500, 502, 503, 504):
                    raise PublicDataError(f"HTTP {response.status}")
                retry = response.status != 200
                if response.status == 200:
                    doc = decode_document(response.body)
                    retry = doc.get("retCode") in (10000, 10006, 10016, 429)
                    if not retry:
                        result = self.validate(response.body, kind)
                        rows = result["list"]
                        cutoff = min(result["server_time_ms"], int(self.clock().timestamp() * 1000))
                        span = {"1": 60, "5": 300, "15": 900, "60": 3600,
                                "240": 14400, "D": 86400}.get(interval, 0) * 1000
                        try:
                            immutable = all(int(r["fundingRateTimestamp"]) <= cutoff if kind == "funding"
                                            else int(r[0]) + span <= cutoff for r in rows)
                        except (KeyError, TypeError, ValueError, IndexError) as exc:
                            raise PublicDataError("malformed page timestamp") from exc
                        # Preserve all bodies, but never resume from a snapshot
                        # containing a still-changing candle/event.
                        if immutable:
                            self.cache.publish(request, receipt_hash)
                        if headers.get("x-bapi-limit-status") == "0":
                            self.wait_for_limit(headers, 0)
                        return rows, {**receipt, "server_time_ms": result["server_time_ms"]}
            except (TimeoutError, ConnectionError, URLError):
                retry = True
            if retry and attempt + 1 < self.attempts:
                self.wait_for_limit(headers, 0.5 * 2 ** attempt)
        raise PublicDataError("request retry budget exhausted")
