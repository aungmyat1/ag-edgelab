"""Deterministic, fail-closed helpers for Bybit V5 linear BTC perpetuals.

This module builds and validates order parameters; it intentionally does not
submit orders. Network clients are always configured for Bybit Demo Trading.
"""

from __future__ import annotations

import hashlib
import os
import re
import time
from dataclasses import dataclass, field
from urllib.parse import urlsplit
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from typing import Any, Literal

SYMBOL = "BTC/USDT:USDT"
BYBIT_SYMBOL = "BTCUSDT"
CATEGORY = "linear"
DEFAULT_MAX_SPREAD_RATIO = Decimal("0.15")
MAX_ORDER_NOTIONAL = Decimal("100000")
MAX_POSITION_SIZE = Decimal("1")
TP_FRACTIONS = (Decimal("0.40"), Decimal("0.40"), Decimal("0.20"))
Side = Literal["buy", "sell"]


class BybitValidationError(ValueError):
    """Raised when an order plan violates its deterministic safety checks."""


def _positive_decimal(name: str, value: Decimal | str | float) -> Decimal:
    try:
        result = Decimal(str(value))
    except Exception as exc:
        raise BybitValidationError(f"{name} must be a finite positive number") from exc
    if not result.is_finite() or result <= 0:
        raise BybitValidationError(f"{name} must be a finite positive number")
    return result


def round_price(price: Decimal | str | float, tick_size: Decimal | str | float, *, up: bool) -> Decimal:
    p = _positive_decimal("price", price)
    tick = _positive_decimal("tick_size", tick_size)
    return (p / tick).to_integral_value(rounding=ROUND_CEILING if up else ROUND_FLOOR) * tick


def round_qty_down(quantity: Decimal | str | float, qty_step: Decimal | str | float) -> Decimal:
    qty = _positive_decimal("quantity", quantity)
    step = _positive_decimal("qty_step", qty_step)
    return (qty / step).to_integral_value(rounding=ROUND_FLOOR) * step


def check_spread(bid: Decimal | str | float, ask: Decimal | str | float,
                 sl_distance: Decimal | str | float,
                 max_spread_ratio: Decimal | str | float = DEFAULT_MAX_SPREAD_RATIO) -> bool:
    b = _positive_decimal("bid", bid)
    a = _positive_decimal("ask", ask)
    distance = _positive_decimal("sl_distance", sl_distance)
    ratio = _positive_decimal("max_spread_ratio", max_spread_ratio)
    if a < b:
        raise BybitValidationError("ask must be greater than or equal to bid")
    return a - b <= distance * ratio


def build_entry_order(side: Side, price: Decimal | str | float, quantity: Decimal | str | float,
                      bid: Decimal | str | float, ask: Decimal | str | float,
                      sl_distance: Decimal | str | float, tick_size: Decimal | str | float,
                      qty_step: Decimal | str | float, *,
                      max_spread_ratio: Decimal | str | float = DEFAULT_MAX_SPREAD_RATIO) -> dict[str, Any]:
    """Build passive-side PostOnly entry params; does not submit them."""
    if side not in ("buy", "sell"):
        raise BybitValidationError("side must be 'buy' or 'sell'")
    if not check_spread(bid, ask, sl_distance, max_spread_ratio):
        raise BybitValidationError("spread exceeds configured SL-distance limit")
    b, a, p = (_positive_decimal(n, v) for n, v in (("bid", bid), ("ask", ask), ("price", price)))
    p = round_price(p, tick_size, up=side == "sell")
    qty = round_qty_down(quantity, qty_step)
    if qty <= 0:
        raise BybitValidationError("quantity is below one exchange quantity step")
    if (side == "buy" and p > b) or (side == "sell" and p < a):
        raise BybitValidationError("PostOnly entry price is not passive to the book")
    return {"symbol": BYBIT_SYMBOL, "category": CATEGORY, "side": "Buy" if side == "buy" else "Sell",
            "orderType": "Limit", "price": str(p), "qty": str(qty), "timeInForce": "PostOnly",
            "reduceOnly": False, "closeOnTrigger": False}


