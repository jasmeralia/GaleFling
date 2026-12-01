"""Tests for the application data override and pytest's isolation."""

import os
import sys
from pathlib import Path

from src.utils.helpers import get_app_data_dir


def test_unit_session_uses_pytest_application_data_dir(tmp_path_factory):
    app_dir = get_app_data_dir()

    assert app_dir.is_dir()
    assert app_dir.is_relative_to(tmp_path_factory.getbasetemp())
    assert not app_dir.is_relative_to(Path.home() / '.config' / 'GaleFling')


def test_unit_session_redirects_profile_directories(tmp_path_factory):
    temp_root = tmp_path_factory.getbasetemp()
    for name in (
        'GALEFLING_DATA_DIR',
        'HOME',
        'XDG_CONFIG_HOME',
        'XDG_DATA_HOME',
        'XDG_CACHE_HOME',
    ):
        path = Path(os.environ[name])
        assert path.is_dir()
        assert path.is_relative_to(temp_root)


def test_get_app_data_dir_override_and_platform_default(monkeypatch, tmp_path):
    monkeypatch.setenv('HOME', str(tmp_path))
    monkeypatch.setattr(Path, 'home', classmethod(lambda cls: tmp_path))
    monkeypatch.delenv('APPDATA', raising=False)
    override = tmp_path / 'x'
    monkeypatch.setenv('GALEFLING_DATA_DIR', str(override))

    assert not override.exists()
    assert get_app_data_dir() == override
    assert override.is_dir()

    monkeypatch.delenv('GALEFLING_DATA_DIR')
    base = tmp_path / 'AppData' / 'Roaming' if sys.platform == 'win32' else tmp_path / '.config'
    expected = base / 'GaleFling'

    assert get_app_data_dir() == expected
    assert expected.is_dir()
