"""Parse closed deal profits from an MT5 Strategy Tester .htm report.

Reads a UTF-16LE/UTF-8 tester report, extracts closed-deal profits from the
deals table, normalizes them into R multiples using a risk-money baseline,
and writes sb_fvg_stage_outcomes.csv in the stage,n_trades,win_rate,exp_r
schema expected by ingest_funnel_jsonl.py.
"""
from __future__ import annotations

import argparse
import csv
from html.parser import HTMLParser
from pathlib import Path
import re


class _TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[str]] = []
        self._cur_row: list[str] | None = None
        self._cur_cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self._cur_row = []
        elif tag in ("td", "th") and self._cur_row is not None:
            self._cur_cell = []

    def handle_data(self, data: str) -> None:
        if self._cur_cell is not None:
            self._cur_cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._cur_cell is not None and self._cur_row is not None:
            txt = re.sub(r"\s+", " ", "".join(self._cur_cell)).strip()
            self._cur_row.append(txt)
            self._cur_cell = None
        elif tag == "tr" and self._cur_row is not None:
            if any(self._cur_row):
                self.rows.append(self._cur_row)
            self._cur_row = None


def parse_closed_deal_profits(htm_path: Path) -> list[float]:
    raw = htm_path.read_bytes()
    html = raw.decode("utf-16", errors="ignore") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig", errors="ignore")

    parser = _TableParser()
    parser.feed(html)

    profits: list[float] = []
    in_deals = False
    for row in parser.rows:
        joined = " ".join(row).lower()
        if "deals" in joined and ("direction" in joined or "profit" in joined):
            in_deals = True
            continue
        if in_deals and ("orders" in joined or "balance" == row[0].lower()):
            break
        if not in_deals or len(row) < 10:
            continue
        direction = row[4].lower()
        if direction in ("out", "in/out"):
            # MT5 deals table typically puts Profit near the end (before/after Comment)
            for cell in reversed(row):
                m = re.match(r"^[+-]?\d[\d\s]*[.,]\d+$", cell.replace("\xa0", " "))
                if m:
                    profits.append(float(m.group(0).replace(" ", "").replace(",", ".")))
                    break
    return profits


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--htm", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--stage", default="S2_EXEC_FILL")
    ap.add_argument("--risk-money", type=float, default=25.0, help="1R in deposit currency (e.g. $10k * 0.25% = $25)")
    args = ap.parse_args()

    profits = parse_closed_deal_profits(args.htm)
    n = len(profits)
    r_vals = [p / args.risk_money for p in profits] if args.risk_money > 0 else []
    wr = (sum(1 for r in r_vals if r > 0.0) / n) if n else 0.0
    exp_r = (sum(r_vals) / n) if n else 0.0

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["stage", "n_trades", "win_rate", "exp_r"])
        w.writerow([args.stage, n, f"{wr:.6f}", f"{exp_r:.6f}"])

    print(f"Wrote {args.out}: stage={args.stage} n_trades={n} win_rate={wr:.2%} exp_r={exp_r:+.4f}")


if __name__ == "__main__":
    main()
