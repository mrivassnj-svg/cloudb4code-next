"""Student CLI for the LunchRush parallel-build track.

Usage (from the cloudb4code_next directory):
    python -m lunchrush venture                  # build YOUR business, then play the story
    python -m lunchrush venture --preset bikeshop --auto
    python -m lunchrush boundary --client "customer phone" --server "ordering app" --cloud "cloud, not used yet"
    python -m lunchrush boundary --show
    python -m lunchrush provision
    python -m lunchrush store-photos
    python -m lunchrush store-orders
    python -m lunchrush get-photo photos/burger.png
    python -m lunchrush query-orders --customer Jordan
    python -m lunchrush rubric
    python -m lunchrush inject-fault orders-in-bucket
    python -m lunchrush tutor
    python -m lunchrush fix orders
    python -m lunchrush rubric
    python -m lunchrush status
    python -m lunchrush telemetry
    python -m lunchrush stages
    python -m lunchrush render-scenes  # Blender: 34 scenes for your business

All state lives in ./lunchrush_state (override with --dir). Stdlib only.
"""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from . import bucket, faults, iam, inventory, orders as orders_mod, render_scenes, rubric, stages, story, telemetry, tutor, venture
from .labs import stage1_boundary
from .state import DEFAULT_DIR, State

SAMPLE_ORDERS = None  # orders now come from the venture profile (see venture.py)


def _profile(state):
    """The student's venture, or LunchRush when none has been built yet."""
    return venture.load_or_default(state)


def _require_provisioned(state):
    if not state.is_provisioned():
        print("Sandbox not provisioned yet. Run: python -m lunchrush provision")
        return False
    return True


def cmd_boundary(args):
    """Record the business boundary (client, server, cloud) or show it.

    The boundary command is the same function the GUI calls:
    record_boundary() to write it, get_boundary() to read it back.
    """
    state = State(args.dir)
    if args.show or not (args.client or args.server or args.cloud):
        boundary = stage1_boundary.get_boundary(state)
        if not boundary:
            print("No boundary recorded yet. Record one with:")
            print('  python -m lunchrush boundary --client "customer phone" '
                  '--server "ordering app" --cloud "cloud, not used yet"')
            return 1
        print("Boundary, read back from state:")
        print(stage1_boundary.format_boundary(boundary))
        return 0
    if not (args.client and args.server and args.cloud):
        print("Record a boundary with --client, --server and --cloud "
              "together, or --show to read it back.")
        return 1
    if not venture.load(state):
        print("Note: no venture built yet — the boundary describes a "
              "business, so run 'venture' first if you have not.")
    try:
        msg = stage1_boundary.record_boundary(
            state, args.client, args.server, args.cloud)
    except ValueError as e:
        print(f"FAILED: {e}")
        return 1
    print(msg)
    return 0


def cmd_provision(args):
    state = State(args.dir)
    profile = _profile(state)
    was = state.is_provisioned()
    state.ensure_dirs()
    # IAM policy follows the team shape: a solo owner has no staff roles.
    iam.save(state, iam.policy_for(profile["team"]))
    # Fresh start: clear any previous bucket objects, orders, and telemetry.
    for key in bucket.list_keys(state):
        bucket.delete(state, key)
    orders_mod.delete_all(state)
    if state.telemetry_path.exists():
        state.telemetry_path.unlink()
    orders_mod.connect(state).close()
    meta = {"provisioned": True, "business": profile["name"],
            "sample_customer": profile["sample_customers"][0],
            "photos": [], "orders_expected": 0, "fault": None}
    state.save_meta(meta)
    print(f"Provisioned {profile['name']} sandbox in", state.root)
    print("  bucket:   ./bucket/  (object storage)")
    print("  database: ./orders.db (order records)")
    print("  IAM:      ./iam.json (policy table)")
    print(f"  team: {profile['team']} — roles in policy: "
          f"{', '.join(iam.load(state))}")
    if was:
        print("  (previous sandbox state was cleared — fresh start)")
    print("Next: store-photos, then store-orders.")


def cmd_store_photos(args):
    state = State(args.dir)
    if not _require_provisioned(state):
        return 1
    from .png import png_bytes
    profile = _profile(state)
    meta = state.load_meta()
    stored = []
    for key, w, h, top, bottom, desc in profile["media_items"]:
        data = png_bytes(w, h, top, bottom)
        info = bucket.put(state, key, data, "image/png")
        stored.append({"key": key, "sha256": info["sha256"]})
        print(f"  stored {key} ({info['size_bytes']} bytes, {desc})")
    meta["photos"] = stored
    state.save_meta(meta)
    print(f"Stored {len(stored)} {profile['media_label']} in the bucket.")
    return 0


