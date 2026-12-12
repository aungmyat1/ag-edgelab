import json
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from ag_edgelab.contracts.dataset import (
    DatasetArtifact,
    DatasetManifest,
    DatasetRange,
    DatasetRole,
)
from ag_edgelab.contracts.instrument import InstrumentAuthority, InstrumentType
from ag_edgelab.contracts.or4h import (
    MarketGateStatus,
    OR4HArtifactKind,
    OR4HArtifactReference,
    OR4HAssetClass,
    OR4HMarketBinding,
    OR4HRuleIdentityV100,
    OR4HValidationContract,
    load_or4h_validation_contract,
)
from ag_edgelab.data.fingerprint import sha256_file


def pin(root, name, kind):
    path = root / f"{name}.txt"
    path.write_text(name, encoding="utf-8")
    return OR4HArtifactReference(
        artifact_id=name.upper(),
        kind=kind,
        location=path.name,
        sha256=sha256_file(path),
    )


def dataset(dataset_id, symbol, asset_class, role, start, end):
    return DatasetManifest(
        dataset_id=dataset_id,
        instrument=symbol,
        asset_class=asset_class.value,
        provider="TEST_FIXTURE",
        broker="TEST_BROKER",
        source_timezone="UTC",
        normalized_timezone="UTC",
        timeframes=("M5",),
        date_range=DatasetRange(
            start=datetime.fromisoformat(start).replace(tzinfo=timezone.utc),
            end=datetime.fromisoformat(end).replace(tzinfo=timezone.utc),
        ),
        role=role,
        artifacts=(
            DatasetArtifact(
                timeframe="M5",
                path=f"not-opened-{dataset_id}.parquet",
                sha256="a" * 64,
                rows=100,
            ),
        ),
    )


def market_binding(root, asset_class, market_id, symbol):
    is_fx = asset_class == OR4HAssetClass.FX
    instrument = InstrumentAuthority(
        venue="TEST_FX" if is_fx else "TEST_CRYPTO",
        symbol=symbol,
        instrument_type=InstrumentType.CFD if is_fx else InstrumentType.LINEAR_PERPETUAL,
        quote_currency="USD" if is_fx else "USDT",
        base_currency="EUR" if is_fx else "BTC",
        price_precision=5 if is_fx else 1,
        tick_size=0.00001 if is_fx else 0.1,
        source="TEST_FIXTURE",
        source_timeframe="M5",
    )
    prefix = market_id.lower()
    return OR4HMarketBinding(
        market_id=market_id,
        asset_class=asset_class,
        instrument=instrument,
        broker_server=f"{market_id}_SERVER",
        broker_server_timezone="UTC",
        development_datasets=(
            dataset(
                f"{prefix}_dev",
                symbol,
                asset_class,
                DatasetRole.DEVELOPMENT,
                "2024-01-01T00:00:00",
                "2024-07-01T00:00:00",
            ),
        ),
        verification_datasets=(
            dataset(
                f"{prefix}_oos",
                symbol,
                asset_class,
                DatasetRole.OOS,
                "2024-07-01T00:00:00",
                "2025-01-01T00:00:00",
            ),
        ),
        tester_preset=pin(root, f"{prefix}_preset", OR4HArtifactKind.TESTER_PRESET),
        broker_clock_authority=pin(
            root, f"{prefix}_clock", OR4HArtifactKind.BROKER_CLOCK_AUTHORITY
        ),
        data_authority=pin(root, f"{prefix}_data", OR4HArtifactKind.DATA_AUTHORITY),
        friction_authority=pin(
            root, f"{prefix}_friction", OR4HArtifactKind.FRICTION_AUTHORITY
        ),
        exposure_authority=pin(
            root, f"{prefix}_exposure", OR4HArtifactKind.EXPOSURE_AUTHORITY
        ),
        acceptance_policy=pin(
            root, f"{prefix}_acceptance", OR4HArtifactKind.ACCEPTANCE_POLICY
        ),
    )


def valid_contract(root):
    return OR4HValidationContract(
        strategy_source=pin(root, "source", OR4HArtifactKind.STRATEGY_SOURCE),
        compiled_expert=pin(root, "expert", OR4HArtifactKind.COMPILED_EXPERT),
        build_receipt=pin(root, "build", OR4HArtifactKind.BUILD_RECEIPT),
        market_bindings=(
            market_binding(root, OR4HAssetClass.FX, "FX_EURUSD", "EURUSD"),
            market_binding(
                root, OR4HAssetClass.CRYPTO, "CRYPTO_BTCUSDT", "BTCUSDT"
            ),
        ),
    )


def test_contract_hash_is_stable_and_v100_rules_are_frozen(tmp_path):
    contract = valid_contract(tmp_path)

    assert contract.sha256 == valid_contract(tmp_path).sha256
    assert contract.rules.session_anchor == "07:00_FIXED_BROKER_SERVER"
    assert contract.rules.equity_risk_percent == 0.5
    with pytest.raises(ValidationError):
        contract.rules.equity_risk_percent = 0.25
    with pytest.raises(ValidationError):
        OR4HRuleIdentityV100(equity_risk_percent=0.25)


def test_contract_requires_both_fx_and_crypto_bindings(tmp_path):
    contract = valid_contract(tmp_path)
    payload = contract.model_dump(mode="python")
    second_fx = market_binding(
        tmp_path, OR4HAssetClass.FX, "FX_USDJPY", "USDJPY"
    )
    payload["market_bindings"] = (
        payload["market_bindings"][0],
        second_fx.model_dump(mode="python"),
    )

    with pytest.raises(ValidationError, match="at least one FX and one CRYPTO"):
        OR4HValidationContract.model_validate(payload)


