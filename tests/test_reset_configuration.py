"""Tests for Settings > Reset Configuration menu action."""

import pytest
from PyQt6.QtWidgets import QMessageBox

import src.gui.main_window as _main_window_module
from src.gui.main_window import MainWindow
from src.utils.constants import AccountConfig

# ── Minimal stubs ────────────────────────────────────────────────────────────


class _AuthStub:
    """Minimal auth manager stub that tracks clear_all_credentials calls."""

    def __init__(self):
        self._cleared = False
        self._accounts: list[AccountConfig] = [
            AccountConfig(platform_id='twitter', account_id='twitter_1', profile_name='user')
        ]

    def get_accounts(self):
        return list(self._accounts)

    def get_account(self, account_id):
        for a in self._accounts:
            if a.account_id == account_id:
                return a
        return None

    def get_accounts_for_platform(self, platform_id):
        return [a for a in self._accounts if a.platform_id == platform_id]

    def get_account_credentials(self, account_id):
        return None

    def has_twitter_auth(self):
        return True

    def has_bluesky_auth(self):
        return False

    def has_bluesky_auth_alt(self):
        return False

    def get_twitter_auth(self):
        return {'api_key': 'k', 'username': 'user'}

    def get_bluesky_auth(self):
        return None

    def get_bluesky_auth_alt(self):
        return None

    def get_twitter_app_credentials(self):
        return None

    def clear_all_credentials(self):
        self._cleared = True
        self._accounts = []


class _ConfigStub:
    def __init__(self):
        self.last_selected_platforms = ['twitter']
        self.last_image_directory = ''
        self.auto_save_draft = False
        self.draft_interval = 30
        self.auto_check_updates = False
        self.allow_prerelease_updates = False
        self.window_geometry = {'x': 0, 'y': 0, 'width': 800, 'height': 600}
        self.preview_worker_count = 2
        self.log_upload_endpoint = 'https://example.invalid'
        self.log_upload_enabled = True
        self.debug_mode = False
        self.autostart_enabled = False
        self.autostart_launch_mode = 'tray'
        self._reset_called = False

    def save(self):
        pass

    def set(self, key, value):
        setattr(self, key, value)

    def reset_to_defaults(self):
        self._reset_called = True
        # Mirrors config_manager.DEFAULT_CONFIG's actual defaults, since the
        # real reset_to_defaults() re-derives every field from that dict.
        self.autostart_enabled = True
        self.autostart_launch_mode = 'tray'


class _DummyWindow(MainWindow):
    def _check_first_run(self):
        pass


@pytest.fixture
def reset_messages(monkeypatch):
    messages = []

    def capture_message(message_box):
        messages.append((message_box.windowTitle(), message_box.text()))
        return QMessageBox.StandardButton.Yes

    monkeypatch.setattr(_main_window_module.QMessageBox, 'exec', capture_message)
    return messages


def _find_menu_action(window, menu_text, action_text):
    for menu_action in window.menuBar().actions():
        if menu_action.text() != menu_text:
            continue
        menu = menu_action.menu()
        if menu is None:
            continue
        for action in menu.actions():
            if action.text() == action_text:
                return action
    raise AssertionError(f'Action not found: {menu_text} > {action_text}')


# ── Tests ────────────────────────────────────────────────────────────────────


def test_reset_configuration_menu_item_exists(qtbot):
    window = _DummyWindow(_ConfigStub(), _AuthStub())
    qtbot.addWidget(window)
    # Should not raise
    action = _find_menu_action(window, 'Settings', 'Reset Configuration...')
    assert action is not None


def test_reset_configuration_logs_selection(qtbot, monkeypatch):
    logged = []

    class _Logger:
        def info(self, msg):
            logged.append(msg)

        def warning(self, msg):
            pass

        def debug(self, msg):
            pass

    monkeypatch.setattr('src.gui.main_window.get_logger', lambda: _Logger())
    monkeypatch.setattr(
        MainWindow,
        '_reset_configuration',
        lambda self: logged.append('User selected Settings > Reset Configuration...'),
    )

    window = _DummyWindow(_ConfigStub(), _AuthStub())
    qtbot.addWidget(window)

    action = _find_menu_action(window, 'Settings', 'Reset Configuration...')
    action.trigger()

    assert 'User selected Settings > Reset Configuration...' in logged


def test_reset_configuration_cancelled_does_nothing(qtbot, monkeypatch, tmp_path):
    auth = _AuthStub()
    config = _ConfigStub()

    # Simulate user clicking "No"
    monkeypatch.setattr(
        _main_window_module.QMessageBox,
        'exec',
        lambda self: QMessageBox.StandardButton.No,
    )
    monkeypatch.setattr('src.gui.main_window.get_app_data_dir', lambda: tmp_path)

    window = _DummyWindow(config, auth)
    qtbot.addWidget(window)

    window._reset_configuration()

    assert auth._cleared is False
    assert config._reset_called is False


def test_reset_configuration_confirmation_describes_all_webview_sessions(qtbot, monkeypatch):
    window = _DummyWindow(_ConfigStub(), _AuthStub())
    qtbot.addWidget(window)
    captured = []
    monkeypatch.setattr(window, '_show_message_box', lambda *args, **kwargs: captured.append(args))

    window._reset_configuration()

    message = captured[0][1]
    assert 'All stored WebView sessions' in message
    assert 'platforms GaleFling no longer supports' in message
    assert 'log in again on every platform' in message


