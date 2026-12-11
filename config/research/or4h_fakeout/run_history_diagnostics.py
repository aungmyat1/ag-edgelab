"""Timebox SDK workers without restarting terminals or altering trading state."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import os

ROOT=Path(__file__).resolve().parent
OUT=Path.home()/'AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_OR4H_Blocker_Diagnostics/R_20261211_READONLY_V1'
SDK=Path.home()/'AppData/Roaming/MetaQuotes/Terminal/9BB124B7D418C7FB69DF2865535BA9BF/mt5-1144985/claude/chat_bridge/.venv/Scripts/python.exe'


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    receipt=OUT/'worker_receipt.json'
    results=json.loads(receipt.read_text(encoding='utf-8')) if receipt.exists() else []
    # Launch the base interpreter directly so subprocess timeout owns the actual
    # worker, rather than a Windows venv launcher with a surviving child.
    base=subprocess.check_output([str(SDK),'-c','import sys; print(sys._base_executable)'],text=True).strip()
    environment=dict(os.environ,PYTHONPATH=str(SDK.parent.parent/'Lib/site-packages'))
    for probe in (sys.argv[1:] or ['snapshot','recent','known_aug02','aug15_gap','aug29_present','aug29_gap']):
        if (OUT/(probe+'.json')).exists():raise RuntimeError('Refuse overwrite: '+probe)
        row={'probe':probe,'started_utc':datetime.now(timezone.utc).isoformat()}
        try:
            result=subprocess.run([base,str(ROOT/'diagnose_readonly_history.py'),str(OUT),probe],
                capture_output=True,text=True,timeout=40,creationflags=subprocess.CREATE_NO_WINDOW,env=environment)
            row.update(status='WORKER_EXITED',exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr)
        except subprocess.TimeoutExpired:
            row.update(status='WORKER_TIMEOUT_40_SECONDS',note='Only this SDK worker terminated; terminal remains running. In-progress native history synchronization may continue.')
        results.append(row)
        (OUT/'worker_receipt.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8',newline='\n')
        print(json.dumps(row),flush=True)
