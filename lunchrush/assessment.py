"""Milestone 4 — Assessment framework.

Provides four assessment types:

1. Pre-test / Post-test   — identical questions before and after a lab,
                            measuring learning gain.
2. Troubleshooting        — inject a fault, let the student diagnose it,
                            score the diagnosis against the rubric.
3. Architecture defence   — written justification for a design decision,
                            scored against a rubric.
4. Retention              — scheduled repetition; a delayed re-test of an
                            earlier assessment, served after a time gap.
5. Transfer               — an unfamiliar business scenario that tests
                            whether the student can apply what they learned.

All types are built on top of ``progress.add_assessment`` / ``score_assessment``.
This module adds the question banks, rubrics, and scheduling logic.

None of this module makes any network calls or requires credentials.
"""

import json
import time
from pathlib import Path

from . import progress

# ---------------------------------------------------------------------------
# Question banks
# ---------------------------------------------------------------------------

# Pre-test / post-test questions per lab.  The same question is asked before
# and after the lab so the instructor can measure gain.
PRE_POST_QUESTIONS = {
    "boundary": [
        {
            "id": "boundary-q1",
            "prompt": (
                "A customer opens your bakery's website and places an order. "
                "In one or two sentences, describe what a 'boundary' is in "
                "this system: what does it separate, and why does naming it matter?"
            ),
            "rubric": [
                "Identifies the customer side (the side that asks)",
                "Identifies the server side (the app that answers)",
                "Explains the boundary as the line between asking and answering",
                "Notes that naming it creates a record later builds can read",
            ],
        },
    ],
    "storage": [
        {
            "id": "storage-q1",
            "prompt": (
                "Your business stores product photos and order records. "
                "Explain why you would not put both into the same storage system. "
                "Name the storage type you would use for each and justify the choice."
            ),
            "rubric": [
                "Identifies object/blob storage for photos (unstructured, large files)",
                "Identifies a database for orders (structured, queryable)",
                "Explains that photos and orders have different access patterns",
                "Demonstrates understanding that the wrong storage for the wrong data "
                "causes performance or cost problems",
            ],
        },
    ],
    "compute": [
        {
            "id": "compute-q1",
            "prompt": (
                "Your app runs three different modes: on a VM that always runs, "
                "on containers that start on demand, and on serverless functions. "
                "Name one scenario where the always-on VM is the WRONG choice, and "
                "explain why."
            ),
            "rubric": [
                "Identifies a scenario with unpredictable or spiky traffic",
                "Explains that an always-on VM wastes money during idle periods",
                "Shows understanding that serverless or containers scale to zero",
            ],
        },
    ],
    "networking": [
        {
            "id": "networking-q1",
            "prompt": (
                "A customer's request travels from their phone to your ordering app. "
                "List at least three hops or layers the request passes through, and "
                "explain what each hop does."
            ),
            "rubric": [
                "Mentions DNS resolution (hostname to IP address)",
                "Mentions TCP connection (or transport layer)",
                "Mentions the application/HTTP layer",
                "Explains what each named hop does",
            ],
        },
    ],
    "scaling": [
        {
            "id": "scaling-q1",
            "prompt": (
                "Your lunch rush arrives: 100 orders in 5 minutes. "
                "Adding more app servers sped up order taking but did not fix a "
                "slow database write. Explain why adding servers does not automatically "
                "fix a bottleneck, and describe what you would do instead."
            ),
            "rubric": [
                "Identifies the database write as the bottleneck, not the app tier",
                "Explains that horizontal scaling helps the layer you scale, not the "
                "layer that is the actual bottleneck",
                "Proposes a database-specific fix (write queue, caching, sharding, or "
                "async write) rather than more app servers",
            ],
        },
    ],
    "iam": [
        {
            "id": "iam-q1",
            "prompt": (
                "Explain least privilege in one paragraph. Give a concrete example "
                "from your own business where granting too much access could cause "
                "a real problem."
            ),
            "rubric": [
                "Defines least privilege correctly (grant only what is needed)",
                "Gives a concrete example from their business context",
                "Explains the harm that over-permissioning would cause",
            ],
        },
    ],
    "cicd": [
        {
            "id": "cicd-q1",
            "prompt": (
                "Your automated pipeline has a step that runs tests before deploying. "
                "A failing test blocked a deployment. Explain why this is the right "
                "outcome, and describe what you would do next."
            ),
            "rubric": [
                "Affirms that blocking on a failing test is correct behaviour",
                "Explains that a failed test means the code is not ready to deploy",
                "Describes a diagnosis step (read the failing test output)",
                "Describes either fixing the code or reverting the change",
            ],
        },
    ],
    "monitoring": [
        {
            "id": "monitoring-q1",
            "prompt": (
                "Your order processing slowed down at 12:05. You have CPU, memory, "
                "database query time, and network latency metrics. "
                "Describe how you would use these metrics to find the cause, and "
                "explain why a measurement does not automatically establish a cause."
            ),
            "rubric": [
                "Describes using the metrics to narrow down the layer that changed",
                "Notes that correlation is not causation",
                "Proposes forming a hypothesis from the evidence",
                "Proposes a verification step (not just accepting the first metric "
                "that looks unusual)",
            ],
        },
    ],
}

