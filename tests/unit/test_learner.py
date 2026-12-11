"""Unit tests for Milestone 2: student.py, progress.py, instructor.py."""

import json

import pytest

from lunchrush import student, progress, instructor, venture
from lunchrush.state import State


# ---------------------------------------------------------------------------
# student.py
# ---------------------------------------------------------------------------

def test_student_load_returns_none_on_missing_file(fresh_state):
    assert student.load(fresh_state) is None


def test_student_enrol_creates_profile(fresh_state):
    p = student.enrol(fresh_state, display_name="Michael R.", cohort="batch-01")
    assert p["display_name"] == "Michael R."
    assert p["cohort"] == "batch-01"
    assert p["student_id"].startswith("s-")
    assert len(p["student_id"]) == 10  # "s-" + 8 hex
    assert p["enrolled_at"]
    # Persisted on disk.
    assert fresh_state.student_path.exists()


def test_student_enrol_is_idempotent(fresh_state):
    p1 = student.enrol(fresh_state, display_name="Alice")
    p2 = student.enrol(fresh_state, display_name="Bob")  # second call ignored
    assert p2["student_id"] == p1["student_id"]
    assert p2["display_name"] == "Alice"  # original preserved


def test_student_load_or_create_creates_if_missing(fresh_state):
    p = student.load_or_create(fresh_state)
    assert p["student_id"].startswith("s-")


def test_student_load_or_create_returns_existing(fresh_state):
    p1 = student.enrol(fresh_state, display_name="Alex")
    p2 = student.load_or_create(fresh_state)
    assert p1["student_id"] == p2["student_id"]


def test_student_update_changes_allowed_fields(fresh_state):
    student.enrol(fresh_state)
    p = student.update(fresh_state, display_name="New Name", cohort="batch-02",
                       instructor_notes="Doing well")
    assert p["display_name"] == "New Name"
    assert p["cohort"] == "batch-02"
    assert p["instructor_notes"] == "Doing well"
    # Persisted.
    loaded = student.load(fresh_state)
    assert loaded["display_name"] == "New Name"


def test_student_update_does_not_change_id_or_enrolled_at(fresh_state):
    p1 = student.enrol(fresh_state)
    orig_id = p1["student_id"]
    orig_enrolled = p1["enrolled_at"]
    p2 = student.update(fresh_state, student_id="hacked", enrolled_at="1970")
    # student_id and enrolled_at are immutable via update().
    assert p2["student_id"] == orig_id
    assert p2["enrolled_at"] == orig_enrolled


def test_student_load_handles_corrupt_file(fresh_state):
    fresh_state.ensure_dirs()
    fresh_state.student_path.write_text("{not json")
    assert student.load(fresh_state) is None


def test_student_path_is_under_root(fresh_state):
    assert str(fresh_state.student_path).startswith(str(fresh_state.root))


# ---------------------------------------------------------------------------
# progress.py
# ---------------------------------------------------------------------------

def test_progress_load_defaults_on_missing_file(fresh_state):
    p = progress.load(fresh_state)
    assert p["labs"] == {}
    assert p["assessments"] == []
    assert p["story"]["scenes_visited"] == 0
    assert p["story"]["finale_reached"] is False


def test_progress_record_rubric(fresh_state):
    progress.record_rubric(fresh_state, "storage", 6, 6)
    p = progress.load(fresh_state)
    assert p["labs"]["storage"]["attempts"] == 1
    assert p["labs"]["storage"]["best_rubric"] == [6, 6]


def test_progress_record_rubric_tracks_best(fresh_state):
    progress.record_rubric(fresh_state, "storage", 3, 6)
    progress.record_rubric(fresh_state, "storage", 6, 6)
    progress.record_rubric(fresh_state, "storage", 4, 6)
    p = progress.load(fresh_state)
    assert p["labs"]["storage"]["best_rubric"] == [6, 6]
    assert p["labs"]["storage"]["attempts"] == 3


