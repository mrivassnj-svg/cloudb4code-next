"""Unit tests for the Compute lab (lunchrush/labs/stage3_compute.py).

The lab runs one ordering job three ways through the shared compute
service (real measured latency, simulated cost), runs a real timeout
probe (200 ms of work against a 50 ms timeout), and requires a written
defence that names a trade-off. The lab keeps its own state file
``<state dir>/labs/lab3.json`` and needs no provisioning — but it does
need a venture profile for nothing here; register() provisions the
compute pool itself. No venture is required.
"""

import pytest

from lunchrush import compute
from lunchrush.labs import stage3_compute as lab
from fixtures.lab_cycle import (
    assert_all_mcq,
    assert_module_contract,
    assert_rubric,
    completed_state,
    run_full_cycle,
)


def test_contract():
    assert_module_contract(lab, "compute", 3)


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
    # No function registered yet: the lab has not started.
    assert lab.rubric(fresh_state) == (0, 0, [])
    status = lab.status(fresh_state)
    assert status["ready"] is False
    assert status["fault"] is None
    assert status["rubric"] == (0, 0, [])


def test_malformed_lab_json_degrades_gracefully(fresh_state):
    path = fresh_state.root / "labs" / "lab3.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json")
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_deleted_lab_json_degrades_gracefully(fresh_state):
    completed_state(lab, fresh_state)
    (fresh_state.root / "labs" / "lab3.json").unlink()
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_malformed_state_json_degrades_gracefully(fresh_state):
    fresh_state.ensure_dirs()
    fresh_state.meta_path.write_text("{not json")
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_timeout_probe_really_times_out(fresh_state):
    lab.do_step(fresh_state, "register")
    lab.do_step(fresh_state, "run-three")
    data = lab.load_lab_state(fresh_state)
    probe = data["probe"]
    assert probe["work_ms"] == 200
    assert probe["timeout_ms"] == 50
    assert probe["status"] == "timeout"
    assert probe["latency_ms"] > 0


def test_same_job_three_modes_measured(fresh_state):
    lab.do_step(fresh_state, "register")
    lab.do_step(fresh_state, "run-three")
    data = lab.load_lab_state(fresh_state)
    assert set(data["runs"]) == set(compute.MODES)
    for mode, job in data["runs"].items():
        assert job["name"] == lab.JOB_NAME
        assert job["status"] == "ok"
        assert job["latency_ms"] > 0
        assert job["cost_usd_simulated"] > 0


def test_defence_needs_a_tradeoff(fresh_state):
    lab.do_step(fresh_state, "register")
    lab.do_step(fresh_state, "run-three")
    lab.do_step(fresh_state, "compare")
    with pytest.raises(ValueError, match="trade-off"):
        lab.write_defence(fresh_state, "serverless", "")
    with pytest.raises(ValueError, match="Unknown choice"):
        lab.write_defence(fresh_state, "mainframe", "give up speed")
    msg = lab.write_defence(
        fresh_state, "serverless",
        "instant starts — the first run waits for a cold start")
    assert "serverless" in msg
    assert lab.load_lab_state(fresh_state)["defence_choice"] == "serverless"


def test_unknown_step_and_fault_raise(fresh_state):
    with pytest.raises(ValueError, match="Unknown step"):
        lab.do_step(fresh_state, "nope")
    with pytest.raises(ValueError, match="Unknown fault"):
        lab.inject_fault(fresh_state, "nope")