# Troubleshooting prompts: inject a fault, give the student the rubric
# output, ask them to identify the cause and the fix.
TROUBLESHOOTING_PROMPTS = {
    "storage": {
        "orders-in-bucket": {
            "id": "storage-trouble-orders-in-bucket",
            "prompt": (
                "The rubric says 'orders-not-in-bucket' FAIL. "
                "The bucket contains a file called 'orders.db'. "
                "(a) Explain what went wrong. "
                "(b) Explain how to fix it. "
                "(c) Explain why this matters for a production system."
            ),
            "rubric": [
                "Identifies that the orders database was stored in the object bucket "
                "instead of the relational database",
                "Proposes moving the orders to the database and removing from bucket",
                "Explains the production risk (queries won't work, data integrity)",
            ],
        },
        "revoke-read": {
            "id": "storage-trouble-revoke-read",
            "prompt": (
                "The rubric says 'bucket-readable-by-app' FAIL. "
                "The app cannot read photos from the bucket. "
                "(a) What permission was revoked? "
                "(b) How would you restore it? "
                "(c) Who should have read access, and who should not?"
            ),
            "rubric": [
                "Identifies the read permission on the bucket as the revoked one",
                "Proposes restoring the app role's read permission",
                "Names who should have read (app role) and who should not "
                "(e.g. public, unrelated roles)",
            ],
        },
    },
    "iam": {
        "everyone-admin": {
            "id": "iam-trouble-everyone-admin",
            "prompt": (
                "Every role in the IAM policy has admin access. "
                "(a) Why is this a security problem? "
                "(b) Which role should have the least access in a typical small business?"
            ),
            "rubric": [
                "Explains that admin access violates least privilege",
                "Notes the blast radius: a compromised low-privilege account "
                "becomes a full breach",
                "Names the app role (or staff role) as requiring the least access",
            ],
        },
    },
    "networking": {
        "wrong-name": {
            "id": "networking-trouble-wrong-name",
            "prompt": (
                "A request to 'ordering-app.local' returns nothing. "
                "The app is actually running at 'orders.local'. "
                "(a) Explain what failed and why. "
                "(b) What is the fix? "
                "(c) What would happen in a real system?"
            ),
            "rubric": [
                "Identifies a DNS resolution failure (name not found)",
                "Proposes correcting the hostname in the request",
                "Explains that in a real system the customer would see an error "
                "or timeout",
            ],
        },
    },
}

