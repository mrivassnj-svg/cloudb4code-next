"""Bounty Board (rebuild round 1).

Local businesses submit anonymous broken-system scenarios; a student
(fixer) picks one up, works inside the agreed scope, and gets paid only
when the fix is verified. The business stays anonymous to the fixer,
and the business pays nothing unless the fix is verified
("free-unless-fixed").

Money rule — defined in EXACTLY ONE place here:
    PLATFORM_FEE = 0.15  (the platform keeps 15%, the fixer gets 85%)

No real money moves in this module and no real email is sent. The
ledger (``lunchrush_state/bounty_ledger.json``) is the payment record
and the notification file (``lunchrush_state/bounty_notifications.json``)
IS the notification — a record that the business would be told
"Your problem was fixed." Real onboarding, escrow, and payouts are a
later step. Stdlib only.
"""

import copy
import html
import json
from datetime import datetime, timezone

from . import rubric

PLATFORM_FEE = 0.15
FIXER_SHARE = 1.0 - PLATFORM_FEE  # 0.85 — derived from PLATFORM_FEE, not a second constant

REGIONS = ("H-Metro", "Outside H-Metro")

# ---------------------------------------------------------------------------
# Seeded bounties — real incident patterns, no company names, no
# identifying details anywhere. Anonymous ids: H-Metro ids start "HOU-",
# outside H-Metro ids start "EXT-".
# ---------------------------------------------------------------------------

SEED_BOUNTIES = [
    {
        "id": "HOU-0142",
        "region": "H-Metro",
        "stage": 2,
        "image": "storage_mistake",
        "title": "Menu photos visible to anyone on the internet",
        "system": "Object storage bucket holding menu photos and order files",
        "symptoms": (
            "The storage bucket is publicly readable: anyone with the link "
            "can list and download its contents. Private order files were "
            "found in the same bucket as the public photos."
        ),
        "fixed": [
            "Bucket is no longer publicly readable",
            "Photos are retrievable whole by the app, with matching hashes",
            "No order records remain in the bucket",
            "Orders are queryable by time and by customer",
            "App role can read the bucket (bucket:read = true)",
        ],
        "scope": (
            "The storage bucket and the orders database for this business "
            "only. In bounds: bucket policy, object placement, database "
            "records. Out of bounds: any other system, any customer data "
            "beyond what is needed to verify the fix, any production "
            "credentials."
        ),
        "fault": "revoke-read",
        "reward": 120,
        "status": "open",
    },
    {
        "id": "EXT-0207",
        "region": "Outside H-Metro",
        "stage": 3,
        "image": "compute_bill",
        "title": "Runaway compute bill after a traffic spike",
        "system": "Ordering application running on rented compute",
        "symptoms": (
            "A busy weekend tripled the compute bill. The app has no "
            "timeout, no spending limit, and no alert — nobody noticed "
            "until the invoice arrived."
        ),
        "fixed": [
            "Function runs with a timeout that is actually enforced",
            "Spending limit / budget alert is set and tested",
            "Latency and simulated cost are reported for a normal order",
            "The compute choice (VM / container / serverless) is defended in writing",
        ],
        "scope": (
            "The ordering application's compute setup only. In bounds: "
            "timeouts, budget alerts, cost reporting. Out of bounds: "
            "customer data, payment systems, any other business's resources."
        ),
        "reward": 250,
        "status": "open",
    },
    {
        "id": "HOU-0318",
        "region": "H-Metro",
        "stage": 6,
        "image": "iam_mistake",
        "title": "Every staff account can change everything",
        "system": "Identity and access setup for a small shop's cloud account",
        "symptoms": (
            "All staff log in with the same over-powered account. Anyone "
            "can delete the bucket, change prices, or read customer data. "
            "There is no record of who did what."
        ),
        "fixed": [
            "Each role has only the permissions its job needs",
            "No staff account can delete the bucket or read customer data it does not need",
            "A separate admin role exists and is used only for admin work",
            "Actions are logged so who-did-what can be checked",
        ],
        "scope": (
            "The cloud account's roles and policies only. In bounds: role "
            "definitions, permission policies, audit logging. Out of "
            "bounds: passwords, customer records, billing, any other account."
        ),
        "reward": 180,
        "status": "open",
    },
    {
        "id": "EXT-0455",
        "region": "Outside H-Metro",
        "stage": 7,
        "image": "release_fail",
        "title": "Deploy pipeline broken — new menu never goes live",
        "system": "Build-and-deploy pipeline for the shop's website",
        "symptoms": (
            "The deploy pipeline fails halfway: the new menu builds but "
            "never reaches the live site, and the failure message gives no "
            "useful reason. The team deploys by hand instead."
        ),
        "fixed": [
            "Pipeline runs end to end and the new menu goes live",
            "A failed step reports a clear, useful reason",
            "A bad deploy can be rolled back to the last good version",
            "Deploy steps are the same every time (no manual shortcuts)",
        ],
        "scope": (
            "The deploy pipeline and the website it deploys only. In "
            "bounds: pipeline steps, build logs, rollback. Out of bounds: "
            "customer data, payment systems, the live database."
        ),
        "reward": 200,
        "status": "open",
    },
    {
        "id": "HOU-0521",
        "region": "H-Metro",
        "stage": 8,
        "image": "slowdown",
        "title": "Slow queries, no alerts — customers wait, nobody knows",
        "system": "Order database and its monitoring",
        "symptoms": (
            "Order lookups take seconds at busy times and sometimes time "
            "out. There is no alert and no dashboard, so the shop only "
            "finds out when customers complain."
        ),
        "fixed": [
            "Slow queries are identified and the worst one is fixed",
            "Order lookups complete within the agreed time at busy load",
            "An alert fires when lookups go slow",
            "A dashboard shows lookup time and error rate",
        ],
        "scope": (
            "The order database and its monitoring only. In bounds: query "
            "performance, alerts, dashboards. Out of bounds: customer "
            "records beyond query testing, billing, any other system."
        ),
        "reward": 150,
        "status": "open",
    },
    {
        "id": "EXT-0630",
        "region": "Outside H-Metro",
        "stage": 4,
        "image": "request_wrong_name",
        "title": "Site down — orders cannot travel, DNS points nowhere",
        "system": "Shop website, its network routing, and DNS records",
        "symptoms": (
            "The site does not load at all. Orders cannot travel from "
            "customer to shop. DNS records point at an old address that no "
            "longer answers."
        ),
        "fixed": [
            "Site loads from the public internet",
            "DNS records point at the live address",
            "An order travels from customer to shop end to end",
            "A health check reports the site as up",
        ],
        "scope": (
            "The website, its routing, and its DNS records only. In "
            "bounds: DNS records, routing, health checks. Out of bounds: "
            "customer data, payment systems, any other domain."
        ),
        "reward": 90,
        "status": "open",
    },
]


