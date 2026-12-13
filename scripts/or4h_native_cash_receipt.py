"""New native XLSX cash extractor; no historical adapter, R or equity inference."""
from __future__ import annotations

import argparse
from datetime import datetime
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
HEADERS = ["Time", "Deal", "Symbol", "Type", "Direction", "Volume", "Price",
           "Order", "Commission", "Swap", "Profit", "Balance", "Comment"]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def decimal(value: str) -> Decimal:
    # Native export may group monetary values with spaces.
    result = Decimal(value.replace(" ", "").replace("\u00a0", ""))
    if not result.is_finite():
        raise ValueError("nonfinite native number")
    return result


def native_rows(path: Path) -> list[list[str]]:
    with zipfile.ZipFile(path) as archive:
        strings = []
        if "xl/sharedStrings.xml" in archive.namelist():
            strings = ["".join(x.itertext()) for x in
                       ET.fromstring(archive.read("xl/sharedStrings.xml"))]
        sheets = [n for n in archive.namelist()
                  if n.startswith("xl/worksheets/sheet") and n.endswith(".xml")]
        if len(sheets) != 1:
            raise ValueError("expected one native report worksheet")
        rows = []
        for row in ET.fromstring(archive.read(sheets[0])).findall(".//s:row", NS):
            values = {}
            for cell in row:
                address = cell.get("r", "")
                letters = "".join(c for c in address if c.isalpha())
                column = 0
                for letter in letters:
                    column = column * 26 + ord(letter.upper()) - 64
                if column < 1:
                    raise ValueError("missing cell address")
                value = cell.find("s:v", NS)
                raw = value.text if value is not None and value.text else ""
                if cell.get("t") == "s":
                    raw = strings[int(raw)]
                elif cell.get("t") == "inlineStr":
                    raw = "".join(cell.itertext())
                values[column] = raw
            rows.append([values.get(i, "") for i in range(1, max(values, default=0)+1)])
        return rows


def reconcile(rows: list[list[str]]) -> dict:
    starts = [i for i, row in enumerate(rows) if row[:13] == HEADERS]
    if len(starts) != 1:
        raise ValueError("expected exactly one Deals header")
    records = []
    for row in rows[starts[0]+1:]:
        if row and row[0][:4].isdigit() and '.' in row[0] and (len(row) < 13 or not row[1].isdigit()):
            raise ValueError("malformed timestamped native deal")
        if len(row) >= 13 and row[1].isdigit():
            records.append(dict(zip(HEADERS, row[:13])))
    if not records or len({r['Deal'] for r in records}) != len(records):
        raise ValueError("empty or duplicate native deals")
    cash = Decimal(0)
    pending = None
    trades = []
    previous_time = None
    for index, r in enumerate(records):
        stamp = datetime.strptime(r['Time'], '%Y.%m.%d %H:%M:%S')
        if previous_time is not None and stamp < previous_time:
            raise ValueError("native deals are not chronological")
        previous_time = stamp
        components = [decimal(r[k]) for k in ("Profit", "Commission", "Swap")]
        cash += sum(components)
        if cash != decimal(r["Balance"]):
            raise ValueError("native balance does not reconcile")
        if r["Type"] == "balance":
            if index != 0 or r["Direction"] or pending is not None:
                raise ValueError("unexpected cash movement")
            continue
        if index == 0 or r['Symbol'] != 'BTCUSD':
            raise ValueError("missing opening deposit or unexpected symbol")
        if decimal(r['Volume']) <= 0 or decimal(r['Price']) <= 0:
            raise ValueError("invalid native volume or price")
        if r['Direction'] == 'in':
            if pending is not None or r['Type'] not in ('buy', 'sell'):
                raise ValueError("overlapping or unsupported entry")
            pending = r
        elif r['Direction'] == 'out':
            if pending is None or r['Type'] == pending['Type']:
                raise ValueError("unpaired or same-side exit")
            if decimal(r['Volume']) != decimal(pending['Volume']):
                raise ValueError("partial exit is unsupported")
            if r['Time'] < pending['Time']:
                raise ValueError("exit precedes entry")
            totals = {k: str(decimal(pending[k])+decimal(r[k]))
                      for k in ('Profit', 'Commission', 'Swap')}
            trades.append({"entry_deal": pending['Deal'], "exit_deal": r['Deal'],
                           "cash": totals,
                           "exit_class": "TESTER_END_OF_TEST_LIQUIDATION"
                           if r['Comment'] == 'end of test' else "NATIVE_EXIT",
                           "native_exit_comment": r['Comment']})
            pending = None
        else:
            raise ValueError("unsupported deal direction")
    if pending is not None:
        raise ValueError("unclosed native position")
    return {"schema": "OR4H_NATIVE_CASH_EXTRACTION_V1", "deals": records,
            "paired_trades": trades, "trade_count": len(trades),
            "net_cash": str(sum(sum(decimal(t['cash'][k]) for k in
                                     ('Profit','Commission','Swap')) for t in trades)),
            "equity_series": None, "planned_risk_r": None,
            "scope": "NATIVE_CASH_ONLY_NOT_HISTORICAL_ADAPTER_OR_EDGE_VERDICT"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--native-xlsx', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    result = reconcile(native_rows(args.native_xlsx))
    output_hash = sha(json.dumps(result, sort_keys=True, separators=(',', ':')).encode())
    receipt = {"producer_sha256": sha(Path(__file__).read_bytes()),
               "native_input_sha256": sha(args.native_xlsx.read_bytes()),
               "extraction_object_sha256": output_hash,
               "clock_convention": "NATIVE_BROKER_LABELS_NO_UTC_INFERENCE",
               "extraction": result}
    with args.output.open('x', encoding='utf-8') as f:
        json.dump(receipt, f, indent=2)


if __name__ == '__main__':
    main()
