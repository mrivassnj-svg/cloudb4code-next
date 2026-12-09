# Story Script — The Full Narrative (All Lessons)

The complete text of the adaptive RPG narrative in `lunchrush/story.py`, written out so the whole course story can be read end to end. Nothing is summarized away: every scene, every text variant, every choice, and what each choice does.

**Scenes: 34** · **Choices: 59** · **Wrong-turn recovery scenes: 9** (across 7 wrong-turn moments: storage, compute, request, rush, IAM, release, slowdown).

## How to read this

- **Placeholders** are filled from the student's venture profile when the app shows a scene: `{biz_name}` = the business name, `{owner}` = the owner's name, `{media_label}` = what the business's media are called (menu photos / job photos / product photos / cover art), `{order_label}` = what an order is called (order / booking / purchase), `{first_customer}` = the first sample customer, `{channel}` = how customers reach the business, `{business_type}` = food / goods / digital / services.
- **Variants:** a scene can have several versions of its text. The app shows the first variant whose `when` condition matches the venture profile, and falls back to the base text when none matches. All variants are listed here, with their conditions.
- **Choices:** every choice lists its exact wording, its `when` condition when it only appears for some businesses, the flags it sets, and the scene it leads to. A choice with no `when` always appears.
- **↩ Wrong turn:** a recovery scene — the student took a wrong turn and the story loops them back with the lesson, the way the storage mistake already did. No wrong turn ends the story.
- **Stage 2 is the only runnable build.** Stages 1 and 3–8 now have full lesson packs with lab specs in `docs/stages/` (and the capstone has a defence brief in `docs/stages/capstone.md`), but their labs are not built yet — they are story scenes only for now; the text says "in the story" where that matters.

## Scene index

### Stage 1 — What Does Our Online Business Need?

- `day_one` — First morning as the owner; nothing exists yet.
- `getting_online` — Customers need a way to reach the business.
- `catalog_first` — Customers need to see what you offer first.
- `budget_check` — Money is a constraint at every stage.
### Stage 2 — Where Should Our Information Go?

- `first_customer` — The first order arrives; where do you record it?
- `storage_decision` — Two kinds of information; where does each live?
- `storage_mistake` — Wrong turn: everything in one place, and it fails. ↩ wrong turn
- `storage_explain` — The difference between whole files and searchable records.
- `storage_right` — Split storage, plus a hint of what is coming.
- `iam_foreshadow` — Who can change what? The question arrives early.
- `handoff` — Story stops; Stage 2 is built for real.
### Stage 3 — How Will Our Application Run?

- `compute_decision` — Three ways to run the app; which fits?
- `compute_bill` — Wrong turn: the always-on machine's shocking bill. ↩ wrong turn
- `compute_right` — The compute choice is made; it is a trade-off.
### Stage 4 — How Does an Order Travel?

- `request_journey` — An order travels: name, address, service.
- `request_wrong_name` — Wrong turn: a guessed name fails cleanly. ↩ wrong turn
- `request_hops` — Watch the order travel hop by hop, logged.
### Stage 5 — What Happens During the Lunch Rush?

- `rush` — Orders arrive faster than one copy can handle.
- `rush_bottleneck` — Adding copies stops helping; name the bottleneck.
- `rush_more_instances` — Wrong turn: more copies of the fast part. ↩ wrong turn
- `rush_wrong_guess` — Wrong turn: blaming the photos. ↩ wrong turn
- `rush_fixed` — The database is the bottleneck; fix the slow part.
### Stage 6 — Who Can Change What?

- `iam_decision` — Write down who can do what.
- `iam_mistake` — Wrong turn: everyone can touch everything. ↩ wrong turn
- `iam_right` — Permissions as an enforced list, with a record.
### Stage 7 — How Do We Release an Update?

- `release` — A change is ready; the test fails. Ship or fix?
- `release_fail` — Wrong turn: shipping past a failing test. ↩ wrong turn
- `release_gate` — Delivery stops at a human gate; deployment does not.
### Stage 8 — Why Are Orders Slow?

- `slowdown` — Customers report slow ordering; what do you check first?
- `slowdown_wrong_guess` — Wrong turn: blaming the app without evidence. ↩ wrong turn
- `slowdown_evidence` — The measurements name one slow step.
- `slowdown_wrong_cause` — Wrong turn: an answer that ignores the evidence. ↩ wrong turn
### Capstone — Defend the Architecture

- `capstone_tradeoff` — Defend the whole architecture as a trade-off.
- `finale` — The whole story, week by week, build stage by build stage.