# One illustration per stage: the stage's wrong-turn scene — the broken
# system the bounty is about. Seed bounties carry their own "image" key;
# submitted bounties get the default for their stage. All of these are
# story scenes that already exist in assets/scenes/.
STAGE_IMAGE = {
    1: "day_one",
    2: "storage_mistake",
    3: "compute_bill",
    4: "request_wrong_name",
    5: "rush_bottleneck",
    6: "iam_mistake",
    7: "release_fail",
    8: "slowdown",
}


def bounty_image(bounty):
    """The scene image for a bounty: its own "image" key, else the
    default for its stage. Returns a scene id, or None."""
    if bounty.get("image"):
        return bounty["image"]
    try:
        return STAGE_IMAGE.get(int(bounty.get("stage", 0)))
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Money
# ---------------------------------------------------------------------------

def split(reward):
    """Split a reward into (platform_amount, fixer_amount), in dollars.

    The platform keeps PLATFORM_FEE (15%); the fixer gets the rest
    (85%). Rounded to cents; the two parts always add back to the
    reward. The business pays nothing unless the fix is verified.
    """
    reward = round(float(reward), 2)
    platform = round(reward * PLATFORM_FEE, 2)
    fixer = round(reward - platform, 2)
    return platform, fixer


def _money(amount):
    return f"${amount:,.2f}"


def _now():
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Storage — plain local JSON files under the state directory.
# ---------------------------------------------------------------------------

def _bounties_path(state):
    return state.root / "bounties.json"


def _acceptances_path(state):
    return state.root / "bounty_acceptances.json"


def _ledger_path(state):
    return state.root / "bounty_ledger.json"


def _notifications_path(state):
    return state.root / "bounty_notifications.json"


