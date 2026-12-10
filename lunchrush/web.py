"""Browser GUI for the LunchRush parallel-build track — stdlib only.

The user found the Konsole awkward, so this runs the SAME engine in a
browser. One engine, two interfaces: every button below calls the same
functions the CLI calls — ``venture.profile_from_answers`` /
``venture.save``, ``story.step`` / ``story.scene_text`` /
``story.available_choices``, the CLI's own ``cmd_provision`` /
``cmd_store_photos`` / ``cmd_store_orders`` / ``cmd_inject_fault`` /
``cmd_fix``, and ``rubric.run``. No duplicated story logic, no second
rubric. State lives in the same ``lunchrush_state/`` directory, so a
business built here works in the terminal and vice versa.

Run it with:  python -m lunchrush web
Then open the printed address (the browser opens itself, best-effort).
No installs, no JavaScript frameworks, no external assets — plain
server-rendered HTML, forms, and buttons on ``http.server``.
"""

import base64
import contextlib
import html
import importlib
import io
import json
import os
import re
import tempfile
import threading
import time
import urllib.parse
import webbrowser
from argparse import Namespace
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import (bucket, bounties, cli, faults, iam, inventory,
                orders as orders_mod, render_scenes, rubric, stage_content,
                stages, story, terminal, tutor, venture)
from .scene_studio import character_creator
from .state import DEFAULT_DIR, State

CSS = """
body { font-family: system-ui, sans-serif; max-width: 780px; margin: 2rem auto;
       padding: 0 1rem; line-height: 1.5; color: #1f2937; }
h1 { font-size: 1.6rem; } h2 { font-size: 1.2rem; margin-top: 1.5rem; }
a { color: #1d4ed8; }
nav { border-bottom: 1px solid #d1d5db; padding-bottom: .5rem; margin-bottom: 1rem; }
nav a { margin-right: 1rem; }
.card { border: 1px solid #d1d5db; border-radius: 8px; padding: 1rem; margin: 1rem 0; }
/* Home overview grid: the run-overview sections sit side by side on
   wide screens so the page scrolls less; one column on narrow screens.
   Cards inside the grid lose their own vertical margin — the grid gap
   sets the spacing instead. */
.home-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin: 1rem 0; }
.home-grid .card { margin: 0; }
.home-grid > * { min-width: 0; }
.home-grid .home-wide { grid-column: 1 / -1; }
.home-stack { display: flex; flex-direction: column; gap: 1rem; }
.home-stack .card { margin: 0; }
.scene { font-size: 1.1rem; background: #f9fafb; }
button, input[type=submit] { padding: .5rem 1rem; font-size: 1rem; cursor: pointer;
       margin: .25rem .25rem .25rem 0; }
fieldset { border: 1px solid #d1d5db; border-radius: 6px; margin: .75rem 0; padding: .75rem; }
legend { font-weight: bold; }
label { display: block; margin: .25rem 0; }
input[type=text] { padding: .4rem; font-size: 1rem; width: 100%; max-width: 24rem; }
.pass { color: #047857; font-weight: bold; }
.fail { color: #b91c1c; font-weight: bold; }
table { border-collapse: collapse; width: 100%; }
td, th { border: 1px solid #d1d5db; padding: .4rem .6rem; text-align: left; }
pre { background: #f3f4f6; padding: .75rem; overflow-x: auto; white-space: pre-wrap; }
.muted { color: #6b7280; font-size: .9rem; }
.error { color: #b91c1c; font-weight: bold; }
.scene-img { max-width: 512px; width: 100%; display: block; margin: 0 auto; image-rendering: pixelated; border: 1px solid #d1d5db; border-radius: 8px; }
.mcq-opt { display: flex; gap: .6rem; align-items: flex-start; margin: .35rem 0; }
.mcq-opt .opt-text { flex: 1; }
.mcq-opt img { width: 180px; max-width: 40%; border: 1px solid #d1d5db; border-radius: 6px; }
.tutor-panel .mcq-opt img { width: 120px; max-width: 45%; }
/* Scene thumbnails: small pictures in a wrapping row, each
   labelled with its scene name. */
.stage-scenes { display: flex; flex-wrap: wrap; gap: .5rem; margin: .5rem 0; }
.stage-scenes figure { margin: 0; width: 160px; }
.stage-scenes img { width: 160px; border: 1px solid #d1d5db; border-radius: 6px; }
.stage-scenes figcaption { font-size: .85rem; color: #6b7280; }
.scene-block { max-width: 780px; margin: 0 auto 1rem; display: flex; gap: 1rem; align-items: flex-start; background: #fff; border: 1px solid #d1d5db; border-radius: 8px; padding: .75rem; }
.scene-block .scene-img { flex: 0 0 380px; width: 380px; max-width: 380px; margin: 0; }
.scene-text { flex: 1; margin: 0; padding: .25rem 0; }
.scene-text p { margin: 0; }
.scene-block.stacked { display: block; }
.scene-block.stacked .scene-text { margin-top: .75rem; }
.step-current { border: 2px solid #1d4ed8; }
@media (max-width: 640px) { .scene-block { flex-direction: column; } .scene-block .scene-img { flex: none; width: 100%; max-width: 512px; } .home-grid { grid-template-columns: 1fr; } }
.img-missing { border: 1px dashed #9ca3af; border-radius: 8px; padding: 1rem; text-align: center; color: #6b7280; background: #f9fafb; }
.flow li { margin: .35rem 0; }
.prompt { border: 1px solid #d1d5db; border-radius: 8px; padding: .75rem 1rem; margin: 1rem 0; }
.prompt pre { margin: .5rem 0; }
.note { color: #047857; font-weight: bold; }
select, input[type=file] { padding: .4rem; font-size: 1rem; margin: .25rem 0; }
/* Tutor bubble: a round help button, fixed bottom-right on every page.
   It never pops up on its own — the student taps it when stumped. The
   panel is a plain <details> element, so it opens and closes with no
   JavaScript; the server re-opens it after the student asks something. */
.tutor-bubble { position: fixed; right: 1rem; bottom: 1rem; z-index: 50; margin: 0; }
.tutor-bubble summary { list-style: none; cursor: pointer; width: 56px; height: 56px;
       border-radius: 50%; background: #1d4ed8; color: #fff; font-size: 1.6rem;
       font-weight: bold; display: flex; align-items: center; justify-content: center;
       box-shadow: 0 2px 10px rgba(0,0,0,.25); text-align: center; }
.tutor-bubble summary::-webkit-details-marker { display: none; }
.tutor-panel { position: fixed; right: 1rem; bottom: 5rem;
       width: min(360px, calc(100vw - 2rem)); max-height: 60vh; overflow-y: auto;
       background: #fff; border: 1px solid #d1d5db; border-radius: 8px;
       box-shadow: 0 4px 16px rgba(0,0,0,.2); padding: .75rem; }
.tutor-panel h2 { margin-top: 0; }
.tutor-panel .msg { margin: .4rem 0; }
.tutor-panel .msg.tutor { background: #f3f4f6; border-radius: 6px; padding: .4rem .6rem; }
.tutor-panel .msg.student { text-align: right; color: #1d4ed8; }
.tutor-panel form { display: flex; gap: .4rem; margin-top: .5rem; }
.tutor-panel input[type=text] { flex: 1; max-width: none; margin: 0; }
.tutor-panel input[type=submit] { margin: 0; }
.tutor-panel .clear { display: block; margin-top: .5rem; }
.tutor-panel .clear input[type=submit] { padding: .2rem .5rem; font-size: .85rem; }
"""

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — LunchRush</title><style>{css}</style></head>
<body>
<nav><a href="/">Home</a><a href="/story">Story</a><a href="/stages">Stages</a>
<a href="/lab">Lab</a><a href="/terminal">Terminal</a>
<a href="/bounties">Bounty Board</a></nav>
<h1>{title}</h1>
{body}
<p class="muted">CLI and GUI share the same state in <code>{state_dir}</code> — a
business built here works in the terminal (<code>python -m lunchrush ...</code>)
and vice versa. No installs, no cloud account, no cost.</p>
</body></html>
"""


def _esc(value):
    return html.escape(str(value))


def _tutor_page_allowed(page):
    """Pages the tutor bubble may send the student back to: the fixed
    list, plus any stage page (/stage/<n>), terminal drill
    (/terminal/<n>), or bounty page (/bounty/<id>). Anything else
    falls back to the home page, so a crafted 'page' field can never
    send the student somewhere unexpected."""
    if page in ("/", "/character", "/story", "/lab", "/stages",
                "/terminal", "/bounties"):
        return True
    return any(page.startswith(prefix)
               for prefix in ("/stage/", "/terminal/", "/bounty/", "/lab/"))


def _tutor_image_names():
    """Every tutor-question image filename the server may serve — the
    allowlist for /tutor-images/. Orders-in-bucket Q1 and Q2 and
    generic Q1 have them; every other question is text-only."""
    names = set()
    for qs in list(tutor.FAULT_QUESTIONS.values()) + [tutor.GENERIC_QUESTIONS]:
        for question in qs:
            names.update((question.get("images") or {}).values())
    for slug, _concept in _LAB_CONCEPTS:
        mod = _load_lab_module(slug)
        if mod is None:
            continue
        for qs in (list((getattr(mod, "TUTOR_QUESTIONS", {}) or {}).values())
                   + [list(getattr(mod, "GENERIC_QUESTIONS", []) or [])]):
            for question in qs:
                names.update((question.get("images") or {}).values())
    return names


def _why_right_html(question):
    """The 'Why X is right' paragraph of a correct-answer feedback."""
    letter = tutor.LETTERS[question["correct"]]
    return (f"<p><strong>Why {letter} is right:</strong> "
            f"{_esc(question['why_right'])}</p>")


def _why_not_html(question):
    """The 'Why the other options could not be right' section as HTML:
    each wrong option's picture beside its explanation. The picture
    uses the same .mcq-opt layout as the options, so it is 180px on
    the lab page and 120px inside the tutor bubble."""
    def _img_tag(img):
        # Built outside any f-string: backslashes inside f-string
        # expressions are a SyntaxError before Python 3.12 (PEP 701),
        # and this app supports 3.11.
        if not img:
            return ""
        return '<img src="/tutor-images/' + _esc(img) + '" alt="">'

    items = "".join(
        f"<div class='mcq-opt'><span class='opt-text'>"
        f"<strong>{letter}.</strong> {_esc(opt)}<br>{_esc(why)}</span>"
        f"{_img_tag(img)}"
        f"</div>"
        for _i, letter, opt, why, img in tutor.why_not_items(question))
    return ("<p>Why the other options could not be right:</p>" + items)


def _lab_question_for(marker):
    """The tutor question a feedback/wrong-pick marker points at:
    {"fault", "q"} — fault questions, or the generic questions when
    fault is None — plus an optional "lab" slug, which looks the question
    up in that lab module's own questions first. None when out of range."""
    fault = marker.get("fault")
    qi = marker.get("q", 0)
    slug = marker.get("lab")
    if slug:
        mod = _load_lab_module(slug)
        if mod is not None:
            questions, _done = _lab_module_questions(mod, fault)
            if 0 <= qi < len(questions):
                return questions[qi]
            return None
    questions = (tutor.FAULT_QUESTIONS.get(fault, [])
                 if fault else tutor.GENERIC_QUESTIONS)
    if 0 <= qi < len(questions):
        return questions[qi]
    return None


def _feedback_block_html(feedback):
    """A correct-answer feedback block, from the question it explains:
    'Correct — X.', then why X is right, then each wrong option's
    picture beside its explanation. ``feedback`` is {"fault", "q"} —
    the question the feedback belongs to, as stored on the bubble log
    exchange."""
    question = _lab_question_for(feedback)
    if question is None:
        return ""
    return (f"<p>Correct — {tutor.LETTERS[question['correct']]}.</p>"
            + _why_right_html(question)
            + _why_not_html(question))


def _bubble_msg_html(exchange):
    """One bubble conversation message as HTML. A tutor message that
    carries a correct-answer feedback renders that feedback — 'Correct
    — X.', why X is right, then each wrong option's picture beside its
    explanation — then the rest of the message (the next question, or
    the done line) as text, so the pictures stay visible in the
    conversation history even after the tutor has moved on. Pictures
    appear ONLY in that feedback: the question itself is text-only,
    and a wrong pick ('Not quite') is text-only too — nothing in the
    question view gives the answer away."""
    role = exchange.get("role", "tutor")
    text = exchange.get("text", "")
    who = "Tutor" if role == "tutor" else "You"
    inner = ""
    if role == "tutor" and exchange.get("feedback"):
        inner += _feedback_block_html(exchange["feedback"])
    if text:
        inner += f"{_esc(text).replace(chr(10), '<br>')}"
    return (f"<div class='msg {_esc(role)}'><strong>{who}:</strong> "
            f"{inner}</div>")


def _mcq_option_html(question, j, opt):
    """One multiple-choice option on the lab page: radio + text only.
    The question is text-only — pictures appear only in the
    correct-answer feedback, never beside an option, since a picture
    beside an option would mark it as a wrong answer. The picture sits
    inside the label, so tapping the text picks the option."""
    return (f"<label class='mcq-opt'><span class='opt-text'>"
            f"<input type='radio' name='answer' "
            f"value='{tutor.LETTERS[j]}'> "
            f"<strong>{tutor.LETTERS[j]}.</strong> "
            f"{_esc(opt)}</span></label>")


