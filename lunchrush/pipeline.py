"""Release pipeline: build -> test -> gate -> deploy -> verify -> rollback.

A change travels through the steps in order and the pipeline STOPS at
the first failing step: a failing test blocks deploy, so nothing goes
live. There are two kinds of run:

* "delivery" — stops at the human approval gate. Nothing goes live
  until a person approves the run.
* "deployment" — goes out on its own after the tests pass. No human
  gate; the tests are the gate.

Every run and every step is written to the pipeline log
(``pipeline.json`` under the sandbox root), so a later investigation
can read exactly what happened. The live version is a plain string
(e.g. "menu-v1" -> "menu-v2"). Latency here is real measured local
latency where measured; cost is labelled simulated wherever shown.
"""

import json

INITIAL_VERSION = "menu-v1"


def _default():
    return {"live_version": INITIAL_VERSION,
            "history": [INITIAL_VERSION],
            "runs": [],
            "rollbacks": []}


def load_pipeline(state):
    """Read the pipeline state; a missing or broken file is a fresh one."""
    path = state.root / "pipeline.json"
    if not path.exists():
        return _default()
    try:
        data = json.loads(path.read_text())
    except (ValueError, OSError):
        return _default()
    if not isinstance(data, dict) or not isinstance(data.get("runs"), list):
        return _default()
    data.setdefault("live_version", INITIAL_VERSION)
    data.setdefault("history", [data["live_version"]])
    data.setdefault("rollbacks", [])
    return data


def save_pipeline(state, data):
    state.ensure_dirs()
    (state.root / "pipeline.json").write_text(json.dumps(data, indent=2))


def _step(name, status, detail, **extra):
    step = {"step": name, "status": status, "detail": detail}
    step.update(extra)
    return step


def run(state, change, tests_pass: bool, kind: str) -> dict:
    """Run one change through the pipeline, in order, stopping at the
    first failing step. Returns the run record (also saved in the log).

    kind "delivery" stops at the human approval gate and waits;
    kind "deployment" proceeds automatically after the tests pass.
    """
    if kind not in ("delivery", "deployment"):
        raise ValueError("kind must be 'delivery' or 'deployment'")
    data = load_pipeline(state)
    run_id = len(data["runs"]) + 1
    steps = []
    record = {"id": run_id, "change": change, "kind": kind,
              "status": "running", "steps": steps,
              "previous_version": None, "approved": False,
              "rolled_back": False, "bad": False}

    # build — turning the change into something runnable.
    steps.append(_step("build", "passed",
                       f"Built {change}: the change runs."))
    # test — the check that says whether the change works.
    if not tests_pass:
        steps.append(_step("test", "failed",
                           f"Test failed for {change}: the change does "
                           f"not work yet."))
        record["status"] = "blocked-test"
        data["runs"].append(record)
        save_pipeline(state, data)
        return record
    steps.append(_step("test", "passed",
                       f"Tests passed for {change}."))
    # gate — a human says yes (delivery), or the run goes on its own
    # (deployment: the tests are the gate).
    if kind == "delivery":
        steps.append(_step("gate", "waiting",
                           "Waiting for a human to approve this change "
                           "before anything goes live."))
        record["status"] = "waiting-approval"
        data["runs"].append(record)
        save_pipeline(state, data)
        return record
    steps.append(_step("gate", "passed",
                       "No human gate: a deployment goes out on its own "
                       "after the tests pass."))
    _deploy(state, data, record)
    return record


def _deploy(state, data, record):
    """Deploy a run whose tests passed and whose gate is clear. Records
    the previous live version so the change can be taken back."""
    record["previous_version"] = data["live_version"]
    data["live_version"] = record["change"]
    data["history"].append(record["change"])
    record["steps"].append(_step(
        "deploy", "passed",
        f"Deployed {record['change']}: it is live now. "
        f"Previous live version was {record['previous_version']}."))
    record["steps"].append(_step(
        "verify", "passed",
        f"Verified live: the live version is {data['live_version']}, "
        f"which matches the deployed change {record['change']}.",
        match=True))
    record["status"] = "deployed"
    data["runs"].append(record)
    save_pipeline(state, data)


