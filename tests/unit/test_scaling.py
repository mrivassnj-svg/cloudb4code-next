"""Unit tests for the Scaling lab (lunchrush/labs/stage5_rush.py).

The lab replays the same twelve-order rush with one copy and then
three copies, timing each queue for real. Assertions are on rubric
movement, not exact timings: the one-copy replay must be slower than
the three-copy replay, and the write step must not get faster with
more copies. Replays are real timed work (~0.4 s for one copy) but
stay well under a few seconds each; no sleeps are added by the tests.
Its own state file is ``<state dir>/labs/lab5.json``.
"""

import pytest

from lunchrush.labs import stage5_rush as lab
from fixtures.lab_cycle import (
    SCALING_REFLECTION,
    assert_all_mcq,
    assert_module_contract,
    assert_rubric,
    completed_state,
    run_full_cycle,
)


def test_contract():
    assert_module_contract(lab, "scaling", 5)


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
    path = fresh_state.root / "labs" / "lab5.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json")
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_deleted_lab_json_degrades_gracefully(fresh_state):
    completed_state(lab, fresh_state)
    (fresh_state.root / "labs" / "lab5.json").unlink()
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_malformed_state_json_degrades_gracefully(fresh_state):
    fresh_state.ensure_dirs()
    fresh_state.meta_path.write_text("{not json")
    assert lab.rubric(fresh_state) == (0, 0, [])
    lab.status(fresh_state)  # no exception


def test_three_copies_beat_one_copy_and_write_does_not_speed_up(fresh_state):
    lab.do_step(fresh_state, "replay-one")
    lab.do_step(fresh_state, "replay-three")
    data = lab.load_lab_state(fresh_state)
    one, three = data["replays"]["1"], data["replays"]["3"]
    assert one["orders"] == three["orders"] == lab.RUSH_ORDERS
    assert len(one["jobs"]) == len(three["jobs"]) == lab.RUSH_ORDERS
    # Rubric movement, not exact timings: the rush must get faster.
    assert three["total_ms"] < one["total_ms"]
    # The write step is the bottleneck: it must not get faster.
    # Median, not mean: the mean of twelve ~1 ms writes is dominated
    # by rare scheduler spikes, so the ratio wobbles run to run (CI,
    # Dec 9 2026: 1.14 ms vs 0.5 * 2.52 ms failed). The median is the
    # typical write.
    assert three["median_db_ms"] >= 0.5 * one["median_db_ms"]
    # The distributor really spread the load across all three copies.
    assert three["served"] == {"1": 4, "2": 4, "3": 4}


def test_reflection_must_name_both_sides(fresh_state):
    lab.do_step(fresh_state, "replay-one")
    lab.do_step(fresh_state, "replay-three")
    lab.do_step(fresh_state, "name-bottleneck", answer="database")
    # Too short, and says nothing about what stayed slow.
    lab.do_step(fresh_state, "reflect", text="It got faster.")
    passed, total, results = lab.rubric(fresh_state)
    assert passed < 6
    failed = {name for name, ok, _ in results if not ok}
    assert "reflection-written" in failed
    # The honest reflection restores the rubric.
    lab.do_step(fresh_state, "reflect", text=SCALING_REFLECTION)
    assert_rubric(lab, fresh_state, (6, 6))


def test_unknown_step_and_fault_are_messages_not_crashes(fresh_state):
    assert "Unknown step" in lab.do_step(fresh_state, "nope")
    assert "Unknown fault" in lab.inject_fault(fresh_state, "nope")