def cmd_store_orders(args):
    state = State(args.dir)
    if not _require_provisioned(state):
        return 1
    profile = _profile(state)
    label = profile["order_label"]
    for order in profile["sample_orders"]:
        row_id = orders_mod.insert(state, order)
        print(f"  {label} #{row_id}: {order['customer']} — {order['items']} "
              f"(${order['total']:.2f}) at {order['ts']}")
    meta = state.load_meta()
    meta["orders_expected"] = orders_mod.count(state)
    state.save_meta(meta)
    print(f"Stored {len(profile['sample_orders'])} {label} record(s) in the database.")
    return 0


def cmd_get_photo(args):
    state = State(args.dir)
    if not _require_provisioned(state):
        return 1
    try:
        data = bucket.get(state, args.key)
    except PermissionError as e:
        print(f"FAILED: {e}")
        return 1
    except FileNotFoundError as e:
        print(f"FAILED: {e}")
        return 1
    print(f"Retrieved {args.key}: {len(data)} bytes, "
          f"sha256={hashlib.sha256(data).hexdigest()[:16]}… (whole file, intact)")
    return 0


def cmd_query_orders(args):
    state = State(args.dir)
    if not _require_provisioned(state):
        return 1
    try:
        if args.customer:
            rows = orders_mod.query_by_customer(state, args.customer)
        else:
            rows = orders_mod.query_by_time(state, args.start, args.end)
    except PermissionError as e:
        print(f"FAILED: {e}")
        return 1
    if not rows:
        print("No orders matched.")
        return 0
    for row in rows:
        print(f"  #{row[0]} {row[1]} — {row[2]} (${row[3]:.2f}) "
              f"{row[5]} [{row[6]}] — {row[4]}")
    print(f"{len(rows)} order(s) found.")
    return 0


def cmd_rubric(args):
    state = State(args.dir)
    ok = rubric.report(state)
    return 0 if ok else 1


def cmd_inject_fault(args):
    state = State(args.dir)
    if not _require_provisioned(state):
        return 1
    meta = state.load_meta()
    if meta.get("fault"):
        print(f"A fault is already active: {meta['fault']}. Fix it first.")
        return 1
    fn = faults.FAULTS[args.name]
    return 0 if fn(state) else 1


def cmd_fix(args):
    state = State(args.dir)
    if not _require_provisioned(state):
        return 1
    fn = faults.FIXES[args.what]
    return 0 if fn(state) else 1


def cmd_tutor(args):
    state = State(args.dir)
    if not _require_provisioned(state):
        return 1
    tutor.run_tutor(state)
    return 0


def cmd_status(args):
    state = State(args.dir)
    meta = state.load_meta()
    profile = _profile(state)
    print(f"{meta.get('business', profile['name'])} sandbox: {state.root}")
    print(f"  provisioned: {meta.get('provisioned')}")
    print(f"  {profile['media_label']} in bucket: {len(bucket.list_keys(state))} "
          f"({', '.join(bucket.list_keys(state)) or 'none'})")
    print(f"  {profile['order_label']}s in database: {orders_mod.count(state)}")
    print(f"  active fault: {meta.get('fault') or 'none'}")
    boundary = meta.get("boundary")
    if boundary:
        print(f"  boundary: client={boundary['client']} | "
              f"server={boundary['server']} | cloud={boundary['cloud']} "
              "(named, not created)")
    print(f"  app bucket:read: {iam.allowed(state, 'app', 'bucket:read')}")
    return 0


