import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.core import autostart

_FUNCTIONAL_DIR = Path(__file__).resolve().with_name('functional')


@pytest.fixture(autouse=True, scope='session')
def _redirect_ad_hoc_tempfile_dir(tmp_path_factory):
    """Redirect tempfile.NamedTemporaryFile()/mkstemp() (no explicit dir=) into
    pytest's own managed temp area for the whole session.

    Several production code paths (image_processor.py, video_processor.py)
    create real images/videos via `tempfile.NamedTemporaryFile(delete=False)`
    without an explicit `dir=`, so they land in the shared OS temp dir where
    nothing ever cleans them up — unlike pytest's own `tmp_path`, which is
    rotated automatically (last 3 runs kept). Setting `tempfile.tempdir`
    redirects any such call for the rest of the process into a location
    pytest already manages, without touching the calling code.
    """
    shared_dir = tmp_path_factory.mktemp('shared_tempfile_dir', numbered=False)
    original = tempfile.tempdir
    tempfile.tempdir = str(shared_dir)
    yield
    tempfile.tempdir = original


@pytest.hookimpl(tryfirst=True)
def pytest_collection_finish(session):
    """Redirect the unit profile as soon as the final test selection is known."""
    if not session.items:
        return
    functional_items = [item for item in session.items if item.path.is_relative_to(_FUNCTIONAL_DIR)]
    if functional_items:
        if len(functional_items) != len(session.items):
            pytest.exit(
                'Unit and functional tests must be run separately: use `make test` for unit '
                'tests and `make test-functional` for functional tests.',
                returncode=4,
            )
        return

    # The final selection is known after deselection. Set the paths before
    # runtest fixtures, including pytest-qt's QApplication, are set up.
    # Pytest attaches the factory used by tmp_path_factory during configure.
    tmp_path_factory = getattr(session.config, '_tmp_path_factory', None)
    if tmp_path_factory is None:
        pytest.exit(
            "Unit-test isolation needs pytest's tmpdir plugin (do not disable it with -p no:tmpdir)",
            returncode=4,
        )
    patcher = pytest.MonkeyPatch()
    session.config.add_cleanup(patcher.undo)
    for name, dirname in (
        ('HOME', 'home'),
        ('XDG_CONFIG_HOME', 'xdg-config'),
        ('XDG_DATA_HOME', 'xdg-data'),
        ('XDG_CACHE_HOME', 'xdg-cache'),
    ):
        patcher.setenv(name, str(tmp_path_factory.mktemp(dirname)))

    if sys.platform == 'win32':
        patcher.setenv('USERPROFILE', os.environ['HOME'])
        patcher.setenv('APPDATA', str(tmp_path_factory.mktemp('appdata-roaming')))
        patcher.setenv('LOCALAPPDATA', str(tmp_path_factory.mktemp('appdata-local')))


@pytest.fixture(autouse=True)
def isolate_autostart(request, monkeypatch):
    """Record login-entry requests without letting ordinary unit tests write them."""
    if request.node.path.is_relative_to(_FUNCTIONAL_DIR):
        return

    real_writers = autostart._set_linux_autostart, autostart._set_windows_autostart
    monkeypatch.setattr(autostart, '_set_linux_autostart', Mock(return_value=None))
    monkeypatch.setattr(autostart, '_set_windows_autostart', Mock(return_value=None))
    return real_writers


@pytest.fixture
def allow_linux_autostart(isolate_autostart, monkeypatch, tmp_path_factory):
    """Let integration tests exercise the desktop entry inside pytest's temp root."""
    write_linux, _ = isolate_autostart
    temp_root = tmp_path_factory.getbasetemp().resolve()

    def write_in_sandbox(enabled, *, start_minimized):
        path = autostart._linux_autostart_path().resolve()
        assert path.is_relative_to(temp_root), f'Autostart path outside pytest temp root: {path}'
        write_linux(enabled, start_minimized=start_minimized)

    monkeypatch.setattr(autostart, '_set_linux_autostart', write_in_sandbox)


def pytest_configure():
    _no_display = (
        sys.platform == 'linux'
        and not os.environ.get('DISPLAY')
        and not os.environ.get('WAYLAND_DISPLAY')
    )
    _is_ci = os.environ.get('GITHUB_ACTIONS') == 'true' or os.environ.get('CI') == 'true'

    if _is_ci or _no_display:
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

    # When running without a GPU (CI, devcontainer, headless Linux), disable the
    # Chromium sandbox and GPU acceleration so that importing QtWebEngineWidgets
    # does not cause a fatal abort when QApplication is created.  Unit tests do
    # not use WebEngine at all, but some GUI modules import base_webview at
    # module level, which loads the WebEngine Qt module into the process.
    if _is_ci or _no_display or _is_container():
        os.environ.setdefault(
            'QTWEBENGINE_CHROMIUM_FLAGS',
            '--no-sandbox --disable-gpu --disable-software-rasterizer',
        )

    # Qt requires this before the QApplication exists, or any later import of
    # QtWebEngineWidgets raises ImportError.  Several GUI modules import
    # WebEngine lazily inside a handler, so without this a test file passes or
    # fails depending on whether some *other* file happened to import WebEngine
    # earlier in the session — `pytest tests/` passed while
    # `pytest tests/test_settings_dialog.py` did not.
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication

    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)


def _is_container() -> bool:
    """Return True when running inside a container (Docker / devcontainer)."""
    # /.dockerenv is created by Docker; cgroup v2 controllers list 'docker' or 'containerd'.
    if os.path.exists('/.dockerenv'):
        return True
    try:
        with open('/proc/1/cgroup') as fh:
            return any(kw in fh.read() for kw in ('docker', 'containerd', 'lxc'))
    except OSError:
        return False
