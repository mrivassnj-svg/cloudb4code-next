"""Milestone 3 — implementation labels: what is real, what is simulated.

Every lab page, stage page, terminal drill, and bounty page must say
what runs there, using the exact label text from the lab modules
(``LABEL`` / ``STEP_LABELS``) and ``stage_content.STAGE_LABELS``.
Lab pages must also stay free of cloud brand names and of the three
reworded fiction-as-fact phrases — including on pages rendered with a
fault active or after a step has run.
"""

import contextlib
import html
import io

from lunchrush import stage_content
from lunchrush.cli import main as cli_main
from lunchrush.labs import (
    stage1_boundary,
    stage2_storage,
    stage3_compute,
    stage4_router,
    stage5_rush,
    stage6_iam,
    stage7_pipeline,
    stage8_investigation,
)

LABS = [
    ("boundary", stage1_boundary),
    ("storage", stage2_storage),
    ("compute", stage3_compute),
    ("networking", stage4_router),
    ("scaling", stage5_rush),
    ("iam", stage6_iam),
    ("cicd", stage7_pipeline),
    ("monitoring", stage8_investigation),
]

TERMINAL_LABEL = (
    "What runs here: the AWS commands are real syntax, but they are "
    "never sent to any cloud — this drill is a cloud-service simulation "
    "you read and type. The local sandbox command beside each one is "
    "the real one, and it runs on this computer."
)

BOARD_LINE = (
    "The board itself is a simulation: the six bounties are invented "
    "scenarios based on real incident patterns — no real business "
    "submitted them."
)

BOUNTY_LOCAL_LABEL = (
    "What runs here: local implementation — the fix is verified by the "
    "real local rubric."
)

BOUNTY_SIM_LABEL = (
    "What runs here: cloud-service simulation — the fix is checked "
    "against a list and self-attested, not verified live."
)

BRAND_NAMES = ("AWS", "S3", "DynamoDB", "EC2", "Lambda")

BANNED_PHRASES = (
    "Send a real order",
    "an answer came back",
    "A real cloud account was made",
)


def run_cli(state_dir, *args):
    """Run cli.main(argv) with --dir, capturing stdout. Returns (rc, text)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cli_main(["--dir", str(state_dir), *args])
    return rc, buf.getvalue()


def _in_page(text, body):
    """The page HTML-escapes text (e.g. ' -> &#x27;); match that form."""
    return html.escape(text) in body


def _flatten_step_labels(step_labels):
    for value in step_labels.values():
        if isinstance(value, str):
            yield value
        else:
            yield from value


def test_lab_labels_match_stage_labels():
    """The stage page label for stages 1-8 is the matching lab's LABEL."""
    for number, (_slug, mod) in enumerate(LABS, 1):
        assert stage_content.STAGE_LABELS[number] == mod.LABEL, number


def test_every_lab_page_shows_its_label(web_client):
    _state_dir, client = web_client
    for slug, mod in LABS:
        status, body = client.get(f"/lab/{slug}")
        assert status == 200, slug
        assert _in_page(mod.LABEL, body), slug
        assert "What runs here:" in body, slug


def test_per_step_labels_appear_on_their_lab_page(web_client):
    _state_dir, client = web_client
    for slug, mod in LABS:
        status, body = client.get(f"/lab/{slug}")
        assert status == 200, slug
        for text in _flatten_step_labels(mod.STEP_LABELS):
            assert _in_page(text, body), (slug, text)


def test_every_stage_page_shows_its_label(web_client):
    _state_dir, client = web_client
    for key in list(range(1, 9)) + ["capstone"]:
        status, body = client.get(f"/stage/{key}")
        assert status == 200, key
        assert _in_page(stage_content.STAGE_LABELS[key], body), key
        assert "What runs here:" in body, key


def test_stages_index_shows_short_category_per_stage(web_client):
    _state_dir, client = web_client
    status, body = client.get("/stages")
    assert status == 200
    for key, category in stage_content.STAGE_CATEGORIES.items():
        assert category in body, key


def test_every_terminal_drill_page_shows_its_label(web_client):
    _state_dir, client = web_client
    for key in list(range(1, 9)) + ["capstone"]:
        status, body = client.get(f"/terminal/{key}")
        assert status == 200, key
        assert TERMINAL_LABEL in body, key


def test_terminal_drill_read_only_status_is_spelled_out(web_client):
    _state_dir, client = web_client
    status, body = client.get("/terminal/3")
    assert status == 200
    # The full READ_ONLY_MSG, not the bare word "read-only".
    assert "read-only drill — no sandbox check exists for this stage yet" in body


def test_bounty_board_says_it_is_a_simulation(web_client):
    _state_dir, client = web_client
    status, body = client.get("/bounties")
    assert status == 200
    assert BOARD_LINE in body


def test_bounty_detail_labels_by_stage(web_client):
    _state_dir, client = web_client
    # HOU-0142 is a seeded Stage 2 bounty: verified by the local rubric.
    status, body = client.get("/bounty/HOU-0142")
    assert status == 200
    assert BOUNTY_LOCAL_LABEL in body
    # EXT-0207 is a seeded Stage 3 bounty: checklist + self-attested.
    status, body = client.get("/bounty/EXT-0207")
    assert status == 200
    assert BOUNTY_SIM_LABEL in body


def test_no_brand_names_or_banned_phrases_on_lab_pages(web_client):
    _state_dir, client = web_client
    for slug, _mod in LABS:
        status, body = client.get(f"/lab/{slug}")
        assert status == 200, slug
        for brand in BRAND_NAMES:
            assert brand not in body, (slug, brand)
        for phrase in BANNED_PHRASES:
            assert phrase not in body, (slug, phrase)


def test_banned_phrases_absent_with_boundary_fault_active(web_client):
    state_dir, client = web_client
    # The cloud-created fault needs a boundary to break: record one
    # in the CLI first, the way a student would.
    rc, _ = run_cli(state_dir, "boundary", "--client", "customer phone",
                    "--server", "ordering app", "--cloud", "cloud, not used yet")
    assert rc == 0
    status, _ = client.post(
        "/lab/boundary", {"action": "inject-fault", "fault": "cloud-created"})
    assert status == 200
    status, body = client.get("/lab/boundary")
    assert status == 200
    # The fault's tutor question renders — with the reworded text.
    assert "A pretend cloud account was made" in body
    for phrase in BANNED_PHRASES:
        assert phrase not in body, phrase
    for brand in BRAND_NAMES:
        assert brand not in body, brand


def test_banned_phrases_absent_after_networking_send_step(web_client):
    _state_dir, client = web_client
    status, _ = client.post(
        "/lab/networking", {"action": "do-step", "step": "send"})
    assert status == 200
    status, body = client.get("/lab/networking")
    assert status == 200
    # The send step's "Last action" output renders — reworded.
    assert "Both simulated orders reached" in body
    assert "the log records each trip" in body
    for phrase in BANNED_PHRASES:
        assert phrase not in body, phrase
    for brand in BRAND_NAMES:
        assert brand not in body, brand