def test_progress_record_fault_injected_and_fixed(fresh_state):
    progress.record_fault_injected(fresh_state, "storage", "orders-in-bucket")
    progress.record_fault_fixed(fresh_state, "storage", "orders-in-bucket")
    p = progress.load(fresh_state)
    assert "orders-in-bucket" in p["labs"]["storage"]["faults_injected"]
    assert "orders-in-bucket" in p["labs"]["storage"]["faults_fixed"]


def test_progress_fault_not_duplicated_on_repeat(fresh_state):
    for _ in range(3):
        progress.record_fault_injected(fresh_state, "iam", "everyone-admin")
    p = progress.load(fresh_state)
    assert p["labs"]["iam"]["faults_injected"].count("everyone-admin") == 1


def test_progress_sync_story(tmp_path):
    state = State(tmp_path / "lunchrush_state")
    venture.save(state, venture.preset_profile("bikeshop"))
    # Walk the story one step.
    profile = venture.load(state)
    profile["story_visited"] = ["day_one", "getting_online", "catalog_first"]
    profile["story_flags"] = {"capstone_defence": "cost"}
    venture.save(state, profile)
    progress.sync_story(state)
    p = progress.load(state)
    assert p["story"]["scenes_visited"] == 3
    assert p["story"]["finale_reached"] is True
    assert p["story"]["capstone_defence"] == "cost"


def test_progress_add_assessment(fresh_state):
    entry = progress.add_assessment(
        fresh_state, "pre-test",
        prompt="What is a bucket?",
        response="A place to store files",
        lab="storage",
    )
    assert entry["type"] == "pre-test"
    assert entry["lab"] == "storage"
    assert entry["score"] is None
    p = progress.load(fresh_state)
    assert len(p["assessments"]) == 1


def test_progress_score_assessment(fresh_state):
    progress.add_assessment(
        fresh_state, "post-test",
        prompt="Explain IAM least privilege.",
        response="Give only the permissions needed for the job.",
    )
    scored = progress.score_assessment(fresh_state, 0, score=85, notes="Good answer")
    assert scored["score"] == 85
    assert scored["notes"] == "Good answer"
    assert scored["scored_at"]


def test_progress_score_assessment_raises_on_bad_index(fresh_state):
    with pytest.raises(IndexError):
        progress.score_assessment(fresh_state, 99, score=50)


def test_progress_list_assessments_filter(fresh_state):
    progress.add_assessment(fresh_state, "pre-test", "Q1", lab="storage")
    progress.add_assessment(fresh_state, "post-test", "Q2", lab="storage")
    progress.add_assessment(fresh_state, "pre-test", "Q3", lab="iam")

    all_a = progress.list_assessments(fresh_state)
    assert len(all_a) == 3

    pre_only = progress.list_assessments(fresh_state, assessment_type="pre-test")
    assert len(pre_only) == 2

    storage_only = progress.list_assessments(fresh_state, lab="storage")
    assert len(storage_only) == 2

    pre_storage = progress.list_assessments(
        fresh_state, assessment_type="pre-test", lab="storage")
    assert len(pre_storage) == 1


def test_progress_summary_structure(tmp_path):
    state = State(tmp_path / "lunchrush_state")
    venture.save(state, venture.preset_profile("lunchrush"))
    student.enrol(state, display_name="Test Student", cohort="c1")
    progress.record_rubric(state, "storage", 6, 6)
    progress.add_assessment(state, "pre-test", "Q", response="A")
    progress.score_assessment(state, 0, score=70)

    s = progress.summary(state)
    assert s["business"] == "LunchRush"
    assert s["display_name"] == "Test Student"
    assert s["cohort"] == "c1"
    assert s["labs"]["storage"]["best"] == "6/6"
    assert s["assessments"]["total"] == 1
    assert s["assessments"]["scored"] == 1
    assert s["assessments"]["avg_score"] == 70.0


def test_progress_handles_corrupt_file(fresh_state):
    fresh_state.ensure_dirs()
    fresh_state.progress_path.write_text("{bad json")
    p = progress.load(fresh_state)
    assert p["labs"] == {}


