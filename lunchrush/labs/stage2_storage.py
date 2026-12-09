"""Storage lab — the lab for the Storage concept.

Moved out of lunchrush/web.py (round 2 restructure): this module carries
the lab's own data (ease-in, steps, faults, tutor questions) and its own
state/rubric logic, on top of the same sandbox pieces the terminal uses
(bucket, orders database, IAM, faults, rubric). web.py only renders it.

Contract (shared by every lunchrush/labs/ module):
    SLUG, TITLE, NUMBER, EASE_IN (str),
    STEPS (list of {"id", "title", "blurb", "button", ...}),
    FAULTS (dict fault_id -> {"label", "blurb"}),
    TUTOR_QUESTIONS (dict fault_id -> list of MCQ dicts in tutor.py shape),
    GENERIC_QUESTIONS (list of MCQ dicts),
    status(state) -> {"ready", "steps_done", "fault",
                     "rubric": (passed, total, results), "detail": str},
    rubric(state) -> (passed, total, results),
    do_step(state, step_id) -> str,
    inject_fault(state, fault_id) -> str,
    fix(state, what=None) -> str.

No "Stage N" wording in this module: the lab is named by concept only.
"""

import contextlib
import io
from argparse import Namespace

from .. import bucket, cli, faults, iam, orders as orders_mod
from .. import rubric as rubric_mod
from .. import tutor, venture

SLUG = "storage"
TITLE = "Storage"
NUMBER = 2
SUBTITLE = "Where should our information go?"

EASE_IN = (
    "Your business now has two kinds of information, and they "
    "need different homes. Photos are whole files — each one stays "
    "in one piece — so they live in a labelled box called a "
    "bucket. Orders are records you need to search and sort, so "
    "they live in a searchable list called a database. In this "
    "lab you will set up both homes, put your photos and orders "
    "in the right one, run the rubric — the checklist that proves "
    "it all works — then break it on purpose with a fault, "
    "something deliberately put in the wrong place, and fix it "
    "again."
)

# What runs here: local implementation. The bucket is a folder, the
# database is a local SQLite file, permissions are a local JSON file.
LABEL = ("Local implementation — the bucket is a folder on this computer, "
         "the database is a local SQLite file, and permissions come from "
         "a local JSON file. None of them is a cloud service; only the "
         "costs are simulated.")

# Per-step labels: none — no step in this lab needs one.
STEP_LABELS = {}

STEPS = [
    {
        "id": "provision",
        "title": "Set up the two homes",
        "image": "storage_decision",
        "image_alt": "Two piles on a counter: photos and order slips",
        "blurb": ("Provision sets up the bucket, the database, and who is "
                  "allowed to do what. Good looks like: the page says "
                  "\"provisioned\" and no errors appear."),
        "button": "Provision (bucket + database + IAM)",
        "actions": [
            {"action": "provision",
             "label": "Provision (bucket + database + IAM)"},
        ],
    },
    {
        "id": "store",
        "title": "Put things in the right home",
        "image": "storage_explain",
        "image_alt": "A shelf of photos and a card catalog drawer",
        "blurb": ("Store photos puts your photos in the bucket, whole. Store "
                  "orders puts your orders in the database, where you can look "
                  "them up. Good looks like: the counts at the top show every "
                  "photo and every order stored."),
        "button": "Store photos",
        "actions": [
            {"action": "store-photos", "label": "Store photos"},
            {"action": "store-orders", "label": "Store orders"},
        ],
    },
    {
        "id": "check",
        "title": "Check it works",
        "image": "storage_right",
        "image_alt": "A tidy shelf of photos beside a neat card catalog",
        "blurb": ("Run the rubric — the checklist — and every check should "
                  "pass. Good looks like: 6/6 checks passed."),
        "button": "Run the rubric",
        "actions": [
            {"action": "rubric", "label": "Run the rubric"},
        ],
    },
    {
        "id": "break-fix",
        "title": "Break it on purpose, then fix it",
        "image": "handoff",
        "image_alt": "A workbench with a storage bucket and a ledger",
        "blurb": ("Inject a fault puts something in the wrong place on "
                  "purpose — the rubric should drop. Then fix it and run the "
                  "rubric again. Good looks like: the rubric drops while the "
                  "fault is in, and comes back to 6/6 after the fix."),
        "button": "Inject fault",
        "actions": [
            {"action": "inject-fault", "label": "Inject fault",
             "select": {"name": "fault",
                        "options": list(faults.FAULTS)}},
            {"action": "fix", "label": "Fix it",
             "select": {"name": "fix",
                        "options": list(faults.FIXES)}},
        ],
    },
]

