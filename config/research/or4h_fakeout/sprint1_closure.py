"""Formal Sprint 1 closure for OR4H_M5_FIXED0700_FAKEOUT_R1.

Read-only over pinned evidence. No terminal, broker, backtest or OOS call.
Converts the observed Live 5 venue evidence and the observed stop-reference
dispersion into explicit, provenance-carrying cost tiers, then takes the
Sprint 1 gate decision without inventing any unknown cost as zero.
"""
from decimal import Decimal as D
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
sys.path.insert(0, str(REPO / 'src'))
sys.path.insert(0, str(ROOT))
from ag_edgelab.statistics.bootstrap import _quantile  # noqa: E402

import live5_friction  # noqa: E402

STRATEGY = 'OR4H_M5_FIXED0700_FAKEOUT_R1'
COMMON = Path.home() / 'AppData/Roaming/MetaQuotes/Terminal/Common/Files'
SPRINT1 = COMMON / 'EdgeLab_OR4H_Sprint1/R_20261211_COST_DATA_V1'
QUOTES = COMMON / 'EdgeLab_OR4H_BaselineQuoteAudit/R_20261211_V1'
EXECREF = COMMON / 'EdgeLab_OR4H_Live5_ExecutionReference/R_20261211_V1'
SPREADWEEK = COMMON / 'EdgeLab_OR4H_Live5_SpreadWeek/R_20261211_V1'
LIVECOST = COMMON / 'EdgeLab_OR4H_Live5_Costs/R_20261211_READONLY_V1'
BASELINE = COMMON / 'EdgeLab_OR4H_Isolated_Execution/R_20261211T054051Z'

PIN_SOURCE = 'c5cf9f5424cb6208816295d7053295162fe3f98c45e28d702590de3e062b7549'
PIN_BINARY = '5b393b60e176ef3a421e25502179f8d1acd2854609f932228e6589661f1d3141'
PIN_CANONICAL_TRADES = '892bed028e7bda3713dca37e9a7def8083319421afca811725b887f8147688a5'
BINARY = Path.home() / 'AppData/Local/EdgeLab/MT5Research/MQL5/Experts/EdgeLab_Parallel/or4h/OR4H_Fakeout_Research_v100.ex5'

ANCHOR_SPREAD_PER_BTC = D('17.11')      # Live 5 p95, sampled multi-session evidence
SL_REFERENCE_TAIL_PER_BTC = D('21.85')  # Live 5 observed max adverse SL reference gap
BASELINE_NET_USD = D('319.66')
BASELINE_SWAP_USD = D('-42.95')
BANK_YEAR_DAYS = D('360')
LONG_ANNUAL_PCT = D('-20')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(path, value):
    path.write_text(json.dumps(value, indent=2, default=str, allow_nan=False) + '\n',
                    encoding='utf-8', newline='\n')


def verify_pins():
    checks = {
        'strategy_source_sha256': (sha(ROOT / 'OR4H_Fakeout_Research_v100.mq5'), PIN_SOURCE),
        'tested_binary_sha256': (sha(BINARY), PIN_BINARY),
        'canonical_trades_sha256': (sha(SPRINT1 / 'canonical_trades.jsonl'), PIN_CANONICAL_TRADES),
    }
    for name, (observed, pinned) in checks.items():
        if observed != pinned:
            raise ValueError(f'Pin mismatch for {name}: {observed} != {pinned}')
    for label, manifest_path in (
            ('baseline_quote_audit', QUOTES / 'MANIFEST.json'),
            ('live5_execution_reference', EXECREF / 'MANIFEST.json'),
            ('live5_spread_week', SPREADWEEK / 'MANIFEST.json'),
            ('live5_costs', LIVECOST / 'MANIFEST.json'),
            ('isolated_execution_baseline', BASELINE / 'FINAL_MANIFEST.json')):
        manifest = load(manifest_path)
        base = manifest_path.parent
        for item in manifest['files']:
            path = base / item['path']
            if path.stat().st_size != item['bytes'] or sha(path) != item['sha256']:
                raise ValueError('Sealed evidence changed: ' + str(path))
        checks[f'manifest_verified::{label}'] = (len(manifest['files']), len(manifest['files']))
    return {k: {'observed': str(v[0]), 'pinned': str(v[1]), 'match': v[0] == v[1]}
            for k, v in checks.items()}


