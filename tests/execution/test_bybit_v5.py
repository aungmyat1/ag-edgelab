from decimal import Decimal

import pytest

from ag_edgelab.execution.bybit_v5 import (
    SYMBOL,
    BYBIT_SYMBOL,
    BybitStateTracker,
    InstrumentRules,
    VerifiedPosition,
    amend_order,
    cancel_all_orders,
    cancel_order,
    deterministic_order_link_id,
    get_instrument_rules,
    place_order,
    set_trading_stop,
    BybitValidationError,
    ExecutionSettings,
    build_entry_order,
    build_stop_market,
    build_tp_ladder,
    check_spread,
    create_demo_client,
    remaining_after_filled_tps,
)


@pytest.mark.parametrize("bid,ask,distance,expected", [
    (100, 101, 10, True),
    (100, 101.5, 10, True),
    (100, 101.51, 10, False),
])
def test_spread_gate_pass_boundary_and_block(bid, ask, distance, expected):
    assert check_spread(bid, ask, distance) is expected


@pytest.mark.parametrize("bid,ask,distance", [(0, 101, 10), (101, 100, 10), (100, 101, 0)])
def test_spread_gate_rejects_invalid_market_data(bid, ask, distance):
    with pytest.raises(BybitValidationError):
        check_spread(bid, ask, distance)


def test_entry_order_post_only_and_passive_side_rounding():
    buy = build_entry_order("buy", "100.19", "0.129", "100.2", 101, 10, "0.1", "0.01")
    sell = build_entry_order("sell", "101.01", "0.129", 100, 101, 10, "0.1", "0.01")
    assert buy == {"symbol": BYBIT_SYMBOL, "category": "linear", "side": "Buy", "orderType": "Limit",
                   "price": "100.1", "qty": "0.12", "timeInForce": "PostOnly",
                   "reduceOnly": False, "closeOnTrigger": False}
    assert sell["price"] == "101.1"
    assert sell["symbol"] == BYBIT_SYMBOL
    assert sell["orderType"] == "Limit"
    assert sell["timeInForce"] == "PostOnly"


@pytest.mark.parametrize("side,price", [("buy", 100.1), ("sell", 100.9)])
def test_entry_rejects_crossing_post_only_price(side, price):
    with pytest.raises(BybitValidationError, match="not passive"):
        build_entry_order(side, price, 1, 100, 101, 10, 0.1, 0.01)


def test_tp_ladder_40_40_20_reduce_only_post_only_and_tick_rounding():
    orders = build_tp_ladder("buy", "1.00", (101.01, 102.02, 103.03), "0.1", "0.01", "0.01")
    assert [order["qty"] for order in orders] == ["0.40", "0.40", "0.20"]
    assert [order["price"] for order in orders] == ["101.1", "102.1", "103.1"]
    assert all(o["reduceOnly"] and o["timeInForce"] == "PostOnly" and o["side"] == "Sell" for o in orders)
    assert sum(Decimal(o["qty"]) for o in orders) == Decimal("1.00")


def test_tp_ladder_rejects_tranches_below_exchange_minimum():
    with pytest.raises(BybitValidationError, match="below exchange minOrderQty"):
        build_tp_ladder("buy", "0.009", (101, 102, 103), "0.1", "0.001", "0.01")


def test_tp_ladder_collapses_to_one_valid_postonly_tranche_at_minimum():
    orders = build_tp_ladder("buy", "0.01", (101, 102, 103), "0.1", "0.001", "0.01")
    assert len(orders) == 1
    assert orders[0]["qty"] == "0.01"
    assert orders[0]["reduceOnly"] is True
    assert orders[0]["timeInForce"] == "PostOnly"
    assert orders[0]["price"] == "101"


