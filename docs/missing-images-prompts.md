# Missing-Images Prompts — Blender renders for the other chatbot

Give this file to the other chatbot, along with the two studio scripts from the project (`lunchrush/scene_studio/business_profile.py` and `lunchrush/scene_studio/scene_renderer.py`). It tells the chatbot exactly which images are still missing, what each one must show, and what to send back. It follows the same format as `docs/blender-render-prompt.md` — read that file first for the worked example and the honest limits.

## The job

Render the 87 missing images as 8-bit pixel art in Blender, in the same style as the 34 story scenes: same shop, same shopkeeper, same warm palette, art drawn at 256x144 and upscaled x5 to 1280x720. Do not use an image model — use Blender and the two scripts. Do not add text, letters, or numbers to any image; the renderer draws no text.

These are NEW scenes. The renderer currently knows only the 34 story scenes, so add each image below as a new scene in `scene_renderer.py`, following the existing scene functions (same Workbench flat shading, same palette snap, same upscale). The scene id for each image is the filename without `.png`.

Two kinds of image, two destinations:

- **Lab-step images (0)** — none left. The last one, `verify_live`, was rendered in Blender and wired in on Dec 9, 2026 (see Part 1).
- **Tutor panels (87)** — one panel per WRONG option of a tutor question, showing what that wrong option claims. Files go in `lunchrush/assets/tutor/<filename>.png`. A panel never illustrates the correct option — the correct option gets no picture. Panels appear only in the correct-answer feedback, beside the explanation of why that option could not be possible.

## The business to render

Fill this in before handing the prompt over (the worked example is verified and renders clean):

- Business name: [FILL IN — e.g. Pedal & Wrench]
- Business type: [FILL IN — e.g. bike repair shop]
- Inventory items, semicolon-separated, with colour words where they matter: [FILL IN — e.g. red road bike; blue helmet; spare tire; tool kit; water bottle; black bike bag]

Worked example that is verified to render: name "Pedal & Wrench", type "bike repair shop", items "red road bike; blue helmet; spare tire; tool kit; water bottle; black bike bag".

## The exact commands

Build the profile from the business (no Blender needed for this step):

```bash
python business_profile.py --name "Pedal & Wrench" --type "bike repair shop" --items "red road bike; blue helmet; spare tire; tool kit; water bottle; black bike bag" --out profile.json
```

Render the new scenes in Blender (one invocation per batch; Blender 5.2.2):

```bash
blender -b -P scene_renderer.py -- --profile profile.json --out <scenes-dir> --previews <previews-dir>
```

To render just one scene while testing, add `--only <scene_id>` (for example `--only verify_live`).

## What must come out

- One PNG per image below, named exactly as listed, 1280x720 each. Lab-step images go in the scenes dir; tutor panels go in the tutor dir (same files, different folder).
- A contact sheet (preview grid) in the previews dir, plus `profile.json` there so the render is reproducible.

## Honest limits (do not "fix" these — they are how the renderer works)

- Business identity shows only where the template draws inventory (shop sign, catalog board, counter, shelves). Scenes with no inventory shapes look generic.
- Every scene uses the same shop, same shopkeeper, same warm palette. The scenes differ in composition and what the shopkeeper is doing, not in setting.
- A tutor panel illustrates the WRONG option it sits beside. It must show what that option claims — the world where that option were true — so the student can see why it cannot be. It must never show the correct answer.

## Part 1 — Lab-step images (0 left)

All four lab steps that had no fitting story scene are now rendered in Blender and wired in, so Part 1 is complete — nothing here is prompt-only any more:

- `name_the_cause` and `investigation_writeup` (Monitoring lab, steps "Name a cause — only after the evidence" and "Write the investigation up") and `rollback` (CI/CD lab, step "Roll a change back") were rendered in Blender and wired in on Dec 9, 2026, and now live in `assets/scenes/` and in `lunchrush/labs/stage8_investigation.py` and `lunchrush/labs/stage7_pipeline.py`.
- `verify_live` (CI/CD lab, step "Check it is really live") was rendered in Blender and wired in on Dec 9, 2026, and now lives in `assets/scenes/verify_live.png` and in `lunchrush/labs/stage7_pipeline.py`. The shopkeeper at the live shopfront, holding the approved change slip, checking that the shop sign matches it — the new menu on the board, the old one put away.