def test_contract_rejects_duplicate_market_binding_ids(tmp_path):
    contract = valid_contract(tmp_path)
    payload = contract.model_dump(mode="python")
    payload["market_bindings"][1]["market_id"] = "FX_EURUSD"

    with pytest.raises(ValidationError, match="market binding ids must be unique"):
        OR4HValidationContract.model_validate(payload)


def test_contract_rejects_reused_dataset_ids_across_markets(tmp_path):
    contract = valid_contract(tmp_path)
    payload = contract.model_dump(mode="python")
    payload["market_bindings"][1]["development_datasets"][0]["dataset_id"] = (
        payload["market_bindings"][0]["development_datasets"][0]["dataset_id"]
    )

    with pytest.raises(ValidationError, match="dataset ids must be unique"):
        OR4HValidationContract.model_validate(payload)


def test_binding_rejects_missing_authority_and_non_m5_data(tmp_path):
    contract = valid_contract(tmp_path)
    payload = contract.model_dump(mode="python")
    del payload["market_bindings"][0]["broker_clock_authority"]

    with pytest.raises(ValidationError, match="broker_clock_authority"):
        OR4HValidationContract.model_validate(payload)

    payload = contract.model_dump(mode="python")
    m1_dataset = payload["market_bindings"][0]["development_datasets"][0]
    m1_dataset["timeframes"] = ("M1",)
    m1_dataset["artifacts"][0]["timeframe"] = "M1"
    with pytest.raises(ValidationError, match="exactly the M5"):
        OR4HValidationContract.model_validate(payload)


def test_binding_rejects_overlapping_or_wrong_role_windows(tmp_path):
    contract = valid_contract(tmp_path)
    payload = contract.model_dump(mode="python")
    payload["market_bindings"][0]["verification_datasets"][0]["date_range"] = (
        payload["market_bindings"][0]["development_datasets"][0]["date_range"]
    )

    with pytest.raises(ValidationError, match="must not overlap"):
        OR4HValidationContract.model_validate(payload)

    payload = contract.model_dump(mode="python")
    payload["market_bindings"][0]["verification_datasets"][0]["role"] = (
        DatasetRole.DEVELOPMENT
    )
    with pytest.raises(ValidationError, match="OOS datasets must be unsealed"):
        OR4HValidationContract.model_validate(payload)


def test_market_acceptance_requires_each_declared_binding_to_pass(tmp_path):
    contract = valid_contract(tmp_path)
    assert contract.all_market_gates_pass(
        {
            "FX_EURUSD": MarketGateStatus.PASS,
            "CRYPTO_BTCUSDT": MarketGateStatus.PASS,
        }
    )
    assert not contract.all_market_gates_pass(
        {
            "FX_EURUSD": MarketGateStatus.PASS,
            "CRYPTO_BTCUSDT": MarketGateStatus.FAIL,
        }
    )
    assert not contract.all_market_gates_pass(
        {
            "FX_EURUSD": MarketGateStatus.PASS,
            "CRYPTO_BTCUSDT": MarketGateStatus.INCOMPLETE,
        }
    )
    with pytest.raises(ValueError, match="exactly one gate result"):
        contract.all_market_gates_pass({"FX_EURUSD": MarketGateStatus.PASS})


def test_loader_verifies_document_and_authority_pins_without_opening_dataset_bytes(
    tmp_path,
):
    contract = valid_contract(tmp_path)
    contract_path = tmp_path / "or4h.json"
    document = contract.model_dump(mode="json")
    document["contract_sha256"] = contract.sha256
    contract_path.write_text(json.dumps(document), encoding="utf-8")

    loaded = load_or4h_validation_contract(contract_path)
    assert loaded.sha256 == contract.sha256

    source_path = tmp_path / "source.txt"
    source_path.write_text("tampered", encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        load_or4h_validation_contract(contract_path)
    source_path.unlink()
    with pytest.raises(FileNotFoundError, match="is not a file"):
        load_or4h_validation_contract(contract_path)


def test_loader_rejects_contract_hash_mismatch(tmp_path):
    contract = valid_contract(tmp_path)
    contract_path = tmp_path / "or4h.json"
    document = contract.model_dump(mode="json")
    document["contract_sha256"] = "0" * 64
    contract_path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(ValueError, match="contract SHA-256 mismatch"):
        load_or4h_validation_contract(contract_path)


def test_loader_rejects_relative_artifact_paths_outside_contract_root(tmp_path):
    root = tmp_path / "contract"
    root.mkdir()
    contract = valid_contract(root)
    outside = tmp_path / "outside.txt"
    outside.write_text("outside", encoding="utf-8")
    document = contract.model_dump(mode="json")
    document["strategy_source"]["location"] = "../outside.txt"
    document["strategy_source"]["sha256"] = sha256_file(outside)
    contract = OR4HValidationContract.model_validate(document)
    contract_path = root / "or4h.json"
    document = contract.model_dump(mode="json")
    document["contract_sha256"] = contract.sha256
    contract_path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(ValueError, match="escapes contract root"):
        load_or4h_validation_contract(contract_path)


def test_artifact_reference_rejects_bad_hash_and_remote_location():
    with pytest.raises(ValidationError, match="sha256"):
        OR4HArtifactReference(
            artifact_id="BAD",
            kind=OR4HArtifactKind.DATA_AUTHORITY,
            location="authority.json",
            sha256="not-a-hash",
        )
    with pytest.raises(ValidationError, match="local filesystem"):
        OR4HArtifactReference(
            artifact_id="REMOTE",
            kind=OR4HArtifactKind.DATA_AUTHORITY,
            location="https://example.invalid/authority.json",
            sha256="a" * 64,
        )
