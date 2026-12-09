"""Live telemetry: real measured latency, simulated cost.

Latency is real — wall-clock milliseconds measured on this machine with
``time.perf_counter``. It is *local* latency, not cloud latency: in the
cloud the same operation would add network and service time.

Cost is SIMULATED. The rates below are illustrative (in the spirit of
S3-style pricing: tiny per-operation charges, storage per GB-month) and
are not a real cloud bill. The point is to make students see that every
operation has a price, not to predict an invoice.
"""

import json
import time
from contextlib import contextmanager

# Illustrative simulated rates (USD). Labelled SIMULATED everywhere shown.
RATE_PUT_OBJECT = 0.000005      # per object stored
RATE_GET_OBJECT = 0.0000004     # per object retrieved
RATE_DB_WRITE = 0.000002        # per row written
RATE_DB_QUERY = 0.000001        # per query
RATE_FUNCTION_RUN = 0.0000002   # per 100 ms of compute


@contextmanager
def timed(state, op, cost_usd=0.0, detail=""):
    """Measure a block, append one telemetry record, print one line."""
    start = time.perf_counter()
    try:
        yield
    finally:
        latency_ms = (time.perf_counter() - start) * 1000.0
        record = {
            "op": op,
            "latency_ms": round(latency_ms, 2),
            "cost_usd_simulated": round(cost_usd, 8),
            "detail": detail,
        }
        state.ensure_dirs()
        with open(state.telemetry_path, "a") as f:
            f.write(json.dumps(record) + "\n")
        print(f"  [telemetry] {op}: latency={latency_ms:.2f} ms, "
              f"simulated cost=${cost_usd:.8f}  {detail}")


def summary(state):
    """Print totals from the telemetry log."""
    if not state.telemetry_path.exists():
        print("No telemetry recorded yet.")
        return
    rows = [json.loads(line) for line in state.telemetry_path.read_text().splitlines() if line.strip()]
    total_cost = sum(r["cost_usd_simulated"] for r in rows)
    total_ms = sum(r["latency_ms"] for r in rows)
    print(f"Telemetry: {len(rows)} operations recorded")
    print(f"  total local latency: {total_ms:.2f} ms")
    print(f"  total SIMULATED cost: ${total_cost:.8f} (illustrative rates, not a real bill)")
    print("  slowest operations:")
    for r in sorted(rows, key=lambda r: -r["latency_ms"])[:5]:
        print(f"    {r['op']}: {r['latency_ms']:.2f} ms  {r.get('detail', '')}")