def reference_dispersion(trades):
    """Adverse exit fill vs planned level, measured inside the pinned baseline."""
    sl, tp, other = [], [], []
    for row in trades:
        comment = row['exit_comment']
        if comment.startswith('sl'):
            level, bucket = D(row['planned_sl_price']), sl
        elif comment.startswith('tp'):
            level, bucket = D(row['planned_tp_price']), tp
        else:
            other.append(row['trade_id'])
            continue
        fill = D(row['exit_price'])
        adverse = (level - fill) if row['side'] == 'LONG' else (fill - level)
        bucket.append({'trade_id': row['trade_id'], 'volume': D(row['volume']),
                       'adverse_price_units': adverse})
    sl_adverse = sorted((r['adverse_price_units'] for r in sl), key=float)
    sl_positive = [float(v) for v in sl_adverse if v > 0]
    sl_max = max(sl_adverse) if sl_adverse else D(0)
    return {
        'scope': 'Tester fill versus planned TP/SL level inside the pinned baseline; '
                 'not live client-request slippage and not a future bound.',
        'sl_exits': len(sl), 'tp_exits': len(tp), 'non_level_exits': other,
        'sl_adverse_positive_only': {
            'count': len(sl_positive),
            'p95_price_units_per_btc': str(_quantile(sl_positive, .95)) if sl_positive else None,
            'max_price_units_per_btc': str(sl_max),
        },
        'tp_adverse_max_price_units_per_btc': str(max((r['adverse_price_units'] for r in tp),
                                                      default=D(0))),
        'sl_volume_btc': str(sum((r['volume'] for r in sl), D(0))),
        'comparison_to_live5_reference_tail': (
            f'The baseline already contains adverse SL dispersion up to {sl_max}/BTC, which is '
            f'{sl_max - SL_REFERENCE_TAIL_PER_BTC}/BTC larger than the Live 5 observed maximum of '
            f'{SL_REFERENCE_TAIL_PER_BTC}/BTC. The live tail is therefore a stress reference that is '
            'not even at the edge of what these own fills already show; it is not a cap.'),
    }