# --- lab modules (lunchrush/labs/) -------------------------------------------
# One module per concept, imported lazily by slug so the app works before a
# module lands: a missing module is "not built yet", never a crash.
_LAB_CONCEPTS = [
    ("boundary", "Boundary"), ("storage", "Storage"),
    ("compute", "Compute"), ("networking", "Networking"),
    ("scaling", "Scaling"), ("iam", "IAM"),
    ("cicd", "CI/CD"), ("monitoring", "Monitoring"),
]
_LAB_MODULES = {
    "boundary": ".labs.stage1_boundary",
    "storage": ".labs.stage2_storage",
    "compute": ".labs.stage3_compute",
    "networking": ".labs.stage4_router",
    "scaling": ".labs.stage5_rush",
    "iam": ".labs.stage6_iam",
    "cicd": ".labs.stage7_pipeline",
    "monitoring": ".labs.stage8_investigation",
}
_LAB_CACHE = {}


def _load_lab_module(slug):
    """Lazy-import one lab module by concept slug; None when not built yet.

    Only successful imports are cached, so a module that lands while the
    server runs is picked up on the next request."""
    if slug in _LAB_CACHE:
        return _LAB_CACHE[slug]
    name = _LAB_MODULES.get(slug)
    mod = None
    if name:
        try:
            mod = importlib.import_module(name, __package__)
        except Exception:
            mod = None
    if mod is not None:
        _LAB_CACHE[slug] = mod
    return mod


def _lab_image_ids():
    """Every image id a lab step uses, across all lab modules.

    The /images/ route serves story scenes plus these: the two Monitoring
    lab scenes (name_the_cause, investigation_writeup) are real renders
    but not story scenes, so they are not in story.BY_ID — without this
    they would 404 even though the files exist."""
    ids = set()
    for slug, _title in _LAB_CONCEPTS:
        mod = _load_lab_module(slug)
        if mod is None:
            continue
        for step in getattr(mod, "STEPS", []):
            if step.get("image"):
                ids.add(step["image"])
    return ids


def _lab_module_questions(mod, fault):
    """(questions, done_line) for a lab module + active fault (or None)."""
    if mod is None:
        return list(tutor.GENERIC_QUESTIONS), tutor.GENERIC_DONE_LINE
    if fault:
        qs = (getattr(mod, "TUTOR_QUESTIONS", {}) or {}).get(fault)
        if qs:
            return list(qs), tutor.DIAGNOSIS_LINE
    return list(getattr(mod, "GENERIC_QUESTIONS", []) or []), tutor.GENERIC_DONE_LINE


def _step_labels_html(mod, step_id):
    """Per-step \"What runs here\" labels for one lab step, or \"\".

    Reads ``mod.STEP_LABELS`` (``{step_id: text}``); a value may also be
    a list of texts, so one step can carry two labels — the Compute lab's
    ``run-three`` step carries both the run label and the timeout-probe
    label, because the probe has no step of its own. Labs without a
    ``STEP_LABELS`` constant render nothing.
    """
    labels = (getattr(mod, "STEP_LABELS", {}) or {}).get(step_id)
    if not labels:
        return ""
    if isinstance(labels, str):
        labels = [labels]
    return "".join(
        f"<p class='muted'>What runs here: {_esc(text)}</p>"
        for text in labels)


def _lab_call(fn, *args):
    """Call one lab-module function defensively; returns its string, or a
    plain-language error when it raises."""
    try:
        result = fn(*args)
    except Exception as e:  # noqa: BLE001 - the page must show it, not crash
        return f"Lab error: {e}"
    return str(result) if result is not None else ""


def _capture(fn):
    """Run a CLI command function, capturing what it prints. Returns (rc, text)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = fn()
    return rc, buf.getvalue()


def _story_state(profile):
    """Current scene id + visited scenes, stored on the venture profile."""
    scene_id = profile.get("story_scene") or "day_one"
    visited = profile.get("story_visited") or []
    return scene_id, visited


def _scene_render_path(state):
    """Durable scene-render status file, inside the state directory."""
    return state.root / "scene_render.json"


def _read_scene_render(state):
    """Scene-render status for this state dir.

    {"state": "idle"|"running"|"done"|"error", "slug", "scenes",
     "message", "started", "seconds", "pid", "character", "ack"}.
    "ack" means the student already saw the failure and chose to go on
    with the standard pictures, so the story stops showing the waiting
    page for that render.
    """
    path = _scene_render_path(state)
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict) or data.get("state") not in (
            "idle", "running", "done", "error"):
        data = {}
    data.setdefault("state", "idle")
    data.setdefault("slug", None)
    data.setdefault("scenes", 0)
    data.setdefault("message", "")
    data.setdefault("started", None)
    data.setdefault("seconds", None)
    data.setdefault("pid", None)
    data.setdefault("character", None)
    data.setdefault("ack", False)
    return data


def _write_scene_render(state, status):
    """Persist a scene-render status dict (best effort — the render
    itself must not fail because the status file could not be written)."""
    try:
        state.ensure_dirs()
        _scene_render_path(state).write_text(json.dumps(status, indent=2))
    except OSError:
        pass


def _business_scenes_complete(slug):
    """True when all 34 scenes have this business's own picture."""
    return all(story.scene_image(sid, slug)[1] == "business"
               for sid in story.BY_ID)


def _start_render(state_dir, status, lock, slug, character, message):
    """Start a background Blender render if none is running.

    One render at a time: returns False when a render is already
    running (the caller shows the waiting page and the next refresh
    starts ours). The worker records the durable status in
    scene_render.json; this dict is the live one the pages read.
    """
    with lock:
        if status["state"] == "running":
            return False
        status.update({"state": "running", "scenes": 0,
                       "message": message, "started": time.time(),
                       "seconds": None})
    threading.Thread(target=_render_worker,
                     args=(str(state_dir), status, lock, slug, character),
                     daemon=True).start()
    return True