## Stage 1 — What Does Our Online Business Need?

### `day_one` — First morning as the owner; nothing exists yet.

**Text (base):**

> It's your first morning as the owner of {biz_name}. The doors aren't open yet, the {media_label} aren't anywhere customers can see them, and nobody can reach you. {owner}, what do you do first?

**Choices:**

1. “Set up a way for customers to reach me” — sets {"first_move": "reach"} → `getting_online`
2. “Figure out what customers will actually see first” — sets {"first_move": "catalog"} → `catalog_first`
3. “Work out what this is going to cost me” — sets {"first_move": "budget"} → `budget_check`

### `getting_online` — Customers need a way to reach the business.

**Text (base):**

> Your customers need a way to reach {biz_name}. Right now there isn't one.

**Variant** (when channel = in_person):

> Most of your customers walk in through the door — but they still check you out before they come. They ask friends, they look at a map, they want to know you're real before they travel. Your business needs to exist somewhere people can find it, even if the sale happens face to face.

**Variant** (when channel = website):

> Your customers find you on the internet, so your business has to live there too: a page they can open, {media_label} they can look at, and a way to place their {order_label}. None of that exists yet — right now {biz_name} is just a name in your head.

**Variant** (when channel = app):

> Your customers expect an app: something on their phone that shows {media_label}, takes {order_label}s, and tells them when it's ready. An app is a whole system behind one small screen — and you have to build that system piece by piece.

**Variant** (when channel = phone):

> Your customers call you. That sounds simple — until three people ring at once, one wants a price, one wants to change their {order_label}, and you have no record of any of it. The phone works, but it remembers nothing.

**Choices:**

1. “Put up something simple customers can find” — sets {"reach": "simple"} → `first_customer`
2. “Take orders by hand for now and sort the system out later” — sets {"reach": "manual"} → `first_customer`

### `catalog_first` — Customers need to see what you offer first.

**Text (base):**

> Customers need to see what you offer before they buy it.

**Variant** (when business_type = food):

> Before anyone orders, they want to see the food: the {media_label} are what sell it. A customer who can't see the special won't order the special. Those photos have to live somewhere customers can load them — and somewhere you can find them again.

**Variant** (when business_type = goods):

> Before anyone buys, they want to see the product: the {media_label} are what sell it. A customer who can't see what they're buying won't buy it. Those photos have to live somewhere customers can load them — and somewhere you can find them again.

**Variant** (when business_type = digital):

> Before anyone buys, they want a preview: the {media_label} are what sell it. A customer who can't see what they're getting won't pay for it. Those files have to live somewhere customers can load them — and somewhere you can find them again.

**Variant** (when business_type = services):

> Before anyone books, they want proof of the work: the {media_label} are what sell it. A customer who can't see the quality won't book the job. Those photos have to live somewhere customers can load them — and somewhere you can find them again.

**Choices:**

1. “Get the photos where customers can see them” — sets {"catalog": "shown"} → `first_customer`

### `budget_check` — Money is a constraint at every stage.

**Text (base):**

> Money is a constraint. Keep it in mind at every stage.

**Variant** (when budget = low):

> Your budget is almost nothing, so every choice from here on is a cost choice: what can you build for free, what can wait, and what would you pay for only when it earns its keep? Keep that question in your pocket — it comes back at every stage.

**Variant** (when budget = modest):

> You have a modest amount each month. Enough to run something real, not enough to waste. Every choice from here on is a trade-off: what is worth paying for, and what is just habit?

**Variant** (when budget = reliable):

> You will pay for reliability: it has to work, every time. That is a real budget — but it only helps if you spend it on the parts that actually break, not on the parts that look impressive.

**Choices:**

1. “Spend where it matters, starting with getting found” — sets {"budget_mindset": "careful"} → `first_customer`

## Stage 2 — Where Should Our Information Go?

### `first_customer` — The first order arrives; where do you record it?

**Text (base):**

> Your first customer arrives. You need to record the {order_label}.

**Variant** (when order_shape = booking):

> Your first customer arrives — {first_customer}. They want to book a time, not buy a basket: each {order_label} is a slot in your day, and if you lose it, that hour is gone. You write it down... somewhere. Where exactly?

**Variant** (when order_shape = many):

> Your first customer arrives — {first_customer}. They want several things at once, in one {order_label}. You write it down... somewhere. Where exactly? And when they come back tomorrow and ask what they ordered, will you be able to tell them?

**Variant** (when order_shape = single):

