"""Isolation and identity checks for the non-launching MT5 staging tool."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location('p148_stage', Path(__file__).resolve().parents[1] / 'scripts/stage_p148_isolated_tester.py')
STAGE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STAGE)


class IsolationTests(unittest.TestCase):
    def package(self, root):
        payload = root / 'terminal/test.bin'
        payload.parent.mkdir()
        payload.write_bytes(b'pinned engine bytes')
        manifest = {'pinned_files': [{'relative_path': 'terminal/test.bin', 'sha256': STAGE.digest(payload)}],
                    'blockers': ['No history authority']}
        STAGE.write_json(root / 'package_manifest.json', manifest)
        (root / 'package_manifest.sha256').write_text(STAGE.digest(root / 'package_manifest.json'))
        return payload

    def test_draft_ini_disables_live_and_remote_execution(self):
        text = STAGE.ini_text('2025.01.05', '2025.01.07', 'smoke')
        for value in ['AllowLiveTrading=0', 'AllowDllImport=0', 'Enabled=0',
                      'UseRemote=0', 'UseCloud=0', 'Symbol=BTCUSD_PINNED',
                      'Leverage=1:100', 'ReplaceReport=0', 'Port=39301']:
            self.assertIn(value, text)
        for value in ['Password=', 'Server=', 'Login=', '[StartUp]']:
            self.assertNotIn(value, text)

    def test_intact_package_remains_blocked(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.package(root)
            result = STAGE.check_package(root)
            self.assertEqual(result['package_integrity'], 'PASS')
            self.assertEqual(result['smoke_test'], 'BLOCKED')
            self.assertFalse(result['runtime_started'])

    def test_changed_engine_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            payload = self.package(root)
            payload.write_bytes(b'changed engine')
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                STAGE.check_package(root)

    def test_manifest_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.package(root)
            with (root / 'package_manifest.json').open('a') as stream:
                stream.write(' ')
            with self.assertRaisesRegex(ValueError, 'Manifest bytes changed'):
                STAGE.check_package(root)

    def test_credential_store_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.package(root)
            config = root / 'terminal/Config'
            config.mkdir()
            (config / 'accounts.dat').write_bytes(b'not a real account')
            with self.assertRaisesRegex(ValueError, 'Unexpected runtime/account'):
                STAGE.check_package(root)

    def test_path_escape_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.package(root)
            path = root / 'package_manifest.json'
            data = json.loads(path.read_text())
            data['pinned_files'][0]['relative_path'] = '../outside'
            path.write_text(json.dumps(data))
            (root / 'package_manifest.sha256').write_text(STAGE.digest(path))
            with self.assertRaisesRegex(ValueError, 'escapes isolation root'):
                STAGE.check_package(root)

    def test_repository_runtime_forbidden(self):
        with self.assertRaisesRegex(ValueError, 'outside the research repository'):
            STAGE.stage(STAGE.ROOT / 'artifacts/forbidden-test-runtime')


if __name__ == '__main__':
    unittest.main()
