"""Instructor access and reporting.

Collects progress summaries across multiple student state directories
and formats them for an instructor: who is enrolled, how far each
student has got, which labs are green, and which assessments need
scoring.

Usage (CLI):
    python -m lunchrush instructor --scan <dir>   # scan <dir> for student dirs
    python -m lunchrush instructor --student <dir> # summary for one student

The module is stdlib-only: no pandas, no third-party tools.
"""

import json
import os
from pathlib import Path

from . import progress, student


# ---------------------------------------------------------------------------
# Workspace discovery
# ---------------------------------------------------------------------------

def find_student_dirs(scan_dir):
    """Return a list of Path objects that look like student state directories.

    A directory is treated as a student workspace if it contains either
    ``student.json`` or ``venture.json`` (the two canonical files the
    course creates).  The scan is one level deep: each immediate
    subdirectory of ``scan_dir`` is checked.

    ``scan_dir`` itself is also checked, so a single-student install
    (the default: ``./lunchrush_state``) is found when you pass that
    directory directly.
    """
    root = Path(scan_dir)
    candidates = [root] + sorted(root.iterdir()) if root.is_dir() else []
    found = []
    for p in candidates:
        if not p.is_dir():
            continue
        if ((p / "student.json").exists() or (p / "venture.json").exists()
                or (p / "progress.json").exists()):
            found.append(p)
    return found


def _make_state(path):
    from .state import State
    return State(path)


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def student_summary(state_dir):
    """Progress summary for one student directory.  Returns a dict."""
    state = _make_state(state_dir)
    return progress.summary(state)


def cohort_report(scan_dir):
    """Progress summary for every student under ``scan_dir``.

    Returns a list of summary dicts, sorted by ``last_active`` descending
    (most recently active first).
    """
    dirs = find_student_dirs(scan_dir)
    summaries = []
    for d in dirs:
        try:
            summaries.append(student_summary(d))
        except Exception:
            # A corrupt or empty directory is skipped, not a crash.
            pass
    summaries.sort(key=lambda s: s.get("last_active") or "", reverse=True)
    return summaries


def format_summary(s):
    """Format one student summary as a human-readable string."""
    lines = [
        f"Student:      {s.get('display_name') or s.get('student_id', 'unknown')}",
        f"ID:           {s.get('student_id', 'unknown')}",
        f"Cohort:       {s.get('cohort') or '—'}",
        f"Business:     {s.get('business', 'none')}",
        f"Enrolled:     {s.get('enrolled_at', 'unknown')}",
        f"Last active:  {s.get('last_active', 'unknown')}",
    ]
    story = s.get("story", {})
    lines.append(
        f"Story:        {story.get('scenes_visited', 0)} scenes visited"
        + (", finale reached" if story.get("finale_reached") else "")
    )
    labs = s.get("labs", {})
    if labs:
        lines.append("Labs:")
        for slug, lab in labs.items():
            lines.append(
                f"  {slug:<12} best {lab.get('best', lab.get('best_rubric', '0/0'))} | "
                f"{lab['attempts']} attempt(s) | "
                f"{lab['faults_fixed']}/{lab['faults_injected']} faults fixed/injected"
            )
    else:
        lines.append("Labs:         none started")
    asmts = s.get("assessments", {})
    lines.append(
        f"Assessments:  {asmts.get('total', 0)} total, "
        f"{asmts.get('scored', 0)} scored"
        + (f", avg score {asmts.get('avg_score')}" if asmts.get("avg_score") else "")
    )
    return "\n".join(lines)


def format_cohort_report(summaries):
    """Format a list of summaries as a cohort-level table string."""
    if not summaries:
        return "No student directories found."
    header = (
        f"{'Name':<20} {'Business':<22} {'Story':>6} {'Labs':>5} "
        f"{'Asmts':>6} {'Last active'}"
    )
    lines = [header, "-" * len(header)]
    for s in summaries:
        name = (s.get("display_name") or s.get("student_id", "?"))[:20]
        biz = (s.get("business") or "—")[:22]
        story = s.get("story", {}).get("scenes_visited", 0)
        labs = len(s.get("labs", {}))
        asmts = s.get("assessments", {}).get("total", 0)
        last = (s.get("last_active") or "?")[:19]
        lines.append(
            f"{name:<20} {biz:<22} {story:>6} {labs:>5} {asmts:>6} {last}"
        )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Needs-scoring queue
# ---------------------------------------------------------------------------

def needs_scoring(scan_dir):
    """Return a list of (state_dir, index, entry) tuples for every
    assessment that has a response but no score yet.

    Instructors use this to find the queue of responses to review.
    """
    queue = []
    for d in find_student_dirs(scan_dir):
        state = _make_state(d)
        for i, entry in enumerate(progress.list_assessments(state)):
            if entry.get("response") and entry.get("score") is None:
                queue.append((str(d), i, entry))
    return queue
