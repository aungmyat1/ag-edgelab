"""Validate a permitted downloaded smoke result against its cloud log checksum."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re


def verify(path, expected_sha256, expected_bytes):
    downloaded = Path(path).read_bytes()
    text = downloaded.decode("utf-8")
    matches = re.findall(
        r"SMOKE_EXPORT_V1 bytes=(\d+) sha256=([0-9a-f]{64}) data=([A-Za-z0-9+/=]+)",
        text)
    if len(matches) != 1:
        raise ValueError("Expected exactly one complete SMOKE_EXPORT_V1 record in downloaded logs")
    declared_bytes, declared_sha256, encoded = matches[0]
    raw = base64.b64decode(encoded, validate=True)
    digest = hashlib.sha256(raw).hexdigest()
    if (digest != expected_sha256.lower() or len(raw) != expected_bytes
            or int(declared_bytes) != expected_bytes or declared_sha256 != digest):
        raise ValueError("Downloaded artifact byte count or SHA-256 differs from its log manifest")
    data = json.loads(raw)
    if data.get("schema") != "QC_BYBIT_ENGINEERING_SMOKE_V1":
        raise ValueError("Unsupported export schema")
    if data.get("probe_id") != "QC_BYBIT_STUB_V1":
        raise ValueError("Wrong probe identity")
    if data.get("edge_status") != "UNVERIFIED":
        raise ValueError("Engineering probe cannot assert a verified edge")
    events = data.get("events")
    if not isinstance(events, list) or len(events) > 128:
        raise ValueError("Invalid or oversized event population")
    if [e.get("sequence_no") for e in events] != list(range(1, len(events) + 1)):
        raise ValueError("Missing, duplicated or reordered event sequence")
    verified = any(e.get("kind") == "UPDATE_STATE_VERIFIED" for e in events)
    if bool(data.get("mechanics_pass")) and (
            not verified or not data.get("entry_filled")
            or not data.get("protective_orders_submitted")
            or not data.get("update_verified") or data.get("oco_collision")):
        raise ValueError("Mechanics claim is inconsistent with evidence")
    return dict(download_integrity="PASS", sha256=digest, byte_count=len(raw),
                downloaded_log_byte_count=len(downloaded),
                mechanics_pass=data.get("mechanics_pass", False),
                event_count=len(events), edge_status="UNVERIFIED",
                economic_admission="NOT_GRANTED", platform_authenticity="NOT_PROVEN_BY_HASH")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("downloaded_logs", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--bytes", type=int, required=True, dest="byte_count")
    args = parser.parse_args()
    try:
        result = verify(args.downloaded_logs, args.sha256, args.byte_count)
    except (ValueError, OSError, TypeError, AttributeError) as exc:
        parser.exit(1, f"EXPORT_INVALID: {exc}\n")
    print(json.dumps(result, indent=2))
