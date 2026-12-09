"""Unit tests for the Monitoring lab (lunchrush/labs/stage8_investigation.py).

The lab is an investigation: read the telemetry log the sandbox
already keeps, write three observations each quoting a real measured
number from the log, list two further evidence items, and only then
name a cause and write it up. The order is enforced — the cause step
refuses until the evidence exists. Its own state file is
``<state dir>/labs/lab8.json``.
"""

import pytest

from lunchrush.labs import stage8_investigation as lab
from fixtures.lab_cycle import (
    assert_all_mcq,
    assert_module_contract,
    assert_rubric,
    completed_state,
    run_full_cycle,
)


def test_contract():
    assert_module_contract(lab, "monitoring", 8)


def test_full_cycle(fresh_state):
    run_full_cycle(lab, fresh_state)


@pytest.mark.parametrize("fault_id", sorted(lab.FAULTS))
def test_fault_cycle(fresh_state, fault_id):
    completed_state(lab, fresh_state)
    assert lab.inject_fault(fresh_state, fault_id)
    passed, total, _ = lab.rubric(fresh_state)
    assert passed < 6, f"rubric did not drop for {fault_id}: {passed}/{total}"
    assert lab.fix(fresh_state)
    assert_rubric(lab, fresh_state, (6, 6))


def test_tutor_mcq():
    assert_all_mcq(lab)


def test_repeat_cycle_twice(fresh_state):
    run_full_cycle(lab, fresh_state)
    run_full_cycle(lab, fresh_state)


def test_unprovisioned_fresh_state(fresh_state):
    # No steps done yet: the lab has not started.
    assert lab.rubric(fresh_state) == (0, 0, [])
    status = lab.status(fresh_state)
    assert status["ready"] is False
    assert status["fault"] is None
    assert status["rubric"] == (0, 0, [])


def test_malformed_lab_json_degrades_gracefully(fresh_state):
    path = fresh_state.root / "labs" / "lab8.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json")
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_deleted_lab_json_degrades_gracefully(fresh_state):
    completed_state(lab, fresh_state)
    (fresh_state.root / "labs" / "lab8.json").unlink()
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_malformed_state_json_degrades_gracefully(fresh_state):
    fresh_state.ensure_dirs()
    fresh_state.meta_path.write_text("{not json")
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_cause_cannot_be_named_before_the_evidence(fresh_state):
    lab.do_step(fresh_state, "telemetry")
    assert "Not yet" in lab.do_step(fresh_state, "conclude")
    lab.do_step(fresh_state, "observe")
    assert "Not yet" in lab.do_step(fresh_state, "conclude")
    lab.do_step(fresh_state, "evidence")
    msg = lab.do_step(fresh_state, "conclude")
    assert "Cause named, after the evidence" in msg
    data = lab.load_lab_state(fresh_state)
    assert data["cause_named_after"] == {"observations": 3, "evidence": 2}


def test_observations_quote_real_numbers_from_the_log(fresh_state):
    lab.do_step(fresh_state, "telemetry")
    lab.do_step(fresh_state, "observe")
    data = lab.load_lab_state(fresh_state)
    assert len(data["observations"]) == 3
    raw = fresh_state.telemetry_path.read_text()
    for observation in data["observations"]:
        numbers = [n for n in observation.split() if n.strip(".,").replace(".", "", 1).isdigit()]
        assert numbers, f"observation quotes no number: {observation}"
        assert any(n.strip(".,") in raw for n in numbers)


def test_writeup_contains_measurements_and_cause(fresh_state):
    run_full_cycle(lab, fresh_state)
    data = lab.load_lab_state(fresh_state)
    writeup = data["writeup"]
    assert data["cause"] in writeup
    assert any(obs in writeup for obs in data["observations"])
    assert any(item in writeup for item in data["evidence"])


def test_unknown_step_and_fault_are_messages_not_crashes(fresh_state):
    assert "no step" in lab.do_step(fresh_state, "nope").lower()
    assert "no fault" in lab.inject_fault(fresh_state, "nope").lower()