def build_tp_ladder(side: Side, filled_qty: Decimal | str | float,
                    prices: tuple[Decimal | str | float, Decimal | str | float, Decimal | str | float],
                    tick_size: Decimal | str | float, qty_step: Decimal | str | float,
                    min_qty: Decimal | str | float) -> list[dict[str, Any]]:
    """Build 40/40/20 reduce-only PostOnly exits after an entry fill."""
    if side not in ("buy", "sell"):
        raise BybitValidationError("side must be 'buy' or 'sell'")
    if len(prices) != 3:
        raise BybitValidationError("exactly three TP prices are required")
    total, step, minimum = (_positive_decimal(n, v) for n, v in
                            (("filled_qty", filled_qty), ("qty_step", qty_step), ("min_qty", min_qty)))
    quantities = [round_qty_down(total * f, step) for f in TP_FRACTIONS]
    residual = total - sum(quantities)
    if residual >= 0 and residual % step == 0:
        quantities[-1] += residual
    if total < minimum:
        raise BybitValidationError("filled quantity is below exchange minOrderQty")
    if any(q < minimum for q in quantities):
        # Explicit policy: when all three valid tranches cannot be formed, use one full-size TP.
        quantities = [total]
        prices = (prices[0],)
    if sum(quantities) != total:
        raise BybitValidationError("filled quantity cannot be exactly allocated at exchange step")
    close_side = "Sell" if side == "buy" else "Buy"
    orders = []
    for price, qty in zip(prices, quantities):
        rounded = round_price(price, tick_size, up=close_side == "Sell")
        orders.append({"symbol": BYBIT_SYMBOL, "category": CATEGORY, "side": close_side,         "orderType": "Limit",
                       "price": str(rounded), "qty": str(qty), "timeInForce": "PostOnly",
                       "reduceOnly": True, "closeOnTrigger": False})
    return orders


def build_stop_market(side: Side, stop_price: Decimal | str | float, quantity: Decimal | str | float,
                      tick_size: Decimal | str | float, qty_step: Decimal | str | float) -> dict[str, Any]:
    """Build a reduce-only Stop-Market protection order (never PostOnly)."""
    if side not in ("buy", "sell"):
        raise BybitValidationError("side must be 'buy' or 'sell'")
    close_side = "Sell" if side == "buy" else "Buy"
    qty = round_qty_down(quantity, qty_step)
    if qty <= 0:
        raise BybitValidationError("stop quantity is below one exchange quantity step")
    price = round_price(stop_price, tick_size, up=close_side == "Sell")
    return {"symbol": BYBIT_SYMBOL, "category": CATEGORY,     "side": close_side, "orderType": "Market",            "triggerPrice": str(price), "triggerDirection": 2 if close_side == "Sell" else 1,
            "triggerBy": "MarkPrice", "qty": str(qty), "timeInForce": "IOC",
            "reduceOnly": True, "closeOnTrigger": True}


def remaining_after_filled_tps(entry_filled_qty: Decimal | str | float,
                               tp_filled_qtys: tuple[Decimal | str | float, ...],
                               qty_step: Decimal | str | float) -> Decimal:
    total, step = (_positive_decimal(n, v) for n, v in
                   (("entry_filled_qty", entry_filled_qty), ("qty_step", qty_step)))
    closed = sum((_positive_decimal("tp_filled_qty", qty) for qty in tp_filled_qtys), Decimal(0))
    if closed > total:
        raise BybitValidationError("filled TP quantity exceeds entry fill")
    remaining = total - closed
    if remaining and remaining % step:
        raise BybitValidationError("remaining position quantity is not on exchange step")
    return remaining


@dataclass(frozen=True)
class InstrumentRules:
    tick_size: Decimal
    qty_step: Decimal
    min_order_qty: Decimal
    max_order_qty: Decimal
    max_order_notional: Decimal = MAX_ORDER_NOTIONAL
    max_position_size: Decimal = MAX_POSITION_SIZE


def get_instrument_rules(client: Any) -> InstrumentRules:
    """Load BTCUSDT linear precision and quantity rules from public V5 API."""
    response = client.get_instruments_info(category=CATEGORY, symbol=BYBIT_SYMBOL)
    try:
        rows = response["result"]["list"]
        row = next(item for item in rows if item["symbol"] == BYBIT_SYMBOL)
        price_filter, lot_filter = row["priceFilter"], row["lotSizeFilter"]
        return InstrumentRules(
            tick_size=_positive_decimal("tickSize", price_filter["tickSize"]),
            qty_step=_positive_decimal("qtyStep", lot_filter["qtyStep"]),
            min_order_qty=_positive_decimal("minOrderQty", lot_filter["minOrderQty"]),
            max_order_qty=_positive_decimal("maxOrderQty", lot_filter["maxOrderQty"]),
        )
    except (KeyError, StopIteration, TypeError) as exc:
        raise BybitValidationError("instrument metadata is missing or malformed") from exc


