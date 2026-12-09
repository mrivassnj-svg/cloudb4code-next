"""Render the 34 story scenes in Blender, from the business profile.

The scene engine is the Scene Studio template (``lunchrush/scene_studio/``,
from the user): ``business_profile.py`` turns the venture into a
``profile.json`` — the business's real inventory drawn as pixel items,
its brand colours on the shopfront, its owner — and ``scene_renderer.py``
renders all 34 story scenes as 8-bit pixel art in Blender (Workbench flat
shading, palette snap, no text anywhere).

This module is the bridge between the venture and the template:

    venture profile  ->  venture_to_profile()  ->  profile.json
    profile.json     ->  render_scenes()       ->  assets/scenes/<slug>/
                                                    + contact sheet

One Blender invocation renders all 34 scenes plus the contact sheet.
Blender is found via ``BLENDER_PATH``, then ``PATH``, then the workspace
Blender (5.2.2 LTS), then common install paths. Headless runs go through
``xvfb-run`` + ``LIBGL_ALWAYS_SOFTWARE=1`` when xvfb-run exists — the
combination proven in this workspace (Workbench needs no GPU).
"""

import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

from . import inventory, venture
from .scene_studio import business_profile

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RENDERER = Path(__file__).resolve().parent / "scene_studio" / "scene_renderer.py"

SCENE_IDS = None  # filled lazily from story.SCENES


def _scene_ids():
    global SCENE_IDS
    if SCENE_IDS is None:
        from . import story
        SCENE_IDS = [s["id"] for s in story.SCENES]
    return SCENE_IDS


# ------------------------------------------------------------------ Blender

def find_blender():
    """Locate the Blender executable. Raises RuntimeError naming everything tried."""
    tried = []
    env = os.environ.get("BLENDER_PATH")
    if env:
        tried.append(Path(env))
    which = shutil.which("blender")
    if which:
        tried.append(Path(which))
    tried.append(Path.home() / "workspace" / "del_mar_midterm" / "blender"
                 / "blender-5.2.2-linux-x64" / "blender")
    for common in ("/usr/bin/blender", "/usr/local/bin/blender",
                   "/opt/blender/blender", "/snap/bin/blender"):
        tried.append(Path(common))
    for candidate in tried:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    tried_str = "\n  ".join(str(p) for p in tried)
    raise RuntimeError(
        "No Blender found. Tried:\n  " + tried_str +
        "\nSet BLENDER_PATH to your Blender executable and try again.")


def _blender_command(blender, profile_path, out_dir, previews_dir):
    """blender -b -P scene_renderer.py -- --profile ... --out ... --previews ..."""
    cmd = [str(blender), "-b", "-P", str(RENDERER), "--",
           "--profile", str(profile_path),
           "--out", str(out_dir),
           "--previews", str(previews_dir)]
    xvfb = shutil.which("xvfb-run")
    if xvfb:
        cmd = [xvfb, "-a", "-s", "-screen 0 1280x1024x24"] + cmd
    env = dict(os.environ)
    env["LIBGL_ALWAYS_SOFTWARE"] = "1"
    return cmd, env


def _run(cmd, env, on_line):
    """Run the command, streaming output lines to on_line. Returns (rc, lines)."""
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, bufsize=1)
    lines = []

    def _reader():
        for line in proc.stdout:
            line = line.rstrip("\n")
            lines.append(line)
            if on_line:
                on_line(line)

    reader = threading.Thread(target=_reader, daemon=True)
    reader.start()
    try:
        rc = proc.wait(timeout=1800)
    except subprocess.TimeoutExpired:
        proc.kill()
        raise RuntimeError("Blender render timed out after 30 minutes.")
    reader.join(timeout=10)
    return rc, lines


# ------------------------------------------------------------------ profile

def venture_to_profile(venture_profile):
    """The venture profile -> a Scene Studio business profile dict.

    Inventory items come from the venture's own derived inventory (its
    real products), so classify() in business_profile.py picks sensible
    pixel archetypes: a tire becomes a wheel, a helmet becomes a hat,
    anything unrecognised becomes a packaged box in its own colour.
    Brand colours are the template defaults (awning #c8402e etc.) — the
    venture carries no brand colours of its own.
    The hero item — drawn on the shop sign and the counter — is the first
    item that draws as a bike or a wheel, so the sign shows the business,
    not a box; otherwise it is the first inventory item.
    """
    inv = venture_profile.get("inventory") or inventory.derive_inventory(venture_profile)
    items_text = "; ".join(it["name"] for it in inv)
    btype = (venture_profile.get("business_kind")
             or venture_profile.get("business_type", ""))
    prof = business_profile.build_profile(
        name=venture_profile.get("name", "My Shop"),
        btype=btype,
        description="",
        items_text=items_text,
        character=venture_profile.get("character"),
    )
    for i, it in enumerate(prof["inventory"]):
        if it.get("archetype") in ("bike", "wheel"):
            prof["hero"] = i
            break
    return prof


# ------------------------------------------------------------------ render

def render_scenes(profile, out_dir, previews_dir, on_line=None, blender=None):
    """Render all 34 scenes for one business profile.

    Writes profile.json into ``previews_dir`` (so the render is
    reproducible from what is saved there), runs ONE Blender invocation,
    and returns {"scenes", "seconds", "out_dir", "previews_dir",
    "profile_path", "business"}. Raises RuntimeError if Blender is
    missing, exits nonzero, or fewer than 34 PNGs land in ``out_dir``.
    """
    blender = blender or find_blender()
    out_dir = Path(out_dir)
    previews_dir = Path(previews_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    previews_dir.mkdir(parents=True, exist_ok=True)
    profile_path = previews_dir / "profile.json"
    import json
    profile_path.write_text(json.dumps(profile, indent=2))
    cmd, env = _blender_command(blender, profile_path, out_dir, previews_dir)
    started = time.time()
    rc, lines = _run(cmd, env, on_line)
    seconds = time.time() - started
    if rc != 0:
        tail = "\n".join(lines[-15:])
        raise RuntimeError(
            f"Blender exited with code {rc} after {seconds:.0f}s. Last output:\n{tail}")
    rendered = sorted(p for p in out_dir.glob("*.png")
                      if p.stem in _scene_ids())
    if len(rendered) != len(_scene_ids()):
        missing = [s for s in _scene_ids()
                   if not (out_dir / f"{s}.png").exists()]
        raise RuntimeError(
            f"Blender finished but only {len(rendered)} of "
            f"{len(_scene_ids())} scenes were written. Missing: "
            f"{', '.join(missing)}")
    return {"scenes": len(rendered), "seconds": seconds,
            "out_dir": out_dir, "previews_dir": previews_dir,
            "profile_path": profile_path,
            "business": profile["business"]["name"]}


def scene_dirs(project_root, slug):
    """(scenes dir, previews dir) for one business slug."""
    root = Path(project_root)
    return (root / "assets" / "scenes" / slug,
            root / "assets" / "scene-previews" / slug)


def render_current_business(state, on_line=None, blender=None):
    """Render the current business's 34 scenes (the saved venture, or
    LunchRush when none has been built yet). Returns render_scenes()'s
    result dict."""
    profile = venture.load_or_default(state)
    slug = inventory.business_slug(profile)
    out_dir, previews_dir = scene_dirs(PROJECT_ROOT, slug)
    business_profile_dict = venture_to_profile(profile)
    result = render_scenes(business_profile_dict, out_dir, previews_dir,
                           on_line=on_line, blender=blender)
    result["slug"] = slug
    return result
