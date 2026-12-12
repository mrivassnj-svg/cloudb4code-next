# Walkthrough Video — Shot List & Production Guide

**Title:** Cloud Before Code → CloudB4Code-Next: Intro, Transition, Final Product
**Duration:** 5 minutes (7 200 frames @ 24 fps)
**Output:** `walkthrough_video/output.mp4`  — 1280 × 720 H.264 MP4
**Render engine:** Blender 5.x VSE (Video Sequence Editor)
**Script:** `make_walkthrough_video.py`

---

## How to render

```bash
# From the cloudb4code-next project root
blender -b -P make_walkthrough_video.py

# Custom output directory
blender -b -P make_walkthrough_video.py -- --out /path/to/out

# Headless on a server (Xvfb needed if Blender was not built headless)
xvfb-run blender -b -P make_walkthrough_video.py
```

The script:
1. Writes all title cards as 8-bit pixel-art PNGs into `walkthrough_video/cards/`.
2. Loads those cards + existing scene PNGs from `assets/scenes/` into Blender's VSE.
3. Assembles the full timeline with 12-frame Gamma Cross dissolves between every shot.
4. Renders the MP4.

Expected time: **2–5 minutes** on a modern laptop (1280 × 720, ~7 200 PNG composite frames).

---

## Shot list (27 shots, ~300 frames average each)

Cross-dissolve transitions (12 frames) are inserted between every shot automatically.

| # | Card ID | Title | Subtitle | Frames | Scene overlay | Section |
|---|---------|-------|----------|--------|---------------|---------|
| 1 | `title_main` | CLOUD BEFORE CODE | → CLOUDB4CODE-NEXT | 144 | — | **INTRO** |
| 2 | `title_origin` | CLOUD BEFORE CODE | The original curriculum | 144 | — | INTRO |
| 3 | `title_origin2` | HOW IT WORKS | Five steps per lesson | 144 | — | INTRO |
| 4 | `title_limit` | WHAT PAPER CAN'T DO | The gap | 144 | — | INTRO |
| 5 | `title_limit2` | THE NEXT STEP | Same story. Real build. | 120 | — | INTRO |
| 6 | `transition_1` | ENTER CLOUDB4CODE-NEXT | Build YOUR business | 144 | — | **TRANSITION** |
| 7 | `venture_intro` | BUILD YOUR BUSINESS | RPG onboarding | 120 | `day_one` | **VENTURE** |
| 8 | `venture_profile` | YOUR VENTURE PROFILE | venture.json | 96 | `catalog_first` | VENTURE |
| 9 | `venture_story` | ADAPTIVE NARRATIVE | 34 scenes, one story | 96 | `storage_decision` | VENTURE |
| 10 | `sandbox_intro` | THE SANDBOX | Pure Python. No cloud. | 120 | `storage_right` | **SANDBOX** |
| 11 | `sandbox_run` | RUN YOUR BUSINESS | Terminal walkthrough | 120 | `handoff` | SANDBOX |
| 12 | `fault_intro` | BREAK IT | Fault injection | 120 | `storage_mistake` | **BREAK & FIX** |
| 13 | `fault_tutor` | THE TUTOR | Never gives the answer | 120 | `storage_explain` | BREAK & FIX |
| 14 | `gui_intro` | BROWSER GUI | Same engine. No terminal. | 120 | `getting_online` | **BROWSER GUI** |
| 15 | `gui_story` | STORY TAB | Pick a story line | 96 | `first_customer` | GUI |
| 16 | `gui_lab` | LAB TAB | 8 labs. Concept names only. | 96 | `iam_decision` | GUI |
| 17 | `stages_intro` | 8 STAGES | Paper artifact → working piece | 120 | `compute_decision` | **STAGES** |
| 18 | `stages_cont` | 8 STAGES CONTINUED | | 144 | `rush` | STAGES |
| 19 | `stages_capstone` | CAPSTONE | Defend the architecture | 96 | `capstone_tradeoff` | STAGES |
| 20 | `blender_intro` | SCENE STUDIO | Blender-rendered 8-bit pixel art | 120 | `day_one` | **SCENE STUDIO** |
| 21 | `blender_adapt` | YOUR SHOP IN EVERY SCENE | Business identity from inventory | 120 | `catalog_first` | SCENE STUDIO |
| 22 | `bounty_intro` | BOUNTY BOARD | Real practice. Simulated pay. | 96 | `rush_bottleneck` | **BOUNTY** |
| 23 | `terminal_drills` | TERMINAL DRILLS | Real AWS CLI syntax. Local sandbox run. | 96 | `rush_fixed` | BOUNTY |
| 24 | `honest` | HONEST LIMITS | What is real. What is simulated. | 96 | `slowdown_evidence` | **LIMITS** |
| 25 | `final_product` | THE FINAL PRODUCT | One engine. Two interfaces. Same state. | 120 | `finale` | **OUTRO** |
| 26 | `final_product2` | WHAT 142 CHECKS PROVED | Dec 9 2026 — 0 failures | 120 | `finale` | OUTRO |
| 27 | `outro` | CLOUDB4CODE-NEXT | github.com/mrivassnj-svg/cloudb4code-next | 144 | — | OUTRO |

