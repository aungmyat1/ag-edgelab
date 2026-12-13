"""Read-only identity/config preflight; never launches MT5 or converts trades."""
from __future__ import annotations

import argparse
import configparser
import hashlib
import json
from pathlib import Path

PINS = {
    "source": "c5cf9f5424cb6208816295d7053295162fe3f98c45e28d702590de3e062b7549",
    "binary": "5b393b60e176ef3a421e25502179f8d1acd2854609f932228e6589661f1d3141",
    "preset": "ab166e72f84509f52b7ad83ce11e80a1507555b67299ce4c3911351bf1824d5d",
}
EXPECTED = {
    "Expert": "EdgeLab_Parallel\\or4h\\OR4H_Fakeout_Research_v100.ex5",
    "ExpertParameters": "or4h_FIXED0700_COMPARISON_R1.set",
    "Symbol": "BTCUSD", "Period": "M5", "Model": "4",
    "FromDate": "2026.08.01", "ToDate": "2026.10.01",
    "Deposit": "10000", "Currency": "USD", "Leverage": "100",
    "ExecutionMode": "0", "Optimization": "0", "ForwardMode": "0",
    "UseLocal": "1", "UseRemote": "0", "UseCloud": "0", "Visual": "0",
}


def fingerprint(path: Path) -> dict:
    data = path.read_bytes()
    return {"path": str(path.resolve()), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def check_config(data: bytes) -> None:
    """Require the frozen config values; reject ambiguity rather than default."""
    text = data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff")
                       else "utf-8-sig")
    config = configparser.ConfigParser(interpolation=None, strict=True)
    config.optionxform = str
    config.read_string(text)
    if config.defaults():
        raise ValueError("DEFAULT inheritance is forbidden")
    if "Tester" not in config:
        raise ValueError("missing Tester section")
    for key, expected in EXPECTED.items():
        if config["Tester"].get(key) != expected:
            raise ValueError(f"Tester.{key} must be {expected!r}")
    if config["Tester"].get("ReplaceReport") != "0":
        raise ValueError("ReplaceReport must be 0")
    for section, values in {
        "Common": {"Login": "1144985", "Server": "VTMarkets-Demo"},
        "Experts": {"AllowLiveTrading": "0", "AllowDllImport": "0"},
    }.items():
        if section not in config:
            raise ValueError(f"missing {section} section")
        for key, expected in values.items():
            if config[section].get(key) != expected:
                raise ValueError(f"{section}.{key} mismatch")


def receipt(source: Path, binary: Path, preset: Path, prereg: Path,
            config: Path | None = None) -> dict:
    artifacts = {k: fingerprint(p) for k, p in
                 {"source": source, "binary": binary, "preset": preset,
                  "preregistration": prereg}.items()}
    for key, expected in PINS.items():
        if artifacts[key]["sha256"] != expected:
            raise ValueError(f"{key} identity mismatch")
    if config is not None:
        check_config(config.read_bytes())
        artifacts["config"] = fingerprint(config)
    return {
        "schema": "OR4H_IDENTITY_PREFLIGHT_RECEIPT_V1",
        "producer": fingerprint(Path(__file__)),
        "artifacts": artifacts,
        "identity_check": "PASS",
        "config_check": "PASS" if config is not None else "NOT_STAGED",
        "launchable": False,
        "remaining_gates": ["equity export precision/feasibility",
                            "tester-context margin capture",
                            "native evidence extraction receipt"],
        "scope": "IDENTITY_AND_REQUESTED_CONFIG_ONLY_NOT_RUNTIME_OR_EDGE_VERIFICATION",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "binary", "preset", "prereg"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = receipt(args.source, args.binary, args.preset, args.prereg, args.config)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
