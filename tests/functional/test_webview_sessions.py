"""Functional tests for WebView platform session validation.

These tests verify that WebView platforms have valid session cookies
stored in the GaleFling data directory. They exercise the same session
checking logic that the app uses to determine login status.

Uses the platform's default application data directory unless GALEFLING_DATA_DIR overrides it.
"""

from pathlib import Path
from unittest.mock import patch

import pytest

from src.platforms.fansly import FanslyPlatform
from src.platforms.fetlife import FetLifePlatform
from src.platforms.onlyfans import OnlyFansPlatform
from tests.functional.conftest import skip_if_no_cookie_db

# ── Helpers ──────────────────────────────────────────────────────────


def _cookie_db_path(data_dir: Path, account_id: str) -> Path:
    return data_dir / 'webprofiles' / account_id / 'Cookies'


# ── OnlyFans ─────────────────────────────────────────────────────────


@pytest.mark.functional
@pytest.mark.non_mutating
@pytest.mark.disabled_platform
class TestOnlyFansSession:
    """OnlyFans WebView session validation."""

    def test_session_cookies_exist(self, galefling_data_dir):
        """Verify that the OnlyFans account has a cookie database."""
        skip_if_no_cookie_db(galefling_data_dir, 'onlyfans_1', 'OnlyFans')
        assert _cookie_db_path(galefling_data_dir, 'onlyfans_1').stat().st_size > 0

    def test_has_valid_session(self, galefling_data_dir):
        """Verify has_valid_session() returns True for the OnlyFans account."""
        skip_if_no_cookie_db(galefling_data_dir, 'onlyfans_1', 'OnlyFans')
        platform = OnlyFansPlatform(account_id='onlyfans_1')
        with patch('src.platforms.base_webview.get_app_data_dir', return_value=galefling_data_dir):
            assert platform.has_valid_session(), 'OnlyFans session invalid'

    def test_platform_specs(self, galefling_data_dir):
        """Verify platform specs are consistent."""
        platform = OnlyFansPlatform(account_id='onlyfans_1')
        specs = platform.get_specs()
        assert specs.platform_name == 'OnlyFans'
        assert specs.api_type == 'webview'
        assert specs.has_cloudflare
        assert specs.max_accounts == 1


# ── Fansly ───────────────────────────────────────────────────────────


@pytest.mark.functional
@pytest.mark.non_mutating
@pytest.mark.disabled_platform
class TestFanslySession:
    """Fansly WebView session validation."""

    def test_session_cookies_exist(self, galefling_data_dir):
        """Verify that the Fansly account has a cookie database."""
        skip_if_no_cookie_db(galefling_data_dir, 'fansly_1', 'Fansly')
        assert _cookie_db_path(galefling_data_dir, 'fansly_1').stat().st_size > 0

    def test_has_valid_session(self, galefling_data_dir):
        """Verify has_valid_session() returns True for the Fansly account."""
        skip_if_no_cookie_db(galefling_data_dir, 'fansly_1', 'Fansly')
        platform = FanslyPlatform(account_id='fansly_1')
        with patch('src.platforms.base_webview.get_app_data_dir', return_value=galefling_data_dir):
            assert platform.has_valid_session(), 'Fansly session invalid'

    def test_platform_specs(self, galefling_data_dir):
        """Verify platform specs are consistent."""
        platform = FanslyPlatform(account_id='fansly_1')
        specs = platform.get_specs()
        assert specs.platform_name == 'Fansly'
        assert specs.api_type == 'webview'
        assert specs.has_cloudflare
        assert specs.max_accounts == 1


# ── FetLife ──────────────────────────────────────────────────────────


@pytest.mark.functional
@pytest.mark.non_mutating
class TestFetLifeSession:
    """FetLife WebView session validation."""

    def test_session_cookies_exist(self, galefling_data_dir):
        """Verify that the FetLife account has a cookie database."""
        skip_if_no_cookie_db(galefling_data_dir, 'fetlife_1', 'FetLife')
        assert _cookie_db_path(galefling_data_dir, 'fetlife_1').stat().st_size > 0

    def test_has_valid_session(self, galefling_data_dir):
        """Verify has_valid_session() returns True for the FetLife account."""
        skip_if_no_cookie_db(galefling_data_dir, 'fetlife_1', 'FetLife')
        platform = FetLifePlatform(account_id='fetlife_1')
        with patch('src.platforms.base_webview.get_app_data_dir', return_value=galefling_data_dir):
            assert platform.has_valid_session(), 'FetLife session invalid'

    def test_platform_specs(self, galefling_data_dir):
        """Verify platform specs are consistent."""
        platform = FetLifePlatform(account_id='fetlife_1')
        specs = platform.get_specs()
        assert specs.platform_name == 'FetLife'
        assert specs.api_type == 'webview'
        assert specs.supports_text_with_media
        assert specs.max_accounts == 1
