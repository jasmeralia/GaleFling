"""Tests for application data and profile isolation in pytest."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from src.utils.helpers import get_app_data_dir


def test_unit_session_uses_pytest_application_data_dir(tmp_path_factory):
    temp_root = tmp_path_factory.getbasetemp()
    profile_base = Path(os.environ['APPDATA']) if sys.platform == 'win32' else Path.home()
    assert profile_base.is_relative_to(temp_root)

    app_dir = get_app_data_dir()

    assert app_dir.is_dir()
    assert app_dir.is_relative_to(temp_root)
    if sys.platform != 'win32':
        import pwd

        real_home = Path(pwd.getpwuid(os.getuid()).pw_dir)
        assert not app_dir.is_relative_to(real_home / '.config' / 'GaleFling')


def test_unit_session_redirects_profile_directories(tmp_path_factory):
    temp_root = tmp_path_factory.getbasetemp()
    for name in ('HOME', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME', 'XDG_CACHE_HOME'):
        path = Path(os.environ[name])
        assert path.is_dir()
        assert path.is_relative_to(temp_root)


def test_get_app_data_dir_uses_redirected_platform_default(monkeypatch, tmp_path_factory, tmp_path):
    override = tmp_path / 'unused-override'
    monkeypatch.setenv('GALEFLING_DATA_DIR', str(override))
    if sys.platform == 'win32':
        base = Path(os.environ['APPDATA'])
    else:
        base = Path(os.environ['HOME']) / '.config'
    assert base.is_relative_to(tmp_path_factory.getbasetemp())
    expected = base / 'GaleFling'

    assert get_app_data_dir() == expected
    assert expected.is_dir()
    assert not override.exists()


@pytest.mark.parametrize(
    'args,returncode,expected_output',
    [
        pytest.param(
            ['--collect-only'],
            4,
            'Unit and functional tests must be run separately: use `make test` for unit '
            'tests and `make test-functional` for functional tests.',
            id='mixed',
        ),
        pytest.param(['-m', 'not functional'], 0, '1 passed, 1 deselected', id='unit-only'),
        pytest.param(['tests/functional'], 0, '1 passed', id='functional-only'),
        pytest.param(
            ['-m', 'not functional', '--collect-only', '-p', 'no:tmpdir'],
            4,
            "Unit-test isolation needs pytest's tmpdir plugin (do not disable it with -p no:tmpdir)",
            id='missing-tmpdir-plugin',
        ),
    ],
)
def test_collection_profile_isolation(tmp_path, args, returncode, expected_output):
    source_conftest = Path(__file__).with_name('conftest.py')
    tests = tmp_path / 'tests'
    functional = tests / 'functional'
    functional.mkdir(parents=True)
    shutil.copyfile(source_conftest, tests / 'conftest.py')
    (tmp_path / 'pytest.ini').write_text(
        '[pytest]\ntestpaths = tests\nmarkers = functional: functional test\n', encoding='utf-8'
    )
    (tests / 'test_unit.py').write_text(
        'from pathlib import Path\n'
        'def test_unit_home(tmp_path_factory):\n'
        '    assert Path.home().is_relative_to(tmp_path_factory.getbasetemp())\n',
        encoding='utf-8',
    )
    (functional / 'test_functional.py').write_text(
        'from pathlib import Path\n'
        'import pytest\n'
        '@pytest.mark.functional\n'
        'def test_functional_home():\n'
        '    assert Path.home() == Path.cwd() / "home"\n',
        encoding='utf-8',
    )

    home = tmp_path / 'home'
    home.mkdir()
    env = {
        **os.environ,
        'HOME': str(home),
        'USERPROFILE': str(home),
        'PYTHONPATH': str(source_conftest.resolve().parents[1]),
        'PYTEST_ADDOPTS': '',
        'PYTEST_PLUGINS': '',
        'PYTEST_DISABLE_PLUGIN_AUTOLOAD': '1',
    }
    result = subprocess.run(
        [sys.executable, '-m', 'pytest', '-q', '--basetemp', str(tmp_path / 'pytest-tmp'), *args],
        cwd=tmp_path,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=30,
        check=False,
    )

    assert result.returncode == returncode, result.stdout
    assert expected_output in result.stdout, result.stdout
