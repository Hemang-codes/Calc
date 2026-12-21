import json

import pytest

from calc.settings import DEFAULT_THEME, Settings, default_settings_path


def test_defaults_to_system_theme(tmp_path):
    assert Settings(tmp_path / "s.json").theme == DEFAULT_THEME == "system"


@pytest.mark.parametrize("theme", ["light", "dark", "system"])
def test_theme_round_trip(tmp_path, theme):
    path = tmp_path / "nested" / "s.json"
    settings = Settings(path)
    settings.theme = theme
    assert settings.save() is True
    assert Settings(path).theme == theme


def test_invalid_theme_rejected(tmp_path):
    settings = Settings(tmp_path / "s.json")
    with pytest.raises(ValueError):
        settings.theme = "purple"
    assert settings.theme == "system"


@pytest.mark.parametrize("text", [
    "", "{broken", "[]", '"dark"', "null",
    json.dumps({"theme": "neon"}), json.dumps({"theme": 3}), json.dumps({"other": 1}),
])
def test_corrupt_or_invalid_file_falls_back(tmp_path, text):
    path = tmp_path / "s.json"
    path.write_text(text, encoding="utf-8")
    assert Settings(path).theme == "system"


def test_non_utf8_file_falls_back(tmp_path):
    path = tmp_path / "s.json"
    path.write_bytes(b"\xff\xfe\x00")
    assert Settings(path).theme == "system"


def test_save_failure_does_not_raise(tmp_path):
    blocker = tmp_path / "blocker"
    blocker.write_text("file")
    settings = Settings(blocker / "sub" / "s.json")
    settings.theme = "dark"
    assert settings.save() is False
    assert settings.theme == "dark"


def test_no_temp_files_left_behind(tmp_path):
    settings = Settings(tmp_path / "s.json")
    settings.theme = "light"
    settings.save()
    assert [p.name for p in tmp_path.iterdir()] == ["s.json"]


def test_default_path_uses_xdg_data_home(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    assert default_settings_path() == tmp_path / "calc-hypr" / "settings.json"
