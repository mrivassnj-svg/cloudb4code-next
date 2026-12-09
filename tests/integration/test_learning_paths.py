"""Full learning-path tests — CLI and web on the SAME tmp state dir,
the way a student actually moves between the terminal and the browser.

Bugs found by these tests were documented as xfail with a reason and
reported; both were fixed in Dec 2026 (corrupt shared JSON now
degrades gracefully; verify_fix enforces the scope gate), and the
xfail markers were removed. Nothing under lunchrush/ is modified by
the tests themselves.
"""

import contextlib
import io

import pytest

from lunchrush import bounties, tutor, venture
from lunchrush.cli import main
from lunchrush.state import State


def run_cli(state_dir, *args):
    """Run cli.main(argv) with --dir, capturing stdout. Returns (rc, text)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = main(["--dir", str(state_dir), *args])
    return rc, buf.getvalue()


def provision_green(state_dir):
    """provision -> store-photos -> store-orders -> rubric 6/6 via the CLI."""
    for cmd in ("provision", "store-photos", "store-orders"):
        rc, _ = run_cli(state_dir, cmd)
        assert rc == 0, cmd
    rc, out = run_cli(state_dir, "rubric")
    assert rc == 0
    assert "Result: 6/6 checks passed." in out


def test_full_path_venture_story_lab_fault_tutor_fix(web_client):
    """Venture -> story to finale -> Storage lab 6/6 -> fault -> tutor
    MCQ wrong-then-correct -> fix -> 6/6, across CLI and web."""
    state_dir, client = web_client

    # Venture + story in the CLI, scripted end to end.
    rc, out = run_cli(state_dir, "venture", "--preset", "bikeshop", "--auto")
    assert rc == 0
    assert "That's the whole story of Pedal & Wrench" in out
    profile = venture.load(State(state_dir))
    assert profile["story_flags"].get("capstone_defence") in (
        "cost", "latency", "reliability", "privacy")

    # The same business shows up on the web home page.
    status, body = client.get("/")
    assert status == 200
    assert "Pedal &amp; Wrench" in body

    # Storage lab in the browser: provision, store, rubric 6/6.
    for action in ("provision", "store-photos", "store-orders", "rubric"):
        status, body = client.post("/lab/storage", {"action": action})
        assert status == 200, action
    assert "Result: 6/6 checks passed." in body

    # Break it in the terminal; the browser rubric must drop.
    rc, _ = run_cli(state_dir, "inject-fault", "orders-in-bucket")
    assert rc == 0
    status, body = client.post("/lab/storage", {"action": "rubric"})
    assert "Result: 6/6 checks passed." not in body
    assert "FAIL" in body

    # Tutor MCQ in the browser: wrong pick first, then the correct one.
    question = tutor.FAULT_QUESTIONS["orders-in-bucket"][0]
    correct = tutor.LETTERS[question["correct"]]
    wrong = "A" if correct != "A" else "C"
    status, body = client.post("/lab/storage", {
        "action": "tutor-answer", "q": "0", "answer": wrong})
    assert status == 200
    assert "Not quite" in body
    assert "Correct —" not in body
    status, body = client.post("/lab/storage", {
        "action": "tutor-answer", "q": "0", "answer": correct})
    assert status == 200
    assert f"Correct — {correct}." in body
    assert "Why the other options could not be right:" in body

    # Fix it in the terminal; the rubric is green again, on both surfaces.
    rc, _ = run_cli(state_dir, "fix", "orders")
    assert rc == 0
    rc, out = run_cli(state_dir, "rubric")
    assert rc == 0
    assert "Result: 6/6 checks passed." in out
    status, body = client.post("/lab/storage", {"action": "rubric"})
    assert "Result: 6/6 checks passed." in body


def test_bounty_fix_loop_web_and_cli(web_client):
    """Seeded Storage bounty HOU-0142 (reward $120, fault revoke-read):
    accept scope on the web -> attempt -> inject the fault in the CLI ->
    fix in the CLI -> verify on the web -> fixed, ledger splits 85/15."""
    state_dir, client = web_client
    state = State(state_dir)

    bounty = bounties.get_bounty(state, "HOU-0142")
    assert bounty is not None
    assert bounty["stage"] == 2
    assert bounty["fault"] == "revoke-read"
    assert bounty["reward"] == 120
    assert bounties.split(120) == (18.0, 102.0)  # 15% platform / 85% fixer

    # Scope gate: attempt without an accepted scope is refused.
    with pytest.raises(ValueError, match="scope not accepted"):
        bounties.attempt_bounty(state, "HOU-0142")

    # Accept the scope through the web form, then attempt. The attempt
    # card is a one-shot message: it shows on the page the POST's
    # redirect lands on, so assert on the POST response itself.
    status, _ = client.post(
        "/bounties/accept-scope", {"bounty_id": "HOU-0142"})
    assert status == 200
    assert bounties.has_accepted(state, "HOU-0142")
    status, body = client.get("/bounty/HOU-0142")
    assert "Scope accepted" in body
    status, body = client.post(
        "/bounty/HOU-0142", {"action": "attempt"})
    assert status == 200
    assert "Your sandbox" in body
    assert "revoke-read" in body

    # Work the fault in the CLI: provision, store, inject, fix.
    provision_green(state_dir)
    rc, _ = run_cli(state_dir, "inject-fault", "revoke-read")
    assert rc == 0
    rc, out = run_cli(state_dir, "rubric")
    assert rc == 1  # fault active: rubric drops
    rc, _ = run_cli(state_dir, "fix", "permissions")
    assert rc == 0
    rc, out = run_cli(state_dir, "rubric")
    assert rc == 0
    assert "Result: 6/6 checks passed." in out

    # Verify on the web: the bounty is fixed and the ledger splits $120.
    status, body = client.post(
        "/bounty/HOU-0142", {"action": "verify-fix"})
    assert status == 200
    status, body = client.get("/bounty/HOU-0142")
    assert "Fixed." in body
    assert bounties.get_bounty(state, "HOU-0142")["status"] == "fixed"

    ledger = bounties.load_ledger(state)
    assert len(ledger) == 1
    entry = ledger[0]
    assert entry["bounty_id"] == "HOU-0142"
    assert entry["reward"] == 120
    assert entry["platform"] == 18.0
    assert entry["fixer"] == 102.0
    assert entry["platform"] + entry["fixer"] == entry["reward"]

    notifications = bounties.load_notifications(state)
    assert len(notifications) == 1
    assert notifications[0]["bounty_id"] == "HOU-0142"


def test_verify_fix_without_scope_acceptance_is_refused(fresh_state):
    """verify_fix must refuse when the scope was never accepted — the
    scope gate is the authorization to work, and verify is the moment
    money becomes owed."""
    provision_green(fresh_state)
    state = State(fresh_state)
    assert not bounties.has_accepted(state, "HOU-0142")
    ok, detail = bounties.verify_fix(state, "HOU-0142", {})
    assert ok is False
    assert "scope" in detail.lower()
    assert bounties.get_bounty(state, "HOU-0142")["status"] == "open"
    assert bounties.load_ledger(state) == []


def test_clean_state_init_cli_and_web_agree(web_client):
    """Fresh state dir, nothing built yet: CLI status and the web home
    both work with no prior state."""
    state_dir, client = web_client
    rc, out = run_cli(state_dir, "status")
    assert rc == 0
    assert "provisioned: False" in out
    status, body = client.get("/")
    assert status == 200
    assert "No business yet" in body
    status, body = client.get("/lab/storage")
    assert status == 200
    assert "not provisioned yet" in body


def test_deleted_state_json_degrades_gracefully(web_client):
    """state.json deleted after provisioning: the app falls back to the
    unprovisioned default instead of crashing."""
    state_dir, client = web_client
    provision_green(state_dir)
    (state_dir / "state.json").unlink()

    rc, out = run_cli(state_dir, "status")
    assert rc == 0
    assert "provisioned: False" in out

    status, body = client.get("/")
    assert status == 200
    # No venture was built, so the home page is the no-business view —
    # the point is it answers at all instead of crashing.
    assert "No business yet" in body


def test_corrupt_state_json_cli_degrades_gracefully(fresh_state):
    """Corrupt state.json: CLI status must not crash with a traceback."""
    (fresh_state).mkdir(parents=True, exist_ok=True)
    (fresh_state / "state.json").write_text("{this is not json")
    rc, out = run_cli(fresh_state, "status")
    assert rc == 0
    assert "Traceback" not in out


def test_corrupt_state_json_web_degrades_gracefully(web_client):
    """Corrupt state.json: the web home page must answer, not drop the
    connection."""
    state_dir, client = web_client
    # The fixture dir is created on demand by State, so create it
    # before writing the corrupt file — without this the test fails
    # at setup and never exercises the web path at all.
    state_dir.mkdir(parents=True, exist_ok=True)
    (state_dir / "state.json").write_text("{this is not json")
    status, body = client.get("/")
    assert status in (200, 500)
    assert "Traceback" not in body


def test_corrupt_venture_json_cli_degrades_gracefully(fresh_state):
    """Corrupt venture.json: CLI status must not crash with a traceback."""
    fresh_state.mkdir(parents=True, exist_ok=True)
    (fresh_state / "venture.json").write_text("{this is not json")
    rc, out = run_cli(fresh_state, "status")
    assert rc == 0
    assert "Traceback" not in out
