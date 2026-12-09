"""Fault injection and repair (Stage 2 break-fix labs).

Two faults, both realistic misconfigurations a student can diagnose:

1. ``orders-in-bucket`` — order records were written into the object
   bucket as JSON files instead of the database. The data still exists,
   but it is in the wrong service: time/customer queries return nothing
   and the bucket now holds records it should never hold.
2. ``revoke-read`` — the app role's ``bucket:read`` permission was
   revoked. The photos are still in the bucket, but the app can no
   longer retrieve them.

Repair commands put the system back; the tutor never names them.
"""

import json
import sqlite3

from . import bucket, orders as orders_mod


def inject_orders_in_bucket(state):
    """Move every order row out of the DB into bucket objects."""
    rows = orders_mod.all_rows(state)
    if not rows:
        print("No orders in the database to misplace — store orders first.")
        return False
    for row in rows:
        order = {
            "id": row[0], "customer": row[1], "items": row[2],
            "total": row[3], "address": row[4], "ts": row[5],
            "status": row[6],
        }
        bucket.put(state, f"order-{row[0]}.json",
                   json.dumps(order, indent=2).encode(), "application/json")
    orders_mod.delete_all(state)
    meta = state.load_meta()
    meta["fault"] = "orders-in-bucket"
    state.save_meta(meta)
    print(f"FAULT INJECTED: {len(rows)} order record(s) moved from the database "
          f"into the bucket as order-<id>.json files.")
    return True


def inject_revoke_read(state):
    """Revoke the app role's bucket:read permission."""
    from . import iam
    iam.set_permission(state, "app", "bucket:read", False)
    meta = state.load_meta()
    meta["fault"] = "revoke-read"
    state.save_meta(meta)
    print("FAULT INJECTED: role 'app' can no longer read the bucket "
          "(bucket:read = false). The photos are still there.")
    return True


def fix_orders(state):
    """Move order records back from the bucket into the database."""
    keys = [k for k in bucket.list_keys(state) if k.startswith("order-")]
    if not keys:
        print("No order files in the bucket — nothing to move back.")
        return False
    conn = sqlite3.connect(state.db_path)
    conn.execute(orders_mod.SCHEMA)
    moved = 0
    for key in keys:
        # Read the raw file directly: get() is IAM-gated, and this fault
        # is about placement, not permissions.
        raw = (state.bucket_dir / key).read_bytes()
        order = json.loads(raw)
        conn.execute(
            "INSERT OR REPLACE INTO orders (id, customer, items, total, address, ts, status)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (order["id"], order["customer"], order["items"], order["total"],
             order["address"], order["ts"], order["status"]),
        )
        (state.bucket_dir / key).unlink()
        moved += 1
    conn.commit()
    conn.close()
    # rebuild the bucket index without the removed keys
    index = json.loads((state.bucket_dir / bucket.INDEX_NAME).read_text()) \
        if (state.bucket_dir / bucket.INDEX_NAME).exists() else {}
    for key in keys:
        index.pop(key, None)
    (state.bucket_dir / bucket.INDEX_NAME).write_text(json.dumps(index, indent=2))
    meta = state.load_meta()
    if meta.get("fault") == "orders-in-bucket":
        meta["fault"] = None
    state.save_meta(meta)
    print(f"REPAIRED: {moved} order record(s) moved back into the database.")
    return True


def fix_permissions(state):
    """Restore the app role's bucket:read permission."""
    from . import iam
    iam.set_permission(state, "app", "bucket:read", True)
    meta = state.load_meta()
    if meta.get("fault") == "revoke-read":
        meta["fault"] = None
    state.save_meta(meta)
    print("REPAIRED: role 'app' can read the bucket again (bucket:read = true).")
    return True


FAULTS = {
    "orders-in-bucket": inject_orders_in_bucket,
    "revoke-read": inject_revoke_read,
}

FIXES = {
    "orders": fix_orders,
    "permissions": fix_permissions,
}
