"""
make_walkthrough_video.py
=========================
Generates the 5-minute "Cloud Before Code → CloudB4Code-Next" walkthrough
video as walkthrough_video/output.mp4.

Requirements: Pillow, ffmpeg (system).  No Blender needed.

Usage:
    python3 make_walkthrough_video.py
    python3 make_walkthrough_video.py --out walkthrough_video --fps 24
"""

import os
import sys
import argparse
import textwrap
import subprocess
import shutil

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# 0. Args
# ---------------------------------------------------------------------------
_parser = argparse.ArgumentParser()
_parser.add_argument("--out",    default="walkthrough_video")
_parser.add_argument("--fps",    default=24, type=int)
_parser.add_argument("--frames-dir", default="/tmp/cloudb4code_frames")
_args, _ = _parser.parse_known_args()

HERE       = os.path.dirname(os.path.abspath(__file__))
OUT_DIR    = os.path.join(HERE, _args.out)
CARDS_DIR  = os.path.join(OUT_DIR, "cards")
FRAMES_DIR = _args.frames_dir
OUTPUT_MP4 = os.path.join(OUT_DIR, "output.mp4")
SCENES_DIR = os.path.join(HERE, "assets", "scenes")

os.makedirs(OUT_DIR,    exist_ok=True)
os.makedirs(CARDS_DIR,  exist_ok=True)
os.makedirs(FRAMES_DIR, exist_ok=True)

W, H  = 1280, 720
FPS   = _args.fps

# ---------------------------------------------------------------------------
# 1. Fonts  (DejaVu Sans is on every Debian/Ubuntu/Kali system)
# ---------------------------------------------------------------------------
_FONT_DIR   = "/usr/share/fonts/truetype/dejavu"
_FIRA_DIR   = "/usr/share/fonts/truetype/firacode"

def _load(name, size):
    try:
        return ImageFont.truetype(name, size)
    except Exception:
        return ImageFont.load_default()

FONT_TITLE    = _load(os.path.join(_FONT_DIR, "DejaVuSans-Bold.ttf"),    64)
FONT_SUBTITLE = _load(os.path.join(_FIRA_DIR, "FiraCode-SemiBold.ttf"),  32)
FONT_BODY     = _load(os.path.join(_FONT_DIR, "DejaVuSans.ttf"),         26)
FONT_LABEL    = _load(os.path.join(_FIRA_DIR, "FiraCode-Regular.ttf"),   20)

# ---------------------------------------------------------------------------
# 2. Palette
# ---------------------------------------------------------------------------
PALETTE = {
    "bg_dark":  (30,  33,  66),
    "bg_mid":   (42,  51,  88),
    "bg_warm":  (90,  50,  33),
    "accent":   (247, 201, 72),
    "accent2":  (236, 138, 46),
    "white":    (255, 255, 255),
    "green":    (94,  160, 68),
    "teal":     (47,  138, 133),
    "red":      (200, 64,  46),
    "sky":      (143, 208, 234),
    "gold":     (247, 201, 72),
    "gray":     (200, 200, 210),
    "ink":      (29,  20,  32),
}

# ---------------------------------------------------------------------------
# 3. Card renderer
# ---------------------------------------------------------------------------
def _find_scene(scene_id):
    """Return path to scene PNG or None."""
    if not scene_id:
        return None
    for subdir in ("pedal-wrench", "crumb-crust-bakery", ""):
        p = os.path.join(SCENES_DIR, subdir, f"{scene_id}.png") if subdir \
            else os.path.join(SCENES_DIR, f"{scene_id}.png")
        if os.path.isfile(p):
            return p
    return None