def make_handler(state_dir):
    """Build the request-handler class bound to one state directory."""

    class Handler(BaseHTTPRequestHandler):
        lock = threading.Lock()
        last_lab = {}   # last Storage lab action output, shown after a redirect
        last_lab_by_slug = {}  # per-lab one-shot stores, keyed by concept slug
        last_bounty = {}  # one-shot bounty message/error/attempt, shown once on /bounty/<id>
        last_error = ""  # one-shot error message, shown once then cleared
        last_note = ""   # one-shot success message
        tutor_open = False  # re-open the tutor bubble after the student asks
        # Scene-render job (background Blender render). One render at a time; the
        # background thread below updates this dict, the page reads it.
        render_status = {"state": "idle", "scenes": 0, "message": "",
                         "started": None, "seconds": None}
        render_lock = threading.Lock()

        # -- plumbing ------------------------------------------------------
        def log_message(self, *args):
            pass  # keep the terminal clean

        def _state(self):
            return State(state_dir)

        def _send_html(self, text, status=200):
            data = text.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _redirect(self, path):
            self.send_response(303)
            self.send_header("Location", path)
            self.end_headers()

        def _page(self, title, body, tutor_page="/"):
            return PAGE.format(title=_esc(title), css=CSS,
                               body=body + self._tutor_bubble_html(tutor_page),
                               state_dir=_esc(state_dir))

        # -- tutor bubble --------------------------------------------------
        # One round help button, fixed bottom-right on EVERY page. It never
        # pops up on its own and never blocks the page — the student taps
        # it when stumped. The panel shows the conversation so far (kept in
        # lunchrush_state/tutor_log.json, last 20 exchanges) and a text
        # input; the reply comes from tutor.tutor_reply with the context of
        # where the student is. Hints and questions only, never the answer.
        def _tutor_context(self, page):
            state = self._state()
            profile = venture.load(state)
            meta = state.load_meta()
            ctx = {"page": page,
                   "business": profile.get("name") if profile else None,
                   "fault": meta.get("fault")}
            if page.startswith("/stage/"):
                key = stage_content.stage_key_from(page[len("/stage/"):])
                if key is not None:
                    ctx["stage_key"] = key
                    ctx["stage_label"] = self._stage_title(key)
            elif page.startswith("/terminal/"):
                key = terminal.drill_key_from(page[len("/terminal/"):])
                if key is not None:
                    ctx["stage_key"] = key
                    ctx["stage_label"] = self._stage_title(key)
            elif page.startswith("/lab/"):
                # Lab pages talk to the tutor as "/lab" (the MCQ engine
                # keys on the fault), with the concept slug kept aside.
                # The fault comes from THAT lab's own status — only the
                # Storage lab keeps its fault in state meta; every other
                # lab keeps it in its own lab state file.
                ctx["page"] = "/lab"
                ctx["lab"] = page[len("/lab/"):]
                mod = _load_lab_module(ctx["lab"])
                if mod is not None:
                    try:
                        ctx["fault"] = (mod.status(state) or {}).get("fault")
                    except Exception:
                        pass
            if page == "/story" and profile:
                scene_id, _visited = _story_state(profile)
                scene = story.BY_ID[scene_id]
                ctx["scene_id"] = scene_id
                ctx["scene_pretty"] = scene_id.replace("_", " ").title()
                ctx["choices"] = [c["label"] for c in
                                  story.available_choices(scene, profile)]
                ctx["flags"] = profile.get("story_flags") or {}
            return ctx

        def _tutor_bubble_html(self, page):
            state = self._state()
            log = tutor.load_log(state)
            ctx = self._tutor_context(page)
            exchanges = log.get("exchanges", [])
            shown = []
            if not exchanges:
                # First open: the tutor initiates, for where the student is.
                shown.append({"role": "tutor", "text": self._greeting_for_page(page, ctx)})
            else:
                shown = [dict(e) for e in exchanges[-8:]]
                if exchanges[-1].get("page") not in ("", page):
                    # The student moved to a different page since the last
                    # exchange — greet again, for the new place.
                    shown.append({"role": "tutor",
                                  "text": self._greeting_for_page(page, ctx)})
            items = ""
            for e in shown:
                items += _bubble_msg_html(e)
            open_attr = " open" if type(self).tutor_open else ""
            type(self).tutor_open = False
            # On the lab page, when the tutor's last message is a
            # multiple-choice question, offer its letters as tappable
            # buttons — the student reads the options above and taps one.
            # The same check_mcq engine grades the pick. The buttons are
            # letters only: the question itself is text-only — pictures
            # appear only in the correct-answer feedback, never beside a
            # button or an option.
            pick_row = ""
            if (page.startswith("/lab") and shown and shown[-1].get("role") == "tutor"
                    and "Pick A, B, C, or D." in shown[-1].get("text", "")):
                buttons = "".join(
                    f"<input type='submit' name='message' value='{ltr}'>"
                    for ltr in tutor.LETTERS)
                pick_row = (f"<p class='muted'>Tap your pick:</p>"
                            f"<form method='post' action='/tutor'>"
                            f"<input type='hidden' name='page' value='{_esc(page)}'>"
                            f"{buttons}</form>")
            return (
                f"<details class='tutor-bubble'{open_attr}>"
                f"<summary title='Ask the tutor'>?</summary>"
                f"<div class='tutor-panel'><h2>Tutor</h2>"
                f"<p class='muted'>Stuck? Ask — I give hints and "
                f"questions, never the answer.</p>{items}{pick_row}"
                f"<form method='post' action='/tutor'>"
                f"<input type='hidden' name='page' value='{_esc(page)}'>"
                f"<input type='text' name='message' "
                f"placeholder='What are you stuck on?' autocomplete='off'>"
                f"<input type='submit' value='Ask'></form>"
                f"<form method='post' action='/tutor-clear' class='clear'>"
                f"<input type='hidden' name='page' value='{_esc(page)}'>"
                f"<input type='submit' value='Start over'></form>"
                f"</div></details>")

        def _greeting_for_page(self, page, ctx):
            """First tutor greeting for a page. Lab pages other than
            Storage greet from that lab's own questions; everything else
            uses tutor.greeting as before."""
            if page.startswith("/lab/"):
                slug = page[len("/lab/"):]
                if slug != "storage":
                    mod = _load_lab_module(slug)
                    if mod is not None:
                        questions, _done = _lab_module_questions(
                            mod, ctx.get("fault"))
                        if questions:
                            return tutor.format_mcq(questions[0], 1)
                        return ("What are you trying to do in this lab — "
                                "build it, check it, or break it and fix it?")
            return tutor.greeting(ctx)

        def _lab_bubble_reply(self, slug, message, lowered, ctx, log):
            """Tutor bubble on a lab page other than Storage: the same MCQ
            engine as tutor._lab_reply, but with that lab's own questions
            (tutor.py only knows the Storage questions)."""
            mod = _load_lab_module(slug)
            fault = ctx.get("fault")
            questions, done_line = _lab_module_questions(mod, fault)
            lab = log.setdefault("lab", {"fault": None, "q": 0})
            if lab.get("lab") != slug or lab.get("fault") != fault:
                lab["fault"] = fault
                lab["q"] = 0
                lab["lab"] = slug
                lab["generic_started"] = False
            q = lab.get("q", 0)
            if q >= len(questions):
                return done_line
            if not fault and not lab.get("generic_started"):
                if (lowered in tutor._STUCK
                        or tutor.parse_pick(message) is not None
                        or any(w in lowered for w in
                               ("question", "quiz", "check", "test", "reason"))):
                    lab["generic_started"] = True
                    return tutor.format_mcq(questions[0], 1)
                if any(w in lowered for w in
                       ("provision", "store", "rubric", "check", "fault",
                        "fix", "break")):
                    return ("The lab goes in order: work through its steps, "
                            "then run the rubric. After that, inject a fault "
                            "and diagnose it. Where are you in that order?")
                return ("Tell me what you're trying to do — build, check, "
                        "or break and fix — and I'll ask the question that fits.")
            if lowered in tutor._STUCK:
                return tutor.format_mcq(questions[q], q + 1)
            _picked, reply = tutor.check_mcq(questions[q], message)
            if _picked is None:
                return reply + "\n\n" + tutor.format_mcq(questions[q], q + 1)
            if _picked == questions[q]["correct"]:
                q += 1
                lab["q"] = q
                if q >= len(questions):
                    return reply + "\n\n" + done_line
                return reply + "\n\n" + tutor.format_mcq(questions[q], q + 1)
            return reply + "\n\n" + tutor.format_mcq(questions[q], q + 1)

        def _tutor_submit(self):
            state = self._state()
            form = self._form()
            page = self._field(form, "page") or "/"
            if not _tutor_page_allowed(page):
                page = "/"
            message = self._field(form, "message").strip()
            ctx = self._tutor_context(page)
            log = tutor.load_log(state)
            if page.startswith("/lab/"):
                slug = page[len("/lab/"):]
                if slug != "storage":
                    reply = self._lab_bubble_reply(
                        slug, message, message.strip().lower(), ctx, log)
                    feedback = None
                    reply_text = reply
                    if reply.startswith("Correct — "):
                        lab = log.get("lab", {}) or {}
                        fault = lab.get("fault")
                        q = lab.get("q", 0) - 1
                        mod = _load_lab_module(slug)
                        questions, _done = _lab_module_questions(mod, fault)
                        if 0 <= q < len(questions):
                            fb_text = tutor.correct_reply(questions[q])
                            if reply.startswith(fb_text):
                                feedback = {"lab": slug, "fault": fault, "q": q}
                                reply_text = reply[len(fb_text):].lstrip("\n")
                    tutor.append_exchange(log, "student", message, page)
                    tutor.append_exchange(log, "tutor", reply_text, page,
                                          feedback=feedback)
                    tutor.save_log(state, log)
                    type(self).tutor_open = True
                    self._redirect(page)
                    return
            reply = tutor.tutor_reply(message, ctx, log)
            feedback = None
            reply_text = reply
            if page in ("/lab", "/lab/storage") and reply.startswith("Correct — "):
                # A correct pick just advanced the lab progress by one,
                # so the feedback explains the previous question — keep
                # that question with the message, so the bubble can show
                # its pictures beside the explanations even after the
                # tutor has moved on to the next question.
                lab = log.get("lab", {}) or {}
                fault = lab.get("fault")
                q = lab.get("q", 0) - 1
                questions = (tutor.FAULT_QUESTIONS.get(fault, [])
                             if fault else tutor.GENERIC_QUESTIONS)
                if 0 <= q < len(questions):
                    fb_text = tutor.correct_reply(questions[q])
                    if reply.startswith(fb_text):
                        feedback = {"fault": fault, "q": q}
                        reply_text = reply[len(fb_text):].lstrip("\n")
            # A wrong pick is text-only: no picture is kept with the
            # message — pictures appear only once the correct answer is
            # chosen, in the feedback.
            tutor.append_exchange(log, "student", message, page)
            tutor.append_exchange(log, "tutor", reply_text, page,
                                  feedback=feedback)
            tutor.save_log(state, log)
            type(self).tutor_open = True
            self._redirect(page)

        def _tutor_clear_submit(self):
            state = self._state()
            form = self._form()
            page = self._field(form, "page") or "/"
            if not _tutor_page_allowed(page):
                page = "/"
            tutor.save_log(state, {"exchanges": [], "lab": {"fault": None, "q": 0}})
            type(self).tutor_open = True
            self._redirect(page)

        def _form(self):
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length).decode("utf-8", "replace")
            return urllib.parse.parse_qs(raw)

        def _field(self, form, name, default=""):
            vals = form.get(name)
            return vals[0] if vals else default

        def _fields(self, form, name):
            """All values for a multi-value field (checkboxes)."""
            return list(form.get(name) or [])

        def _profile(self):
            return venture.load(self._state())

        # -- routing -------------------------------------------------------
        def do_GET(self):
            with type(self).lock:
                self._route_get(urllib.parse.urlparse(self.path).path)

        def do_POST(self):
            with type(self).lock:
                self._route_post(urllib.parse.urlparse(self.path).path)

        def _route_get(self, path):
            if path == "/":
                self._send_html(self._page("Home", self._home(), "/"))
            elif path == "/venture":
                self._redirect("/story")
            elif path == "/story":
                self._route_story_get()
            elif path == "/stages":
                self._route_stages_get()
            elif path.startswith("/stage/"):
                self._route_stage_get()
            elif path == "/terminal":
                self._send_html(self._page("Terminal drills",
                                           terminal.terminal_index_html(),
                                           "/terminal"))
            elif path.startswith("/terminal/"):
                self._route_terminal_get(path)
            elif path == "/bounties":
                self._send_html(self._page("Bounty Board",
                                           self._bounties_board(), "/bounties"))
            elif path == "/bounties/submit":
                self._send_html(self._page("Submit a bounty",
                                           self._bounty_submit_form(),
                                           "/bounties"))
            elif path.startswith("/bounties/"):
                # The board links /bounties/<id>; the canonical detail
                # page is /bounty/<id>.
                self._redirect("/bounty/" + path[len("/bounties/"):])
            elif path.startswith("/bounty/"):
                self._route_bounty_get(path)
            elif path == "/character":
                self._route_character_get()
            elif path == "/lab":
                self._send_html(self._page("Lab", self._lab_index(), "/lab"))
            elif path == "/lab/2":
                self._redirect("/lab/storage")
            elif path == "/lab/boundary":
                self._lab_boundary_get()
            elif path == "/lab/storage":
                self._lab_storage_get()
            elif path == "/lab/compute":
                self._lab_compute_get()
            elif path == "/lab/networking":
                self._lab_networking_get()
            elif path == "/lab/scaling":
                self._lab_scaling_get()
            elif path == "/lab/iam":
                self._lab_iam_get()
            elif path == "/lab/cicd":
                self._lab_cicd_get()
            elif path == "/lab/monitoring":
                self._lab_monitoring_get()
            elif path.startswith("/images/"):
                self._route_image(path)
            elif path.startswith("/tutor-images/"):
                self._route_tutor_image(path)
            else:
                self._send_html(self._page("Not found",
                                           "<p>No such page. <a href='/'>Home</a></p>"),
                                status=404)

        def _route_post(self, path):
            if path == "/story":
                self._story_submit()
            elif path == "/character":
                self._character_submit()
            elif path == "/story-retry":
                self._story_retry_submit()
            elif path == "/lab":
                self._redirect("/lab/storage")
            elif path == "/lab/2":
                self._redirect("/lab/storage")
            elif path == "/lab/boundary":
                self._lab_boundary_submit()
            elif path == "/lab/storage":
                self._lab_storage_submit()
            elif path == "/lab/compute":
                self._lab_compute_submit()
            elif path == "/lab/networking":
                self._lab_networking_submit()
            elif path == "/lab/scaling":
                self._lab_scaling_submit()
            elif path == "/lab/iam":
                self._lab_iam_submit()
            elif path == "/lab/cicd":
                self._lab_cicd_submit()
            elif path == "/lab/monitoring":
                self._lab_monitoring_submit()
            elif path == "/bounties/submit":
                self._bounty_submit()
            elif path == "/bounties/accept-scope":
                self._bounty_accept_scope_submit()
            elif path.startswith("/bounty/"):
                self._bounty_action(path)
            elif path == "/tutor":
                self._tutor_submit()
            elif path == "/tutor-clear":
                self._tutor_clear_submit()
            else:
                self._redirect("/")

        def _route_image(self, path):
            """Serve one scene image: /images/<scene_id>.png, and nothing else.

            The business's own picture (assets/scenes/<slug>/<scene_id>.png)
            wins over the generic default (assets/scenes/<scene_id>.png).
            Only .png files for scene ids the story actually has, plus the
            images lab steps use — anything else is a 404, so there is no
            path traversal out of the images directory (the slug comes from
            the venture name, slugified, and the scene id is checked
            against the story and the lab steps).
            """
            name = path[len("/images/"):]
            if (not name.endswith(".png") or "/" in name or "\\" in name
                    or (name[:-4] not in story.BY_ID
                        and name[:-4] not in _lab_image_ids())):
                self._send_html(self._page("Not found",
                                           "<p>No such image. "
                                           "<a href='/story'>Story</a></p>"),
                                status=404)
                return
            profile = venture.load(self._state())
            slug = inventory.business_slug(profile) if profile else None
            image, _src = story.scene_image(name[:-4], slug)
            if image is None:
                self._send_html(self._page("Not found",
                                           "<p>No image for that scene yet. "
                                           "<a href='/story'>Story</a></p>"),
                                status=404)
                return
            data = image.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _route_tutor_image(self, path):
            """Serve one tutor-question picture: /tutor-images/<name>.png.

            Only filenames a tutor question actually uses (the allowlist
            from tutor.py — the three wrong-option pictures for
            orders-in-bucket Q1 and Q2 and generic Q1), only .png, no
            slashes, so there is no path traversal out of
            lunchrush/assets/tutor/. The pictures are shown ONLY in the
            correct-answer feedback; the question view never loads them."""
            name = path[len("/tutor-images/"):]
            if (not name.endswith(".png") or "/" in name or "\\" in name
                    or name not in _tutor_image_names()):
                self._send_html(self._page("Not found",
                                           "<p>No such image. "
                                           "<a href='/lab'>Lab</a></p>"),
                                status=404)
                return
            image = os.path.join(os.path.dirname(__file__), "assets",
                                 "tutor", name)
            if not os.path.isfile(image):
                self._send_html(self._page("Not found",
                                           "<p>No such image. "
                                           "<a href='/lab'>Lab</a></p>"),
                                status=404)
                return
            with open(image, "rb") as fh:
                data = fh.read()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        # -- stages --------------------------------------------------------
        # All 8 lessons + the capstone, as tabs the student can actually
        # open. The lesson packs and their scenes exist — all 34 scenes
        # play in the story — but only Stage 2 has a runnable build lab,
        # and the page says so honestly for every stage instead of
        # pretending the labs exist.
        CAPSTONE = {
            "key": "capstone",
            "title": "Defend the Architecture",
            "business_problem": ("The student has built a whole system "
                                 "across eight stages, one real piece at a "
                                 "time. Now they have to stand behind it: "
                                 "defend the architecture as a set of "
                                 "trade-offs, honestly."),
            "build_step": ("Write and speak a short defence of the "
                           "architecture: the choice at each stage and what "
                           "was given up for it, one wrong turn retold as a "
                           "lesson, and the system's weakest point named "
                           "honestly, with what would fix it. No new build."),
            "sandbox_service": ("none — the evidence is the eight stages' "
                                "rubrics, logs, and write-ups"),
            "lab_label": "Defence brief — no lab, no new build",
        }

        def _stage_title(self, key):
            """'Stage 2 — Where Should Our Information Go?' for a stage
            key, or 'Capstone — Defend the Architecture'."""
            if key == "capstone":
                return "Capstone — Defend the Architecture"
            stage = stages.describe(key) if key else None
            if stage:
                return f"Stage {stage['number']} — {stage['title']}"
            return "The story"

        def _stage_label(self, scene_id):
            """'Stage 2 — Where Should Our Information Go?' for a scene,
            or 'Capstone — Defend the Architecture' for a capstone
            scene."""
            key = story.stage_of(scene_id)
            if key == "capstone":
                return "Capstone — Defend the Architecture"
            stage = stages.describe(key) if key else None
            if stage:
                return f"Stage {stage['number']} — {stage['title']}"
            return "The story"

        def _stage_jump_html(self):
            """Jump-to-stage links on the story page: one link per stage
            and the capstone, each jumping the story to that stage's
            first scene."""
            links = " · ".join(
                f"<a href='/stages?start={key}'>{label}</a>"
                for key, label in
                [(n, f"Stage {n}") for n in range(1, 9)]
                + [("capstone", "Capstone")])
            return f"<p class='muted'>Jump to a stage: {links}</p>"

        def _route_stages_get(self):
            state = self._state()
            query = urllib.parse.parse_qs(
                urllib.parse.urlparse(self.path).query)
            start = query.get("start", [None])[0]
            if start is not None:
                # Jump the story to a stage's first scene — a navigation
                # action, same as /story?fallback=1. An unknown stage
                # just shows the stages page.
                profile = venture.load(state)
                if not profile:
                    self._redirect("/story")
                    return
                first = None
                if start == "capstone":
                    first = story.STAGE_SCENES["capstone"][0]
                else:
                    try:
                        first = story.STAGE_SCENES[int(start)][0]
                    except (ValueError, KeyError):
                        first = None
                if first is not None:
                    _sid, visited = _story_state(profile)
                    profile["story_scene"] = first
                    if first not in visited:
                        profile["story_visited"] = visited + [first]
                    venture.save(state, profile)
                    self._redirect("/story")
                    return
            self._send_html(self._page("All stages — the whole course",
                                       self._stages(), "/stages"))

        def _stages(self):
            """All 8 stages + capstone: what each lesson is, the scenes
            that play it (with thumbnails), and — honestly — whether its
            build lab exists yet. Only Stage 2 is runnable; the rest are
            lesson packs whose story scenes run, with the lab still a
            spec in docs/stages/."""
            state = self._state()
            profile = venture.load(state)
            slug = inventory.business_slug(profile) if profile else None
            parts = [
                "<p>Eight lessons, one continuous story. Each stage below "
                "is a separate overview of the concepts and problems in "
                "that stage — what the business is facing, what it has to "
                "decide, and the scenes that play it. Read them in order, "
                "or jump to the stage you are on.</p>"]
            entries = [(s["number"], s) for s in stages.STAGES]
            entries.append(("capstone", type(self).CAPSTONE))
            for key, entry in entries:
                scene_ids = story.STAGE_SCENES[key]
                thumbs = []
                for sid in scene_ids:
                    img, _src = story.scene_image(sid, slug)
                    pretty = sid.replace("_", " ").title()
                    if img is not None:
                        thumbs.append(
                            f"<figure><img src='/images/{_esc(sid)}.png' "
                            f"alt='{_esc(pretty)}'>"
                            f"<figcaption>{_esc(pretty)}</figcaption></figure>")
                    else:
                        thumbs.append(
                            f"<figure><div class='img-missing'>"
                            f"{_esc(pretty)}<br>No picture yet</div>"
                            f"<figcaption>{_esc(pretty)}</figcaption></figure>")
                if key == "capstone":
                    head = "Capstone — Defend the Architecture"
                else:
                    head = f"Stage {entry['number']} — {entry['title']}"
                parts.append(
                    f"<div class='card' id='stage-{key}'><h2>{_esc(head)}</h2>"
                    f"<p><strong>Business problem:</strong> "
                    f"{_esc(entry['business_problem'])}</p>"
                    f"<p><strong>Build step:</strong> "
                    f"{_esc(entry['build_step'])}</p>"
                    f"<p><strong>Sandbox service:</strong> "
                    f"{_esc(entry['sandbox_service'])}</p>"
                    f"<p><strong>Lab status:</strong> "
                    f"{_esc(entry['lab_label'])}</p>"
                    f"<p><strong>What runs here:</strong> "
                    f"{_esc(stage_content.STAGE_CATEGORIES[key])}</p>"
                    f"<div class='stage-scenes'>{''.join(thumbs)}</div>"
                    f"<p><a href='/stages?start={key}'>Start this stage</a> — "
                    f"jump the story to "
                    f"<code>{_esc(scene_ids[0])}</code> · "
                    f"<a href='/stage/{key}'>Lesson page</a> · "
                    f"<a href='/terminal/{key}'>Terminal drill</a></p></div>")
            return "".join(parts)

        # -- stage pages, terminal drills, bounty board --------------------
        # Rebuild round 1: one page per stage with Tutor / "It's just
        # jargon" subtabs, one terminal drill per stage, and the Bounty
        # Board. The content lives in stage_content.py, terminal.py and
        # bounties.py; this section only wires the routes, following the
        # same handler patterns as the rest of the GUI.

        def _route_stage_get(self):
            parsed = urllib.parse.urlparse(self.path)
            key = stage_content.stage_key_from(
                parsed.path[len("/stage/"):])
            if key is None:
                # Unknown stage — back to the stages page.
                self._redirect("/stages")
                return
            query = urllib.parse.parse_qs(parsed.query)
            sub = query.get("sub", ["tutor"])[0]
            if sub not in ("tutor", "jargon"):
                sub = "tutor"
            state = self._state()
            profile = venture.load(state)
            body = stage_content.stage_page_html(key, profile, sub)
            body += (
                f"<p><a href='/terminal/{key}'>Terminal drill — "
                f"practice the { _esc(self._stage_title(key))} commands</a> · "
                f"<a href='/bounties'>Bounty Board</a></p>")
            self._send_html(self._page(self._stage_title(key), body,
                                       f"/stage/{key}"))

        def _route_terminal_get(self, path):
            key = terminal.drill_key_from(path[len("/terminal/"):])
            if key is None:
                self._send_html(self._page(
                    "Not found",
                    "<p>No such terminal drill. "
                    "<a href='/terminal'>All terminal drills</a></p>"),
                    status=404)
                return
            body = terminal.terminal_html(key, self._state())
            self._send_html(self._page(
                f"Terminal drill — {self._stage_title(key)}", body,
                f"/terminal/{key}"))

        def _bounties_board(self):
            state = self._state()
            items = bounties.load_bounties(state)
            body = bounties.board_html(items)
            body += (
                "<p><a href='/bounties/submit'>Submit a bounty</a> — "
                "describe a broken system, not the business. No company "
                "names, people, addresses, or account identifiers.</p>"
                "<p class='muted'>Practice only: no real money moves here "
                "and no real email is sent. A verified fix writes a record "
                "in the practice ledger and a notification record — that "
                "record IS the notification. The board itself is a "
                "simulation: the six bounties are invented scenarios "
                "based on real incident patterns — no real business "
                "submitted them. The legal drafts live in "
                "docs/legal/ and are DRAFTS: they need a lawyer's review, "
                "and the E&amp;O / cyber insurance is a real policy the "
                "operator must buy.</p>")
            return body

        def _route_bounty_get(self, path):
            rest = path[len("/bounty/"):]
            bounty_id, sep, tail = rest.partition("/")
            state = self._state()
            bounty = bounties.get_bounty(state, bounty_id)
            if bounty is None or tail not in ("", "scope"):
                self._send_html(self._page(
                    "Not found",
                    "<p>No such bounty. "
                    "<a href='/bounties'>Bounty Board</a></p>"),
                    status=404)
                return
            if tail == "scope":
                body = bounties.scope_html(bounty)
                body += (f"<p><a href='/bounty/{_esc(bounty_id)}'>"
                         f"Back to {_esc(bounty_id)}</a></p>")
                self._send_html(self._page(
                    f"Scope — {bounty_id}", body, f"/bounty/{bounty_id}"))
                return
            self._send_html(self._page(
                bounty["title"], self._bounty_detail(bounty, state),
                f"/bounty/{bounty_id}"))

        def _bounty_detail(self, bounty, state):
            """Detail page body: the scenario, the scope gate, and —
            once the scope is accepted — the attempt and verify forms.
            One-shot messages from the last POST are shown once."""
            bounty_id = bounty["id"]
            one = type(self).last_bounty
            message = error = attempt = None
            if one.get("bounty_id") == bounty_id:
                message = one.get("message")
                error = one.get("error")
                attempt = one.get("attempt")
                type(self).last_bounty = {}
            parts = [bounties.bounty_detail_html(bounty, state)]
            if bounty.get("stage") == 2:
                parts.append(
                    "<p class='muted'>What runs here: local implementation "
                    "— the fix is verified by the real local rubric.</p>")
            else:
                parts.append(
                    "<p class='muted'>What runs here: cloud-service "
                    "simulation — the fix is checked against a list and "
                    "self-attested, not verified live.</p>")
            if error:
                parts.append(f"<p class='error'>{_esc(error)}</p>")
            if message:
                parts.append(f"<p class='note'>{_esc(message)}</p>")
            accepted = bounties.has_accepted(state, bounty_id)
            if bounty.get("status") == "fixed":
                parts.append(
                    "<p><strong>Fixed.</strong> The fix was verified, the "
                    "reward split is recorded in the practice ledger, and "
                    "the business was notified (the notification record is "
                    "the notification — no real email was sent).</p>")
            elif not accepted:
                parts.append(
                    "<p><strong>Before you can attempt this bounty, read "
                    "the scope and accept it.</strong> Working outside the "
                    "scope is not authorized.</p>"
                    f"<p><a href='/bounty/{_esc(bounty_id)}/scope'>Read the "
                    f"scope and authorization — {_esc(bounty_id)}</a></p>")
            else:
                parts.append(
                    "<p>Scope accepted — you may work inside it, and only "
                    "inside it.</p>"
                    f"<form method='post' action='/bounty/{_esc(bounty_id)}'>"
                    "<input type='hidden' name='action' value='attempt'>"
                    "<input type='submit' value='Attempt this bounty'>"
                    "</form>")
                if attempt:
                    parts.append(self._bounty_attempt_html(bounty, attempt))
            parts.append("<p><a href='/bounties'>Back to the Bounty Board</a></p>")
            return "".join(parts)

        def _bounty_attempt_html(self, bounty, attempt):
            """What the fixer works in, after a successful attempt: the
            live Stage 2 sandbox (with links into the lab) or the honest
            checklist for a stage the board does not verify live yet."""
            bounty_id = bounty["id"]
            if attempt.get("kind") == "sandbox":
                fault = attempt.get("fault") or "revoke-read"
                return (
                    "<div class='card'><h2>Your sandbox</h2>"
                    f"<p>{_esc(attempt.get('note', ''))}</p>"
                    "<p>Work in the lab, in order: provision the bucket "
                    "and database, store your photos and orders, inject "
                    f"the <code>{_esc(fault)}</code> fault, diagnose it, "
                    "repair it, and prove it with the rubric.</p>"
                    "<p><a href='/lab/storage'>Open the Storage lab</a> — "
                    "provision, store, inject the fault, fix it, run the "
                    "rubric until it reads 6/6.</p>"
                    f"<form method='post' action='/bounty/{_esc(bounty_id)}'>"
                    "<input type='hidden' name='action' value='verify-fix'>"
                    "<input type='submit' value='Verify my fix — run the "
                    "rubric (6/6)'>"
                    "</form></div>")
            checks = "".join(
                f"<label><input type='checkbox' name='checks' "
                f"value='{_esc(c)}'> {_esc(c)}</label><br>"
                for c in attempt.get("checks", []))
            return (
                "<div class='card'><h2>Your checklist</h2>"
                f"<p>{_esc(attempt.get('note', ''))}</p>"
                "<p>Tick every check you have actually done, then submit — "
                "the result is self-attested, not a live verification, "
                "because the board's verify step only covers the Storage "
                "sandbox.</p>"
                f"<form method='post' action='/bounty/{_esc(bounty_id)}'>"
                "<input type='hidden' name='action' value='verify-fix'>"
                f"{checks}"
                "<input type='submit' value='Submit my fix for checking'>"
                "</form></div>")

        def _bounty_submit_form(self, error=""):
            err = f"<p class='error'>{_esc(error)}</p>" if error else ""
            return err + bounties.submit_form_html()

        def _bounty_submit(self):
            """POST /bounties/submit: create an anonymous bounty, then
            redirect to its detail page. A refused submission re-shows
            the form with the reason."""
            state = self._state()
            form = self._form()
            fields = {
                "title": self._field(form, "title"),
                "system": self._field(form, "system"),
                "symptoms": self._field(form, "symptoms"),
                "fixed": self._field(form, "fixed"),
                "scope": self._field(form, "scope"),
                "reward": self._field(form, "reward"),
                "region": self._field(form, "region"),
                "stage": self._field(form, "stage"),
                "no_identifying_details": bool(
                    self._field(form, "no_identifying_details")),
            }
            try:
                bounty = bounties.submit_bounty(state, fields)
            except ValueError as e:
                self._send_html(self._page("Submit a bounty",
                                           self._bounty_submit_form(error=str(e)),
                                           "/bounties"))
                return
            self._redirect(f"/bounty/{bounty['id']}")

        def _bounty_accept_scope_submit(self):
            """POST /bounties/accept-scope: the scope page's form. The
            accepted scope text is the bounty scope itself."""
            state = self._state()
            form = self._form()
            bounty_id = self._field(form, "bounty_id")
            bounty = bounties.get_bounty(state, bounty_id)
            if bounty is None:
                self._redirect("/bounties")
                return
            try:
                bounties.accept_scope(state, bounty_id,
                                      bounty.get("scope", ""))
            except ValueError as e:
                type(self).last_bounty = {"bounty_id": bounty_id,
                                          "error": str(e)}
                self._redirect(f"/bounty/{bounty_id}")
                return
            type(self).last_bounty = {
                "bounty_id": bounty_id,
                "message": ("Scope accepted — you may work inside it, and "
                            "only inside it.")}
            self._redirect(f"/bounty/{bounty_id}")

        def _bounty_action(self, path):
            """POST /bounty/<id>: accept-scope, attempt, or verify-fix."""
            rest = path[len("/bounty/"):]
            bounty_id = rest.split("/")[0]
            state = self._state()
            bounty = bounties.get_bounty(state, bounty_id)
            if bounty is None:
                self._redirect("/bounties")
                return
            form = self._form()
            action = self._field(form, "action")
            one = {"bounty_id": bounty_id}
            if action == "accept-scope":
                try:
                    bounties.accept_scope(state, bounty_id,
                                          bounty.get("scope", ""))
                except ValueError as e:
                    one["error"] = str(e)
                else:
                    one["message"] = ("Scope accepted — you may work "
                                      "inside it, and only inside it.")
            elif action == "attempt":
                try:
                    one["attempt"] = bounties.attempt_bounty(state, bounty_id)
                except ValueError as e:
                    one["error"] = str(e)
            elif action == "verify-fix":
                if bounty.get("stage") == 2:
                    evidence = {}
                else:
                    evidence = {"checks": self._fields(form, "checks")}
                ok, detail = bounties.verify_fix(state, bounty_id, evidence)
                if ok:
                    one["message"] = detail
                else:
                    one["error"] = detail
            else:
                one["error"] = f"Unknown bounty action: {action}"
            type(self).last_bounty = one
            self._redirect(f"/bounty/{bounty_id}")

        # -- home ----------------------------------------------------------
        # The run overview: the business, the story so far, the labs, the
        # terminal drills, the bounties, and the account — all read from
        # the real state, nothing invented. Labs are named by concept
        # only, never "Stage N".
        def _flow_html(self, profile, state):
            """The one GUI path, step by step — nothing here needs the terminal."""
            steps = [
                ("Start your business", "/story", profile is not None),
                ("Create your shopkeeper (optional)", "/character",
                 bool(profile and profile.get("character"))),
                ("Play the story", "/story",
                 bool(profile and profile.get("story_visited"))),
                ("Build it for real in the lab", "/lab", state.is_provisioned()),
                ("Try a real fix — Bounty Board", "/bounties", False),
            ]
            items = "".join(
                f"<li>{'✓ ' if done else ''}<a href='{_esc(href)}'>{_esc(label)}</a>"
                f"{' — done' if done else ''}</li>"
                for label, href, done in steps)
            return ("<div class='card'><h2>Your path — all in the browser, no terminal needed</h2>"
                    f"<ol class='flow'>{items}</ol></div>")

        def _inventory_html(self, profile):
            items = profile.get("inventory") or []
            if not items:
                return ""
            rows = "".join(
                f"<li>{_esc(it['name'])} "
                f"<span class='muted'>({ _esc(it['kind'])}, from the "
                f"{_esc(it['source'])})</span></li>" for it in items)
            return (
                f"<div class='card home-wide' id='inventory'><h2>Your inventory — "
                f"{_esc(profile['name'])}'s actual products</h2><ul>{rows}</ul>"
                f"<p class='muted'>Derived from your business: your media files "
                f"and your orders. The story — and the pictures that play "
                f"along with it — use these words, so the scenes show your "
                f"shop.</p></div>")

        def _lab_overview_html(self, state):
            """Labs by concept: rubric state where a lab exists, 'not built
            yet' where it does not. Defensive — a lab module that fails to
            import or answer is shown as not built yet, never a crash."""
            rows = []
            for slug, concept in _LAB_CONCEPTS:
                mod = _load_lab_module(slug)
                if mod is None:
                    rows.append(f"<li><strong>{_esc(concept)}</strong> — "
                                f"not built yet</li>")
                    continue
                try:
                    st = mod.status(state) or {}
                    passed, total, _r = st.get("rubric") or (0, 0, [])
                except Exception:
                    rows.append(f"<li><strong>{_esc(concept)}</strong> — "
                                f"not built yet</li>")
                    continue
                if total:
                    rows.append(
                        f"<li><a href='/lab/{_esc(slug)}'><strong>{_esc(concept)}</strong></a>"
                        f" — rubric {passed}/{total}</li>")
                elif st.get("ready"):
                    rows.append(
                        f"<li><a href='/lab/{_esc(slug)}'><strong>{_esc(concept)}</strong></a>"
                        f" — ready, rubric not run yet</li>")
                else:
                    rows.append(
                        f"<li><a href='/lab/{_esc(slug)}'><strong>{_esc(concept)}</strong></a>"
                        f" — not started yet</li>")
            return ("<div class='card'><h2>Labs — one per concept</h2><ul>"
                    + "".join(rows) + "</ul>"
                    "<p><a href='/lab'>Open the lab index</a></p></div>")

        def _terminal_overview_html(self, state):
            """Terminal drills done: only the Storage drill's steps are
            checked for real, so only those can count as done."""
            done = total = 0
            try:
                for key, steps in terminal.DRILLS.items():
                    for i, step in enumerate(steps):
                        if step.get("check") != "verifiable":
                            continue
                        total += 1
                        ok, _detail = terminal.verify_step(state, key, i)
                        if ok:
                            done += 1
            except Exception:
                pass
            return (f"<p>Terminal drills: {done} of {total} checked steps "
                    f"verified. <a href='/terminal'>All terminal drills</a></p>")

        def _bounty_overview_html(self, state):
            """Bounties attempted/fixed + the practice ledger, read from
            bounties.py state. No real money moves anywhere here."""
            try:
                items = bounties.load_bounties(state)
                attempted = sum(1 for b in items
                                if bounties.has_accepted(state, b["id"]))
                fixed = [b for b in items if b.get("status") == "fixed"]
                ledger = bounties.load_ledger(state)
                earned = sum(float(e.get("fixer", 0)) for e in ledger)
                platform = sum(float(e.get("platform", 0)) for e in ledger)
            except Exception:
                return "<p>Bounty Board: could not read the board state.</p>"
            return (f"<p>Bounty Board: {attempted} attempted, {len(fixed)} fixed. "
                    f"Practice ledger — rewards earned (fixer share): "
                    f"${earned:,.2f}; platform share: ${platform:,.2f}. "
                    f"<a href='/bounties'>Open the Bounty Board</a> (practice "
                    f"only — no real money moves here).</p>")

        def _home(self):
            state = self._state()
            profile = venture.load(state)
            meta = state.load_meta()
            if not profile:
                return (
                    "<div class='home-grid'>"
                    "<div class='card'><p><strong>No business yet.</strong> "
                    "The course starts with the business you build — pick one "
                    "of the three story lines, meet your shopkeeper, and the "
                    "story adapts to the business you picked.</p>"
                    "<p><a href='/story'>Pick a story line</a></p></div>"
                    "<div class='card'><h2>Your account</h2>"
                    "<p>Your account is this computer — no login yet. Your "
                    "business, story, labs, and bounties all live in "
                    f"<code>{_esc(state_dir)}</code> on this machine.</p></div>"
                    + self._flow_html(None, state) +
                    "<div class='home-stack'>"
                    "<div class='card'><p><a href='/stages'>See all 8 stages + capstone</a> — "
                    "every lesson, its scenes, and whether its lab is ready "
                    "yet.</p></div>"
                    "<div class='card'><p><a href='/bounties'>Bounty Board</a> — anonymous "
                    "broken-system scenarios from real businesses. Pick one "
                    "up, work inside its scope, and get paid only when the "
                    "fix is verified (practice only — no real money moves "
                    "here).</p></div>"
                    "</div></div>")
            scene_id, visited = _story_state(profile)
            flags = profile.get("story_flags") or {}
            bits = [
                f"<strong>{_esc(profile['name'])}</strong> "
                f"(owner {_esc(profile.get('owner', 'you'))})",
                f"sells: {_esc(profile['business_type'])}",
                f"customers: {_esc(profile['customers'])}",
                f"reach: {_esc(profile['channel'])}",
                f"orders are: {_esc(profile['order_label'])}s",
                f"media: {_esc(profile['media_label'])}",
                f"scale: {_esc(profile['scale_pattern'])}",
                f"priority: {_esc(profile['priority'])}",
                f"team: {_esc(profile['team'])}",
                f"budget: {_esc(profile['budget'])}",
            ]
            stage_keys = []
            for sid in visited:
                try:
                    key = story.stage_of(sid)
                except Exception:
                    key = None
                if key is not None and key not in stage_keys:
                    stage_keys.append(key)
            stages_line = (", ".join(self._stage_title(k) for k in stage_keys)
                           or "none yet")
            story_line = (f"Story: scene <code>{_esc(scene_id)}</code>, "
                          f"{len(set(visited))} of {len(story.SCENES)} scenes visited"
                          + (f", flags: {', '.join(sorted(flags))}" if flags else ""))
            lab_line = (f"Sandbox: {'provisioned' if meta.get('provisioned') else 'not provisioned yet'}"
                        f" — {len(bucket.list_keys(state))} {profile['media_label']} in the bucket, "
                        f"{orders_mod.count(state)} {profile['order_label']}s in the database"
                        + (f", active fault: {_esc(meta['fault'])}" if meta.get("fault") else ""))
            return (
                "<div class='home-grid'>"
                "<div class='card'><h2>Your business</h2>"
                + "<br>".join(bits) + "</div>"
                "<div class='card'><h2>Your account</h2>"
                "<p>Your account is this computer — no login yet. Your "
                "business, story, labs, and bounties all live in "
                f"<code>{_esc(state_dir)}</code> on this machine.</p></div>"
                + self._flow_html(profile, state)
                + "<div class='card'><h2>Your run so far</h2>"
                f"<p>{story_line}</p>"
                f"<p>Stages visited: {_esc(stages_line)}</p>"
                f"<p>{lab_line}</p></div>"
                + self._lab_overview_html(state)
                + "<div class='home-stack'>"
                "<div class='card'>" + self._terminal_overview_html(state) + "</div>"
                "<div class='card'>" + self._bounty_overview_html(state) + "</div>"
                "</div>"
                + self._inventory_html(profile)
                + "</div>"
                + "<p><a href='/story'>Continue the story</a> · "
                "<a href='/lab'>Open the lab</a> · "
                "<a href='/bounties'>Bounty Board</a></p>")

        # -- story ---------------------------------------------------------
        def _story_chooser(self):
            """No business yet: pick one of the three story lines. Each card
            loads its preset and sends the student to the (optional)
            shopkeeper step, then the story."""
            lines = [
                ("bikeshop", "Pedal & Wrench",
                 "A bike repair shop, run by Alex. Bookings, job photos, "
                 "and customers who walk in through the door."),
                ("lunchrush", "LunchRush",
                 "Food ordering, run by Jordan. Menu photos, online orders, "
                 "and a lunch rush that arrives all at once."),
                ("bakery", "Crumb & Crust Bakery",
                 "A bakery, run by Maya. Fresh bread, online orders, and a "
                 "small team that does a bit of everything."),
            ]
            cards = "".join(
                f"<div class='card'><h2>{_esc(name)}</h2>"
                f"<p>{_esc(blurb)}</p>"
                f"<form method='post' action='/story'>"
                f"<input type='hidden' name='action' value='pick-preset'>"
                f"<input type='hidden' name='preset' value='{_esc(key)}'>"
                f"<input type='submit' value='Play as {_esc(name)}'></form></div>"
                for key, name, blurb in lines)
            return (
                "<p>Pick a story line — three businesses are ready to play. "
                "Pick one, then meet your shopkeeper (optional — skipping is "
                "fine), and the story begins.</p>" + cards)

        def _route_story_get(self):
            state = self._state()
            profile = venture.load(state)
            if not profile:
                self._send_html(self._page(
                    "Pick a story line", self._story_chooser(), "/story"))
                return
            # "Continue with the standard pictures" — the student already
            # saw that the draw failed; stop showing the waiting page for
            # that render and serve the story on the generic pictures.
            query = urllib.parse.parse_qs(
                urllib.parse.urlparse(self.path).query)
            if query.get("fallback") == ["1"]:
                with type(self).render_lock:
                    file_st = _read_scene_render(state)
                    if (file_st.get("state") == "error"
                            and file_st.get("slug") == inventory.business_slug(profile)
                            and file_st.get("character") == profile.get("character")):
                        file_st["ack"] = True
                        _write_scene_render(state, file_st)
            # The hero has to be in scene 1: while this business's own
            # pictures are not drawn yet, the story is not shown on the
            # generic pictures — the student waits here instead.
            waiting = self._story_waiting_html(state, profile)
            if waiting is not None:
                self._send_html(waiting)
                return
            scene_id, visited = _story_state(profile)
            scene = story.BY_ID[scene_id]
            if scene_id not in visited:
                visited = visited + [scene_id]
                profile["story_visited"] = visited
                venture.save(state, profile)
            ctx = story.context_for(profile)
            text = story.scene_text(scene, profile).format(**ctx)
            choices = story.available_choices(scene, profile)
            flags = profile.get("story_flags") or {}
            err = type(self).last_error
            type(self).last_error = ""
            note = type(self).last_note
            type(self).last_note = ""
            body = [f"<p class='muted'>{_esc(self._stage_label(scene_id))} · "
                    f"Scene {len(set(visited))} of "
                    f"{len(story.SCENES)} in the arc · "
                    f"<code>{_esc(scene_id)}</code></p>"]
            if err:
                body.append(f"<p class='error'>{_esc(err)}</p>")
            if note:
                body.append(f"<p class='note'>{_esc(note)}</p>")
            slug = inventory.business_slug(profile)
            _img, _src = story.scene_image(scene_id, slug)
            _pretty = scene_id.replace("_", " ").title()
            block_cls = "scene-block" if _img is not None else "scene-block stacked"
            body.append(f"<div class='{block_cls}'>")
            if _img is not None:
                body.append(f"<img class='scene-img' "
                            f"src='/images/{_esc(scene_id)}.png' "
                            f"alt='{_esc(_pretty)}'>")
            else:
                body.append(f"<div class='img-missing'><strong>{_esc(_pretty)}</strong>"
                            f"<br>Image coming — 8-bit art for this scene</div>")
            body.append(f"<div class='scene-text'><p>{_esc(text)}</p></div>")
            body.append("</div>")
            body.append(self._stage_jump_html())
            if choices:
                for i, choice in enumerate(choices, 1):
                    body.append(
                        f"<form method='post' action='/story'>"
                        f"<input type='hidden' name='choice' value='{i}'>"
                        f"<input type='submit' value='{_esc(choice['label'])}'></form>")
            else:
                body.append("<p><strong>That's the whole story.</strong> "
                            "Week by week, you built it — now build it for real "
                            "in the lab.</p>"
                            "<p><a href='/lab/storage'>Open the Storage lab</a></p>")
            if flags:
                body.append("<p class='muted'>Decisions so far: "
                            + ", ".join(f"{_esc(k)} = {_esc(v)}"
                                        for k, v in sorted(flags.items(),
                                                           key=lambda kv: str(kv[0])))
                            + "</p>")
            body.append("<form method='post' action='/story'>"
                        "<input type='hidden' name='restart' value='1'>"
                        "<input type='submit' value='Restart the story "
                        "(keeps your business)'></form>")
            self._send_html(self._page(f"The story of {profile['name']}",
                                       "".join(body), "/story"))

        def _story_waiting_html(self, state, profile):
            """Waiting page HTML while the shopkeeper's scenes are being
            drawn, or None when the story itself should be served.

            The hero has to be in scene 1: while the business's own
            pictures are not all drawn yet, the story is not shown on the
            generic pictures — the student waits here instead. A render
            that failed (and that the student has not already accepted)
            shows the plain-language failure here; once accepted, the
            story falls back to the standard pictures.
            """
            char = profile.get("character")
            if not char:
                return None
            slug = inventory.business_slug(profile)
            file_st = _read_scene_render(state)
            same = (file_st.get("slug") == slug
                    and file_st.get("character") == char)
            if (_business_scenes_complete(slug) and same
                    and file_st.get("state") == "done"):
                return None
            # A "running" status left behind by a dead server is stale —
            # the render died with it — so start again instead of waiting
            # forever. A render is also stale after 30 minutes (the
            # renderer's own timeout).
            running = False
            if same and file_st.get("state") == "running":
                started = file_st.get("started") or 0
                if (file_st.get("pid") == os.getpid()
                        and time.time() - started < 1800):
                    running = True
            if type(self).render_status["state"] == "running":
                # A render is in flight in this process. It may be ours
                # (just started, status file not written yet) or another
                # business's — either way, wait: the next refresh starts
                # ours once it finishes.
                running = True
            if running:
                return self._waiting_page(profile, file_st, running=True)
            if same and file_st.get("state") == "error":
                if file_st.get("ack"):
                    return None
                return self._waiting_page(profile, file_st, running=False)
            # Never drawn, stale, or the character changed: draw them now.
            _start_render(str(state.root), type(self).render_status,
                          type(self).render_lock, slug, char,
                          f"Drawing {profile['name']}'s scenes…")
            return self._waiting_page(profile, file_st, running=True)

        def _waiting_page(self, profile, file_st, running):
            """'Getting your scenes ready…' — the story's waiting room.

            Shown instead of the story while the shopkeeper's scenes are
            being drawn, or when the draw failed. Plain language, no
            jargon: the student just waits here (the page reloads itself)
            or, on a failure, goes on with the standard pictures.
            """
            hero = (profile.get("character") or {}).get("name") or "your shopkeeper"
            if running:
                started = file_st.get("started") or time.time()
                elapsed = max(0, int(time.time() - started))
                class_st = type(self).render_status
                same = (file_st.get("slug") == inventory.business_slug(profile)
                        and file_st.get("character") == profile.get("character"))
                progress = ""
                if (same and file_st.get("state") == "running"
                        and class_st.get("state") == "running"):
                    progress = (f"<p>{class_st.get('scenes', 0)} of 34 scenes "
                                f"drawn · {elapsed}s so far</p>")
                body = (
                    "<div class='card'><h2>Getting your scenes ready…</h2>"
                    f"<p>We're drawing <strong>{_esc(hero)}</strong> into all "
                    "34 pictures of your story, so the shopkeeper in the "
                    "pictures is the one you made. This takes about 15 "
                    "seconds.</p>"
                    f"{progress}"
                    "<p class='muted'>This page brings you to the story as "
                    "soon as the pictures are ready — nothing to click.</p>"
                    "<script>setTimeout(function(){location.reload();}, 3000);"
                    "</script></div>")
            else:
                body = (
                    "<div class='card'><h2>We couldn't draw your scenes "
                    "on this machine</h2>"
                    "<p>The story will use the standard pictures for now — "
                    "your shopkeeper is saved, and nothing else changes. "
                    "If Blender is installed, try drawing them again "
                    "below.</p>"
                    "<details><summary>What went wrong</summary>"
                    f"<pre class='muted'>{_esc(file_st.get('message', ''))}</pre>"
                    "</details>"
                    "<p><form method='post' action='/story-retry'>"
                    "<input type='submit' value='Try drawing them again'>"
                    "</form></p>"
                    "<p><a href='/story?fallback=1'>Continue to the story</a></p>"
                    "</div>")
            return self._page(f"The story of {profile['name']}", body, "/story")

        def _story_submit(self):
            state = self._state()
            form = self._form()
            if self._field(form, "action") == "pick-preset":
                preset = self._field(form, "preset")
                if preset not in venture.PRESETS:
                    self._redirect("/story")
                    return
                profile = venture.preset_profile(preset)
                profile["story_scene"] = "day_one"
                profile["story_visited"] = []
                profile["story_flags"] = {}
                venture.save(state, profile)
                self._redirect("/character")
                return
            profile = venture.load(state)
            if not profile:
                self._redirect("/story")
                return
            if self._field(form, "restart") == "1":
                profile["story_scene"] = "day_one"
                profile["story_visited"] = []
                profile["story_flags"] = {}
                venture.save(state, profile)
                self._redirect("/story")
                return
            scene_id, visited = _story_state(profile)
            try:
                pick = int(self._field(form, "choice"))
                nxt = story.step(profile, scene_id, pick)
            except (ValueError, KeyError) as e:
                type(self).last_error = str(e)
                self._redirect("/story")
                return
            profile["story_scene"] = nxt or scene_id
            if scene_id not in visited:
                visited = visited + [scene_id]
            if nxt and nxt not in visited:
                visited = visited + [nxt]
            profile["story_visited"] = visited
            venture.save(state, profile)
            self._redirect("/story")


        # -- character (create your shopkeeper) --------------------------------
        def _route_character_get(self):
            state = self._state()
            profile = venture.load(state)
            if not profile:
                self._redirect("/story")
                return
            ch = character_creator.CharacterProfile.from_dict(
                profile.get("character") or {})
            preview = self._preview_b64(ch) if profile.get("character") else None
            self._send_html(self._page(
                "Create your shopkeeper",
                self._character(profile, asdict(ch), preview), "/character"))

        def _preview_b64(self, ch):
            """Pose sheet (8 poses) as a base64 PNG for the page to show."""
            fd, tmp = tempfile.mkstemp(suffix=".png")
            os.close(fd)
            try:
                character_creator.render_sheet(ch, tmp, scale=4)
                with open(tmp, "rb") as f:
                    return base64.b64encode(f.read()).decode("ascii")
            finally:
                os.unlink(tmp)

        def _character_from_form(self, form):
            """Build a (cleaned) character from the form. A filled #hex box
            wins over the colour dropdown; a typed gender wins over it too.
            Unknown values fall back to safe defaults in cleaned()."""
            raw = {"name": self._field(form, "name")}
            for field, _title, _options in character_creator._MENU:
                raw[field] = self._field(form, field)
            for field in ("skin_tone", "hair_color", "eye_color", "top_color",
                          "bottom_color", "shoe_color", "accessory_color"):
                hx = self._field(form, field + "_hex").strip()
                if re.fullmatch(r"#[0-9a-fA-F]{6}", hx):
                    raw[field] = hx.lower()
            custom = self._field(form, "gender_custom").strip()
            if custom:
                raw["gender"] = custom
            return character_creator.CharacterProfile.from_dict(raw)

        def _character(self, profile, values, preview_b64, note=""):
            """The shopkeeper step: build the character who stars in the
            story's pictures. Optional — skipping keeps the default
            shopkeeper and never blocks the story."""
            labels = {"body_type": "Body type", "skin_tone": "Skin tone",
                      "hair_style": "Hair style", "hair_color": "Hair colour",
                      "eye_color": "Eye colour", "top": "Top",
                      "top_color": "Top colour", "bottom": "Bottom",
                      "bottom_color": "Bottom colour", "shoes": "Shoes",
                      "shoe_color": "Shoe colour", "accessory": "Accessory",
                      "accessory_color": "Accessory colour"}
            colour_fields = ("skin_tone", "hair_color", "eye_color",
                             "top_color", "bottom_color", "shoe_color",
                             "accessory_color")

            def select(name, options, current):
                opts = "".join(
                    f"<option value='{_esc(o)}'"
                    f"{' selected' if o == current else ''}>{_esc(o)}</option>"
                    for o in options)
                return f"<select name='{name}'>{opts}</select>"

            parts = []
            if note:
                parts.append(f"<p class='note'>{_esc(note)}</p>")
            parts.append(
                "<div class='card'><h2>Create your shopkeeper</h2>"
                "<p>Your story's pictures star a shopkeeper — make them yours. "
                "Pick how they look, preview them in all eight poses, and save. "
                "This step is just for fun: <strong>skipping is fine</strong> — "
                "the story goes on with the default shopkeeper either way. If "
                "you already have a shopkeeper, this page shows them: change "
                "anything and save, or skip to go back to the default.</p></div>")
            if preview_b64:
                parts.append(
                    "<div class='card'><h2>Your shopkeeper</h2>"
                    f"<img src='data:image/png;base64,{preview_b64}' "
                    f"alt='Your shopkeeper in eight poses' style='max-width:100%'>"
                    "<p class='muted'>Idle, pointing, waving, cheering, worried, "
                    "shrugging, hands on hips, carrying — the same character "
                    "shows up in every scene, feeling the moment.</p></div>")
            rows = [f"<label>Shopkeeper's name: <input type='text' name='name' "
                    f"value='{_esc(values.get('name', 'Shopkeeper'))}' "
                    f"maxlength='24'></label><br>"]
            genders = list(character_creator.GENDERS)
            cur_gender = values.get("gender", "nonbinary")
            custom_gender = cur_gender if cur_gender not in genders else ""
            rows.append(
                f"<label>Gender: {select('gender', genders, cur_gender if cur_gender in genders else genders[0])} "
                f"or type your own: <input type='text' name='gender_custom' "
                f"value='{_esc(custom_gender)}' size='12'></label><br>")
            for field, _title, options in character_creator._MENU:
                if field == "gender":
                    continue
                current = values.get(field, "")
                if field in colour_fields:
                    hex_val = current if current.startswith("#") else ""
                    sel_val = current if current in options else options[0]
                    rows.append(
                        f"<label>{labels[field]}: {select(field, options, sel_val)} "
                        f"or a #hex colour: <input type='text' name='{field}_hex' "
                        f"value='{_esc(hex_val)}' size='8' placeholder='#rrggbb'>"
                        f"</label><br>")
                else:
                    rows.append(
                        f"<label>{labels[field]}: "
                        f"{select(field, options, current if current in options else options[0])}"
                        f"</label><br>")
            parts.append(
                "<div class='card'><h2>How do they look?</h2>"
                "<form method='post' action='/character'>"
                + "".join(rows) +
                "<p><button type='submit' name='action' value='preview'>"
                "Preview</button> "
                "<button type='submit' name='action' value='random'>"
                "Roll a random shopkeeper</button> "
                "<button type='submit' name='action' value='save'>"
                "Save my shopkeeper</button></p>"
                "<p><button type='submit' name='action' value='skip'>"
                "Skip, use the default shopkeeper</button></p>"
                "</form></div>")
            return "".join(parts)

        def _character_submit(self):
            state = self._state()
            profile = venture.load(state)
            if not profile:
                self._redirect("/story")
                return
            form = self._form()
            action = self._field(form, "action")
            if action == "skip":
                profile.pop("character", None)
                venture.save(state, profile)
                self._redirect("/story")
                return
            if action == "random":
                ch = character_creator.CharacterProfile.randomized()
                self._send_html(self._page(
                    "Create your shopkeeper",
                    self._character(profile, asdict(ch), self._preview_b64(ch),
                                    "A random shopkeeper — preview them above, "
                                    "change anything, then save."),
                    "/character"))
                return
            ch = self._character_from_form(form)
            if action == "preview":
                self._send_html(self._page(
                    "Create your shopkeeper",
                    self._character(profile, asdict(ch), self._preview_b64(ch)),
                    "/character"))
                return
            if action == "save":
                profile["character"] = asdict(ch)
                venture.save(state, profile)
                self._maybe_render_scenes(state, profile)
                self._redirect("/story")
                return
            self._redirect("/character")

        def _maybe_render_scenes(self, state, profile):
            """Draw this business's scenes with the saved shopkeeper, if
            they are not drawn already. Skips when the finished render
            for this exact character is already on disk; never starts a
            second render while one is running. The story page waits for
            the render and then opens on the hero's pictures."""
            slug = inventory.business_slug(profile)
            char = profile.get("character")
            if not char:
                return
            file_st = _read_scene_render(state)
            if (file_st.get("state") == "done"
                    and file_st.get("slug") == slug
                    and file_st.get("character") == char
                    and _business_scenes_complete(slug)):
                return
            _start_render(str(state.root), type(self).render_status,
                          type(self).render_lock, slug, char,
                          f"Drawing {profile['name']}'s scenes…")

        def _story_retry_submit(self):
            """'Try drawing them again' from the waiting page: clear the
            accepted-failure flag and draw the scenes again."""
            state = self._state()
            profile = venture.load(state)
            if not profile or not profile.get("character"):
                self._redirect("/story")
                return
            with type(self).render_lock:
                file_st = _read_scene_render(state)
                file_st["ack"] = False
                _write_scene_render(state, file_st)
            self._maybe_render_scenes(state, profile)
            self._redirect("/story")

        # -- lab -----------------------------------------------------------
        # Eight labs, one per concept, at concept slugs — each with its own
        # explicit GET + POST handler below, each calling ONLY its own lab
        # module under lunchrush/labs/. There is no generic /lab/<n>
        # dispatcher: /lab/boundary, /lab/storage, /lab/compute,
        # /lab/networking, /lab/scaling, /lab/iam, /lab/cicd and
        # /lab/monitoring are eight separate routes. Shared code here is
        # presentation only (page layout, MCQ option/feedback HTML) — the
        # lab logic (steps, faults, rubric, state) lives in each module.
        # No "Stage N" wording anywhere on the Lab tab or a lab page:
        # labs are named by concept only. The stage-to-concept mapping
        # lives on the Stages tab. A lab module that is not built yet
        # shows an honest card instead of a crash.
        def _lab_index(self):
            """The lab index: all 8 labs by concept, in order, each with
            its business problem and whether its lab is runnable yet."""
            parts = [
                "<p>Eight labs, one per concept, in the order the story "
                "meets them. Each lab is the hands-on build for its "
                "concept — set it up, check it with the rubric, break it "
                "on purpose, fix it, and prove it again.</p>"]
            for i, (slug, concept) in enumerate(_LAB_CONCEPTS):
                stage = stages.STAGES[i]
                mod = _load_lab_module(slug)
                if mod is None:
                    status_line = "not built yet"
                    thumb = ""
                else:
                    try:
                        st = mod.status(self._state()) or {}
                        passed, total, _r = st.get("rubric") or (0, 0, [])
                    except Exception:
                        status_line = "not built yet"
                    else:
                        status_line = (f"runnable — rubric {passed}/{total}"
                                       if total else "runnable")
                    first_img = next(
                        (s.get("image") for s in
                         (getattr(mod, "STEPS", []) or [])
                         if s.get("image")), None)
                    thumb = (f"<img class='scene-img' "
                             f"src='/images/{_esc(first_img)}.png' "
                             f"alt=''>" if first_img else "")
                parts.append(
                    f"<div class='card'>{thumb}<h2>{_esc(concept)}</h2>"
                    f"<p><strong>Business problem:</strong> "
                    f"{_esc(stage['business_problem'])}</p>"
                    f"<p><strong>Lab status:</strong> {_esc(status_line)}</p>"
                    f"<p><a href='/lab/{_esc(slug)}'>Open the {_esc(concept)} lab</a></p></div>")
            return "".join(parts)

        def _lab_not_built_html(self, slug, concept):
            """Honest card for a lab whose module has not landed yet."""
            return (
                f"<div class='card'><h2>Lab — {_esc(concept)}: not built yet</h2>"
                f"<p>This lab is not built yet. Its lesson pack is written "
                f"and its story scenes play in the <a href='/story'>Story</a> "
                f"tab — but there is no runnable lab here yet, so there is "
                f"nothing to build, break, or fix on this page.</p>"
                f"<p><a href='/lab'>Back to the lab index</a></p></div>")

        def _lab_page_from_module(self, mod, state, out, slug):
            """One lab page, rendered from its module: ease-in first, then
            numbered steps with their story pictures, the rubric, the
            fault/fix forms, and the MCQ tutor section. ``out`` is the
            lab's one-shot store (last action + tutor feedback, keyed by
            fault so a fix never shows stale feedback)."""
            profile = venture.load_or_default(state)
            try:
                st = mod.status(state) or {}
            except Exception:
                st = {}
            ready = bool(st.get("ready"))
            fault = st.get("fault")
            passed, total, results = st.get("rubric") or (0, 0, [])
            steps = list(getattr(mod, "STEPS", []) or [])
            steps_done = set(st.get("steps_done") or [])
            current_id = next((s["id"] for s in steps
                               if s["id"] not in steps_done), None)
            slug_dir = inventory.business_slug(profile)
            body = []
            subtitle = getattr(mod, "SUBTITLE", "") or ""
            head = f"Lab — {mod.TITLE}" + (f": {subtitle}" if subtitle else "")
            body.append(
                f"<div class='card'><h2>{_esc(head)}</h2>"
                f"<p>{_esc(mod.EASE_IN)}</p></div>")
            label = getattr(mod, "LABEL", "") or ""
            if label:
                body.append(
                    f"<p class='muted'>What runs here: {_esc(label)}</p>")
            detail = st.get("detail")
            if detail:
                body.append(f"<p>{_esc(detail)}</p>")
            else:
                body.append(
                    f"<p><strong>{_esc(profile['name'])}</strong> — "
                    f"{'ready' if ready else 'not started yet'}"
                    + (f" · active fault: <strong>{_esc(fault)}</strong>"
                       if fault else " · no fault active") + "</p>")
            if total:
                rows = "".join(
                    f"<tr><td>{_esc(name)}</td>"
                    f"<td class='{'pass' if ok else 'fail'}'>"
                    f"{'PASS' if ok else 'FAIL'}</td>"
                    f"<td>{_esc(detail)}</td></tr>"
                    for name, ok, detail in results)
                rubric_html = (f"<table><tr><th>Check</th><th>Result</th>"
                               f"<th>Detail</th></tr>{rows}</table>"
                               f"<p><strong>Result: {passed}/{total} checks passed.</strong></p>")
            else:
                rubric_html = ""
            for number, step in enumerate(steps, 1):
                img_id = step.get("image")
                img, _src = (story.scene_image(img_id, slug_dir)
                             if img_id else (None, None))
                cls = ("scene-block step-current"
                       if step["id"] == current_id else "scene-block")
                tag = " — You are here" if step["id"] == current_id else ""
                tick = "✓ " if step["id"] in steps_done else ""
                alt = step.get("image_alt") or step["title"]
                inner = ""
                actions = step.get("actions") or [
                    {"action": "do-step", "label": step.get("button", "Do it"),
                     "step": step["id"]}]
                for act in actions:
                    sel = act.get("select")
                    sel_html = ""
                    if sel:
                        opts = "".join(
                            f"<option value='{_esc(o)}'>{_esc(o)}</option>"
                            for o in sel["options"])
                        sel_html = (f"<label>{_esc(act['label'])}: "
                                    f"<select name='{_esc(sel['name'])}'>{opts}</select></label> ")
                    hidden = (f"<input type='hidden' name='step' value='{_esc(act['step'])}'>"
                              if act.get("step") else "")
                    inner += (f"<form method='post' action='/lab/{_esc(slug)}'>"
                              f"<input type='hidden' name='action' value='{_esc(act['action'])}'>"
                              f"{hidden}{sel_html}"
                              f"<input type='submit' value='{_esc(act['label'])}'></form>")
                if step["id"] == "check":
                    inner += rubric_html
                parts = [f"<div class='{cls}'>"]
                if img is not None:
                    parts.append(f"<img class='scene-img' "
                                 f"src='/images/{_esc(img_id)}.png' "
                                 f"alt='{_esc(alt)}'>")
                else:
                    parts.append(f"<div class='img-missing'>"
                                 f"<strong>{_esc(alt)}</strong>"
                                 f"<br>Image coming — 8-bit art for this scene</div>")
                parts.append(f"<div class='scene-text'>"
                             f"<p><strong>Step {number} — {tick}{_esc(step['title'])}"
                             f"{_esc(tag)}</strong></p>"
                             f"<p>{_esc(step['blurb'])}</p>"
                             f"{_step_labels_html(mod, step['id'])}"
                             f"{inner}</div></div>")
                body.append("".join(parts))
            if total and "check" not in [s["id"] for s in steps]:
                body.append(rubric_html)
            questions = None
            if fault:
                questions = (getattr(mod, "TUTOR_QUESTIONS", {}) or {}).get(fault)
            if not questions:
                questions = list(getattr(mod, "GENERIC_QUESTIONS", []) or [])
            body.append("<h2>Tutor — diagnostic questions, multiple choice</h2>"
                        "<p>Pick the option you believe is right. A wrong "
                        "pick gets explained, so you can try again — the "
                        "tutor never gives the answer away.</p>")
            feedback = out.get("tutor_feedback", {})
            fault_key = fault or "generic"
            for i, question in enumerate(questions):
                fb = feedback.get(f"{fault_key}:{i}")
                fb_html = ""
                if fb:
                    if isinstance(fb, dict) and fb.get("correct"):
                        q = fb["question"]
                        fb_html = (f"<p>{_esc(fb['shown'])}</p>"
                                   f"<p>Correct — "
                                   f"{tutor.LETTERS[q['correct']]}.</p>"
                                   + _why_right_html(q)
                                   + _why_not_html(q))
                    elif isinstance(fb, dict):
                        fb_html = (f"<p>{_esc(fb['text']).replace(chr(10), '<br>')}</p>")
                    else:
                        fb_html = (f"<p>{_esc(fb).replace(chr(10), '<br>')}</p>")
                opts = "".join(
                    _mcq_option_html(question, j, opt)
                    for j, opt in enumerate(question["options"]))
                body.append(f"<div class='card'>"
                            + f"<p><strong>Tutor:</strong> "
                            f"{_esc(question['q'])}</p>"
                            + fb_html
                            + f"<form method='post' action='/lab/{_esc(slug)}'>"
                              f"<input type='hidden' name='action' value='tutor-answer'>"
                              f"<input type='hidden' name='q' value='{i}'>"
                              f"{opts}"
                              f"<input type='submit' value='Answer'></form></div>")
            if out.get("output"):
                body.append(f"<h2>Last action</h2><pre>{_esc(out['output'])}</pre>")
            if state.telemetry_path.exists():
                lines = [ln for ln in state.telemetry_path.read_text().splitlines()
                         if ln.strip()][-8:]
                rows = []
                for ln in lines:
                    try:
                        r = json.loads(ln)
                        rows.append(f"{_esc(r['op'])}: {r['latency_ms']:.2f} ms, "
                                    f"simulated cost ${r['cost_usd_simulated']:.8f}  "
                                    f"{_esc(r.get('detail', ''))}")
                    except (ValueError, KeyError):
                        continue
                if rows:
                    body.append("<h2>Telemetry (latest)</h2><pre>"
                                + chr(10).join(rows) + "</pre>")
            body.append("<p class='muted'>Every button above runs the lab's "
                        "own code — the same code the matching terminal "
                        "command runs.</p>")
            return "".join(body)

        def _lab_tutor_answer(self, mod, state, form, store, slug):
            """Grade one MCQ pick on a lab page, storing the feedback in
            ``store`` keyed by fault — the same pattern the Storage lab
            has always used: a correct pick keeps its question (with its
            pictures) in the feedback, a wrong pick stays text-only, and
            feedback survives the next submit. The fault comes from this
            lab module's own status, not state meta — only the Storage
            lab keeps its fault there."""
            try:
                fault = (mod.status(state) or {}).get("fault")
            except Exception:
                fault = None
            if fault is None:
                fault = state.load_meta().get("fault")
            questions = None
            if fault:
                questions = (getattr(mod, "TUTOR_QUESTIONS", {}) or {}).get(fault)
            if not questions:
                questions = list(getattr(mod, "GENERIC_QUESTIONS", []) or [])
            try:
                qi = int(self._field(form, "q"))
                question = questions[qi]
            except (ValueError, IndexError):
                store["output"] = "Tutor: that question is gone — reload the lab page."
                return
            answer = self._field(form, "answer")
            picked, verdict = tutor.check_mcq(question, answer)
            if picked is None:
                shown = f"You: {answer or '(no option picked)'}"
            else:
                shown = (f"You picked {tutor.LETTERS[picked]}: "
                         f"{question['options'][picked]}")
            fault_key = fault or "generic"
            store.setdefault("tutor_feedback", {})[f"{fault_key}:{qi}"] = {
                "shown": shown,
                "text": chr(10).join([shown, verdict]),
                "question": question,
                "picked": picked,
                "correct": picked is not None
                           and picked == question["correct"],
            }
            store["output"] = chr(10).join(
                [f"Tutor question {qi + 1}: {question['q']}", shown, verdict])

        def _lab_store(self, slug):
            """One-shot store for one lab's page (last action + tutor
            feedback), so labs never leak feedback into each other."""
            if slug == "storage":
                return type(self).last_lab
            return type(self).last_lab_by_slug.setdefault(slug, {})

        # -- Boundary lab --------------------------------------------------
        def _lab_boundary_get(self):
            mod = _load_lab_module("boundary")
            if mod is None:
                self._send_html(self._page(
                    "Lab — Boundary",
                    self._lab_not_built_html("boundary", "Boundary"),
                    "/lab/boundary"))
                return
            self._send_html(self._page(
                f"Lab — {mod.TITLE}",
                self._lab_page_from_module(
                    mod, self._state(), self._lab_store("boundary"), "boundary"),
                "/lab/boundary"))

        def _lab_boundary_submit(self):
            state = self._state()
            mod = _load_lab_module("boundary")
            if mod is None:
                self._redirect("/lab/boundary")
                return
            form = self._form()
            action = self._field(form, "action")
            store = self._lab_store("boundary")
            feedback = store.get("tutor_feedback", {})
            store.clear()
            store["tutor_feedback"] = feedback
            if action == "do-step":
                store["output"] = _lab_call(mod.do_step, state,
                                            self._field(form, "step"))
            elif action == "inject-fault":
                store["output"] = _lab_call(mod.inject_fault, state,
                                            self._field(form, "fault"))
            elif action == "fix":
                store["output"] = _lab_call(mod.fix, state)
            elif action == "tutor-answer":
                self._lab_tutor_answer(mod, state, form, store, "boundary")
            else:
                store["output"] = f"Unknown lab action: {action}"
            self._redirect("/lab/boundary")

        # -- Storage lab ---------------------------------------------------
        def _lab_storage_get(self):
            mod = _load_lab_module("storage")
            if mod is None:
                self._send_html(self._page(
                    "Lab — Storage",
                    self._lab_not_built_html("storage", "Storage"),
                    "/lab/storage"))
                return
            self._send_html(self._page(
                f"Lab — {mod.TITLE}: {mod.SUBTITLE}",
                self._lab_page_from_module(
                    mod, self._state(), self._lab_store("storage"), "storage"),
                "/lab/storage"))

        def _lab_storage_submit(self):
            state = self._state()
            mod = _load_lab_module("storage")
            if mod is None:
                self._redirect("/lab/storage")
                return
            form = self._form()
            action = self._field(form, "action")
            store = self._lab_store("storage")
            feedback = store.get("tutor_feedback", {})
            store.clear()
            store["tutor_feedback"] = feedback
            if action == "provision":
                store["output"] = _lab_call(mod.do_step, state, "provision")
            elif action == "store-photos":
                store["output"] = _lab_call(mod.do_step, state, "store-photos")
            elif action == "store-orders":
                store["output"] = _lab_call(mod.do_step, state, "store-orders")
            elif action == "rubric":
                store["output"] = _lab_call(mod.do_step, state, "rubric")
            elif action == "inject-fault":
                store["output"] = _lab_call(mod.inject_fault, state,
                                            self._field(form, "fault"))
            elif action == "fix":
                store["output"] = _lab_call(mod.fix, state,
                                            self._field(form, "fix"))
            elif action == "tutor-answer":
                self._lab_tutor_answer(mod, state, form, store, "storage")
            else:
                store["output"] = f"Unknown lab action: {action}"
            self._redirect("/lab/storage")

        # -- Compute lab ---------------------------------------------------
        def _lab_compute_get(self):
            mod = _load_lab_module("compute")
            if mod is None:
                self._send_html(self._page(
                    "Lab — Compute",
                    self._lab_not_built_html("compute", "Compute"),
                    "/lab/compute"))
                return
            self._send_html(self._page(
                f"Lab — {mod.TITLE}",
                self._lab_page_from_module(
                    mod, self._state(), self._lab_store("compute"), "compute"),
                "/lab/compute"))

        def _lab_compute_submit(self):
            state = self._state()
            mod = _load_lab_module("compute")
            if mod is None:
                self._redirect("/lab/compute")
                return
            form = self._form()
            action = self._field(form, "action")
            store = self._lab_store("compute")
            feedback = store.get("tutor_feedback", {})
            store.clear()
            store["tutor_feedback"] = feedback
            if action == "do-step":
                store["output"] = _lab_call(mod.do_step, state,
                                            self._field(form, "step"))
            elif action == "inject-fault":
                store["output"] = _lab_call(mod.inject_fault, state,
                                            self._field(form, "fault"))
            elif action == "fix":
                store["output"] = _lab_call(mod.fix, state)
            elif action == "tutor-answer":
                self._lab_tutor_answer(mod, state, form, store, "compute")
            else:
                store["output"] = f"Unknown lab action: {action}"
            self._redirect("/lab/compute")

        # -- Networking lab ------------------------------------------------
        def _lab_networking_get(self):
            mod = _load_lab_module("networking")
            if mod is None:
                self._send_html(self._page(
                    "Lab — Networking",
                    self._lab_not_built_html("networking", "Networking"),
                    "/lab/networking"))
                return
            self._send_html(self._page(
                f"Lab — {mod.TITLE}",
                self._lab_page_from_module(
                    mod, self._state(), self._lab_store("networking"), "networking"),
                "/lab/networking"))

        def _lab_networking_submit(self):
            state = self._state()
            mod = _load_lab_module("networking")
            if mod is None:
                self._redirect("/lab/networking")
                return
            form = self._form()
            action = self._field(form, "action")
            store = self._lab_store("networking")
            feedback = store.get("tutor_feedback", {})
            store.clear()
            store["tutor_feedback"] = feedback
            if action == "do-step":
                store["output"] = _lab_call(mod.do_step, state,
                                            self._field(form, "step"))
            elif action == "inject-fault":
                store["output"] = _lab_call(mod.inject_fault, state,
                                            self._field(form, "fault"))
            elif action == "fix":
                store["output"] = _lab_call(mod.fix, state)
            elif action == "tutor-answer":
                self._lab_tutor_answer(mod, state, form, store, "networking")
            else:
                store["output"] = f"Unknown lab action: {action}"
            self._redirect("/lab/networking")

        # -- Scaling lab ---------------------------------------------------
        def _lab_scaling_get(self):
            mod = _load_lab_module("scaling")
            if mod is None:
                self._send_html(self._page(
                    "Lab — Scaling",
                    self._lab_not_built_html("scaling", "Scaling"),
                    "/lab/scaling"))
                return
            self._send_html(self._page(
                f"Lab — {mod.TITLE}",
                self._lab_page_from_module(
                    mod, self._state(), self._lab_store("scaling"), "scaling"),
                "/lab/scaling"))

        def _lab_scaling_submit(self):
            state = self._state()
            mod = _load_lab_module("scaling")
            if mod is None:
                self._redirect("/lab/scaling")
                return
            form = self._form()
            action = self._field(form, "action")
            store = self._lab_store("scaling")
            feedback = store.get("tutor_feedback", {})
            store.clear()
            store["tutor_feedback"] = feedback
            if action == "do-step":
                store["output"] = _lab_call(mod.do_step, state,
                                            self._field(form, "step"))
            elif action == "inject-fault":
                store["output"] = _lab_call(mod.inject_fault, state,
                                            self._field(form, "fault"))
            elif action == "fix":
                store["output"] = _lab_call(mod.fix, state)
            elif action == "tutor-answer":
                self._lab_tutor_answer(mod, state, form, store, "scaling")
            else:
                store["output"] = f"Unknown lab action: {action}"
            self._redirect("/lab/scaling")

        # -- IAM lab -------------------------------------------------------
        def _lab_iam_get(self):
            mod = _load_lab_module("iam")
            if mod is None:
                self._send_html(self._page(
                    "Lab — IAM",
                    self._lab_not_built_html("iam", "IAM"),
                    "/lab/iam"))
                return
            self._send_html(self._page(
                f"Lab — {mod.TITLE}",
                self._lab_page_from_module(
                    mod, self._state(), self._lab_store("iam"), "iam"),
                "/lab/iam"))

        def _lab_iam_submit(self):
            state = self._state()
            mod = _load_lab_module("iam")
            if mod is None:
                self._redirect("/lab/iam")
                return
            form = self._form()
            action = self._field(form, "action")
            store = self._lab_store("iam")
            feedback = store.get("tutor_feedback", {})
            store.clear()
            store["tutor_feedback"] = feedback
            if action == "do-step":
                store["output"] = _lab_call(mod.do_step, state,
                                            self._field(form, "step"))
            elif action == "inject-fault":
                store["output"] = _lab_call(mod.inject_fault, state,
                                            self._field(form, "fault"))
            elif action == "fix":
                store["output"] = _lab_call(mod.fix, state)
            elif action == "tutor-answer":
                self._lab_tutor_answer(mod, state, form, store, "iam")
            else:
                store["output"] = f"Unknown lab action: {action}"
            self._redirect("/lab/iam")

        # -- CI/CD lab -----------------------------------------------------
        def _lab_cicd_get(self):
            mod = _load_lab_module("cicd")
            if mod is None:
                self._send_html(self._page(
                    "Lab — CI/CD",
                    self._lab_not_built_html("cicd", "CI/CD"),
                    "/lab/cicd"))
                return
            self._send_html(self._page(
                f"Lab — {mod.TITLE}",
                self._lab_page_from_module(
                    mod, self._state(), self._lab_store("cicd"), "cicd"),
                "/lab/cicd"))

        def _lab_cicd_submit(self):
            state = self._state()
            mod = _load_lab_module("cicd")
            if mod is None:
                self._redirect("/lab/cicd")
                return
            form = self._form()
            action = self._field(form, "action")
            store = self._lab_store("cicd")
            feedback = store.get("tutor_feedback", {})
            store.clear()
            store["tutor_feedback"] = feedback
            if action == "do-step":
                store["output"] = _lab_call(mod.do_step, state,
                                            self._field(form, "step"))
            elif action == "inject-fault":
                store["output"] = _lab_call(mod.inject_fault, state,
                                            self._field(form, "fault"))
            elif action == "fix":
                store["output"] = _lab_call(mod.fix, state)
            elif action == "tutor-answer":
                self._lab_tutor_answer(mod, state, form, store, "cicd")
            else:
                store["output"] = f"Unknown lab action: {action}"
            self._redirect("/lab/cicd")

        # -- Monitoring lab ------------------------------------------------
        def _lab_monitoring_get(self):
            mod = _load_lab_module("monitoring")
            if mod is None:
                self._send_html(self._page(
                    "Lab — Monitoring",
                    self._lab_not_built_html("monitoring", "Monitoring"),
                    "/lab/monitoring"))
                return
            self._send_html(self._page(
                f"Lab — {mod.TITLE}",
                self._lab_page_from_module(
                    mod, self._state(), self._lab_store("monitoring"), "monitoring"),
                "/lab/monitoring"))

        def _lab_monitoring_submit(self):
            state = self._state()
            mod = _load_lab_module("monitoring")
            if mod is None:
                self._redirect("/lab/monitoring")
                return
            form = self._form()
            action = self._field(form, "action")
            store = self._lab_store("monitoring")
            feedback = store.get("tutor_feedback", {})
            store.clear()
            store["tutor_feedback"] = feedback
            if action == "do-step":
                store["output"] = _lab_call(mod.do_step, state,
                                            self._field(form, "step"))
            elif action == "inject-fault":
                store["output"] = _lab_call(mod.inject_fault, state,
                                            self._field(form, "fault"))
            elif action == "fix":
                store["output"] = _lab_call(mod.fix, state)
            elif action == "tutor-answer":
                self._lab_tutor_answer(mod, state, form, store, "monitoring")
            else:
                store["output"] = f"Unknown lab action: {action}"
            self._redirect("/lab/monitoring")

    return Handler


