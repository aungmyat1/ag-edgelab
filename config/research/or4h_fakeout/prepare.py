"""Compile separately first; this stages no-overwrite tester files, never MT5 jobs."""
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent
COMMON=Path.home()/'AppData/Roaming/MetaQuotes/Terminal/Common/Files'
MQL=Path.home()/'AppData/Roaming/MetaQuotes/Terminal/9BB124B7D418C7FB69DF2865535BA9BF/MQL5'
NAME='OR4H_Fakeout_Research_v100'


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def write_json(path,value):
    path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8',newline='\n')


def snapshot(roots):
    return {str(p):sha(p) for r in roots if r.exists()
            for p in ([r] if r.is_file() else r.rglob('*')) if p.is_file()}


def prepare():
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    handoff=COMMON/('EdgeLab_OR4H_Fakeout_R1_'+stamp)
    assert not handoff.exists()
    previous=json.loads((ROOT.parent/'p1490_indicator_market/preparation_receipt.json').read_text())
    previous_root=Path(previous['handoff'])
    old_manifest=json.loads((previous_root/'artifact_manifest.json').read_text())
    assert all(sha(previous_root/e['path'])==e['sha256'] for e in old_manifest['files'])
    protected=snapshot([ROOT.parent/'p1488_pivot_ema_rsi_only',ROOT.parent/'p1489_attempt_trace',
        ROOT.parent/'p1490_indicator_market',previous_root,
        COMMON/'EdgeLab_P1488_PivotOnly_20261211/evidence',
        COMMON/'EdgeLab_P1489_AttemptTrace_20261211/evidence',
        COMMON/'EdgeLab_P1489_AttemptTrace_20261211/recoveries',
        *[Path(e['path']) for e in previous['installed']]])
    source=ROOT/(NAME+'.mq5'); binary=source.with_suffix('.ex5'); log=Path(str(source)+'.compile.log')
    assert '0 errors, 0 warnings' in log.read_text(encoding='utf-16') and binary.exists()
    settings={'InpSessionStartHour':7,'InpSessionStartMin':0,'InpAllowMultipleTrades':'true',
        'InpRiskPercent':0.5,'InpFixedLot':0.0,'InpRewardRatio':2.0,'InpSLBufferPoints':10,
        'InpMaxSpreadPct':12.0,'InpMagicNumber':20261292,'InpCapOversizedSL':'true',
        'InpMaxBreakoutATR':2.5,'InpSwingLookback':6}
    setname='or4h_FIXED0700_COMPARISON_R1.set'
    (ROOT/setname).write_text('\n'.join(f'{k}={v}' for k,v in settings.items())+'\n',encoding='utf-16',newline='\r\n')
    ini='''[Tester]
Expert=Research_Releases\\OR4H_Fakeout\\v1_00\\OR4H_Fakeout_Research_v100.ex5
ExpertParameters=or4h_FIXED0700_COMPARISON_R1.set
Symbol=BTCUSD
Period=M5
Model=4
FromDate=2026.08.01
ToDate=2026.10.01
Deposit=10000
Currency=USD
Leverage=1:500
Optimization=0
ForwardMode=0
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
ExecutionMode=0
ReplaceReport=0
ShutdownTerminal=0
'''
    (ROOT/'OR4H_COMPARISON_R1.ini').write_text(ini,encoding='utf-16',newline='\r\n')
    contract={'schema':'OR4H_FAMILY_COMPARISON_V1','candidate_id':'OR4H_M5_FIXED0700_FAKEOUT_R1',
        'status':'PREPARED_NOT_RUN','edge_status':'UNVERIFIED','source_sha256':sha(source),
        'supplier_code_sha256':sha(ROOT/'supplier_original.mq5.txt'),'source_equivalent_to_supplier':False,
        'inputs':settings,'window':{'from_server':'2026.08.01 00:00','to_server_exclusive':'2026.10.01 00:00',
        'symbol':'BTCUSD','period':'M5','model':4,'deposit_usd':10000,'leverage':'1:500'},
        'anchor':'FIXED_07:00_BROKER_SERVER_NOT_NY_VERIFIED','range':'EXACT_48_CONTIGUOUS_M5_BARS',
        'comparison_arms':['P1489_M5_OBSERVATION_CHILD_OF_P1488_V1','P1490_M5_DIV_MARKET_V1',
                           'P1491_M5_RSI_RECOVERY_MARKET_V1','OR4H_M5_FIXED0700_FAKEOUT_R1'],
        'search_budget':{'new_launches_max':4,'identical_operational_repeat_max':1,'reuse_matching_sealed_runs':True,'parameter_tuning':False,'new_windows':False},
        'attribution':'CROSS_FAMILY_SETUP_TIME_STOP_AND_EXIT_BUNDLE_NOT_SINGLE_FILTER',
        'prior_three_arm_contract_modified':False,'current_terminal_tester':True,
        'live_demo_authority':False,'OOS_or_holdout_access':False,'native_backtests':'NOT_RUN'}
    write_json(ROOT/'run_contract.json',contract)
    compiler=Path(json.loads((ROOT.parent/'p1490_indicator_market/build_receipt.json').read_text())['compiler_path'])
    write_json(ROOT/'build_receipt.json',{'compiler_path':str(compiler),'compiler_sha256':sha(compiler),
        'target':'AVX2 + FMA3','source_sha256':sha(source),'binary_sha256':sha(binary),
        'binary_bytes':binary.stat().st_size,'log_sha256':sha(log),'errors':0,'warnings':0,
        'native_loadability_verified':False,'native_selftests_executed':False})
    handoff.mkdir()
    for p in ROOT.iterdir():
        if p.is_file() and p.name!='.gitignore': shutil.copyfile(p,handoff/p.name)
    copy_root=handoff/'previous_comparison'; copy_root.mkdir()
    for p in previous_root.iterdir():
        if p.is_file(): shutil.copyfile(p,copy_root/p.name)
    installed=[]
    def copy_new(src,dest):
        assert not dest.exists(),f'Refusing overwrite: {dest}'
        dest.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(src,dest)
        assert sha(src)==sha(dest)
        installed.append({'path':str(dest),'sha256':sha(dest),'bytes':dest.stat().st_size})
    dest=MQL/'Experts/Research_Releases/OR4H_Fakeout/v1_00'
    for extension in ('.mq5','.ex5'): copy_new(ROOT/(NAME+extension),dest/(NAME+extension))
    copy_new(ROOT/setname,MQL/'Profiles/Tester'/setname)
    copy_new(ROOT/'OR4H_COMPARISON_R1.ini',MQL/'Profiles/Tester'/('OR4H_COMPARE_'+stamp)/'OR4H_COMPARISON_R1.ini')
    assert all(Path(path).exists() and sha(Path(path))==digest for path,digest in protected.items())
    write_json(handoff/'protected_before_after.json',{'status':'ALL_MATCH','files':protected})
    receipt={'status':'PREPARED_NOT_RUN','handoff':str(handoff),'installed':installed,
        'previous_comparison_handoff':str(previous_root),'previous_package_copy':'previous_comparison',
        'protected_files_unchanged':len(protected),'tester_runs_launched':0,'live_state_touched':False}
    write_json(ROOT/'preparation_receipt.json',receipt); write_json(handoff/'preparation_receipt.json',receipt)
    entries=[{'path':p.relative_to(handoff).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
        for p in sorted(handoff.rglob('*')) if p.is_file()]
    write_json(handoff/'artifact_manifest.json',{'self_excluded':['artifact_manifest.json','artifacts.sha256'],'files':entries})
    (handoff/'artifacts.sha256').write_text(''.join(e['sha256']+'  '+e['path']+'\n' for e in entries),encoding='utf-8',newline='\n')
    assert all(sha(handoff/e['path'])==e['sha256'] for e in entries)
    print(json.dumps({'handoff':str(handoff),'sealed_files':len(entries),'protected_unchanged':len(protected),'installed':len(installed)}))


if __name__=='__main__': prepare()
