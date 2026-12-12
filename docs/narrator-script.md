# CloudB4Code-Next — Walkthrough Video Narrator Script

**Total runtime:** ~2.5 minutes  
**Pace:** conversational, confident. One breath per bullet. Pause naturally at each card change.  
**Tip:** Record one continuous take. The timestamps are guides — if you're slightly over or under on a card, the video still cuts cleanly because hold times have headroom.

---

## How to record

```bash
# 1. Record your voice-over (Audacity, OBS, or any mic → WAV/MP3)
# 2. Mux with the video:
ffmpeg -i walkthrough_video/output.mp4 \
       -i walkthrough_video/narration.wav \
       -c:v copy -c:a aac -shortest \
       walkthrough_video/output_with_audio.mp4
```

---

## Script

---

### [0:00 – 0:06] Card 1 — Cloud Before Code

> "Cloud Before Code started as a simple idea — teach cloud concepts through a business story, with no code, no cloud account, and no install required."

---

### [0:06 – 0:12] Card 2 — The Original Curriculum

> "The original course has eight lessons, all built around LunchRush — a fictional food delivery company. Students learn cloud vocabulary by making the same decisions a real startup would make."

---

### [0:12 – 0:18] Card 3 — How It Works

> "Every lesson follows the same five steps: Story, Explore, Vocabulary, Activity, and Explain It Twice. Three lessons are fully developed, with paper worksheets, diagrams, and decision cards."

---

### [0:18 – 0:24] Card 4 — What Paper Can't Do

> "But paper has a ceiling. A storage worksheet can describe a decision — it can't make one real. Students read about cloud architecture. They never actually build it."

---

### [0:24 – 0:29] Card 5 — The Next Step

> "So we kept the story. We kept the five-step structure. And we replaced every paper artifact with a working piece of software. Each week of the course is now a build stage."

---

### [0:29 – 0:35] Card 6 — Enter CloudB4Code-Next

> "That's CloudB4Code-Next. No fixed example. You build your own business from day one. Pick from three story lines, or answer ten questions and name your own shop."

---

### [0:35 – 0:40] Card 7 — Build Your Business *(shop exterior)*

> "Onboarding is an RPG. In the browser you pick Pedal and Wrench, LunchRush, or Crumb and Crust. In the terminal you answer ten questions about real business concepts — what you sell, who your customers are, what data matters."

---

### [0:40 – 0:44] Card 8 — Your Venture Profile *(catalog scene)*

> "Your answers become a venture dot json file — nine fields that drive everything downstream: business type, catalog kind, order shape, data profile, scale pattern, and more."

---

### [0:44 – 0:48] Card 9 — Adaptive Narrative *(storage decision scene)*

> "That profile adapts the narrative. A food business gets menu photos and rush scenes. A bike shop gets repair bookings. If you prioritise cost, serverless options surface first."

---

### [0:48 – 0:53] Card 10 — The Sandbox *(storage right scene)*

> "The sandbox is pure Python. No cloud account, no cost, no network. You get a simulated object store with a SHA-256 index, a SQLite orders database, an IAM policy table, and real local latency telemetry."

---

### [0:53 – 0:58] Card 11 — Run Your Business *(handoff scene)*

> "Five commands run your whole business. Venture sets up your profile. Provision wires the infrastructure. Store-photos and store-orders populate the data. Rubric checks everything — and you want to see six out of six."

---

### [0:58 – 1:03] Card 12 — Break It *(storage mistake scene)*

> "Now break it. Inject a fault — say, orders stored in the bucket instead of the database. Your rubric drops to three out of six. Inject a permission error and it drops further. The system is visibly broken."

---

### [1:03 – 1:08] Card 13 — The Tutor *(storage explain scene)*

> "When you're stuck, run the tutor. It never gives you the answer. It asks multiple-choice questions in plain language. Pick wrong and it explains why that can't be right. Pick right and it explains why — and why the other options failed. No LLM. Fully deterministic."

---

### [1:08 – 1:13] Card 14 — Browser GUI *(getting online scene)*

> "Everything you just saw in the terminal is also available in a browser. Run one command and you get a local web server on port eight thousand. No JavaScript framework. No external assets. Pure stdlib."

---

### [1:13 – 1:17] Card 15 — Story Tab *(first customer scene)*

> "The Story tab lets you pick your story line and meet your shopkeeper. You see the current scene out of thirty-four, the decisions you've made so far, and the pixel art that matches your business."