def load_bounties(state):
    """Load bounties; seed the file on first load (when it does not exist)."""
    path = _bounties_path(state)
    if not path.exists():
        items = copy.deepcopy(SEED_BOUNTIES)
        save_bounties(state, items)
        return items
    try:
        return json.loads(path.read_text())
    except (ValueError, OSError):
        # Corrupt bounties file: fall back to the seed bounties instead
        # of crashing — same pattern as the per-lab state loaders.
        return copy.deepcopy(SEED_BOUNTIES)


def save_bounties(state, items):
    state.ensure_dirs()
    _bounties_path(state).write_text(json.dumps(items, indent=2))


def _load_list(path):
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text())
    except (ValueError, OSError):
        # Corrupt record file: treat as empty instead of crashing.
        return []


def _append_record(state, path, record):
    state.ensure_dirs()
    records = _load_list(path)
    records.append(record)
    path.write_text(json.dumps(records, indent=2))
    return record


def get_bounty(state, bounty_id):
    """Return one bounty dict, or None if the id is unknown."""
    for bounty in load_bounties(state):
        if bounty["id"] == bounty_id:
            return bounty
    return None


# ---------------------------------------------------------------------------
# Submission — anonymous, scope required, no-identifying-details required.
# ---------------------------------------------------------------------------

def submit_bounty(state, fields):
    """Submit a new anonymous bounty. Returns the created bounty dict.

    Required fields: title, system, symptoms, fixed (non-empty list of
    checks), scope, reward (> 0), region ("H-Metro" or
    "Outside H-Metro"), stage (1-8), and the confirmation
    ``no_identifying_details`` (True). The submission is REFUSED
    (ValueError) without that confirmation, and without the scope.
    """
    required_text = ("title", "system", "symptoms", "scope")
    for key in required_text:
        value = fields.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"submit_bounty: '{key}' is required and must not be empty")

    fixed = fields.get("fixed")
    if isinstance(fixed, str):
        fixed = [line.strip() for line in fixed.splitlines() if line.strip()]
    if not isinstance(fixed, list) or not fixed or \
            any(not isinstance(c, str) or not c.strip() for c in fixed):
        raise ValueError("submit_bounty: 'fixed' is required — a non-empty list of verifiable checks")

    reward = fields.get("reward")
    try:
        reward = int(reward)
    except (TypeError, ValueError):
        raise ValueError("submit_bounty: 'reward' must be a whole number of dollars above 0")
    if reward <= 0:
        raise ValueError("submit_bounty: 'reward' must be above 0")

    region = fields.get("region")
    if region not in REGIONS:
        raise ValueError(f"submit_bounty: 'region' must be one of {', '.join(REGIONS)}")

    try:
        stage = int(fields.get("stage"))
    except (TypeError, ValueError):
        raise ValueError("submit_bounty: 'stage' must be a number from 1 to 8")
    if stage not in range(1, 9):
        raise ValueError("submit_bounty: 'stage' must be a number from 1 to 8")

    if not fields.get("no_identifying_details"):
        raise ValueError(
            "submit_bounty: refused — the submission must confirm it "
            "contains no identifying details (no company names, people, "
            "addresses, or account identifiers)"
        )

    items = load_bounties(state)
    prefix = "HOU-" if region == "H-Metro" else "EXT-"
    taken = [int(b["id"][4:]) for b in items
             if b["id"].startswith(prefix) and b["id"][4:].isdigit()]
    number = (max(taken) + 1) if taken else 1000
    bounty = {
        "id": f"{prefix}{number:04d}",
        "image": STAGE_IMAGE.get(stage),
        "region": region,
        "stage": stage,
        "title": fields["title"].strip(),
        "system": fields["system"].strip(),
        "symptoms": fields["symptoms"].strip(),
        "fixed": [c.strip() for c in fixed],
        "scope": fields["scope"].strip(),
        "reward": reward,
        "status": "open",
        "no_identifying_details": True,
    }
    # Stage 2 bounties work in the real sandbox; keep the fault mapping
    # only where one exists.
    if stage == 2 and fields.get("fault"):
        bounty["fault"] = fields["fault"]
    items.append(bounty)
    save_bounties(state, items)
    return bounty


# ---------------------------------------------------------------------------
# Scope + legal gate — a fixer MUST accept the scope before attempting.
# ---------------------------------------------------------------------------