def test_stop_market_is_reduce_only_and_not_post_only_and_remaining_updates():
    stop = build_stop_market("buy", "99000.01", "0.999", "0.1", "0.01")
    assert stop["orderType"] == "Market"
    assert stop["side"] == "Sell"
    assert stop["triggerPrice"] == "99000.1"
    assert stop["qty"] == "0.99"
    assert stop["reduceOnly"] and stop["closeOnTrigger"]
    assert "timeInForce" not in stop or stop["timeInForce"] != "PostOnly"
    assert remaining_after_filled_tps("1.00", ("0.40",), "0.01") == Decimal("0.60")
    assert remaining_after_filled_tps("1.00", ("0.40", "0.40", "0.20"), "0.01") == 0


def test_execution_defaults_fail_closed(monkeypatch):
    monkeypatch.delenv("DRY_RUN", raising=False)
    assert ExecutionSettings.from_env() == ExecutionSettings(dry_run=True, demo=True)
    monkeypatch.setenv("DRY_RUN", "unexpected")
    assert ExecutionSettings.from_env().dry_run is True


class FakeClient:
    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        def record(**kwargs):
            self.calls.append((name, kwargs))
            if name == "get_instruments_info":
                return {"result": {"list": [{"symbol": BYBIT_SYMBOL,
                        "priceFilter": {"tickSize": "0.5"},
                        "lotSizeFilter": {"qtyStep": "0.001", "minOrderQty": "0.001",
                                          "maxOrderQty": "100"}}]}}
            if name == "get_open_orders" or name == "get_positions":
                return {"result": {"list": []}}
            return {"retCode": 0, "result": {}}
        return record


def test_instrument_rules_loader_reads_bybit_v5_metadata():
    client = FakeClient()
    rules = get_instrument_rules(client)
    assert rules == InstrumentRules(Decimal("0.5"), Decimal("0.001"),
                                    Decimal("0.001"), Decimal("100"))
    assert client.calls == [("get_instruments_info", {"category": "linear", "symbol": "BTCUSDT"})]


def test_dry_run_place_order_validates_and_never_submits():
    client = FakeClient()
    rules = get_instrument_rules(client)
    payload = build_entry_order("buy", "100.19", "0.129", "100.2", 101, 10, "0.1", "0.01")
    result = place_order(client, payload, intent_id="trade-123", rules=rules,
                         verified_position=VerifiedPosition.from_reconciliation("0"),
                         settings=ExecutionSettings(dry_run=True, demo=True))
    assert result["dry_run"] is True
    assert result["payload"]["orderLinkId"] == deterministic_order_link_id("trade-123")
    assert client.calls == [("get_instruments_info", {"category": "linear", "symbol": "BTCUSDT"})]


def test_place_order_refuses_missing_link_and_invalid_instrument_size():
    client = FakeClient()
    rules = get_instrument_rules(client)
    payload = build_entry_order("buy", "100.1", "0.02", "100.2", 101, 10, "0.1", "0.01")
    with pytest.raises(BybitValidationError, match="orderLinkId"):
        place_order(client, payload, rules=rules)
    too_small = dict(payload, qty="0.0001")
    with pytest.raises(BybitValidationError, match="outside instrument"):
        place_order(client, too_small, order_link_id="tiny", rules=rules)
    tight_notional = InstrumentRules(rules.tick_size, rules.qty_step, rules.min_order_qty,
                                     rules.max_order_qty, max_order_notional=Decimal("100"))
    with pytest.raises(BybitValidationError, match="notional"):
        place_order(client, dict(payload, qty="2"), order_link_id="large", rules=tight_notional)
    with pytest.raises(BybitValidationError, match="maximum position"):
        place_order(client, dict(payload, qty="0.5"), order_link_id="position", rules=rules,
                    verified_position=VerifiedPosition.from_reconciliation("0.6"))
    with pytest.raises(BybitValidationError, match="verified reconciled position"):
        place_order(client, payload, order_link_id="unverified", rules=rules)
    with pytest.raises(BybitValidationError, match="stale"):
        place_order(client, payload, order_link_id="stale", rules=rules,
                    verified_position=VerifiedPosition.from_reconciliation("0", now=0))
    with pytest.raises(BybitValidationError, match="maximum position size including open orders"):
        place_order(client, payload, order_link_id="pending", rules=rules,
                    verified_position=VerifiedPosition.from_reconciliation("0.6", open_order_qty="0.4"))


