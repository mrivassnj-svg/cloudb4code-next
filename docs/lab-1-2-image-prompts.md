# Stage 1 + Stage 2 Image Prompts — 8-bit Pixel Art

Hand this file to the image chatbot. These are the pictures for the demo that matters most: the start of the story (Stage 1), and the storage lesson with its lab (Stage 2), where the student builds for real.

Two kinds of image are in here:

- **Story scenes (11)** — the scenes the student already plays through in Stages 1 and 2. All 11 are **already rendered** and in the app (`assets/scenes/<scene_id>.png`). They are listed here so the set stays consistent if any need re-rendering.

- **Lab-step images (6)** — new pictures the Lab 2 page still needs, one per step of the lab. **None of these is rendered yet** — these are the ones to make.

Stage 1 has no build step in the app — Stage 1 is the student naming their business and playing the first four story scenes. The fifth scene, `first_customer`, is where Stage 2 begins: the first order arrives, and the storage question arrives with it. So there are no Stage 1 lab-step images to make, and none are invented here. The lab-step images below are all Lab 2.

## Shared style (use for every image)

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers
```

Rules that apply to every prompt:

- **No text in the image.** No words, letters, numbers, signs with writing, or price tags with figures — pixel-art generators garble text. Tell the story with objects, people, and composition instead.

- **Same style, every scene.** Keep the style block identical so all the images look like one game, not separate ones.

- **Side view, one clear subject.** Each image should read at a glance on a phone screen: one scene, one focal moment, uncluttered background.

- **Business-neutral.** The prompts say "small shop" so they fit any student's business. If a student's business is a bike shop, the "small shop" can be a bike shop; if it is a bakery, a bakery — same composition, their business.

## Naming rule

Story scenes: file name = scene id + `.png`, saved in `assets/scenes/`. Lab-step images: file name = `lab2-<step>.png`, saved in `assets/scenes/` too. For example the fault image is `assets/scenes/lab2-fault.png`. Do not rename scenes; do not add extra files the app does not expect.

## Part A — Story scenes: Stage 1 (4), already rendered

Stage 1 is where the student names their business and plays the first scenes — getting online, showing what they sell, checking the budget. (The first customer arrives at the start of Stage 2 — see Part B.)

### `day_one` — already rendered as `assets/scenes/day_one.png`

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A small shop owner unlocking the front door of a tiny shop at sunrise, empty shelves inside, a blank hand-painted sign hanging by the door.
```

### `getting_online` — already rendered as `assets/scenes/getting_online.png`

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A small shop with a customer outside looking at a phone, while the owner pins a simple paper sign in the window and a small computer sits on the counter.
```

### `catalog_first` — already rendered as `assets/scenes/catalog_first.png`

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner holding up printed photos of products while a customer studies a display board of pictures on a market stall.
```

### `budget_check` — already rendered as `assets/scenes/budget_check.png`

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner at a wooden table counting a small pile of coins beside a notebook and a glass savings jar, thinking hard.
```

## Part B — Story scenes: Stage 2 (7), already rendered

Stage 2 is the storage decision — photos and order records belong in different places — and the handoff to building it for real. It opens with the first customer arriving, which is what makes the storage question urgent.

### `first_customer` — already rendered as `assets/scenes/first_customer.png`

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A first customer at a shop counter while the owner writes the order down in a paper notebook, a pencil behind the ear.
```

### `storage_decision` — already rendered as `assets/scenes/storage_decision.png`

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. Two piles on a counter: a stack of whole photo prints on one side and a neat card file of order slips on the other, the owner looking between them.
```

### `storage_mistake` — already rendered as `assets/scenes/storage_mistake.png`

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner digging through a messy heap of mixed papers and photos on the floor, a wall clock ticking, looking frustrated.
```

### `storage_explain` — already rendered as `assets/scenes/storage_explain.png`

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A split scene: a wooden shelf holding whole photo prints on the left, a tidy card catalog drawer on the right, a finger pointing at each in turn.
```

### `storage_right` — already rendered as `assets/scenes/storage_right.png`

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A tidy wooden shelf of photo prints beside a neat card catalog, the shop owner smiling and wiping hands on an apron.
```

### `iam_foreshadow` — already rendered as `assets/scenes/iam_foreshadow.png`

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A locked wooden cabinet holding customer files, a ring of different keys on hooks, the owner holding one key and thinking.
```

### `handoff` — already rendered as `assets/scenes/handoff.png`

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner at a workbench with a storage bucket and a ledger, hammer and tools nearby, ready to build.
```

## Part C — Lab-step images: Lab 2 (6), NOT rendered yet — make these

One picture per step of the Lab 2 page, shown beside that step so the student can see what each button does before pressing it. Same style block as the story scenes. The two storage places are always drawn the same way so the student learns to tell them apart: photos live in the big open wooden box (the bucket), order records live in the tidy card catalog drawer (the database).

### `lab2-system.png` — The storage system, ready to build — NOT rendered yet

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. Two labelled storage places side by side on a wooden workbench: on the left a big open wooden box full of whole photo prints, on the right a tidy card catalog drawer full of order slips, a small shop owner standing between them with hands on hips.
```

### `lab2-photos-in.png` — Photos going into the photo box — NOT rendered yet

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner gently placing whole photo prints one by one into a big open wooden box, a small stack of prints waiting beside them, the card catalog drawer closed and untouched.
```

### `lab2-orders-in.png` — Orders going into the order records — NOT rendered yet

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner sliding neat order slips one by one into a tidy card catalog drawer, the wooden box of photo prints sitting closed beside them, a pencil tucked behind the owner's ear.
```

### `lab2-rubric.png` — The checklist being ticked off — NOT rendered yet

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner holding a paper checklist with six little boxes, a pencil ticking the boxes one by one, the wooden box of photos and the card catalog drawer both visible behind them.
```

### `lab2-fault.png` — The fault: orders in the wrong place — NOT rendered yet

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner looking worried at a big open wooden box with order slips mixed in among the photo prints, the card catalog drawer standing empty beside it, a wall clock ticking.
```

### `lab2-fix.png` — The fix: everything back in its place — NOT rendered yet

```
8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner smiling with relief, the wooden box holding only photo prints and the card catalog drawer holding only order slips, a checklist with all six boxes ticked lying on the workbench.
```