def _validate_order_link_id(order_link_id: str | None) -> str:
    if not isinstance(order_link_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,36}", order_link_id):
        raise BybitValidationError("a valid orderLinkId (1-36 alphanumeric, underscore or hyphen) is required")
    return order_link_id


def deterministic_order_link_id(intent_id: str) -> str:
    if not isinstance(intent_id, str) or not intent_id.strip():
        raise BybitValidationError("intent_id is required to derive orderLinkId")
    digest = hashlib.sha256(intent_id.encode("utf-8")).hexdigest()[:32]
    return f"btc-{digest}"


@dataclass(frozen=True)
class VerifiedPosition:
    size: Decimal
    verified_at: float
    source: str
    open_order_qty: Decimal = Decimal(0)

    @classmethod
    def from_reconciliation(cls, size: Decimal | str | float, *, source: str = "bybit_position_list",
                            open_order_qty: Decimal | str | float = Decimal(0),
                            now: float | None = None) -> "VerifiedPosition":
        parsed = Decimal(str(size))
        pending = Decimal(str(open_order_qty))
        if not parsed.is_finite() or parsed < 0 or not pending.is_finite() or pending < 0:
            raise BybitValidationError("verified exposure and open-order quantity must be finite and non-negative")
        if source != "bybit_position_list":
            raise BybitValidationError("position exposure must come from Bybit position reconciliation")
        return cls(size=parsed, verified_at=time.time() if now is None else now,
                   source=source, open_order_qty=pending)


def validate_order_risk(payload: dict[str, Any], rules: InstrumentRules,
                        *, position: VerifiedPosition | None = None,
                        now: float | None = None, max_position_age_seconds: float = 10.0) -> dict[str, Any]:
    """Apply exchange precision and hard notional/position ceilings."""
    price = _positive_decimal("price", payload.get("price", payload.get("triggerPrice")))
    requested_qty = _positive_decimal("qty", payload.get("qty"))
    qty = round_qty_down(requested_qty, rules.qty_step)
    if qty < rules.min_order_qty or qty > rules.max_order_qty:
        raise BybitValidationError("order quantity is outside instrument min/max")
    if qty * price > rules.max_order_notional:
        raise BybitValidationError("order notional exceeds configured maximum")
    if not payload.get("reduceOnly") and qty > rules.max_position_size:
        raise BybitValidationError("order exceeds configured maximum position size")
    if not payload.get("reduceOnly"):
        if position is None or position.source != "bybit_position_list":
            raise BybitValidationError("verified reconciled position exposure is required for opening orders")
        current_time = time.time() if now is None else now
        if not position.size.is_finite() or position.size < 0 or current_time - position.verified_at > max_position_age_seconds:
            raise BybitValidationError("verified position exposure is stale or invalid")
        if position.verified_at > current_time:
            raise BybitValidationError("verified position timestamp is in the future")
        if position.size + position.open_order_qty + qty > rules.max_position_size:
            raise BybitValidationError("order exceeds configured maximum position size including open orders")
    rounded = dict(payload)
    rounded["qty"] = str(qty)
    if "price" in rounded:
        side = rounded.get("side")
        rounded["price"] = str(round_price(rounded["price"], rules.tick_size, up=side == "Sell"))
    if "triggerPrice" in rounded:
        rounded["triggerPrice"] = str(round_price(rounded["triggerPrice"], rules.tick_size,
                                                  up=rounded.get("side") == "Sell"))
    return rounded


@dataclass(frozen=True)
class ExecutionSettings:
    dry_run: bool = True
    demo: bool = True

    @classmethod
    def from_env(cls) -> "ExecutionSettings":
        # Only an explicit false disables dry-run; malformed/missing values fail closed.
        dry_run = os.getenv("DRY_RUN", "true").strip().casefold() not in {"0", "false", "no", "off"}
        return cls(dry_run=dry_run, demo=True)


def _write_enabled(settings: ExecutionSettings) -> bool:
    env_dry_run = os.getenv("DRY_RUN", "true").strip().casefold() not in {"0", "false", "no", "off"}
    return (not env_dry_run and settings.demo
            and os.getenv("BYBIT_DEMO_CONFIRMATION") == "I_CONFIRM_BYBIT_DEMO")


