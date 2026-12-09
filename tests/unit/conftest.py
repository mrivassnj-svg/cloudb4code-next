"""Unit-test fixtures for the CloudB4Code Next lab modules.

The root ``tests/conftest.py`` (shared with the integration tests)
defines ``fresh_state`` as a *path*. The unit tests need a ``State``
object, so this directory-local conftest shadows that fixture with a
State-returning one — integration tests under ``tests/integration/``
are unaffected.

Also adds the ``tests/`` directory to ``sys.path`` so unit tests can
``from fixtures.lab_cycle import ...``.
"""

import sys
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parents[1]
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from lunchrush.state import State  # noqa: E402


@pytest.fixture
def fresh_state(tmp_path):
    """A brand-new, unprovisioned State in its own temp directory.

    Never the repo's real ``lunchrush_state/``.
    """
    return State(tmp_path / "lunchrush_state")


@pytest.fixture
def venture_state(fresh_state):
    """A fresh state with a venture profile saved (Pedal & Wrench).

    NOTE: the preset key is "bikeshop" — ``preset_profile("Pedal &
    Wrench")`` raises KeyError, because PRESETS is keyed by slug, not
    by business name.
    """
    from lunchrush import venture

    venture.save(fresh_state, venture.preset_profile("bikeshop"))
    return fresh_state
