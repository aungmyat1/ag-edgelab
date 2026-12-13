"""Evidence-bound normalized ingestion. No tester, broker or OOS operations."""
from __future__ import annotations

import argparse
from contextlib import closing
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT/'config/research/strategy_journal_schema.sql'
VERSION = 'P1491_M5_RSI_RECOVERY_MARKET_R2'
TABLES = ('backtest_runs', 'evidence_artifacts', 'signal_events', 'entry_attempts',
          'trades', 'deal_events', 'trade_management_events', 'import_issues')


def js(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def number(value):
    if value is None:
        return None
    result = float(value)
    if not math.isfinite(result):
        raise ValueError('Nonfinite evidence number')
    return result


def side(value):
    try:
        return {'BUY': 'LONG', 'SELL': 'SHORT'}[str(value).upper()]
    except KeyError:
        raise ValueError(f'Unrecognized side: {value!r}') from None


def timestamp(value):
    if value is None:
        return None
    if not re.fullmatch(r'\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d', value):
        raise ValueError('Unsupported broker-server timestamp: '+value)
    return value[:10].replace('.', '-')+'T'+value[11:]


def text(path):
    raw = Path(path).read_bytes()
    return raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')


def put(db, table, row):
    """Idempotent insert; conflicting identities never REPLACE/cascade existing rows."""
    key = next(iter(row))
    old = db.execute(f'SELECT {",".join(row)} FROM {table} WHERE {key}=?', (row[key],)).fetchone()
    values = tuple(row.values())
    if old is not None:
        if tuple(old) != values:
            raise ValueError(f'Conflicting immutable {table}: {row[key]}')
        return
    db.execute(f'INSERT INTO {table}({",".join(row)}) VALUES({",".join("?" for _ in row)})', values)


def initialize(db):
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript(SCHEMA.read_text(encoding='utf-8'))
    with db:
        put(db, 'journal_meta', {'key': 'schema_version', 'value': '2'})


def verify_bundle(bundle, expected):
    bundle = Path(bundle).resolve()
    manifest_path = bundle/'FINAL_MANIFEST.json'
    if not expected or sha(manifest_path) != expected:
        raise ValueError('Missing or mismatched trusted manifest SHA-256')
    manifest = json.loads(text(manifest_path))
    names = set()
    for item in manifest['files']:
        p = (bundle/item['path']).resolve()
        if not p.is_relative_to(bundle) or p == manifest_path or item['path'] in names:
            raise ValueError('Unsafe/duplicate/self-referential artifact path')
        names.add(item['path'])
        if p.stat().st_size != item['bytes'] or sha(p) != item['sha256']:
            raise ValueError('Artifact integrity failure: '+str(p))
    required = {'result.json', 'prelaunch.json', 'research_full_0.log', 'research_full_2.log',
                'native_deal_events_from_agent_log.json'}
    if not required <= names:
        raise ValueError('Required input not covered by manifest')
    return bundle, manifest


def parse_log(log):
    structured, deals, management, refs = [], {}, [], []
    lines = log.splitlines()
    close = re.compile(r'market (buy|sell) ([\d.]+) BTCUSD, close #(\d+)')
    trigger = re.compile(r'(stop loss|take profit) triggered #(\d+) (buy|sell) ([\d.]+) BTCUSD ([\d.]+)')
    modified = re.compile(r'position modified \[#(\d+) (buy|sell) ([\d.]+) BTCUSD ([\d.]+) sl: ([\d.]+) tp: ([\d.]+)\]')
    for index, line in enumerate(lines, 1):
        tm = re.search(r'\b(2026\.\d\d\.\d\d \d\d:\d\d:\d\d)\s{2,}', line)
        ts = timestamp(tm[1]) if tm else None
        if 'P1489_OBS ' in line:
            structured.append((index, json.loads(line.split('P1489_OBS ', 1)[1])))
        m = modified.search(line)
        if m:
            pos, direction, volume, entry, sl, tp = m.groups()
            refs.append((pos, side(direction), Decimal(entry), ts))
            management.append({'line': index, 'pos': pos, 'ts': ts, 'kind': 'SL_MODIFIED',
                               'new_sl': number(sl), 'new_tp': number(tp), 'remaining': number(volume)})
        t = trigger.search(line)
        if t:
            refs.append((t[2], side(t[3]), Decimal(t[5]), ts))
        d = re.search(r'deal #(\d+) (buy|sell) ([\d.]+) BTCUSD at ([\d.]+) done \(based on order #(\d+)\)', line)
        if not d:
            continue
        did, direction, volume, price, order = d.groups()
        if did in deals:
            raise ValueError('Duplicate native deal ID')
        event = {'deal': did, 'side': side(direction), 'volume': number(volume), 'price': number(price),
                 'price_decimal': Decimal(price), 'order': order, 'ts': ts, 'line': index, 'raw': line,
                 'position_ref': None, 'exit_reason': None, 'sl': None, 'tp': None}
        previous = lines[index-2] if index > 1 else ''
        previous_tm = re.search(r'\b(2026\.\d\d\.\d\d \d\d:\d\d:\d\d)\s{2,}', previous)
        same_time = previous_tm and timestamp(previous_tm[1]) == ts
        c, t = close.search(previous), trigger.search(previous)
        if same_time and c and side(c[1]) == event['side'] and Decimal(c[2]) == Decimal(volume):
            event.update(position_ref=c[3], exit_reason='MARKET_CLOSE')
        elif same_time and t and re.search(r'\[#'+re.escape(order)+r' (?:buy|sell) ', previous):
            event.update(position_ref=t[2], exit_reason='SL' if t[1]=='stop loss' else 'TP')
        opening = re.search(r'market (buy|sell) ([\d.]+) BTCUSD sl: ([\d.]+) tp: ([\d.]+)', previous)
        if same_time and opening and side(opening[1]) == event['side'] and Decimal(opening[2]) == Decimal(volume):
            event.update(sl=number(opening[3]), tp=number(opening[4]))
        deals[did] = event
    return structured, deals, management, refs


def row_fingerprint(db, run):
    rows = {}
    rows['strategy_versions'] = [tuple(r) for r in db.execute(
        'SELECT s.* FROM strategy_versions s JOIN backtest_runs r USING(strategy_version_id) WHERE r.run_id=?', (run,))]
    for table in TABLES:
        rows[table] = [tuple(r) for r in db.execute(f'SELECT * FROM {table} WHERE run_id=? ORDER BY 1', (run,))]
    return hashlib.sha256(js(rows).encode()).hexdigest(), {t: len(r) for t, r in rows.items()}


def ingest_bundle(bundle_dir, db_path, expected_manifest_sha256):
    bundle, manifest = verify_bundle(bundle_dir, expected_manifest_sha256)
    result = json.loads(text(bundle/'result.json'))
    pre = json.loads(text(bundle/'prelaunch.json'))
    run = result['run_id']
    if pre['run_id'] != run or manifest['run_id'] != run or result['edge_status'] != 'UNVERIFIED':
        raise ValueError('Run identity/verdict mismatch')
    if result['symbol'] != 'BTCUSD' or result['period'] != 'M5':
        raise ValueError('Unsupported adapter instrument/timeframe')
    native = text(bundle/'research_full_0.log')
    lev_match = re.fullmatch(r'1:(\d+)', result['leverage_applied'])
    if not lev_match or 'BTCUSD,M5 (VTMarkets-Demo): testing of' not in native or 'generating based on real ticks' not in native:
        raise ValueError('Native environment binding mismatch')
    header = re.search(r'initial deposit ([\d.]+) USD, leverage 1:(\d+)', native)
    final = re.search(r'final balance ([\d.]+) USD', native)
    if not header or not final or header[2]!=lev_match[1] or Decimal(header[1])!=Decimal(result['deposit_reported_usd']) or Decimal(final[1])!=Decimal(result['final_balance_reported_usd']):
        raise ValueError('Native deposit/final balance/leverage mismatch')
    payload = json.loads(text(bundle/'native_deal_events_from_agent_log.json'))
    if payload['source_sha256'] != sha(bundle/'research_full_2.log'):
        raise ValueError('Deal extraction source hash mismatch')
    structured, deals, mods, refs = parse_log(text(bundle/'research_full_2.log'))
    exported = {str(d['deal']): d for d in payload['deals']}
    if set(exported) != set(deals):
        raise ValueError('Native deal population mismatch')
    for did, event in deals.items():
        e = exported[did]
        if side(e['side']) != event['side'] or Decimal(e['price']) != event['price_decimal'] or number(e['volume']) != event['volume']:
            raise ValueError('Native deal extraction mismatch')
    signals, attempts = {}, {}
    for line, event in structured:
        if event['type'] == 'signal':
            sid = str(event['signal'])
            if sid in signals:
                raise ValueError('Duplicate structured signal')
            side(event['side'])
            signals[sid] = (line, event)
        elif event['type'] == 'attempt':
            aid = str(event['attempt'])
            if aid in attempts or not isinstance(event.get('returned'), bool):
                raise ValueError('Duplicate attempt or unknown acceptance')
            side(event['side'])
            attempts[aid] = (line, event)
    for _, event in attempts.values():
        if str(event['signal']) not in signals:
            raise ValueError('Orphan attempt')
    accepted = {str(e['deal']): (line, e) for line, e in attempts.values() if e['returned']}
    if len(accepted) != sum(e['returned'] for _, e in attempts.values()):
        raise ValueError('Duplicate accepted entry deal')
    for did, (_, e) in accepted.items():
        if e['retcode'] not in (10009, 10010, 10008) or did not in deals or str(e['order']) != deals[did]['order']:
            raise ValueError('Accepted request lacks matching native entry')
    for field, count in [('signals', len(signals)), ('attempts', len(attempts)),
                         ('accepted_entry_count_agent_log', len(accepted)), ('native_trading_deal_lines', len(deals))]:
        if field in result and result[field] != count:
            raise ValueError('Recorded population count differs: '+field)
    # Position IDs come from explicit native open-price/side references, never ticket-number guesses.
    position_map = {}
    for pos, direction, price, ts in refs:
        matches = [did for did in accepted if deals[did]['side']==direction and deals[did]['price_decimal']==price and deals[did]['ts']<=ts]
        if len(matches) == 1:
            if pos in position_map and position_map[pos] != matches[0]:
                raise ValueError('Contradictory native position binding')
            position_map[pos] = matches[0]
    if len(set(position_map.values())) != len(position_map):
        raise ValueError('Position identity changed; explicit reconciliation required')
    producer = hashlib.sha256(Path(__file__).read_bytes()+SCHEMA.read_bytes()).hexdigest()
    with closing(sqlite3.connect(db_path)) as db:
        initialize(db)
        old = db.execute('SELECT manifest_sha256,producer_sha256,rows_sha256,counts_json FROM ingestion_receipts WHERE run_id=?', (run,)).fetchone()
        if old:
            fingerprint, counts = row_fingerprint(db, run)
            if tuple(old) != (expected_manifest_sha256, producer, fingerprint, js(counts)):
                raise ValueError('Conflicting import or modified normalized rows; no replacement permitted')
            return {'run_id': run, 'counts': counts, 'idempotent': True}
        with db:
            snapshots = {}
            covered = {x['path']: x for x in manifest['files']}
            for item in pre['inputs']:
                name = Path(item['snapshot_path']).name
                if name not in covered or sha(bundle/name) != item['sha256']:
                    raise ValueError('Input snapshot binding mismatch')
                snapshots[Path(name).suffix] = (item['source_path'], item['sha256'], str(bundle/name))
            if not {'.mq5','.ex5','.set','.ini'} <= set(snapshots):
                raise ValueError('Incomplete strategy artifact identity')
            parameters = dict(line.split('=',1) for line in text(Path(snapshots['.set'][2])).splitlines() if '=' in line and not line.startswith(';'))
            put(db,'strategy_versions',dict(strategy_version_id=VERSION,strategy_family='PIVOT_RSI_RECOVERY',version_tag='v1.491-r2',
                governance_status='EXPLORATORY_UNVERIFIED',source_path=snapshots['.mq5'][0],source_sha256=snapshots['.mq5'][1],
                binary_path=snapshots['.ex5'][0],binary_sha256=snapshots['.ex5'][1],preset_path=snapshots['.set'][0],preset_sha256=snapshots['.set'][1],
                rules_json=js({'parameter_snapshot':parameters,'rule_identity_basis':'pinned source, helper, binary and preset; no rule reinterpretation'}),
                notes_json=js({'status':'NON_PROMOTABLE','helper_pins':[{'name':Path(x['source_path']).name,'sha256':x['sha256']} for x in pre['inputs'] if x['source_path'].endswith('.mqh')]})))
            lev = re.fullmatch(r'1:(\d+)',result['leverage_applied'])
            if not lev:
                raise ValueError('Unrecognized leverage encoding')
            # Exact current producer field names, not defaults from the run ID or filename.
            dates = result['window_server']
            if len(dates)!=2 or not re.fullmatch(r'\d{4}\.\d\d\.\d\d 00:00',dates[0]) or not re.fullmatch(r'\d{4}\.\d\d\.\d\d 00:00 exclusive',dates[1]):
                raise ValueError('Unsupported window encoding; no midnight default permitted')
            window = [x[:10].replace('.','-')+'T00:00:00' for x in dates]
            put(db,'backtest_runs',dict(run_id=run,strategy_version_id=VERSION,run_class='EXPLORATORY_DEV',data_exposure_tag='EXPOSED_DEV',
                edge_verdict='UNVERIFIED',verification_stage=result['verification_stage'],broker_server='VTMarkets-Demo',symbol=result['symbol'],
                timeframe=result['period'],modeling_mode=result['model_applied'],date_from=window[0],date_to=window[1],
                initial_deposit=number(result['deposit_reported_usd']),final_balance=number(result['final_balance_reported_usd']),
                net_profit=number(result['net_profit_reported_usd']),profit_factor=number(result['profit_factor_native_rounded']),
                max_balance_dd_abs=number(result['max_balance_drawdown_native_ui']['amount']),max_balance_dd_pct=number(result['max_balance_drawdown_native_ui']['percent']),
                max_equity_dd_abs=number(result['max_equity_drawdown_native_ui']['amount']),max_equity_dd_pct=number(result['max_equity_drawdown_native_ui']['percent']),
                applied_leverage=int(lev[1]),clock_authority_status='UNVERIFIED_ASSUMPTION',cost_authority_status='UNVERIFIED_ASSUMPTION',
                margin_authority_status='UNVERIFIED_ASSUMPTION',bundle_root_path=str(bundle),manifest_sha256=expected_manifest_sha256,
                notes_json=js({'raw_result':result,'executed_utc':'not available; run ID is preparation identity, not execution time',
                               'no_opportunity_windows':'not observed; no NY/session/regime reconstruction','trade_economics':'not available; do not distribute run P/L across positions'}),executed_utc=None))
            for item in manifest['files']:
                put(db,'evidence_artifacts',dict(artifact_id=run+':FILE:'+item['path'],run_id=run,path=str(bundle/item['path']),sha256=item['sha256'],byte_size=item['bytes'],role='PINNED_BUNDLE_MEMBER'))
            for sid, (line, e) in signals.items():
                children = [a for _, a in attempts.values() if str(a['signal'])==sid]
                decision = 'ACCEPTED' if any(a['returned'] for a in children) else 'REJECTED' if children else 'UNRESOLVED'
                last = children[-1] if children else {}
                put(db,'signal_events',dict(signal_id=run+':SIG:'+sid,run_id=run,bar_open_ts=timestamp(e['bar_server']),bar_close_ts=None,
                    side=side(e['side']),trigger_type='P1491_RSI_RECOVERY_PIVOT_RECLAIM',confirmation_json=js(e),
                    planned_entry=number(e['entry']),planned_sl=number(e['stop']),planned_tp=number(e['tp']),
                    sl_distance_price=abs(number(e['entry'])-number(e['stop'])),spread_to_sl_pct=number(last.get('spread_to_stop_pct')),
                    planned_lots=number(last.get('lots')) if last.get('risk_passed') else None,decision=decision,
                    rejection_reason=last.get('reason') if decision=='REJECTED' else None,source_line=line,
                    provenance_json=js({'source':'research_full_2.log','bar_time':'logged opening time, not close time','point_size':'not available'})))
            for aid,(line,e) in attempts.items():
                put(db,'entry_attempts',dict(attempt_id=run+':ATT:'+aid,run_id=run,signal_id=run+':SIG:'+str(e['signal']),event_ts=timestamp(e['server']),
                    side=side(e['side']),decision='ACCEPTED' if e['returned'] else 'REJECTED',reason=e['reason'],request_called=int(e['request_called']),
                    retcode=e['retcode'] if e['request_called'] else None,broker_order_id=str(e['order']) if e['request_called'] else None,
                    broker_deal_id=str(e['deal']) if e['returned'] else None,planned_entry=number(e['entry']),planned_sl=number(e['stop']),planned_tp=number(e['tp']),
                    planned_lots=number(e['lots']) if e['risk_passed'] else None,spread_to_sl_pct=number(e['spread_to_stop_pct']),
                    margin_required=number(e['margin_required']) if e['margin_called'] else None,source_line=line,raw_json=js(e)))
            reverse = {did:pos for pos,did in position_map.items()}
            for did,(_,e) in accepted.items():
                d = deals[did]
                put(db,'trades',dict(trade_id=run+':TRADE:'+did,run_id=run,signal_id=run+':SIG:'+str(e['signal']),broker_position_id=reverse.get(did),
                    broker_entry_order_id=d['order'],broker_entry_deal_id=did,side=d['side'],entry_ts=d['ts'],entry_price=d['price'],
                    initial_sl=d['sl'],initial_tp=d['tp'],initial_lots=d['volume'],remaining_lots=d['volume'],
                    provenance_json=js({'entry':'native deal-done line','initial_stops':'adjacent same-time/side/volume native market request',
                    'position_binding':'unique explicit native position open-price/side reference, not assumed order=ticket',
                    'money_and_R':'not available; NULL'})))
            remaining = {did:Decimal(str(deals[did]['volume'])) for did in accepted}
            exits = {did:[] for did in accepted}
            for did,d in deals.items():
                entry = did in accepted
                linked = did if entry else position_map.get(d['position_ref'])
                tid = run+':TRADE:'+linked if linked else None
                put(db,'deal_events',dict(deal_event_id=run+':DEAL:'+did,run_id=run,trade_id=tid,broker_deal_id=did,broker_order_id=d['order'],
                    broker_position_ref=d['position_ref'] or (reverse.get(did) if entry else None),event_ts=d['ts'],side=d['side'],entry_flag='ENTRY' if entry else 'EXIT',
                    price=d['price'],volume=d['volume'],source_line=d['line'],link_status='NATIVE_EVIDENCE_LINKED' if linked else 'UNRESOLVED_POSITION_LINK',raw_line=d['raw']))
                if entry:
                    continue
                left = None
                if linked:
                    if d['side']==deals[linked]['side']:
                        raise ValueError('Exit side inconsistent with entry')
                    remaining[linked] -= Decimal(str(d['volume']))
                    if remaining[linked] < 0:
                        raise ValueError('Exit volume exceeds entry')
                    left = float(remaining[linked]);exits[linked].append(d)
                kind = 'PARTIAL_CLOSE' if left is not None and left>0 else 'FINAL_EXIT' if left==0 else 'EXIT_UNRESOLVED'
                put(db,'trade_management_events',dict(mgmt_event_id=run+':EXIT:'+did,run_id=run,trade_id=tid,broker_position_ref=d['position_ref'],event_ts=d['ts'],
                    event_type=kind,broker_deal_id=did,closed_lots=d['volume'],remaining_lots=left,realized_pnl_delta=None,
                    trigger_reason=d['exit_reason'],source_line=d['line'],provenance_json=js({'source':'native adjacent close/trigger and deal-done','economics':'not available'})))
            for did,ds in exits.items():
                if ds:
                    avg = sum(Decimal(str(x['price']))*Decimal(str(x['volume'])) for x in ds)/sum(Decimal(str(x['volume'])) for x in ds)
                    db.execute('UPDATE trades SET remaining_lots=?,avg_exit_price=?,exit_ts=?,exit_reason=? WHERE trade_id=?',
                               (float(remaining[did]),float(avg),ds[-1]['ts'] if remaining[did]==0 else None,ds[-1]['exit_reason'] if remaining[did]==0 else None,run+':TRADE:'+did))
            last_stops = {}
            for m in mods:
                linked = position_map.get(m['pos']);tid = run+':TRADE:'+linked if linked else None
                old = last_stops.get(m['pos'],deals[linked]['sl'] if linked else None)
                tightening = old is not None and linked and (m['new_sl']>old if deals[linked]['side']=='LONG' else m['new_sl']<old)
                put(db,'trade_management_events',dict(mgmt_event_id=run+':MOD:'+str(m['line']),run_id=run,trade_id=tid,broker_position_ref=m['pos'],event_ts=m['ts'],
                    event_type='SL_TIGHTENED' if tightening else 'SL_MODIFIED',old_sl=old,new_sl=m['new_sl'],new_tp=m['new_tp'],remaining_lots=m['remaining'],
                    realized_pnl_delta=None,source_line=m['line'],provenance_json=js({'source':'native position modified line','BE_vs_trail':'not inferred from price alone'})))
                last_stops[m['pos']]=m['new_sl']
            for code, details in [('TRADE_ECONOMICS_NOT_AVAILABLE','No native per-deal P/L, commission or swap; all NULL'),
                                  ('CLOCK_COST_MARGIN_UNVERIFIED',result['assumptions']),
                                  ('OPPORTUNITY_WINDOWS_NOT_OBSERVED','No fabricated sessions or range observations'),
                                  ('NATIVE_REPORT_EXPORT_UNAVAILABLE',result['native_xlsx_html_export'])]:
                put(db,'import_issues',dict(issue_id=run+':ISSUE:'+code,run_id=run,code=code,details_json=js(details)))
            fingerprint, counts = row_fingerprint(db,run)
            put(db,'ingestion_receipts',dict(run_id=run,manifest_sha256=expected_manifest_sha256,producer_sha256=producer,rows_sha256=fingerprint,counts_json=js(counts)))
            if db.execute('PRAGMA foreign_key_check').fetchall():
                raise ValueError('Foreign-key integrity failure')
        return {'run_id':run,'counts':counts,'idempotent':False}


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle-dir',type=Path,required=True)
    p.add_argument('--db-path',type=Path,required=True)
    p.add_argument('--manifest-sha256',required=True)
    args=p.parse_args()
    print(js(ingest_bundle(args.bundle_dir,args.db_path,args.manifest_sha256)))