def accept_scope(state, bounty_id, scope_text):
    """Record that the fixer accepted the scope for a bounty.

    Returns the acceptance record. The scope text is what the fixer
    agrees to stay inside; working outside it is not authorized.
    """
    if get_bounty(state, bounty_id) is None:
        raise ValueError(f"accept_scope: unknown bounty '{bounty_id}'")
    if not isinstance(scope_text, str) or not scope_text.strip():
        raise ValueError("accept_scope: scope text is required")
    record = {
        "bounty_id": bounty_id,
        "scope": scope_text.strip(),
        "accepted_at": _now(),
    }
    _append_record(state, _acceptances_path(state), record)
    return record


def has_accepted(state, bounty_id):
    """True if a scope acceptance is on file for this bounty."""
    return any(r.get("bounty_id") == bounty_id
               for r in _load_list(_acceptances_path(state)))


def _require_accepted(state, bounty_id):
    if not has_accepted(state, bounty_id):
        raise ValueError(
            f"attempt_bounty: scope not accepted for '{bounty_id}' — "
            "accept the scope first (accept_scope). Working without an "
            "accepted scope is not authorized."
        )


# ---------------------------------------------------------------------------
# Attempt — what the fixer works in.
# ---------------------------------------------------------------------------

def attempt_bounty(state, bounty_id):
    """Return what the fixer works in for this bounty.

    Raises ValueError if the bounty is unknown, already fixed, or its
    scope has not been accepted. Stage 2 bounties map to the real Stage 2
    sandbox; bounties for other stages return a guided checklist — an
    honest label, NOT a live sandbox, because the board's verify step
    only covers the Storage sandbox (those labs are runnable in the Lab
    tab, but the board does not verify them live yet).
    """
    bounty = get_bounty(state, bounty_id)
    if bounty is None:
        raise ValueError(f"attempt_bounty: unknown bounty '{bounty_id}'")
    if bounty.get("status") == "fixed":
        raise ValueError(f"attempt_bounty: bounty '{bounty_id}' is already fixed")
    _require_accepted(state, bounty_id)

    if bounty.get("stage") == 2:
        fault = bounty.get("fault") or "revoke-read"
        return {
            "kind": "sandbox",
            "fault": fault,
            "note": (
                "Live Stage 2 sandbox: provision the bucket and database, "
                f"inject the '{fault}' fault, diagnose it, repair it, and "
                "prove it with the rubric (6/6). The fix is verified by "
                "the real rubric, not by self-report."
            ),
        }
    return {
        "kind": "checklist",
        "checks": list(bounty.get("fixed", [])),
        "note": (
            "Guided fix-verification checklist, NOT a live sandbox: "
            f"the board's verify step only covers the Storage sandbox, so the "
            "fix is checked against this list and self-attested, not "
            "verified live."
        ),
    }


# ---------------------------------------------------------------------------
# Verification — the moment money becomes owed.
# ---------------------------------------------------------------------------

def _record_fix(state, bounty):
    """Mark fixed, write the ledger entry, and record the notification.

    No real email is sent; the notification record IS the notification.
    Returns (ledger_entry, notification).
    """
    platform, fixer = split(bounty["reward"])
    items = load_bounties(state)
    for item in items:
        if item["id"] == bounty["id"]:
            item["status"] = "fixed"
    save_bounties(state, items)
    at = _now()
    ledger_entry = {
        "bounty_id": bounty["id"],
        "reward": bounty["reward"],
        "platform": platform,
        "fixer": fixer,
        "at": at,
    }
    _append_record(state, _ledger_path(state), ledger_entry)
    notification = {
        "bounty_id": bounty["id"],
        "message": "Your problem was fixed.",
        "at": at,
    }
    _append_record(state, _notifications_path(state), notification)
    return ledger_entry, notification