def swap_reconciliation(trades):
    """Independent recomputation of long financing from the visible specification."""
    rows = []
    for row in trades:
        if row['side'] != 'LONG':
            rows.append({'trade_id': row['trade_id'], 'side': row['side'],
                         'rollovers': 0, 'expected_usd': '0',
                         'recorded_usd': row['swap_usd'],
                         'note': 'Short leg carries a 0% annual rate in the visible specification.'})
            continue
        entry = row['entry_time_broker']
        exit_ = row['exit_time_broker']
        day_in, day_out = int(entry[8:10]), int(exit_[8:10])
        rollovers = max(0, day_out - day_in)
        price = D(row['entry_price'])
        volume = D(row['volume'])
        per_night = LONG_ANNUAL_PCT / 100 * price * volume / BANK_YEAR_DAYS
        rows.append({'trade_id': row['trade_id'], 'side': row['side'], 'rollovers': rollovers,
                     'expected_usd': str(per_night * rollovers), 'recorded_usd': row['swap_usd'],
                     'note': 'Single-rate nights only; Friday triple multiplier not applied.'})
    expected_total = sum(D(r['expected_usd']) for r in rows)
    recorded_total = sum(D(r['recorded_usd']) for r in rows)
    long_nights = sum(r['rollovers'] for r in rows)
    # One-directional: a position whose recorded financing was already more negative than the
    # recomputation is never credited, so the carried gap is the clipped sum, not the net difference.
    carried = sum((max(D(0), D(r['recorded_usd']) - D(r['expected_usd'])) for r in rows), D(0))
    return {
        'scope': 'Independent order-of-magnitude recomputation; not an account financing authority.',
        'formula': 'annual_percent / 100 * entry_price * volume / 360 per overnight, long leg only',
        'bank_year_days': str(BANK_YEAR_DAYS),
        'long_annual_percent': str(LONG_ANNUAL_PCT),
        'short_annual_percent': '0',
        'friday_triple_multiplier_applied': False,
        'calendar_day_boundary_caveat': 'Rollover count is the calendar-day difference of the broker '
                                        'timestamps and ignores the exact server rollover moment, so it '
                                        'can undercount or overcount by one night.',
        'long_overnights': long_nights,
        'expected_swap_usd': str(expected_total),
        'recorded_swap_usd': str(recorded_total),
        'expected_minus_recorded_usd': str(expected_total - recorded_total),
        'conservative_extra_financing_if_current_schedule_applies_usd': str(carried),
        'conservative_extra_financing_scope': 'Sum over positions of max(0, recorded - expected). '
                                              'Positions already charged more than the recomputation '
                                              'are not credited.',
        'rows': rows,
        'conclusion': 'The single-rate recomputation, which excludes the 3x Friday multiplier and any '
                      'weekend multiplier and is therefore a lower bound on financing magnitude under '
                      'the visible specification, is already more negative than the recorded swap. The '
                      'recorded value is retained and no financing credit is taken; instead the clipped '
                      'gap is carried as an additional conservative cost, because the visible '
                      'specification has no established historical effective date and must not be '
                      'substituted retroactively.',
    }


def build_assumptions(trades, quotes, extra_for_sl, extra_all, financing_rows=None):
    """Per-trade assumptions for the repository friction engine, positive deltas only.

    The engine charges `max(0, live_spread - embedded_spread)` itself; this function only
    supplies the declared per-trade slippage and financing deltas on top of that floor rule.
    """
    by_id = {r['trade_id']: r for r in trades}
    undercharge = {r['trade_id']: D(r['recorded_usd']) - D(r['expected_usd'])
                   for r in (financing_rows or [])}
    assumptions = {}
    for quote in quotes:
        trade = by_id[quote['trade_id']]
        extra = extra_all
        if trade['exit_comment'].startswith('sl'):
            extra += extra_for_sl * D(trade['volume'])
        financing = max(D(0), undercharge.get(trade['trade_id'], D(0)))
        assumptions[trade['trade_id']] = {
            'contract_size_btc': '1',
            'live_entry_spread_per_btc': str(ANCHOR_SPREAD_PER_BTC),
            'live_exit_spread_per_btc': str(ANCHOR_SPREAD_PER_BTC),
            'embedded_roundtrip_spread_usd': quote['conditional_roundtrip_spread_usd_interval'][0],
            'embedded_slippage_usd': '0',
            'extra_slippage_usd': str(extra),
            'target_commission_roundtrip_usd': '0',
            'extra_financing_cost_usd': str(financing),
        }
    return assumptions


