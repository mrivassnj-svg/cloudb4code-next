"""Tests for Milestone 4 — assessment.py."""

import time

import pytest

from lunchrush import assessment, progress
from lunchrush.state import State


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Question banks
# ---------------------------------------------------------------------------

def test_pre_post_questions_cover_all_8_labs():
    expected = {
        "boundary", "storage", "compute", "networking",
        "scaling", "iam", "cicd", "monitoring",
    }
    assert set(assessment.PRE_POST_QUESTIONS.keys()) == expected


def test_every_question_has_prompt_and_rubric():
    for lab, questions in assessment.PRE_POST_QUESTIONS.items():
        assert questions, f"no questions for {lab}"
        for q in questions:
            assert q.get("prompt"), f"{lab}: question missing prompt"
            assert q.get("rubric"), f"{lab}: question missing rubric"
            assert q.get("id"), f"{lab}: question missing id"


def test_troubleshooting_prompts_have_rubrics():
    for lab, faults in assessment.TROUBLESHOOTING_PROMPTS.items():
        for fault_id, data in faults.items():
            assert data.get("prompt"), f"{lab}/{fault_id}: missing prompt"
            assert data.get("rubric"), f"{lab}/{fault_id}: missing rubric"


def test_architecture_scenarios_have_rubrics():
    assert len(assessment.ARCHITECTURE_SCENARIOS) >= 3
    for s in assessment.ARCHITECTURE_SCENARIOS:
        assert s.get("prompt")
        assert s.get("rubric")
        assert s.get("id")


def test_transfer_scenarios_have_rubrics():
    assert len(assessment.TRANSFER_SCENARIOS) >= 2
    for s in assessment.TRANSFER_SCENARIOS:
        assert s.get("prompt")
        assert s.get("rubric")
        assert s.get("id")


# ---------------------------------------------------------------------------
# Pre-test / post-test delivery
# ---------------------------------------------------------------------------

def test_run_pre_test_adds_assessment(fresh_state):
    added = assessment.run_pre_test(fresh_state, "storage")
    assert len(added) >= 1
    assert added[0]["type"] == "pre-test"
    assert added[0]["lab"] == "storage"
    assert added[0]["score"] is None
    # Persisted.
    all_a = progress.list_assessments(fresh_state)
    assert any(a["type"] == "pre-test" and a["lab"] == "storage" for a in all_a)


def test_run_post_test_adds_assessment(fresh_state):
    added = assessment.run_post_test(fresh_state, "iam")
    assert len(added) >= 1
    assert added[0]["type"] == "post-test"
    assert added[0]["lab"] == "iam"


def test_pre_and_post_test_same_prompt(fresh_state):
    pre = assessment.run_pre_test(fresh_state, "storage")
    post = assessment.run_post_test(fresh_state, "storage")
    assert pre[0]["prompt"] == post[0]["prompt"]


def test_run_pre_test_unknown_lab_returns_empty(fresh_state):
    added = assessment.run_pre_test(fresh_state, "not-a-real-lab")
    assert added == []


# ---------------------------------------------------------------------------
# Troubleshooting
# ---------------------------------------------------------------------------

def test_run_troubleshoot_known_fault(fresh_state):
    entry = assessment.run_troubleshoot(fresh_state, "storage", "orders-in-bucket")
    assert entry is not None
    assert entry["type"] == "troubleshoot"
    assert entry["lab"] == "storage"
    assert "orders" in entry["prompt"].lower()


def test_run_troubleshoot_unknown_fault_returns_none(fresh_state):
    result = assessment.run_troubleshoot(fresh_state, "storage", "no-such-fault")
    assert result is None


def test_run_troubleshoot_unknown_lab_returns_none(fresh_state):
    result = assessment.run_troubleshoot(fresh_state, "compute", "some-fault")
    assert result is None


# ---------------------------------------------------------------------------
# Architecture defence
# ---------------------------------------------------------------------------

def test_run_architecture_defence_known_scenario(fresh_state):
    entry = assessment.run_architecture_defence(
        fresh_state, "arch-storage-50k-images")
    assert entry is not None
    assert entry["type"] == "architecture-defence"
    assert "50,000" in entry["prompt"] or "50000" in entry["prompt"] or "images" in entry["prompt"]


def test_run_architecture_defence_unknown_scenario_returns_none(fresh_state):
    result = assessment.run_architecture_defence(fresh_state, "not-a-scenario")
    assert result is None


# ---------------------------------------------------------------------------
# Transfer exercises
# ---------------------------------------------------------------------------

