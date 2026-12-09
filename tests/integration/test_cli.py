"""CLI integration tests — end-to-end workflows through lunchrush.cli.main.

Every test uses a fresh tmp_path state dir (``--dir``) and nothing else:
no network, no Blender, no real AWS.
"""

import contextlib
import hashlib
import io
import json

import pytest

from lunchrush import bucket, venture
from lunchrush.cli import main
from lunchrush.state import State


def run_cli(state_dir, *args):
    """Run cli.main(argv) with --dir, capturing stdout. Returns (rc, text)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = main(["--dir", str(state_dir), *args])
    return rc, buf.getvalue()


@pytest.fixture
def provisioned(fresh_state):
    """A state dir provisioned with photos + orders (rubric 6/6)."""
    rc, _ = run_cli(fresh_state, "provision")
    assert rc == 0
    rc, _ = run_cli(fresh_state, "store-photos")
    assert rc == 0
    rc, _ = run_cli(fresh_state, "store-orders")
    assert rc == 0
    return fresh_state


def test_provision_store_photos_store_orders_rubric_6_of_6(fresh_state):
    rc, out = run_cli(fresh_state, "provision")
    assert rc == 0
    assert "Provisioned LunchRush sandbox" in out

    rc, out = run_cli(fresh_state, "store-photos")
    assert rc == 0
    assert "Stored 3 menu photos" in out

    rc, out = run_cli(fresh_state, "store-orders")
    assert rc == 0
    assert "Stored 4 order record(s)" in out

    rc, out = run_cli(fresh_state, "rubric")
    assert rc == 0
    assert "Result: 6/6 checks passed." in out


def test_fault_orders_in_bucket_drops_rubric_then_fix_restores(provisioned):
    rc, out = run_cli(provisioned, "rubric")
    assert rc == 0 and "Result: 6/6 checks passed." in out

    rc, out = run_cli(provisioned, "inject-fault", "orders-in-bucket")
    assert rc == 0
    assert "FAULT INJECTED" in out

    rc, out = run_cli(provisioned, "rubric")
    assert rc == 1  # rubric exits non-zero while the fault is active
    assert "Result: 6/6 checks passed." not in out
    assert "FAIL" in out
    assert "orders-not-in-bucket" in out

    rc, out = run_cli(provisioned, "fix", "orders")
    assert rc == 0
    assert "REPAIRED" in out

    rc, out = run_cli(provisioned, "rubric")
    assert rc == 0
    assert "Result: 6/6 checks passed." in out


def test_fault_revoke_read_drops_rubric_then_fix_restores(provisioned):
    rc, out = run_cli(provisioned, "inject-fault", "revoke-read")
    assert rc == 0
    assert "FAULT INJECTED" in out

    rc, out = run_cli(provisioned, "rubric")
    assert rc == 1
    assert "Result: 6/6 checks passed." not in out
    assert "bucket-readable-by-app" in out

    rc, out = run_cli(provisioned, "fix", "permissions")
    assert rc == 0
    assert "REPAIRED" in out

    rc, out = run_cli(provisioned, "rubric")
    assert rc == 0
    assert "Result: 6/6 checks passed." in out


def test_get_photo_retrieves_stored_photo_whole(provisioned):
    state = State(provisioned)
    expected = bucket.get(state, "photos/burger.png")
    expected_sha = hashlib.sha256(expected).hexdigest()[:16]

    rc, out = run_cli(provisioned, "get-photo", "photos/burger.png")
    assert rc == 0
    assert f"{len(expected)} bytes" in out
    assert expected_sha in out
    assert "whole file, intact" in out

    rc, out = run_cli(provisioned, "get-photo", "photos/nope.png")
    assert rc == 1
    assert "FAILED" in out


def test_query_orders_by_customer_and_by_time_window(provisioned):
    rc, out = run_cli(provisioned, "query-orders", "--customer", "Jordan")
    assert rc == 0
    assert "2 order(s) found." in out
    assert "Burger + Drink" in out
    assert "Burger + Salad" in out

    rc, out = run_cli(provisioned, "query-orders")
    assert rc == 0
    assert "4 order(s) found." in out

    rc, out = run_cli(provisioned, "query-orders", "--customer", "Nobody")
    assert rc == 0
    assert "No orders matched." in out


def test_status_and_telemetry_run_without_error(fresh_state):
    # Fresh state, before anything is provisioned.
    rc, out = run_cli(fresh_state, "status")
    assert rc == 0
    assert "provisioned: False" in out

    rc, out = run_cli(fresh_state, "telemetry")
    assert rc == 0
    assert "No telemetry recorded yet." in out

    # After a provisioned run, both still run and report real activity.
    run_cli(fresh_state, "provision")
    run_cli(fresh_state, "store-photos")
    run_cli(fresh_state, "store-orders")
    rc, out = run_cli(fresh_state, "status")
    assert rc == 0
    assert "provisioned: True" in out
    assert "3 (photos/burger.png" in out
    assert "4" in out  # orders in database
    rc, out = run_cli(fresh_state, "telemetry")
    assert rc == 0


def test_story_auto_runs_to_finale(fresh_state):
    rc, out = run_cli(fresh_state, "story", "--auto")
    assert rc == 0
    assert "That's the whole story of LunchRush" in out


def test_venture_preset_then_story_auto(fresh_state):
    rc, out = run_cli(fresh_state, "venture", "--preset", "bikeshop", "--auto")
    assert rc == 0
    assert "Loaded preset business: Pedal & Wrench" in out
    assert "That's the whole story of Pedal & Wrench" in out

    profile = venture.load(State(fresh_state))
    assert profile["name"] == "Pedal & Wrench"
    assert profile["story_flags"].get("capstone_defence") in (
        "cost", "latency", "reliability", "privacy")

    rc, out = run_cli(fresh_state, "venture", "--show")
    assert rc == 0
    assert "Venture: Pedal & Wrench (owner Alex)" in out


def test_venture_from_scripted_answers_file(fresh_state, tmp_path):
    answers = {
        "venture": ["Test Bakery", "Maya", 4, 2, 2, 1, 1, 2, 3, 2, 2],
    }
    answers_path = tmp_path / "answers.json"
    answers_path.write_text(json.dumps(answers))

    rc, out = run_cli(fresh_state, "venture", "--answers", str(answers_path),
                      "--auto")
    assert rc == 0
    profile = venture.load(State(fresh_state))
    assert profile["name"] == "Test Bakery"
    assert profile["owner"] == "Maya"
    assert profile["business_type"] == "food"
    assert "That's the whole story of Test Bakery" in out


def test_boundary_record_and_show(fresh_state):
    # Nothing recorded yet: --show exits 1 with guidance, not a crash.
    rc, out = run_cli(fresh_state, "boundary", "--show")
    assert rc == 1
    assert "No boundary recorded yet" in out

    rc, out = run_cli(
        fresh_state, "boundary",
        "--client", "customer phone",
        "--server", "ordering app",
        "--cloud", "cloud, not used yet")
    assert rc == 0
    assert "Boundary recorded" in out

    rc, out = run_cli(fresh_state, "boundary", "--show")
    assert rc == 0
    assert "customer phone" in out
    assert "ordering app" in out
    assert "cloud, not used yet" in out

    meta = State(fresh_state).load_meta()
    assert meta["boundary"]["client"] == "customer phone"
    assert meta["boundary"]["server"] == "ordering app"
    assert meta["boundary"]["cloud"] == "cloud, not used yet"
    assert meta["boundary"]["cloud_created"] is False


def test_provision_twice_is_idempotent(provisioned):
    rc, out = run_cli(provisioned, "rubric")
    assert rc == 0 and "Result: 6/6 checks passed." in out

    # Re-provisioning is a fresh start: it clears the old sandbox.
    rc, out = run_cli(provisioned, "provision")
    assert rc == 0
    assert "previous sandbox state was cleared" in out

    # The same build steps work again and the rubric is green again.
    rc, _ = run_cli(provisioned, "store-photos")
    assert rc == 0
    rc, _ = run_cli(provisioned, "store-orders")
    assert rc == 0
    rc, out = run_cli(provisioned, "rubric")
    assert rc == 0
    assert "Result: 6/6 checks passed." in out


def test_rubric_before_provision_fails_cleanly(fresh_state):
    rc, out = run_cli(fresh_state, "rubric")
    assert rc == 1
    assert "not provisioned yet" in out

    rc, out = run_cli(fresh_state, "get-photo", "photos/burger.png")
    assert rc == 1
    assert "not provisioned yet" in out.lower()


def test_stages_list_and_single_stage(fresh_state):
    rc, out = run_cli(fresh_state, "stages")
    assert rc == 0
    for n in range(1, 9):
        assert f"Stage {n} [" in out

    rc, out = run_cli(fresh_state, "stages", "--number", "2")
    assert rc == 0
    assert "Stage 2:" in out

    rc, out = run_cli(fresh_state, "stages", "--number", "9")
    assert rc == 1
    assert "No stage 9" in out
