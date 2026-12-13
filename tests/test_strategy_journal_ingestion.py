"""Synthetic sealed evidence exercises import integrity, lifecycle linking and NULL economics."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys

import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import ingest_p1491_exploratory as importer
import rebuild_strategy_database as rebuilder


def seal(bundle, run):
    files=[{'path':p.name,'sha256':importer.sha(p),'bytes':p.stat().st_size}
           for p in sorted(bundle.iterdir()) if p.name!='FINAL_MANIFEST.json']
    (bundle/'FINAL_MANIFEST.json').write_text(json.dumps({'run_id':run,'files':files}))
    return importer.sha(bundle/'FINAL_MANIFEST.json')


def fixture(tmp_path, run='UNIT_P1491_1'):
    b=tmp_path/run;b.mkdir()
    inputs=[]
    for name, data in [('source.mq5',b'// synthetic fixture, never compiled'),('binary.ex5',b'fixture'),
                       ('inputs.set',b'InpRiskPct=0.5\n'),('test.ini',b'[Tester]\nSymbol=BTCUSD\n')]:
        p=b/name;p.write_bytes(data)
        inputs.append({'source_path':'FIXTURE/'+name,'snapshot_path':name,'sha256':importer.sha(p),'bytes':len(data)})
    (b/'prelaunch.json').write_text(json.dumps({'run_id':run,'inputs':inputs}))
    lines=[]
    def line(ts, body):
        lines.append('CS\t0\t22:00:00.000\tTrade\t'+ts+'   '+body)
    def event(e):
        line(e.get('server',e.get('bar_server','2026.08.01 12:00:00')),'P1489_OBS '+json.dumps(e))
    def signal(n, direction, entry, sl, tp):
        event(dict(type='signal',signal=n,bar_server='2026.08.01 12:00:00',side=direction,entry=str(entry),stop=str(sl),tp=str(tp)))
    def attempt(n, accepted, direction, entry, sl, tp, order, volume):
        event(dict(type='attempt',attempt=n,signal=n,server='2026.08.01 12:05:00',side=direction,
                   entry=str(entry),stop=str(sl),tp=str(tp),lots=str(volume),risk_passed=accepted,
                   margin_called=accepted,margin_required='5' if accepted else '0',spread_to_stop_pct='5',
                   request_called=accepted,retcode=10009 if accepted else 0,order=order,deal=order,
                   returned=accepted,reason='RETURN_TRUE' if accepted else 'SPREAD_TO_STOP'))
    signal(1,'BUY',100,90,120)
    line('2026.08.01 12:05:00','market buy 0.12 BTCUSD sl: 90 tp: 120 (100 / 100)')
    line('2026.08.01 12:05:00','deal #2 buy 0.12 BTCUSD at 100 done (based on order #2)')
    attempt(1,True,'BUY',100,90,120,2,.12)
    line('2026.08.01 12:06:00','market sell 0.06 BTCUSD, close #2 (102 / 102)')
    line('2026.08.01 12:06:00','deal #3 sell 0.06 BTCUSD at 102 done (based on order #3)')
    line('2026.08.01 12:06:00','position modified [#2 buy 0.06 BTCUSD 100 sl: 100 tp: 120]')
    line('2026.08.01 12:07:00','stop loss triggered #2 buy 0.06 BTCUSD 100 sl: 100 tp: 120 [#4 sell 0.06 BTCUSD at 100]')
    line('2026.08.01 12:07:00','deal #4 sell 0.06 BTCUSD at 100 done (based on order #4)')
    signal(2,'SELL',110,115,100);attempt(2,False,'SELL',110,115,100,0,0)
    signal(3,'SELL',120,130,100)
    line('2026.08.01 12:05:00','market sell 0.2 BTCUSD sl: 130 tp: 100 (120 / 120)')
    line('2026.08.01 12:05:00','deal #5 sell 0.2 BTCUSD at 120 done (based on order #5)')
    attempt(3,True,'SELL',120,130,100,5,.2)
    line('2026.08.01 12:08:00','stop loss triggered #5 sell 0.2 BTCUSD 120 sl: 130 tp: 100 [#6 buy 0.2 BTCUSD at 130]')
    line('2026.08.01 12:08:00','deal #6 buy 0.2 BTCUSD at 130 done (based on order #6)')
    (b/'research_full_2.log').write_bytes(('\n'.join(lines)+'\n').encode('utf-16'))
    native='BTCUSD,M5 (VTMarkets-Demo): testing of Experts\\fixture.ex5\ninitial deposit 10000.00 USD, leverage 1:500\ngenerating based on real ticks\nfinal balance 9987.66 USD\n'
    (b/'research_full_0.log').write_bytes(native.encode('utf-16'))
    deal_rows=[dict(deal=n,side=s,volume=v,price=p) for n,s,v,p in
               [(2,'buy','0.12','100'),(3,'sell','0.06','102'),(4,'sell','0.06','100'),(5,'sell','0.2','120'),(6,'buy','0.2','130')]]
    (b/'native_deal_events_from_agent_log.json').write_text(json.dumps({'source_sha256':importer.sha(b/'research_full_2.log'),'deals':deal_rows}))
    result=dict(run_id=run,edge_status='UNVERIFIED',symbol='BTCUSD',period='M5',signals=3,attempts=3,
                accepted_entry_count_agent_log=2,native_trading_deal_lines=5,verification_stage='UNIT_SYNTHETIC',
                leverage_applied='1:500',window_server=['2026.08.01 00:00','2026.10.01 00:00 exclusive'],
                model_applied='Every tick based on real ticks',deposit_reported_usd='10000.00',final_balance_reported_usd='9987.66',
                net_profit_reported_usd='-12.34',profit_factor_native_rounded='0.34',
                max_balance_drawdown_native_ui={'amount':'20','percent':'0.20'},
                max_equity_drawdown_native_ui={'amount':'25','percent':'0.25'},assumptions=['UNIT_FIXTURE_NOT_BROKER_FACT'],native_xlsx_html_export='not available')
    (b/'result.json').write_text(json.dumps(result))
    return b,seal(b,run)


def read(db, sql, params=()):
    with closing(sqlite3.connect(db)) as c:
        return c.execute(sql,params).fetchall()


def test_metrics_lifecycle_nulls_and_no_join_fanout(tmp_path):
    b,pin=fixture(tmp_path);db=tmp_path/'db.sqlite3';importer.ingest_bundle(b,db,pin)
    assert read(db,'select net_profit,profit_factor,applied_leverage,executed_utc from backtest_runs')==[(-12.34,.34,500,None)]
    assert read(db,'select total_signals,accepted_signals,rejected_signals,executed_trades,sum_trade_net_pnl from v_run_funnel')==[(3,2,1,2,None)]
    assert read(db,'select count(*) from trades where net_pnl is null and commission is null and swap is null and realized_r is null')==[(2,)]
    assert read(db,'select partial_events,linked_partial_events,events_with_pnl,known_pnl_delta from v_partial_close_impact')==[(1,1,0,None)]
    assert read(db,'select remaining_lots from trades')==[(0.0,),(0.0,)]
    assert read(db,'select count(*) from opportunity_windows')==[(0,)]
    assert read(db,'select planned_lots,retcode,margin_required from entry_attempts where decision="REJECTED"')==[(None,None,None)]


def test_reimport_is_exactly_idempotent(tmp_path):
    b,pin=fixture(tmp_path);db=tmp_path/'db.sqlite3';first=importer.ingest_bundle(b,db,pin)
    before=read(db,'select * from trade_management_events order by mgmt_event_id')
    second=importer.ingest_bundle(b,db,pin)
    assert second['idempotent'] and first['counts']==second['counts']
    assert read(db,'select * from trade_management_events order by mgmt_event_id')==before


def test_corrupt_artifact_rejected_before_existing_rows_change(tmp_path):
    b,pin=fixture(tmp_path);db=tmp_path/'db.sqlite3';importer.ingest_bundle(b,db,pin)
    (b/'research_full_2.log').write_bytes(b'corrupted')
    with pytest.raises(ValueError,match='integrity'):
        importer.ingest_bundle(b,db,pin)
    assert read(db,'select count(*) from trades')==[(2,)]


def test_resealed_conflicting_run_cannot_replace_history(tmp_path):
    b,pin=fixture(tmp_path);db=tmp_path/'db.sqlite3';importer.ingest_bundle(b,db,pin)
    r=json.loads((b/'result.json').read_text());r['profit_factor_native_rounded']='9.99'
    (b/'result.json').write_text(json.dumps(r));newpin=seal(b,r['run_id'])
    with pytest.raises(ValueError,match='Conflicting import'):
        importer.ingest_bundle(b,db,newpin)
    assert read(db,'select profit_factor from backtest_runs')==[(.34,)]


def test_database_tampering_not_silently_repaired(tmp_path):
    b,pin=fixture(tmp_path);db=tmp_path/'db.sqlite3';importer.ingest_bundle(b,db,pin)
    with closing(sqlite3.connect(db)) as c, c:
        c.execute('update trades set net_pnl=0')
    with pytest.raises(ValueError,match='modified normalized rows'):
        importer.ingest_bundle(b,db,pin)


def test_unknown_direction_is_not_defaulted_to_long(tmp_path):
    b,_=fixture(tmp_path);raw=(b/'research_full_2.log').read_bytes().decode('utf-16').replace('"side": "BUY"','"side": "UNKNOWN"',1)
    (b/'research_full_2.log').write_bytes(raw.encode('utf-16'))
    p=b/'native_deal_events_from_agent_log.json';d=json.loads(p.read_text());d['source_sha256']=importer.sha(b/'research_full_2.log');p.write_text(json.dumps(d))
    pin=seal(b,'UNIT_P1491_1')
    with pytest.raises(ValueError,match='Unrecognized side'):
        importer.ingest_bundle(b,tmp_path/'db.sqlite3',pin)


def test_manifest_path_escape_rejected(tmp_path):
    b,_=fixture(tmp_path);m=json.loads((b/'FINAL_MANIFEST.json').read_text());m['files'][0]['path']='../outside'
    (b/'FINAL_MANIFEST.json').write_text(json.dumps(m))
    with pytest.raises(ValueError,match='Unsafe'):
        importer.ingest_bundle(b,tmp_path/'db.sqlite3',importer.sha(b/'FINAL_MANIFEST.json'))


def test_unresolved_exit_never_attached_to_first_trade(tmp_path):
    b,_=fixture(tmp_path);s=(b/'research_full_2.log').read_bytes().decode('utf-16')
    # Remove the explicit adjacent close reference only. Other native evidence stays intact.
    s=s.replace('market sell 0.06 BTCUSD, close #2 (102 / 102)','unavailable close reference')
    (b/'research_full_2.log').write_bytes(s.encode('utf-16'));p=b/'native_deal_events_from_agent_log.json';d=json.loads(p.read_text());d['source_sha256']=importer.sha(b/'research_full_2.log');p.write_text(json.dumps(d));pin=seal(b,'UNIT_P1491_1')
    db=tmp_path/'db.sqlite3';importer.ingest_bundle(b,db,pin)
    assert read(db,'select trade_id,link_status from deal_events where broker_deal_id="3"')==[(None,'UNRESOLVED_POSITION_LINK')]


def test_native_balance_disagreement_is_not_hidden_by_defaults(tmp_path):
    b,_=fixture(tmp_path);r=json.loads((b/'result.json').read_text());r['final_balance_reported_usd']='10000'
    (b/'result.json').write_text(json.dumps(r));pin=seal(b,'UNIT_P1491_1')
    with pytest.raises(ValueError,match='Native deposit/final balance'):
        importer.ingest_bundle(b,tmp_path/'db.sqlite3',pin)


def legacy_db(path, run):
    with closing(sqlite3.connect(path)) as c, c:
        c.executescript('''
        CREATE TABLE candidates(candidate_id TEXT PRIMARY KEY,family TEXT,status TEXT,edge_status TEXT);
        CREATE TABLE artifacts(candidate_id TEXT,path TEXT,sha256 TEXT);
        CREATE TABLE runs(run_id TEXT PRIMARY KEY,candidate_id TEXT,status TEXT,data_role TEXT,evidence_path TEXT,evidence_sha256 TEXT,limitations TEXT);
        CREATE TABLE performance(run_id TEXT PRIMARY KEY,trades INTEGER,net_cash_usd TEXT,profit_factor TEXT,measurement_status TEXT);
        CREATE TABLE dispositions(disposition_id TEXT PRIMARY KEY,candidate_id TEXT,status TEXT,evidence_path TEXT,evidence_sha256 TEXT);
        CREATE TABLE run_metrics(run_id TEXT,metric TEXT,value TEXT,unit TEXT,source TEXT);
        ''')
        for cid,family in [('P1491_REPOSITORY_INVENTORY','PIVOT_RSI_RECOVERY'),('OR4H_FAKEOUT_V1_00','OPENING_RANGE_FAKEOUT'),('P1490_REPOSITORY_INVENTORY','PIVOT_DIVERGENCE')]:
            c.execute('insert into candidates values (?,?,?,?)',(cid,family,'LEGACY','UNVERIFIED'))
        for rid,cid,net in [(run,'P1491_REPOSITORY_INVENTORY','-12.34'),('BASELINE','OR4H_FAKEOUT_V1_00','1.23')]:
            c.execute('insert into runs values (?,?,?,?,?,?,?)',(rid,cid,'COMPLETED','DEVELOPMENT','legacy.json','a'*64,'legacy limitation'))
            c.execute('insert into performance values (?,?,?,?,?)',(rid,2,net,'0.34','REPORTED'))
        c.execute('insert into dispositions values (?,?,?,?,?)',('QUARANTINE','P1490_REPOSITORY_INVENTORY','QUARANTINED','legacy.json','a'*64))


def test_rebuild_preserves_legacy_and_quarantine_and_is_repeatable(tmp_path):
    b,pin=fixture(tmp_path);db=tmp_path/'active.sqlite3';legacy_db(db,'UNIT_P1491_1')
    result=rebuilder.rebuild(db,b,pin)
    assert Path(result['backup']).exists()
    assert result['legacy_counts']['runs']==2
    assert read(db,'select count(*) from strategy_versions')==[(3,)]
    assert read(db,'select count(*) from backtest_runs')==[(2,)]
    assert read(db,'select governance_status from strategy_versions where strategy_version_id="P1490_REPOSITORY_INVENTORY"')==[('QUARANTINED',)]
    assert read(db,'select sum_trade_net_pnl,executed_trades from v_run_funnel where run_id="BASELINE"')==[(None,None)]
    repeat=rebuilder.rebuild(db,b,pin)
    assert repeat['import']['idempotent'] and repeat['legacy_row_fingerprint']==result['legacy_row_fingerprint']


def test_rebuild_failure_keeps_original_database(tmp_path,monkeypatch):
    b,pin=fixture(tmp_path);db=tmp_path/'active.sqlite3';legacy_db(db,'UNIT_P1491_1');before=importer.sha(db)
    def fail(*args):
        raise ValueError('injected validation failure before publish')
    monkeypatch.setattr(rebuilder,'ingest_bundle',fail)
    with pytest.raises(ValueError,match='before publish'):
        rebuilder.rebuild(db,b,pin)
    assert importer.sha(db)==before
    assert read(db,"select count(*) from sqlite_master where name='backtest_runs'")==[(0,)]