def test_reset_configuration_confirmed_clears_credentials_and_config(qtbot, monkeypatch, tmp_path):
    auth = _AuthStub()
    config = _ConfigStub()

    # Simulate user clicking "Yes"
    monkeypatch.setattr(
        _main_window_module.QMessageBox,
        'exec',
        lambda self: QMessageBox.StandardButton.Yes,
    )
    monkeypatch.setattr('src.gui.main_window.get_app_data_dir', lambda: tmp_path)

    window = _DummyWindow(config, auth)
    qtbot.addWidget(window)

    window._reset_configuration()

    assert auth._cleared is True
    assert config._reset_called is True


def test_reset_configuration_destroys_webview_profiles(
    qtbot, monkeypatch, tmp_path, reset_messages
):
    auth = _AuthStub()
    config = _ConfigStub()

    # Create fake webprofile directories
    webprofiles_dir = tmp_path / 'webprofiles'
    (webprofiles_dir / 'fetlife_1').mkdir(parents=True)
    (webprofiles_dir / 'onlyfans_1').mkdir(parents=True)
    (webprofiles_dir / 'fetlife_1' / 'Cookies').write_bytes(b'fake')

    evicted = []
    monkeypatch.setattr(
        _main_window_module.BaseWebViewPlatform,
        '_evict_profile',
        classmethod(lambda cls, account_id: evicted.append(account_id)),
    )
    monkeypatch.setattr('src.gui.main_window.get_app_data_dir', lambda: tmp_path)

    window = _DummyWindow(config, auth)
    qtbot.addWidget(window)

    window._reset_configuration()

    assert not (webprofiles_dir / 'fetlife_1').exists()
    assert not (webprofiles_dir / 'onlyfans_1').exists()
    assert set(evicted) == {'fetlife_1', 'onlyfans_1'}
    assert reset_messages[-1] == (
        'Configuration Reset',
        'All credentials have been removed and settings reset to defaults.\n\n'
        'Please restart the app or run the Setup Wizard to reconfigure.',
    )


def test_reset_configuration_reports_profile_deletion_failure(
    qtbot, monkeypatch, tmp_path, reset_messages
):
    auth = _AuthStub()
    config = _ConfigStub()
    webprofiles_dir = tmp_path / 'webprofiles'
    failed_profile = webprofiles_dir / 'fansly_1'
    removable_profiles = [webprofiles_dir / 'fetlife_1', webprofiles_dir / 'onlyfans_1']
    for profile_dir in [failed_profile, *removable_profiles]:
        profile_dir.mkdir(parents=True)

    rmtree = _main_window_module.shutil.rmtree

    def remove_profile(path, *args, **kwargs):
        if path == failed_profile:
            raise PermissionError('Profile is locked')
        return rmtree(path, *args, **kwargs)

    monkeypatch.setattr(_main_window_module.shutil, 'rmtree', remove_profile)
    monkeypatch.setattr(_main_window_module, 'get_app_data_dir', lambda: tmp_path)
    monkeypatch.setattr(_main_window_module, 'set_autostart', lambda *args, **kwargs: None)
    window = _DummyWindow(config, auth)
    qtbot.addWidget(window)

    window._reset_configuration()

    assert auth._cleared is True
    assert config._reset_called is True
    assert failed_profile.is_dir()
    assert all(not profile.exists() for profile in removable_profiles)
    title, message = reset_messages[-1]
    assert title == 'Configuration Reset'
    assert f'{failed_profile.name} (PermissionError)' in message
    assert all(profile.name not in message for profile in removable_profiles)


def test_reset_configuration_works_without_webprofiles_dir(qtbot, monkeypatch, tmp_path):
    """Reset should not error when no webprofiles directory exists yet."""
    auth = _AuthStub()
    config = _ConfigStub()

    monkeypatch.setattr(
        _main_window_module.QMessageBox,
        'exec',
        lambda self: QMessageBox.StandardButton.Yes,
    )
    monkeypatch.setattr('src.gui.main_window.get_app_data_dir', lambda: tmp_path)

    window = _DummyWindow(config, auth)
    qtbot.addWidget(window)

    # Should not raise
    window._reset_configuration()

    assert auth._cleared is True
    assert config._reset_called is True


def test_reset_configuration_syncs_autostart_to_reset_default(qtbot, monkeypatch, tmp_path):
    """Reset re-enables autostart per the new default, not just disables it.

    The OS-level entry is synced to whatever reset_to_defaults() leaves in
    config, in either direction, rather than only ever turning it off -- see
    main_window.py's _reset_configuration.
    """
    auth = _AuthStub()
    config = _ConfigStub()
    config.autostart_enabled = False  # pre-reset state; reset should still enable it
    autostart_calls = []

    monkeypatch.setattr(
        _main_window_module.QMessageBox,
        'exec',
        lambda self: QMessageBox.StandardButton.Yes,
    )
    monkeypatch.setattr('src.gui.main_window.get_app_data_dir', lambda: tmp_path)
    monkeypatch.setattr(
        _main_window_module,
        'set_autostart',
        lambda enabled, *, start_minimized: autostart_calls.append((enabled, start_minimized)),
    )

    window = _DummyWindow(config, auth)
    qtbot.addWidget(window)

    window._reset_configuration()

    assert autostart_calls == [(True, True)]
    assert auth._cleared is True
    assert config._reset_called is True