# Architecture defence scenarios: students justify a decision in writing.
ARCHITECTURE_SCENARIOS = [
    {
        "id": "arch-storage-50k-images",
        "prompt": (
            "Your business now stores 50,000 product images and 10 million "
            "searchable order records. "
            "Explain why you would NOT put both into the same storage system. "
            "Name the storage type you would use for each and justify the tradeoffs."
        ),
        "rubric": [
            "Correctly identifies object storage for images and a database for orders",
            "Explains the access-pattern difference (images: large, read-heavy, "
            "unstructured; orders: small, queryable, relational)",
            "Names at least one tradeoff for each choice",
            "Demonstrates transfer: applies the concept beyond the lab's specific scenario",
        ],
        "lab": "storage",
    },
    {
        "id": "arch-iam-staff-roles",
        "prompt": (
            "Your business hired a part-time delivery driver. "
            "Describe the IAM policy you would write for them: "
            "what actions should they be allowed, what should they be denied, "
            "and why."
        ),
        "rubric": [
            "Grants only the actions needed for the delivery role (e.g. read orders, "
            "update delivery status)",
            "Explicitly denies admin and billing actions",
            "Applies least privilege reasoning",
            "Considers what happens if the driver's account is compromised",
        ],
        "lab": "iam",
    },
    {
        "id": "arch-scaling-spiky",
        "prompt": (
            "A new business contacts you: a flower shop that gets 90% of its "
            "orders on Valentine's Day and Mother's Day. "
            "Recommend a compute architecture for them and explain why it fits "
            "their traffic pattern better than an always-on server."
        ),
        "rubric": [
            "Recommends serverless or containers (auto-scaling to zero)",
            "Explains the cost benefit: pay only during spikes",
            "Acknowledges the tradeoff (cold starts, state management)",
            "Demonstrates transfer to an unfamiliar business",
        ],
        "lab": "scaling",
    },
]

# Transfer scenarios: unfamiliar business contexts.
TRANSFER_SCENARIOS = [
    {
        "id": "transfer-vet-clinic",
        "business": "a veterinary clinic",
        "prompt": (
            "A veterinary clinic wants to move online. "
            "They have appointment bookings, patient (animal) medical records, "
            "and X-ray images. "
            "Using what you learned in the course, design a simple cloud "
            "architecture for them: "
            "(a) What would you store in a bucket vs a database? "
            "(b) Who should be able to read the X-rays? "
            "(c) What happens during a rush of appointments?"
        ),
        "rubric": [
            "Puts X-rays in object storage and records in a database",
            "Restricts X-ray access to vetstaff roles (not public)",
            "Addresses scaling for appointment spikes",
            "Uses course concepts correctly in a new context",
        ],
        "lab": None,
    },
    {
        "id": "transfer-music-streaming",
        "business": "a music streaming service",
        "prompt": (
            "A small music streaming service wants to deliver songs to listeners. "
            "They have audio files (up to 50 MB each), user listening histories, "
            "and billing records. "
            "(a) Which storage type for each? "
            "(b) How would you design the IAM policy so the billing team can read "
            "billing records but cannot access audio files or listening histories?"
        ),
        "rubric": [
            "Object storage for audio files, database for histories and billing",
            "Separate roles: billing role reads billing table only",
            "Listening histories isolated from billing team",
            "Applies least privilege to a novel scenario",
        ],
        "lab": None,
    },
]


# ---------------------------------------------------------------------------
# Delivery helpers
# ---------------------------------------------------------------------------

def _now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())


def run_pre_test(state, lab_slug):
    """Add pre-test assessments for a lab to the student's progress.

    Returns the list of added assessment entries.
    """
    questions = PRE_POST_QUESTIONS.get(lab_slug, [])
    added = []
    for q in questions:
        entry = progress.add_assessment(
            state,
            assessment_type="pre-test",
            prompt=q["prompt"],
            lab=lab_slug,
        )
        added.append(entry)
    return added


def run_post_test(state, lab_slug):
    """Add post-test assessments for a lab to the student's progress.

    Returns the list of added assessment entries.
    """
    questions = PRE_POST_QUESTIONS.get(lab_slug, [])
    added = []
    for q in questions:
        entry = progress.add_assessment(
            state,
            assessment_type="post-test",
            prompt=q["prompt"],
            lab=lab_slug,
        )
        added.append(entry)
    return added


def run_troubleshoot(state, lab_slug, fault_id):
    """Add a troubleshooting assessment for an injected fault.

    Returns the added assessment entry, or None if no prompt exists.
    """
    prompt_data = (TROUBLESHOOTING_PROMPTS.get(lab_slug) or {}).get(fault_id)
    if not prompt_data:
        return None
    return progress.add_assessment(
        state,
        assessment_type="troubleshoot",
        prompt=prompt_data["prompt"],
        lab=lab_slug,
    )


