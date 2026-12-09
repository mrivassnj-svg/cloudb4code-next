"""Unit tests for the Boundary lab (lunchrush/labs/stage1_boundary.py).

The lab needs a venture profile before anything else: the boundary
describes a business, so cycle tests use the ``venture_state`` fixture
(Pedal & Wrench). The lab keeps its own state file
``<state dir>/labs/lab1.json`` and mirrors the boundary into the
sandbox metadata (``state.json``, key ``"boundary"``).
"""

import pytest

from lunchrush import venture
from lunchrush.labs import stage1_boundary as lab
from fixtures.lab_cycle import (
    assert_all_mcq,
    assert_module_contract,
    assert_rubric,
    completed_state,
    run_full_cycle,
)


def test_contract():
    assert_module_contract(lab, "boundary", 1)


def test_full_cycle(venture_state):
    run_full_cycle(lab, venture_state)


@pytest.mark.parametrize("fault_id", sorted(lab.FAULTS))
def test_fault_cycle(venture_state, fault_id):
    completed_state(lab, venture_state)
    assert lab.inject_fault(venture_state, fault_id)
    passed, total, _ = lab.rubric(venture_state)
    assert passed < 6, f"rubric did not drop for {fault_id}: {passed}/{total}"
    assert lab.fix(venture_state)
    assert_rubric(lab, venture_state, (6, 6))


def test_tutor_mcq():
    assert_all_mcq(lab)


def test_repeat_cycle_twice(venture_state):
    run_full_cycle(lab, venture_state)
    run_full_cycle(lab, venture_state)


def test_unprovisioned_fresh_state(fresh_state):
    # No venture yet: the lab has not started, and status must not crash.
    assert lab.rubric(fresh_state) == (0, 0, [])
    status = lab.status(fresh_state)
    assert status["ready"] is False
    assert status["fault"] is None
    assert status["rubric"] == (0, 0, [])


def test_malformed_lab_json_degrades_gracefully(fresh_state):
    path = fresh_state.root / "labs" / "lab1.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json")
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_deleted_lab_json_degrades_gracefully(venture_state):
    completed_state(lab, venture_state)
    (venture_state.root / "labs" / "lab1.json").unlink()
    # No boundary on record any more — the rubric drops, but nothing crashes.
    passed, total, _ = lab.rubric(venture_state)
    assert passed < total
    lab.status(venture_state)  # no exception


def test_malformed_state_json_with_venture(venture_state):
    completed_state(lab, venture_state)
    venture_state.meta_path.write_text("{not json")
    # Corrupt meta degrades to "not provisioned": the meta-dependent
    # check drops, but the venture and lab state survive, so the rubric
    # still evaluates them instead of crashing. (0, 0, []) would only
    # be right if the whole lab state were gone — it is not.
    passed, total, results = lab.rubric(venture_state)
    assert total == 6
    assert 0 <= passed < total
    assert len(results) == total
    lab.status(venture_state)  # no exception


def test_malformed_venture_json(venture_state):
    venture_state.venture_path.write_text("{not json")
    assert lab.rubric(venture_state) == (0, 0, [])
    lab.status(venture_state)  # no exception


def test_record_boundary_validates_inputs(venture_state):
    with pytest.raises(ValueError, match="client is missing"):
        lab.record_boundary(venture_state, "", "ordering app", "cloud")
    with pytest.raises(ValueError, match="server is missing"):
        lab.record_boundary(venture_state, "customer phone", "", "cloud")
    with pytest.raises(ValueError, match="cloud place is missing"):
        lab.record_boundary(venture_state, "customer phone", "ordering app", "")


def test_unknown_step_and_fault_raise(fresh_state):
    with pytest.raises(ValueError, match="Unknown step"):
        lab.do_step(fresh_state, "nope")
    with pytest.raises(ValueError, match="Unknown fault"):
        lab.inject_fault(fresh_state, "nope")


def test_boundary_round_trip_in_meta(venture_state):
    lab.do_step(venture_state, "record",
                text={"client": "customer phone",
                      "server": "ordering app",
                      "cloud": "cloud, not used yet"})
    assert lab.get_boundary(venture_state) == {
        "client": "customer phone", "server": "ordering app",
        "cloud": "cloud, not used yet", "cloud_created": False}
    # The metadata copy agrees with the lab state.
    assert venture_state.load_meta()["boundary"] == lab.get_boundary(venture_state)
    assert "customer phone" in lab.do_step(venture_state, "read-back")