> Your first customer arrives — {first_customer}. One item, one {order_label}, simple. You write it down... somewhere. Where exactly? And when the tenth customer arrives, will you still find the first one's order?

**Choices:**

1. “Write it on paper — quick and easy” — sets {"record": "paper"} → `storage_decision`
2. “Put it in a list I can search later” — sets {"record": "searchable"} → `storage_decision`

### `storage_decision` — Two kinds of information; where does each live?

**Text (base):**

> You have two kinds of information. Where do you keep each?

**Variant** (when business_type = food):

> A week in, you have two kinds of information and they are not the same thing. The {media_label} — whole files customers load to look at. And the {order_label} records — who ordered what, when, for how much — which you need to search, sort, and update. Where do you keep each?

**Variant** (when business_type = services):

> A week in, you have two kinds of information and they are not the same thing. The {media_label} — whole files that prove the work. And the {order_label} records — who booked what, when, for how much — which you need to search, sort, and update. Where do you keep each?

**Variant** (when business_type = digital):

> A week in, you have two kinds of information and they are not the same thing. The {media_label} — whole files customers download. And the {order_label} records — who bought what, when, for how much — which you need to search, sort, and update. Where do you keep each?

**Variant** (when business_type = goods):

> A week in, you have two kinds of information and they are not the same thing. The {media_label} — whole files customers look at before they buy. And the {order_label} records — who bought what, when, for how much — which you need to search, sort, and update. Where do you keep each?

**Choices:**

1. “Everything in one place — simpler that way” — sets {"storage_choice": "one_place"} → `storage_mistake`
2. “Photos in one place, records in another — they do different jobs” — sets {"storage_choice": "split"} → `storage_right`
3. “Wait — what is the actual difference between the two?” — sets {"storage_choice": "asked"} → `storage_explain`

### `storage_mistake` — Wrong turn: everything in one place, and it fails. ↩ **Wrong turn — recovery scene.**

**Text (base):**

> You put everything in one place. A week later {first_customer} asks what they ordered last Tuesday — and you can't find it. The files are all there, but you can't search inside them, can't sort them by date, can't update one line without replacing the whole thing. One place felt simple. It wasn't — it was just hidden work.

**Choices:**

1. “Do it the other way — split them” — sets {"storage_choice": "split_after_mistake"} → `storage_right`

### `storage_explain` — The difference between whole files and searchable records.

**Text (base):**

> Whole files and searchable records are different jobs.

**Variant** (when business_type = food):

> Here's the difference, in your own business. A menu photo is a whole file: you store it, you load it, done. An {order_label} record is structured: you need to find all orders from one customer, or all orders between noon and one, or change one order's status without touching the rest. Whole files belong in object storage. Searchable records belong in a database. Different jobs, different tools.

**Variant** (when business_type = services):

> Here's the difference, in your own business. A job photo is a whole file: you store it, you load it, done. A {order_label} record is structured: you need to find all bookings for one customer, or all bookings on one day, or change one booking's status without touching the rest. Whole files belong in object storage. Searchable records belong in a database. Different jobs, different tools.

**Variant** (when business_type = digital):

> Here's the difference, in your own business. Cover art is a whole file: you store it, a customer downloads it, done. An {order_label} record is structured: you need to find all purchases by one customer, or all sales in a month, or refund one purchase without touching the rest. Whole files belong in object storage. Searchable records belong in a database. Different jobs, different tools.

**Variant** (when business_type = goods):

> Here's the difference, in your own business. A product photo is a whole file: you store it, a customer loads it, done. An {order_label} record is structured: you need to find all orders from one customer, or all orders in a week, or change one order's status without touching the rest. Whole files belong in object storage. Searchable records belong in a database. Different jobs, different tools.

**Choices:**

1. “Got it — split them” — sets {"storage_choice": "split_after_ask"} → `storage_right`

### `storage_right` — Split storage, plus a hint of what is coming.

**Text (base):**

> Right. {media_label} in object storage, {order_label} records in a database.

**Variant** (when scale_pattern = spiky AND priority = cost):

> Right. {media_label} in object storage, {order_label} records in a database. And two things to remember for later. First: when the rush hits, everything arrives at once — you'll need to handle that spike without the system falling over. Second: your budget is tight, so when you choose how the app runs, pay-per-use — only paying when code actually runs — is worth a hard look before anything that charges you while it idles.

**Variant** (when scale_pattern = spiky):

