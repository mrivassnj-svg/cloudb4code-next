"""Router service: names turn into addresses, requests travel hop by hop.

A name is what you remember ("orders"); an address is where the service
actually lives ("svc-orders"). Sending a request means: turn the name
into an address, travel there, get an answer — and write down every hop
with its real, measured latency. A name nobody knows fails in the open:
no crash, and nothing is ever sent to the wrong place.

State lives in ``<state dir>/router.json``: the name-to-address table
plus the log of every request sent.
"""

import json
import time

from . import telemetry

ROUTES_PATH = "router.json"

# The two services every venture starts with: the ordering service (the
# one that takes the venture's orders) and the menu service.
ORDERING_SERVICE = "orders"
MENU_SERVICE = "menu"
HOP_NAMES = ["name", "address", "answer"]


def _seed_routes(state):
    """The starting table: the ordering service plus one other service."""
    return {
        ORDERING_SERVICE: "svc-orders",
        MENU_SERVICE: "svc-menu",
    }


def _path(state):
    return state.root / ROUTES_PATH


def _load_doc(state):
    path = _path(state)
    if not path.exists():
        doc = {"routes": _seed_routes(state), "log": []}
        _save_doc(state, doc)
        return doc
    try:
        doc = json.loads(path.read_text())
    except ValueError:
        doc = {"routes": _seed_routes(state), "log": []}
    if not isinstance(doc, dict):
        doc = {"routes": _seed_routes(state), "log": []}
    doc.setdefault("routes", _seed_routes(state))
    doc.setdefault("log", [])
    return doc


def _save_doc(state, doc):
    state.ensure_dirs()
    _path(state).write_text(json.dumps(doc, indent=2))


def load_routes(state):
    """The name-to-address table, seeded on first use."""
    return dict(_load_doc(state)["routes"])


def save_routes(state, routes):
    """Replace the name-to-address table (the log is kept)."""
    doc = _load_doc(state)
    doc["routes"] = dict(routes)
    _save_doc(state, doc)
    return dict(routes)


def seed_routes(state):
    """Reset the table to the starting two services."""
    return save_routes(state, _seed_routes(state))


def resolve(state, name):
    """Turn a name into an address.

    Raises KeyError for a name nobody knows — the caller decides what
    to do with that; nothing is ever sent to a guessed address.
    """
    routes = load_routes(state)
    if name not in routes:
        raise KeyError(
            f"unknown service name: {name!r} — there is no address for "
            "it, so nothing was sent. Check the name and send it again.")
    return routes[name]


def _hop(label, work_ms=2.0):
    """One hop: a few milliseconds of simulated work, timed for real."""
    start = time.perf_counter()
    time.sleep(work_ms / 1000.0)
    latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
    return {"hop": label, "latency_ms": latency_ms}


def _append_log(state, entry):
    doc = _load_doc(state)
    doc["log"].append(entry)
    _save_doc(state, doc)


def send(state, name, payload):
    """Send a request to a service by name.

    Returns a dict: {"name", "address", "hops", "payload", "status",
    "detail"}. A request to an unknown name returns status "failed"
    with no address and no delivery — never a crash, never a silent
    misdelivery. One telemetry record is written per request.
    """
    entry = {"name": name, "address": None, "hops": [],
             "payload": str(payload), "status": "failed", "detail": ""}
    with telemetry.timed(state, "route-send", 0.0,
                         detail=f"request to {name!r}"):
        try:
            address = resolve(state, name)
        except KeyError as e:
            entry["hops"] = [_hop("name")]
            entry["detail"] = str(e)
            _append_log(state, entry)
            return entry
        entry["address"] = address
        entry["hops"] = [_hop(label) for label in HOP_NAMES]
        entry["status"] = "ok"
        entry["detail"] = (f"Request reached {address} and an answer "
                           "came back.")
        _append_log(state, entry)
        return entry


def log(state):
    """Every request sent so far, in order, each with its hops."""
    return list(_load_doc(state)["log"])


def relog(state, index, hops):
    """Rewrite one logged entry's hops (the repair for a missing hop).

    Returns True when the entry existed, False otherwise.
    """
    doc = _load_doc(state)
    if not 0 <= index < len(doc["log"]):
        return False
    doc["log"][index]["hops"] = list(hops)
    _save_doc(state, doc)
    return True
