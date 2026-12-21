import json

from calc.history import HistoryStore, default_history_path


def make(tmp_path, **kwargs):
    return HistoryStore(tmp_path / "data" / "history.json", **kwargs)


def test_missing_file_gives_empty_history(tmp_path):
    store = make(tmp_path)
    assert store.entries == []
    assert len(store) == 0


def test_add_creates_file_and_parent_dirs(tmp_path):
    store = make(tmp_path)
    store.add("1+1", "2")
    assert store.path.exists()
    data = json.loads(store.path.read_text(encoding="utf-8"))
    assert data[0]["expression"] == "1+1"
    assert data[0]["result"] == "2"
    assert data[0]["timestamp"]


def test_round_trip_persistence(tmp_path):
    store = make(tmp_path)
    store.add("1250×18%", "225")
    store.add("2+3", "5")
    reloaded = make(tmp_path)
    assert [(e["expression"], e["result"]) for e in reloaded.entries] == [
        ("1250×18%", "225"),
        ("2+3", "5"),
    ]


def test_unicode_is_stored_readably(tmp_path):
    store = make(tmp_path)
    store.add("6×7", "42")
    assert "6×7" in store.path.read_text(encoding="utf-8")


def test_max_entries_keeps_newest(tmp_path):
    store = make(tmp_path, max_entries=3)
    for i in range(5):
        store.add(f"{i}+0", str(i))
    assert [e["result"] for e in store.entries] == ["2", "3", "4"]
    assert [e["result"] for e in make(tmp_path, max_entries=3).entries] == ["2", "3", "4"]


def test_default_cap_is_100(tmp_path):
    store = make(tmp_path)
    for i in range(105):
        store.entries  # exercise copy accessor
        store._entries.append({"expression": str(i), "result": str(i), "timestamp": ""})
    store.add("x", "y")
    assert len(store) == 100
    assert store.entries[-1]["expression"] == "x"


def test_clear_empties_and_persists(tmp_path):
    store = make(tmp_path)
    store.add("1+1", "2")
    store.clear()
    assert store.entries == []
    assert make(tmp_path).entries == []


def test_entries_returns_copies(tmp_path):
    store = make(tmp_path)
    store.add("1+1", "2")
    store.entries[0]["result"] = "tampered"
    store.entries.append({})
    assert store.entries[0]["result"] == "2"
    assert len(store) == 1


# --- corrupt / hostile files ------------------------------------------------

def _write(tmp_path, text):
    path = tmp_path / "data" / "history.json"
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_corrupt_json_is_ignored_and_quarantined(tmp_path):
    path = _write(tmp_path, "{not json at all")
    store = HistoryStore(path)
    assert store.entries == []
    assert not path.exists()
    assert path.with_name("history.json.corrupt").read_text(encoding="utf-8") == "{not json at all"


def test_store_is_usable_after_corruption(tmp_path):
    path = _write(tmp_path, "garbage")
    store = HistoryStore(path)
    store.add("1+1", "2")
    assert HistoryStore(path).entries[0]["result"] == "2"


def test_truncated_json_handled(tmp_path):
    path = _write(tmp_path, '[{"expression": "1+1", "result": "2"')
    assert HistoryStore(path).entries == []


def test_empty_file_handled(tmp_path):
    path = _write(tmp_path, "")
    assert HistoryStore(path).entries == []


def test_wrong_top_level_type_handled(tmp_path):
    path = _write(tmp_path, '{"expression": "1+1", "result": "2"}')
    assert HistoryStore(path).entries == []


def test_invalid_entries_are_skipped_valid_kept(tmp_path):
    payload = [
        {"expression": "1+1", "result": "2", "timestamp": "t"},
        "string",
        42,
        None,
        {"expression": "no result"},
        {"expression": 1, "result": 2},
        {"expression": "3+3", "result": "6"},
    ]
    path = _write(tmp_path, json.dumps(payload))
    store = HistoryStore(path)
    assert [e["expression"] for e in store.entries] == ["1+1", "3+3"]
    assert store.entries[1]["timestamp"] == ""


def test_non_utf8_file_handled(tmp_path):
    path = tmp_path / "data" / "history.json"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"\xff\xfe\x00bad")
    assert HistoryStore(path).entries == []


def test_oversized_file_is_trimmed_on_load(tmp_path):
    payload = [{"expression": str(i), "result": str(i)} for i in range(10)]
    path = _write(tmp_path, json.dumps(payload))
    store = HistoryStore(path, max_entries=4)
    assert [e["result"] for e in store.entries] == ["6", "7", "8", "9"]


def test_save_failure_does_not_raise(tmp_path):
    blocker = tmp_path / "blocker"
    blocker.write_text("i am a file, not a directory")
    store = HistoryStore(blocker / "sub" / "history.json")
    store.add("1+1", "2")  # cannot create the directory; must not raise
    assert store.save() is False
    assert len(store) == 1  # still usable in memory


def test_no_temp_files_left_behind(tmp_path):
    store = make(tmp_path)
    store.add("1+1", "2")
    assert [p.name for p in store.path.parent.iterdir()] == ["history.json"]


# --- default path -----------------------------------------------------------

def test_default_path_uses_xdg_data_home(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    assert default_history_path() == tmp_path / "calc-hypr" / "history.json"


def test_default_path_falls_back_to_home(monkeypatch, tmp_path):
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    assert default_history_path() == tmp_path / ".local" / "share" / "calc-hypr" / "history.json"
