# Blender Render Prompt — render all 34 scenes for the other chatbot

Give this file to the other chatbot, along with the two studio scripts from the project (`lunchrush/scene_studio/business_profile.py` and `lunchrush/scene_studio/scene_renderer.py`). It tells the chatbot exactly what to render, in Blender, and what to send back.

## The job

Render all 34 story scenes as 8-bit pixel art in Blender, from the business profile below. One Blender run makes all 34 images plus a contact sheet. Do not use an image model — use Blender and the two scripts. Do not add text, letters, or numbers to any image; the renderer draws no text.

## The business to render

Fill this in before handing the prompt over (the worked example is verified and renders clean):

- Business name: [FILL IN — e.g. Pedal & Wrench]
- Business type: [FILL IN — e.g. bike repair shop]
- Inventory items, semicolon-separated, with colour words where they matter: [FILL IN — e.g. red road bike; blue helmet; spare tire; tool kit; water bottle; black bike bag]

Worked example that is verified to render: name "Pedal & Wrench", type "bike repair shop", items "red road bike; blue helmet; spare tire; tool kit; water bottle; black bike bag".

How items become pictures: each item is matched to a drawable pixel shape (bike, wheel, helmet, box, bottle, bag, and more) by keywords, and colour words in its name set its colours. Anything unrecognised becomes a plain box. The profile sets the inventory on the shop sign, catalog, counter, and shelves, plus the brand colours.

## The exact commands

Build the profile from the business (no Blender needed for this step):

```bash
python business_profile.py --name "Pedal & Wrench" --type "bike repair shop" --items "red road bike; blue helmet; spare tire; tool kit; water bottle; black bike bag" --out profile.json
```

Render all 34 scenes in Blender (one invocation, about 15 seconds; Blender 5.2.2):

```bash
blender -b -P scene_renderer.py -- --profile profile.json --out <scenes-dir> --previews <previews-dir>
```

To render just one scene while testing, add `--only <scene_id>` (for example `--only day_one`).

## What must come out

- 34 PNGs in the scenes dir, one per scene, named `<scene_id>.png` (for example `storage_decision.png`), 1280x720 each. The art is drawn at 256x144 and upscaled x5, so pixels stay chunky.
- A contact sheet (preview grid of all 34 scenes) in the previews dir, plus `profile.json` there so the render is reproducible.

## The 34 scenes (in story order — check every render against its subject)

Stage 1 — What Does Our Online Business Need?
- `day_one` — First morning as the owner; nothing exists yet.
- `getting_online` — Customers need a way to reach the business.
- `catalog_first` — Customers need to see what you offer first.
- `budget_check` — Money is a constraint at every stage.

Stage 2 — Where Should Our Information Go? (Storage)
- `first_customer` — The first order arrives; where do you record it?
- `storage_decision` — Two kinds of information; where does each live?
- `storage_mistake` — Wrong turn: everything in one place, and it fails.
- `storage_explain` — The difference between whole files and searchable records.
- `storage_right` — Split storage, plus a hint of what is coming.
- `iam_foreshadow` — Who can change what? The question arrives early.
- `handoff` — Story stops; Stage 2 is built for real.

Stage 3 — How Will Our Application Run? (Compute)
- `compute_decision` — Three ways to run the app; which fits?
- `compute_bill` — Wrong turn: the always-on machine's shocking bill.
- `compute_right` — The compute choice is made; it is a trade-off.

Stage 4 — How Does an Order Travel? (Networking)
- `request_journey` — An order travels: name, address, service.
- `request_wrong_name` — Wrong turn: a guessed name fails cleanly.
- `request_hops` — Watch the order travel hop by hop, logged.

Stage 5 — What Happens During the Lunch Rush? (Scaling)
- `rush` — Orders arrive faster than one copy can handle.
- `rush_bottleneck` — Adding copies stops helping; name the bottleneck.
- `rush_more_instances` — Wrong turn: more copies of the fast part.
- `rush_wrong_guess` — Wrong turn: blaming the photos.
- `rush_fixed` — The database is the bottleneck; fix the slow part.

Stage 6 — Who Can Change What? (IAM)
- `iam_decision` — Write down who can do what.
- `iam_mistake` — Wrong turn: everyone can touch everything.
- `iam_right` — Permissions as an enforced list, with a record.

Stage 7 — How Do We Release an Update? (CI/CD)
- `release` — A change is ready; the test fails. Ship or fix?
- `release_fail` — Wrong turn: shipping past a failing test.
- `release_gate` — Delivery stops at a human gate; deployment does not.

Stage 8 — Why Are Orders Slow? (Monitoring)
- `slowdown` — Customers report slow ordering; what do you check first?
- `slowdown_wrong_guess` — Wrong turn: blaming the app without evidence.
- `slowdown_evidence` — The measurements name one slow step.
- `slowdown_wrong_cause` — Wrong turn: an answer that ignores the evidence.

Capstone — Defend the Architecture
- `capstone_tradeoff` — Defend the whole architecture as a trade-off.
- `finale` — The whole story, week by week, build stage by build stage.

## Honest limits (do not "fix" these — they are how the renderer works)

- Business identity shows only where the template draws inventory (shop sign, catalog board, counter, shelves). `storage_decision` and `rush` carry no inventory shapes, so those two scenes look generic even in a business-specific render.
- Every scene uses the same shop, same shopkeeper, same warm palette. That is the design — the scenes differ in composition and what the shopkeeper is doing, not in setting.

## What to send back

Send back the contact sheet first, then the 34 PNGs. The contact sheet is how the renders get checked scene by scene.