## Part 2 — Tutor panels, Batch A: first question of each fault (66 panels)

One panel per wrong option of the first tutor question for each fault, in the 7 new labs (Boundary, Compute, Networking, Scaling, IAM, CI/CD, Monitoring). The question is quoted so the panel can be checked against it; the correct option is named only so the panel-maker knows which options are wrong — the panels themselves never show the correct answer. Wire-in: once rendered, add an `"images": {<option_index>: "<filename>"}` map to the question dict in the lab module (option index 0 = A, 1 = B, 2 = C, 3 = D), following the pattern already in `lunchrush/tutor.py` for the Storage lab.

### Boundary lab — fault `boundary-missing`, Q1: "The rubric says no boundary is recorded. What is a boundary — what does it separate?" (correct: A)

- `boundary_missing_b_photos.png` — B. "The photos from the orders": one pile where photos and order slips are mixed together — no separation between the two kinds of information.
- `boundary_missing_c_wall.png` — C. "The business from its customers, so customers can never reach it": a shop with its door bricked shut and a customer standing outside, unable to reach the counter.
- `boundary_missing_d_cost.png` — D. "The cheap parts of the system from the expensive parts": a shop split in two — a plain corner and a gold-plated corner with a price tag — cost as the dividing line.

### Boundary lab — fault `boundary-backwards`, Q1: "Who asks for something, and who answers?" (correct: A)

- `boundary_backwards_b_swapped.png` — B. "The app asks, and the customer answers": the app behind the counter holding out an order slip to the customer, and the customer behind the counter answering — the two sides swapped.
- `boundary_backwards_c_bothask.png` — C. "Both ask at the same time": two people on opposite sides of the counter both holding out order slips at once, nobody answering.
- `boundary_backwards_d_nobody.png` — D. "Nobody asks — the boundary decides by itself": an empty counter with the written boundary pinned above it and nobody on either side — the record alone, no asking, no answering.

### Boundary lab — fault `cloud-created`, Q1: "What is wrong with creating the account now?" (correct: A)

- `cloud_created_b_never.png` — B. "Cloud accounts can never be used at all": a cloud in the sky with a red ban sign over it and a locked gate — cloud forbidden forever.
- `cloud_created_c_deleted.png` — C. "The account would delete the business": a shop vanishing into a cloud — the business gone, only an empty plot and a cloud account form left.
- `cloud_created_d_gone.png` — D. "The boundary would disappear": a blank wall where the boundary was written — the record wiped away, nothing left to read.

### Compute lab — fault `timeout-disabled`, Q1: "A slow job runs with no timeout. What stops a job that never finishes?" (correct: A)

- `timeout_disabled_b_bored.png` — B. "The job stops itself when it gets bored": a machine with a job that has fallen asleep at its desk, yawning — the job stopping itself out of boredom.
- `timeout_disabled_c_phone.png` — C. "The customer cancels it from their phone": a customer on the phone pressing a big red stop button, while the machine keeps running behind them, untouched.
- `timeout_disabled_d_bill.png` — D. "The bill stops it — it gets too expensive to continue": a long bill arriving on the counter while the machine keeps running — the bill watching, not stopping.

### Compute lab — fault `bill-surprise`, Q1: "What do you pay for an always-on machine when nobody orders?" (correct: A)

- `bill_surprise_b_free.png` — B. "Nothing — no orders means no cost": an always-on machine with a zero on its meter and no orders — the machine on, the bill blank.
- `bill_surprise_c_laptop.png` — C. "Only the electricity for your own laptop": a laptop on the counter with a tiny plug, the big rented machine behind it ignored — the wrong machine being paid for.
- `bill_surprise_d_half.png` — D. "Half price, because it is idle": an idle machine with its price cut in half on a tag — half price for doing nothing.

### Compute lab — fault `no-comparison`, Q1: "Why is a defence without numbers not enough?" (correct: A)

- `no_comparison_b_long.png` — B. "Numbers make the defence longer": a defence written as one very long scroll of words, with no numbers anywhere on it.
- `no_comparison_c_count.png` — C. "The rubric counts numbers, not words": a checklist counting digits on a page — the rubric as an abacus, counting numbers instead of reading the defence.
- `no_comparison_d_confident.png` — D. "A defence without numbers is still fine if it sounds confident": a shopkeeper standing tall and confident, pointing at an empty chart — confidence with no numbers behind it.

