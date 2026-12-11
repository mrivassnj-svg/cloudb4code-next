"""Per-student progress and assessment history.

Tracks what a student has attempted, scored, and demonstrated across
the eight labs plus the capstone.  The data lives in
``<state dir>/progress.json``:

    {
      "labs": {
        "boundary": {
          "attempts": 1,              # times the rubric was run
          "best_rubric": [6, 6],      # highest [passed, total] achieved
          "faults_injected": ["boundary-missing"],
          "faults_fixed": ["boundary-missing"],
          "last_at": "2026-12-11T...",
        },
        ...
      },
      "assessments": [               # list, chronological
        {
          "type": "pre-test" | "post-test" | "transfer" | "troubleshoot"
                | "architecture-defence" | "retention",
          "lab": "storage" | null,
          "prompt": "...",
          "response": "...",
          "score": 0-100 | null,     # null until scored
          "scored_at": "..." | null,
          "notes": "",               # instructor notes on this response
          "created_at": "...",
        }
      ],
      "story": {
        "scenes_visited": 10,
        "finale_reached": true | false,
        "capstone_defence": "cost" | null,
      },
      "last_active": "2026-12-11T...",
    }

The progress module never modifies venture.json or state.json — it only
reads them (to populate a summary) and writes progress.json.
"""

import json
import time
from pathlib import Path

from . import venture


def _now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())


def _progress_path(state):
    return state.root / "progress.json"


def _default():
    return {
        "labs": {},
        "assessments": [],
        "story": {
            "scenes_visited": 0,
            "finale_reached": False,
            "capstone_defence": None,
        },
        "last_active": _now_iso(),
    }


# ---------------------------------------------------------------------------
# Load / save
# ---------------------------------------------------------------------------

def load(state):
    """Load progress data, or an empty default if none exists yet."""
    p = _progress_path(state)
    if not p.exists():
        return _default()
    try:
        data = json.loads(p.read_text())
    except (ValueError, OSError):
        return _default()
    if not isinstance(data, dict):
        return _default()
    # Fill missing top-level keys defensively.
    out = _default()
    out.update(data)
    return out


def _save(state, data):
    state.ensure_dirs()
    _progress_path(state).write_text(json.dumps(data, indent=2))


# ---------------------------------------------------------------------------
# Lab progress
# ---------------------------------------------------------------------------

def _lab_default():
    return {
        "attempts": 0,
        "best_rubric": [0, 0],
        "faults_injected": [],
        "faults_fixed": [],
        "last_at": None,
    }


def record_rubric(state, lab_slug, passed, total):
    """Record a rubric run for a lab.  Updates best score and attempt count."""
    data = load(state)
    lab = data["labs"].setdefault(lab_slug, _lab_default())
    lab["attempts"] += 1
    if [passed, total] > lab["best_rubric"]:
        lab["best_rubric"] = [passed, total]
    lab["last_at"] = _now_iso()
    data["last_active"] = _now_iso()
    _save(state, data)


def record_fault_injected(state, lab_slug, fault_id):
    """Record that a fault was injected."""
    data = load(state)
    lab = data["labs"].setdefault(lab_slug, _lab_default())
    if fault_id not in lab["faults_injected"]:
        lab["faults_injected"].append(fault_id)
    lab["last_at"] = _now_iso()
    data["last_active"] = _now_iso()
    _save(state, data)


def record_fault_fixed(state, lab_slug, fault_id):
    """Record that a fault was diagnosed and fixed."""
    data = load(state)
    lab = data["labs"].setdefault(lab_slug, _lab_default())
    if fault_id not in lab["faults_fixed"]:
        lab["faults_fixed"].append(fault_id)
    lab["last_at"] = _now_iso()
    data["last_active"] = _now_iso()
    _save(state, data)


# ---------------------------------------------------------------------------
# Story progress
# ---------------------------------------------------------------------------

def sync_story(state):
    """Read story state from venture.json and mirror it into progress.json."""
    data = load(state)
    profile = venture.load(state)
    if profile:
        visited = profile.get("story_visited") or []
        flags = profile.get("story_flags") or {}
        data["story"]["scenes_visited"] = len(set(visited))
        data["story"]["finale_reached"] = bool(flags.get("capstone_defence"))
        data["story"]["capstone_defence"] = flags.get("capstone_defence")
    data["last_active"] = _now_iso()
    _save(state, data)


# ---------------------------------------------------------------------------
# Assessments
# ---------------------------------------------------------------------------

def add_assessment(state, assessment_type, prompt, response="",
                   lab=None, score=None):
    """Add a new assessment entry.

    ``assessment_type`` is one of:
      pre-test | post-test | transfer | troubleshoot |
      architecture-defence | retention

    Returns the assessment dict.
    """
    entry = {
        "type": assessment_type,
        "lab": lab,
        "prompt": str(prompt),
        "response": str(response),
        "score": score,
        "scored_at": _now_iso() if score is not None else None,
        "notes": "",
        "created_at": _now_iso(),
    }
    data = load(state)
    data["assessments"].append(entry)
    data["last_active"] = _now_iso()
    _save(state, data)
    return entry


def score_assessment(state, index, score, notes=""):
    """Set the score and notes on an existing assessment entry by index."""
    data = load(state)
    assessments = data.get("assessments", [])
    if not (0 <= index < len(assessments)):
        raise IndexError(f"No assessment at index {index}.")
    assessments[index]["score"] = score
    assessments[index]["scored_at"] = _now_iso()
    assessments[index]["notes"] = str(notes)
    _save(state, data)
    return assessments[index]


def list_assessments(state, assessment_type=None, lab=None):
    """Return all assessments, optionally filtered by type and/or lab."""
    data = load(state)
    items = data.get("assessments", [])
    if assessment_type:
        items = [a for a in items if a.get("type") == assessment_type]
    if lab:
        items = [a for a in items if a.get("lab") == lab]
    return items


# ---------------------------------------------------------------------------
# Summary (for the student and for the instructor)
# ---------------------------------------------------------------------------

def summary(state):
    """Return a human-readable summary dict suitable for display or export.

    Includes: student identity (from student.py), business name (from
    venture.py), lab progress, story progress, and assessment counts.
    """
    from . import student as student_mod

    data = load(state)
    profile = venture.load(state)
    student = student_mod.load(state)

    labs_summary = {}
    for slug, lab in data.get("labs", {}).items():
        p, t = lab["best_rubric"]
        labs_summary[slug] = {
            "best": f"{p}/{t}",
            "attempts": lab["attempts"],
            "faults_injected": len(lab["faults_injected"]),
            "faults_fixed": len(lab["faults_fixed"]),
        }

    assessments = data.get("assessments", [])
    scored = [a for a in assessments if a.get("score") is not None]
    scores = [a["score"] for a in scored]
    avg_score = round(sum(scores) / len(scores), 1) if scores else None

    return {
        "student_id": (student or {}).get("student_id", "unknown"),
        "display_name": (student or {}).get("display_name", ""),
        "cohort": (student or {}).get("cohort", ""),
        "business": (profile or {}).get("name", "none"),
        "enrolled_at": (student or {}).get("enrolled_at", "unknown"),
        "last_active": data.get("last_active", "unknown"),
        "story": data.get("story", {}),
        "labs": labs_summary,
        "assessments": {
            "total": len(assessments),
            "scored": len(scored),
            "avg_score": avg_score,
        },
    }
