"""Unit tests for the IAM lab (lunchrush/labs/stage6_iam.py).

The lab writes the permissions table as code, tries a read and a
write as each of the four roles, and compares the enforced policy
with the table. A denied attempt must come back as a policy error,
never a crash. The lab works on the same policy file the Storage lab
uses (``iam.json``), so every policy-changing fault saves the policy
first and the fix puts it back. Its own state file is
``<state dir>/labs/lab6.json``.
"""

import pytest

from lunchrush import iam
from lunchrush.labs import stage6_iam as lab
from fixtures.lab_cycle import (
    assert_all_mcq,
    assert_module_contract,
    assert_rubric,
    completed_state,
    run_full_cycle,
)


def test_contract():
    assert_module_contract(lab, "iam", 6)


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
    path = fresh_state.root / "labs" / "lab6.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json")
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_deleted_lab_json_degrades_gracefully(fresh_state):
    completed_state(lab, fresh_state)
    (fresh_state.root / "labs" / "lab6.json").unlink()
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_malformed_state_json_degrades_gracefully(fresh_state):
    fresh_state.ensure_dirs()
    fresh_state.meta_path.write_text("{not json")
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_malformed_iam_json(fresh_state):
    completed_state(lab, fresh_state)
    fresh_state.iam_path.write_text("{not json")
    # Corrupt iam.json falls back to the default policy, which is
    # itself a valid policy — so the lab passes. No crash is the
    # requirement; a 0 score would mean the fallback denied
    # everything, which is not what the app does for a missing
    # iam.json either.
    passed, total, _results = lab.rubric(fresh_state)
    assert (passed, total) == (6, 6)
    lab.status(fresh_state)  # no exception


def test_denied_attempt_is_a_policy_error_not_a_crash(fresh_state):
    lab.do_step(fresh_state, "encode-table")
    # The driver may read orders but may not change the menu.
    record = lab.attempt(fresh_state, "driver", "bucket:write")
    assert record["allowed"] is False
    assert record["error"] and "policy error" in record["error"]
    # The owner can do everything.
    for permission in lab.PERMISSIONS:
        assert lab.attempt(fresh_state, "owner", permission)["allowed"] is True


def test_every_attempt_logged_once_per_role_and_action(fresh_state):
    lab.do_step(fresh_state, "encode-table")
    lab.do_step(fresh_state, "attempt-reads")
    lab.do_step(fresh_state, "attempt-writes")
    data = lab.load_lab_state(fresh_state)
    pairs = {(a["role"], a["permission"]) for a in data["attempts"]}
    expected = {(r, p) for r in lab.ROLES for p in lab.PERMISSIONS}
    assert pairs == expected
    assert len(data["attempts"]) == 16


def test_fix_restores_the_shared_policy_file(fresh_state):
    completed_state(lab, fresh_state)
    before = iam.load(fresh_state)
    lab.inject_fault(fresh_state, "everyone-admin")
    assert iam.load(fresh_state) != before
    lab.fix(fresh_state)
    assert iam.load(fresh_state) == before


def test_unknown_step_and_fault_are_messages_not_crashes(fresh_state):
    assert "Unknown step" in lab.do_step(fresh_state, "nope")
    assert "Unknown fault" in lab.inject_fault(fresh_state, "nope")