### Networking lab — fault `wrong-name`, Q1: "What does a name have to turn into before the request can travel?" (correct: A)

- `wrong_name_b_name.png` — B. "Another name": one name tag swapped for a different name tag on the same envelope — still no address, nowhere to send it.
- `wrong_name_c_log.png` — C. "A log entry": a logbook with a neat entry written in it, and the envelope still sitting on the counter unsent — the record, not the address.
- `wrong_name_d_enough.png` — D. "Nothing — a name is enough on its own": an envelope with only a name on it, floating in the air with no address, going nowhere.

### Networking lab — fault `hop-not-logged`, Q1: "If an order went missing on its journey, how would you know where it stopped?" (correct: A)

- `hop_not_logged_b_memory.png` — B. "From the order itself — it remembers where it stopped": a burger order slip with a little brain, remembering its own journey — the order as its own witness.
- `hop_not_logged_c_address.png` — C. "From the address — it lists every hop": a single address on a signpost, with the whole journey's stops missing — one place, no hops.
- `hop_not_logged_d_shrug.png` — D. "You would not need to know": a shopkeeper shrugging beside a broken trail of footprints that stops halfway — the missing hop, unexamined.

### Networking lab — fault `misdelivered`, Q1: "Which name was it sent to, and what did that name turn into?" (correct: A)

- `misdelivered_b_unknown.png` — B. "A name nobody knows": an envelope with a name nobody recognises, returned to the counter with a red X — the clean failure, not the misdelivery.
- `misdelivered_c_right.png` — C. "The right name and the right address": an order arriving at the correct counter, the shopkeeper smiling, everything in its right place — the delivery that worked.
- `misdelivered_d_noname.png` — D. "No name at all": a blank envelope with no name on it, wandering between counters — a request with nothing to find its way by.

### Scaling lab — fault `more-instances`, Q1: "What are all the copies waiting on?" (correct: B)

- `more_instances_a_photos.png` — A. "The photos — they are too big to load": giant photos blocking the counter, too big to lift — the photos blamed for the slow rush.
- `more_instances_c_distributor.png` — C. "The distributor — it is too slow to spread the orders": a distributor at a junction, slowly pointing orders one by one while three copies wait idle behind it.
- `more_instances_d_always.png` — D. "Nothing — more copies always clear a rush": three copies standing idle with empty counters, the rush already gone — more copies as a cure-all.

### Scaling lab — fault `blame-photos`, Q1: "What do the measurements say is slow?" (correct: B)

- `blame_photos_a_slow.png` — A. "The photos — they load slowly during the rush": photos loading one by one on a slow line, the orders waiting behind them — the photos as the bottleneck.
- `blame_photos_c_distributor.png` — C. "The distributor — it takes too long to choose a copy": a distributor taking a long time to choose a copy, a queue forming behind it — the choice as the slow step.
- `blame_photos_d_many.png` — D. "The orders themselves — there are simply too many of them": a mountain of twelve order slips burying the counter — the rush as simply too many orders.

### Scaling lab — fault `no-measurement`, Q1: "What is missing?" (correct: A)

- `no_measurement_b_copies.png` — B. "More copies — three is not enough to be sure": a fourth, fifth, sixth copy being added to the row, still with no clock anywhere — more copies instead of numbers.
- `no_measurement_c_bigger.png` — C. "A bigger rush — twelve orders is too few to tell": a much bigger pile of orders, twenty-four slips high, and still no clock — a bigger rush instead of measurements.
- `no_measurement_d_stands.png` — D. "Nothing — the claim stands on its own": a claim written on a sign — "the rush is fixed" — standing alone with no numbers anywhere near it.

### Scaling lab — fault `db-slow`, Q1: "Which part of each order got slower?" (correct: A)

- `db_slow_b_distributor.png` — B. "The distributor — it stopped spreading the orders": a distributor with its arms crossed, sending every order to one copy while the other two stand idle.
- `db_slow_c_photos.png` — C. "The photos — they got bigger": the same photos, now drawn twice as large, blocking the counter — the photos grown, the write unchanged.
- `db_slow_d_work.png` — D. "The order work — three copies made each order slower": three copies each working slowly on one order, the work itself dragging — the job slower, not the write.

### IAM lab — fault `everyone-admin`, Q1: "Which key should the driver not hold?" (correct: A)

