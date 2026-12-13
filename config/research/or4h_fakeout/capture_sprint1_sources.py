"""Capture public broker documentation bytes; no authenticated/account endpoints."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

OUT=Path.home()/'AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_OR4H_Sprint1/R_20261211_COST_DATA_V1/sources'
URLS={
    'commissions':'https://get.vtmarkets.help/hc/en-us/articles/37317570987545-How-are-trading-commissions-charged-on-VT-Markets',
    'dst_start':'https://www.vtmarkets.com/en-asia/notification/v2026030601/',
    'summer_clock':'https://www.vtmarkets.com/en-eu/faq/vt-markets-server-time-gmt-offset-all-you-need-to-know/',
    'dst_end':'https://www.vtmarkets.com/kr-asia/notification/v2026102903/',
    'aug15_maintenance':'https://www.vtmarkets.com/en-asia/notification/v2026081301/',
    'aug29_maintenance':'https://www.vtmarkets.com/en-asia/notification/v2026082701/',
}


def capture(pair):
    name,url=pair
    row={'name':name,'url':url,'retrieved_at_utc':datetime.now(timezone.utc).isoformat()}
    try:
        with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=15) as response:
            raw=response.read(); row['final_url']=response.url
        path=OUT/(name+'.html'); path.write_bytes(raw)
        row.update(status='CAPTURED',bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),path=path.name)
    except Exception as error:
        row.update(status='UNAVAILABLE',error=str(error))
    return row


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        result=list(pool.map(capture,URLS.items()))
    (OUT/'source_manifest.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(result,indent=2))
