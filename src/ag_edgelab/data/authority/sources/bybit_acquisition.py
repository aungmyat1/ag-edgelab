"""Bounded acquisition into existing EdgeLab data contracts.

This adapter does not register/admit evidence or authorize a research run.
Inputs include an explicit partition registry; the CLI in this checkpoint is
planning-only. Every funding event is observed, never synthesized. The default
research path remains DEVELOPMENT-only; proposed pipeline capture assigns no
dataset role and requires its own exact scope and implementation review.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Sequence

from ag_edgelab.contracts.dataset import DatasetArtifact, DatasetManifest, DatasetRange, DatasetRole
from ag_edgelab.data.authority.partition import DatasetPartitionRegistry, PartitionRole
from ag_edgelab.data.authority.quality import GapRecord, classify_gap, trading_windows
from ag_edgelab.data.authority.rawobj import RawMember, merkle_root
from ag_edgelab.data.authority.resample import TIMEFRAME_MINUTES, closed_bars_asof, floor_utc, resample
from ag_edgelab.data.authority.schema import CanonicalBar, canonical_dataset_hash, dumps_canonical, validate_canonical_series
from ag_edgelab.data.authority.session import SessionContract
from ag_edgelab.data.fingerprint import canonical_json, sha256_json
from .bybit_public import ENDPOINTS, PublicClient, PublicDataError

UTC = timezone.utc
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
INTERVALS = {"M1": "1", "M5": "5", "M15": "15", "H1": "60", "H4": "240", "D1": "D"}
# An explicit expected-observation contract; NOT a historical venue-uptime proof
# and NOT adoption of UTC pivots by any strategy. No FX defaults are changed.
CRYPTO_24_7_UTC = SessionContract("BYBIT_EXPECTED_24_7_UTC_V1", "UTC", 0, 0, 0, 0,
                                description="Continuous expected grid; outages remain gaps, never filled")


def require_utc(value: datetime) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() != timedelta(0) or value.microsecond:
        raise PublicDataError("timestamps must be explicit aware UTC, whole seconds")


def milliseconds(ts: datetime) -> int:
    require_utc(ts)
    return int((ts - EPOCH).total_seconds()) * 1000


def parse_timestamp(value: object) -> datetime:
    # V5 declares milliseconds. Reject seconds, microseconds and fractional units.
    if not isinstance(value, str) or not value.isascii() or not value.isdigit() or len(value) != 13:
        raise PublicDataError("V5 timestamp must be a 13-digit millisecond string")
    number = int(value)
    if number % 1000:
        raise PublicDataError("timestamp is not whole-second aligned")
    try:
        return EPOCH + timedelta(milliseconds=number)
    except OverflowError as exc:
        raise PublicDataError("timestamp out of range") from exc


def decimal_value(value: object, places: int) -> Decimal:
    try:
        if not isinstance(value, str) or len(value) > 80:
            raise ValueError()
        d = Decimal(value)
        if not d.is_finite() or abs(d) >= Decimal("1e12") or d != d.quantize(Decimal(1).scaleb(-places)):
            raise ValueError()
        return d
    except (InvalidOperation, ValueError) as exc:
        raise PublicDataError("nonfinite, malformed or unrepresentable decimal; no rounding allowed") from exc


@dataclass(frozen=True)
class AcquisitionRequest:
    dataset_id: str
    candidate_family: str
    kind: str
    start: datetime                 # includes warmup
    evaluation_start: datetime
    end: datetime                   # half-open
    asof: datetime                  # closure cutoff, not retrieval metadata
    timeframe: str = "M1"
    role: DatasetRole | None = DatasetRole.DEVELOPMENT
    exposure: str = "DEVELOPMENT"
    session_id: str = CRYPTO_24_7_UTC.contract_id
    purpose: str = "RESEARCH_DEVELOPMENT"
    acquisition_contract_sha256: str | None = None

    def __post_init__(self):
        if self.purpose == "PIPELINE_VALIDATION":
            if (self.role is not None or self.exposure != "PIPELINE_VALIDATION_EXPOSED_NOT_UNSEEN" or
                    not isinstance(self.acquisition_contract_sha256, str) or
                    len(self.acquisition_contract_sha256) != 64 or
                    any(c not in "0123456789abcdef" for c in self.acquisition_contract_sha256)):
                raise PermissionError("pipeline retrieval requires a scope identity and no dataset role")
        elif (self.purpose != "RESEARCH_DEVELOPMENT" or self.role != DatasetRole.DEVELOPMENT or
              self.exposure != "DEVELOPMENT" or self.acquisition_contract_sha256 is not None):
            raise PermissionError("WP2 acquisition is DEVELOPMENT-only; validation/OOS/holdout denied")
        for ts in (self.start, self.evaluation_start, self.end, self.asof):
            require_utc(ts)
        if (not self.dataset_id or not self.candidate_family or self.kind not in ENDPOINTS or
                self.timeframe not in INTERVALS or not self.start <= self.evaluation_start < self.end or
                self.session_id != CRYPTO_24_7_UTC.contract_id):
            raise PublicDataError("invalid acquisition interval/identity/session contract")
        if (self.end - self.start) > timedelta(days=366):
            raise PublicDataError("request exceeds one-year bound; use explicit bounded chunks")
        if self.kind != "funding":
            for ts in (self.start, self.evaluation_start, self.end):
                if ts != floor_utc(ts, TIMEFRAME_MINUTES[self.timeframe]):
                    raise PublicDataError("candle interval boundaries must align with the UTC grid")

    def identity_contract(self) -> dict:
        contract = {"provider": "BYBIT_PUBLIC_V5", "symbol": "BTCUSDT", "category": "linear",
                "kind": self.kind, "timeframe": None if self.kind == "funding" else self.timeframe,
                "start": self.start, "evaluation_start": self.evaluation_start, "end": self.end,
                "role": self.role, "session_id": self.session_id,
                "representation": ("FUNDING_DECIMAL_18DP_V1" if self.kind == "funding" else
                                   "CANONICAL_BAR_V1_BTC_STORAGE_8DP_NOT_TICK_SPEC"),
                "timestamp_unit": "milliseconds", "interval_semantics": "UTC_OPEN_HALF_OPEN"}
        if self.purpose == "PIPELINE_VALIDATION":
            contract.update(purpose=self.purpose, exposure=self.exposure,
                            acquisition_contract_sha256=self.acquisition_contract_sha256)
        return contract

    def assert_readable(self, registry: DatasetPartitionRegistry) -> None:
        if self.purpose != "RESEARCH_DEVELOPMENT":
            raise PermissionError("pipeline capture has no admitted partition; use reviewed scope authorization")
        partition = registry.assert_readable(dataset_id=self.dataset_id,
                    candidate_family=self.candidate_family, role=PartitionRole.DEVELOPMENT,
                    requester="BYBIT_PUBLIC_DATA_ADAPTER")
        if not partition.start <= self.start < self.end <= partition.end:
            raise PermissionError("warmup/evaluation request escapes DEVELOPMENT partition")
        # A differently named family must not bypass an existing protected window.
        for p in registry.records:
            if (p.dataset_id == self.dataset_id and p.start < self.end and self.start < p.end
                    and (p.sealed or p.role is not PartitionRole.DEVELOPMENT)):
                raise PermissionError("request overlaps a protected/non-DEVELOPMENT partition")


@dataclass(frozen=True)
class AcquisitionResult:
    request: AcquisitionRequest
    records: tuple[dict, ...]
    bars: tuple[CanonicalBar, ...]
    coverage: dict
    receipts: tuple[dict, ...]
    duplicate_rows: int
    unclosed_timestamps: tuple[datetime, ...]
    dataset_sha256: str
    raw_tree_sha256: str
    provenance_sha256: str

    @property
    def manifest(self) -> DatasetManifest:
        """Existing interchange manifest, explicitly NOT a registry admission."""
        if self.request.purpose == "PIPELINE_VALIDATION":
            raise PermissionError("pipeline capture cannot manufacture a DEVELOPMENT dataset manifest")
        tf = "FUNDING_EVENTS" if self.request.kind == "funding" else self.request.timeframe
        content = self.dataset_sha256 if self.request.kind == "funding" else canonical_dataset_hash(self.bars)
        return DatasetManifest(dataset_id=self.request.dataset_id, instrument="BTCUSDT",
            asset_class="CRYPTO_USDT_LINEAR_PERPETUAL", provider="BYBIT_PUBLIC_V5", source_timezone="UTC",
            timeframes=(tf,), date_range=DatasetRange(start=self.request.start, end=self.request.end),
            role=DatasetRole.DEVELOPMENT,
            artifacts=(DatasetArtifact(timeframe=tf, path="cas:" + content, sha256=content, rows=len(self.records)),),
            lineage={"raw_tree_sha256": self.raw_tree_sha256, "provenance_sha256": self.provenance_sha256},
            metadata={"admission": "NOT_ADMITTED", "kind": self.request.kind,
                      "adapter_dataset_sha256": self.dataset_sha256,
                      "evaluation_start": self.request.evaluation_start.isoformat(),
                      "historical_instrument_specifications": "UNPROVEN"})

    @property
    def warmup_records(self) -> tuple[dict, ...]:
        return tuple(r for r in self.records if datetime.fromisoformat(r["timestamp_utc"]) < self.request.evaluation_start)

    @property
    def evaluated_records(self) -> tuple[dict, ...]:
        return tuple(r for r in self.records if datetime.fromisoformat(r["timestamp_utc"]) >= self.request.evaluation_start)

    def derive(self, target: str) -> tuple[tuple[CanonicalBar, ...], dict]:
        if self.request.kind == "funding":
            raise PublicDataError("funding events cannot be OHLC-resampled")
        bars, audit = resample(self.bars, source_timeframe=self.request.timeframe, target_timeframe=target)
        # Clip buckets that cross the requested beginning/end, never leak a
        # partial warmup into an evaluated bucket, and expose closed bars only.
        span = timedelta(minutes=TIMEFRAME_MINUTES[target])
        closed = closed_bars_asof(bars, timeframe=target, asof=min(self.request.asof, self.request.end))
        closed = tuple(b for b in closed if b.timestamp_utc >= self.request.start and not
                       b.timestamp_utc < self.request.evaluation_start < b.timestamp_utc + span)
        return closed, {**audit.as_dict(), "source_coverage": self.coverage,
                        "returned_closed_buckets": len(closed), "excluded_edge_buckets": len(bars) - len(closed),
                        "dataset_sha256": canonical_dataset_hash(closed),
                        "source_dataset_sha256": self.dataset_sha256,
                        "research_admitted": False}


def normalize(row: object, request: AcquisitionRequest) -> tuple[datetime, dict, CanonicalBar | None]:
    if request.kind == "funding":
        if (not isinstance(row, dict) or set(row) != {"symbol", "fundingRate", "fundingRateTimestamp"}
                or row["symbol"] != "BTCUSDT"):
            raise PublicDataError("malformed funding row")
        ts = parse_timestamp(row["fundingRateTimestamp"])
        rate = decimal_value(row["fundingRate"], 18)
        return ts, {"timestamp_utc": ts.isoformat(), "funding_rate": format(rate.normalize(), "f")}, None
    n = 7 if request.kind == "candles" else 5
    if not isinstance(row, list) or len(row) != n:
        raise PublicDataError("malformed candle row")
    ts = parse_timestamp(row[0])
    if ts != floor_utc(ts, TIMEFRAME_MINUTES[request.timeframe]):
        raise PublicDataError("candle off UTC grid")
    prices = [decimal_value(v, 8) for v in row[1:5]]
    floats = [float(v) for v in prices]
    if any(Decimal(format(v, ".8f")) != d for v, d in zip(floats, prices)):
        raise PublicDataError("price cannot round-trip canonical float representation")
    volume = decimal_value(row[5], 6) if n == 7 else None
    turnover = decimal_value(row[6], 18) if n == 7 else None
    if volume is not None and (volume < 0 or turnover < 0):
        raise PublicDataError("negative volume/turnover")
    if volume is not None and Decimal(format(float(volume), ".6f")) != volume:
        raise PublicDataError("volume cannot round-trip canonical representation")
    try:
        bar = CanonicalBar(timestamp_utc=ts, symbol="BTCUSDT", open=floats[0], high=floats[1],
                           low=floats[2], close=floats[3],
                           real_volume=None if volume is None else float(volume))
    except ValueError as exc:
        raise PublicDataError("invalid canonical OHLC") from exc
    record = {"timestamp_utc": ts.isoformat(), "canonical_row": bar.to_row()}
    if turnover is not None:
        record["turnover_usdt"] = format(turnover.normalize(), "f")
    return ts, record, bar


def coverage(request: AcquisitionRequest, timestamps: Sequence[datetime], *,
             funding_schedule: tuple[datetime, ...] | None = None,
             funding_schedule_authority: str | None = None) -> dict:
    step = timedelta(minutes=TIMEFRAME_MINUTES[request.timeframe])
    if request.kind == "funding":
        if funding_schedule is None:
            return {"status": "NOT_ESTIMABLE_MISSING_HISTORICAL_SCHEDULE", "observed": len(timestamps),
                    "expected": None, "gaps": None, "research_admitted": False}
        if (funding_schedule_authority is None or len(funding_schedule_authority) != 64 or
                any(c not in "0123456789abcdef" for c in funding_schedule_authority)):
            raise PublicDataError("funding schedule requires an explicit historical authority hash")
        for ts in funding_schedule:
            require_utc(ts)
            if not request.start <= ts < request.end:
                raise PublicDataError("funding schedule outside request")
        if tuple(sorted(set(funding_schedule))) != funding_schedule:
            raise PublicDataError("funding schedule must be unique and ascending")
        expected = set(t for t in funding_schedule if t <= request.asof)
        if set(timestamps) - expected:
            raise PublicDataError("observed funding event conflicts with declared schedule")
        missing = sorted(expected - set(timestamps))
        return {"status": "COMPLETE" if not missing else "INCOMPLETE", "expected": len(expected),
                "observed": len(timestamps), "missing_timestamps": [t.isoformat() for t in missing],
                "schedule_authority": funding_schedule_authority, "research_admitted": False}
    expected = []
    requested = 0
    for start, end in trading_windows(request.start, request.end, CRYPTO_24_7_UTC):
        while start < end:
            requested += 1
            if start + step <= request.asof:
                expected.append(start)
            start += step
    missing = sorted(set(expected) - set(timestamps))
    gaps = []
    for ts in missing:
        if gaps and gaps[-1].end == ts:
            gaps[-1].end += step
            gaps[-1].missing_minutes += int(step.total_seconds()) // 60
            gaps[-1].gap_class = classify_gap(gaps[-1].missing_minutes)
        else:
            minutes = int(step.total_seconds()) // 60
            gaps.append(GapRecord(ts, ts + step, minutes, classify_gap(minutes)))
    return {"status": "INCOMPLETE" if missing or requested != len(expected) else "COMPLETE",
            "expected_requested": requested, "expected_closed": len(expected), "observed": len(timestamps),
            "missing_closed_bars": len(missing), "unclosed_requested": requested - len(expected),
            "gaps": [g.as_dict() for g in gaps], "session_contract": request.session_id,
            "research_admitted": False}


def acquire(client: PublicClient, request: AcquisitionRequest, registry: DatasetPartitionRegistry, *,
            page_limit: int | None = None, max_pages: int = 10000,
            funding_schedule: tuple[datetime, ...] | None = None,
            funding_schedule_authority: str | None = None) -> AcquisitionResult:
    request.assert_readable(registry)  # before cache read or HTTP
    return _acquire_authorized(client, request, page_limit=page_limit, max_pages=max_pages,
                              funding_schedule=funding_schedule, funding_schedule_authority=funding_schedule_authority)


def acquire_pipeline(client: PublicClient, request: AcquisitionRequest, contract, catalog: dict,
                     protected_registry: DatasetPartitionRegistry):
    """Proposed separate raw-capture entry point; never dataset-read admission.

    Both grants must be present. Operational CLIs remain on their existing,
    blocked path pending review; this seam is exercised with mocks only.
    """
    from ag_edgelab.data.authority.acquisition_registration import authorize_capture, bind_capture
    authorize_capture(contract, catalog, request, client, protected_registry)
    scope = contract.document["fixture"]
    result = _acquire_authorized(client, request, page_limit=scope["page_limit"],
                                 max_pages=scope["max_pages_per_stream"])
    return result, bind_capture(contract, result, client.cache.cas)


def _acquire_authorized(client: PublicClient, request: AcquisitionRequest, *,
                        page_limit: int | None = None, max_pages: int = 10000,
                        funding_schedule: tuple[datetime, ...] | None = None,
                        funding_schedule_authority: str | None = None) -> AcquisitionResult:
    """Shared producer kernel. Public entry points must authorize before calling."""
    now = client.clock()
    require_utc(now.replace(microsecond=0))
    if request.asof > now:
        raise PublicDataError("asof closure cutoff exceeds acquisition clock")
    if type(max_pages) is not int or not 1 <= max_pages <= 10000:
        raise PublicDataError("invalid page budget")
    limit = page_limit if page_limit is not None else (200 if request.kind == "funding" else 1000)
    cursor = milliseconds(request.end) - 1
    lower = milliseconds(request.start)
    rows, receipts, seen = {}, [], {}
    duplicates = 0
    unclosed = set()
    span = timedelta(minutes=TIMEFRAME_MINUTES[request.timeframe])
    for _ in range(max_pages):
        page, receipt = client.page(request.kind, start_ms=lower, end_ms=cursor,
                                    interval=INTERVALS[request.timeframe], limit=limit)
        receipts.append(receipt)
        if len(page) > limit:
            raise PublicDataError("page exceeds declared limit")
        if not page:
            break
        page_times = []
        for raw in page:
            ts, record, bar = normalize(raw, request)
            number = milliseconds(ts)
            if not lower <= number < milliseconds(request.end):
                raise PublicDataError("response row outside requested interval")
            if number > cursor and ts not in seen:
                raise PublicDataError("response row outside page envelope")
            page_times.append(number)
            if ts in seen:
                if seen[ts] != record:
                    raise PublicDataError("conflicting duplicate timestamp")
                duplicates += 1
                continue
            seen[ts] = record
            capture_cutoff = min(request.asof,
                                 datetime.fromisoformat(receipt["retrieved_at"]),
                                 datetime.fromtimestamp(receipt["server_time_ms"] / 1000, UTC))
            closed = ts <= capture_cutoff if bar is None else ts + span <= capture_cutoff
            if not closed:
                unclosed.add(ts)
                continue
            rows[ts] = (record, bar)
        oldest = min(page_times)
        if oldest <= lower:
            break
        if oldest - 1 >= cursor:
            raise PublicDataError("pagination made no progress")
        cursor = oldest - 1
    else:
        raise PublicDataError("page budget exhausted; cached pages retained for resume")
    ordered = sorted(rows)
    records = tuple(rows[t][0] for t in ordered)
    bars = validate_canonical_series(tuple(rows[t][1] for t in ordered if rows[t][1] is not None), symbol="BTCUSDT")
    report = coverage(request, ordered, funding_schedule=funding_schedule,
                      funding_schedule_authority=funding_schedule_authority)
    contract = {**request.identity_contract(), "records": records}
    if funding_schedule is not None:
        contract.update(funding_schedule=funding_schedule, funding_schedule_authority=funding_schedule_authority)
    members = tuple(RawMember(sha256_json(r["request"]) + ".json", r["body_sha256"], r["raw_object"]["byte_size"])
                    for r in receipts)
    # Deterministic derived bytes and retrieval receipts have separate identities.
    dataset_sha = client.cache.cas.put_text(canonical_json(contract))
    raw_tree = merkle_root(members)
    provenance = {"schema": "BYBIT_ACQUISITION_PROVENANCE_V1", "dataset_sha256": dataset_sha,
                  "raw_tree_sha256": raw_tree, "receipts": receipts, "coverage": report,
                  "asof": request.asof, "duplicate_rows": duplicates,
                  "unclosed_timestamps": tuple(sorted(unclosed)), "research_admitted": False}
    if request.purpose == "PIPELINE_VALIDATION":
        provenance.update(acquisition_contract_sha256=request.acquisition_contract_sha256,
                          exposure=request.exposure, purpose=request.purpose)
    provenance_sha = client.cache.cas.put_text(canonical_json(provenance))
    result = AcquisitionResult(request, records, bars, report, tuple(receipts), duplicates,
                               tuple(sorted(unclosed)), dataset_sha, raw_tree, provenance_sha)
    if request.kind != "funding":
        client.cache.cas.put_text(dumps_canonical(bars))
    return result