> Right. {media_label} in object storage, {order_label} records in a database. And one thing to remember for later: when the rush hits, everything arrives at once. Quiet morning, slammed afternoon — you'll need to handle that spike without the system falling over. That's a whole stage of its own.

**Variant** (when priority = cost):

> Right. {media_label} in object storage, {order_label} records in a database. And one thing to remember for later: your budget is tight, so when you choose how the app runs, pay-per-use — only paying when code actually runs — is worth a hard look before anything that charges you while it idles.

**Variant** (when priority = privacy):

> Right. {media_label} in object storage, {order_label} records in a database. And one thing to remember for later: those records hold your customers' details. Who gets to see them — and who gets to change them — is a decision you'll have to make deliberately, not by accident.

**Variant** (when priority = reliability):

> Right. {media_label} in object storage, {order_label} records in a database. And one thing to remember for later: you said nothing may go missing. That means the records have to survive a bad day — a crash, a mistake, a wrong click — and still be there.

**Variant** (when priority = speed):

> Right. {media_label} in object storage, {order_label} records in a database. And one thing to remember for later: you said customers should never wait. That means the slow part of the system — not the fast part — is what decides how it feels.

**Choices:**

1. “What about who can change what?” — sets {"asked_iam": true} → `iam_foreshadow`
2. “Let's build it for real now” — sets {"asked_iam": false} → `handoff`

### `iam_foreshadow` — Who can change what? The question arrives early.

**Text (base):**

> Who can change what? That question is coming.

**Variant** (when team = solo):

> There's no staff yet — it's just you. But those records hold your customers' names, addresses, and payment details, and they are in your hands now. The question isn't who on your team can change a price. It's: what happens if the wrong person — or the wrong piece of code — gets in? Protecting customer data is your job even when you're the only one here.

**Variant** (when team = small):

> You have a small team and everyone does a bit of everything — which means everyone can touch everything, including the prices and the customer records. Sooner or later someone changes something they shouldn't have. Who should be allowed to do what — and how will you know when it happens?

**Variant** (when team = roles):

> Your staff have different jobs, so they need different access. The person who writes the menu should not be able to see financial records; the person who delivers should not be able to change prices. Sooner or later someone changes something they shouldn't have — who should be allowed to do what?

**Choices:**

1. “Let's build it for real now” — sets nothing → `handoff`

### `handoff` — Story stops; Stage 2 is built for real.

**Text (base):**

> That's the story so far — and now it stops being a story. Everything you just decided, you now build for real in Stage 2: provision a bucket and a database for {biz_name}, store your {media_label}, store your {order_label} records, and prove with the rubric that each kind of data is in the right place. Then break it, diagnose it, and fix it — that's the lab. But the story doesn't end there. Stage 2 is the first build step, not the whole course — and the next question is already waiting: now that the data has a home, how will the app itself run?

**Choices:**

1. “Keep going — how does the app run?” — sets nothing → `compute_decision`

## Stage 3 — How Will Our Application Run?

### `compute_decision` — Three ways to run the app; which fits?

**Text (base):**

> The app has to run somewhere, and in the story there are three ways to do it: a machine that stays on all day, code that runs only when a customer asks — pay-per-use — and a container, a box that holds your code and can move from machine to machine. Which one fits {biz_name}?

**Variant** (when priority = cost AND budget = low):

> The app has to run somewhere, and in the story there are three ways to do it. One: a machine that stays on all day — you pay for every hour, even the quiet ones. Two: code that runs only when a customer asks — you pay only when it actually runs, which the story calls pay-per-use. Three: a container, a box that holds your code and can move from machine to machine. Your budget is almost nothing, so the pay-per-use idea goes first: why pay for hours when nobody ordered anything?

**Variant** (when priority = cost):

> The app has to run somewhere, and in the story there are three ways to do it: a machine that stays on all day, code that runs only when a customer asks — pay-per-use, you pay only when it actually runs — and a container, a box that holds your code and can move from machine to machine. Your budget is tight, so the pay-per-use idea goes first.

**Variant** (when priority = speed):

> The app has to run somewhere, and in the story there are three ways to do it: a machine that stays on all day, code that runs only when a customer asks — pay-per-use — and a container, a box that holds your code and can move from machine to machine. You said customers should never wait, so the always-on machine goes first: ready the second someone asks. But always ready has a price — it charges you while it waits, too.

**Variant** (when priority = reliability):

> The app has to run somewhere, and in the story there are three ways to do it: a machine that stays on all day, code that runs only when a customer asks — pay-per-use — and a container, a box that holds your code and can move from machine to machine. You said nothing may go missing, so the first idea is a setup that restarts itself if something crashes — if one copy of the app falls over, another one is already standing.

