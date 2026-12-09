"""Web integration tests — browser workflows against the ephemeral-port
server (ThreadingHTTPServer on 127.0.0.1:0, fresh tmp state per test).

The client follows the server's 303 redirects, so a POST returns the
page the student lands on afterwards.
"""

import re

from lunchrush import tutor
from lunchrush.labs import stage2_storage


def lab_post(client, action, **extra):
    """POST one Storage lab action; returns (status, body)."""
    return client.post("/lab/storage", {"action": action, **extra})


def storage_lab_green(client):
    """Drive the Storage lab to rubric 6/6; returns the rubric page body."""
    status, _ = lab_post(client, "provision")
    assert status == 200
    status, _ = lab_post(client, "store-photos")
    assert status == 200
    status, _ = lab_post(client, "store-orders")
    assert status == 200
    status, body = lab_post(client, "rubric")
    assert status == 200
    assert "Result: 6/6 checks passed." in body
    return body


def test_home_fresh_state_shows_no_business_yet(web_client):
    _state_dir, client = web_client
    status, body = client.get("/")
    assert status == 200
    assert "No business yet" in body
    assert "Your path" in body
    assert "Pick a story line" in body


def test_home_with_venture_shows_run_overview(web_client):
    state_dir, client = web_client
    status, body = client.post(
        "/story", {"action": "pick-preset", "preset": "lunchrush"})
    assert status == 200  # lands on the shopkeeper page after the redirect
    status, body = client.get("/")
    assert status == 200
    assert "Your business" in body
    assert "LunchRush" in body
    assert "Your run so far" in body
    assert "Sandbox: not provisioned yet" in body


def test_story_chooser_pick_preset_and_advance_to_finale(web_client):
    _state_dir, client = web_client
    status, body = client.get("/story")
    assert status == 200
    assert "Pick a story line" in body
    for name in ("Pedal &amp; Wrench", "LunchRush", "Crumb &amp; Crust Bakery"):
        assert name in body

    # Pick a preset: the chooser form posts action=pick-preset + preset.
    status, body = client.post(
        "/story", {"action": "pick-preset", "preset": "bikeshop"})
    assert status == 200
    assert "Create your shopkeeper" in body

    # Skip the optional shopkeeper; the story opens on scene 1.
    status, body = client.post("/character", {"action": "skip"})
    assert status == 200
    assert "Scene 1 of 34 in the arc" in body
    assert "day_one" in body

    # Take the first choice at every scene until the finale.
    for _ in range(45):
        status, body = client.get("/story")
        assert status == 200
        if "That's the whole story." in body:
            break
        status, body = client.post("/story", {"choice": "1"})
        assert status == 200
    else:
        raise AssertionError("story did not reach the finale in 45 steps")
    assert "That's the whole story." in body
    assert "Pedal &amp; Wrench" in body


def test_storage_lab_page_shows_ease_in_and_step_buttons(web_client):
    _state_dir, client = web_client
    status, body = client.get("/lab/storage")
    assert status == 200
    assert stage2_storage.EASE_IN[:40] in body
    assert "Provision (bucket + database + IAM)" in body
    assert "Store photos" in body
    assert "Store orders" in body
    assert "Run the rubric" in body
    assert "Inject fault" in body


def test_storage_lab_full_break_fix_cycle_via_web(web_client):
    _state_dir, client = web_client
    storage_lab_green(client)

    # Break it on purpose: the rubric must drop.
    status, _ = lab_post(client, "inject-fault", fault="orders-in-bucket")
    assert status == 200
    status, body = lab_post(client, "rubric")
    assert status == 200
    assert "Result: 6/6 checks passed." not in body
    assert "FAIL" in body
    assert "orders-not-in-bucket" in body

    # Fix it: the rubric must come back to 6/6.
    status, _ = lab_post(client, "fix", fix="orders")
    assert status == 200
    status, body = lab_post(client, "rubric")
    assert status == 200
    assert "Result: 6/6 checks passed." in body


