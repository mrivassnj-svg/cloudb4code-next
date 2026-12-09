"""CI/CD lab: how a change gets out without breaking what already works.

The student runs a good change through the pipeline to the human
approval gate, approves it, and verifies it live; then runs a bad
change and watches the pipeline stop at the failing test; then rolls
a change back to prove the way back works. A failing test blocks
deploy — nothing goes live until the checks pass and a human says yes
(delivery), or the tests pass on their own (deployment) — and every
run and every step is written to the pipeline log.

Self-contained: own state file, own rubric, own faults, own tutor
questions. Plain language everywhere. The tutor never names the fix
or the repair commands.
"""

import json

from .. import pipeline

NUMBER = 7
SLUG = "cicd"
TITLE = "CI/CD"

EASE_IN = (
    "Every app changes, and a bad change pushed live in a hurry can break "
    "ordering for every customer at once. This lab is a pipeline — the "
    "steps a change must pass before customers can reach it: build it, "
    "test it, wait for a human to say yes, put it live, then check it is "
    "really live. A failing test stops everything, and if a bad change "
    "does get out, the old version goes back."
)

# What runs here: cloud-service simulation — a local record, not a build.
LABEL = ("Cloud-service simulation — the pipeline is a local record, not "
         "a real build. No code is compiled, no test runs, nothing "
         "deploys; 'live' is a word in a local file.")

STEP_LABELS = {
    "verify": ("Simulated check — it compares two words in a local file, "
               "it does not probe a live app."),
}

GOOD_CHANGE = "menu-v2"
BAD_CHANGE = "menu-v3-broken"
ROLLBACK_CHANGE = "menu-v3"

STEPS = [
    {"id": "good-change",
     "title": "Run a good change to the gate",
     "image": "release",
     "image_alt": "The change on the workbench — build, then test",
     "blurb": ("Send a good change through the pipeline: build, then "
               "test. It should stop at the approval gate and wait for "
               "a human."),
     "button": "Run the good change"},
    {"id": "approve",
     "title": "Approve it at the gate",
     "image": "release_gate",
     "image_alt": "The human at the gate — delivery stops until someone says yes",
     "blurb": ("A human says yes. Only then does the change go live — "
               "that is what makes this a delivery, not a deployment."),
     "button": "Approve the change"},
    {"id": "verify",
     "title": "Check it is really live",
     "image": "verify_live",
     "image_alt": "The shopkeeper at the live shopfront, holding the approved change slip, checking the new menu on the board",
     "blurb": ("Confirm the live version matches the change that was "
               "approved. Trust the check, not the feeling that it "
               "worked."),
     "button": "Verify the live version"},
    {"id": "bad-change",
     "title": "Run a bad change",
     "image": "release_fail",
     "image_alt": "The failing test on the monitor — the change stopped",
     "blurb": ("Send a change with a failing test through the pipeline "
               "and watch where it stops. Nothing should go live."),
     "button": "Run the bad change"},
    {"id": "rollback",
     "title": "Roll a change back",
     "image": "rollback",
     "image_alt": "The shopkeeper taking the new menu down — the old menu back on the board",
     "blurb": ("Put a change live, then take it back: the old version "
               "goes live again, and the rollback is written in the "
               "log."),
     "button": "Deploy, then roll back"},
]

FAULTS = {
    "ship-past-fail": {
        "label": "Shipped past a failing test",
        "blurb": ("A change went live even though its test failed. The "
                  "test said the change was not ready — and it went out "
                  "anyway."),
    },
    "gate-skipped": {
        "label": "Delivery with no approval",
        "blurb": ("A change went live and nobody said yes. The approval "
                  "gate was skipped, so no human ever checked it."),
    },
    "no-rollback": {
        "label": "Bad deploy, no way back",
        "blurb": ("A bad change is live and the way back is not "
                  "recorded — the log no longer says what was live "
                  "before it."),
    },
}