**Variant** (when priority = privacy):

> The app has to run somewhere, and in the story there are three ways to do it: a machine that stays on all day, code that runs only when a customer asks — pay-per-use — and a container, a box that holds your code and can move from machine to machine. You said customer details stay protected, so the first idea is keeping the code and the data in one place you control — nothing about your customers travels somewhere you can't see.

**Choices:**

1. “Pay only when the code actually runs” — sets {"compute": "pay_per_use"} → `compute_right`
2. “Keep a machine running all day, ready instantly” *(only when budget = low)* — sets {"compute": "always_on"} → `compute_bill`
3. “Keep a machine running all day, ready instantly” *(only when budget in [modest, reliable])* — sets {"compute": "always_on"} → `compute_right`
4. “A setup that restarts itself if something crashes” — sets {"compute": "self_healing"} → `compute_right`
5. “Keep the code and the data in one place I control” — sets {"compute": "one_place"} → `compute_right`

### `compute_bill` — Wrong turn: the always-on machine's shocking bill. ↩ **Wrong turn — recovery scene.**

**Text (base):**

> A week later the bill arrives, and in the story it's a shock. The machine ran all day and all night — through the quiet hours, through the night, through the hours when nobody ordered a thing — and you paid for every one of those hours. It wasn't the price of one hour that hurt. It was paying for hours nobody used. Your budget was almost nothing, and the machine didn't care.

**Choices:**

1. “Switch to pay-per-use — pay only when the code actually runs” — sets {"compute": "pay_per_use_after_bill"} → `compute_right`

### `compute_right` — The compute choice is made; it is a trade-off.

**Text (base):**

> Right. In the story, {biz_name}'s app now runs the way you chose — and the choice isn't free or perfect, it's a trade-off: what you pay for, what you wait for, what survives a bad day. That trade-off thinking is the whole of this stage. The app runs. Now the next question: when a customer places their {order_label}, how does it find the app at all?

**Choices:**

1. “Follow an order — how does it travel?” — sets nothing → `request_journey`

## Stage 4 — How Does an Order Travel?

### `request_journey` — An order travels: name, address, service.

**Text (base):**

> A customer places their {order_label}. In the story, that {order_label} has to travel: first it needs a name — the name of your ordering service — then that name has to turn into an address, then the {order_label} has to arrive at the service that handles it. Every hop is written down in a log.

**Variant** (when channel = website):

> A customer opens your website and places their {order_label}. In the story, that {order_label} has to travel: first it needs a name — the name of your ordering service — then that name has to turn into an address, then the {order_label} has to arrive at the service that handles it. Every hop is written down in a log, so if something goes wrong you can see exactly where the journey stopped.

**Variant** (when channel = app):

> A customer taps your app and places their {order_label}. In the story, that {order_label} has to travel: first it needs a name — the name of your ordering service — then that name has to turn into an address, then the {order_label} has to arrive at the service that handles it. Every hop is written down in a log, so if something goes wrong you can see exactly where the journey stopped.

**Variant** (when channel = phone):

> A customer phones in their {order_label}. In the story, that {order_label} still has to travel: first it needs a name — the name of your ordering service — then that name has to turn into an address, then the {order_label} has to arrive at the service that handles it. Every hop is written down in a log, so if something goes wrong you can see exactly where the journey stopped.

**Variant** (when channel = in_person):

> A customer walks in and places their {order_label} at the counter. In the story, that {order_label} still has to travel: first it needs a name — the name of your ordering service — then that name has to turn into an address, then the {order_label} has to arrive at the service that handles it. Every hop is written down in a log, so if something goes wrong you can see exactly where the journey stopped.

**Choices:**

1. “Send the order to the ordering service” — sets {"journey": "correct_name"} → `request_hops`
2. “Type a name from memory and send it there” — sets {"journey": "guessed_name"} → `request_wrong_name`
3. “Check the name against the list first, then send it” — sets {"journey": "checked_name"} → `request_hops`

### `request_wrong_name` — Wrong turn: a guessed name fails cleanly. ↩ **Wrong turn — recovery scene.**

**Text (base):**

> The name you typed isn't a service anyone knows. In the story, the request fails cleanly: nothing breaks, nothing is lost, no {order_label} goes to the wrong place — the system simply says it doesn't know that name, and the {order_label} goes nowhere. A clean failure is good news: it means the system checked before it acted.