def approve(state, run_id) -> str:
    """Approve a delivery run waiting at the gate, then deploy it and
    verify it live. Returns a plain-language message."""
    data = load_pipeline(state)
    record = next((r for r in data["runs"] if r["id"] == run_id), None)
    if record is None:
        return f"There is no run {run_id} in the pipeline log."
    if record["status"] == "deployed":
        return (f"Run {run_id} ({record['change']}) is already live — "
                f"it does not need approval.")
    if record["status"] == "blocked-test":
        return (f"Run {run_id} ({record['change']}) cannot be approved: "
                f"its test failed, so the pipeline stopped before the "
                f"gate. Fix the change and run it again.")
    if record["status"] != "waiting-approval":
        return (f"Run {run_id} ({record['change']}) is not waiting at "
                f"the gate (it is {record['status']}).")
    record["approved"] = True
    record["steps"].append(_step(
        "gate", "passed",
        "Approved by a human: yes, this change may go live."))
    # Deploy now that the gate is clear. _deploy appends the run again,
    # so remove the in-progress copy first.
    data["runs"] = [r for r in data["runs"] if r["id"] != run_id]
    _deploy(state, data, record)
    return (f"Approved run {run_id} ({record['change']}). It is live "
            f"now, and the live version was checked: "
            f"{data['live_version']}.")


def verify_live(state, run_id) -> dict:
    """Confirm the live version matches the change a run deployed.
    Records the check in the pipeline log and returns the result."""
    data = load_pipeline(state)
    record = next((r for r in data["runs"] if r["id"] == run_id), None)
    if record is None:
        return {"run_id": run_id, "change": None,
                "live_version": data["live_version"], "match": False,
                "message": f"There is no run {run_id} in the pipeline log."}
    live = data["live_version"]
    match = record.get("status") == "deployed" and live == record["change"]
    record["steps"].append(_step(
        "verify", "passed" if match else "failed",
        f"Checked live: the live version is {live}. "
        + (f"It matches the deployed change {record['change']}."
           if match else
           f"It does not match the deployed change {record['change']} — "
           f"something is wrong."),
        match=match))
    save_pipeline(state, data)
    return {"run_id": run_id, "change": record["change"],
            "live_version": live, "match": match,
            "message": (f"Live version is {live} — it matches the "
                        f"deployed change {record['change']}."
                        if match else
                        f"Live version is {live}, but run {run_id} "
                        f"deployed {record['change']}. They do not match.")}


def rollback(state, run_id) -> str:
    """Put the old version back: restore the live version that was live
    before this run deployed, and record the rollback in the log."""
    data = load_pipeline(state)
    record = next((r for r in data["runs"] if r["id"] == run_id), None)
    if record is None:
        return f"There is no run {run_id} in the pipeline log."
    if record.get("status") != "deployed":
        return (f"Run {run_id} ({record['change']}) never went live, so "
                f"there is nothing to take back.")
    if record.get("rolled_back"):
        return (f"Run {run_id} ({record['change']}) was already rolled "
                f"back to {data['live_version']}.")
    previous = record.get("previous_version")
    if previous is None:
        return (f"Run {run_id} ({record['change']}) has no previous "
                f"version recorded — the pipeline log does not say what "
                f"was live before it. That is the fault to fix first.")
    old_live = record["change"]
    data["live_version"] = previous
    data["history"].append(previous)
    record["rolled_back"] = True
    record["status"] = "rolled-back"
    record["steps"].append(_step(
        "rollback", "passed",
        f"Rolled back: took {old_live} down and put {previous} back "
        f"live."))
    data["rollbacks"].append({"run_id": run_id, "from": old_live,
                              "to": previous})
    save_pipeline(state, data)
    return (f"Rolled back run {run_id}: {old_live} is down and "
            f"{previous} is live again. The rollback is recorded in "
            f"the pipeline log.")