TUTOR_QUESTIONS = {
    "ship-past-fail": [
        {
            "q": ("The pipeline log shows a change went live even though "
                  "its test failed. What did the test say?"),
            "options": [
                "The test failed — the change was not ready",
                "The test passed",
                "There was no test at all",
                "The test does not matter once a change is built",
            ],
            "correct": 0,
            "why_right": ("The log shows the test step failed for that "
                          "change, and the deploy step passed anyway. A "
                          "test is the check that says whether a change "
                          "works — a failed test means the change is not "
                          "ready, and the pipeline is supposed to stop "
                          "there."),
            "why_not": {
                1: ("The log says the opposite: the test step is marked "
                    "failed, not passed. If the test had passed, the "
                    "deploy would have been fine — the problem is that "
                    "it did not pass, and the change went out anyway."),
                2: ("There was a test — the log has a test step for the "
                    "run, and it failed. A missing test would leave no "
                    "test step at all; here the step is right there, "
                    "marked failed."),
                3: ("The test is the whole point of the step before "
                    "deploy: it is the check that says whether the "
                    "change works. A built change that fails its test "
                    "is a broken change that happens to run — building "
                    "it does not make it safe to ship."),
            },
        },
        {
            "q": ("A change went live with a failing test. What should "
                  "the pipeline have done instead?"),
            "options": [
                "Stopped at the test and shipped nothing",
                "Shipped it anyway and fixed it later",
                "Skipped the test and gone straight to the gate",
                "Shipped it only to some customers",
            ],
            "correct": 0,
            "why_right": ("The pipeline runs its steps in order and "
                          "stops at the first failing step. A failing "
                          "test is a stop sign: the change does not go "
                          "out, and nobody has to make a judgement call "
                          "about a broken change."),
            "why_not": {
                1: ("That is what happened, and it is the fault: the "
                    "broken change reached every customer at once. "
                    "Fixing it later does not undo the orders that "
                    "broke in the meantime — the pipeline exists so a "
                    "broken change never reaches customers at all."),
                2: ("Skipping the test is the same mistake in a "
                    "different order: the test is the check that says "
                    "whether the change works. A pipeline that skips "
                    "its checks is not a pipeline, it is just shipping "
                    "and hoping."),
                3: ("Shipping to some customers still ships a broken "
                    "change — it just breaks fewer orders. The rule is "
                    "not 'break a few orders instead of all of them', "
                    "it is 'a failing test means nothing goes live'."),
            },
        },
    ],
    "gate-skipped": [
        {
            "q": ("A change went live and nobody approved it. Who said "
                  "yes?"),
            "options": [
                "Nobody — the approval step was skipped",
                "The tests said yes, and that is enough",
                "The pipeline approved itself",
                "The customer who asked for the change",
            ],
            "correct": 0,
            "why_right": ("The log shows a delivery that deployed with "
                          "no approval step — the gate step is missing. "
                          "A delivery stops at a human who says yes; "
                          "here no human ever did, so the change went "
                          "out unchecked."),
            "why_not": {
                1: ("Passing tests are the gate for a deployment, not "
                    "for a delivery. This run was a delivery, and a "
                    "delivery waits for a human to say yes even when "
                    "the tests pass — the tests check the change, the "
                    "human checks whether it should go out at all."),
                2: ("The pipeline cannot approve itself: the gate is a "
                    "human step by definition. A run that deploys "
                    "without a human is a deployment, and this run was "
                    "labelled a delivery — the gate was skipped, not "
                    "taken by the pipeline."),
                3: ("Asking for a change is not approving it for "
                    "release. The customer never sees the pipeline log "
                    "or the test results — the approval has to come "
                    "from the person who checked the change, not the "
                    "person who asked for it."),
            },
        },
        {
            "q": ("What is the difference between a delivery and a "
                  "deployment?"),
            "options": [
                "A delivery waits for a human to say yes; a deployment goes out on its own after the tests pass",
                "A delivery has no tests; a deployment has tests",
                "A delivery goes live faster than a deployment",
                "There is no difference — the words mean the same thing",
            ],
            "correct": 0,
            "why_right": ("That is the whole distinction, and it is the "
                          "one this lab is built on: delivery stops at "
                          "the approval gate and waits for a human, "
                          "deployment proceeds automatically once the "
                          "tests pass. Knowing which one you are doing "
                          "decides whether anyone needs to say yes."),
            "why_not": {
                1: ("Both have tests — the test step runs in either "
                    "kind of run, and a failing test blocks both. The "
                    "difference is not whether the change is tested, "
                    "it is whether a human has to say yes after the "
                    "tests pass."),
                2: ("Speed is not the difference, and a delivery is "
                    "usually slower, not faster — it waits for a "
                    "human. What matters is who decides: a person for "
                    "a delivery, the passing tests for a deployment."),
                3: ("They are different on purpose: delivery means a "
                    "change is ready and waiting on a human, deployment "
                    "means a change is going out on its own. Mixing "
                    "them up is how a change goes live with nobody "
                    "having said yes."),
            },
        },
    ],
    "no-rollback": [
        {
            "q": ("A bad change is live and there is no way back "
                  "recorded. What was the old version?"),
            "options": [
                "The version that was live before the bad change — the pipeline log records it",
                "The newest version — the bad change itself",
                "Nobody knows, and nobody can find out",
                "Whatever version the tests last passed",
            ],
            "correct": 0,
            "why_right": ("Every deploy in the log records the version "
                          "that was live before it, so the old version "
                          "is still there to find — in the run's own "
                          "record, not in the quick history list that "
                          "was lost. The rollback puts that version "
                          "back live."),
            "why_not": {
                1: ("The newest version is the bad change — the one "
                    "that is live now and breaking things. Rolling "
                    "back to it would change nothing; the old version "
                    "is the one that worked before the bad change "
                    "went out."),
                2: ("The pipeline log records every run and every step, "
                    "including the version that was live before each "
                    "deploy. The quick history list is gone, but the "
                    "log is the record — the old version can be found "
                    "there."),
                3: ("The tests passing is about the new change, not "
                    "about what was live before. The old version is a "
                    "fact about the past — which version was live "
                    "before this deploy — and only the log knows that."),
            },
        },
        {
            "q": ("Why does a rollback have to be recorded in the log?"),
            "options": [
                "So anyone can see what went live, what came back, and when",
                "So the rollback happens faster next time",
                "So the bad change is deleted for good",
                "It does not have to be — the live version is all that matters",
            ],
            "correct": 0,
            "why_right": ("The log is the record of what happened: "
                          "which change went live, which version came "
                          "back, and when. Without it, the next person "
                          "cannot tell whether the live version is the "
                          "good one or the bad one that was never taken "
                          "down."),
            "why_not": {
                1: ("Recording a rollback does not make the next one "
                    "faster — it makes it possible to check. Speed is "
                    "not the point; the point is that the record says "
                    "what is live and why."),
                2: ("A rollback does not delete the bad change — it "
                    "takes it down and puts the old version back live. "
                    "The bad change stays in the log, as it should: "
                    "deleting the record would hide what went wrong."),
                3: ("The live version on its own says nothing about how "
                    "it got there. If the log has no rollback, nobody "
                    "can tell whether the live version is the good one "
                    "put back on purpose, or the bad one that was "
                    "never taken down."),
            },
        },
    ],
}