**Choices:**

1. “Check the name and send it again” — sets {"journey": "corrected_name"} → `request_hops`

### `request_hops` — Watch the order travel hop by hop, logged.

**Text (base):**

> Watch the {order_label} travel, in the story. First the name: {biz_name}'s ordering service. Then the name turns into an address — the place the service actually lives. Then the {order_label} arrives, and the service answers: got it. Every hop is written in the log — name, address, answer — so if one ever goes missing, you don't guess where it stopped. You read the log.

**Choices:**

1. “The orders arrive. Now what happens when they all arrive at once?” — sets nothing → `rush`

## Stage 5 — What Happens During the Lunch Rush?

### `rush` — Orders arrive faster than one copy can handle.

**Text (base):**

> Then the {order_label}s arrive faster than one copy of the app can handle them. What do you do?

**Variant** (when scale_pattern = spiky):

> Then the rush hits — all at once. Quiet morning, and then every customer arrives in the same hour, and the {order_label}s pile up faster than one copy of the app can handle them. This is the spike you knew was coming. What do you do?

**Variant** (when scale_pattern = steady):

> Then growth creeps up on you. A few more customers every week, and one day the {order_label}s arrive faster than one copy of the app can handle them. Nothing dramatic — just more, until more is too much. What do you do?

**Variant** (when scale_pattern = small):

> Then a quiet day turns busy without warning. One customer tells a friend, the friend tells two more, and suddenly the {order_label}s arrive faster than one copy of the app can handle them. Small doesn't mean safe from a rush. What do you do?

**Choices:**

1. “Add more copies of the app to share the load” — sets {"rush_response": "more_instances"} → `rush_bottleneck`
2. “Let the orders wait in line and catch up when it quiets down” — sets {"rush_response": "queue"} → `rush_bottleneck`

### `rush_bottleneck` — Adding copies stops helping; name the bottleneck.

**Text (base):**

> More copies helped — at first. The line got shorter, the waiting got better. Then it stopped helping. You add copies and nothing changes: the {order_label}s still crawl at the busiest moment. Adding more of the app isn't fixing it anymore, which means the slow part isn't the app. So what is it? Name the bottleneck — the one part everything has to pass through.

**Choices:**

1. “The database — every order has to be written there, and it's the one thing we never copied” — sets {"bottleneck": "database"} → `rush_fixed`
2. “Add even more copies of the app” — sets {"bottleneck": "more_instances"} → `rush_more_instances`
3. “The media files are too big to load” — sets {"bottleneck": "media"} → `rush_wrong_guess`

### `rush_more_instances` — Wrong turn: more copies of the fast part. ↩ **Wrong turn — recovery scene.**

**Text (base):**

> You add more copies, and the {order_label}s still crawl. Of course they do: ten copies of the app all waiting on the same one place to write the records is still one place. More copies of the fast part never fixes the slow part. Stop adding. Look at what's actually slow.

**Choices:**

1. “Stop — look at what's actually slow” — sets nothing → `rush_bottleneck`

### `rush_wrong_guess` — Wrong turn: blaming the photos. ↩ **Wrong turn — recovery scene.**

**Text (base):**

> You check the {media_label}. They load fine — a customer looking at a photo isn't what's slow. The slow part is the {order_label}s themselves, and every one of them has to be written down somewhere before the customer gets an answer. That's the part to look at.

**Choices:**

1. “Look at where the orders get written” — sets nothing → `rush_bottleneck`

### `rush_fixed` — The database is the bottleneck; fix the slow part.

**Text (base):**

> That's it. Every {order_label} has to be written in the database, and there is only one of it — so while the app can have ten copies, the records still queue up at one door. Adding instances helped until the database became the bottleneck, and no number of app copies fixes that. In the story, that's the lesson of the rush: scaling the fast part only works until you meet the slow part — and then you have to fix the slow part itself.

**Choices:**

1. “The rush is handled. Who can change what around here?” — sets nothing → `iam_decision`

## Stage 6 — Who Can Change What?

### `iam_decision` — Write down who can do what.

**Text (base):**

> Who can change what? That question is coming.

**Variant** (when team = solo):

> It's still just you — but the question from the start of the story is back, and it's bigger now. Those records hold your customers' names, addresses, and payment details. The app can read them, you can read them — but what happens when a piece of code you didn't write carefully gets in? Or when you hire your first helper? Who can do what — and how will you know when it happens?

**Variant** (when team = small):

