"""Shared compute service: run a job three ways and measure it.

Three ways to run an app, all local, all measured for real:

- ``always-on`` — a machine that stays on all the time. No start-up
  wait, but you pay a flat idle cost on every job (simulated): the
  machine costs money even when nobody orders.
- ``container`` — the app packed with everything it needs. A small
  start-up on the first run, a small idle cost — between the other two.
- ``serverless`` — a function that runs only when asked. Nothing to
  pay when idle, but the first run waits for a cold start (a few extra
  milliseconds, measured).

Latency is REAL: wall-clock milliseconds measured on this machine with
``time.perf_counter`` around simulated work (a short sleep — the work
itself is pretend, the clock is not). A timeout is enforced for real:
if the work would run past the timeout, the job is cut off at the
timeout and reported as ``timeout`` — it is never left running.

Cost is SIMULATED, from the illustrative rates in ``telemetry``: a
tiny charge per 100 ms of compute, plus the flat idle cost above for
the machine that stays on. Labelled simulated everywhere it is shown.

State lives in ``<state dir>/compute.json``:

    {"instances": int,
     "jobs": [{"name", "mode", "latency_ms", "status", "cost_usd_simulated"}],
     "timeouts": int}

The compute lab uses this service; the later compute lab (the one that
scales the pool) depends on exactly this interface, so keep it stable.
"""

import time

from . import telemetry

MODES = ("always-on", "container", "serverless")

# Flat idle cost (simulated) charged on every job for the machine that
# stays on, and a smaller one for the packed app. Serverless pays
# nothing when idle — that is the whole point of it.
IDLE_COST_USD = {
    "always-on": telemetry.RATE_FUNCTION_RUN * 5,
    "container": telemetry.RATE_FUNCTION_RUN * 1,
    "serverless": 0.0,
}

# Extra measured milliseconds on the FIRST run of a mode: the function
# waking up (cold start), the container starting up. Always-on has no
# start-up wait — it is already awake.
STARTUP_MS = {"always-on": 0.0, "container": 2.0, "serverless": 5.0}

# Simulated work is capped at this many real milliseconds per job so a
# lab run stays quick; the timeout still decides the status.
MAX_REAL_WORK_MS = 50


def pool_path(state):
    return state.root / "compute.json"


def load_pool(state):
    """The saved pool, or None if no pool has been provisioned yet."""
    import json

    path = pool_path(state)
    if not path.exists():
        return None
    return json.loads(path.read_text())


def save_pool(state, pool):
    """Save the pool dict."""
    import json

    state.ensure_dirs()
    pool_path(state).write_text(json.dumps(pool, indent=2))


def _default_pool(instances=1):
    return {"instances": instances, "jobs": [], "timeouts": 0}


def provision_pool(state, instances):
    """Create a fresh pool with ``instances`` machines in it.

    Any previous jobs are cleared — a fresh pool starts empty.
    Returns a message for the student.
    """
    if not isinstance(instances, int) or instances < 1:
        raise ValueError("instances must be a whole number, 1 or more.")
    save_pool(state, _default_pool(instances))
    return (f"Provisioned a compute pool with {instances} instance(s). "
            "No jobs have run yet — the pool is empty and waiting.")


def _startup_ms(pool, mode):
    """Extra start-up milliseconds for this run: only the first run of
    a mode pays it, because after that the function (or container) is
    already awake."""
    if any(job.get("mode") == mode for job in pool["jobs"]):
        return 0.0
    return STARTUP_MS[mode]


def run_job(state, name, work_ms, timeout_ms, mode="serverless"):
    """Run one job and measure it for real.

    ``work_ms`` is how long the job would take; ``timeout_ms`` is the
    limit. The real sleep is capped at 50 ms so the lab stays quick,
    but the status is decided by the real numbers: ``timeout`` when the
    work would run past the timeout, ``ok`` otherwise. A timed-out job
    is cut off at the timeout — it is never left running.

    Returns {"name", "mode", "latency_ms", "status",
    "cost_usd_simulated"} and appends the job to the pool. One
    telemetry record is written per job.
    """
    if mode not in MODES:
        raise ValueError(f"Unknown mode {mode!r} — pick one of: "
                         f"{', '.join(MODES)}.")
    if work_ms < 0:
        raise ValueError("work_ms cannot be negative.")
    if timeout_ms <= 0:
        raise ValueError("timeout_ms must be more than zero.")

    pool = load_pool(state) or _default_pool(1)
    timed_out = work_ms > timeout_ms
    # How long the job actually runs: the full work, or the timeout if
    # the timeout cuts it off first. Never sleep past the timeout.
    run_ms = min(work_ms, timeout_ms) if timed_out else work_ms
    startup_ms = _startup_ms(pool, mode)
    sleep_ms = min(run_ms, MAX_REAL_WORK_MS) + startup_ms

    # Simulated cost: the illustrative per-100-ms rate on the time the
    # job (and its start-up) actually used, plus the flat idle cost for
    # the machine that stays on.
    cost = (telemetry.RATE_FUNCTION_RUN * ((run_ms + startup_ms) / 100.0)
            + IDLE_COST_USD[mode])

    start = time.perf_counter()
    with telemetry.timed(state, f"compute:{mode}:{name}",
                         cost_usd=cost,
                         detail=(f"work={work_ms} ms, timeout={timeout_ms} ms, "
                                 f"mode={mode}")):
        time.sleep(sleep_ms / 1000.0)
    latency_ms = round((time.perf_counter() - start) * 1000.0, 2)

    job = {
        "name": name,
        "mode": mode,
        "latency_ms": latency_ms,
        "status": "timeout" if timed_out else "ok",
        "cost_usd_simulated": round(cost, 8),
    }
    pool["jobs"].append(job)
    if timed_out:
        pool["timeouts"] += 1
    save_pool(state, pool)
    return job


def pool_status(state):
    """What the pool looks like right now: instances, jobs run,
    timeouts, and every job recorded."""
    pool = load_pool(state) or _default_pool(1)
    return {
        "instances": pool["instances"],
        "jobs_run": len(pool["jobs"]),
        "timeouts": pool["timeouts"],
        "jobs": list(pool["jobs"]),
    }