FAULTS = {
    "orders-in-bucket": {
        "label": "orders-in-bucket",
        "blurb": ("Order records are moved out of the database and into the "
                  "bucket as whole files. The data still exists, but it is "
                  "in the wrong home: time and customer searches find nothing."),
    },
    "revoke-read": {
        "label": "revoke-read",
        "blurb": ("The app role's permission to read the bucket is revoked. "
                  "The photos are still in the bucket, but the app can no "
                  "longer retrieve them."),
    },
}

FIXES = {
    "orders": "Move order records back into the database",
    "permissions": "Restore the app role's bucket:read permission",
}

# The tutor questions live in tutor.py (same shape, same words); this lab
# re-exports them so the page and the bubble read them from the lab.
TUTOR_QUESTIONS = tutor.FAULT_QUESTIONS
GENERIC_QUESTIONS = tutor.GENERIC_QUESTIONS


def _capture(fn):
    """Run a CLI command function, capturing what it prints. Returns text."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn()
    return buf.getvalue()


def rubric(state):
    """(passed, total, results) — (0, 0, []) until provisioned."""
    if not state.is_provisioned():
        return 0, 0, []
    return rubric_mod.run(state)


def status(state):
    """Lab state for the page and the home dashboard.

    {"ready", "steps_done", "fault", "rubric": (passed, total, results),
     "detail": one-line status paragraph}."""
    meta = state.load_meta()
    prov = bool(meta.get("provisioned"))
    passed, total, results = rubric(state)
    steps_done = []
    if prov:
        steps_done.append("provision")
        n_photos = len(bucket.list_keys(state))
        n_orders = orders_mod.count(state)
        if n_photos > 0 and n_orders > 0:
            steps_done.append("store")
        if total > 0 and passed == total:
            steps_done.append("check")
    profile = venture.load_or_default(state)
    detail = (f"{profile['name']} — {profile['media_label']} in the bucket, "
              f"{profile['order_label']}s in the database. "
              f"Sandbox: {'provisioned' if prov else 'not provisioned yet'}")
    if prov:
        detail += (f" · {len(bucket.list_keys(state))} "
                   f"{profile['media_label']} stored · "
                   f"{orders_mod.count(state)} {profile['order_label']}s stored · "
                   f"app bucket:read = {iam.allowed(state, 'app', 'bucket:read')}")
    if meta.get("fault"):
        detail += f" · active fault: {meta['fault']}"
    else:
        detail += " · no fault active"
    return {"ready": prov, "steps_done": steps_done,
            "fault": meta.get("fault"),
            "rubric": (passed, total, results), "detail": detail}


def do_step(state, step_id):
    """Run one lab step; returns what the terminal command printed."""
    ns = Namespace(dir=str(state.root))
    if step_id == "provision":
        return _capture(lambda: cli.cmd_provision(ns))
    if step_id == "store-photos":
        return _capture(lambda: cli.cmd_store_photos(ns))
    if step_id == "store-orders":
        return _capture(lambda: cli.cmd_store_orders(ns))
    if step_id == "rubric":
        return _capture(lambda: cli.cmd_rubric(ns))
    return f"Unknown step: {step_id}"


def inject_fault(state, fault_id):
    """Inject one fault by id; returns what the terminal command printed."""
    if fault_id not in faults.FAULTS:
        return f"Unknown fault: {fault_id}"
    ns = Namespace(dir=str(state.root), name=fault_id)
    return _capture(lambda: cli.cmd_inject_fault(ns))


def fix(state, what=None):
    """Repair the active fault. ``what`` names the fix ("orders" or
    "permissions"); when omitted it is inferred from the active fault."""
    if what is None:
        fault = state.load_meta().get("fault")
        what = {"orders-in-bucket": "orders",
                "revoke-read": "permissions"}.get(fault)
    if what not in faults.FIXES:
        return f"Unknown fix: {what}"
    ns = Namespace(dir=str(state.root), what=what)
    return _capture(lambda: cli.cmd_fix(ns))
