from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from enum import StrEnum
from pathlib import Path
from typing import Literal, Mapping

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ag_edgelab.contracts.dataset import DatasetManifest, DatasetRole
from ag_edgelab.contracts.instrument import InstrumentAuthority
from ag_edgelab.data.fingerprint import sha256_file, sha256_json

HEX64 = r"^[0-9a-f]{64}$"
MARKET_ID = r"^[A-Z0-9][A-Z0-9_-]*$"


class OR4HAssetClass(StrEnum):
    FX = "FX"
    CRYPTO = "CRYPTO"


class OR4HArtifactKind(StrEnum):
    STRATEGY_SOURCE = "STRATEGY_SOURCE"
    COMPILED_EXPERT = "COMPILED_EXPERT"
    BUILD_RECEIPT = "BUILD_RECEIPT"
    TESTER_PRESET = "TESTER_PRESET"
    BROKER_CLOCK_AUTHORITY = "BROKER_CLOCK_AUTHORITY"
    DATA_AUTHORITY = "DATA_AUTHORITY"
    FRICTION_AUTHORITY = "FRICTION_AUTHORITY"
    EXPOSURE_AUTHORITY = "EXPOSURE_AUTHORITY"
    ACCEPTANCE_POLICY = "ACCEPTANCE_POLICY"


class MarketGateStatus(StrEnum):
    PASS = "PASS"
    FAIL = "FAIL"
    INCOMPLETE = "INCOMPLETE"


