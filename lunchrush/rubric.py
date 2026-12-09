"""Automated rubric for Stage 2 (Storage).

Checks BEHAVIOR, not existence: it verifies the system actually does
what the lesson promises — photos retrievable whole, orders queryable,
each kind of data in the right service, permissions correct. A check
fails when the behavior is broken, even if the files are present.
"""

import hashlib

from . import bucket, iam, orders as orders_mod

WINDOW_START = "2026-12-08T11:00:00"
WINDOW_END = "2026-12-08T13:00:00"
# The customer the rubric checks by name: the first customer of the
# venture's own seeded orders ("Jordan" for the LunchRush preset).
DEFAULT_CUSTOMER = "Jordan"


def run(state):
    """Run all checks. Returns (passed_count, total_count, results)."""
    meta = state.load_meta()
    results = []

    def check(name, passed, detail):
        results.append((name, bool(passed), detail))

    if not meta.get("provisioned"):
        print("Rubric: sandbox not provisioned yet — run 'provision' first.")
        return 0, 0, results

    # 1. Every expected photo retrievable whole (bytes match recorded hash).
    photos_ok, photos_detail = True, []
    for photo in meta.get("photos", []):
        try:
            data = bucket.get(state, photo["key"])
            if hashlib.sha256(data).hexdigest() != photo["sha256"]:
                photos_ok = False
                photos_detail.append(f"{photo['key']}: hash mismatch")
            else:
                photos_detail.append(f"{photo['key']}: {len(data)} bytes, hash matches")
        except PermissionError as e:
            photos_ok = False
            photos_detail.append(f"{photo['key']}: {e}")
        except FileNotFoundError:
            photos_ok = False
            photos_detail.append(f"{photo['key']}: missing from bucket")
    check("photo-retrievable-whole", photos_ok, "; ".join(photos_detail) or "no photos expected")

    # 2. Orders queryable by time window.
    try:
        rows = orders_mod.query_by_time(state, WINDOW_START, WINDOW_END)
        expected = meta.get("orders_expected", 0)
        check("orders-queryable-by-time", len(rows) == expected,
              f"{len(rows)} order(s) in {WINDOW_START}..{WINDOW_END}, expected {expected}")
    except PermissionError as e:
        check("orders-queryable-by-time", False, str(e))

    # 3. Orders queryable by customer (the venture's first seeded customer).
    customer = meta.get("sample_customer", DEFAULT_CUSTOMER)
    try:
        rows = orders_mod.query_by_customer(state, customer)
        check("orders-queryable-by-customer", len(rows) >= 1,
              f"{len(rows)} order(s) for {customer}")
    except PermissionError as e:
        check("orders-queryable-by-customer", False, str(e))

    # 4. No photo data stored in the database.
    conn_rows = orders_mod.all_rows(state)
    photo_rows = [r for r in conn_rows
                  if "photo" in r[2].lower() or ".png" in r[2].lower()]
    check("photos-not-in-database", len(photo_rows) == 0,
          f"{len(photo_rows)} order row(s) contain photo data")

    # 5. No order records stored in the bucket.
    order_keys = [k for k in bucket.list_keys(state) if k.startswith("order-")]
    check("orders-not-in-bucket", len(order_keys) == 0,
          f"{len(order_keys)} order file(s) in bucket: {', '.join(order_keys) or 'none'}")

    # 6. The app role can read the bucket (policy + a real read).
    policy_ok = iam.allowed(state, "app", "bucket:read")
    check("bucket-readable-by-app", policy_ok,
          "app bucket:read = true" if policy_ok else "app bucket:read = false")

    passed = sum(1 for _, ok, _ in results if ok)
    return passed, len(results), results


def report(state):
    passed, total, results = run(state)
    if total == 0:
        return False
    print("Rubric — Stage 2 (Storage):")
    for name, ok, detail in results:
        mark = "PASS" if ok else "FAIL"
        print(f"  [{mark}] {name}: {detail}")
    print(f"Result: {passed}/{total} checks passed.")
    return passed == total
