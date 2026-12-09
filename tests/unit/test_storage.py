"""Unit tests for the Storage lab (lunchrush/labs/stage2_storage.py).

The lab delegates to the CLI (provision / store-photos / store-orders /
rubric) with stdout captured, so its steps are the CLI commands:
``do_step`` takes "provision", "store-photos", "store-orders" and
"rubric" — note the STEPS ids ("store", "check", "break-fix") are
display steps, not do_step ids; the STEPS entries carry the real
action names. This lab has no labs/lab2.json of its own: its state is
the sandbox itself (state.json, bucket/, orders.db, iam.json).
"""

import pytest

from lunchrush.labs import stage2_storage as lab
from fixtures.lab_cycle import (
    assert_all_mcq,
    assert_module_contract,
    assert_rubric,
    completed_state,
    run_full_cycle,
)


def test_contract():
    assert_module_contract(lab, "storage", 2)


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
    # Re-provisioning clears the sandbox, so the second cycle rebuilds it.
    run_full_cycle(lab, fresh_state)
    run_full_cycle(lab, fresh_state)


def test_unprovisioned_fresh_state(fresh_state):
    assert lab.rubric(fresh_state) == (0, 0, [])
    status = lab.status(fresh_state)
    assert status["ready"] is False
    assert status["fault"] is None
    assert status["rubric"] == (0, 0, [])
    assert "not provisioned" in status["detail"]


def test_deleted_state_json_degrades_gracefully(fresh_state):
    completed_state(lab, fresh_state)
    fresh_state.meta_path.unlink()
    # No metadata: the sandbox reads as unprovisioned, not as a crash.
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_malformed_state_json(fresh_state):
    completed_state(lab, fresh_state)
    fresh_state.meta_path.write_text("{not json")
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_malformed_iam_json(fresh_state):
    completed_state(lab, fresh_state)
    fresh_state.iam_path.write_text("{not json")
    # Corrupt iam.json falls back to the default policy — the same
    # policy a missing iam.json yields — so the provisioned sandbox
    # still passes its checks. The point is no crash, not a 0 score.
    passed, total, _results = lab.rubric(fresh_state)
    assert (passed, total) == (6, 6)
    lab.status(fresh_state)  # no exception


def test_fix_with_explicit_what(fresh_state):
    completed_state(lab, fresh_state)
    lab.inject_fault(fresh_state, "orders-in-bucket")
    assert lab.rubric(fresh_state)[0] < 6
    assert lab.fix(fresh_state, what="orders")
    assert_rubric(lab, fresh_state, (6, 6))

    lab.inject_fault(fresh_state, "revoke-read")
    assert lab.rubric(fresh_state)[0] < 6
    assert lab.fix(fresh_state, what="permissions")
    assert_rubric(lab, fresh_state, (6, 6))


def test_unknown_step_fault_and_fix_are_messages_not_crashes(fresh_state):
    assert "Unknown step" in lab.do_step(fresh_state, "nope")
    assert "Unknown fault" in lab.inject_fault(fresh_state, "nope")
    assert "Unknown fix" in lab.fix(fresh_state, what="nope")