def create_demo_client() -> Any:
    """Create an authenticated pybit Demo client from environment credentials only."""
    try:
        from pybit.unified_trading import HTTP
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Install the optional 'pybit' extra to connect to Bybit") from exc
    key, secret = os.getenv("BYBIT_API_KEY"), os.getenv("BYBIT_API_SECRET")
    if not key or not secret:
        raise BybitValidationError("Demo API credentials must be configured in environment variables")
    client = HTTP(testnet=False, demo=True, api_key=key, api_secret=secret)
    if urlsplit(client.endpoint).hostname != "api-demo.bybit.com":
        raise BybitValidationError("pybit client endpoint is not the Bybit Demo host")
    return client


def _prepare_write(payload: dict[str, Any], rules: InstrumentRules | None,
                   order_link_id: str | None) -> dict[str, Any]:
    prepared = dict(payload)
    prepared["category"] = CATEGORY
    prepared["symbol"] = BYBIT_SYMBOL
    prepared["orderLinkId"] = _validate_order_link_id(order_link_id or prepared.get("orderLinkId"))
    if prepared.get("orderType") == "Limit" and prepared.get("timeInForce") != "PostOnly":
        raise BybitValidationError("limit entry and take-profit orders must be PostOnly")
    if prepared.get("orderType") == "Market" and (not prepared.get("reduceOnly") or prepared.get("timeInForce") == "PostOnly"):
        raise BybitValidationError("protective market stops must be ReduceOnly and not PostOnly")
    return prepared


def place_order(client: Any, payload: dict[str, Any], *, order_link_id: str | None = None,
                intent_id: str | None = None, rules: InstrumentRules | None = None,
                verified_position: VerifiedPosition | None = None,
                settings: ExecutionSettings | None = None) -> dict[str, Any]:
    """Validate and optionally submit one order; dry-run returns payload, no I/O."""
    settings = settings or ExecutionSettings.from_env()
    link = order_link_id or payload.get("orderLinkId")
    if link is None and intent_id is not None:
        link = deterministic_order_link_id(intent_id)
    if rules is None:
        raise BybitValidationError("instrument rules are required before order placement")
    prepared = _prepare_write(payload, rules, link)
    prepared = validate_order_risk(prepared, rules, position=verified_position)
    if settings.dry_run:
        return {"dry_run": True, "payload": prepared}
    if os.getenv("DRY_RUN", "true").strip().casefold() not in {"0", "false", "no", "off"}:
        raise BybitValidationError("order submission requires DRY_RUN=false")
    if not _write_enabled(settings):
        raise BybitValidationError("order submission requires explicit Demo confirmation")
    response = client.place_order(**prepared)
    return {"dry_run": False, "payload": prepared, "response": response}


def amend_order(client: Any, *, order_link_id: str, price: Decimal | str | float | None = None,
                quantity: Decimal | str | float | None = None, rules: InstrumentRules | None = None,
                post_only: bool = True, side: Side | None = None,
                bid: Decimal | str | float | None = None,
                ask: Decimal | str | float | None = None,
                settings: ExecutionSettings | None = None) -> dict[str, Any]:
    settings = settings or ExecutionSettings.from_env()
    link = _validate_order_link_id(order_link_id)
    payload: dict[str, Any] = {"category": CATEGORY, "symbol": BYBIT_SYMBOL, "orderLinkId": link}
    if price is not None:
        if rules is None:
            raise BybitValidationError("instrument rules are required to amend price")
        if post_only and (side is None or bid is None or ask is None):
            raise BybitValidationError("PostOnly price amendment requires side, bid, and ask")
        rounded_price = round_price(price, rules.tick_size, up=side == "sell")
        if bid is not None or ask is not None:
            if bid is None or ask is None:
                raise BybitValidationError("both bid and ask are required for passivity validation")
            b, a = _positive_decimal("bid", bid), _positive_decimal("ask", ask)
            if a < b:
                raise BybitValidationError("ask must be greater than or equal to bid")
            if post_only and ((side == "buy" and rounded_price > b) or (side == "sell" and rounded_price < a)):
                raise BybitValidationError("amended PostOnly order would cross the spread")
        payload["price"] = str(rounded_price)
    if quantity is not None:
        if rules is None:
            raise BybitValidationError("instrument rules are required to amend quantity")
        qty = round_qty_down(quantity, rules.qty_step)
        if qty < rules.min_order_qty or qty > rules.max_order_qty:
            raise BybitValidationError("amended quantity is outside instrument min/max")
        payload["qty"] = str(qty)
    if len(payload) == 3:
        raise BybitValidationError("at least one order amendment is required")
    if settings.dry_run:
        return {"dry_run": True, "payload": payload}
    if os.getenv("DRY_RUN", "true").strip().casefold() not in {"0", "false", "no", "off"}:
        raise BybitValidationError("order amendment requires DRY_RUN=false")
    if not _write_enabled(settings):
        raise BybitValidationError("order amendment requires explicit Demo confirmation")
    return {"dry_run": False, "payload": payload, "response": client.amend_order(**payload)}