- `everyone_admin_b_read.png` — B. "The key that reads the orders": the driver holding an order slip, reading it — the key the job actually needs, taken away.
- `everyone_admin_c_owner.png` — C. "The key the owner holds": the owner with the full ring of keys, responsible for everything — every key at once.
- `everyone_admin_d_none.png` — D. "No key at all — the driver needs nothing": the driver standing empty-handed at the door with orders to deliver and no key to anything.

### IAM lab — fault `deny-crashes`, Q1: "What should 'no' look like?" (correct: A)

- `deny_crashes_b_crash.png` — B. "A crash that stops everything": the whole shop frozen and dark, every counter stopped, after one refused action — a crash, not a no.
- `deny_crashes_c_silence.png` — C. "Silence — nothing happens at all": a person waiting at the counter, no answer, no sign, nothing happening at all — silence instead of a no.
- `deny_crashes_d_yes.png` — D. "A 'yes' this once, to keep things moving": a door opened just this once for someone without the key, the lock left hanging open — a yes disguised as a no.

### IAM lab — fault `policy-drift`, Q1: "Which one is the truth — the written table, or what the sandbox enforces?" (correct: A)

- `policy_drift_b_enforced.png` — B. "What the sandbox enforces — whatever it does is the truth": the sandbox door open to the menu person reaching the database, the written table ignored on the wall behind — whatever the sandbox does, right or wrong.
- `policy_drift_c_guesses.png` — C. "Neither — both are just guesses": two guesses on a board — the table and the policy both marked with question marks, neither trusted.
- `policy_drift_d_newer.png` — D. "Whichever one is newer": a brand-new policy sheet on top of the old written table, the new one stamped "newest" — newer taken for righter.

### CI/CD lab — fault `ship-past-fail`, Q1: "What did the test say?" (correct: A)

- `ship_past_fail_b_passed.png` — B. "The test passed": a test sheet stamped with a big green PASS, the change going live — the passing test.
- `ship_past_fail_c_notest.png` — C. "There was no test at all": an empty pipeline with no test step anywhere — the change rolling straight through with nothing to check it.
- `ship_past_fail_d_built.png` — D. "The test does not matter once a change is built": a built change standing tall on a pedestal, the test sheet crumpled and thrown aside — built, so the test does not matter.

### CI/CD lab — fault `gate-skipped`, Q1: "Who said yes?" (correct: A)

- `gate_skipped_b_tests.png` — B. "The tests said yes, and that is enough": a test sheet saying PASS held up as the approval, the human gate standing empty — tests as the yes.
- `gate_skipped_c_self.png` — C. "The pipeline approved itself": a pipeline stamping its own approval on its own change — the machine approving itself.
- `gate_skipped_d_customer.png` — D. "The customer who asked for the change": a customer asking for a change at the counter, and the change going live on the asking alone — the request as the approval.

### CI/CD lab — fault `no-rollback`, Q1: "What was the old version?" (correct: A)

- `no_rollback_b_newest.png` — B. "The newest version — the bad change itself": the bad change live on the shelf, labelled "newest" — the newest version as the way back.
- `no_rollback_c_unknown.png` — C. "Nobody knows, and nobody can find out": an empty logbook and a shopkeeper with hands out, nothing recorded — the old version lost.
- `no_rollback_d_tests.png` — D. "Whatever version the tests last passed": a test sheet marked PASS pinned where the old version should be — the last passing test standing in for the old version.

### Monitoring lab — fault `blame-app`, Q1: "What did you measure first?" (correct: A)

- `blame_app_b_always.png` — B. "The app is always the cause when ordering is slow": the app blamed by default — a finger pointing at the app before any measurement, every time.
- `blame_app_c_complaint.png` — C. "The customers' complaint is the measurement": an angry customer at the counter, their complaint written large as if it were a number — the complaint as the measurement.
- `blame_app_d_size.png` — D. "The app's size — a bigger app is a slower app": a huge app, oversized and slow-looking, next to a small fast one — size as the cause.

### Monitoring lab — fault `one-metric`, Q1: "What else could explain that one number?" (correct: A)

- `one_metric_b_proof.png` — B. "Nothing — one slow number is proof enough": a single slow number on a board, stamped PROOF — one number as the whole case.
- `one_metric_c_broken.png` — C. "Only a broken app could make one number slow": a broken app, cracked and smoking, as the only possible explanation for one slow number.
- `one_metric_d_wrong.png` — D. "The number itself must be wrong": a measurement crossed out in red, the gauge blamed — the number wrong, not the system.