def cmd_venture(args):
    """Build the student's own business, then play the full story arc."""
    state = State(args.dir)
    if args.show:
        profile = venture.load(state)
        if not profile:
            print("No venture built yet. Run: python -m lunchrush venture")
            return 1
        print(f"Venture: {profile['name']} (owner {profile['owner']})")
        for key in ("business_type", "customers", "channel", "order_shape",
                    "data_profile", "scale_pattern", "priority", "team", "budget"):
            print(f"  {key}: {profile[key]}")
        print(f"  media: {profile['media_label']} "
              f"({', '.join(k for k, *_ in profile['media_items'])})")
        print(f"  orders are: {profile['order_label']}s; "
              f"sample customers: {', '.join(profile['sample_customers'])}")
        inv = profile.get("inventory") or []
        if inv:
            print("  inventory: " + ", ".join(
                f"{it['name']} ({it['kind']})" for it in inv))
        print(f"  story flags: {profile.get('story_flags') or 'none yet'}")
        return 0

    story_answers = None
    if args.preset:
        if args.preset not in venture.PRESETS:
            print(f"Unknown preset '{args.preset}'. Presets: "
                  f"{', '.join(venture.PRESETS)}")
            return 1
        profile = venture.preset_profile(args.preset)
        venture.save(state, profile)
        print(f"Loaded preset business: {profile['name']} "
              f"(owner {profile['owner']})")
    elif args.answers:
        data = json.loads(Path(args.answers).read_text())
        if isinstance(data, dict):
            story_answers = data.get("story")
            answers = data.get("venture")
        else:
            answers = data
        if answers is None:
            print("Answers file needs a 'venture' list of 11 answers.")
            return 1
        profile = venture.run_onboarding(state, answers=answers)
    else:
        profile = venture.run_onboarding(state)

    print("\n=== The story begins ===")
    print("Your choices shape what happens next. There are no wrong answers —")
    print("only consequences you will have to live with in the business.")
    interactive_story = not args.auto and story_answers is None
    story.run_story(profile, answers=story_answers, auto=args.auto,
                    business_slug=inventory.business_slug(profile))
    venture.save(state, profile)

    print("\n=== From story to build: Stage 2 first ===")
    print("The story now runs the whole arc, opening through capstone —")
    print("but Stage 2 is still the first thing you build for real:")
    print("  python -m lunchrush provision")
    print("  python -m lunchrush store-photos")
    print("  python -m lunchrush store-orders")
    print("  python -m lunchrush rubric")
    if interactive_story:
        try:
            go = input("Start Stage 2 now? [y/N] ").strip().lower()
        except EOFError:
            go = "n"
        if go in ("y", "yes"):
            sub = argparse.Namespace(dir=args.dir)
            cmd_provision(sub)
            cmd_store_photos(sub)
            cmd_store_orders(sub)
            return cmd_rubric(sub)
    return 0


def cmd_story(args):
    """Replay the full story arc for the saved venture."""
    state = State(args.dir)
    profile = venture.load_or_default(state)
    print(f"Story of {profile['name']} — choices shape what happens next.")
    story.run_story(profile, auto=args.auto,
                    business_slug=inventory.business_slug(profile))
    venture.save(state, profile)
    return 0


def cmd_render_scenes(args):
    """Render all 34 story scenes in Blender for the current business."""
    state = State(args.dir)
    profile = venture.load_or_default(state)
    print(f"Rendering 34 scenes for {profile['name']} — "
          "Blender, one invocation, 8-bit pixel art.")
    try:
        blender = render_scenes.find_blender()
    except RuntimeError as e:
        print(f"FAILED: {e}")
        return 1
    print(f"  Blender: {blender}")

    def _line(line):
        if line.startswith("rendered ") or line.startswith("done:"):
            print("  " + line, flush=True)

    try:
        result = render_scenes.render_current_business(
            state, on_line=_line, blender=blender)
    except RuntimeError as e:
        print(f"FAILED: {e}")
        return 1
    print(f"Done: {result['scenes']} scenes in {result['seconds']:.0f}s")
    print(f"  scenes:        {result['out_dir']}")
    print(f"  contact sheet + profile.json: {result['previews_dir']}")
    return 0


def cmd_web(args):
    """Run the browser GUI — the same engine as the CLI, in a browser."""
    from . import web
    return web.serve(port=args.port, state_dir=args.dir, host=args.host)


def cmd_telemetry(args):
    telemetry.summary(State(args.dir))
    return 0


def cmd_stages(args):
    if args.number:
        stage = stages.describe(args.number)
        if not stage:
            print(f"No stage {args.number}. Stages are 1–8.")
            return 1
        _print_stage(stage)
        return 0
    print("Parallel-build track — course week = build stage:")
    for stage in stages.STAGES:
        print(f"  Stage {stage['number']} [{stage['status']}]: {stage['title']}")
    print("Run 'stages --number N' for one stage in full.")
    return 0


