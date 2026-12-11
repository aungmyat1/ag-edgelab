"""Read explicit non-secret MT5 metadata only; never load credentials into an API."""
import argparse
import json
from pathlib import Path
import re

ALLOWED={'MT5_SERVER','MT5_LIVE_SERVER','MT5_DEMO_SERVER','MT5_ACCOUNT_SERVER','METATRADER_SERVER',
         'MT5_ACCOUNT_TYPE','ACCOUNT_TYPE','MT5_ENTITY','MT5_BROKER_ENTITY','BROKER_ENTITY',
         'MT5_ACCOUNT_CURRENCY','ACCOUNT_CURRENCY','MT5_SYMBOL','TRADING_SYMBOL'}


def metadata(text):
    result={}
    for line in text.splitlines():
        line=line.strip()
        if not line or line.startswith('#') or '=' not in line:continue
        key,value=line.removeprefix('export ').split('=',1);key=key.strip()
        if key not in ALLOWED:continue
        value=value.strip().split(' #',1)[0].strip()
        if len(value)>=2 and value[0]==value[-1] and value[0] in ('"',"'"):value=value[1:-1]
        # Exclude substitutions, URLs/embedded credentials and unexpected payloads.
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 ._()/-]{0,99}',value):
            result[key]='[UNUSABLE_METADATA_FORMAT]'
        else:result[key]=value
    return {'authority':'CONFIGURED_METADATA_ONLY_NOT_CONNECTED_ACCOUNT_OR_FEE_PROOF','metadata':result,
            'credentials_printed':False,'authentication_attempted':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('path',type=Path);args=parser.parse_args()
    print(json.dumps(metadata(args.path.read_text(encoding='utf-8-sig')),indent=2))