def _render_worker(state_dir, status, lock, slug=None, character=None):
    """Background scene render (runs off the request thread, so the GUI
    stays responsive while Blender works). Updates the shared status dict
    the story page reads — running (scene count) -> done / error —
    and the durable scene_render.json in the state dir, which the story
    page reads to decide whether to wait for the render or show the
    story. ``slug``/``character`` identify whose render this is; when
    omitted they are read from the saved venture."""
    from .state import State as _State

    state = _State(state_dir)
    if slug is None or character is None:
        try:
            _profile = venture.load_or_default(state)
            slug = slug or inventory.business_slug(_profile)
            if character is None:
                character = _profile.get("character")
        except Exception:  # noqa: BLE001 - the render below reports the real failure
            pass

    def _file(**kw):
        with lock:
            current = _read_scene_render(state)
            current.update(kw)
            _write_scene_render(state, current)

    _file(state="running", slug=slug, scenes=0,
          message="Drawing your scenes…", started=time.time(),
          seconds=None, pid=os.getpid(), character=character, ack=False)

    def _line(line):
        if line.startswith("rendered "):
            with lock:
                status["scenes"] += 1

    try:
        result = render_scenes.render_current_business(state, on_line=_line)
    except Exception as e:  # noqa: BLE001 - the page must show the failure, not crash
        with lock:
            status.update({"state": "error", "message": f"Render failed: {e}"})
        _file(state="error", slug=slug, message=f"Render failed: {e}",
              seconds=None)
        return
    with lock:
        status.update({
            "state": "done", "scenes": result["scenes"],
            "seconds": result["seconds"],
            "message": (f"Done — {result['scenes']} scenes for "
                        f"{result['business']} in {result['seconds']:.0f}s. "
                        f"Saved to {result['out_dir']}. Contact sheet and "
                        f"profile.json in {result['previews_dir']}.")})
    _file(state="done", slug=slug, scenes=result["scenes"],
          seconds=result["seconds"],
          message=f"Done — {result['scenes']} scenes in "
                  f"{result['seconds']:.0f}s.")


def serve(port=8000, state_dir=DEFAULT_DIR, host="127.0.0.1"):
    """Start the GUI. Tries port, then the next free ones.

    host stays 127.0.0.1 for local runs. Containers pass 0.0.0.0 so the
    port is reachable from outside the container (a 127.0.0.1 bind inside
    a container accepts no traffic from its own network interface).
    """
    handler = make_handler(state_dir)
    server = None
    taken = port
    for candidate in range(port, port + 11):
        try:
            server = ThreadingHTTPServer((host, candidate), handler)
            taken = candidate
            break
        except OSError:
            continue
    if server is None:
        print(f"Could not bind any port from {port} to {port + 10}. "
              "Is something else already running there?")
        return 1
    shown_host = "127.0.0.1" if host == "0.0.0.0" else host
    url = f"http://{shown_host}:{taken}/"
    print(f"LunchRush GUI running at {url}", flush=True)
    print("Same state as the CLI — a business built here works in the "
          "terminal, and vice versa.", flush=True)
    print("Press Ctrl+C to stop.", flush=True)
    try:
        threading.Thread(target=webbrowser.open, args=(url,),
                         daemon=True).start()
    except Exception:
        pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    return 0