def run_architecture_defence(state, scenario_id):
    """Add an architecture defence assessment for the given scenario.

    Returns the entry, or None if the scenario is unknown.
    """
    scenario = next(
        (s for s in ARCHITECTURE_SCENARIOS if s["id"] == scenario_id), None)
    if not scenario:
        return None
    return progress.add_assessment(
        state,
        assessment_type="architecture-defence",
        prompt=scenario["prompt"],
        lab=scenario.get("lab"),
    )


def run_transfer(state, scenario_id):
    """Add a transfer exercise assessment for the given scenario.

    Returns the entry, or None if the scenario is unknown.
    """
    scenario = next(
        (s for s in TRANSFER_SCENARIOS if s["id"] == scenario_id), None)
    if not scenario:
        return None
    return progress.add_assessment(
        state,
        assessment_type="transfer",
        prompt=scenario["prompt"],
        lab=scenario.get("lab"),
    )


def schedule_retention(state, min_gap_seconds=86400):
    """Schedule retention tests for completed post-tests.

    A retention test is a copy of a post-test prompt, re-added with
    type ``'retention'`` after at least ``min_gap_seconds`` since the
    original was created.

    Returns the list of newly added retention entries.
    """
    all_assessments = progress.list_assessments(state)
    post_tests = [a for a in all_assessments if a["type"] == "post-test"]
    existing_retention_prompts = {
        a["prompt"] for a in all_assessments if a["type"] == "retention"
    }
    added = []
    now = time.time()
    for pt in post_tests:
        if pt["prompt"] in existing_retention_prompts:
            continue
        created_str = pt.get("created_at", "")
        try:
            created = time.mktime(time.strptime(created_str, "%Y-%m-%dT%H:%M:%S"))
        except (ValueError, TypeError):
            continue
        if now - created >= min_gap_seconds:
            entry = progress.add_assessment(
                state,
                assessment_type="retention",
                prompt=pt["prompt"],
                lab=pt.get("lab"),
            )
            added.append(entry)
    return added


# ---------------------------------------------------------------------------
# Scoring rubrics
# ---------------------------------------------------------------------------

def rubric_for(assessment_type, lab_slug=None, fault_id=None, scenario_id=None):
    """Return the scoring rubric checklist for a given assessment, or [].

    Instructors use this to remember what to look for when scoring a
    free-text response.
    """
    if assessment_type in ("pre-test", "post-test", "retention"):
        questions = PRE_POST_QUESTIONS.get(lab_slug, [])
        return [item for q in questions for item in q.get("rubric", [])]
    if assessment_type == "troubleshoot" and lab_slug and fault_id:
        prompt_data = (TROUBLESHOOTING_PROMPTS.get(lab_slug) or {}).get(fault_id)
        return (prompt_data or {}).get("rubric", [])
    if assessment_type == "architecture-defence" and scenario_id:
        scenario = next(
            (s for s in ARCHITECTURE_SCENARIOS if s["id"] == scenario_id), None)
        return (scenario or {}).get("rubric", [])
    if assessment_type == "transfer" and scenario_id:
        scenario = next(
            (s for s in TRANSFER_SCENARIOS if s["id"] == scenario_id), None)
        return (scenario or {}).get("rubric", [])
    return []


def score_response(response_text, rubric_items):
    """Auto-score a response text against the rubric items.

    This is a simple keyword-based heuristic for demonstration:
    each rubric item is considered "addressed" if any of its key
    words appear in the response.  Returns (score_0_to_100, detail).

    Real scoring should be done by an instructor using the rubric as
    a guide.  This function provides a first-pass estimate only.
    """
    if not rubric_items:
        return None, "No rubric defined."
    lowered = response_text.lower()
    hits = 0
    details = []
    for item in rubric_items:
        # Extract key nouns/verbs from the rubric item (simple split).
        words = [w.strip("().,;:").lower() for w in item.split()
                 if len(w) > 4]
        matched = any(w in lowered for w in words)
        if matched:
            hits += 1
            details.append(f"[ok] {item[:60]}")
        else:
            details.append(f"[ ] {item[:60]}")
    score = round(100 * hits / len(rubric_items))
    return score, "\n".join(details)
