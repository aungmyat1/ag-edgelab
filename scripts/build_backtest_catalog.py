"""Build a local informational SQLite catalog; never launches MT5 or verifies edge."""
import argparse
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(destination)) as db, db:
        db.execute('PRAGMA foreign_keys=ON')
        db.executescript('''
        CREATE TABLE IF NOT EXISTS candidates(
          candidate_id TEXT PRIMARY KEY, family TEXT NOT NULL,
          status TEXT NOT NULL, edge_status TEXT NOT NULL CHECK(edge_status='UNVERIFIED'));
        CREATE TABLE IF NOT EXISTS artifacts(
          candidate_id TEXT NOT NULL REFERENCES candidates, path TEXT NOT NULL,
          sha256 TEXT NOT NULL CHECK(length(sha256)=64),
          PRIMARY KEY(candidate_id,path,sha256));
        CREATE TABLE IF NOT EXISTS runs(
          run_id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL REFERENCES candidates,
          status TEXT NOT NULL, data_role TEXT NOT NULL, evidence_path TEXT NOT NULL,
          evidence_sha256 TEXT NOT NULL CHECK(length(evidence_sha256)=64),
          limitations TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS performance(
          run_id TEXT PRIMARY KEY REFERENCES runs, trades INTEGER,
          net_cash_usd TEXT, profit_factor TEXT, measurement_status TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS dispositions(
          disposition_id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL REFERENCES candidates,
          status TEXT NOT NULL, evidence_path TEXT NOT NULL, evidence_sha256 TEXT NOT NULL);
        CREATE VIEW IF NOT EXISTS candidate_performance AS
          SELECT c.*,r.run_id,r.status AS run_status,p.trades,p.net_cash_usd,
          p.profit_factor,COALESCE(p.measurement_status,'NOT_MEASURED') AS performance_status
          FROM candidates c LEFT JOIN runs r USING(candidate_id)
          LEFT JOIN performance p USING(run_id);
        ''')

        def insert(table, values):
            # Identical reimports are allowed; conflicting identities fail closed.
            placeholders = ','.join('?' for _ in values)
            try:
                db.execute(f'INSERT INTO {table} VALUES({placeholders})', values)
            except sqlite3.IntegrityError:
                keys = {'candidates': 1, 'runs': 1, 'performance': 1, 'artifacts': 3,
                        'dispositions': 1}[table]
                cols = [r[1] for r in db.execute(f'PRAGMA table_info({table})')]
                where = ' AND '.join(f'{c}=?' for c in cols[:keys])
                old = db.execute(f'SELECT * FROM {table} WHERE {where}', values[:keys]).fetchone()
                if old != tuple(values):
                    raise ValueError(f'Conflicting catalog record: {table} {values[0]}')

        for directory in sorted((ROOT/'config/research/ny4h_reentry/submissions').iterdir()):
            manifest = directory/'submission_manifest.json'
            if not manifest.exists():
                continue
            m = json.loads(manifest.read_text())
            cid = m.get('candidate_id', 'NY4H_ORIGINAL_SUPPLIED_20261213')
            insert('candidates', (cid, 'OPENING_RANGE_FAKEOUT',
                                 m.get('status', 'RECORDED_UNCOMPILED'), 'UNVERIFIED'))
            for name, item in m['artifacts'].items():
                artifact = directory/name
                if digest(artifact) != item['sha256'] or artifact.stat().st_size != item['bytes']:
                    raise ValueError(f'Submission artifact mismatch: {artifact}')
                insert('artifacts', (cid, str(artifact.relative_to(ROOT)), item['sha256']))

        for version, family in [('1490','PIVOT_DIVERGENCE'),('1491','PIVOT_RSI_RECOVERY')]:
            cid = f'P{version}_REPOSITORY_INVENTORY'
            insert('candidates', (cid, family, 'INVENTORIED_NOT_PREREGISTERED', 'UNVERIFIED'))
            directory = ROOT/'config/research/p1490_indicator_market/generated'
            for artifact in sorted(directory.glob(f'PivotEmaRsiScalper_v{version}*')):
                insert('artifacts', (cid, str(artifact.relative_to(ROOT)), digest(artifact)))

        approved = ROOT/'config/research/ny4h_reentry/approved_v102/build_manifest.json'
        if approved.exists():
            m = json.loads(approved.read_text(encoding='utf-8'))
            cid = m['candidate_id']
            insert('candidates', (cid, 'OPENING_RANGE_FAKEOUT', m['status'], 'UNVERIFIED'))
            for item in m['artifacts']:
                artifact = Path(item['path'])
                if not artifact.exists() or digest(artifact) != item['sha256']:
                    raise ValueError(f'Approved build artifact mismatch: {artifact}')
                insert('artifacts', (cid, str(artifact), item['sha256']))
        disposition = ROOT/'config/governance/ny4h_owner_disposition_20261213.json'
        if disposition.exists():
            insert('dispositions', ('P1490_OWNER_QUARANTINE_20261213',
                                    'P1490_REPOSITORY_INVENTORY',
                                    'QUARANTINED_NON_PROMOTABLE_UNRESOLVED_HISTORICAL_AUTHORITY_CONFLICT',
                                    str(disposition.relative_to(ROOT)), digest(disposition)))

        result = ROOT/'config/governance/or4h_sprint2_run_result_20261213.json'
        r = json.loads(result.read_text())
        insert('candidates', (r['candidate_id'], 'OPENING_RANGE_FAKEOUT',
                             'COMPLETED_BASELINE_NO_RETRY', 'UNVERIFIED'))
        insert('runs', (r['run_id'], r['candidate_id'], r['run_status'], 'DEVELOPMENT',
                        str(result.relative_to(ROOT)), digest(result),
                        'Reported governance result; not independently recomputed here; '
                        + r['margin_consistency'] + '; historical economic authority incomplete'))
        insert('performance', (r['run_id'], r['native_trades'], r['net_cash_usd'],
                               r['cash_profit_factor'], 'REPORTED_GOVERNANCE_RECORD'))
        if db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('SQLite integrity check failed')
        return db.execute('SELECT * FROM candidate_performance ORDER BY candidate_id').fetchall()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.database), indent=2))