> Your small team all does a bit of everything — which means everyone can touch everything, including the prices and the customer records. Sooner or later someone changes something they shouldn't have, and nobody will know who. Who should be allowed to do what — and how will you know when it happens?

**Variant** (when team = roles):

> Your staff have different jobs, so they need different access. The person who writes the menu should not be able to see financial records; the person who delivers should not be able to change prices. Sooner or later someone changes something they shouldn't have — who should be allowed to do what, and how will you know when it happens?

**Choices:**

1. “Write down who can do what — a permissions list the system enforces” — sets {"iam": "permissions_list"} → `iam_right`
2. “Let everyone touch everything — we're all trusted here” — sets {"iam": "everyone_everything"} → `iam_mistake`
3. “Only I can change prices; everyone else takes orders” *(only when team in [small, roles])* — sets {"iam": "owner_prices"} → `iam_right`

### `iam_mistake` — Wrong turn: everyone can touch everything. ↩ **Wrong turn — recovery scene.**

**Text (base):**

> A week later, a price is wrong. Nobody meant to change it — someone was updating the menu and the price field was right there, open to everyone, so it got changed by accident. And while you look into it, you realise something worse: everyone on the team could also see your customers' details — names, addresses, payment records — because nothing said they couldn't. Trust isn't a permission system. A promise doesn't stop a wrong click.

**Choices:**

1. “Write the permissions as code — a list the system enforces, not a promise” — sets {"iam": "permissions_after_mistake"} → `iam_right`

### `iam_right` — Permissions as an enforced list, with a record.

**Text (base):**

> Right. In the story, the permissions are written down as a list the system enforces: who can read the customer records, who can change a price, who can only take {order_label}s — and every change is recorded, so you know who did what. The owner can do everything; everyone else can do exactly their job and nothing more. That's the stage: who can change what, decided on purpose, not by accident.

**Choices:**

1. “The system is protected. Time to change it — carefully.” — sets nothing → `release`

## Stage 7 — How Do We Release an Update?

### `release` — A change is ready; the test fails. Ship or fix?

**Text (base):**

> A change is ready: a new item on the menu, a better ordering page — something your customers will see. Before it goes live, the story runs a test: does the change actually work? And the test fails. The change is broken in a way customers would notice. What do you do?

**Choices:**

1. “Fix the test first — find out what's actually broken” — sets {"release_choice": "fix_first"} → `release_gate`
2. “Ship it anyway — customers are waiting” — sets {"release_choice": "ship_anyway"} → `release_fail`

### `release_fail` — Wrong turn: shipping past a failing test. ↩ **Wrong turn — recovery scene.**

**Text (base):**

> The broken change goes live, and customers see it at once: the new page doesn't work, and the {order_label}s behind it don't go through. Now you're fixing it in front of everyone, with customers waiting. So you roll it back — take the broken change back out — and the old version comes back. The system is whole again, but the lesson is plain: a failing test was trying to tell you something, and shipping anyway didn't save time. It spent it.

**Choices:**

1. “Roll it back, then fix the test properly” — sets {"release_choice": "rolled_back"} → `release_gate`

### `release_gate` — Delivery stops at a human gate; deployment does not.

**Text (base):**

> The test is fixed, the change works — and now the story shows you the last fork in this stage, and it matters. Delivery means the change travels as far as the gate and stops: a person looks at it and approves it before it goes live. Deployment means it goes live automatically once the tests pass — no person in the way. Both are honest ways to release; they are not the same thing. Delivery stops at a human approval gate. Deployment goes automatically after tests pass. Which one is {biz_name}?

**Choices:**

1. “Delivery — a person approves before it goes live” — sets {"release": "delivery"} → `slowdown`
2. “Deployment — it goes live automatically once the tests pass” — sets {"release": "deployment"} → `slowdown`

## Stage 8 — Why Are Orders Slow?

### `slowdown` — Customers report slow ordering; what do you check first?

**Text (base):**

> Customers start reporting slow ordering. The {order_label}s take too long, and the complaints all sound the same — but complaints are not evidence. Something is slow, and you don't know what yet. What do you do first?

**Choices:**

1. “Look at the measurements the system already recorded” — sets {"slowdown_first": "telemetry"} → `slowdown_evidence`
2. “Blame the app right away — it must be the code” — sets {"slowdown_first": "blame_app"} → `slowdown_wrong_guess`

### `slowdown_wrong_guess` — Wrong turn: blaming the app without evidence. ↩ **Wrong turn — recovery scene.**

**Text (base):**

