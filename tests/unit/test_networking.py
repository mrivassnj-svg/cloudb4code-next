"""Unit tests for the Networking lab (lunchrush/labs/stage4_router.py).

The lab resolves the ordering service's name to its address, sends a
real order twice, reads the hop log (name, then address, then answer),
and sends one order to a wrong name to watch it fail cleanly. Its own
state file is ``<state dir>/labs/lab4.json``; routes and the hop log
live in the shared router state. No provisioning and no venture needed.
"""

import pytest

from lunchrush import router
from lunchrush.labs import stage4_router as lab
from fixtures.lab_cycle import (
    assert_all_mcq,
    assert_module_contract,
    assert_rubric,
    completed_state,
    run_full_cycle,
)


def test_contract():
    assert_module_contract(lab, "networking", 4)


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
    path = fresh_state.root / "labs" / "lab4.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json")
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_deleted_lab_json_degrades_gracefully(fresh_state):
    completed_state(lab, fresh_state)
    (fresh_state.root / "labs" / "lab4.json").unlink()
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_malformed_state_json_degrades_gracefully(fresh_state):
    fresh_state.ensure_dirs()
    fresh_state.meta_path.write_text("{not json")
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_hop_log_reads_name_address_answer_in_order(fresh_state):
    lab.do_step(fresh_state, "resolve")
    lab.do_step(fresh_state, "send")
    entries = router.log(fresh_state)
    ok_entries = [e for e in entries if e["status"] == "ok"]
    assert len(ok_entries) == 2
    for entry in ok_entries:
        assert [h["hop"] for h in entry["hops"]] == router.HOP_NAMES
        assert all(h["latency_ms"] > 0 for h in entry["hops"])
        assert entry["address"] == "svc-orders"


def test_wrong_name_fails_cleanly_and_sends_nothing(fresh_state):
    lab.do_step(fresh_state, "resolve")
    lab.do_step(fresh_state, "send")
    lab.do_step(fresh_state, "wrong-name")
    data = lab.load_lab_state(fresh_state)
    wrong = data["wrong_attempt"]
    assert wrong["status"] == "failed"
    assert wrong["address"] is None
    assert wrong["detail"]


def test_unknown_step_and_fault_are_messages_not_crashes(fresh_state):
    assert "Unknown step" in lab.do_step(fresh_state, "nope")
    assert "Unknown fault" in lab.inject_fault(fresh_state, "nope")