def test_storage_lab_revoke_read_cycle_via_web(web_client):
    _state_dir, client = web_client
    storage_lab_green(client)

    status, _ = lab_post(client, "inject-fault", fault="revoke-read")
    assert status == 200
    status, body = lab_post(client, "rubric")
    assert "Result: 6/6 checks passed." not in body
    assert "bucket-readable-by-app" in body

    status, _ = lab_post(client, "fix", fix="permissions")
    assert status == 200
    status, body = lab_post(client, "rubric")
    assert "Result: 6/6 checks passed." in body


def test_tutor_mcq_wrong_pick_then_correct_pick(web_client):
    _state_dir, client = web_client
    storage_lab_green(client)
    status, _ = lab_post(client, "inject-fault", fault="orders-in-bucket")
    assert status == 200

    # Fault question 1: correct answer is B ("In the bucket, as whole files").
    question = tutor.FAULT_QUESTIONS["orders-in-bucket"][0]
    assert tutor.LETTERS[question["correct"]] == "B"
    wrong_letter = "A"

    # A wrong pick: told it is wrong, without being told the right answer.
    status, body = client.post("/lab/storage", {
        "action": "tutor-answer", "q": "0", "answer": wrong_letter})
    assert status == 200
    assert "Not quite" in body
    assert "Correct —" not in body
    assert "You picked A:" in body

    # The correct pick: "Correct" plus the why-not explanations.
    status, body = client.post("/lab/storage", {
        "action": "tutor-answer", "q": "0", "answer": "B"})
    assert status == 200
    assert "Correct — B." in body
    assert "Why B is right:" in body
    assert "Why the other options could not be right:" in body
    # Every wrong option's explanation is shown.
    for letter in ("A", "C", "D"):
        assert re.search(rf"<strong>{letter}\.</strong>", body)


def test_tutor_bubble_wrong_then_correct_on_lab_page(web_client):
    """Same MCQ engine through the '?' tutor bubble (POST /tutor)."""
    state_dir, client = web_client
    storage_lab_green(client)
    status, _ = lab_post(client, "inject-fault", fault="orders-in-bucket")
    assert status == 200

    # Ask for the question, then answer it wrong, then right.
    status, _ = client.post(
        "/tutor", {"page": "/lab/storage", "message": "stuck"})
    assert status == 200
    status, body = client.post(
        "/tutor", {"page": "/lab/storage", "message": "A"})
    assert status == 200
    assert "Not quite" in body
    assert "Correct —" not in body
    status, body = client.post(
        "/tutor", {"page": "/lab/storage", "message": "B"})
    assert status == 200
    assert "Correct — B." in body
    assert "Why the other options could not be right:" in body


def test_stages_pages_list_8_stages_plus_capstone(web_client):
    _state_dir, client = web_client
    status, body = client.get("/stages")
    assert status == 200
    for n in range(1, 9):
        assert f"Stage {n} —" in body
    assert "Capstone — Defend the Architecture" in body

    for path in ("/stage/2", "/stage/5", "/stage/capstone"):
        status, body = client.get(path)
        assert status == 200, path
    status, body = client.get("/stage/2")
    assert "Stage 2" in body
    status, body = client.get("/stage/5")
    assert "Stage 5" in body


def test_terminal_and_bounties_pages_return_200(web_client):
    _state_dir, client = web_client
    status, body = client.get("/terminal")
    assert status == 200
    assert "Terminal" in body

    status, body = client.get("/bounties")
    assert status == 200
    assert "Bounty Board" in body
    assert "HOU-0142" in body  # a seeded Storage bounty


def test_lab_index_lists_concept_labs(web_client):
    _state_dir, client = web_client
    status, body = client.get("/lab")
    assert status == 200
    for concept in ("Boundary", "Storage", "Compute", "Networking",
                    "Scaling", "IAM", "CI/CD", "Monitoring"):
        assert concept in body


def test_unknown_route_returns_404(web_client):
    _state_dir, client = web_client
    status, body = client.get("/definitely-not-a-page")
    assert status == 404
    assert "Not found" in body
    status, body = client.get("/images/not-a-scene.png")
    assert status == 404