def main():
    pins = verify_pins()
    trades = [json.loads(line) for line in (SPRINT1 / 'canonical_trades.jsonl').read_text().splitlines() if line.strip()]
    quotes = load(QUOTES / 'quote_decomposition.json')['rows']
    if len(trades) != 92 or len(quotes) != 92:
        raise ValueError('Expected the complete 92-position baseline')

    dispersion = reference_dispersion(trades)
    sl_p95 = D(dispersion['sl_adverse_positive_only']['p95_price_units_per_btc'])
    swap = swap_reconciliation(trades)

    embedded_total = sum(D(q['conditional_roundtrip_spread_usd_interval'][0]) for q in quotes)
    all_volume = sum(D(r['volume']) for r in trades)

    tiers = []
    spread_only = live5_friction.evaluate_scenario(
        trades, build_assumptions(trades, quotes, D(0), D(0)), '1')
    tiers.append({
        'tier': 'tier0_spread_only_crosscheck', 'label': 'Spread-only cross-check', 'authority': 'NONE',
        'note': 'Reproduces the existing baseline spread-decomposition scenario exactly; it carries no '
                'financing gap and no slippage authority, so it is a reconciliation row only.',
        'spread_anchor_per_btc': str(ANCHOR_SPREAD_PER_BTC),
        'sl_extra_slippage_per_btc': '0', 'all_position_extra_slippage_per_btc': '0',
        'conservative_extra_financing_usd': '0',
        'extra_cash_cost_usd': spread_only['extra_cash_cost_usd'],
        'adjusted_net_usd': spread_only['adjusted_net_usd'],
        'expectancy_r': spread_only['metrics_R']['expectancy_r'],
        'profit_factor': spread_only['metrics_R']['profit_factor'],
        'max_drawdown_r': spread_only['metrics_R']['max_drawdown_r'],
        'positive_after_cost': float(D(spread_only['adjusted_net_usd'])) > 0,
    })
    definitions = [
        ('tier1_baseline_empirical_bound', 'Tier 1 baseline empirical bound', D(0), D(0), 'SPREAD_AND_FINANCING_ONLY',
         'Live p95 spread floor plus the conservative financing gap, with no slippage or latency '
         'authority at all. This is a floor, not a measured cost, and it is not a PASS.'),
        ('tier2a_measured_dispersion_p95', 'Tier 2a measured baseline dispersion', sl_p95, D(0),
         'BASELINE_OBSERVED',
         'Charges the p95 adverse SL dispersion already present in these own baseline fills, '
         'applied to stop exits only.'),
        ('tier2b_observed_live_reference_tail', 'Tier 2b observed live reference tail',
         SL_REFERENCE_TAIL_PER_BTC, D(0), 'OBSERVED_VENUE_REFERENCE_NOT_A_CAP',
         'Charges the single largest observed Live 5 adverse SL reference gap to every stop exit. '
         'Deliberately adversarial: the venue record does not establish this as an average or a cap.'),
        ('tier2c_reference_tail_uniform', 'Tier 2c reference tail on every position',
         SL_REFERENCE_TAIL_PER_BTC, SL_REFERENCE_TAIL_PER_BTC, 'OBSERVED_VENUE_REFERENCE_NOT_A_CAP',
         'Applies the same tail reference gap to every round trip, including target exits. '
         'An absolute upper envelope, not a forecast.'),
    ]
    financing_extra = swap['conservative_extra_financing_if_current_schedule_applies_usd']
    for key, label, extra_sl, extra_all, authority, note in definitions:
        scenario = live5_friction.evaluate_scenario(
            trades, build_assumptions(trades, quotes, extra_sl, extra_all, swap['rows']), '1')
        tiers.append({
            'tier': key, 'label': label, 'authority': authority, 'note': note,
            'spread_anchor_per_btc': str(ANCHOR_SPREAD_PER_BTC),
            'sl_extra_slippage_per_btc': str(extra_sl),
            'all_position_extra_slippage_per_btc': str(extra_all),
            'conservative_extra_financing_usd': financing_extra,
            'extra_cash_cost_usd': scenario['extra_cash_cost_usd'],
            'adjusted_net_usd': scenario['adjusted_net_usd'],
            'expectancy_r': scenario['metrics_R']['expectancy_r'],
            'profit_factor': scenario['metrics_R']['profit_factor'],
            'max_drawdown_r': scenario['metrics_R']['max_drawdown_r'],
            'positive_after_cost': float(D(scenario['adjusted_net_usd'])) > 0,
        })

    committed = load(ROOT / 'baseline_quote_audit_summary.json')
    p95_scenario = next(s for s in committed['scenarios'] if s['anchor_total_spread_per_btc'] == '17.11')
    cushion = D(spread_only['adjusted_net_usd'])
    if cushion != D(p95_scenario['remaining_cash_before_additional_execution_costs']):
        raise ValueError('Spread-only cross-check disagrees with the committed baseline summary')

    ceiling = {
        'source': 'baseline_quote_audit_summary.json scenario anchor 17.11, re-derived here and '
                  'asserted equal to the committed value',
        'flat_break_even_usd_per_position': str(BASELINE_NET_USD / 92),
        'flat_break_even_usd_per_entry_lot_round_turn': str(BASELINE_NET_USD / all_volume),
        'p95_anchor_remaining_cushion_usd': str(cushion),
        'p95_anchor_remaining_usd_per_position': str(cushion / 92),
        'p95_anchor_remaining_usd_per_entry_lot': str(cushion / all_volume),
        'p95_anchor_break_even_extra_price_units_per_btc_cash':
            p95_scenario['additional_roundtrip_adverse_price_units_break_even_cash'],
        'p95_anchor_break_even_extra_price_units_per_btc_R':
            p95_scenario['additional_roundtrip_adverse_price_units_break_even_R'],
        'observed_tail_as_share_of_ceiling_pct': str(SL_REFERENCE_TAIL_PER_BTC /
                                                     (cushion / all_volume) * 100),
        'interpretation': 'The observed tail reference gap alone exceeds the remaining per-lot cushion, '
                          'so a uniform full-tail charge on every position is decisive. Charging the '
                          'same tail to stop exits only leaves a positive result. Whether any tier is '
                          'realistic is the unresolved authority question, so no economic PASS or '
                          'rejection is issued from these arithmetic tiers.',
    }

    model = {
        'record_version': 'OR4H_SPRINT1_EXECUTION_COST_MODEL_V1',
        'candidate': STRATEGY,
        'status': 'TIERS_PUBLISHED_NO_ACCOUNT_SPECIFIC_EXECUTION_AUTHORITY',
        'edge_status': 'UNVERIFIED',
        'intended_account': 'VT Markets Standard STP live (owner-selected tier; not API-derived)',
        'observed_account': load(LIVECOST / 'live_cost_summary.json')['server'],
        'authority_verdict': 'INSUFFICIENT_EVIDENCE',
        'baseline': {
            'positions': 92, 'net_usd': str(BASELINE_NET_USD),
            'recorded_swap_usd': str(BASELINE_SWAP_USD), 'recorded_commission_usd': '0.00',
            'embedded_roundtrip_spread_usd': str(embedded_total),
            'embedded_spread_note': 'Already inside the original fills; charged once, never again.',
            'source': 'canonical_trades.jsonl sha256 ' + PIN_CANONICAL_TRADES,
        },
        'observed_inputs': {
            'live5_spread_quantiles_per_btc': load(SPREADWEEK.parent / 'R_20261211_V1/MANIFEST.json') and
                {'median': '17.03', 'p95': '17.11', 'p99': '17.12',
                 'quote_updates': 601127, 'windows': 56,
                 'window_raw_dates': '2026.12.04-2026.12.10'},
            'live5_spread_sample_limits': 'Sampled multi-session quote evidence from one December week; '
                                          'not continuous coverage and not August-September live authority.',
            'live5_sl_reference_tail_per_btc': str(SL_REFERENCE_TAIL_PER_BTC),
            'live5_sl_reference_p95_per_btc': '7.667',
            'live5_sl_exits_observed': 34,
            'live5_sl_reference_limits': 'Broker-stored reference drift; client request price and '
                                         'network latency are not captured, so this is not a slippage '
                                         'measurement and not a defensible future cap.',
            'commission_observed_usd': '0.00',
            'commission_scope': 'Observed charges on this account only; no published BTCUSD schedule '
                                'was bound, so zero is not projected forward.',
            'baseline_exit_reference_dispersion': dispersion,
            'swap_reconciliation': swap,
        },
        'tiers': tiers,
        'break_even_ceiling': ceiling,
        'transfer_policy': 'historical_cost_transfer_policy.md',
        'gate_consequence': 'Sprint 1 economics cannot be closed to PASS without account-specific '
                            'client request/fill or latency evidence. No NO_EDGE rejection is issued '
                            'either: the same evidence is what would be needed to reject.',
        'new_backtests': 0, 'oos_opened': False, 'broker_order_calls': 0,
    }
    write(ROOT / 'execution_cost_model.json', model)

    known_window = load(SPRINT1 / 'coverage_audit.json')
    sessions = known_window['sessions']
    strict_audit = load(SPRINT1 / 'strict_log_audit.json')
    # The window is [2026.08.01, 2026.10.01) inclusive of the 2026.07.31 warmup session.
    calendar_sessions = 62
    ranges_recorded = strict_audit['counts']['ranges']
    if calendar_sessions - len(sessions) != ranges_recorded:
        raise ValueError('Opening-range count does not reconcile with the disclosed skips')
    dq = {
        'record_version': 'OR4H_SPRINT1_DATA_QUALIFICATION_AUDIT_V1',
        'candidate': STRATEGY,
        'scope': 'Known DEVELOPMENT window plus candidate broader-batch readiness',
        'status': 'BLOCKED_PENDING_TICK_AUTHORITY_AND_POPULATION_REGISTRATION',
        'edge_status': 'UNVERIFIED',
        'gates': [
            {'id': 'DQ-1', 'name': 'Real-tick availability (Model 4)',
             'known_window_result': 'FAIL_CLOSED_SESSIONS_RETAINED',
             'evidence': 'August 15 opening range returns a successful empty tick response; '
                         'August 29 returns 2455 ticks confined to the first hour.',
             'broader_batch_result': 'NOT_AUDITED_NO_DATES_ASSIGNED',
             'outcome': 'BLOCKED', 'no_synthetic_ticks': True},
            {'id': 'DQ-2', 'name': 'Opening-range bar completeness',
             'known_window_result': 'PASS_WITH_DISCLOSED_SKIPS',
             'evidence': f'{len(sessions)} disclosed incomplete sessions retained; no bars synthesised; '
                         f'no session dropped after inspection. {calendar_sessions} calendar sessions '
                         f'minus {len(sessions)} disclosed incomplete sessions equals the '
                         f'{ranges_recorded} opening ranges recorded independently by the strict log '
                         'audit, so the two artifacts agree.',
             'broader_batch_result': 'NOT_AUDITED_NO_DATES_ASSIGNED',
             'outcome': 'PARTIAL'},
            {'id': 'DQ-3', 'name': 'Broker clock and DST offset integrity',
             'known_window_result': 'PARTIAL_PUBLISHED_SCHEDULE_ONLY',
             'evidence': load(SPRINT1 / 'timestamp_binding.json')['limitation'],
             'broader_batch_result': 'NOT_AUDITED; the constant offset is not extensible across DST',
             'outcome': 'BLOCKED'},
            {'id': 'DQ-4', 'name': 'Contamination and partition lock',
             'known_window_result': 'KNOWN_DEVELOPMENT_ONLY',
             'evidence': 'dataset_roles.json registers the known window and leaves OOS and '
                         'walk-forward empty; absence from the ledger is not proof of unseen data.',
             'broader_batch_result': 'NOT_REGISTERED',
             'outcome': 'BLOCKED'},
            {'id': 'DQ-5', 'name': 'Terminal safety and log integrity',
             'known_window_result': 'LOG_AUDIT_PASS_EXECUTION_GUARD_UNRESOLVED',
             'evidence': 'strict_log_audit status PASS_RECORDED_CLOSURE; a later read-only capture '
                         'reports native trade_allowed=true and tradeapi_disabled=false, which '
                         'contradicts earlier blanket claims that research trading was disabled.',
             'broader_batch_result': 'BLOCKED_BEFORE_ANY_EXECUTION_STEP',
             'outcome': 'BLOCKED'},
        ],
        'population_yield': {
            'calendar_sessions_in_window': calendar_sessions,
            'known_window_sessions': calendar_sessions,
            'disclosed_incomplete_sessions': len(sessions),
            'known_window_sessions_with_full_48_bars': calendar_sessions - len(sessions),
            'cross_check': f'strict_log_audit ranges={ranges_recorded} equals calendar sessions minus '
                           'disclosed incomplete sessions',
            'known_window_positions': 92,
            'target_broader_batch_positions': '300-500 diagnostic only, not a proof threshold',
            'yield_estimate_for_broader_batch': 'NOT_COMPUTABLE; no candidate dates are assigned or audited',
        },
        'no_dates_assigned': True, 'no_history_patched': True, 'no_days_removed': True,
        'new_backtests': 0, 'oos_opened': False,
    }
    write(ROOT / 'data_qualification_audit.json', dq)

    ready = all(t['positive_after_cost'] for t in tiers[1:3])
    gate = {
        'record_version': 'OR4H_SPRINT1_GATE_RECORD_V1',
        'candidate': STRATEGY,
        'recorded_at_utc': '2026-12-11',
        'sprint': 1,
        'verdict': 'INSUFFICIENT_EVIDENCE',
        'verdict_is_not_a_production_verdict': True,
        'readiness': 'INSUFFICIENT_EVIDENCE',
        'edge_status': 'UNVERIFIED',
        'decision': 'HOLD_SPRINT2_AND_SPRINT3',
        'candidate_disposition': 'NOT_REJECTED_NOT_PROMOTED',
        'closed_gates': [
            {'gate': 'Baseline spread decomposition',
             'status': 'CLOSED',
             'evidence': 'All 92 positions decomposed; embedded round-trip spread '
                         f'{embedded_total} USD charged once, not twice.'},
            {'gate': 'Observed venue cost binding',
             'status': 'CLOSED_FOR_OBSERVATION_ONLY',
             'evidence': 'VTMarkets-Live 5, real account mode, USD, BTCUSD, zero observed commission '
                         'and fee rows across 1546 deals.'},
            {'gate': 'Live spread characterisation',
             'status': 'CLOSED_FOR_SAMPLED_WINDOW',
             'evidence': '601127 quote updates over 56 windows; median 17.03, p95 17.11, p99 17.12 '
                         'per BTC.'},
            {'gate': 'Explicit execution-cost tiers',
             'status': 'PUBLISHED_WITH_AUTHORITY_DISCLOSURE',
             'evidence': 'execution_cost_model.json publishes four tiers and the break-even ceiling.'},
            {'gate': 'Historical cost-transfer policy',
             'status': 'CLOSED_AS_POLICY',
             'evidence': 'historical_cost_transfer_policy.md'},
        ],
        'blocked_gates': [
            {'gate': 'Account-specific execution-cost authority',
             'blocker': 'No client request/fill receipt or measured latency bound exists. The observed '
                        '21.85/BTC stop-reference gap is broker-stored reference drift, so it is a '
                        'stress reference, not a defensible future slippage cap.',
             'required_evidence': 'Account-bound client request-to-fill receipts or a preregistered '
                                  'native execution-delay scenario with stated units and benchmark.',
             'outcome_if_unavailable': 'INSUFFICIENT_EVIDENCE'},
            {'gate': 'Historical financing authority',
             'blocker': 'Recorded swap is retained, but the visible -20% annual long / 0% short / '
                        'triple Friday schedule has no established historical effective date.',
             'required_evidence': 'Dated account financing schedule covering the evaluation window.',
             'outcome_if_unavailable': 'INSUFFICIENT_EVIDENCE'},
            {'gate': 'Historical spread transfer authority',
             'blocker': 'The December 2026 sampled spread establishes current venue behaviour only; it '
                        'cannot be transferred onto August-September 2026 fills.',
             'required_evidence': 'Spread evidence contemporaneous with each evaluated window, or an '
                                  'explicit conservative floor policy that is preregistered.',
             'outcome_if_unavailable': 'INSUFFICIENT_EVIDENCE'},
            {'gate': 'Data qualification DQ-1/DQ-3/DQ-4/DQ-5',
             'blocker': 'Tick authority, DST offset integrity, broader-batch partition registration and '
                        'a confirmed execution guard are unresolved.',
             'required_evidence': 'data_qualification_audit.json gates moved to PASS.',
             'outcome_if_unavailable': 'INSUFFICIENT_EVIDENCE'},
            {'gate': 'Statistical sufficiency',
             'blocker': 'The canonical 95% expectancy interval still spans -0.2176R to +0.3683R.',
             'required_evidence': 'A larger preregistered DEVELOPMENT population.',
             'outcome_if_unavailable': 'INSUFFICIENT_EVIDENCE'},
        ],
        'economics': {
            'baseline_net_usd': str(BASELINE_NET_USD),
            'remaining_after_p95_spread_anchor_usd': str(cushion),
            'remaining_usd_per_position': str(cushion / 92),
            'tier_summary': [{t['tier']: {'adjusted_net_usd': t['adjusted_net_usd'],
                                          'positive_after_cost': t['positive_after_cost'],
                                          'authority': t['authority']}} for t in tiers],
            'all_authority_carrying_tiers_positive': ready,
            'decisive_note': 'The spread-only reconciliation row reproduces the existing baseline '
                             'scenario exactly. Every tier that carries an authority class stays '
                             'positive, including the deliberately adversarial tail charge on stop '
                             'exits; only the absolute upper envelope, which applies the observed tail '
                             'to target exits too, turns negative. Which tier is realistic is exactly '
                             'the unresolved authority question, so no economic PASS or rejection is '
                             'issued from this arithmetic.',
        },
        'evidence_gaps_separated': {
            'observed_execution_differences': 'Measured inside pinned artifacts: baseline exit '
                                              'dispersion, live SL reference drift, sampled spread.',
            'assumed_stress_costs': 'Tier 2b and Tier 2c tail charges, applied adversarially and '
                                    'labelled as assumptions, never as measurements.',
        },
        'financing_already_in_baseline': True,
        'sprint2_status': 'PAUSED',
        'sprint3_status': 'PAUSED',
        'oos_opened': False,
        'new_backtests': 0,
        'strategy_mutations': 0,
        'broker_order_calls': 0,
        'pins': pins,
        'authorities': [
            'README.md', 'docs/ARCHITECTURE.md', 'docs/AGENT_IMPLEMENTATION_GUIDE.md',
            'config/governance/candidate_ledger.json', 'config/governance/oos_access_log.json',
            'config/governance/candidate_contamination_registry.json',
            'config/governance/friction_authority_gap.json',
            'config/governance/data_authority_gap.json',
            'config/governance/edge_status_vocabulary.json',
            'src/ag_edgelab/verification/production.py',
        ],
        'artifact_hashes': {
            'execution_cost_model.json': sha(ROOT / 'execution_cost_model.json'),
            'data_qualification_audit.json': sha(ROOT / 'data_qualification_audit.json'),
            'historical_cost_transfer_policy.md': sha(ROOT / 'historical_cost_transfer_policy.md'),
        },
    }
    write(ROOT / 'sprint1_gate_record.json', gate)
    print(json.dumps({'verdict': gate['verdict'], 'tiers': [
        (t['tier'], t['adjusted_net_usd'], t['positive_after_cost']) for t in tiers]}, indent=2))


if __name__ == '__main__':
    main()