GENERIC_QUESTIONS = [
    {
        "q": ("A change's test fails. What should happen next?"),
        "options": [
            "The pipeline stops — nothing goes live until the test passes",
            "The change goes live and the test is fixed later",
            "The test is skipped and the change goes to the gate",
            "The change is approved by a human instead",
        ],
        "correct": 0,
        "why_right": ("The pipeline runs its steps in order and stops at "
                      "the first failing step. A failing test is a stop "
                      "sign, not a warning: the change does not go out, "
                      "and no human approval can overrule a test that "
                      "says the change does not work."),
        "why_not": {
            1: ("That ships a broken change to every customer at once, "
                "and fixing the test later does not undo the orders "
                "that broke in the meantime. The pipeline exists so a "
                "broken change never reaches customers at all."),
            2: ("Skipping the test is the same mistake in a different "
                "order: the test is the check that says whether the "
                "change works. A pipeline that skips its checks is "
                "just shipping and hoping."),
            3: ("A human approves a change at the gate — but the gate "
                "comes after the test, and a change that fails its "
                "test never reaches the gate. Approval is about "
                "whether a working change should go out, not about "
                "overruling a failing test."),
        },
    },
    {
        "q": ("A change is ready and its tests pass. What is the "
              "difference between a delivery and a deployment?"),
        "options": [
            "A delivery waits for a human to say yes; a deployment goes out on its own after the tests pass",
            "A delivery has no tests; a deployment has tests",
            "A delivery goes live faster than a deployment",
            "There is no difference — the words mean the same thing",
        ],
        "correct": 0,
        "why_right": ("That is the whole distinction: delivery stops at "
                      "the approval gate and waits for a human, "
                      "deployment proceeds automatically once the tests "
                      "pass. Knowing which one you are doing decides "
                      "whether anyone needs to say yes."),
        "why_not": {
            1: ("Both have tests — the test step runs in either kind of "
                "run, and a failing test blocks both. The difference "
                "is not whether the change is tested, it is whether a "
                "human has to say yes after the tests pass."),
            2: ("Speed is not the difference, and a delivery is usually "
                "slower, not faster — it waits for a human. What "
                "matters is who decides: a person for a delivery, the "
                "passing tests for a deployment."),
            3: ("They are different on purpose: delivery means a change "
                "is ready and waiting on a human, deployment means a "
                "change is going out on its own. Mixing them up is how "
                "a change goes live with nobody having said yes."),
        },
    },
]


