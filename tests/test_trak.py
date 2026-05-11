"""Tests for trak time tracker."""
import json
import os
import sys
import time
import tempfile
from pathlib import Path
from types import SimpleNamespace
from datetime import datetime, timezone, timedelta

# Use temp dir for all tests
TMPDIR = tempfile.mkdtemp()
os.environ["TRAK_DIR"] = TMPDIR

sys.path.insert(0, str(Path(__file__).parent.parent))
import trak as t


def reset():
    (Path(TMPDIR) / "log.json").unlink(missing_ok=True)
    (Path(TMPDIR) / "state.json").unlink(missing_ok=True)


def test_start_stop_creates_entry():
    reset()
    t.ensure_dir()

    args = SimpleNamespace(project="myproject", note=["doing", "work"])
    t.cmd_start(args)

    state = t.load_state()
    assert state["active"]["project"] == "myproject"
    assert state["active"]["note"] == "doing work"

    t.cmd_stop(SimpleNamespace())
    log = t.load_log()
    assert len(log) == 1
    assert log[0]["project"] == "myproject"
    assert log[0]["duration_seconds"] >= 0


def test_start_when_already_active(capsys):
    reset()
    t.ensure_dir()
    t.cmd_start(SimpleNamespace(project="proj", note=[]))
    import pytest
    with pytest.raises(SystemExit):
        t.cmd_start(SimpleNamespace(project="proj2", note=[]))


def test_stop_when_nothing_running(capsys):
    reset()
    import pytest
    with pytest.raises(SystemExit):
        t.cmd_stop(SimpleNamespace())


def test_status_when_active(capsys):
    reset()
    t.ensure_dir()
    t.cmd_start(SimpleNamespace(project="coding", note=["tests"]))
    t.cmd_status(SimpleNamespace())
    out = capsys.readouterr().out
    assert "coding" in out
    t.cmd_stop(SimpleNamespace())


def test_summary(capsys):
    reset()
    t.ensure_dir()
    # Insert fake entries
    entries = [
        {"project": "alpha", "note": "", "start": (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat(),
         "end": datetime.now(timezone.utc).isoformat(), "duration_seconds": 3600},
        {"project": "beta", "note": "", "start": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat(),
         "end": datetime.now(timezone.utc).isoformat(), "duration_seconds": 1800},
    ]
    t.save_log(entries)
    t.cmd_summary(SimpleNamespace(today=False, week=False))
    out = capsys.readouterr().out
    assert "alpha" in out
    assert "beta" in out
    assert "1h 00m" in out


def test_delete_last(capsys):
    reset()
    t.ensure_dir()
    entries = [
        {"project": "alpha", "duration_seconds": 100, "start": "2026-01-01T00:00:00+00:00", "note": ""},
        {"project": "beta", "duration_seconds": 200, "start": "2026-01-02T00:00:00+00:00", "note": ""},
    ]
    t.save_log(entries)
    t.cmd_delete(SimpleNamespace(last=True))
    log = t.load_log()
    assert len(log) == 1
    assert log[0]["project"] == "alpha"


def test_duration_str():
    assert t.duration_str(3661) == "1h 01m"
    assert t.duration_str(90) == "1m 30s"
    assert t.duration_str(3600) == "1h 00m"