def _wrap(text, font, max_px, draw):
    """Word-wrap text to fit within max_px width."""
    words = text.split()
    lines = []
    current = ""
    for word in words:
        test = (current + " " + word).strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_px:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def make_card(path, title, subtitle, body_lines,
              bg_key="bg_dark", bar_key="accent",
              scene_id=None):
    """
    Render one 1280×720 card as PNG.

    Layout with scene:  pixel art fills full frame (darkened 25%), frosted
                        panel covers bottom 42%, title/subtitle/body inside.
    Layout no scene:    solid bg, text block vertically centred in full frame.
    """
    img = Image.new("RGB", (W, H), PALETTE[bg_key])
    has_scene = False

    # --- background scene --------------------------------------------------
    scene_path = _find_scene(scene_id)
    if scene_path:
        try:
            scene = Image.open(scene_path).convert("RGB")
            # Fit scene so it fills the top 60% without cropping the character.
            # Scale to width, then centre vertically in top portion.
            sw, sh  = scene.size
            scale   = W / sw          # fit to width exactly
            nw, nh  = W, int(sh * scale)
            scene   = scene.resize((nw, nh), Image.LANCZOS)
            # Place scene flush to top (y=0); if taller than frame just use top
            scene_y = 0
            canvas  = Image.new("RGB", (W, H), PALETTE[bg_key])
            canvas.paste(scene, (0, scene_y))
            # Darken
            overlay = Image.new("RGB", (W, H), (0, 0, 0))
            img     = Image.blend(canvas, overlay, alpha=0.20)
            has_scene = True
        except Exception as e:
            print(f"  [warn] scene load failed ({scene_path}): {e}")

    draw = ImageDraw.Draw(img)
    bar_col = PALETTE[bar_key]

    # --- accent bars -------------------------------------------------------
    draw.rectangle([(0, 0),    (W, 14)],   fill=bar_col)
    draw.rectangle([(0, H-10), (W, H)],    fill=bar_col)

    if has_scene:
        # --- frosted panel covers bottom 42% ------------------------------
        panel_top = int(H * 0.58)
        import numpy as _np2
        panel_arr = _np2.zeros((H - panel_top, W, 4), dtype=_np2.uint8)
        panel_arr[:, :, :3] = [10, 12, 30]
        panel_arr[:, :,  3] = 210
        panel_img = Image.fromarray(panel_arr, "RGBA")
        img.paste(panel_img.convert("RGB"), (0, panel_top),
                  mask=panel_img.split()[3])
        draw = ImageDraw.Draw(img)   # refresh after paste
        draw.rectangle([(0, panel_top), (W, panel_top + 3)], fill=bar_col)
        text_top = panel_top + 16
    else:
        # --- no scene: centre block in full frame -------------------------
        # estimate total text height then place centred
        n_body = len(body_lines) if body_lines else 0
        total_h = 70 + (44 if subtitle else 0) + n_body * 36 + 20
        text_top = max(80, (H - total_h) // 2)

    # --- title -------------------------------------------------------------
    title_y = text_top
    bbox    = draw.textbbox((0, 0), title, font=FONT_TITLE)
    tw      = bbox[2] - bbox[0]
    tx      = max(48, (W - tw) // 2)
    draw.text((tx + 2, title_y + 2), title, font=FONT_TITLE, fill=(0, 0, 0))
    draw.text((tx, title_y),         title, font=FONT_TITLE, fill=PALETTE["white"])

    # --- subtitle ----------------------------------------------------------
    cursor_y = title_y + 76
    if subtitle:
        bbox2 = draw.textbbox((0, 0), subtitle, font=FONT_SUBTITLE)
        sw2   = bbox2[2] - bbox2[0]
        sx    = max(48, (W - sw2) // 2)
        draw.text((sx, cursor_y), subtitle, font=FONT_SUBTITLE,
                  fill=PALETTE[bar_key])
        cursor_y += 44

    # decorative divider line (only on no-scene cards where there's room)
    if not has_scene and subtitle:
        draw.rectangle([(60, cursor_y), (W - 60, cursor_y + 2)], fill=bar_col)
        cursor_y += 14

    # --- body lines --------------------------------------------------------
    if body_lines:
        cursor_y += 6
        for line in body_lines:
            wrapped = _wrap(line, FONT_BODY, W - 120, draw)
            for wl in wrapped:
                draw.text((60, cursor_y), wl, font=FONT_BODY,
                          fill=PALETTE["gray"])
                cursor_y += 34
            if len(wrapped) > 1:
                cursor_y += 4

    img.save(path, "PNG")
    return path


# ---------------------------------------------------------------------------
# 4. Shot list
# ---------------------------------------------------------------------------
# (card_id, title, subtitle, body_lines, bg_key, bar_key, hold_sec, scene_id)
SHOTS = [
    # INTRO
    ("title_main",    "Cloud Before Code",    "→ CloudB4Code-Next",
     ["A 5-year journey. One business story.",
      "From paper worksheets to a living sandbox."],
     "bg_dark", "accent", 6, None),

    ("title_origin",  "Cloud Before Code",    "The original curriculum",
     ["8 lessons. One story: LunchRush food delivery.",
      "No code. No cloud account. No install.",
      "Learn cloud vocabulary through a business problem."],
     "bg_mid", "accent", 6, None),

    ("title_origin2", "How It Works",         "Five steps per lesson",
     ["Story → Explore → Vocabulary → Activity → Explain it twice",
      "Lessons 2, 3, and 6 fully developed.",
      "Paper artifacts: worksheets, diagrams, decision cards."],
     "bg_mid", "teal", 6, None),

    ("title_limit",   "What Paper Can't Do",  "The gap",
     ["A storage worksheet describes the decision.",
      "It does not make the decision real.",
      "Students read about cloud. They do not build it."],
     "bg_warm", "red", 6, None),

    ("title_limit2",  "The Next Step",        "Same story. Real build.",
     ["Keep the narrative. Keep the five-step sequence.",
      "Replace every paper artifact with a working piece.",
      "Course week = build stage."],
     "bg_warm", "accent2", 5, None),

    # TRANSITION
    ("transition_1",  "Enter CloudB4Code-Next", "Build YOUR business",
     ["No fixed example. Your own shop from day one.",
      "Three built story lines to choose from.",
      "Or answer 10 questions and name your own."],
     "bg_dark", "green", 6, None),

    # VENTURE
    ("venture_intro",    "Build Your Business",   "RPG onboarding",
     ["Browser: pick Pedal & Wrench / LunchRush / Crumb & Crust.",
      "Terminal: answer 10 questions about real business concepts.",
      "What do you sell? Who are your customers? What data matters?"],
     "bg_mid", "accent", 5, "day_one"),

    ("venture_profile",  "Your Venture Profile",  "venture.json",
     ["business_type  catalog_kind  order_shape",
      "data_profile   scale_pattern priority",
      "team           budget        seed_data"],
     "bg_mid", "teal", 4, "catalog_first"),

    ("venture_story",    "Adaptive Narrative",    "34 scenes, one story",
     ["Food business → menu photos, rush scenes.",
      "Bike shop → job photos, repair bookings.",
      "Cost priority → serverless surfaces first."],
     "bg_mid", "accent2", 4, "storage_decision"),

    # SANDBOX
    ("sandbox_intro",    "The Sandbox",           "Pure Python. No cloud. No cost.",
     ["bucket/     simulated object storage (SHA-256 index)",
      "orders.db   SQLite order records",
      "iam.json    policy table (role → permission)",
      "telemetry   real local latency + simulated cost"],
     "bg_dark", "accent", 5, "storage_right"),

    ("sandbox_run",      "Run Your Business",     "Terminal walkthrough",
     ["python -m lunchrush venture",
      "python -m lunchrush provision",
      "python -m lunchrush store-photos",
      "python -m lunchrush store-orders",
      "python -m lunchrush rubric     → 6/6 PASS"],
     "bg_dark", "green", 5, "handoff"),

    # BREAK & FIX
    ("fault_intro",      "Break It",              "Fault injection",
     ["inject-fault orders-in-bucket  → rubric 3/6",
      "inject-fault revoke-read       → rubric 4/6",
      "tutor                          → guided questions",
      "fix orders / fix permissions   → 6/6 again"],
     "bg_warm", "red", 5, "storage_mistake"),

    ("fault_tutor",      "The Tutor",             "Never gives the answer",
     ["Multiple-choice questions. Plain language only.",
      "Wrong pick → why that cannot be right.",
      "Right pick → why it is right + why others are wrong.",
      "Rule-based. Deterministic. No LLM."],
     "bg_warm", "accent2", 5, "storage_explain"),

    # BROWSER GUI
    ("gui_intro",        "Browser GUI",           "Same engine. No terminal needed.",
     ["python3 -m lunchrush web   →  http://127.0.0.1:8000",
      "Home / Story / Lab / Stages / Tutor bubble",
      "Stdlib only. No JS framework. No external assets."],
     "bg_mid", "sky", 5, "getting_online"),

    ("gui_story",        "Story Tab",             "Pick a story line. Meet your shopkeeper.",
     ["Three built lines. Optional character creator.",
      "Scene N of 34. Decisions made so far.",
      "8-bit pixel art beside every scene."],
     "bg_mid", "accent", 4, "first_customer"),

    ("gui_lab",          "Lab Tab",               "8 labs. Concept names only.",
     ["Boundary / Storage / Compute / Networking",
      "Scaling / IAM / CI-CD / Monitoring",
      "Each: ease-in → steps → rubric → fault → fix → tutor"],
     "bg_mid", "teal", 4, "iam_decision"),

    # STAGES
    ("stages_intro",     "8 Stages",              "Paper artifact → working piece",
     ["Stage 1  Annotated diagram   →  Boundary recorded",
      "Stage 2  Storage worksheet   →  Bucket + DB live [RUNNABLE]",
      "Stage 3  Decision cards      →  Local function + cost measured"],
     "bg_dark", "accent", 5, "compute_decision"),

    ("stages_cont",      "8 Stages (continued)",  "",
     ["Stage 4  Journey diagram     →  Every hop logged",
      "Stage 5  Scaling model       →  Bottleneck found, replay done",
      "Stage 6  Permissions table   →  IAM policy tested",
      "Stage 7  Pipeline diagram    →  Build → test → gate → deploy",
      "Stage 8  Investigation sheet →  Telemetry → evidence → cause"],
     "bg_dark", "accent2", 6, "rush"),

    ("stages_capstone",  "Capstone",              "Defend the architecture",
     ["Trade-off. Evidence. Weakest point.",
      "Every decision defended from real data.",
      "Not a paper answer — a measured one."],
     "bg_dark", "green", 4, "capstone_tradeoff"),

    # SCENE STUDIO
    ("blender_intro",    "Scene Studio",          "Blender-rendered 8-bit pixel art",
     ["No chatbot. No image model. No prompts.",
      "Venture profile → business_profile.py → profile.json",
      "profile.json → scene_renderer.py → 34 PNGs in 15 s"],
     "bg_mid", "accent", 5, "day_one"),

    ("blender_adapt",    "Your Shop in Every Scene", "Business identity from inventory",
     ["Bike shop: wheel on sign, repair bookings on catalog.",
      "Bakery: croissants on shelves, sourdough on counter.",
      "Shopkeeper: custom character, 8 poses, all 34 scenes."],
     "bg_mid", "accent2", 5, "catalog_first"),

    # BOUNTY + DRILLS
    ("bounty_intro",     "Bounty Board",          "Real practice. Simulated pay.",
     ["Anonymous broken-system scenarios from local businesses.",
      "Read scope doc → accept → fix → verify → 85% payout.",
      "Practice only. No real money. No real email."],
     "bg_warm", "gold", 4, "rush_bottleneck"),

    ("terminal_drills",  "Terminal Drills",       "Real AWS CLI syntax. Local sandbox run.",
     ["One drill per stage. Verifiable: Stage 2 runs the rubric.",
      "Stages 3-8 drills: read it, type it, understand it.",
      "AWS CLI open-source. Nothing sent to real AWS."],
     "bg_warm", "teal", 4, "rush_fixed"),

    # HONEST LIMITS
    ("honest",           "Honest Limits",         "What is real. What is simulated.",
     ["Latency: real wall-clock. Cost: simulated rates.",
      "No real cloud provider touched. No pilot data yet.",
      "Tutor is rule-based — keywords, not LLM understanding."],
     "bg_dark", "red", 4, "slowdown_evidence"),

    # OUTRO
    ("final_product",    "The Final Product",     "One engine. Two interfaces. Same state.",
     ["CLI + GUI share lunchrush_state/.",
      "Docker-ready. Lambda + EFS path in deploy/.",
      "Stdlib only. Zero third-party deps. Runs anywhere."],
     "bg_mid", "accent", 5, "finale"),

    ("final_product2",   "What 142 Checks Proved", "Dec 9 2026 — 0 failures",
     ["All 8 labs: steps → rubric 6/6 → fault → fix → 6/6.",
      "Tutor MCQ wrong-then-correct on every fault.",
      "One engine: CLI and GUI always agree."],
     "bg_mid", "green", 5, "finale"),

    ("outro",            "CloudB4Code-Next",      "github.com/mrivassnj-svg/cloudb4code-next",
     ["Cloud Before Code taught vocabulary.",
      "CloudB4Code-Next makes you build it.",
      "Same story. Real sandbox. Your business."],
     "bg_dark", "accent", 6, None),
]


# ---------------------------------------------------------------------------
# 5. Generate cards
# ---------------------------------------------------------------------------
print(f"[walkthrough] Generating {len(SHOTS)} cards...")
card_paths = {}
for entry in SHOTS:
    cid, title, subtitle, body, bg_key, bar_key, hold_sec, scene_id = entry
    out_path = os.path.join(CARDS_DIR, f"{cid}.png")
    make_card(out_path, title, subtitle, body,
              bg_key=bg_key, bar_key=bar_key, scene_id=scene_id)
    card_paths[cid] = out_path
    print(f"  ✓ {cid}.png")

print(f"[walkthrough] All cards written to {CARDS_DIR}/")


# ---------------------------------------------------------------------------
# 6. Expand cards to frames + assemble MP4 with ffmpeg
#    Each card → hold_sec * FPS duplicate frames
#    Crossfade: last 0.5 s of card N blends into first 0.5 s of card N+1
# ---------------------------------------------------------------------------
FADE_FRAMES = int(FPS * 0.5)   # 12 frames @ 24 fps

def _blend_frames(img_a, img_b, n_frames):
    """Yield n_frames PIL images blending a→b."""
    arr_a = __import__("numpy").array(img_a).astype(float)
    arr_b = __import__("numpy").array(img_b).astype(float)
    for i in range(n_frames):
        t   = i / n_frames
        arr = (arr_a * (1 - t) + arr_b * t).clip(0, 255).astype("uint8")
        yield Image.fromarray(arr)

import numpy as _np   # noqa: E402  (already imported indirectly above)

print(f"[walkthrough] Writing frames to {FRAMES_DIR} ...")

frame_idx  = 0
loaded     = []          # (PIL Image, hold_frames) in order

for entry in SHOTS:
    cid, _t, _s, _b, _bg, _bar, hold_sec, _scene = entry
    hold_frames = max(FPS, hold_sec * FPS)
    img = Image.open(card_paths[cid]).convert("RGB")
    loaded.append((img, hold_frames))

total_frames = sum(h for _, h in loaded) + FADE_FRAMES * (len(loaded) - 1)
print(f"  total frames: {total_frames}  (~{total_frames/FPS/60:.1f} min)")

for i, (img, hold) in enumerate(loaded):
    # Hold frames (minus the outgoing fade overlap)
    n_hold = hold - (FADE_FRAMES if i < len(loaded) - 1 else 0)
    n_hold = max(1, n_hold)
    for _ in range(n_hold):
        img.save(os.path.join(FRAMES_DIR, f"frame_{frame_idx:06d}.png"))
        frame_idx += 1

    # Fade to next
    if i < len(loaded) - 1:
        next_img = loaded[i + 1][0]
        for blended in _blend_frames(img, next_img, FADE_FRAMES):
            blended.save(os.path.join(FRAMES_DIR, f"frame_{frame_idx:06d}.png"))
            frame_idx += 1

print(f"[walkthrough] {frame_idx} frames written.")

# ---------------------------------------------------------------------------
# 7. ffmpeg encode
# ---------------------------------------------------------------------------
cmd = [
    "ffmpeg", "-y",
    "-framerate", str(FPS),
    "-i", os.path.join(FRAMES_DIR, "frame_%06d.png"),
    "-c:v", "libx264",
    "-preset", "fast",
    "-crf", "20",
    "-pix_fmt", "yuv420p",
    OUTPUT_MP4,
]
print(f"[walkthrough] Encoding MP4: {OUTPUT_MP4}")
result = subprocess.run(cmd, capture_output=True, text=True)
if result.returncode != 0:
    print("[walkthrough] ffmpeg stderr:")
    print(result.stderr[-2000:])
    sys.exit(1)

print(f"[walkthrough] Done → {OUTPUT_MP4}")

# Clean up tmp frames
try:
    shutil.rmtree(FRAMES_DIR)
except Exception:
    pass