def test_run_transfer_known_scenario(fresh_state):
    entry = assessment.run_transfer(fresh_state, "transfer-vet-clinic")
    assert entry is not None
    assert entry["type"] == "transfer"
    assert "vet" in entry["prompt"].lower() or "clinic" in entry["prompt"].lower()


def test_run_transfer_unknown_scenario_returns_none(fresh_state):
    result = assessment.run_transfer(fresh_state, "transfer-nonexistent")
    assert result is None


# ---------------------------------------------------------------------------
# Retention scheduling
# ---------------------------------------------------------------------------

def test_schedule_retention_schedules_old_post_tests(fresh_state):
    # Add a post-test with a creation time in the past.
    entry = progress.add_assessment(
        fresh_state, "post-test",
        prompt="What is a bucket?",
        lab="storage",
    )
    # Back-date the creation.
    data = progress.load(fresh_state)
    data["assessments"][0]["created_at"] = "2020-01-01T00:00:00"
    fresh_state.ensure_dirs()
    fresh_state.progress_path.write_text(__import__("json").dumps(data, indent=2))

    added = assessment.schedule_retention(fresh_state, min_gap_seconds=0)
    assert len(added) == 1
    assert added[0]["type"] == "retention"
    assert added[0]["prompt"] == "What is a bucket?"


def test_schedule_retention_does_not_duplicate(fresh_state):
    progress.add_assessment(
        fresh_state, "post-test",
        prompt="Explain least privilege.",
        lab="iam",
    )
    data = progress.load(fresh_state)
    data["assessments"][0]["created_at"] = "2020-01-01T00:00:00"
    fresh_state.ensure_dirs()
    fresh_state.progress_path.write_text(__import__("json").dumps(data, indent=2))

    assessment.schedule_retention(fresh_state, min_gap_seconds=0)
    # Second call must not add another retention.
    added2 = assessment.schedule_retention(fresh_state, min_gap_seconds=0)
    assert added2 == []


def test_schedule_retention_respects_min_gap(fresh_state):
    progress.add_assessment(
        fresh_state, "post-test",
        prompt="Recent post-test.",
        lab="cicd",
    )
    # Recent creation — gap not elapsed.
    added = assessment.schedule_retention(
        fresh_state, min_gap_seconds=10 * 365 * 24 * 3600)  # 10 years
    assert added == []


# ---------------------------------------------------------------------------
# Rubric lookup
# ---------------------------------------------------------------------------

def test_rubric_for_pre_test(fresh_state):
    rubric = assessment.rubric_for("pre-test", lab_slug="storage")
    assert len(rubric) >= 1
    assert all(isinstance(item, str) for item in rubric)


def test_rubric_for_troubleshoot(fresh_state):
    rubric = assessment.rubric_for(
        "troubleshoot", lab_slug="storage", fault_id="orders-in-bucket")
    assert len(rubric) >= 1


def test_rubric_for_architecture_defence(fresh_state):
    rubric = assessment.rubric_for(
        "architecture-defence", scenario_id="arch-storage-50k-images")
    assert len(rubric) >= 1


def test_rubric_for_transfer(fresh_state):
    rubric = assessment.rubric_for(
        "transfer", scenario_id="transfer-vet-clinic")
    assert len(rubric) >= 1


def test_rubric_for_unknown_returns_empty(fresh_state):
    assert assessment.rubric_for("pre-test", lab_slug="nonexistent") == []
    assert assessment.rubric_for("troubleshoot") == []


# ---------------------------------------------------------------------------
# score_response heuristic
# ---------------------------------------------------------------------------

def test_score_response_perfect_match():
    rubric = ["Identifies object storage for photos"]
    score, detail = assessment.score_response(
        "I would use object storage for the photos because they are unstructured.",
        rubric,
    )
    assert score == 100
    assert "[ok]" in detail


def test_score_response_no_match():
    rubric = ["Identifies object storage for photos"]
    score, detail = assessment.score_response(
        "I do not know the answer.",
        rubric,
    )
    assert score == 0
    assert "[ ]" in detail


def test_score_response_partial():
    rubric = [
        "Identifies object storage for photos",
        "Identifies a database for orders",
        "Explains access patterns",
    ]
    response = "I would use object storage for the photos."
    score, detail = assessment.score_response(response, rubric)
    assert 0 < score < 100


def test_score_response_empty_rubric():
    score, detail = assessment.score_response("any response", [])
    assert score is None
    assert "No rubric" in detail
