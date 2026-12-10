# Parallel-Build Track — Build YOUR Business

[![tests](https://github.com/mrivassnj-svg/cloudb4code-next/actions/workflows/tests.yml/badge.svg)](https://github.com/mrivassnj-svg/cloudb4code-next/actions/workflows/tests.yml)

The next program after **Cloud Before Code**: the same 8 lessons, but the student *builds* the system instead of only describing it. **Course week = build stage** — the timing of the course aligns with the chronological creation of the student's project, in parallel.

No more one fixed, mundane example for everyone. The course starts with the student building **their own business** — in the GUI, by picking one of the three story lines already built (Pedal & Wrench bike shop, LunchRush, Crumb & Crust Bakery); in the terminal, by answering a litany of ten questions about real business concepts — and the narrative adapts like an RPG: prompted with questions, choices branch the story, and it jumps into a real-world parallel where they name their business and build from the ground up. LunchRush survives only as the built-in example preset.

## Build your business first — RPG onboarding

In the browser, the **Story** tab offers the three built story lines — pick one and the story begins (see "Browser GUI" below). In the terminal, run `python -m lunchrush venture`. Ten questions (10 prompts, 11 answer fields — question 1 collects both the business name and the owner name), each a real business concept:

1. Business name (free text — leave blank to use the LunchRush example) + owner name
2. What do you sell? (physical goods / digital products / services / food)
3. Who are your customers? (local walk-ins / online orders / both / other businesses)
4. How do customers reach you? (in person / website / app / phone)
5. What does a typical order look like? (single item / many items / booking or subscription)
6. What data matters most? (photos and media / order records / customer info / payments)
7. How big do you expect to get? (stay small / grow steadily / big spikes at rush hours)
8. What matters most right now? (keep costs low / be fast / never lose an order / keep data private)
9. Who works with you? (just me / a small team / staff with different jobs)
10. Budget? (almost nothing / modest monthly / will pay for reliability)

The answers become a **venture profile** (`lunchrush_state/venture.json`): business type, catalog kind, order shape, data profile, scale pattern, priority, team, budget — plus the seed data derived from them (media files, order records, sample customers).

Then the **adaptive narrative** starts (`lunchrush/story.py`). Scenes are data, not hardcoded spaghetti: each has plain-language text with `{placeholders}` from the profile, choices (a decision scene offers up to five, a recovery scene one way on, the finale none), and `when` conditions, so the same arc plays differently for every business:

- a food business gets menu photos; a bike shop gets job photos and repair bookings; a digital business gets cover art- rush-hour spikes foreshadow the scaling scene early; steady growth does not
- "keep costs low" surfaces serverless / pay-per-use first; "never lose an order" frames reliability; "keep data private" frames access control
- "just me" turns the IAM scene into protecting customer data; a team turns it into staff permissions

The full arc runs: business creation → getting online → the storage decision → handoff to Stage 2, where the student builds for real what the story just decided → how the app runs → how an order travels → the rush and its bottleneck → who can change what → releasing safely → why orders are slow → the capstone defence. Replay it anytime with `python -m lunchrush story`. Scripted runs work too: `venture --preset bikeshop --auto`, `venture --preset bakery`, or `venture --answers file.json` (`{"venture": [...11 answers...], "story": [...choices...]}`).

## The idea

Cloud Before Code teaches cloud vocabulary through a business story, on paper. This track keeps that story and its five-step lesson sequence (story → explore → vocabulary → activity → explain it twice) and converts each lesson's paper artifact into the real working piece the student builds that week:

| Stage | Lesson | Paper artifact | Working piece built that week |
|---|---|---|---|
| 1 | What does our online business need? | Annotated diagram | Sandbox stood up; client/server boundary recorded |
| **2** | **Where should our information go?** | **Storage-sort worksheet** | **Bucket + database provisioned; photos stored, orders queryable [RUNNABLE]** |
| 3 | How will our application run? | Decision cards (VM / Container / Serverless) | App run as a local function; choice defended with measured latency + cost |
| 4 | How does an order travel? | Journey diagram (DNS → HTTP → API) | Request routed through the sandbox, every hop logged |
| 5 | What happens during the lunch rush? | Scaling model + reflection | Peak rush replayed: 1 instance, then 3; the unfixable bottleneck found |
| 6 | Who can change what? | Permissions table | IAM policy written as code; each role's access tested |
| 7 | How do we release an update? | Pipeline diagram | Real pipeline: build → test → approval gate → deploy → verify |
| 8 | Why are orders slow? | Investigation worksheet | Real slowdown investigated from telemetry; observations separated from conclusions |

All eight stages are full lesson packs, and **all eight labs are now runnable** — one per stage, in the Lab tab (see "Browser GUI" below), each its own module under `lunchrush/labs/` with its own steps, rubric, faults, and tutor questions. The capstone has a defence brief in `docs/stages/capstone.md`. Run `python -m lunchrush stages` for the map, `stages --number N` for one stage.

The framework is complete: all eight stages are full lesson packs, each a lesson on its own and each continuing the same story — the student's own business, week by week — while the learning moves from theory toward practice at the student's pace (the story asks the question, the vocabulary is named only once the need is felt, and the build proves it). Every stage's lab is built and runnable in the Lab tab, each from its own lesson pack's lab spec.

## The sandbox

Pure Python, stdlib only. No cloud account, no Docker, no cost, no network:

- **bucket/** — simulated object storage (files + SHA-256 index)
- **orders.db** — simulated database (SQLite order records)
- **iam.json** — policy table (role → permission), enforced on every read/write
- **telemetry.jsonl** — every operation logged with real local latency and simulated cost
- **state.json** — sandbox metadata

All state lives in `./lunchrush_state` (override with `--dir`).

The app itself makes no network calls and never runs an AWS CLI command: the terminal drills *show* real AWS CLI commands beside the matching local sandbox command, for comparison only — the local command is the real one.

## Run it — your business, then the labs

```bash
cd cloudb4code_next
python -m lunchrush venture                  # build your business, play the story
python -m lunchrush provision                # bucket + database + IAM for YOUR business
python -m lunchrush boundary                 # record the client/server/cloud boundary
python -m lunchrush store-photos             # your media (job photos, product photos, menu photos…)
python -m lunchrush store-orders             # your orders/bookings
python -m lunchrush rubric                   # 6 behavior checks on your data
```

Then break it, diagnose it, fix it, prove it:

```bash
python -m lunchrush inject-fault orders-in-bucket   # or: revoke-read
python -m lunchrush rubric                          # fails — see which checks
python -m lunchrush tutor                           # diagnostic questions, no answers given
python -m lunchrush fix orders                      # or: fix permissions
python -m lunchrush rubric                          # green again
```

## Browser GUI — same engine, no Konsole needed

The terminal is not the only way in. The GUI runs the exact same
engine in a browser — same venture, same story, same lab, same state:

```bash
cd cloudb4code_next
python3 -m lunchrush web
```

Then open the address it prints (usually http://127.0.0.1:8000 — if
8000 is busy it takes the next free port and prints that instead). The
browser opens itself when it can. No installs, no JavaScript
frameworks, no external assets: plain server-rendered pages, forms,
and buttons, standard library only.

- **Home** — the run overview: your business (name, type, owner, what it sells), story progress (current scene, scenes visited, stages visited), every lab with its live rubric state, terminal drills done, bounties attempted/fixed and the practice ledger, and an honest account card — "Your account is this computer — no login yet." With no business yet, home points at the Story tab to pick a story line.
- **Story** — pick one of the three built story lines (Pedal & Wrench bike shop, LunchRush, Crumb & Crust Bakery), then the optional shopkeeper step (skippable), then one scene at a time with choice buttons; progress (scene N of 34) and the decisions made so far; wrong-turn scenes work exactly like the terminal path; a restart link resets the story without touching your business. Each scene shows its 8-bit picture beside the text — one card, picture left, story right (stacked on narrow screens) — the pictures are scenery that plays along with the story. Students do nothing with images; pictures are rendered automatically when a shopkeeper is saved, or with the terminal command `python -m lunchrush render-scenes` (see below).
- **Lab** — eight labs, named by concept only and listed in stage order: Boundary, Storage, Compute, Networking, Scaling, IAM, CI/CD, Monitoring. No "Stage N" wording appears on the lab index or any lab page — the stage-to-concept mapping lives on the Stages tab. Each lab is its own module under `lunchrush/labs/` with its own steps, rubric, faults, and tutor questions — no shared lab handler, no lab built on top of another. Every lab follows the Storage pattern: a plain-language ease-in first, numbered exact tasks, runnable steps, a 6-check behaviour rubric, fault injection + fix, and multiple-choice tutor questions. The **Storage** lab is the original one, intact: buttons for provision, store photos, store orders, rubric, inject a fault, tutor questions, and fix — with the rubric table, the last action's output, and recent telemetry on the page. The page opens with a plain-language ease-in (the two kinds of information, the two homes they live in, and what the student will do), then four numbered steps — set up, store, check, break-and-fix — each with the matching story picture beside it and the current step highlighted, so a cold student is never dropped into bare buttons. The tutor questions are multiple choice, not open text: each question is plain language using only words the student has already met (bucket, database, rubric), with four options and exactly one right answer, shown as clickable choices on the lab page and as tappable letters in the tutor bubble, and the same questions in the terminal (`python -m lunchrush tutor`). A wrong pick is explained in detail — why that option could not be possible — and the student tries again; a correct pick is followed by an explanation of why the right answer is right, then a detailed explanation of why each of the other three options could not be possible. The tutor never names the fix or any repair command. The other seven labs work the same way, each on its own concept: Boundary records what the app does and doesn't do (client / server / cloud); Compute runs one job three ways (serverless / container / always-on) and defends the choice from measured latency and cost; Networking resolves a name to an address and reads the hop log; Scaling replays the rush with one copy then three and names the bottleneck from the numbers; IAM encodes a permissions table as code and attempts reads and writes as each role; CI/CD runs a good change to the gate, approves it, verifies it live, then stops a bad change at a failing test and rolls back; Monitoring reads the telemetry, writes three observations and two further evidence items, and only then names a cause.
  Pictures appear only once the correct answer is chosen: the question
  view is always text-only, and a wrong pick is always text-only, so
  nothing gives the answer away before the student has picked. The
  first two fault questions and the green-rubric reasoning question
  each carry three pictures — one for each wrong option — and they
  show only in the correct-answer feedback, each wrong option's
  picture beside its explanation: a laptop with a list for "in the
  database", red alarms for "deleted", a row of photos for "mixed in
  with the photos" (first question); the bucket weighed against a
  search computer for "the database — run the same search again", a
  server behind a wall with a red prohibition sign for "the app's own
  memory", a scale weighing the bucket against the database for "the
  rubric" (second question); the same three pictures with their own
  mapping for the green-rubric question. The feedback stays visible
  after the tutor moves on to the next question, on the lab page and
  in the tutor bubble.
- **Stages page** — all 8 stages + the capstone, each with its lesson
  summary, its story scenes with thumbnails, and an honest lab status:
  every stage's lab is runnable in the Lab tab; the capstone is a
  defence, not a build. "Start this
  stage" jumps the story to that stage's first scene. The story page
  shows the current stage on every scene and offers the same jumps.
- **Tutor bubble** — a round "?" button, fixed at the bottom-right of
  every page. It never pops up on its own; the student taps it when
  stumped. It opens a small panel with the conversation so far and a
  text input. The tutor knows where the student is: on a story page
  it asks about the scene's actual decision and the trade-offs in it;
  in the lab with a fault active it asks the same diagnostic
  questions as the lab's tutor section, one at a time; with no fault
  it asks what the student is trying to do; on home and story pages
  it guides the step the student is on. It gives hints and asks
  guiding questions — never the answer, never which choice is right,
  never the fix. The conversation is kept in
  `lunchrush_state/tutor_log.json` (last 20 exchanges), so it
  survives a server restart. Rule-based and deterministic, standard
  library only — no LLM, no network.

The home page lays out the whole path in order: pick a story line →
meet your shopkeeper (optional) → play the story → build it for real
in the lab. Every step is a link; nothing in the student's flow needs a
terminal. The inventory is shown on the home page as a summary of the
business — part of the play, not a task. Images are scenery that plays
along with the story; students are never asked to copy a prompt or
upload a picture.

CLI and GUI share the same state in `./lunchrush_state` (override with
`--dir`): a business built in the browser works in the terminal, and a
lab broken in the terminal shows broken in the browser. Stop the
server with Ctrl+C.

## Run it in a container

The app ships a `Dockerfile` (Python 3.12, standard library only, no
third-party packages to install). It is the first step of the course
rubric's cloud work — containerize, then host in the cloud.

```bash
docker build -t cloudb4code-next .
docker run -p 8000:8000 -v lunchrush_state:/app/lunchrush_state cloudb4code-next
```

The image binds `0.0.0.0` inside the container (`python3 -m lunchrush web
--host 0.0.0.0`); a `127.0.0.1` bind would accept no traffic from the
container's own network interface, so the port would be unreachable.
The volume keeps student state across container restarts — without it,
every restart starts blank. The image build itself has not been run
yet: there is no Docker on the machine that built it, so run the build
once on a machine with Docker and report the result before demoing it.
For the serverless path (Lambda + EFS + VPC), see `Dockerfile.lambda`
and `deploy/` — the full runbook is `deploy/README.md`. Cloud hosting,
VPC security, and Kubernetes / serverless are Milestone 9 in
`docs/verified-learning-edition-plan.md`.

## Story script + 8-bit scene images

The full narrative is written out in `docs/story-script.md` — all 34
scenes, every text variant with its condition, every choice with its
exact wording, the flags it sets, and the scene it leads to, organized
by stage (Stages 1–8 + capstone). Nothing is summarized away; the 9
wrong-turn recovery scenes are marked.

Each scene also has an 8-bit pixel-art image slot. The app looks for
the business's own picture first
(`assets/scenes/<business-slug>/<scene_id>.png`), then the generic
default (`assets/scenes/<scene_id>.png` — all 34 are now shipped with
the project), then a placeholder:

- **GUI:** the story page shows the image beside the scene text in one
  card when the file exists; otherwise it shows a neat placeholder (“Image
  coming — 8-bit art for this scene”), never a broken picture.
- **CLI:** one line per scene — `[image: business
  assets/scenes/<slug>/<scene_id>.png]`, `[image: generic
  assets/scenes/<scene_id>.png]`, or `[image: no image yet]`.
- **Scenes are rendered, not prompted.** The pictures come from the
  business profile, rendered in Blender (see "Your business's
  inventory — and pictures of YOUR shop" below). No prompts go to any
  chatbot any more. `docs/scene-image-prompts.md` still exists in the
  repo as an old handoff file, but nothing in the app points at it.
- **To add an image:** render the business's scenes with the terminal
  command `python -m lunchrush render-scenes` (one Blender run, all 34
  scenes), or save a shopkeeper in the GUI — saving one starts the
  render automatically in the background. Hand-dropping files into
  folders still works. Students never do any of this — for them the
  pictures are just scenery that plays along with the narrative.

## Your business's inventory — and pictures of YOUR shop

The generic pictures are business-neutral on purpose (a small shop, no
food, no branding), so they fit anyone. But the student's business is
not generic, and the visuals should show it. When the venture is
saved, the app derives the business's **actual inventory** from its own
seed data — the media descriptions and the order items — and stores it
in the venture profile (`lunchrush/inventory.py`):

- A bike shop gets chains, tires, helmets, brake repairs, tune-ups.
- A bakery gets croissants, sourdough loaves, birthday cakes.
- A plant shop gets potted plants, soil, pots.

The inventory is visible on the GUI home page and in
`venture --show`. Then the pictures are **rendered from it, in Blender**
— no chatbot, no prompts. The scene engine is the Scene Studio template
the user supplied (`lunchrush/scene_studio/`): `business_profile.py`
turns the venture into a business profile (the real inventory classified
into drawable pixel shapes — a tire becomes a wheel, a helmet becomes a
hat, anything unrecognised becomes a packaged box in its own colour —
plus brand colours and the owner), and `scene_renderer.py` renders all
34 story scenes as 8-bit pixel art in one Blender run (Workbench flat
shading, palette snap, no text anywhere). The bridge is
`lunchrush/render_scenes.py`:

- **CLI:** `python -m lunchrush render-scenes` — renders the current
  business's 34 scenes, prints progress per scene, and reports the
  output folder. Pedal & Wrench rendered in 15 seconds here (Blender
  5.2.2, one invocation, xvfb-run headless).
- **GUI:** saving a shopkeeper starts the same render in a background
  thread — the story page shows a short "Getting your scenes ready…"
  wait, then opens at scene 1 with the hero in it. The render status
  lives in `lunchrush_state/scene_render.json`, so the page never
  blocks and never shows the generic set for a shopkeeper whose scenes
  are still missing.
- **Output:** `assets/scenes/<business-slug>/` (the 34 PNGs) plus a
  contact sheet and the `profile.json` that produced them in
  `assets/scene-previews/<slug>/`. Blender is found via `BLENDER_PATH`,
  then `PATH`, then the workspace Blender 5.2.2, then common install
  paths — a clear error names everything tried when none is found.

Scenes are rendered on demand, not set up on a separate page: saving a
shopkeeper starts the render automatically, and `render-scenes` is the
manual route. The story text adapting to the business IS the play;
doing things with images is not. `docs/scene-image-prompts.md` is an
old handoff file from the chatbot-prompt days and is no longer used by
the app.

**Your own shopkeeper.** After picking a story line — and before the story
— the student can create their own shopkeeper
(`lunchrush/scene_studio/character_creator.py`): gender, body type,
skin tone, hair, eyes, clothes, shoes, accessory, plus a random button
and a pose-sheet preview (idle, pointing, waving, cheering, worried,
shrugging, hands on hips, carrying). The step is optional and skippable
— skipping keeps the default shopkeeper and never blocks the story. The
character is saved on the venture profile, so when the scenes are
rendered (CLI `render-scenes`, or automatically when the shopkeeper is
saved), that same character stars in all 34 scenes in the pose and
expression each scene calls for — worried at the bill, cheering when
the bottleneck is fixed — and the story and lab pages serve that set
first, with the generic set as the fallback. The brand colour feeds the
apron when the player did not pick one.

**The scenes draw themselves when the shopkeeper is saved.** Saving a
shopkeeper starts a background Blender render of that business's 34
scenes (about 15 seconds) — the student is not sent to the story on the
generic pictures while it runs. Instead the story page shows a short
"Getting your scenes ready…" wait, then opens at scene 1 with the hero
in it. Render status lives in `lunchrush_state/scene_render.json`
(idle / running / done / error, with the character it was drawn for), so
the story never shows the generic set for a shopkeeper whose scenes are
still missing. If Blender is not on the machine, or the render fails,
the wait page says so plainly and the story falls back to the standard
pictures — nothing crashes, nothing blocks. Skipping the shopkeeper
still goes straight to the story on the generic pictures, with no
render and no wait.

## What the end-to-end runs actually showed (Dec 8, 2026, run here)

**Original LunchRush run:** Provision → 3 photos stored (318/315/326 bytes, real PNGs) → 4 orders stored → photo retrieved whole (SHA-256 match) → 2 orders found for Jordan → **rubric 6/6 PASS**. Faults: `orders-in-bucket` → 3/6 → tutor → fix → 6/6; `revoke-read` → 4/6 → tutor → fix → 6/6. Telemetry for the full run: 35 operations, 235.55 ms total local latency, $0.00005920 total simulated cost. One real bug was found and fixed during this run: `fix orders` crashed on a 6-placeholder / 7-column INSERT; it now uses 7 placeholders and was re-run green.

**RPG redesign verification (same day):**

- **New business — Pedal & Wrench bike repair shop** (`venture --preset bikeshop --auto`): story adapts — job photos, repair bookings, in-person channel text, "nothing may go missing" reliability framing, solo IAM scene ("There's no staff yet — it's just you… protecting customer data"). Provision writes a solo IAM policy (owner + app only). Store: 3 job photos (chain/tire/helmet), 4 bookings (Brake repair, Tune-up + new tire, Chain replacement, Wheel true). **Rubric 6/6 PASS** (2 bookings for Priya). Fault round: `orders-in-bucket` → 3/6 → tutor → fix → **6/6**.
- **LunchRush preset** (`venture --preset lunchrush --auto`): byte-identical to the original run — burger/salad/drink (318/315/326 bytes), same 4 orders, **6/6 PASS**. Story adapts the other way: "menu photos" ×5, "rush" ×5, staff-permissions IAM scene.
- **Bakery preset** (Crumb & Crust, cost priority): story surfaces pay-per-use / serverless framing; **rubric 6/6 PASS**.
- **Answers file** (Fern & Frond plant shop, goods, via `venture --answers`): profile saved correctly; scripted story choices consumed in order and the story paused cleanly when answers ran out, flags saved.
- **Regression — no venture at all:** the old flow (`provision` → `store-photos` → `store-orders` → `rubric`) still gives LunchRush defaults and **6/6 PASS**. Stage 2 is not broken.

- **GUI verified the same day (Dec 8, 2026, via curl + CLI):** server
  started on port 8123; `/` 200 with the venture links; `/venture`
  serves all 10 questions (32 radio choices); POST as a new plant shop
  ("Leaf & Light", goods, cost priority, small team) saved the profile
  and redirected to the story; 3 story choices advanced day_one →
  getting_online → first_customer → storage_decision with the text
  adapting ("product photos", never "menu photos"); lab provision →
  store photos → store orders → rubric showed **6/6 PASS** in the
  page; inject `orders-in-bucket` → **3/6** with the tutor question
  shown and a right-keyword answer praised; fix → **6/6** again.
  Port fallback verified: with 8000 occupied, the server took 8001
  and printed it. CLI read the GUI-built state afterwards
  (`rubric` 6/6, `status` shows the Leaf & Light sandbox) — one engine,
  two interfaces, same state. The real Pedal & Wrench profile was
  untouched throughout (all GUI tests ran in a scratch state dir).

- **Scene engine verified the same day (Dec 8, 2026):** the Scene
  Studio template's renderer list matches the story's 34 scene ids
  exactly. `render-scenes` for Pedal & Wrench rendered all 34 in
  **15s** (one Blender 5.2.2 invocation, xvfb-run headless) into
  `assets/scenes/pedal-wrench/` + contact sheet and profile.json in
  `assets/scene-previews/pedal-wrench/`. Viewed: `day_one` shows the
  wheel on the shop sign (hero item) and `catalog_first` shows wheels
  on the display board and table — the bike shop, not food. Honest
  note: `storage_decision` and `rush` match the generic composition —
  the template draws no inventory in those two scenes, so they carry
  no bike shapes (and no food either); the business identity shows
  where the template draws inventory (sign, catalog board, counter,
  shelves). GUI: the instructor page's render button started a render
  for the bakery in the background — status went running → "Done —
  34 scenes … in 12s", and `/images/day_one.png` then served the
  bakery's own picture (hash matches the override, not the generic).
  Test renders were cleaned up afterwards; the Pedal & Wrench set
  stays in the project. Old `/prompts` page now returns 404.

## Rebuild round 2 (Dec 9, 2026) — restructure + all 8 labs

- **Instructor page removed.** The `/instructor` route, its nav/footer links, and every reference to it are gone — the manual render button and the upload form with it. Rendering still happens two ways: automatically, when a shopkeeper is saved (background render + "Getting your scenes ready…" wait page), and manually, with the CLI `python -m lunchrush render-scenes`. The tutor's dead "instructor" branches are gone too.
- **Home is the run overview.** Business, story progress (scene / scenes visited / stages visited), every lab with its live rubric state, terminal drills done, bounties attempted/fixed and the practice ledger, plus the account card — "Your account is this computer — no login yet." No business yet → home points at the Story tab.
- **Story tab holds the business choice.** The `/venture` page is gone from the GUI (the CLI `venture` command still works); the Story tab starts with exactly the three built story lines — Pedal & Wrench, LunchRush, Crumb & Crust Bakery — then the optional shopkeeper step, then the story. The 10-question flow lives in the terminal only.
- **Stages intro makes no lab claims.** The `/stages` page frames each stage as a separate overview of the concepts and problems in that stage; the honest lab-status labels stay on the stage cards.
- **Lab tab = 8 labs, named by concept only.** Boundary, Storage, Compute, Networking, Scaling, IAM, CI/CD, Monitoring, listed in stage order, with no "Stage N" text on the lab index or any lab page. Each lab is its own module under `lunchrush/labs/` (`stage1_boundary.py` … `stage8_investigation.py`) with its own steps, rubric, faults, and tutor questions — no shared generic lab handler, and no lab built on top of the Storage implementation. The Storage lab's content is intact, moved into `stage2_storage.py`. Old `/lab/2` redirects to `/lab/storage`.
- **Verified end to end (Dec 9, 2026, scratch state, live server, 142 checks, 0 failures):** no `/instructor` route (404), `/venture` redirects to `/story`, home shows the run overview with real state, Story offers exactly the 3 lines and plays to the finale, `/stages` intro makes no lab claims, the lab index lists 8 concepts with zero "Stage" text, and **every lab was run through steps → rubric 6/6 → inject fault → rubric drops → fix → rubric 6/6**, with tutor MCQ wrong-then-correct on every fault, on the lab page and in the tutor bubble. Two integration bugs were found and fixed during verification: the lab-page tutor answers and the tutor bubble were reading the active fault from state meta (where only the Storage lab keeps it), so non-Storage labs graded fault questions against the generic set — both now read the fault from the lab's own status. One rubric weakness was fixed too: the Scaling lab's bottleneck-evidence check used a 0.8 threshold on ~0.6 ms write means, which failed a correct student on measurement noise — it is now 0.5 with the reason recorded in the code. Measured Scaling numbers from the run: 1-copy replay 380.6 ms, 3-copy replay 126.4 ms.

## Stage pages, terminal drills, and the Bounty Board (rebuild round 1)

Each stage is now its own page, with two subtabs. **Tutor** asks guided
questions with hints, never the answer. **It's just jargon** explains that
stage's dominant cloud entities and vocabulary in plain language — the
word, what it is, and why it matters:

- Stage 1: client, server, cloud, domain, hosting, static site
- Stage 2: bucket / object storage, database, record
- Stage 3: virtual machine, container, serverless / function, timeout
- Stage 4: name, address, request, service, hop, log, DNS, VPC
- Stage 5: instance, distributor / load balancer, bottleneck, latency
- Stage 6: role, permission, policy, allow / deny, IAM
- Stage 7: build, test, approval gate, deploy, delivery, deployment,
  rollback, CI/CD, pipeline
- Stage 8: observation, conclusion, evidence, metric, telemetry,
  monitoring, logs
- Capstone: trade-off, defence, evidence, weakest point

Every stage page carries the same story scenes as the story itself, in
the approved side-by-side format (picture left, narrative right), plus a
link to that stage's terminal drill and to the Bounty Board.

**Terminal drills** (`/terminal`, one drill per stage + capstone) teach
the real AWS CLI commands for the stage, next to the matching local
sandbox command. The AWS CLI is open-source software under the Apache
License 2.0, so teaching its commands is fine — and nothing here runs
against real AWS: there is no real AWS account, and the sandbox is local,
on this computer. Honest label, enforced in the data: **only Stage 2's
drill is verifiable**, because the terminal's check runs the Storage
rubric — the other seven labs are runnable in the Lab tab, but their
drills stay read-only: read the command, type it, understand it; no
check is pretended to run.

**Bounty Board** (`/bounties`): local H-Metro and out-of-H-Metro
businesses submit anonymous broken-system scenarios — no company names,
people, addresses, or account identifiers anywhere. A student (fixer)
reads the scope document first, accepts it, works inside it, and gets
paid only when the fix is verified. The business pays nothing unless the
fix is verified ("free-unless-fixed"). The platform keeps **15%** and
the fixer gets **85%** (e.g. a $120 reward splits $18.00 platform /
$102.00 fixer). Stage 2 bounties run in the real Stage 2 sandbox and
are verified by the real rubric (6/6 with the fault cleared); bounties
for other stages use an honestly-labelled checklist, self-attested, not
a live verification — those labs are runnable in the Lab tab, but the
board's verify step only covers the Storage sandbox. **Practice only: no real money
moves and no real email is sent.** The practice ledger
(`bounty_ledger.json`) is the payment record, and the notification
record (`bounty_notifications.json`) IS the notification — a record that
the business would be told "Your problem was fixed." Real onboarding,
escrow, and payouts are a later step.

**Legal drafts** live in `docs/legal/` — a Master Services Agreement
draft and a scope-authorization template. They are **DRAFTS**: they need
a lawyer's review before any real use. The protections they sketch are
explicit authorization and safe harbor (CFAA), a waiver / hold-harmless,
limitation of liability and indemnification (fixes as-is, no ongoing
warranties), strict scope enforcement, and E&O / cyber insurance — and
the insurance is a real policy the operator must buy, not something
this project provides.

## Lab images + missing-image prompts

Every lab step now has an image beside it, in the same side-by-side card the Storage lab uses: all 33 lab steps are imaged — 29 reuse an existing story scene that genuinely illustrates the step (for example the Compute lab's "read the comparison" step uses `compute_bill`, and the Scaling lab's rush steps use `rush`, `rush_more_instances`, `rush_bottleneck`, and `rush_fixed`), and the other four were rendered in Blender for real on Dec 9, 2026 (the Monitoring lab's last two steps, `name_the_cause` — the shopkeeper pointing at the tall red bar on the measurement chart with the log open beside it; `investigation_writeup` — the report on the table with the measurements, the evidence list, and the cause; and the CI/CD lab's `rollback` — the shopkeeper taking the new menu down and putting the old menu back on the board, with the old version back on the shelf; and `verify_live` — the shopkeeper at the live shopfront holding the approved change slip, checking that the shop sign matches it), added as new scenes in `lunchrush/scene_studio/scene_renderer.py` in the same 8-bit style as the 34 story scenes; the Bounty Board shows each bounty with its stage's wrong-turn scene, and each lab index card shows its lab's first step image. No lab step is missing an image any more; the 87 tutor-question panels are still prompt-only, written up in `docs/missing-images-prompts.md` (one per wrong option of each new lab's first fault question and first generic question, shown only in the correct-answer feedback, never in the question view). The file follows the same Blender-render format as `docs/blender-render-prompt.md`, with the exact profile-build and render commands and a contact sheet as the return. When the renders come back, the lab steps take `"image"` keys in their lab module and the tutor panels take `"images"` maps on their questions — nothing else needs to change.

The home page lays its run-overview sections out in a two-column card grid on wide screens (Your business beside Your account, Your path beside Your run so far, Labs beside Terminal drills and Bounty Board stacked, Your inventory full width), stacking to one column at 640px and below — same card styling, same wording, just less scrolling.

## Honest limits

- **Simulated cloud.** Latency is real wall-clock time measured on this machine — local latency, not cloud latency. Cost is simulated at illustrative rates, not a real bill. Nothing here touches a real cloud provider.
- **All 8 labs are runnable** in the Lab tab, each its own module with its own rubric, faults, and tutor questions. The narrative covers the full arc — creation → getting online → storage decision → compute → journey → rush → IAM → release → slowdown → capstone — and every stage of it is now a build, not just a story scene. Two honest limits remain on the practice side: terminal drills only verify Stage 2 (the check runs the Storage rubric), and bounty verification only covers the Storage sandbox — other stages' bounties are self-attested checklists.
- **LunchRush is now the default preset, not the only business.** A sandbox with no venture still behaves exactly as before.
- **No pilot data.** No student has run this yet; the rubric checks the system, not learning outcomes.
- **Classroom-grade IAM.** The policy table is a JSON file, not a real identity system. It models the *decisions*, not the security.
- **Tutor is rule-based.** It matches keywords in answers and asks the next question; it does not understand free text the way an LLM would. It never names the fix — that is deliberate.
- **Definitions still `[DRAFT]`** in the Cloud Before Code docs; verify against NIST SP 800-145 / CNCF glossary before classroom use.

## What is real and what is simulated

Every lab, stage page, terminal drill, and bounty says what runs there, in one of three categories:

- **Local implementation** — the work runs on this computer, for real: files, a local database, real measured timing. Nothing is a cloud service.
- **Mixed** — some of the work is real (timings measured on this computer, real database writes) and some is simulated (machines, parallelism, costs).
- **Cloud-service simulation** — the cloud service itself is acted out locally: lookups, timed pauses, and records in local files. Only the latencies are real measurements.

| Lab | Category | Why |
| --- | --- | --- |
| 1 Boundary | Local implementation | The boundary is a JSON record on this computer; the cloud is named, not created, and the cloud-account fault only flips a pretend flag. |
| 2 Storage | Local implementation | The bucket is a folder, the database is a local SQLite file, permissions are a local JSON file; only the costs are simulated. |
| 3 Compute | Mixed | The timings are real measurements of real work, but the machines, containers, functions, cold starts, and costs are simulated. |
| 4 Networking | Cloud-service simulation | No real network is used — names, addresses, and hops are lookups and timed pauses in a local file; only the latencies are real. |
| 5 Scaling | Mixed | The timings and database writes are real, but the distributor and the three copies are simulated: the work runs one copy after another, not in parallel. |
| 6 IAM | Cloud-service simulation | Permissions live in a local JSON file, not a cloud identity service; the attempts never touch a real bucket or database. |
| 7 CI/CD | Cloud-service simulation | The pipeline is a local record, not a real build — no code is compiled, no test runs, nothing deploys; "live" is a word in a local file. |
| 8 Monitoring | Local implementation | The telemetry is real measured timing from this computer's own log — but the "slowdown" is staged, because the log only holds this lab's own small chores, not real customer traffic. |

Terminal drills are cloud-service simulations too: the AWS commands are real syntax, but they are never sent to any cloud — the local sandbox command beside each one is the real one. The Bounty Board is a simulation as well: the six bounties are invented scenarios based on real incident patterns, and only Stage 2 bounties are verified by the real local rubric — the rest are checked against a list and self-attested.

## Layout

```
cloudb4code_next/
├── README.md
├── lunchrush/
│   ├── __init__.py  __main__.py  cli.py
│   ├── state.py  telemetry.py  png.py
│   ├── bucket.py  orders.py  iam.py
│   ├── faults.py  rubric.py  tutor.py  stages.py
│   ├── venture.py  story.py          # RPG onboarding + adaptive narrative
│   ├── inventory.py                   # real inventory (from the venture's own seed data)
│   ├── compute.py  router.py  pipeline.py   # services for the Compute / Networking / CI/CD labs
│   ├── stage_content.py  terminal.py  bounties.py  # stage pages, AWS CLI drills, Bounty Board
│   ├── render_scenes.py               # NEW: bridge — venture -> business profile -> Blender
│   ├── scene_studio/                  # NEW: Scene Studio template (user-supplied scene engine)
│   │   ├── business_profile.py        # venture -> profile.json (inventory -> pixel shapes)
│   │   ├── scene_renderer.py          # Blender script: 34 scenes, 8-bit pixel art
│   │   └── character_creator.py       # RPG shopkeeper builder (saved as character.json)
│   ├── labs/                          # NEW: one module per lab, concept-named, self-contained
│   │   ├── stage1_boundary.py  stage2_storage.py  stage3_compute.py
│   │   ├── stage4_router.py  stage5_rush.py  stage6_iam.py
│   │   └── stage7_pipeline.py  stage8_investigation.py
│   └── web.py                         # NEW: browser GUI, same engine (stdlib http.server)
├── assets/scenes/                     # 34 generic 8-bit images + per-business override folders
├── assets/scene-previews/             # contact sheets + profile.json per rendered business
└── docs/
    ├── story-script.md                # full narrative text, all 34 scenes
    ├── scene-image-prompts.md         # OLD handoff file (chatbot prompts) — no longer used
    ├── stage-2-8-image-prompts.md     # 28 scene prompts, Stages 2–8, for another chatbot
    ├── lab-1-2-image-prompts.md       # Stage 1 + 2 scene prompts + 6 Lab 2 lab-step prompts
    ├── blender-render-prompt.md       # handoff: render all 34 scenes in Blender, no image model
    ├── legal/                         # MSA + scope-authorization drafts (lawyer review required)
    └── stages/
        ├── stage-01.md … stage-08.md  # full lesson packs, each with its runnable lab
        └── capstone.md                # capstone defence brief
```
