"""Backtest-only engineering probe; not the H1OFF strategy or edge evidence."""
from AlgorithmImports import *
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
import base64
import hashlib
import json


class BybitEngineeringSmoke(QCAlgorithm):
    def initialize(self):
        if self.live_mode:
            raise RuntimeError("BACKTEST_ONLY")
        start = datetime.strptime(self.get_parameter("smoke-start") or "2024-06-03", "%Y-%m-%d")
        end = start + timedelta(days=7)
        self.set_time_zone(TimeZones.UTC)
        self.set_start_date(start.year, start.month, start.day)
        # QC end dates are inclusive; use the previous calendar day.
        last = end - timedelta(days=1)
        self.set_end_date(last.year, last.month, last.day)
        self.set_account_currency("USDT", 10000)
        self.set_brokerage_model(BrokerageName.BYBIT, AccountType.MARGIN)
        resolution = self.get_parameter("smoke-resolution") or "minute"
        if resolution not in ("minute", "tick"):
            raise ValueError("smoke-resolution must be minute or tick")
        security = self.add_crypto_future(
            "BTCUSDT", Resolution.MINUTE if resolution == "minute" else Resolution.TICK,
            market=Market.BYBIT)
        self.symbol = security.symbol
        self.tick = Decimal(str(security.symbol_properties.minimum_price_variation))
        self.quantity = Decimal(str(security.symbol_properties.lot_size))
        if self.tick <= 0 or self.quantity <= 0:
            raise RuntimeError("INVALID_SYMBOL_PROPERTIES")
        self.events = []
        self.entry = self.stop = self.target = None
        self.modified = False
        self.responses = []
        self.update_verified = False
        self.exit_seen = False
        self.exit_order_ids = set()
        self.collision = False
        self.entry_filled = False
        self.protections_submitted = False
        self.entry_cancel_requested = False
        self.data_events = 0
        self.started_at = None
        self.entry_terminal = "NOT_SUBMITTED"
        self.interval = [start.isoformat() + "Z", end.isoformat() + "Z"]
        self.resolution_name = resolution

    def record(self, kind, **fields):
        if len(self.events) >= 128:
            raise RuntimeError("EVENT_CAP_REACHED_NO_SILENT_TRUNCATION")
        self.events.append(dict(sequence_no=len(self.events) + 1,
                                time_utc=str(self.utc_time), kind=kind, **fields))

    def price(self, value, up=False):
        units = Decimal(str(value)) / self.tick
        return float(units.to_integral_value(
            rounding=ROUND_CEILING if up else ROUND_FLOOR) * self.tick)

    def on_data(self, data):
        if self.live_mode:
            raise RuntimeError("BACKTEST_ONLY")
        security = self.securities[self.symbol]
        present = (self.symbol in data.bars or self.symbol in data.quote_bars
                   or self.symbol in data.ticks)
        if not present or not security.has_data or security.price <= 0:
            return
        self.data_events += 1
        if self.entry is None:
            self.started_at = self.utc_time
            # Deliberately marketable limit to exercise mechanics, not signal quality.
            self.entry = self.limit_order(self.symbol, float(self.quantity),
                                         self.price(security.price * 1.01, up=True),
                                         tag="ENGINEERING_ENTRY")
            self.record("ENTRY_SUBMITTED", order_id=self.entry.order_id)
            return
        if self.entry.status == OrderStatus.FILLED and self.stop is None:
            entry_price = self.entry.average_fill_price
            self.stop = self.stop_market_order(self.symbol, -float(self.quantity),
                                               self.price(entry_price * .98), tag="ENGINEERING_SL")
            self.target = self.limit_order(self.symbol, -float(self.quantity),
                                          self.price(entry_price * 1.02, up=True), tag="ENGINEERING_TP")
            self.protections_submitted = True
            self.record("PROTECTION_SUBMITTED", stop_id=self.stop.order_id,
                        target_id=self.target.order_id)
            return
        if self.stop is not None and not self.modified and not self.exit_seen:
            self.modified = True
            stop_fields = UpdateOrderFields()
            stop_fields.stop_price = self.price(self.entry.average_fill_price * .985)
            target_fields = UpdateOrderFields()
            target_fields.limit_price = self.price(self.entry.average_fill_price * 1.015, up=True)
            for ticket, fields, label in ((self.stop, stop_fields, "SL"),
                                           (self.target, target_fields, "TP")):
                response = ticket.update(fields)
                self.responses.append(bool(response.is_success))
                self.record("UPDATE_RESPONSE", role=label, accepted=bool(response.is_success))
            self.expected_stop = stop_fields.stop_price
            self.expected_target = target_fields.limit_price
            return
        if self.modified and not self.update_verified and not self.exit_seen:
            self.update_verified = (
                all(self.responses)
                and Decimal(str(self.stop.get(OrderField.STOP_PRICE))) == Decimal(str(self.expected_stop))
                and Decimal(str(self.target.get(OrderField.LIMIT_PRICE))) == Decimal(str(self.expected_target)))
            if self.update_verified:
                self.record("UPDATE_STATE_VERIFIED")
        if self.entry.status in (OrderStatus.SUBMITTED, OrderStatus.PARTIALLY_FILLED):
            if (not self.entry_cancel_requested
                    and self.utc_time - self.started_at >= timedelta(hours=1)):
                self.entry_cancel_requested = True
                response = self.entry.cancel("Engineering timeout; not H1OFF expiry")
                self.record("ENTRY_CANCEL_RESPONSE", accepted=bool(response.is_success))

    def on_order_event(self, event):
        if not hasattr(self, "events"):
            return
        # Derived status/quantity only: no raw bars, quotes, indicators or prices.
        self.record("ORDER_EVENT", order_id=event.order_id, status=str(event.status),
                    fill_quantity=str(event.fill_quantity))
        if self.entry is not None and event.order_id == self.entry.order_id:
            self.entry_terminal = str(event.status)
            if event.status == OrderStatus.FILLED:
                self.entry_filled = True
        exits = [t for t in (self.stop, self.target) if t is not None]
        if event.status in (OrderStatus.PARTIALLY_FILLED, OrderStatus.FILLED):
            if any(t.order_id == event.order_id for t in exits):
                first_fill_for_order = event.order_id not in self.exit_order_ids
                if first_fill_for_order and self.exit_order_ids:
                    self.collision = True
                if first_fill_for_order:
                    self.exit_order_ids.add(event.order_id)
                    self.exit_seen = True
                    for ticket in exits:
                        if ticket.order_id != event.order_id:
                            response = ticket.cancel("Engineering OCO sibling cancellation")
                            self.record("SIBLING_CANCEL_RESPONSE", accepted=bool(response.is_success))

    def on_end_of_algorithm(self):
        outstanding = [t.order_id for t in (self.entry, self.stop, self.target)
                       if t is not None and t.status in
                       (OrderStatus.NEW, OrderStatus.SUBMITTED, OrderStatus.PARTIALLY_FILLED,
                        OrderStatus.CANCEL_PENDING, OrderStatus.UPDATE_SUBMITTED)]
        payload = dict(schema="QC_BYBIT_ENGINEERING_SMOKE_V1", probe_id="QC_BYBIT_STUB_V1",
                       edge_status="UNVERIFIED", evidence_role="ENGINEERING_EXPOSED",
                       interval_utc=self.interval, resolution=self.resolution_name,
                       project_id=str(self.project_id), data_events=self.data_events,
                       entry_terminal=(str(self.entry.status) if self.entry is not None else self.entry_terminal),
                       entry_filled=self.entry_filled,
                       protective_orders_submitted=self.protections_submitted,
                       update_verified=self.update_verified, oco_tested=self.exit_seen,
                       oco_collision=self.collision, outstanding_order_ids=outstanding,
                       open_quantity=str(self.portfolio[self.symbol].quantity),
                       economics="NOT_ESTIMABLE_DEFAULT_QC_MODELS_NOT_COST_AUTHORITY",
                       mechanics_pass=(self.entry_filled and self.protections_submitted
                                       and self.update_verified and not self.collision),
                       export_route="BACKTEST_LOG_DOWNLOAD",
                       export_download_verified=False, events=self.events)
        serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        raw = serialized.encode("utf-8")
        if len(raw) > 16384:
            self.error("SMOKE_EXPORT_TOO_LARGE")
            return
        digest = hashlib.sha256(raw).hexdigest()
        encoded = base64.b64encode(raw).decode("ascii")
        self.log(f"SMOKE_EXPORT_V1 bytes={len(raw)} sha256={digest} data={encoded}")
        self.log("DOWNLOAD_LOGS_AND_VERIFY_REQUIRED; ENGINEERING_ONLY; NOT_H1OFF_PARITY")
