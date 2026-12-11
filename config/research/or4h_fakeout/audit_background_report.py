"""Extract native MT5 HTML tables without editing them; verify control parity."""
import argparse
from decimal import Decimal
import hashlib
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import re
import shutil

ROOT=Path(__file__).resolve().parent


class NativeRows(HTMLParser):
    def __init__(self):
        super().__init__(); self.rows=[]; self.row=None; self.cell=None

    def handle_starttag(self,tag,attrs):
        if tag=='tr': self.row=[]
        elif tag in ('td','th') and self.row is not None: self.cell=[]
        elif tag=='br' and self.cell is not None: self.cell.append(' ')

    def handle_data(self,data):
        if self.cell is not None: self.cell.append(data)

    def handle_endtag(self,tag):
        if tag in ('td','th') and self.cell is not None:
            self.row.append(' '.join(''.join(self.cell).split())); self.cell=None
        elif tag=='tr' and self.row is not None:
            self.rows.append(self.row); self.row=None


def number(value): return Decimal(value.replace(' ','').replace(',',''))
def load(path): return json.loads(path.read_text(encoding='utf-8-sig'))
def write(path,value): path.write_text(json.dumps(value,indent=2,default=str)+'\n',encoding='utf-8',newline='\n')


def extract(path):
    raw=path.read_bytes()
    text=raw.decode('utf-16') if raw[:2] in (b'\xff\xfe',b'\xfe\xff') else raw.decode('utf-8-sig')
    parser=NativeRows(); parser.feed(text); rows=parser.rows
    labels={row[i]:row[i+1] for row in rows for i in range(0,len(row)-1,2) if row[i].endswith(':')}
    def table(title):
        begin=next(i for i,row in enumerate(rows) if row==[title])+1
        header=rows[begin]; records=[]
        for row in rows[begin+1:]:
            if len(row)!=len(header): break
            item=dict(zip(header,row))
            if not item.get('Symbol') and item.get('Type')!='balance': break
            for k in ('Order','Deal','Price','S / L','T / P','Commission','Swap','Profit','Balance'):
                if k in item: item[k]=item[k].replace(' ','') if item[k] else None
            if item.get('Type') in ('buy','sell') and title=='Deals':
                item['Volume']=item['Volume'].replace(' ','')
            item['Comment']=item.get('Comment') or ''
            records.append(item)
        return {'table':title,'header':header,'records':records}
    orders=table('Orders'); deals=table('Deals')
    gp=number(labels['Gross Profit:']); gl=abs(number(labels['Gross Loss:']))
    def dd(label):
        match=re.fullmatch(r'([\d .-]+) \(([\d.]+)%\)',labels[label]); assert match,label
        return number(match[1]),number(match[2])
    bdd,bpct=dd('Balance Drawdown Maximal:'); edd,epct=dd('Equity Drawdown Maximal:')
    report={'expert':labels['Expert:'],'symbol':labels['Symbol:'],'period':labels['Period:'],
        'initial_deposit':number(labels['Initial Deposit:']),'leverage':labels['Leverage:'],
        'history_quality':labels['History Quality:'],'generated_bars':int(number(labels['Bars:'])),
        'generated_ticks':int(number(labels['Ticks:'])),'profit':number(labels['Total Net Profit:']),
        'gross_profit':gp,'gross_loss':gl,'profit_factor':gp/gl if gl else None,
        'profit_factor_displayed':labels['Profit Factor:'],
        'profit_factor_precision_note':'Ratio recomputed from native gross-profit/loss fields; HTML display has two decimal places',
        'trades':int(number(labels['Total Trades:'])),'deals':int(number(labels['Total Deals:'])),
        'max_drawdown_balance':bdd,'drawdown_percent_balance':bpct,
        'max_drawdown_equity':edd,'drawdown_percent_equity':epct,
        'native_html_sha256':hashlib.sha256(raw).hexdigest()}
    trading=[r for r in deals['records'] if r.get('Direction') in ('in','out')]
    assert len(trading)==report['deals']
    remaining=Decimal(0); positions=[]; active=None; net=Decimal(0)
    for row in trading:
        volume=number(row['Volume']); cash=sum(number(row[k]) for k in ('Profit','Commission','Swap'))
        assert volume>0 and row['Symbol']=='BTCUSD'
        if row['Direction']=='in':
            assert remaining==0
            active={'entry_order':row['Order'],'entry_time':row['Time'],'side':row['Type'],
                    'entry_price':row['Price'],'initial_volume':str(volume),'net':Decimal(0),'exit_deals':0}
            remaining=volume
        else:
            assert active is not None and 0<volume<=remaining
            remaining-=volume; active['exit_deals']+=1
        active['net']+=cash; net+=cash
        if remaining==0:
            active['exit_time']=row['Time']; positions.append(active); active=None
    assert remaining==0 and net==report['profit']
    # Native report GP/GL classify exits including recorded commission and swap.
    # Entry-cost allocation across partial exits is not implemented: fail closed.
    cash=lambda r:sum(number(r[k]) for k in ('Profit','Commission','Swap'))
    assert all(cash(r)==0 for r in trading if r['Direction']=='in'), 'Entry-cost allocation requires explicit reconciliation'
    assert sum(cash(r) for r in trading if cash(r)>0)==gp
    assert -sum(cash(r) for r in trading if cash(r)<0)==gl
    return report,orders,deals,positions


def audit_report(path,out,arm):
    out.mkdir(parents=True,exist_ok=True)
    report,orders,deals,positions=extract(path)
    target=out/'native_report.htm'
    if target.exists(): assert target.read_bytes()==path.read_bytes()
    else: shutil.copyfile(path,target)
    write(out/'native_report.json',report); write(out/'orders.json',orders)
    write(out/'deals.json',deals); write(out/'positions.json',positions)
    result={'status':'PASS_NATIVE_CASH_AND_VOLUME_CLOSURE','positions':len(positions),
            'net':str(report['profit']),'native_trading_deals':report['deals'],
            'commission':str(sum(number(r['Commission']) for r in deals['records'] if r.get('Direction') in ('in','out'))),
            'swap':str(sum(number(r['Swap']) for r in deals['records'] if r.get('Direction') in ('in','out'))),
            'edge_status':'UNVERIFIED','native_api_run_id':'NOT_EXPOSED_BY_STARTUP_INI_ROUTE'}
    if arm=='control':
        spec=importlib.util.spec_from_file_location('trace_audit',ROOT.parent/'p1489_attempt_trace/audit_trace.py')
        module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        base=module.BASELINE
        assert hashlib.sha256((base/'artifact_manifest.json').read_bytes()).hexdigest()==module.BASELINE_MANIFEST_SHA
        result['parity']=module.compare_native(load(base/'deals.json'),deals,load(base/'orders.json'),orders,
            load(base/'native_report.json'),report)
        assert result['parity']['status']=='PASS_OBSERVED_NATIVE_PARITY'
        result['profit_factor_comparison']='Computed from native GP/GL; its 4dp agrees with baseline, native HTML 2dp also agrees'
    write(out/'reconciliation.json',result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('report',type=Path); parser.add_argument('out',type=Path)
    parser.add_argument('--arm',choices=['control','or4h'],required=True); args=parser.parse_args()
    print(json.dumps(audit_report(args.report,args.out,args.arm),indent=2))