def test_live_gate_requires_demo_confirm_and_never_live_client(monkeypatch):
    client = FakeClient()
    rules = get_instrument_rules(client)
    payload = build_entry_order("buy", "100.1", "0.01", "100.2", 101, 10, "0.1", "0.001")
    monkeypatch.setenv("DRY_RUN", "false")
    with pytest.raises(BybitValidationError, match="explicit Demo confirmation"):
        place_order(client, payload, order_link_id="id1", rules=rules,
                    verified_position=VerifiedPosition.from_reconciliation("0"),
                    settings=ExecutionSettings(dry_run=False, demo=True))
    monkeypatch.setenv("BYBIT_DEMO_CONFIRMATION", "I_CONFIRM_BYBIT_DEMO")
    monkeypatch.setenv("DRY_RUN", "false")
    result = place_order(client, payload, order_link_id="id1", rules=rules,
                         verified_position=VerifiedPosition.from_reconciliation("0"),
                         settings=ExecutionSettings(dry_run=False, demo=True))
    assert result["response"]["retCode"] == 0
    assert client.calls[-1] == ("place_order", result["payload"])
    monkeypatch.setenv("DRY_RUN", "true")
    with pytest.raises(BybitValidationError, match="DRY_RUN=false"):
        place_order(client, payload, order_link_id="id2", rules=rules,
                    verified_position=VerifiedPosition.from_reconciliation("0"),
                    settings=ExecutionSettings(dry_run=False, demo=True))


def test_amend_order_builds_quantized_payload_and_dry_run_blocks_network():
    client = FakeClient()
    rules = InstrumentRules(Decimal("0.5"), Decimal("0.001"), Decimal("0.001"), Decimal("100"))
    result = amend_order(client, order_link_id="abc_1", price="100.1", quantity="0.0029",
                         rules=rules, side="buy", bid="100.0", ask="100.5")
    assert result == {"dry_run": True, "payload": {"category": "linear", "symbol": "BTCUSDT",
            "orderLinkId": "abc_1", "price": "100.0", "qty": "0.002"}}
    with pytest.raises(BybitValidationError, match="requires side, bid, and ask"):
        amend_order(client, order_link_id="abc_1", price="100", rules=rules)
    with pytest.raises(BybitValidationError, match="requires side, bid, and ask"):
        amend_order(client, order_link_id="abc_1", price="100", rules=rules, side="buy")
    with pytest.raises(BybitValidationError, match="cross the spread"):
        amend_order(client, order_link_id="abc_1", price="100.5", rules=rules, side="buy",
                    bid="100", ask="100.5")
    with pytest.raises(BybitValidationError, match="ask must be greater"):
        amend_order(client, order_link_id="abc_1", price="99", rules=rules, side="buy",
                    bid="101", ask="100")
    with pytest.raises(BybitValidationError, match="requires side, bid, and ask"):
        amend_order(client, order_link_id="abc_1", price="99", rules=rules, side="buy", bid="100")
    with pytest.raises(BybitValidationError, match="requires side, bid, and ask"):
        amend_order(client, order_link_id="abc_1", price="99", rules=rules, bid="100", ask="100.5")
    assert client.calls == []