### Monitoring lab — fault `no-evidence-list`, Q1: "What would settle whether the cause is right?" (correct: A)

- `no_evidence_b_named.png` — B. "Nothing — the cause is already named": a cause written on a sign — "named" — with no measurements anywhere near it.
- `no_evidence_c_repeat.png` — C. "Repeating the same measurement that named the cause": the same measurement taken twice, the same number twice — the same evidence again.
- `no_evidence_d_guess.png` — D. "A new guess about a different cause": a second guess written beside the first, both unmeasured — one guess replaced by another.

## Part 3 — Tutor panels, Batch B: first generic question of each new lab (21 panels)

Same rules as Batch A. These are the reasoning-check questions the tutor asks when the rubric is green. Wire-in is the same: an `"images"` map on the question dict in the lab module.

### Boundary lab — generic Q1: "Why write the boundary down in state instead of just drawing it on paper?" (correct: A)

- `boundary_generic_b_paper.png` — B. "Paper drawings cannot be read by anyone": a paper drawing of the boundary, perfectly readable, pinned on the wall — readable, but only by the person standing in front of it.
- `boundary_generic_c_faster.png` — C. "State files are faster than paper": a race between a paper drawing and a state file — speed as the reason, not readability by the builds.
- `boundary_generic_d_count.png` — D. "The rubric needs something to count": a rubric counting boundary records like beans — counting as the reason to write it down.

### Compute lab — generic Q1: "The same job took longer as serverless on its first run than as always-on. Why?" (correct: A)

- `compute_generic_b_always.png` — B. "Serverless is always slower than always-on": a serverless function always trailing behind an always-on machine, every run, without exception — always slower.
- `compute_generic_c_bigger.png` — C. "The job was bigger the second time": the same job drawn twice as big the second time — a bigger job as the explanation.
- `compute_generic_d_skip.png` — D. "Always-on skips the work": an always-on machine skipping over the work, the job undone — the work skipped.

### Networking lab — generic Q1: "What is the difference between the name of the service and its address?" (correct: A)

- `networking_generic_b_same.png` — B. "They are the same thing, just two words for it": a name tag and an address tag that are identical — two words for the same thing.
- `networking_generic_c_backwards.png` — C. "The name is the address written backwards": an address written backwards on a sign — the name as the reversed address.
- `networking_generic_d_wrong.png` — D. "The address is only needed when the name is wrong": an address kept in a drawer, only taken out when a name fails — the address as a spare.

### Scaling lab — generic Q1: "Adding copies made the rush faster — but not as fast as you hoped. Why not?" (correct: A)

- `scaling_generic_b_one.png` — B. "The distributor only used one copy": a distributor sending every order to one copy while the other copies stand idle — one copy doing all the work.
- `scaling_generic_c_photos.png` — C. "The photos slowed the orders down": photos piled on the counter, slowing the orders behind them — the photos as the brake.
- `scaling_generic_d_many.png` — D. "Twelve orders is too many for any system": twelve order slips burying the counter — too many for any system to handle.

### IAM lab — generic Q1: "Why not just give everyone every key and be done with it?" (correct: A)

- `iam_generic_b_expensive.png` — B. "Because keys are expensive to make": a key with a price tag, expensive to cut — cost as the reason to limit keys.
- `iam_generic_c_cabinet.png` — C. "Because the cabinet only holds four keys": a small cabinet that holds only four keys, full — the cabinet as the limit.
- `iam_generic_d_secrets.png` — D. "Because the owner likes keeping secrets": the owner whispering secrets, keeping keys close — secrecy as the reason.

### CI/CD lab — generic Q1: "A change's test fails. What should happen next?" (correct: A)

- `cicd_generic_b_later.png` — B. "The change goes live and the test is fixed later": a change live on the shelf with its test still broken beside it — live now, fixed later.
- `cicd_generic_c_skip.png` — C. "The test is skipped and the change goes to the gate": the test step jumped over, the change walking straight to the gate — the test skipped.
- `cicd_generic_d_human.png` — D. "The change is approved by a human instead": a human stamping approval on a change whose test failed — the human as a replacement for the test.

### Monitoring lab — generic Q1: "The telemetry shows one operation took much longer than the rest. What can you say from that alone?" (correct: A)