def _default():
    return {"steps_done": [], "fault": None, "fault_run_id": None,
            "delivery_run_id": None, "deploy_run_id": None,
            "bad_run_id": None}


def load_lab_state(state):
    path = state.root / "labs" / f"lab{NUMBER}.json"
    if not path.exists():
        return _default()
    try:
        data = json.loads(path.read_text())
    except (ValueError, OSError):
        return _default()
    if not isinstance(data, dict):
        return _default()
    merged = _default()
    merged.update(data)
    return merged


def save_lab_state(state, data):
    path = state.root / "labs"
    path.mkdir(parents=True, exist_ok=True)
    (path / f"lab{NUMBER}.json").write_text(json.dumps(data, indent=2))


def _mark_done(data, step_id):
    if step_id not in data["steps_done"]:
        data["steps_done"].append(step_id)


def _runs(pipe):
    return pipe.get("runs", [])


def _bad_deploys_unrolled(pipe):
    """Runs that deployed despite a failed test, or as a delivery with
    no approval, and have no rollback recorded for them."""
    bad = []
    rolled_back = {r["run_id"] for r in pipe.get("rollbacks", [])}
    for run in _runs(pipe):
        steps = {s["step"]: s for s in run.get("steps", [])}
        deployed = steps.get("deploy", {}).get("status") == "passed"
        if not deployed:
            continue
        test_failed = steps.get("test", {}).get("status") == "failed"
        no_approval = (run.get("kind") == "delivery"
                       and not run.get("approved"))
        if (test_failed or no_approval) and run["id"] not in rolled_back:
            bad.append(run)
    return bad


def rubric(state):
    """Six behaviour checks over the pipeline log. (0, 0, []) when the
    lab steps are not all done yet."""
    data = load_lab_state(state)
    if not all(s["id"] in data["steps_done"] for s in STEPS):
        return 0, 0, []
    pipe = pipeline.load_pipeline(state)
    results = []

    def check(name, passed, detail):
        results.append((name, bool(passed), detail))

    bad = _bad_deploys_unrolled(pipe)
    test_bad = [r for r in bad
                if any(s["step"] == "test" and s["status"] == "failed"
                       for s in r.get("steps", []))]
    check("failing-test-blocks-deploy",
          not test_bad,
          "no un-rolled-back deploy after a failed test"
          if not test_bad else
          f"{len(test_bad)} deploy(s) past a failed test with no "
          f"rollback recorded")
    unapproved = [r for r in bad
                  if r.get("kind") == "delivery" and not r.get("approved")]
    check("delivery-requires-approval",
          not unapproved,
          "every live delivery was approved by a human"
          if not unapproved else
          "a delivery went live with no approval and no rollback")
    auto = [r for r in _runs(pipe)
            if r.get("kind") == "deployment"
            and any(s["step"] == "deploy" and s["status"] == "passed"
                    for s in r.get("steps", []))
            and not r.get("approved")]
    check("deployment-automatic-after-tests",
          len(auto) >= 1,
          f"{len(auto)} deployment(s) went live on their own after the "
          f"tests passed")
    bad_flagged = [r for r in _runs(pipe) if r.get("bad")]
    rolled_back = {r["run_id"] for r in pipe.get("rollbacks", [])}
    check("rollback-recorded",
          len(pipe.get("rollbacks", [])) >= 1
          and all(r["id"] in rolled_back for r in bad_flagged),
          f"{len(pipe.get('rollbacks', []))} rollback(s) recorded"
          + ("" if all(r["id"] in rolled_back for r in bad_flagged)
             else "; a bad deploy has no rollback"))
    verified = [r for r in _runs(pipe)
                for s in r.get("steps", [])
                if s["step"] == "verify" and s.get("match") is True]
    check("verify-confirms-live-version",
          len(verified) >= 1,
          f"{len(verified)} verify step(s) confirmed the live version "
          f"matches the deployed change")
    complete = bool(_runs(pipe)) and all(
        isinstance(r.get("steps"), list) and len(r["steps"]) >= 2
        and all(s.get("step") and s.get("status") and s.get("detail")
                for s in r["steps"])
        for r in _runs(pipe))
    check("pipeline-log-complete",
          complete,
          f"{len(_runs(pipe))} run(s) in the log, every run with every "
          f"step recorded" if complete else
          "the pipeline log is missing runs or steps")
    passed = sum(1 for _, ok, _ in results if ok)
    return passed, len(results), results


