import importlib.util
from pathlib import Path
import json

spec=importlib.util.spec_from_file_location('or4h_env',Path(__file__).resolve().parents[1]/'config/research/or4h_fakeout/read_environment_metadata.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def test_credentials_never_leave_metadata_reader():
    result=module.metadata('MT5_SERVER="VTMarkets-Live"\nMT5_PASSWORD=do-not-print\nMT5_LOGIN=987654321\nAPI_KEY=do-not-print')
    assert result['metadata']=={'MT5_SERVER':'VTMarkets-Live'}
    assert 'do-not-print' not in json.dumps(result) and '987654321' not in json.dumps(result)


def test_substitutions_and_embedded_credentials_are_unusable():
    result=module.metadata('MT5_SERVER=${SECRET}\nBROKER_ENTITY=https://user:password@example.com')
    assert set(result['metadata'].values())=={'[UNUSABLE_METADATA_FORMAT]'}


def test_export_comments_and_scope():
    result=module.metadata("export MT5_ACCOUNT_TYPE='Standard STP' # selected\n# MT5_SERVER=ignored")
    assert result['metadata']=={'MT5_ACCOUNT_TYPE':'Standard STP'}
    assert result['authentication_attempted'] is False