def _print_stage(stage):
    print(f"Stage {stage['number']}: {stage['title']}  [{stage['status']}]")
    print(f"  Business problem: {stage['business_problem']}")
    print(f"  Paper artifact:   {stage['paper_artifact']}")
    print(f"  Build step:       {stage['build_step']}")
    print(f"  Sandbox service:  {stage['sandbox_service']}")
    print(f"  Rubric idea:      {stage['rubric_idea']}")


def build_parser():
    p = argparse.ArgumentParser(
        prog="lunchrush",
        description="LunchRush parallel-build track — local cloud sandbox (stdlib only).")
    p.add_argument("--dir", default=str(DEFAULT_DIR),
                   help="sandbox state directory (default: ./lunchrush_state)")
    sub = p.add_subparsers(dest="command", required=True)

    vp = sub.add_parser("venture", help="Build YOUR business, then play the full story.")
    vp.add_argument("--preset", help="load a preset business: lunchrush, bakery, bikeshop")
    vp.add_argument("--answers", help="JSON file with {'venture': [...11...], 'story': [...]}")
    vp.add_argument("--auto", action="store_true",
                    help="story takes the first choice at each scene (scripted runs)")
    vp.add_argument("--show", action="store_true", help="show the saved venture profile")
    sp2 = sub.add_parser("story", help="Replay the full story arc.")
    sp2.add_argument("--auto", action="store_true", help="take the first choice each time")
    sub.add_parser("provision", help="Create the bucket, database, and IAM policy.")
    bp = sub.add_parser("boundary",
                        help="Record or show the business boundary (client, server, cloud).")
    bp.add_argument("--client", help="who asks, e.g. 'customer phone'")
    bp.add_argument("--server", help="what answers, e.g. 'ordering app'")
    bp.add_argument("--cloud", help="where the cloud would sit, named not created")
    bp.add_argument("--show", action="store_true",
                    help="read the recorded boundary back")
    sub.add_parser("store-photos", help="Generate sample media files into the bucket.")
    sub.add_parser("store-orders", help="Store sample order records in the database.")
    gp = sub.add_parser("get-photo", help="Retrieve one photo whole from the bucket.")
    gp.add_argument("key", help="object key, e.g. photos/burger.png")
    qp = sub.add_parser("query-orders", help="Query order records.")
    qp.add_argument("--customer", help="filter by customer name")
    qp.add_argument("--start", default="2026-12-08T11:00:00", help="window start (ISO)")
    qp.add_argument("--end", default="2026-12-08T13:00:00", help="window end (ISO)")
    sub.add_parser("rubric", help="Run the Stage 2 behavior rubric.")
    ip = sub.add_parser("inject-fault", help="Break the system on purpose.")
    ip.add_argument("name", choices=list(faults.FAULTS), help="fault to inject")
    fp = sub.add_parser("fix", help="Repair the system (after diagnosing with the tutor).")
    fp.add_argument("what", choices=list(faults.FIXES), help="what to repair")
    sub.add_parser("tutor", help="Diagnostic questions — no answers given.")
    sub.add_parser("status", help="Show sandbox state.")
    sub.add_parser("telemetry", help="Show latency and simulated-cost totals.")
    sp = sub.add_parser("stages", help="List the 8 build stages.")
    sp.add_argument("--number", type=int, help="show one stage in full")
    wp = sub.add_parser("web", help="Run the browser GUI (same engine as the CLI).")
    wp.add_argument("--port", type=int, default=8000,
                    help="first port to try (default 8000; next free port is used if busy)")
    wp.add_argument("--host", default="127.0.0.1",
                    help="interface to bind (default 127.0.0.1; use 0.0.0.0 inside a container)")
    sub.add_parser("render-scenes",
                   help="Render all 34 story scenes in Blender for the current business.")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    handlers = {
        "venture": cmd_venture,
        "boundary": cmd_boundary,
        "story": cmd_story,
        "provision": cmd_provision,
        "store-photos": cmd_store_photos,
        "store-orders": cmd_store_orders,
        "get-photo": cmd_get_photo,
        "query-orders": cmd_query_orders,
        "rubric": cmd_rubric,
        "inject-fault": cmd_inject_fault,
        "fix": cmd_fix,
        "tutor": cmd_tutor,
        "status": cmd_status,
        "telemetry": cmd_telemetry,
        "stages": cmd_stages,
        "web": cmd_web,
        "render-scenes": cmd_render_scenes,
    }
    try:
        return handlers[args.command](args) or 0
    except PermissionError as e:
        print(f"FAILED: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