> You open the app code and read it line by line. The code is fine — it was fine yesterday, and nothing about it changed. You checked the wrong thing, and while you were reading code, the real cause kept slowing customers down. A guess is not evidence. Blaming the app felt certain, and it was wrong.

**Choices:**

1. “Go back and look at the measurements first” — sets nothing → `slowdown_evidence`

### `slowdown_evidence` — The measurements name one slow step.

**Text (base):**

> In the story, the measurements are already there — the system writes down how long each step takes, every time. You read them, and they point somewhere specific: the longest wait is at the step where the {order_label} is recorded — the database write. Not the app, not the photos, not the customers. The evidence names one step. Now you name the cause — from the evidence, not from a guess.

**Choices:**

1. “The database write is the slow step — that's what the measurements show” — sets {"slowdown_cause": "database"} → `capstone_tradeoff`
2. “The customers' connection must be slow” — sets {"slowdown_cause": "customer_connection"} → `slowdown_wrong_cause`
3. “The media files are too big to load” — sets {"slowdown_cause": "media"} → `slowdown_wrong_cause`

### `slowdown_wrong_cause` — Wrong turn: an answer that ignores the evidence. ↩ **Wrong turn — recovery scene.**

**Text (base):**

> That doesn't match the measurements. The measurements say the wait is inside your system, at the step where the {order_label} is recorded — not on the customer's side, and not in the {media_label}. An answer that ignores the evidence is just a guess wearing better clothes. Read the measurements again, and name what they actually show.

**Choices:**

1. “Name the cause from the evidence” — sets nothing → `slowdown_evidence`

## Capstone — Defend the Architecture

### `capstone_tradeoff` — Defend the whole architecture as a trade-off.

**Text (base):**

> Last question, and it's the whole course in one. {owner}, defend {biz_name}'s final architecture — the way the app runs, where the data lives, who can change what, how changes go out. A good defence names the trade-off honestly: what you gained, and what you gave up to get it.

**Variant** (when priority = cost):

> Last question, and it's the whole course in one. {owner}, defend {biz_name}'s final architecture — the way the app runs, where the data lives, who can change what, how changes go out. Your priority from the start was keeping costs low, so your defence starts there: what did you choose not to pay for, and what did you protect instead? A good defence names the trade-off honestly: what you gained, and what you gave up to get it.

**Variant** (when priority = speed):

> Last question, and it's the whole course in one. {owner}, defend {biz_name}'s final architecture — the way the app runs, where the data lives, who can change what, how changes go out. Your priority from the start was speed — customers never wait — so your defence starts there: what did you make fast, and what did you give up to keep it fast? A good defence names the trade-off honestly: what you gained, and what you gave up to get it.

**Variant** (when priority = reliability):

> Last question, and it's the whole course in one. {owner}, defend {biz_name}'s final architecture — the way the app runs, where the data lives, who can change what, how changes go out. Your priority from the start was never losing a single {order_label}, so your defence starts there: what did you protect first, and what did you give up to protect it? A good defence names the trade-off honestly: what you gained, and what you gave up to get it.

**Variant** (when priority = privacy):

> Last question, and it's the whole course in one. {owner}, defend {biz_name}'s final architecture — the way the app runs, where the data lives, who can change what, how changes go out. Your priority from the start was keeping customer details protected, so your defence starts there: what did you keep in one place, and what did you give up to keep it there? A good defence names the trade-off honestly: what you gained, and what you gave up to get it.

**Choices:**

1. “Defend the cheapest build — cost matters most” — sets {"capstone_defence": "cost"} → `finale`
2. “Defend the fastest build — no customer waits” — sets {"capstone_defence": "latency"} → `finale`
3. “Defend the build that never loses an order” — sets {"capstone_defence": "reliability"} → `finale`
4. “Defend the build that keeps customer details private” — sets {"capstone_defence": "privacy"} → `finale`

### `finale` — The whole story, week by week, build stage by build stage.

**Text (base):**

> That's the whole story of {biz_name}. Week by week, you built it: first you got found, then you gave your {media_label} and your {order_label} records each the right home, then you chose how the app runs, followed each {order_label} from its name to the service that answers it, survived the rush by finding the real bottleneck, decided who can change what, learned to let a failing test stop a release — and to tell delivery from deployment — and finally you read the measurements instead of guessing, and defended the whole thing as a trade-off. That is the course idea, and it was true the whole way: course week = build stage. Each week, one stage; each stage, one real piece of {biz_name}, built by you, {owner}.

**Choices:** none — the story ends here.
