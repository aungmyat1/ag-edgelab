"""Stage uniquely named files; refuse overwrite; never start MT5."""
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent
COMMON=Path.home()/'AppData/Roaming/MetaQuotes/Terminal/Common/Files'
MQL=Path.home()/'AppData/Roaming/MetaQuotes/Terminal/9BB124B7D418C7FB69DF2865535BA9BF/MQL5'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(paths):
    return {str(p):sha(p) for root in paths if root.exists()
            for p in ([root] if root.is_file() else root.rglob('*')) if p.is_file()}


def stage():
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    handoff=COMMON/('EdgeLab_P1490_P1491_IndicatorMarket_'+stamp)
    protected=snapshot([
        ROOT.parent/'p1488_pivot_ema_rsi_only',ROOT.parent/'p1489_attempt_trace',
        MQL/'Experts/Research_Releases/P148_SpecA/v1_488',
        MQL/'Experts/Research_Releases/P148_SpecA/v1_489',
        COMMON/'EdgeLab_P1488_PivotOnly_20261211/evidence',
        COMMON/'EdgeLab_P1488_PivotOnly_20261211/corrections',
        COMMON/'EdgeLab_P1489_AttemptTrace_20261211/evidence',
        COMMON/'EdgeLab_P1489_AttemptTrace_20261211/recoveries'])
    control=MQL/'Experts/Research_Releases/P148_SpecA/v1_489/PivotEmaRsiScalper_v1489_AttemptTraceResearch.ex5'
    assert sha(control)=='aba464ee9baa4c261cbc9a79e56a0543bac3bfc2d6ff56c1e973638898371c05'
    assert not handoff.exists()
    handoff.mkdir()
    installed=[]
    def copy_new(source,destination):
        assert not destination.exists(), f'Refusing overwrite: {destination}'
        destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,destination)
        assert sha(source)==sha(destination)
        installed.append({'path':str(destination),'sha256':sha(destination),'bytes':destination.stat().st_size})
    for p in ROOT.iterdir():
        if p.is_file() and p.name!='.gitignore': shutil.copyfile(p,handoff/p.name)
    for p in (ROOT/'generated').iterdir():
        if p.is_file(): shutil.copyfile(p,handoff/p.name)
    for name in ('audit_trace.py','TRACE_M5_ALL_HOURS.set','reference_gap_index.json'):
        shutil.copyfile(ROOT.parent/'p1489_attempt_trace'/name,handoff/name)
    shutil.copyfile(control,handoff/control.name)
    for version in (1490,1491):
        name=f'PivotEmaRsiScalper_v{version}_IndicatorMarketResearch'
        target=MQL/f'Experts/Research_Releases/P148_SpecA/v1_{str(version)[1:]}_r2'
        for file in (name+'.mq5',name+'.ex5','P1489_AttemptTrace.mqh'):
            copy_new(ROOT/'generated'/file,target/file)
        copy_new(ROOT/'generated'/f'p{version}_M5_MARKET_r2.set',MQL/'Profiles/Tester'/f'p{version}_M5_MARKET_r2.set')
    ini_target=MQL/'Profiles/Tester'/('P1490_COMPARE_'+stamp)
    for p in (ROOT/'generated').glob('*.ini'): copy_new(p,ini_target/p.name)
    # Control preset must already be installed and match the pinned parent.
    assert sha(MQL/'Profiles/Tester/p1489_TRACE_M5_ALL_HOURS.set')==sha(handoff/'TRACE_M5_ALL_HOURS.set')
    assert all(Path(path).exists() and sha(Path(path))==digest for path,digest in protected.items())
    (handoff/'protected_before_after.json').write_text(json.dumps({'status':'ALL_MATCH','files':protected},indent=2)+'\n')
    receipt={'status':'PREPARED_NOT_RUN','handoff':str(handoff),'installed':installed,'protected_files_unchanged':len(protected),'control_binary_sha256':sha(control),'tester_runs_launched':0,'live_state_touched':False}
    for dest in (ROOT/'preparation_receipt.json',handoff/'preparation_receipt.json'):
        dest.write_text(json.dumps(receipt,indent=2)+'\n')
    entries=[{'path':p.name,'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(handoff.iterdir()) if p.is_file()]
    (handoff/'artifact_manifest.json').write_text(json.dumps({'self_excluded':['artifact_manifest.json','artifacts.sha256'],'files':entries},indent=2)+'\n')
    (handoff/'artifacts.sha256').write_text(''.join(e['sha256']+'  '+e['path']+'\n' for e in entries))
    assert all(sha(handoff/e['path'])==e['sha256'] for e in entries)
    print(json.dumps({'handoff':str(handoff),'sealed_files':len(entries),'protected_unchanged':len(protected),'installed':len(installed)}))


if __name__=='__main__':
    stage()
