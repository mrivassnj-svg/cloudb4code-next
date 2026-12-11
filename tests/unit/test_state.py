"""Unit tests for lunchrush.state.State — load/save and defaults."""

import json

from lunchrush.state import State


def test_load_meta_defaults_on_missing_file(fresh_state):
    assert not fresh_state.meta_path.exists()
    meta = fresh_state.load_meta()
    assert meta == {
        "provisioned": False,
        "business": "LunchRush",
        "photos": [],
        "orders_expected": 0,
        "fault": None,
    }


def test_is_provisioned_false_on_fresh_state(fresh_state):
    assert fresh_state.is_provisioned() is False


def test_save_and_load_meta_round_trip(tmp_path):
    state = State(tmp_path / "lunchrush_state")
    meta = {"provisioned": True, "business": "Pedal & Wrench",
            "photos": [{"key": "photos/bike.png", "sha256": "abc"}],
            "orders_expected": 4, "fault": None,
            "boundary": {"client": "customer phone",
                         "server": "ordering app",
                         "cloud": "cloud, not used yet",
                         "cloud_created": False}}
    state.save_meta(meta)
    # A new State object on the same directory reads the same metadata.
    assert State(tmp_path / "lunchrush_state").load_meta() == meta
    assert State(tmp_path / "lunchrush_state").is_provisioned() is True


def test_save_meta_creates_directories(tmp_path):
    state = State(tmp_path / "deep" / "lunchrush_state")
    assert not state.root.exists()
    state.save_meta({"provisioned": False})
    assert state.meta_path.exists()
    assert json.loads(state.meta_path.read_text())["provisioned"] is False


def test_state_paths_all_live_under_root(tmp_path):
    state = State(tmp_path / "lunchrush_state")
    for attr in ("bucket_dir", "db_path", "iam_path", "meta_path",
                 "telemetry_path", "venture_path", "tutor_log_path",
                 "student_path", "progress_path"):
        assert str(getattr(state, attr)).startswith(str(state.root))


def test_ensure_dirs_creates_bucket_dir(fresh_state):
    assert not fresh_state.bucket_dir.exists()
    fresh_state.ensure_dirs()
    assert fresh_state.bucket_dir.is_dir()
    assert fresh_state.root.is_dir()
