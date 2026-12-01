import os
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.core import autostart


@pytest.fixture
def use_fake_winreg(isolate_autostart, monkeypatch):
    """Run the Windows writer with an in-memory registry supplied by the test."""
    _, write_windows = isolate_autostart

    def install(fake_winreg):
        importer = SimpleNamespace(import_module=lambda _name: fake_winreg)
        monkeypatch.setattr(autostart, 'importlib', importer)
        monkeypatch.setattr(autostart, '_set_windows_autostart', write_windows)

    return install


def test_linux_autostart_is_inert_by_default(monkeypatch):
    monkeypatch.setattr(autostart.sys, 'platform', 'linux')
    path = Path(os.environ['XDG_CONFIG_HOME']) / 'autostart' / 'galefling.desktop'

    autostart.set_autostart(True, start_minimized=True)

    autostart._set_linux_autostart.assert_called_once_with(True, start_minimized=True)
    assert not path.exists()


@pytest.mark.usefixtures('allow_linux_autostart')
def test_linux_autostart_entry_stays_in_session_xdg_dir(monkeypatch):
    monkeypatch.setattr(autostart.sys, 'platform', 'linux')
    path = Path(os.environ['XDG_CONFIG_HOME']) / 'autostart' / 'galefling.desktop'

    try:
        autostart.set_autostart(True, start_minimized=True)

        assert '--start-minimized' in path.read_text(encoding='utf-8')
    finally:
        autostart.set_autostart(False, start_minimized=False)


@pytest.mark.usefixtures('allow_linux_autostart')
def test_linux_autostart_rejects_path_outside_pytest(monkeypatch, tmp_path_factory):
    monkeypatch.setattr(autostart.sys, 'platform', 'linux')

    with tempfile.TemporaryDirectory(dir=tmp_path_factory.getbasetemp().parent) as outer_dir:
        monkeypatch.setenv('XDG_CONFIG_HOME', outer_dir)
        with pytest.raises(AssertionError, match='Autostart path outside pytest temp root'):
            autostart.set_autostart(True, start_minimized=True)
        assert not (Path(outer_dir) / 'autostart').exists()


def test_windows_autostart_is_inert_by_default(monkeypatch):
    def unexpected_import(name):
        pytest.fail(f'Autostart isolation let the Windows writer import {name}')

    monkeypatch.setattr(autostart.sys, 'platform', 'win32')
    monkeypatch.setattr(autostart, 'importlib', SimpleNamespace(import_module=unexpected_import))

    autostart.set_autostart(True, start_minimized=True)

    autostart._set_windows_autostart.assert_called_once_with(True, start_minimized=True)


@pytest.mark.usefixtures('allow_linux_autostart')
def test_linux_autostart_entry_includes_minimized_flag(tmp_path, monkeypatch):
    monkeypatch.setattr(autostart.sys, 'platform', 'linux')
    monkeypatch.setattr(autostart.sys, 'frozen', True, raising=False)
    monkeypatch.setattr(autostart.sys, 'executable', '/opt/Gale Fling/galefling')
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))

    autostart.set_autostart(True, start_minimized=True)

    entry = (tmp_path / 'autostart' / 'galefling.desktop').read_text()
    assert 'Exec="/opt/Gale Fling/galefling" "--autostart" "--start-minimized"' in entry


@pytest.mark.usefixtures('allow_linux_autostart')
def test_linux_appimage_autostart_uses_persistent_image_path(tmp_path, monkeypatch):
    monkeypatch.setattr(autostart.sys, 'platform', 'linux')
    monkeypatch.setattr(autostart.sys, 'frozen', True, raising=False)
    monkeypatch.setattr(autostart.sys, 'executable', '/tmp/.mount_Gale/usr/bin/galefling')
    monkeypatch.setenv('APPIMAGE', '/home/rin/Applications/Gale Fling.AppImage')
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))

    autostart.set_autostart(True, start_minimized=True)

    entry = (tmp_path / 'autostart' / 'galefling.desktop').read_text()
    assert 'Exec="/home/rin/Applications/Gale Fling.AppImage"' in entry
    assert '/tmp/.mount_Gale' not in entry


@pytest.mark.usefixtures('allow_linux_autostart')
def test_linux_source_autostart_uses_absolute_entrypoint(tmp_path, monkeypatch):
    monkeypatch.setattr(autostart.sys, 'platform', 'linux')
    monkeypatch.setattr(autostart.sys, 'frozen', False, raising=False)
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))

    autostart.set_autostart(True, start_minimized=False)

    entry = (tmp_path / 'autostart' / 'galefling.desktop').read_text()
    expected_entrypoint = Path(autostart.__file__).resolve().parents[1] / 'main.py'
    assert f'"{expected_entrypoint}"' in entry
    assert '"-m" "src.main"' not in entry


@pytest.mark.usefixtures('allow_linux_autostart')
def test_linux_autostart_regular_window_and_disable(tmp_path, monkeypatch):
    monkeypatch.setattr(autostart.sys, 'platform', 'linux')
    monkeypatch.setattr(autostart.sys, 'frozen', True, raising=False)
    monkeypatch.setattr(autostart.sys, 'executable', '/opt/galefling')
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))

    autostart.set_autostart(True, start_minimized=False)
    path = Path(tmp_path) / 'autostart' / 'galefling.desktop'
    assert '--autostart' in path.read_text()
    assert '--start-minimized' not in path.read_text()

    autostart.set_autostart(False, start_minimized=False)
    assert not path.exists()


def test_windows_autostart_creates_updates_and_removes_run_value(monkeypatch, use_fake_winreg):
    values = {}

    class FakeKey:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    fake_winreg = SimpleNamespace(
        HKEY_CURRENT_USER=object(),
        KEY_SET_VALUE=2,
        REG_SZ=1,
        CreateKey=lambda *_args: FakeKey(),
        OpenKey=lambda *_args: FakeKey(),
        SetValueEx=lambda _key, name, _reserved, _kind, value: values.__setitem__(name, value),
        DeleteValue=lambda _key, name: values.pop(name),
    )
    monkeypatch.setattr(autostart.sys, 'platform', 'win32')
    monkeypatch.setattr(autostart.sys, 'frozen', True, raising=False)
    monkeypatch.setattr(autostart.sys, 'executable', r'C:\Program Files\GaleFling\GaleFling.exe')
    use_fake_winreg(fake_winreg)

    autostart.set_autostart(True, start_minimized=True)
    assert values['GaleFling'] == (
        r'"C:\Program Files\GaleFling\GaleFling.exe" --autostart --start-minimized'
    )

    autostart.set_autostart(False, start_minimized=False)
    assert values == {}


def test_windows_autostart_disable_tolerates_missing_run_key(monkeypatch, use_fake_winreg):
    fake_winreg = SimpleNamespace(
        HKEY_CURRENT_USER=object(),
        KEY_SET_VALUE=2,
        REG_SZ=1,
        OpenKey=lambda *_args: (_ for _ in ()).throw(FileNotFoundError()),
    )
    monkeypatch.setattr(autostart.sys, 'platform', 'win32')
    use_fake_winreg(fake_winreg)

    autostart.set_autostart(False, start_minimized=False)