def status(state):
    data = load_lab_state(state)
    ready = all(s["id"] in data["steps_done"] for s in STEPS)
    return {"ready": ready,
            "steps_done": list(data["steps_done"]),
            "fault": data.get("fault"),
            "rubric": rubric(state) if ready else (0, 0, [])}


def do_step(state, step_id):
    """Run one lab step through the real pipeline. Returns a
    plain-language message."""
    data = load_lab_state(state)
    if step_id == "good-change":
        record = pipeline.run(state, GOOD_CHANGE, tests_pass=True,
                              kind="delivery")
        data["delivery_run_id"] = record["id"]
        _mark_done(data, step_id)
        save_lab_state(state, data)
        return (f"Good change {GOOD_CHANGE}: build passed, tests passed, "
                f"and the run is waiting at the approval gate (run "
                f"{record['id']}). Nothing is live yet — a human has to "
                f"say yes first.")
    if step_id == "approve":
        if not data.get("delivery_run_id"):
            return ("Run a good change through the pipeline first — "
                    "there is nothing waiting at the gate yet.")
        msg = pipeline.approve(state, data["delivery_run_id"])
        if "is live now" in msg:
            _mark_done(data, step_id)
        save_lab_state(state, data)
        return msg
    if step_id == "verify":
        if "approve" not in data["steps_done"]:
            return ("Approve the change at the gate first — there is "
                    "nothing deployed to check yet.")
        result = pipeline.verify_live(state, data["delivery_run_id"])
        if result["match"]:
            _mark_done(data, step_id)
        save_lab_state(state, data)
        return result["message"]
    if step_id == "bad-change":
        record = pipeline.run(state, BAD_CHANGE, tests_pass=False,
                              kind="delivery")
        data["bad_run_id"] = record["id"]
        _mark_done(data, step_id)
        save_lab_state(state, data)
        return (f"Bad change {BAD_CHANGE}: the test failed, so the "
                f"pipeline stopped right there (run {record['id']}). "
                f"Nothing went live — the live version is still "
                f"{pipeline.load_pipeline(state)['live_version']}.")
    if step_id == "rollback":
        record = pipeline.run(state, ROLLBACK_CHANGE, tests_pass=True,
                              kind="deployment")
        data["deploy_run_id"] = record["id"]
        msg = pipeline.rollback(state, record["id"])
        _mark_done(data, step_id)
        save_lab_state(state, data)
        return (f"Change {ROLLBACK_CHANGE} went live on its own after "
                f"its tests passed — that is a deployment. Then: {msg}")
    return f"There is no step '{step_id}' in this lab."