- `monitoring_generic_b_cause.png` — B. "That operation is the cause of the slowdown": the slowest operation on the chart circled in red and labelled CAUSE — one observation as the conclusion.
- `monitoring_generic_c_system.png` — C. "The whole system is slow": the whole shop drawn slow and grey, every part dragging — one slow operation as the whole system.
- `monitoring_generic_d_mistake.png` — D. "The measurement must be a mistake": a measurement crossed out, the gauge blamed — the number as a mistake.

## Audit reconciliation — every gap, and where it went

| Gap | Count | Disposition |
|---|---|---|
| Lab steps, all 8 labs | 33 | 33 wired from existing story scenes and new Blender renders (below); 0 prompt-only |
| Lab steps with no fitting scene | 4 | All rendered in Blender Dec 9, 2026 and wired in: `name_the_cause`, `investigation_writeup`, `rollback`, `verify_live` |
| Tutor panels, new labs, fault Q1s | 66 | Prompt-only (Batch A) |
| Tutor panels, new labs, generic Q1s | 21 | Prompt-only (Batch B) |
| Tutor questions, Q2/Q3 per fault and generic Q2 | 36 | Text-only by design — matches the Storage lab, where Q3s, generic Q2, and all revoke-read questions are text-only |
| Bounty illustrations, 6 seeded bounties | 6 | Wired from existing wrong-turn scenes (below) |
| Bounty illustrations, submitted bounties | — | Default by stage (`STAGE_IMAGE` in `lunchrush/bounties.py`) |
| Lab index thumbnails, 8 labs | 8 | Wired — each card shows its lab's first step image |
| Story chooser (3 preset cards) | 3 | Deliberately text-only — no distinct renders exist per preset, so identical thumbnails would mislead |
| Stage pages, stages page, story page | — | Covered — all 34 scenes already present |
| Terminal drills | — | No image slot by design — drills are command checklists |
| Home dashboard | — | No image slot by design — status dashboard; the story tab carries the scene image |

Lab-step wiring (33 wired; shared scenes noted):

- Boundary: Check the venture → `day_one`; Record the boundary → `getting_online`; Read it back → `catalog_first`.
- Storage (unchanged): Set up the two homes → `storage_decision`; Put things in the right home → `storage_explain`; Check it works → `storage_right`; Break it, then fix it → `handoff`.
- Compute: Register one function → `compute_decision`; Run the same job three ways → `compute_right`; Read the comparison → `compute_bill`; Write your defence → `capstone_tradeoff`.
- Networking: Turn the name into an address → `request_journey`; Send a real order → `request_hops`; Read the hop log → `request_hops` (shared — the hops themselves are the log); Send one to a wrong name → `request_wrong_name`.
- Scaling: Run the rush with one copy → `rush`; Run the rush with three copies → `rush_more_instances`; Name the slow part → `rush_bottleneck`; Write what scaling fixed → `rush_fixed`.
- IAM: Write the permissions table → `iam_decision`; Try reading as each person → `iam_mistake`; Try writing as each person → `iam_mistake` (shared — both steps are "try as each person"); Compare the policy with the table → `iam_right`.
- CI/CD: Run a good change to the gate → `release`; Approve it at the gate → `release_gate`; Check it is really live → `verify_live` (rendered in Blender Dec 9); Run a bad change → `release_fail`; Roll a change back → `rollback`.
- Monitoring: Make sure there is telemetry → `slowdown`; Write three observations → `slowdown_evidence`; List two further evidence items → `slowdown_evidence` (shared — both steps are about the measurements); Name a cause → `name_the_cause` (rendered in Blender Dec 9); Write the investigation up → `investigation_writeup` (rendered in Blender Dec 9).

Bounty wiring (6 wired):

- HOU-0142 (public bucket) → `storage_mistake`; EXT-0207 (runaway bill) → `compute_bill`; HOU-0318 (everyone admin) → `iam_mistake`; EXT-0455 (broken deploy) → `release_fail`; HOU-0521 (slow queries) → `slowdown`; EXT-0630 (site down / DNS) → `request_wrong_name`.

## What to send back

Send back the contact sheet first, then the PNGs. The contact sheet is how the renders get checked image by image — every image in this file must be checkable against its one-line subject above. Batch A first if the whole file is too much for one render run; Batch B after. (The lab-step images are all done — Part 1 is complete.)
