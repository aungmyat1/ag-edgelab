"""Reconcile the completed background run; never launches a terminal or order."""
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVIDENCE = Path.home()/'AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_OR4H_Isolated_Execution/R_20261211T054051Z'


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(path, value):
    path.write_text(json.dumps(value, indent=2, default=str)+'\n', encoding='utf-8', newline='\n')


def main():
    run = EVIDENCE/'or4h_native_background'
    log = (run/'agent_bounded.utf8.log').read_text(encoding='utf-8-sig')
    plans, accepted = {}, {}
    for line in log.splitlines():
        for marker, dest in [('OR4H_PLAN ', plans), ('OR4H_END ', accepted)]:
            if marker in line:
                values = dict(re.findall(r'(\w+)=([^\s]+)', line.split(marker, 1)[1]))
                if marker.startswith('OR4H_PLAN') or values['reason']=='REQUEST_ACCEPTED':
                    assert values['id'] not in dest
                    dest[values['id']] = values
    positions = load(run/'positions.json')
    by_order = {str(p['entry_order']):p for p in positions}
    assert len(plans)==len(accepted)==len(by_order)==92
    total_r = D(0)
    for key, end in accepted.items():
        plan = plans[key]
        position = by_order[str(end['order'])]
        assert D(plan['planned_risk'])<=D(plan['budget'])
        assert D(plan['spread_pct'])<=12
        assert abs(abs(D(plan['tp'])-D(plan['entry']))-2*abs(D(plan['entry'])-D(plan['sl'])))<=D('.01')
        assert D(position['initial_volume'])==D(plan['lots'])
        total_r += D(position['net'])/D(plan['planned_risk'])
    export = load(run/'native_m5_crosscheck.json')
    bars = {datetime.fromtimestamp(b['time'], timezone.utc).replace(tzinfo=None):b for b in export['bars']}
    matches = 0
    for date, low, high in re.findall(r'OR4H_RANGE session=(\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}) low=([\d.]+) high=([\d.]+) bars=48',log):
        start = datetime.strptime(date,'%Y.%m.%d %H:%M')
        rows = [bars.get(start+timedelta(minutes=5*i)) for i in range(48)]
        assert all(rows), date
        assert min(D(b['low']) for b in rows)==D(low), date
        assert max(D(b['high']) for b in rows)==D(high), date
        matches += 1
    assert matches==60
    excluded = {}
    for date in ['2026.08.15','2026.08.29']:
        start = datetime.strptime(date+' 07:00','%Y.%m.%d %H:%M')
        excluded[date] = sum(start+timedelta(minutes=5*i) in bars for i in range(48))
    audit = {'status':'PASS_ACCEPTED_ORDER_BINDING_AND_RECORDED_RISK', 'accepted_orders_bound':92,
             'range_high_low_crosschecks':matches,'excluded_session_bars_available_at_later_read':excluded,
             'excluded_session_note':'Later availability does not establish availability during tester CopyRates calls; cause remains undetermined.',
             'net_R_sum_from_logged_planned_risk':str(total_r),
             'weekend_entries':sum(datetime.strptime(p['entry_time'],'%Y.%m.%d %H:%M:%S').weekday()>=5 for p in positions),
             'edge_status':'UNVERIFIED'}
    write(run/'extended_reconciliation.json',audit)
    result = {'status':'COMPLETED_BACKGROUND_DEVELOPMENT','edge_status':'UNVERIFIED',
              'runtime':str(Path.home()/'AppData/Local/EdgeLab/MT5Research'),
              'evidence':str(EVIDENCE),'control_parity':load(EVIDENCE/'control_native_background/reconciliation.json'),
              'or4h':load(run/'reconciliation.json'),'audit':audit,
              'scope':'Owner-authorized isolated research terminal; no broker-order API calls; no main-terminal configuration changes.'}
    write(EVIDENCE/'background_execution_final.json',result)
    write(ROOT/'background_execution_final.json',result)
    entries=[]
    for path in sorted(EVIDENCE.rglob('*')):
        if path.is_file() and path.name not in ('FINAL_ARTIFACTS.sha256','FINAL_MANIFEST.json'):
            entries.append({'path':path.relative_to(EVIDENCE).as_posix(),'bytes':path.stat().st_size,
                            'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    write(EVIDENCE/'FINAL_MANIFEST.json',{'files':entries})
    (EVIDENCE/'FINAL_ARTIFACTS.sha256').write_text(''.join(f"{e['sha256']}  {e['path']}\n" for e in entries),encoding='utf-8',newline='\n')
    for entry in entries:
        path=EVIDENCE/entry['path']
        assert path.stat().st_size==entry['bytes'] and hashlib.sha256(path.read_bytes()).hexdigest()==entry['sha256']
    print(json.dumps({'files_verified':len(entries),'audit':audit},indent=2))


if __name__=='__main__':
    main()
