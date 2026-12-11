"""Reuse the retained portable terminal; no credentials, new installation or launch."""
from datetime import datetime, timezone
import configparser
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil

ROOT=Path(__file__).resolve().parent
HOME=Path.home()
COMMON=HOME/'AppData/Roaming/MetaQuotes/Terminal/Common/Files'
DEMO=HOME/'AppData/Roaming/MetaQuotes/Terminal/9BB124B7D418C7FB69DF2865535BA9BF'
PORTABLE=COMMON/'EdgeLab_MT5_Scalping_Requirements_20261210T135954Z/repair_v2_20261210T143716Z/portable-terminal'
PREVIOUS=COMMON/'EdgeLab_P1490_P1491_IndicatorMarket_20261211T035717Z/evidence/R_P1490_COMPARE_20261211T1036Z'


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,d): p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8',newline='\n')


def prepare():
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out=COMMON/'EdgeLab_OR4H_Isolated_Execution'/('R_'+stamp)
    assert not out.exists(); out.mkdir(parents=True)
    records=[]
    for line in (PREVIOUS/'ARTIFACTS.sha256').read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.startswith('#'): continue
        digest,size,name=line.split(maxsplit=2); item=PREVIOUS/name
        assert item.stat().st_size==int(size) and sha(item)==digest
        records.append({'path':str(item),'sha256':digest,'bytes':int(size)})
    assert len(records)==36
    spec=importlib.util.spec_from_file_location('p1489_audit',ROOT.parent/'p1489_attempt_trace/audit_trace.py')
    audit=importlib.util.module_from_spec(spec); spec.loader.exec_module(audit)
    baseline=audit.BASELINE
    assert sha(baseline/'artifact_manifest.json')==audit.BASELINE_MANIFEST_SHA
    parity=audit.compare_native(load(baseline/'deals.json'),load(PREVIOUS/'control_native/deals.json'),
        load(baseline/'orders.json'),load(PREVIOUS/'control_native/orders.json'),
        load(baseline/'native_report.json'),load(PREVIOUS/'control_report.json'))
    assert parity['status']=='PASS_OBSERVED_NATIVE_PARITY'
    write(out/'reused_control_parity.json',parity)
    write(out/'reused_evidence_verified.json',{'status':'PASS','files':records})
    agent=HOME/'AppData/Roaming/MetaQuotes/Tester/9BB124B7D418C7FB69DF2865535BA9BF/Agent-127.0.0.1-3000/logs/20261211.log'
    raw=agent.read_bytes(); (out/'reused_agent_snapshot.utf16.log').write_bytes(raw)
    text,encoding=audit.decode(raw); lines=text.splitlines(keepends=True); recovered={}
    for arm,version in (('control','v1489'),('p1490','v1490'),('p1491','v1491')):
        forwarded=[line.split(audit.PREFIX,1)[1] for line in (PREVIOUS/(arm+'_journal.txt')).read_text(encoding='utf-8-sig').splitlines() if audit.PREFIX in line]
        meta=load(PREVIOUS/(arm+'_slice_meta.json'))
        clock=lambda line:re.search(r'\t(\d\d:\d\d:\d\d\.\d+)\t',line).group(1)
        first_clock,last_clock=clock(meta['first_line']),clock(meta['last_line'])
        found=[]
        for start,line in enumerate(lines):
            if 'expert file added:' not in line or version not in line: continue
            if not first_clock<=clock(line)<=last_clock: continue
            end=next((k for k in range(start+1,len(lines)) if 'thread finished' in lines[k]),None)
            if end is None: continue
            bounded=''.join(lines[start:end+1]); full=[x.split(audit.PREFIX,1)[1] for x in bounded.splitlines() if audit.PREFIX in x]
            if len(full)==len(forwarded) and all(x.startswith(y) for x,y in zip(full,forwarded)):
                found.append((start,end,bounded,audit.audit_text(bounded)))
        assert len(found)==1,(arm,len(found))
        start,end,bounded,result=found[0]
        (out/(arm+'_complete_agent.log')).write_text(bounded,encoding='utf-8',newline='')
        write(out/(arm+'_strict_trace_audit.json'),result)
        recovered[arm]={'status':result['status'],'counts':result['counts'],
            'first_failure_counts':result['first_failure_counts'],'source_lines_1based':[start+1,end+1]}
    write(out/'recovered_trace_summary.json',{'source':str(agent),'snapshot_sha256':hashlib.sha256(raw).hexdigest(),'encoding':encoding,'arms':recovered,'new_runs_for_recovery':0})
    copied=[]
    unavailable=[]
    def copy_new(source,target):
        b=source.read_bytes(); digest=hashlib.sha256(b).hexdigest()
        assert sha(source)==digest,'Source changed during copy'
        if target.exists():
            assert sha(target)==digest,'Existing isolated file differs; refuse overwrite'
        else:
            target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(b)
        assert sha(target)==digest
        copied.append({'source':str(source),'destination':str(target),'sha256':digest,'bytes':len(b)})
    # Broker market data only: no accounts.dat, passwords, trade history or live profiles.
    broker=DEMO/'bases/VTMarkets-Demo'; target=PORTABLE/'bases/VTMarkets-Demo'
    for month in ('202607','202608','202609'):
        copy_new(broker/f'ticks/BTCUSD/{month}.tkc',target/f'ticks/BTCUSD/{month}.tkc')
    try:
        copy_new(broker/'history/BTCUSD/2026.hcc',target/'history/BTCUSD/2026.hcc')
    except PermissionError:
        unavailable.append({'path':str(broker/'history/BTCUSD/2026.hcc'),'reason':'ACTIVE_TERMINAL_EXCLUSIVE_FILE_LOCK','action':'Research terminal must synchronize independently; do not stop the active terminal'})
    for name in ('symbols-1144985.dat','selected-1144985.dat'):
        try:
            copy_new(broker/'symbols'/name,target/'symbols'/name)
        except PermissionError:
            unavailable.append({'path':str(broker/'symbols'/name),'reason':'ACTIVE_TERMINAL_EXCLUSIVE_FILE_LOCK','action':'Research terminal must synchronize independently'})
    old_servers=PORTABLE/'config/servers.dat'
    shutil.copyfile(old_servers,out/'previous_portable_servers.dat')
    server_bytes=(DEMO/'config/servers.dat').read_bytes(); old_servers.write_bytes(server_bytes)
    copied.append({'source':str(DEMO/'config/servers.dat'),'destination':str(old_servers),'sha256':hashlib.sha256(server_bytes).hexdigest(),'bytes':len(server_bytes),'purpose':'broker server directory; previous portable copy backed up'})
    arms={
      'control':('Research_Releases/P148_SpecA/v1_489','PivotEmaRsiScalper_v1489_AttemptTraceResearch','p1489_TRACE_M5_ALL_HOURS.set'),
      'p1490':('Research_Releases/P148_SpecA/v1_490_r2','PivotEmaRsiScalper_v1490_IndicatorMarketResearch','p1490_M5_MARKET_r2.set'),
      'p1491':('Research_Releases/P148_SpecA/v1_491_r2','PivotEmaRsiScalper_v1491_IndicatorMarketResearch','p1491_M5_MARKET_r2.set'),
      'or4h':('Research_Releases/OR4H_Fakeout/v1_00','OR4H_Fakeout_Research_v100','or4h_FIXED0700_COMPARISON_R1.set')}
    header='[Common]\nLogin=1144985\nServer=VTMarkets-Demo\nKeepPrivate=0\nNewsEnable=0\n[Charts]\nProfileLast=SCALPING_RESEARCH_EMPTY\n[Experts]\nEnabled=0\nAllowLiveTrading=0\nAllowDllImport=0\n'
    configs={}
    for arm,(folder,name,preset) in arms.items():
        src=DEMO/'MQL5/Experts'/folder; dst=PORTABLE/'MQL5/Experts/EdgeLab_Parallel'/arm
        for suffix in ('.mq5','.ex5'): copy_new(src/(name+suffix),dst/(name+suffix))
        if arm!='or4h': copy_new(src/'P1489_AttemptTrace.mqh',dst/'P1489_AttemptTrace.mqh')
        copy_new(DEMO/'MQL5/Profiles/Tester'/preset,PORTABLE/'MQL5/Profiles/Tester'/preset)
        report=Path('reports')/('OR4H_ISOLATED_'+stamp)/(arm+'.htm'); (PORTABLE/report).parent.mkdir(parents=True,exist_ok=True)
        expert='EdgeLab_Parallel\\'+arm+'\\'+name+'.ex5'
        ini=header+f'[Tester]\nExpert={expert}\nExpertParameters={preset}\nSymbol=BTCUSD\nPeriod=M5\nModel=4\nFromDate=2026.08.01\nToDate=2026.10.01\nDeposit=10000\nCurrency=USD\nLeverage=1:500\nOptimization=0\nForwardMode=0\nUseLocal=1\nUseRemote=0\nUseCloud=0\nVisual=0\nPort=3301\nExecutionMode=0\nReplaceReport=0\nShutdownTerminal=0\nReport={str(report)}\n'
        cfg=out/(arm+'.ini'); cfg.write_text(ini,encoding='utf-16',newline='\r\n'); configs[arm]=str(cfg)
        c=configparser.ConfigParser(); c.read_string(ini); assert c['Tester']['Port']=='3301' and c['Experts']['AllowLiveTrading']=='0' and 'Password' not in c['Common']
    # Existing isolated MCP listeners must stay off, avoiding the active terminal.
    raw=(PORTABLE/'config/assistant.ini').read_bytes(); s=raw.decode('utf-16') if raw[:2] in (b'\xff\xfe',b'\xfe\xff') else raw.decode('utf-8-sig')
    c=configparser.ConfigParser(interpolation=None); c.read_string(s)
    assert c['MCP.MetaTrader']['Enable']=='0' and c['MCP.MetaEditor']['Enable']=='0'
    receipt={'status':'ISOLATED_PREPARED_BROKER_SYNC_REQUIRED' if unavailable else 'ISOLATED_PREPARED_NOT_LAUNCHED','owner_override':'Use isolated terminal that can run in parallel; reuse existing retained terminal',
        'portable_terminal':str(PORTABLE),'evidence_root':str(out),'agent_port':3301,'configurations':configs,
        'copied_files':copied,'locked_source_files':unavailable,'credentials_or_account_database_copied':False,'live_profiles_copied':False,
        'live_terminal_modified':False,'new_terminal_installations_created':0,'strategy_rules_changed':False,
        'copied_history_scope':'July-September2026 tick files,2026 HCC minute history for warm-up and broker symbol/server metadata',
        'native_control_parity_before_children':'REQUIRED_IN_ISOLATED_ENGINE','edge_status':'UNVERIFIED'}
    write(out/'isolated_preparation_receipt.json',receipt)
    write(ROOT/'isolated_execution_preparation.json',receipt)
    return out,receipt


if __name__=='__main__':
    out,r=prepare(); print(json.dumps({'evidence_root':str(out),'copied_files':len(r['copied_files']),'agent_port':3301,'status':r['status']}))
