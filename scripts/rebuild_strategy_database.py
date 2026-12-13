"""Back up, normalize and verify the existing local catalog, then atomically publish."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import uuid

from ingest_p1491_exploratory import ROOT, VERSION, initialize, ingest_bundle, js, number, put, sha, text

LEGACY = ('candidates','artifacts','runs','performance','dispositions','run_metrics')


def legacy_fingerprint(db):
    data = {}
    for name in LEGACY:
        rows = db.execute(f'SELECT * FROM {name}').fetchall()
        data[name] = sorted([tuple(r) for r in rows], key=js)
    return hashlib.sha256(js(data).encode()).hexdigest(), {k:len(v) for k,v in data.items()}


def migrate_inventory(db):
    db.row_factory = sqlite3.Row
    candidates = list(db.execute('SELECT * FROM candidates'))
    mapping = {}
    for candidate in candidates:
        cid = candidate['candidate_id']
        mapping[cid] = VERSION if cid=='P1491_REPOSITORY_INVENTORY' else cid
        if cid=='P1491_REPOSITORY_INVENTORY':
            continue  # The sealed run adapter supplies this version's exact bindings.
        artifacts = list(db.execute('SELECT path,sha256 FROM artifacts WHERE candidate_id=? ORDER BY path',(cid,)))

        def artifact(suffixes):
            found = [a for a in artifacts if any(a['path'].endswith(s) for s in suffixes)]
            if not found:
                return None, None
            item = found[0];p = Path(item['path'])
            if not p.is_absolute():
                p = ROOT/p
            return str(p), item['sha256']

        source, source_hash = artifact(('.mq5','.mq5.txt'))
        binary, binary_hash = artifact(('.ex5',))
        preset, preset_hash = artifact(('.set','.set.draft'))
        for p,h in [(source,source_hash),(binary,binary_hash),(preset,preset_hash)]:
            if p and (not Path(p).exists() or sha(Path(p)) != h):
                raise ValueError('Legacy artifact missing/changed: '+p)
        version = 'not available'
        if source:
            match = re.search(r'#property\s+version\s+"([^"]+)"',text(Path(source)))
            if match:
                version = 'v'+match[1]
        dispositions = [dict(r) for r in db.execute('SELECT * FROM dispositions WHERE candidate_id=?',(cid,))]
        quarantine = any('QUARANTIN' in d['status'] for d in dispositions)
        status = 'QUARANTINED' if quarantine else 'EXPLORATORY_UNVERIFIED' if cid=='OR4H_FAKEOUT_V1_00' else 'DRAFT'
        put(db,'strategy_versions',dict(strategy_version_id=cid,strategy_family=candidate['family'],version_tag=version,
            governance_status=status,source_path=source,source_sha256=source_hash,binary_path=binary,binary_sha256=binary_hash,
            preset_path=preset,preset_sha256=preset_hash,rules_json=js({'identity_basis':'legacy artifact pins; no semantics inferred'}),
            notes_json=js({'legacy_candidate':dict(candidate),'legacy_dispositions':dispositions,'missing_fields':'not available / NULL; inventory migration is not candidate promotion'})))
    db.row_factory = None
    return mapping


def migrate_baselines(db, mapping, rich_run):
    db.row_factory = sqlite3.Row
    for run in list(db.execute('SELECT * FROM runs')):
        if run['run_id']==rich_run:
            continue
        performance = db.execute('SELECT * FROM performance WHERE run_id=?',(run['run_id'],)).fetchone()
        p = dict(performance) if performance else {}
        put(db,'backtest_runs',dict(run_id=run['run_id'],strategy_version_id=mapping[run['candidate_id']],
            run_class='DEVELOPMENT_BASELINE',data_exposure_tag='EXPOSED_DEV',edge_verdict='UNVERIFIED',
            verification_stage='LEGACY_REPORTED_DEVELOPMENT_BASELINE',net_profit=number(p.get('net_cash_usd')),
            profit_factor=number(p.get('profit_factor')),clock_authority_status='UNVERIFIED_ASSUMPTION',
            cost_authority_status='UNVERIFIED_ASSUMPTION',margin_authority_status='UNVERIFIED_ASSUMPTION',
            bundle_root_path=None,
            notes_json=js({'legacy_run':dict(run),'legacy_performance':p,'event_population':'NOT_IMPORTED; no fabricated signals/trades',
                           'missing_environment_fields':'not available in legacy run row; original pinned record retained'}),executed_utc=None))
    db.row_factory = None


def rebuild(database, bundle, expected):
    database = Path(database).resolve()
    if not database.exists():
        raise ValueError('Existing catalog required; refusing an empty substitute')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8]
    backup = database.parent/'backups'/('before_normalized_'+stamp+'.sqlite3')
    backup.parent.mkdir(parents=True,exist_ok=True)
    staging = database.with_name('normalized_staging_'+stamp+'.sqlite3')
    with closing(sqlite3.connect(database)) as source, closing(sqlite3.connect(backup)) as dest:
        if source.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('Original catalog integrity failure')
        old_pin, old_counts = legacy_fingerprint(source)
        source.backup(dest)
    with closing(sqlite3.connect(backup)) as source, closing(sqlite3.connect(staging)) as dest:
        source.backup(dest)
    # Existing normalized databases are validated in place on the clone, not replaced by guessed defaults.
    with closing(sqlite3.connect(staging)) as db:
        initialize(db)
        already = db.execute('SELECT 1 FROM ingestion_receipts').fetchone()
        if already:
            mapping = None
        else:
            with db:
                mapping = migrate_inventory(db)
    imported = ingest_bundle(bundle,staging,expected)
    with closing(sqlite3.connect(staging)) as db:
        db.execute('PRAGMA foreign_keys=ON')
        if mapping:
            with db:
                migrate_baselines(db,mapping,imported['run_id'])
                db.execute('CREATE TABLE IF NOT EXISTS legacy_candidate_mapping(legacy_candidate_id TEXT PRIMARY KEY,strategy_version_id TEXT NOT NULL REFERENCES strategy_versions)')
                for cid,version in mapping.items():
                    db.execute('INSERT INTO legacy_candidate_mapping VALUES (?,?)',(cid,version))
        if legacy_fingerprint(db) != (old_pin,old_counts):
            raise ValueError('Legacy rows changed; refusing publish')
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or db.execute('PRAGMA foreign_key_check').fetchall():
            raise ValueError('Rebuilt database integrity failure')
        counts = {name:db.execute('SELECT count(*) FROM '+name).fetchone()[0] for name in
                  ('strategy_versions','backtest_runs','signal_events','entry_attempts','trades','deal_events','trade_management_events','opportunity_windows')}
    # Reject concurrent writers rather than losing their changes at publication.
    with closing(sqlite3.connect(database)) as current:
        if legacy_fingerprint(current)!=(old_pin,old_counts):
            raise ValueError('Catalog changed concurrently; validated staging DB retained')
    os.replace(staging,database)
    return {'database':str(database),'database_sha256':sha(database),'backup':str(backup),'backup_sha256':sha(backup),
            'legacy_row_fingerprint':old_pin,'legacy_counts':old_counts,'normalized_counts':counts,'import':imported,
            'integrity_check':'ok','foreign_key_check':[],'mt5_launches':0}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--database',type=Path,required=True)
    p.add_argument('--bundle-dir',type=Path,required=True)
    p.add_argument('--manifest-sha256',required=True)
    args=p.parse_args()
    print(json.dumps(rebuild(args.database,args.bundle_dir,args.manifest_sha256),indent=2))