def inject_fault(state, fault_id):
    """Record a bad deploy in the pipeline log and mark the lab fault.
    The rubric drops until the fault is repaired."""
    if fault_id not in FAULTS:
        return f"There is no fault '{fault_id}' in this lab."
    data = load_lab_state(state)
    pipe = pipeline.load_pipeline(state)
    run_id = len(pipe["runs"]) + 1
    if fault_id == "ship-past-fail":
        change = "menu-v4-broken"
        steps = [
            {"step": "build", "status": "passed",
             "detail": f"Built {change}: the change runs."},
            {"step": "test", "status": "failed",
             "detail": f"Test failed for {change}: the change does not "
                       f"work yet."},
            {"step": "gate", "status": "passed",
             "detail": "Gate skipped: nobody checked this change."},
            {"step": "deploy", "status": "passed",
             "detail": f"Deployed {change} despite the failed test."},
        ]
        pipe["runs"].append({"id": run_id, "change": change,
                             "kind": "delivery", "status": "deployed",
                             "steps": steps,
                             "previous_version": pipe["live_version"],
                             "approved": False, "rolled_back": False,
                             "bad": True})
        pipe["live_version"] = change
        pipe["history"].append(change)
        message = (f"Fault injected: {change} went live even though its "
                   f"test failed. The live version is now the broken "
                   f"change — the rubric will show it.")
    elif fault_id == "gate-skipped":
        change = "menu-v4-unapproved"
        steps = [
            {"step": "build", "status": "passed",
             "detail": f"Built {change}: the change runs."},
            {"step": "test", "status": "passed",
             "detail": f"Tests passed for {change}."},
            {"step": "gate", "status": "passed",
             "detail": "Gate skipped: no human ever said yes."},
            {"step": "deploy", "status": "passed",
             "detail": f"Deployed {change} with no approval."},
        ]
        pipe["runs"].append({"id": run_id, "change": change,
                             "kind": "delivery", "status": "deployed",
                             "steps": steps,
                             "previous_version": pipe["live_version"],
                             "approved": False, "rolled_back": False,
                             "bad": True})
        pipe["live_version"] = change
        pipe["history"].append(change)
        message = (f"Fault injected: {change} went live with no "
                   f"approval. Nobody said yes — the rubric will show "
                   f"it.")
    else:  # no-rollback
        change = "menu-v4"
        steps = [
            {"step": "build", "status": "passed",
             "detail": f"Built {change}: the change runs."},
            {"step": "test", "status": "passed",
             "detail": f"Tests passed for {change}."},
            {"step": "gate", "status": "passed",
             "detail": "No human gate: a deployment goes out on its own "
                       "after the tests pass."},
            {"step": "deploy", "status": "passed",
             "detail": f"Deployed {change}: it is live now. Previous "
                       f"live version was {pipe['live_version']}."},
            {"step": "verify", "status": "passed",
             "detail": f"Verified live: the live version is {change}.",
             "match": True},
        ]
        pipe["runs"].append({"id": run_id, "change": change,
                             "kind": "deployment", "status": "deployed",
                             "steps": steps,
                             "previous_version": pipe["live_version"],
                             "approved": False, "rolled_back": False,
                             "bad": True})
        pipe["live_version"] = change
        # The quick way back is gone: the history list no longer says
        # what was live before. The run's own record still does.
        pipe["history"] = [change]
        message = (f"Fault injected: bad change {change} is live and "
                   f"the way back is not recorded — the history list "
                   f"no longer says what was live before it. The "
                   f"rubric will show it.")
    pipeline.save_pipeline(state, pipe)
    data["fault"] = fault_id
    data["fault_run_id"] = run_id
    save_lab_state(state, data)
    return message


def fix(state):
    """Repair the active fault through the pipeline, then re-check.
    Returns a plain-language message."""
    data = load_lab_state(state)
    fault_id = data.get("fault")
    if not fault_id:
        return "There is no fault to fix — the pipeline is healthy."
    run_id = data.get("fault_run_id")
    if fault_id == "ship-past-fail":
        msg = pipeline.rollback(state, run_id) if run_id else ""
        detail = ("Took the broken change down and put the last good "
                  "version back live. A failing test means nothing goes "
                  "live — the pipeline log now shows the rollback, so "
                  "re-run the rubric to prove it.")
    elif fault_id == "gate-skipped":
        rolled = pipeline.rollback(state, run_id) if run_id else ""
        record = pipeline.run(state, GOOD_CHANGE, tests_pass=True,
                              kind="delivery")
        approved = pipeline.approve(state, record["id"])
        data["delivery_run_id"] = record["id"]
        msg = rolled
        detail = ("Took the unapproved change down, then ran a good "
                  "change through the pipeline properly — build, tests, "
                  "human approval, deploy. " + approved)
    else:  # no-rollback
        pipe = pipeline.load_pipeline(state)
        record = next((r for r in pipe["runs"] if r["id"] == run_id), None)
        previous = record.get("previous_version") if record else None
        msg = pipeline.rollback(state, run_id) if run_id else ""
        if previous:
            pipe = pipeline.load_pipeline(state)
            pipe["history"] = [previous, pipe["live_version"]]
            pipeline.save_pipeline(state, pipe)
        detail = ("The old version was still in the pipeline log — the "
                  "run's own record says what was live before the bad "
                  "change. " + msg + " The rollback is recorded now, so "
                  "re-run the rubric to prove it.")
    data["fault"] = None
    data["fault_run_id"] = None
    save_lab_state(state, data)
    return (msg + " " if msg and fault_id != "no-rollback" else "") + detail