def test_progress_path_is_under_root(fresh_state):
    assert str(fresh_state.progress_path).startswith(str(fresh_state.root))


# ---------------------------------------------------------------------------
# instructor.py
# ---------------------------------------------------------------------------

def test_instructor_find_student_dirs_with_venture(tmp_path):
    # Create two student sub-directories with venture files.
    for name in ("student_a", "student_b"):
        d = tmp_path / name
        d.mkdir()
        state = State(d)
        venture.save(state, venture.preset_profile("lunchrush"))
    dirs = instructor.find_student_dirs(tmp_path)
    assert len(dirs) == 2


def test_instructor_find_student_dirs_with_student_json(tmp_path):
    d = tmp_path / "s1"
    d.mkdir()
    (d / "student.json").write_text(json.dumps({"student_id": "s-abc123ef"}))
    dirs = instructor.find_student_dirs(tmp_path)
    assert any(p.name == "s1" for p in dirs)


def test_instructor_find_student_dirs_excludes_non_student(tmp_path):
    # An empty subdirectory should not be returned.
    (tmp_path / "empty_dir").mkdir()
    dirs = instructor.find_student_dirs(tmp_path)
    assert all(p.name != "empty_dir" for p in dirs)


def test_instructor_student_summary(tmp_path):
    state_dir = tmp_path / "s1"
    state = State(state_dir)
    venture.save(state, venture.preset_profile("bikeshop"))
    student.enrol(state, display_name="Alice", cohort="c1")
    progress.record_rubric(state, "boundary", 6, 6)

    s = instructor.student_summary(state_dir)
    assert s["business"] == "Pedal & Wrench"
    assert s["display_name"] == "Alice"
    assert s["labs"]["boundary"]["best"] == "6/6"


def test_instructor_cohort_report(tmp_path):
    for i, preset in enumerate(("lunchrush", "bikeshop", "bakery")):
        d = tmp_path / f"student_{i}"
        state = State(d)
        venture.save(state, venture.preset_profile(preset))
        student.enrol(state, display_name=f"Student {i}")
    report = instructor.cohort_report(tmp_path)
    assert len(report) == 3
    assert all("business" in r for r in report)


def test_instructor_cohort_report_handles_corrupt_dir(tmp_path):
    good = tmp_path / "good"
    good.mkdir()
    state = State(good)
    venture.save(state, venture.preset_profile("lunchrush"))
    # A directory that will error on read.
    bad = tmp_path / "bad"
    bad.mkdir()
    (bad / "student.json").write_text("{corrupt")
    # Should not raise; the corrupt one is skipped.
    report = instructor.cohort_report(tmp_path)
    assert any(r.get("business") == "LunchRush" for r in report)


def test_instructor_format_summary_includes_key_fields(tmp_path):
    state_dir = tmp_path / "s"
    state = State(state_dir)
    venture.save(state, venture.preset_profile("lunchrush"))
    student.enrol(state, display_name="Zara", cohort="c1")
    progress.record_rubric(state, "storage", 6, 6)
    s = instructor.student_summary(state_dir)
    text = instructor.format_summary(s)
    assert "Zara" in text
    assert "LunchRush" in text
    assert "storage" in text


def test_instructor_format_cohort_report(tmp_path):
    d = tmp_path / "s"
    state = State(d)
    venture.save(state, venture.preset_profile("bakery"))
    student.enrol(state, display_name="Remi")
    report = instructor.cohort_report(tmp_path)
    text = instructor.format_cohort_report(report)
    assert "Remi" in text
    assert "Crumb" in text


def test_instructor_needs_scoring_queue(tmp_path):
    state_dir = tmp_path / "s"
    state = State(state_dir)
    progress.add_assessment(
        state, "post-test",
        prompt="Explain least privilege.",
        response="Only grant needed permissions.",
        lab="iam",
    )
    queue = instructor.needs_scoring(tmp_path)
    assert len(queue) == 1
    state_path, idx, entry = queue[0]
    assert entry["type"] == "post-test"
    assert entry["score"] is None