def test_set_trading_stop_full_and_partial_shapes():
    client = FakeClient()
    rules = InstrumentRules(Decimal("0.5"), Decimal("0.001"), Decimal("0.001"), Decimal("100"))
    full = set_trading_stop(client, position_idx=0, stop_loss="99000.1", take_profit="101000.1",
                            mode="Full", rules=rules)
    assert full["payload"]["tpslMode"] == "Full"
    assert full["payload"]["tpOrderType"] == full["payload"]["slOrderType"] == "Market"
    partial = set_trading_stop(client, position_idx=0, stop_loss="99000", take_profit="101000",
                               mode="Partial", size="0.019", rules=rules)
    assert partial["payload"]["tpSize"] == partial["payload"]["slSize"] == "0.019"
    limit = set_trading_stop(client, position_idx=0, stop_loss="99000", take_profit="101000",
                             mode="Partial", size="0.019", rules=rules, tp_sl_order_type="Limit",
                             tp_limit_price="101000.1", sl_limit_price="99000.1")
    assert limit["payload"]["tpLimitPrice"] == "101000.5"
    with pytest.raises(BybitValidationError, match="requires both limit prices"):
        set_trading_stop(client, position_idx=0, stop_loss=99, take_profit=101, mode="Partial",
                         size="0.01", rules=rules, tp_sl_order_type="Limit")
    assert client.calls == []


def test_cancel_order_and_symbol_scoped_kill_switch_dry_run():
    client = FakeClient()
    assert cancel_order(client, order_link_id="abc-123")["payload"] == {
        "category": "linear", "symbol": "BTCUSDT", "orderLinkId": "abc-123"}
    assert cancel_all_orders(client)["payload"] == {"category": "linear", "symbol": "BTCUSDT"}
    assert client.calls == []


def test_mutating_lifecycle_methods_call_only_mocked_demo_client(monkeypatch):
    monkeypatch.setenv("DRY_RUN", "false")
    monkeypatch.setenv("BYBIT_DEMO_CONFIRMATION", "I_CONFIRM_BYBIT_DEMO")
    settings = ExecutionSettings(dry_run=False, demo=True)
    client = FakeClient()
    rules = InstrumentRules(Decimal("0.5"), Decimal("0.001"), Decimal("0.001"), Decimal("100"))
    amended = amend_order(client, order_link_id="abc", price="100.1", quantity="0.003",
                          rules=rules, side="buy", bid="100", ask="100.5", settings=settings)
    assert amended["response"]["retCode"] == 0
    assert client.calls[-1] == ("amend_order", amended["payload"])
    stopped = set_trading_stop(client, position_idx=0, stop_loss="99000", take_profit="101000",
                               mode="Full", rules=rules, settings=settings)
    assert stopped["response"]["retCode"] == 0
    assert client.calls[-1] == ("set_trading_stop", stopped["payload"])
    cancelled = cancel_order(client, order_link_id="abc", settings=settings)
    assert client.calls[-1] == ("cancel_order", cancelled["payload"])
    killed = cancel_all_orders(client, settings=settings)
    assert client.calls[-1] == ("cancel_all_orders", {"category": "linear", "symbol": "BTCUSDT"})
    assert killed["response"]["retCode"] == 0


def test_reconciliation_and_websocket_partial_postonly_and_position_events():
    client = FakeClient()
    client.get_open_orders = lambda **kwargs: (client.calls.append(("get_open_orders", kwargs)) or
        {"result": {"list": [{"orderLinkId": "entry", "orderStatus": "New", "qty": "0.01"}]}})
    client.get_positions = lambda **kwargs: (client.calls.append(("get_positions", kwargs)) or
        {"result": {"list": [{"positionIdx": 0, "size": "0.01"}]}})
    tracker = BybitStateTracker()
    state = tracker.reconcile(client)
    assert "entry" in state["orders"] and "0" in state["positions"]
    assert client.calls == [
        ("get_open_orders", {"category": "linear", "symbol": "BTCUSDT"}),
        ("get_positions", {"category": "linear", "symbol": "BTCUSDT"}),
    ]
    exposure = tracker.verified_position(now=tracker.last_reconciled_at + 1)
    assert exposure.size == Decimal("0.01")
    assert exposure.open_order_qty == Decimal(0)
    with pytest.raises(BybitValidationError, match="missing or stale"):
        tracker.verified_position(now=tracker.last_reconciled_at + 11)
    tracker.handle_order({"data": [{"orderLinkId": "entry", "orderStatus": "PartiallyFilled",
                                     "cumExecQty": "0.004", "timeInForce": "PostOnly"}]})
    assert tracker.orders["entry"]["execution_status"] == "PARTIALLY_FILLED"
    assert tracker.orders["entry"]["filled_qty"] == "0.004"
    tracker.handle_order({"data": [{"orderLinkId": "entry", "orderStatus": "Cancelled",
                                     "cancelType": "PostOnlyWillTakeLiquidity", "timeInForce": "PostOnly"}]})
    assert tracker.orders["entry"]["execution_status"] == "POST_ONLY_REJECTED"
    tracker.handle_execution({"data": [{"execId": "ex1", "orderLinkId": "entry", "cumExecQty": "0.006", "execQty": "0.002"}]})
    assert tracker.orders["entry"]["filled_qty"] == "0.006"
    tracker.handle_position({"data": [{"positionIdx": 0, "size": "0.006", "takeProfit": "101000"}]})
    assert tracker.positions["0"]["takeProfit"] == "101000"
    tracker.handle_position({"data": [{"positionIdx": 0, "size": "0"}]})
    assert tracker.positions == {}