def set_trading_stop(client: Any, *, position_idx: int, stop_loss: Decimal | str | float,
                     take_profit: Decimal | str | float, mode: Literal["Full", "Partial"],
                     rules: InstrumentRules, size: Decimal | str | float | None = None,
                     tp_sl_order_type: Literal["Market", "Limit"] = "Market",
                     tp_limit_price: Decimal | str | float | None = None,
                     sl_limit_price: Decimal | str | float | None = None,
                     settings: ExecutionSettings | None = None) -> dict[str, Any]:
    settings = settings or ExecutionSettings.from_env()
    sl = round_price(stop_loss, rules.tick_size, up=False)
    tp = round_price(take_profit, rules.tick_size, up=True)
    if position_idx not in (0, 1, 2):
        raise BybitValidationError("positionIdx must be 0, 1, or 2")
    payload: dict[str, Any] = {"category": CATEGORY, "symbol": BYBIT_SYMBOL, "tpslMode": mode,
                               "positionIdx": position_idx, "stopLoss": str(sl), "takeProfit": str(tp),
                               "slTriggerBy": "MarkPrice", "tpTriggerBy": "MarkPrice"}
    if mode == "Full":
        if tp_sl_order_type != "Market":
            raise BybitValidationError("Full TP/SL mode requires Market trigger orders")
        payload.update({"tpOrderType": "Market", "slOrderType": "Market"})
    elif mode == "Partial":
        if size is None:
            raise BybitValidationError("Partial TP/SL mode requires an explicit size")
        qty = round_qty_down(size, rules.qty_step)
        if qty < rules.min_order_qty:
            raise BybitValidationError("Partial TP/SL size is below instrument minimum")
        payload.update({"tpSize": str(qty), "slSize": str(qty),
                        "tpOrderType": tp_sl_order_type, "slOrderType": tp_sl_order_type})
        if tp_sl_order_type == "Limit":
            if tp_limit_price is None or sl_limit_price is None:
                raise BybitValidationError("Partial Limit TP/SL requires both limit prices")
            payload["tpLimitPrice"] = str(round_price(tp_limit_price, rules.tick_size, up=True))
            payload["slLimitPrice"] = str(round_price(sl_limit_price, rules.tick_size, up=False))
    else:
        raise BybitValidationError("tpsl mode must be Full or Partial")
    if settings.dry_run:
        return {"dry_run": True, "payload": payload}
    if os.getenv("DRY_RUN", "true").strip().casefold() not in {"0", "false", "no", "off"}:
        raise BybitValidationError("trading-stop update requires DRY_RUN=false")
    if not _write_enabled(settings):
        raise BybitValidationError("trading-stop update requires explicit Demo confirmation")
    return {"dry_run": False, "payload": payload, "response": client.set_trading_stop(**payload)}


def cancel_order(client: Any, *, order_link_id: str, settings: ExecutionSettings | None = None) -> dict[str, Any]:
    settings = settings or ExecutionSettings.from_env()
    payload = {"category": CATEGORY, "symbol": BYBIT_SYMBOL,
               "orderLinkId": _validate_order_link_id(order_link_id)}
    if settings.dry_run:
        return {"dry_run": True, "payload": payload}
    if os.getenv("DRY_RUN", "true").strip().casefold() not in {"0", "false", "no", "off"}:
        raise BybitValidationError("cancellation requires DRY_RUN=false")
    if not _write_enabled(settings):
        raise BybitValidationError("cancellation requires explicit Demo confirmation")
    return {"dry_run": False, "payload": payload, "response": client.cancel_order(**payload)}


def cancel_all_orders(client: Any, *, settings: ExecutionSettings | None = None) -> dict[str, Any]:
    settings = settings or ExecutionSettings.from_env()
    payload = {"category": CATEGORY, "symbol": BYBIT_SYMBOL}
    if settings.dry_run:
        return {"dry_run": True, "payload": payload}
    if os.getenv("DRY_RUN", "true").strip().casefold() not in {"0", "false", "no", "off"}:
        raise BybitValidationError("kill-switch cancellation requires DRY_RUN=false")
    if not _write_enabled(settings):
        raise BybitValidationError("kill-switch cancellation requires explicit Demo confirmation")
    return {"dry_run": False, "payload": payload, "response": client.cancel_all_orders(**payload)}