def verify_fix(state, bounty_id, evidence):
    """Verify a fix. Returns (True/False, detail string).

    Stage 2 bounties run the REAL check: rubric.run(state) must be 6/6
    and the matching fault must be cleared. Checklist bounties verify
    the submitted checklist — every fixed-check ticked — and the result
    is labelled honestly as self-attested, not a live verification.

    On a verified fix the bounty becomes "fixed", a ledger entry is
    written (reward split 15% platform / 85% fixer), and a notification
    record is written. No real email is sent; the record IS the
    notification. The business pays nothing unless this returns True.
    """
    bounty = get_bounty(state, bounty_id)
    if bounty is None:
        return False, f"unknown bounty '{bounty_id}'"
    if bounty.get("status") == "fixed":
        return False, f"bounty '{bounty_id}' is already fixed"
    if not has_accepted(state, bounty_id):
        # The scope gate is the authorization to work, and verify is
        # the moment money becomes owed — no accepted scope, no payout.
        return False, (f"scope not accepted for '{bounty_id}' — accept "
                       "the scope first (accept_scope). Working without "
                       "an accepted scope is not authorized.")

    if bounty.get("stage") == 2:
        passed, total, _results = rubric.run(state)
        if total == 0:
            return False, ("sandbox not provisioned — provision it, store "
                           "photos and orders, then fix the fault and retry")
        fault = bounty.get("fault")
        meta = state.load_meta()
        fault_cleared = (fault is None or meta.get("fault") != fault)
        if passed == total and fault_cleared:
            _record_fix(state, bounty)
            return True, (f"verified live: rubric {passed}/{total} and "
                          f"fault '{fault}' cleared — fix accepted")
        detail = f"rubric {passed}/{total}"
        if not fault_cleared:
            detail += f"; fault '{fault}' is still active"
        return False, f"not fixed yet — {detail}"

    # Checklist bounties: evidence is the ticked checks, either a list or
    # a dict with a "checks" list.
    if isinstance(evidence, dict):
        ticked = evidence.get("checks") or []
    else:
        ticked = evidence or []
    ticked = [str(t).strip() for t in ticked]
    missing = [c for c in bounty.get("fixed", []) if c not in ticked]
    if missing:
        return False, (f"checklist incomplete — still unchecked: "
                       f"{'; '.join(missing)}")
    _record_fix(state, bounty)
    return True, ("checklist complete — self-attested, not a live "
                  "verification")


def load_ledger(state):
    """All payment records (reward splits owed on verified fixes)."""
    return _load_list(_ledger_path(state))


def load_notifications(state):
    """All notification records (the record IS the notification)."""
    return _load_list(_notifications_path(state))


# ---------------------------------------------------------------------------
# HTML renderers — plain strings; everything user-derived is escaped.
# ---------------------------------------------------------------------------

def board_html(bounties):
    """The board: one card per bounty with anonymous id, region, stage,
    title, reward, fixer's share (85%), platform cut (15%), status."""
    rows = []
    for b in bounties:
        platform, fixer = split(b["reward"])
        img = bounty_image(b)
        img_html = (f"<img class='scene-img' src='/images/{img}.png' "
                    f"alt=''>" if img else "")
        rows.append(
            "<article>"
            f"{img_html}"
            f"<h3>{html.escape(b['title'])}</h3>"
            f"<p><strong>{html.escape(b['id'])}</strong> "
            f"<span>{html.escape(b['region'])}</span> · "
            f"Stage {int(b['stage'])} · {html.escape(b['status'])}</p>"
            f"<p>Reward: {_money(b['reward'])} — "
            f"fixer gets {_money(fixer)} (85%), "
            f"platform keeps {_money(platform)} (15%)</p>"
            f"<p>{html.escape(b['system'])}</p>"
            f"<p><a href=\"/bounties/{html.escape(b['id'])}\">See the scenario</a></p>"
            "</article>"
        )
    return (
        "<section><h2>Bounty Board</h2>"
        "<p>Anonymous broken-system scenarios from real businesses. "
        "The business pays nothing unless the fix is verified.</p>"
        + "".join(rows) +
        "</section>"
    )