def test_non_atomic_bracket_lifecycle_with_mocked_exchange_only():
    client = FakeClient()
    rules = InstrumentRules(Decimal("0.5"), Decimal("0.001"), Decimal("0.001"), Decimal("100"))
    entry = build_entry_order("buy", "99995", "0.01", "99995", "100000", "100", "0.5", "0.001")
    entry_reply = place_order(client, entry, intent_id="bracket-intent", rules=rules,
                              verified_position=VerifiedPosition.from_reconciliation("0"))
    assert entry_reply["dry_run"] is True and client.calls == []
    tracker = BybitStateTracker()
    tracker.handle_order({"data": [{"orderLinkId": entry_reply["payload"]["orderLinkId"],
                                     "orderStatus": "Filled", "cumExecQty": "0.01",
                                     "timeInForce": "PostOnly"}]})
    # Simulate fill -> protective stop. Mock records lifecycle call; no exchange request occurs.
    stop = build_stop_market("buy", "99800", "0.01", "0.5", "0.001")
    stop["orderLinkId"] = "bracket-stop"
    stop_reply = place_order(client, stop, rules=rules)
    assert stop_reply["payload"]["orderType"] == "Market"
    assert stop_reply["payload"]["reduceOnly"] is True
    assert stop_reply["payload"]["timeInForce"] != "PostOnly"
    # Partial TP fill reduces stop size; full fills remove exposure; clean-up payload is symbol scoped.
    assert remaining_after_filled_tps("0.01", ("0.004",), "0.001") == Decimal("0.006")
    assert remaining_after_filled_tps("0.01", ("0.004", "0.006"), "0.001") == 0
    tracker.handle_order({"data": [{"orderLinkId": "bracket-tp", "orderStatus": "PartiallyFilled",
                                     "cumExecQty": "0.004", "timeInForce": "PostOnly"}]})
    assert tracker.orders["bracket-tp"]["filled_qty"] == "0.004"
    cleanup = cancel_all_orders(client)
    assert cleanup["payload"] == {"category": "linear", "symbol": "BTCUSDT"}
    assert client.calls == []


def test_pybit_client_forces_demo_without_live_host(monkeypatch):
    calls = {}

    class FakeHTTP:
        def __init__(self, **kwargs):
            calls["kwargs"] = kwargs
            self.endpoint = "https://api-demo.bybit.com"

    import pybit.unified_trading
    monkeypatch.setattr(pybit.unified_trading, "HTTP", FakeHTTP)
    monkeypatch.setenv("BYBIT_API_KEY", "placeholder-key")
    monkeypatch.setenv("BYBIT_API_SECRET", "placeholder-secret")
    client = create_demo_client()
    assert isinstance(client, FakeHTTP)
    assert calls["kwargs"]["demo"] is True
    assert calls["kwargs"]["testnet"] is False