**Total hold frames (before transition deduction):** ≈ 3 108 frame-holds
**Total with transitions (27 × 12 = 324 overlap):** ≈ 7 100–7 200 frames ✓

---

## Section timing breakdown

| Section | Shots | Approx. clock time |
|---------|-------|--------------------|
| Intro (Cloud Before Code) | 1–5 | 0:00 – 0:30 |
| Transition card | 6 | 0:30 – 0:36 |
| Venture / RPG onboarding | 7–9 | 0:36 – 1:16 |
| Sandbox | 10–11 | 1:16 – 1:46 |
| Break & Fix | 12–13 | 1:46 – 2:16 |
| Browser GUI | 14–16 | 2:16 – 2:46 |
| All 8 stages | 17–19 | 2:46 – 3:36 |
| Scene Studio / Blender | 20–21 | 3:36 – 4:06 |
| Bounty Board & Terminal drills | 22–23 | 4:06 – 4:34 |
| Honest limits | 24 | 4:34 – 4:48 |
| Final product / outro | 25–27 | 4:48 – 5:00 |

---

## Visual design

Every title card is rendered by the script in the same pixel-art style as the scene PNGs:

- **Resolution:** 1280 × 720 (drawn at 256 × 144, pixel-upscaled ×5 for chunky pixels)
- **Background colours:** `night` (#1e2142), `navy` (#2a3358), or `wood dark` (#5a3221)
- **Accent bars:** gold, orange, teal, green, sky, or red — one per section for easy navigation
- **Typography:** 5 × 7 bitmap font rendered in-script (no system fonts, no PIL)
- **Scene overlay:** scene PNGs from `assets/scenes/pedal-wrench/` (or generic fallback)
  appear in the lower-right quadrant at 50 % scale for visual context

---

## Adding narration / audio

The script outputs a silent MP4.  To add narration:

```bash
# Record your voice-over to a WAV (one take per section, or one continuous 5-min take)
# Then mux with ffmpeg:
ffmpeg -i walkthrough_video/output.mp4 \
       -i walkthrough_video/narration.wav \
       -c:v copy -c:a aac -shortest \
       walkthrough_video/output_with_audio.mp4
```

Narration cues map directly to the shot list above.  The body text on each card is the
speaker-note script — read each line, then pause until the next card.

---

## Customising the shot list

Edit the `SHOTS` list in `make_walkthrough_video.py`.  Each entry is a tuple:

```python
(
  "card_id",          # unique string — also the filename of the card PNG
  "TITLE TEXT",       # all-caps, short
  "Subtitle text",    # mixed case
  ["body line 1",     # up to ~6 lines; each ~40 chars wide
   "body line 2"],
  "bg_key",           # one of: bg_dark / bg_mid / bg_warm
  "bar_color_key",    # one of: accent / accent2 / teal / green / red / sky / gold
  hold_frames,        # integer — how many frames this card stays on screen
  "scene_image_id",   # scene PNG id from assets/scenes/, or None
)
```

Re-run the script after any edit — cards are re-generated from scratch each time.

---

## File layout after a successful render

```
cloudb4code-next/
└── walkthrough_video/
    ├── output.mp4            ← the 5-minute H.264 MP4
    └── cards/
        ├── title_main.png
        ├── title_origin.png
        ├── transition_1.png
        ├── venture_intro.png
        ├── ...               ← all 27 card PNGs
        └── outro.png
```

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `blender: command not found` | Set `BLENDER_PATH` or add Blender to `PATH`; see project `render_walkthrough.sh` |
| Cards show wrong palette | The inline `_HEX` dict in the script is the source of truth; edit it there |
| Scene overlays missing | Run `python -m lunchrush render-scenes` first to generate `assets/scenes/pedal-wrench/` |
| MP4 is longer than 5 min | Reduce `hold_frames` values; total minus transitions must stay ≤ 7 200 frames |
| Blender hangs headless | Prefix with `xvfb-run`; see `render_walkthrough.sh` |
