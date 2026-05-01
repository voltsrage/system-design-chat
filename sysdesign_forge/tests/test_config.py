"""Settings and database path resolution."""

from __future__ import annotations

from pathlib import Path

import pytest

from sysdesign_forge import config


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> None:
    config.get_settings.cache_clear()
    yield
    config.get_settings.cache_clear()


def test_database_path_defaults_to_sysdesign_db_under_app_root(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("SYSDESIGN_DB_PATH", raising=False)
    expected = (config._FORGE_APP_ROOT / "sysdesign.db").resolve()
    assert Path(config.get_settings().database_path) == expected


def test_database_path_explicit_sysdesign_db_same_as_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SYSDESIGN_DB_PATH", "sysdesign.db")
    expected = (config._FORGE_APP_ROOT / "sysdesign.db").resolve()
    assert Path(config.get_settings().database_path) == expected


def test_database_path_absolute_passthrough(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    abs_path = tmp_path / "custom.db"
    monkeypatch.setenv("SYSDESIGN_DB_PATH", str(abs_path))
    assert Path(config.get_settings().database_path) == abs_path.resolve()
