"""IAM policy table (Stage 6 preview; used by the bucket and database now).

A policy is a JSON file: role -> permission -> true/false. The sandbox
checks it on every read and write, so a revoked permission fails the
same way a misconfigured cloud IAM policy fails — the data is there,
the door is locked.
"""

import json

DEFAULT_POLICY = {
    "owner": {  # Jordan — can do everything
        "bucket:read": True, "bucket:write": True,
        "db:read": True, "db:write": True,
    },
    "app": {  # the LunchRush application itself
        "bucket:read": True, "bucket:write": True,
        "db:read": True, "db:write": True,
    },
    "content": {  # Sam — menu content only
        "bucket:read": True, "bucket:write": True,
        "db:read": False, "db:write": False,
    },
    "driver": {  # Riley — deliveries only
        "bucket:read": False, "bucket:write": False,
        "db:read": True, "db:write": False,
    },
}


def load(state):
    if not state.iam_path.exists():
        save(state, DEFAULT_POLICY)
        return json.loads(json.dumps(DEFAULT_POLICY))
    try:
        return json.loads(state.iam_path.read_text())
    except (ValueError, OSError):
        # Corrupt policy file: fall back to the default policy instead
        # of crashing — same pattern as the per-lab state loaders.
        return json.loads(json.dumps(DEFAULT_POLICY))


def policy_for(team):
    """The starting policy for a venture's team shape.

    A solo owner has no staff roles at all — the policy is just owner +
    app. That is the point of the solo IAM scene: the risk is not a
    staff member changing a price, it is anyone at all reaching the
    customer data. Teams keep the full four-role table.
    """
    if team == "solo":
        return {
            "owner": dict(DEFAULT_POLICY["owner"]),
            "app": dict(DEFAULT_POLICY["app"]),
        }
    return json.loads(json.dumps(DEFAULT_POLICY))


def save(state, policy):
    state.ensure_dirs()
    state.iam_path.write_text(json.dumps(policy, indent=2))


def allowed(state, role, permission):
    return load(state).get(role, {}).get(permission, False)


def set_permission(state, role, permission, value):
    policy = load(state)
    policy.setdefault(role, {})[permission] = bool(value)
    save(state, policy)
    return policy