---

### [1:17 – 1:21] Card 16 — Lab Tab *(IAM decision scene)*

> "The Lab tab has eight labs — Boundary, Storage, Compute, Networking, Scaling, IAM, CI-CD, and Monitoring. Each one follows the same arc: ease in, build steps, rubric, fault, fix, tutor."

---

### [1:21 – 1:26] Card 17 — 8 Stages *(compute decision scene)*

> "Each lab maps to one of eight build stages. Stage one turns your annotated diagram into a recorded boundary. Stage two turns your storage worksheet into a live bucket and database — it's the only fully runnable stage right now. Stage three turns decision cards into a local function with real cost measurement."

---

### [1:26 – 1:32] Card 18 — 8 Stages Continued *(rush scene)*

> "Stages four through eight continue the pattern. Every network hop gets logged. The scaling bottleneck gets found and replayed. IAM policies get tested. The CI-CD pipeline runs build, test, gate, and deploy. And the final investigation sheet turns telemetry into evidence into root cause."

---

### [1:32 – 1:36] Card 19 — Capstone *(capstone tradeoff scene)*

> "The capstone is a defence. You pick your weakest architectural decision, present the trade-off, and back it with real measured data — not a paper answer."

---

### [1:36 – 1:41] Card 20 — Scene Studio *(day one scene)*

> "The pixel art you've been seeing throughout this video was generated entirely in code. No chatbot, no image model, no prompts. Your venture profile flows into a business profile script, into a JSON file, and then into a Blender scene renderer that produces thirty-four PNGs in about fifteen seconds."

---

### [1:41 – 1:46] Card 21 — Your Shop in Every Scene *(catalog scene)*

> "Every scene reflects your actual business. The bike shop gets a wheel on the sign and repair bookings on the counter. The bakery gets croissants on the shelves. Your shopkeeper character appears in all thirty-four scenes across eight poses."

---

### [1:46 – 1:50] Card 22 — Bounty Board *(rush bottleneck scene)*

> "The Bounty Board gives you extra practice. Anonymous broken-system scenarios from local businesses. Read the scope doc, accept the job, fix it, verify it — and collect eighty-five percent of the simulated payout. Practice only. No real money, no real email."

---

### [1:50 – 1:54] Card 23 — Terminal Drills *(rush fixed scene)*

> "Every stage also has a terminal drill using real AWS CLI syntax, run against the local sandbox. Stage two's drill runs the rubric. Stages three through eight: read it, type it, understand it. The AWS CLI is open source — nothing is sent to real AWS."

---

### [1:54 – 1:58] Card 24 — Honest Limits *(slowdown evidence scene)*

> "Here's what's real and what isn't. Latency is real wall-clock time. Cost is simulated at published rates. No real cloud provider is ever touched. There's no pilot data yet. And the tutor is rule-based — it matches keywords, not meaning."

---

### [1:58 – 2:03] Card 25 — The Final Product *(finale scene)*

> "The CLI and the browser GUI share the same state directory. The whole thing ships in a Docker container. There's a Lambda plus EFS path for serverless deployment. And it has zero third-party dependencies — it runs anywhere Python three point ten or later is available."

---

### [2:03 – 2:08] Card 26 — What 142 Checks Proved *(finale scene)*

> "As of December ninth, twenty twenty-six — one hundred and forty-two checks, zero failures. Every lab: steps pass, rubric hits six of six, fault injection breaks it, fix restores it. The tutor responds correctly to every wrong pick and every right pick. CLI and GUI always agree."

---

### [2:08 – 2:14] Card 27 — Outro

> "Cloud Before Code taught the vocabulary. CloudB4Code-Next makes you build it. Same story. Real sandbox. Your business. The repo is at github dot com slash mrivassnj-svg slash cloudb4code-next."

---

## Tips for recording

| Situation | Fix |
|-----------|-----|
| Running over on a card | Cut the last body-line sentence — it's on screen anyway |
| Running under | Add a half-second pause before moving to the next line |
| Mispronounce "CloudB4Code-Next" | Say "Cloud-B-Four-Code-Next" or "Cloud Before Code Next" — both work |
| Technical terms | Spell out: "SHA-256", "SQLite", "IAM", "CI-CD", "EFS" |
| "venture dot json" | Say it exactly like that — it matches what's on screen |