def bounty_detail_html(bounty, state):
    """Full scenario page: system, symptoms, fixed-checks, reward +
    split, status, scope text, and whether the scope is accepted."""
    platform, fixer = split(bounty["reward"])
    accepted = has_accepted(state, bounty["id"])
    checks = "".join(f"<li>{html.escape(c)}</li>"
                     for c in bounty.get("fixed", []))
    img = bounty_image(bounty)
    img_html = (f"<img class='scene-img' src='/images/{img}.png' "
                f"alt=''>" if img else "")
    return (
        "<section>"
        f"<h2>{html.escape(bounty['title'])}</h2>"
        f"{img_html}"
        f"<p><strong>{html.escape(bounty['id'])}</strong> "
        f"<span>{html.escape(bounty['region'])}</span> · "
        f"Stage {int(bounty['stage'])} · {html.escape(bounty['status'])}</p>"
        f"<p>Reward: {_money(bounty['reward'])} — fixer gets "
        f"{_money(fixer)} (85%), platform keeps {_money(platform)} (15%). "
        "The business pays nothing unless the fix is verified.</p>"
        f"<h3>System</h3><p>{html.escape(bounty['system'])}</p>"
        f"<h3>What is broken</h3><p>{html.escape(bounty['symptoms'])}</p>"
        "<h3>Fixed means</h3><ul>" + checks + "</ul>"
        f"<h3>Scope</h3><p>{html.escape(bounty.get('scope', ''))}</p>"
        f"<p>Scope accepted: {'yes' if accepted else 'no — accept the scope before attempting this bounty.'}</p>"
        "</section>"
    )


def submit_form_html():
    """Submission form: title, system, symptoms, fixed-checks, scope,
    reward, region — plus the no-identifying-details confirmation."""
    return (
        "<section><h2>Submit a bounty</h2>"
        "<p>Describe the broken system, not the business. No company "
        "names, people, addresses, or account identifiers — the scenario "
        "stays anonymous.</p>"
        "<form method=\"post\" action=\"/bounties/submit\">"
        "<label>Title<br><input name=\"title\" required></label><br>"
        "<label>System — what system is it?<br>"
        "<input name=\"system\" required></label><br>"
        "<label>Symptoms — what is broken?<br>"
        "<textarea name=\"symptoms\" required></textarea></label><br>"
        "<label>Fixed means — one verifiable check per line<br>"
        "<textarea name=\"fixed\" required></textarea></label><br>"
        "<label>Scope — exactly what the fixer may touch, and what is out of bounds<br>"
        "<textarea name=\"scope\" required></textarea></label><br>"
        "<label>Reward (whole dollars)<br>"
        "<input name=\"reward\" type=\"number\" min=\"1\" step=\"1\" required></label><br>"
        "<label>Region<br><select name=\"region\">"
        "<option>H-Metro</option><option>Outside H-Metro</option>"
        "</select></label><br>"
        "<label>Stage (1–8)<br>"
        "<input name=\"stage\" type=\"number\" min=\"1\" max=\"8\" required></label><br>"
        "<label><input type=\"checkbox\" name=\"no_identifying_details\" value=\"yes\" required> "
        "I confirm this submission contains no identifying details — no "
        "company names, people, addresses, or account identifiers.</label><br>"
        "<button type=\"submit\">Submit bounty</button>"
        "</form></section>"
    )


def scope_html(bounty):
    """The scope document the fixer must accept before attempting:
    exact scope, in-bounds, out-of-bounds, and the authorization +
    safe-harbor + waiver summary in plain language."""
    return (
        "<section>"
        f"<h2>Scope and authorization — {html.escape(bounty['id'])}</h2>"
        f"<p>{html.escape(bounty.get('scope', ''))}</p>"
        "<h3>In bounds</h3>"
        "<p>Only the systems and actions named in the scope above. "
        "Stay inside them.</p>"
        "<h3>Out of bounds</h3>"
        "<p>Everything else: other systems, other businesses' data, "
        "customer records beyond what the fix needs, passwords and "
        "credentials, billing, and anything the scope does not name.</p>"
        "<h3>Authorization and safe harbor, in plain language</h3>"
        "<p>By accepting this scope, the business authorizes you to work "
        "on the named systems, in the named ways, for the named time. "
        "Work inside the scope is authorized; work outside it is not, "
        "and the safe harbor does not cover it. If you find something "
        "unexpected, stop and report it — do not explore further.</p>"
        "<h3>Waiver, in plain language</h3>"
        "<p>Fixes are provided as-is, with no promise they will keep "
        "working or that nothing else will break. You accept the work "
        "at your own risk, and the business and the platform are not "
        "liable for problems beyond the reward for the fix. The full "
        "legal wording is in the Master Services Agreement draft — this "
        "page is a plain-language summary, not the agreement itself.</p>"
        "<form method=\"post\" action=\"/bounties/accept-scope\">"
        f"<input type=\"hidden\" name=\"bounty_id\" value=\"{html.escape(bounty['id'])}\">"
        "<button type=\"submit\">I accept this scope</button>"
        "</form></section>"
    )
