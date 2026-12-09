# Scene images — 8-bit pixel art

One image per story scene. The app looks here for
`assets/scenes/<scene_id>.png` and plays it beside the scene text, in one
card, as the story advances. The folder ships with all 34 generic pictures (a small
shop, no food, no branding — they fit any business); a scene without an
image shows a neat placeholder instead of a broken picture.

## Naming rule

File name = scene id + `.png`, exactly. The scene ids are in
`docs/story-script.md` (34 scenes). Examples:

- `day_one.png`
- `storage_decision.png`
- `rush_bottleneck.png`
- `finale.png`

Do not rename scenes; do not add files the app does not expect.

## Your business's own pictures (override folder)

The generic pictures here fit any small business. A picture of YOUR
shop beats the generic one for the same scene: save it as
`assets/scenes/<your-business-slug>/<scene_id>.png` — for example,
`assets/scenes/pedal-wrench/day_one.png` for Pedal & Wrench's version
of the first scene. The app looks there FIRST, then falls back to the
generic picture in this folder, then to a placeholder.

## How the pictures are made — Blender, not prompts

The scenes are rendered from the business profile with Blender (the
Scene Studio template in `lunchrush/scene_studio/`): the business's
real inventory becomes pixel items on the shelves, its brand colours
go on the shopfront. No prompts go to any chatbot any more.

- **CLI:** `python -m lunchrush render-scenes` — one Blender run,
  all 34 scenes for the current business, into
  `assets/scenes/<business-slug>/`. Contact sheet and the
  `profile.json` that produced them land in
  `assets/scene-previews/<slug>/`.
- **GUI:** the "Instructor setup" page (small link in the page footer)
  has a "Render all 34 scenes in Blender" button — background render,
  status shown on the page. The upload form on the same page is the
  fallback: pick a scene, pick a PNG, upload, and it lands in the
  business's override folder. Hand-dropping files into folders still
  works. Students never do any of this — for them the pictures are
  just scenery that plays along with the narrative.

Reload the story page after a render or upload — the image appears
beside the scene text. The CLI prints `[image: business
assets/scenes/<slug>/<scene_id>.png]`, `[image: generic
assets/scenes/<scene_id>.png]`, or `[image: no image yet]` for each
scene.

## Style (same for every image)

> 8-bit pixel art, chunky pixels, warm limited palette, clean readable
> composition, side view, no text, no letters, no numbers.

**No text in the image.** No words, letters, numbers, or signs with
writing — tell the story with objects, people, and composition
instead. Keep the style identical across all 34 images so they look
like one game, not 34 different ones.