class OR4HArtifactReference(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    artifact_id: str = Field(min_length=1)
    kind: OR4HArtifactKind
    location: str = Field(min_length=1)
    sha256: str = Field(pattern=HEX64)

    @field_validator("location")
    @classmethod
    def local_file_only(cls, value: str) -> str:
        if "://" in value:
            raise ValueError("artifact location must be a local filesystem path")
        return value


class OR4HRuleIdentityV100(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    version: Literal["1.00"] = "1.00"
    timeframe: Literal["M5"] = "M5"
    session_anchor: Literal["07:00_FIXED_BROKER_SERVER"] = "07:00_FIXED_BROKER_SERVER"
    session_schedule: Literal["ALL_SEVEN_BROKER_SERVER_DAYS"] = (
        "ALL_SEVEN_BROKER_SERVER_DAYS"
    )
    opening_range_bars: Literal[48] = 48
    opening_range_minutes: Literal[240] = 240
    breakout_rule: Literal["CLOSED_BAR_CLOSE_STRICTLY_OUTSIDE_RANGE"] = (
        "CLOSED_BAR_CLOSE_STRICTLY_OUTSIDE_RANGE"
    )
    reentry_rule: Literal["CLOSED_BAR_CLOSE_STRICTLY_INSIDE_RANGE"] = (
        "CLOSED_BAR_CLOSE_STRICTLY_INSIDE_RANGE"
    )
    opposite_breakout_rule: Literal["REPLACES_PENDING_SETUP"] = "REPLACES_PENDING_SETUP"
    entry_rule: Literal["MARKET_ORDER_ON_FIRST_TICK_AFTER_REENTRY_BAR"] = (
        "MARKET_ORDER_ON_FIRST_TICK_AFTER_REENTRY_BAR"
    )
    equity_risk_percent: Literal[0.5] = 0.5
    fixed_lot: Literal[0.0] = 0.0
    reward_ratio: Literal[2.0] = 2.0
    stop_buffer_points: Literal[10.0] = 10.0
    max_spread_to_stop_percent: Literal[12.0] = 12.0
    cap_oversized_stop: Literal[True] = True
    atr_period: Literal[14] = 14
    max_breakout_atr: Literal[2.5] = 2.5
    swing_lookback: Literal[6] = 6
    stop_tightening_rule: Literal["TIGHTEN_ONLY_TO_VALID_SIX_BAR_SWING"] = (
        "TIGHTEN_ONLY_TO_VALID_SIX_BAR_SWING"
    )
    allow_multiple_trades: Literal[True] = True
    entry_deadline_minutes: Literal[1440] = 1440
    position_management: Literal["SL_TP_ONLY"] = "SL_TP_ONLY"
    tester_context: Literal["TESTER_ONLY_NO_OPTIMIZATION_NO_FORWARD"] = (
        "TESTER_ONLY_NO_OPTIMIZATION_NO_FORWARD"
    )
    account_mode: Literal["RETAIL_HEDGING"] = "RETAIL_HEDGING"
    magic_number: Literal[20261292] = 20261292
    max_deviation_points: Literal[20] = 20


class OR4HMarketBinding(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    market_id: str = Field(pattern=MARKET_ID)
    asset_class: OR4HAssetClass
    instrument: InstrumentAuthority
    broker_server: str = Field(min_length=1)
    broker_server_timezone: str = Field(min_length=1)
    development_datasets: tuple[DatasetManifest, ...] = Field(min_length=1)
    verification_datasets: tuple[DatasetManifest, ...] = Field(min_length=1)
    tester_preset: OR4HArtifactReference
    broker_clock_authority: OR4HArtifactReference
    data_authority: OR4HArtifactReference
    friction_authority: OR4HArtifactReference
    exposure_authority: OR4HArtifactReference
    acceptance_policy: OR4HArtifactReference

    @model_validator(mode="after")
    def validate_binding(self) -> "OR4HMarketBinding":
        if self.instrument.source_timeframe != "M5":
            raise ValueError("OR4H market instrument must be bound to M5 source bars")

        identities: set[str] = set()
        development_ranges: list[tuple[datetime, datetime]] = []
        verification_ranges: list[tuple[datetime, datetime]] = []

        for collection, role, ranges in (
            (self.development_datasets, DatasetRole.DEVELOPMENT, development_ranges),
            (self.verification_datasets, DatasetRole.OOS, verification_ranges),
        ):
            for dataset in collection:
                if dataset.instrument != self.instrument.symbol:
                    raise ValueError("dataset instrument does not match market binding")
                if dataset.asset_class != self.asset_class.value:
                    raise ValueError("dataset asset class does not match market binding")
                if dataset.timeframes != ("M5",):
                    raise ValueError("OR4H datasets must declare exactly the M5 timeframe")
                if dataset.normalized_timezone != "UTC":
                    raise ValueError("OR4H dataset timestamps must be normalized to UTC")
                if (
                    dataset.date_range.start.tzinfo is None
                    or dataset.date_range.end.tzinfo is None
                ):
                    raise ValueError("dataset date ranges must be timezone-aware")
                if (
                    dataset.date_range.start.utcoffset() != timezone.utc.utcoffset(None)
                    or dataset.date_range.end.utcoffset() != timezone.utc.utcoffset(None)
                ):
                    raise ValueError("dataset date ranges must be expressed in UTC")
                if dataset.date_range.start >= dataset.date_range.end:
                    raise ValueError("dataset ranges must be non-empty half-open intervals")
                if dataset.dataset_id in identities:
                    raise ValueError("duplicate dataset id in market binding")
                identities.add(dataset.dataset_id)
                if dataset.role != role or dataset.sealed:
                    raise ValueError(
                        f"{role.value} datasets must be unsealed and have that exact role"
                    )
                ranges.append((dataset.date_range.start, dataset.date_range.end))

        all_ranges = development_ranges + verification_ranges
        for index, (start, end) in enumerate(all_ranges):
            for other_start, other_end in all_ranges[index + 1 :]:
                if start < other_end and other_start < end:
                    raise ValueError("dataset windows must not overlap within a market binding")
        if max(end for _, end in development_ranges) > min(
            start for start, _ in verification_ranges
        ):
            raise ValueError("all DEVELOPMENT windows must precede OOS windows")

        expected_kinds = (
            (self.tester_preset, OR4HArtifactKind.TESTER_PRESET),
            (self.broker_clock_authority, OR4HArtifactKind.BROKER_CLOCK_AUTHORITY),
            (self.data_authority, OR4HArtifactKind.DATA_AUTHORITY),
            (self.friction_authority, OR4HArtifactKind.FRICTION_AUTHORITY),
            (self.exposure_authority, OR4HArtifactKind.EXPOSURE_AUTHORITY),
            (self.acceptance_policy, OR4HArtifactKind.ACCEPTANCE_POLICY),
        )
        if any(reference.kind != kind for reference, kind in expected_kinds):
            raise ValueError("market artifact reference kind does not match its authority field")
        return self

    def artifact_references(self) -> tuple[OR4HArtifactReference, ...]:
        return (
            self.tester_preset,
            self.broker_clock_authority,
            self.data_authority,
            self.friction_authority,
            self.exposure_authority,
            self.acceptance_policy,
        )


class OR4HValidationContract(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: Literal["OR4H_VALIDATION_CONTRACT_V1"] = "OR4H_VALIDATION_CONTRACT_V1"
    candidate_id: Literal["OR4H_FAKEOUT_V1_00"] = "OR4H_FAKEOUT_V1_00"
    strategy_source: OR4HArtifactReference
    compiled_expert: OR4HArtifactReference
    build_receipt: OR4HArtifactReference
    rules: OR4HRuleIdentityV100 = Field(default_factory=OR4HRuleIdentityV100)
    market_bindings: tuple[OR4HMarketBinding, ...] = Field(min_length=2)
    aggregation_policy: Literal["ALL_MARKET_BINDINGS_PASS_INDEPENDENTLY"] = (
        "ALL_MARKET_BINDINGS_PASS_INDEPENDENTLY"
    )

    @model_validator(mode="after")
    def validate_campaign(self) -> "OR4HValidationContract":
        if self.strategy_source.kind != OR4HArtifactKind.STRATEGY_SOURCE:
            raise ValueError("strategy_source must pin a STRATEGY_SOURCE artifact")
        if self.compiled_expert.kind != OR4HArtifactKind.COMPILED_EXPERT:
            raise ValueError("compiled_expert must pin a COMPILED_EXPERT artifact")
        if self.build_receipt.kind != OR4HArtifactKind.BUILD_RECEIPT:
            raise ValueError("build_receipt must pin a BUILD_RECEIPT artifact")

        market_ids = [binding.market_id for binding in self.market_bindings]
        if len(market_ids) != len(set(market_ids)):
            raise ValueError("market binding ids must be unique")
        dataset_ids = [
            dataset.dataset_id
            for binding in self.market_bindings
            for dataset in binding.development_datasets + binding.verification_datasets
        ]
        if len(dataset_ids) != len(set(dataset_ids)):
            raise ValueError("dataset ids must be unique across market bindings")
        instrument_ids = [
            (
                binding.asset_class,
                binding.instrument.venue.casefold(),
                binding.instrument.instrument_type,
                binding.instrument.symbol.casefold(),
                binding.broker_server.casefold(),
            )
            for binding in self.market_bindings
        ]
        if len(instrument_ids) != len(set(instrument_ids)):
            raise ValueError("duplicate instrument and broker-server market binding")
        if {binding.asset_class for binding in self.market_bindings} != {
            OR4HAssetClass.FX,
            OR4HAssetClass.CRYPTO,
        }:
            raise ValueError("campaign requires at least one FX and one CRYPTO binding")
        return self

    @property
    def sha256(self) -> str:
        return sha256_json(self.model_dump(mode="python"))

    def artifact_references(self) -> tuple[OR4HArtifactReference, ...]:
        market_references = tuple(
            reference
            for binding in self.market_bindings
            for reference in binding.artifact_references()
        )
        return (self.strategy_source, self.compiled_expert, self.build_receipt) + market_references

    def all_market_gates_pass(
        self, results: Mapping[str, MarketGateStatus]
    ) -> bool:
        required_markets = {binding.market_id for binding in self.market_bindings}
        if set(results) != required_markets:
            raise ValueError("provide exactly one gate result for every declared market binding")
        return all(results[market_id] == MarketGateStatus.PASS for market_id in required_markets)


def verify_or4h_artifact_references(
    contract: OR4HValidationContract, root: str | Path
) -> None:
    root_path = Path(root).resolve()
    for reference in contract.artifact_references():
        location = Path(reference.location)
        if location.is_absolute():
            resolved = location.resolve()
        else:
            resolved = (root_path / location).resolve()
            try:
                resolved.relative_to(root_path)
            except ValueError as exc:
                raise ValueError(
                    f"relative artifact path escapes contract root: {reference.location}"
                ) from exc
        if not resolved.is_file():
            raise FileNotFoundError(
                f"pinned {reference.kind.value} artifact is not a file: {resolved}"
            )
        actual = sha256_file(resolved)
        if actual != reference.sha256:
            raise ValueError(
                f"SHA-256 mismatch for {reference.kind.value} artifact "
                f"{reference.artifact_id}: expected {reference.sha256}, got {actual}"
            )


def load_or4h_validation_contract(path: str | Path) -> OR4HValidationContract:
    contract_path = Path(path).resolve()
    document = json.loads(contract_path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError("OR4H contract document must be a JSON object")
    declared_hash = document.pop("contract_sha256", None)
    if not isinstance(declared_hash, str) or re.fullmatch(HEX64, declared_hash) is None:
        raise ValueError("OR4H contract document must declare a canonical contract_sha256")
    contract = OR4HValidationContract.model_validate(document)
    if declared_hash != contract.sha256:
        raise ValueError(
            f"OR4H contract SHA-256 mismatch: expected {declared_hash}, "
            f"computed {contract.sha256}"
        )
    verify_or4h_artifact_references(contract, contract_path.parent)
    return contract
