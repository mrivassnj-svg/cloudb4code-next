"""Unit tests for the CI/CD lab (lunchrush/labs/stage7_pipeline.py).

The lab runs a good change through the pipeline to the human approval
gate, approves it, verifies it live, runs a bad change and watches the
pipeline stop at the failing test, then rolls a change back. A failing
test blocks deploy, and every run is written to the pipeline log
(``pipeline.json``). Its own state file is ``<state dir>/labs/lab7.json``.
"""

import pytest

from lunchrush import pipeline
from lunchrush.labs import stage7_pipeline as lab
from fixtures.lab_cycle import (
    assert_all_mcq,
    assert_module_contract,
    assert_rubric,
    completed_state,
    run_full_cycle,
)


def test_contract():
    assert_module_contract(lab, "cicd", 7)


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
    path = fresh_state.root / "labs" / "lab7.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json")
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_deleted_lab_json_degrades_gracefully(fresh_state):
    completed_state(lab, fresh_state)
    (fresh_state.root / "labs" / "lab7.json").unlink()
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_malformed_state_json_degrades_gracefully(fresh_state):
    fresh_state.ensure_dirs()
    fresh_state.meta_path.write_text("{not json")
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_malformed_pipeline_json_degrades_gracefully(fresh_state):
    completed_state(lab, fresh_state)
    (fresh_state.root / "pipeline.json").write_text("{not json")
    # The pipeline loader treats a broken file as a fresh pipeline.
    pipe = pipeline.load_pipeline(fresh_state)
    assert pipe["runs"] == []


def test_good_change_waits_at_the_gate_until_approved(fresh_state):
    msg = lab.do_step(fresh_state, "good-change")
    assert "waiting at the approval gate" in msg
    assert pipeline.load_pipeline(fresh_state)["live_version"] != lab.GOOD_CHANGE
    msg = lab.do_step(fresh_state, "approve")
    assert "is live now" in msg
    assert pipeline.load_pipeline(fresh_state)["live_version"] == lab.GOOD_CHANGE


def test_bad_change_stops_at_the_failing_test(fresh_state):
    lab.do_step(fresh_state, "good-change")
    lab.do_step(fresh_state, "approve")
    lab.do_step(fresh_state, "verify")
    lab.do_step(fresh_state, "bad-change")
    pipe = pipeline.load_pipeline(fresh_state)
    bad = next(r for r in pipe["runs"] if r["change"] == lab.BAD_CHANGE)
    assert bad["status"] == "blocked-test"
    assert any(s["step"] == "test" and s["status"] == "failed"
               for s in bad["steps"])
    assert pipe["live_version"] == lab.GOOD_CHANGE


def test_rollback_puts_the_old_version_back_live(fresh_state):
    run_full_cycle(lab, fresh_state)
    pipe = pipeline.load_pipeline(fresh_state)
    assert pipe["live_version"] == lab.GOOD_CHANGE
    assert len(pipe["rollbacks"]) >= 1


def test_unknown_step_and_fault_are_messages_not_crashes(fresh_state):
    assert "no step" in lab.do_step(fresh_state, "nope").lower()
    assert "no fault" in lab.inject_fault(fresh_state, "nope").lower()
