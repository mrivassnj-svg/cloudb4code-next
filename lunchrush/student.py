"""Student identity — separate from the business profile.

The venture profile (venture.json) describes the *business* a student
chose to build: its name, owner, type, seed data, and story flags.  It
is intentionally business-focused so the story and sandbox stay clean.

The student profile (student.json) describes the *learner*: who they
are, which cohort they belong to, when they enrolled, and any
instructor-set metadata.  Keeping these two files separate means:

- The business can be reset or swapped without losing the student's
  identity and enrolment history.
- Multiple students can work in the same system: each student has their
  own state directory; the student profile inside it identifies them.
- The instructor can read student profiles across directories without
  reading unrelated business data.

Schema (student.json):
    {
      "student_id": "s-<8 hex chars>",   # stable, generated once
      "display_name": "Michael R.",       # optional free text
      "cohort": "batch-01",               # optional instructor-set tag
      "enrolled_at": "2026-12-11T00:00:00",  # ISO 8601 UTC
      "instructor_notes": "",             # optional, written by instructor
    }
"""

import json
import os
import secrets
import time
from pathlib import Path


def _now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())


def _student_path(state):
    return state.root / "student.json"


def _new_id():
    return "s-" + secrets.token_hex(4)


def _default():
    return {
        "student_id": _new_id(),
        "display_name": "",
        "cohort": "",
        "enrolled_at": _now_iso(),
        "instructor_notes": "",
    }


def load(state):
    """Load the student profile, or None if none exists yet."""
    p = _student_path(state)
    if not p.exists():
        return None
    try:
        data = json.loads(p.read_text())
    except (ValueError, OSError):
        return None
    if not isinstance(data, dict):
        return None
    return data


def save(state, profile):
    """Write the student profile."""
    state.ensure_dirs()
    _student_path(state).write_text(json.dumps(profile, indent=2))


def enrol(state, display_name="", cohort=""):
    """Create a student profile for this state directory (idempotent).

    If a profile already exists it is returned unchanged, so calling
    ``enrol`` twice on the same directory is safe.  Returns the profile.
    """
    existing = load(state)
    if existing is not None:
        return existing
    profile = _default()
    profile["display_name"] = str(display_name).strip()
    profile["cohort"] = str(cohort).strip()
    save(state, profile)
    return profile


def update(state, **kwargs):
    """Update fields on an existing student profile.

    Only ``display_name``, ``cohort``, and ``instructor_notes`` may be
    changed this way.  ``student_id`` and ``enrolled_at`` are immutable
    once set.  Creates the profile first if it does not exist yet.
    Returns the updated profile.
    """
    profile = load(state) or _default()
    for key in ("display_name", "cohort", "instructor_notes"):
        if key in kwargs:
            profile[key] = str(kwargs[key])
    save(state, profile)
    return profile


def load_or_create(state):
    """Load the student profile, creating one silently if it does not exist."""
    p = load(state)
    if p is not None:
        return p
    return enrol(state)