@dataclass
class BybitStateTracker:
    orders: dict[str, dict[str, Any]] = field(default_factory=dict)
    positions: dict[str, dict[str, Any]] = field(default_factory=dict)
    executions: dict[str, dict[str, Any]] = field(default_factory=dict)
    last_reconciled_at: float = 0.0

    @staticmethod
    def _rows(response: dict[str, Any]) -> list[dict[str, Any]]:
        try:
            rows = response["result"]["list"]
        except (KeyError, TypeError) as exc:
            raise BybitValidationError("Bybit state response is missing result.list") from exc
        return [dict(row) for row in rows]

    def verified_position(self, *, now: float | None = None,
                          max_age_seconds: float = 10.0) -> VerifiedPosition:
        current = time.time() if now is None else now
        if not self.last_reconciled_at or current - self.last_reconciled_at > max_age_seconds:
            raise BybitValidationError("position and open-order snapshot is missing or stale")
        if current < self.last_reconciled_at:
            raise BybitValidationError("position reconciliation timestamp is in the future")
        position_qty = sum((Decimal(str(p.get("size", "0") or "0")) for p in self.positions.values()), Decimal(0))
        open_qty = sum((Decimal(str(o.get("qty", "0") or "0")) - Decimal(str(o.get("cumExecQty", "0") or "0"))
                        for o in self.orders.values()
                        if o.get("reduceOnly") is not True and o.get("side") in {"Buy", "Sell"}
                        and o.get("orderStatus") not in {"Filled", "Cancelled", "Rejected"}), Decimal(0))
        return VerifiedPosition.from_reconciliation(position_qty, open_order_qty=open_qty,
                                                     now=self.last_reconciled_at)

    def reconcile(self, client: Any) -> dict[str, dict[str, dict[str, Any]]]:
        open_orders = self._rows(client.get_open_orders(category=CATEGORY, symbol=BYBIT_SYMBOL))
        positions = self._rows(client.get_positions(category=CATEGORY, symbol=BYBIT_SYMBOL))
        self.orders = {str(o.get("orderLinkId") or o.get("orderId")): o for o in open_orders}
        self.positions = {str(p.get("positionIdx", "0")): p for p in positions
                          if Decimal(str(p.get("size", "0") or "0")) > 0}
        self.last_reconciled_at = time.time()
        return {"orders": self.orders, "positions": self.positions}

    def handle_order(self, message: dict[str, Any]) -> None:
        for row in message.get("data", []):
            key = str(row.get("orderLinkId") or row.get("orderId") or "")
            if key:
                status = str(row.get("orderStatus", ""))
                reason = str(row.get("rejectReason", "")) + " " + str(row.get("cancelType", ""))
                normalized = dict(row)
                normalized["filled_qty"] = str(row.get("cumExecQty", "0") or "0")
                normalized["post_only_rejected"] = (
                    row.get("timeInForce") == "PostOnly"
                    and (status == "Rejected" or "PostOnly" in reason or "Post Only" in reason)
                )
                normalized["execution_status"] = (
                    "PARTIALLY_FILLED" if status == "PartiallyFilled" else
                    "FILLED" if status == "Filled" else
                    "POST_ONLY_REJECTED" if normalized["post_only_rejected"] else status.upper()
                )
                self.orders[key] = normalized

    def handle_execution(self, message: dict[str, Any]) -> None:
        for row in message.get("data", []):
            key = str(row.get("execId") or "")
            if key:
                self.executions[key] = dict(row)
                order_key = str(row.get("orderLinkId") or row.get("orderId") or "")
                order = self.orders.get(order_key)
                if order is not None:
                    order["execution_status"] = "PARTIALLY_FILLED"
                    prior = Decimal(str(order.get("filled_qty", "0") or "0"))
                    cumulative = Decimal(str(row.get("cumExecQty", "0") or "0"))
                    if cumulative:
                        order["filled_qty"] = str(max(prior, cumulative))
                    else:
                        order["filled_qty"] = str(prior + Decimal(str(row.get("execQty", "0"))))

    def handle_position(self, message: dict[str, Any]) -> None:
        for row in message.get("data", []):
            key = str(row.get("positionIdx", "0"))
            if Decimal(str(row.get("size", "0") or "0")) > 0:
                self.positions[key] = dict(row)
            else:
                self.positions.pop(key, None)


def market_symbol() -> str:
    return BYBIT_SYMBOL
