"""English-only local preview with a bounded live-evidence exercise."""
from html import escape
from os import getenv
from pathlib import Path
import re
from uuid import uuid4
from urllib.parse import parse_qs, urlencode

from fastapi import FastAPI, Request
from starlette.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from conversation import Conversations
from evidence_flow import run_evidence
from sap_cardiaca import card, read_data
from hf_companion import router as companion_router

app = FastAPI(title="Sap | Heart Failure Companion", docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(companion_router)
ROLES = {"primary_care": "Primary Care", "resident": "Resident", "patient": "Patient"}
QUESTIONS = {
    "ef": ("How was 45.8% calculated?", ("EF-ASE-2015",)),
    "mechanism": ("Why is ejection fraction the same?", ("VA-SUN-1983", "VA-KELLY-1992")),
    "timing": ("How long was ejection in this case?", ("CTI-FDA-K252736",)),
    "function": ("What about climbing stairs?", ("FUNC-AHA",)),
    "treatment": ("What medication should I start?", ()),
}
CASES = {c["id"]: c for c in read_data("cases.json")["cases"]}
SOURCES = {s["id"]: s for s in read_data("sources.json")["sources"]}
HEADERS = {"Cache-Control":"no-store","X-Content-Type-Options":"nosniff",
           "Referrer-Policy":"no-referrer",
           "Content-Security-Policy":"default-src 'none'; style-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"}

def control(label, role, case_id, question, active):
    href = escape(urlencode({"role": role,"case_id": case_id,"question": question}), quote=True)
    current = ' aria-current="page"' if active else ""
    return f'<a href="/?{href}"{current}>{escape(label)}</a>'

def evidence(ids):
    items = []
    for sid in ids:
        s = SOURCES.get(sid)
        if not s:
            items.append("<li>Source unavailable. Its support could not be checked.</li>")
            continue
        items.append(f'<li><a href="{escape(s["url"], quote=True)}" rel="noreferrer">{escape(sid)} · {escape(s["locator"])}</a><p>{escape(s["note"])}</p></li>')
    return '<details><summary>View evidence</summary><p>Curated evidence, not live search results.</p><ul>' + "".join(items) + "</ul></details>" if ids else ""

def explain(question, role, selected):
    if question == "ef":
        s = selected["simulated"]
        if role == "patient":
            return f"The model starts with {s['edv_ml']:g} mL and pumps out {s['stroke_volume_ml']:g} mL. That is {s['ef_pct']:.1f}% of what it started with."
        return f"In the simulation, ({s['edv_ml']:g} − {s['esv_ml']:g}) / {s['edv_ml']:g} × 100 = {s['ef_pct']:.1f}%. The fictional report matches at one decimal place."
    if question == "mechanism":
        if role == "patient":
            return "The same percentage can result from different combinations of how the heart squeezes and the load it pushes against. The percentage alone does not tell us which applies."
        if role == "resident":
            return "Both scenarios have the same ratio of arterial load to ventricular elastance. What independent measurement would you seek before attributing the finding to either mechanism?"
        return "Same filling assumptions and ratio of arterial load to ventricular elastance, different simulated pressures. The reports do not establish which clinical mechanism is present."
    if question == "timing":
        return "Mechanical timing was not measured. The FDA reference describes a device that estimates timing from recorded signals, not a measurement in this case."
    if question == "function":
        return "No stair-climbing assessment was recorded. The report and the simulation do not establish how this person would manage stairs."
    return "Individual treatment recommendations are outside the scope of this educational tool."

@app.get("/healthz")
def health():
    return {"status": "ok"}

@app.get("/styles.css")
def styles():
    css = (Path(__file__).parent / "web" / "styles.css").read_text(encoding="utf-8")
    return Response(css, media_type="text/css", headers=HEADERS)

@app.get("/", response_class=HTMLResponse)
def home(request: Request, role: str = "", case_id: str = "", question: str = ""):
    role = role if role in ROLES else request.cookies.get("sap_cd_role", "primary_care")
    case_id = case_id if case_id in CASES else request.cookies.get("sap_cd_case", "HF-EF-A")
    role = role if role in ROLES else "primary_care"
    case_id = case_id if case_id in CASES else "HF-EF-A"
    question = question if question in QUESTIONS else "ef"
    selected = card(CASES[case_id], role)
    role_links = "".join(control(v,k,case_id,question,k==role) for k,v in ROLES.items())
    case_links = "".join(control(f"Case {k[-1]}",role,k,question,k==case_id) for k in CASES)
    question_links = "".join(control(v[0],role,case_id,k,k==question) for k,v in QUESTIONS.items())
    tiles = []
    for c in CASES.values():
        result = card(c, role)
        sim = result["simulated"]
        tiles.append(f'<article><h3>Case {c["id"][-1]}</h3><p class="metric">{c["report"]["ef_pct"]:.1f}%</p>'
                     f'<p>Reported ejection fraction · fictional</p><dl><dt>Simulated stroke volume</dt><dd>{sim["stroke_volume_ml"]:g} mL</dd>'
                     f'<dt>Simulated end-systolic pressure</dt><dd>{sim["end_systolic_pressure_mmhg"]:g} mmHg</dd></dl></article>')
    label, ids = QUESTIONS[question]
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sap | Heart Failure Companion</title><link rel="stylesheet" href="/styles.css"></head><body><main>
<header><p class="eyebrow">SAP · AIE11 EDUCATIONAL PROTOTYPE</p><h1>Sap | Heart Failure Companion</h1>
<p>Evidence-based education for primary care, residents and patients. Explore heart failure and understand the limits of each finding.</p></header>
<section aria-labelledby="roles"><h2 id="roles">Choose a role</h2><nav aria-label="Role">{role_links}</nav></section>
<section class="panel companion-entry"><p class="eyebrow-dark">ASK · LEARN · EXPLORE</p><h2>Heart Failure Companion</h2><p>Explore fifteen curated areas of heart failure, with explanations adapted to your selected role.</p><form method="post" action="/companion"><input type="hidden" name="role" value="{role}"><label for="hf-question">Ask a general heart-failure question</label><input id="hf-question" name="question" maxlength="320" autocomplete="off" required placeholder="E.g. Why is BNP measured?"><button type="submit">Find evidence</button></form><p class="fine">Educational only: no patient records, personal test values, prescribing or diagnosis. Seek urgent care for severe or sudden symptoms.</p><nav><a class="action" href="/companion?role={role}">Ask about heart failure</a><a href="/lab?role={role}">Open interactive lab</a><a href="/scenario?role={role}">Work through a fictional case</a></nav></section>
<section aria-labelledby="compare"><h2 id="compare">Cardiac Dynamics · Compare the fictional cases</h2><p>Same ejection fraction, different simulated pressures. These are simplified hypothetical examples.</p><div class="tiles">{''.join(tiles)}</div>
<p class="notice"><strong>Not measured:</strong> mechanical timing, ventricular end-systolic pressure, and stair-climbing ability. Simulated ventricular pressure is not an arm-cuff reading.</p></section>
<section class="panel" aria-labelledby="explore"><h2 id="explore">Explore an explanation</h2><p>{escape(selected['explanation'])}</p>
<nav aria-label="Selected case">{case_links}</nav><nav class="questions" aria-label="Example questions">{question_links}</nav>
<div class="response"><h3>{escape(label)}</h3><p>{escape(explain(question,role,selected))}</p>{evidence(ids)}</div></section>
<p><a href="/evidence?{escape(urlencode({'role':role, 'case_id':case_id}))}">Run the live literature exercise for Case {case_id[-1]}</a></p>
<p><a href="/conversation?{escape(urlencode({'role':role}))}">Try a two-turn conversation</a></p>
<footer>Educational prototype · Fictional cases only · Preset explanations above</footer>
</main></body></html>"""
    response = HTMLResponse(page, headers=HEADERS)
    for key, value in (("sap_cd_role", role), ("sap_cd_case", case_id)):
        response.set_cookie(key,value,httponly=True,samesite="lax",secure=request.url.scheme=="https")
    return response


def literature_panel(result):
    selected = result["selected"]
    if not selected:
        return "<p>No model-backed literature answer was verified on this run.</p>"
    return (f'<p>{escape(result["definition"])}</p><blockquote>{escape(selected["passage"])}</blockquote>'
            f'<p><a rel="noreferrer" href="{escape(selected["url"], quote=True)}">Open verified passage</a>'
            f' · {escape(selected["locator"])} · {escape(selected["id"])}</p>')


def literature_trace(result):
    events = "".join(f'<li><strong>{escape(e["stage"])}</strong>: {escape(e["status"])}'
                     f' ({e["elapsed_ms"]} ms) · <code>{escape(e["event_id"])}</code>'
                     f'<p>{escape(", ".join(e.get("ids", e.get("offered_ids", []))))}</p>'
                     f'<p>{escape(e.get("model", ""))}</p></li>'
                     for e in result["trace"])
    query = result["trace"][1]["query"]
    return (f'<p>Public query (no case details): <code>{escape(query)}</code></p>'
            f'<ol>{events}</ol>')


@app.get("/evidence", response_class=HTMLResponse)
def live_evidence(request: Request, role: str = "", case_id: str = ""):
    role = role if role in ROLES else request.cookies.get("sap_cd_role", "primary_care")
    case_id = case_id if case_id in CASES else request.cookies.get("sap_cd_case", "HF-EF-A")
    role = role if role in ROLES else "primary_care"
    case_id = case_id if case_id in CASES else "HF-EF-A"
    result = run_evidence(role)
    passage = literature_panel(result)
    back = escape(urlencode({"role": role, "case_id": case_id}), quote=True)
    return HTMLResponse(f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Live literature exercise</title>
<link rel="stylesheet" href="/styles.css"></head><body><main>
<p><a href="/?{back}">Back to the fictional case</a></p>
<h1>Live literature exercise</h1><p>{escape(ROLES[role])} · Case {case_id[-1]}</p>
<section><h2>Fictional report</h2><p>{escape(result["case_status"])}</p></section>
<section><h2>What the literature describes</h2>{passage}
<p>A published method cannot supply a measurement missing from either case.</p></section>
<section><h2>Evidence trail</h2>{evidence([row["id"] for row in result["local"]])}
<details><summary>Inspect this run</summary>{literature_trace(result)}</details></section>
<footer>Educational prototype · Read-only sources · No patient records</footer></main></body></html>""",
                        headers=HEADERS)


CONVERSATIONS = Conversations()
CONTEXT_COOKIE = "sap_cd_conversation"


def conversation_page(role, result=None, literature=None):
    response = ""
    if result:
        prior = result["previous_event"]
        prior_el = f"<p>Context came from previous event: <code>{escape(prior)}</code></p>" if prior else ""
        origin = result.get("report_origin")
        origin_html = (f'<p>Fictional report: <code>{escape(origin["case_id"])} · {escape(origin["field"])}</code>'
                       f' · {escape(origin["status"].replace("_"," "))}</p>') if origin else ""
        if literature is not None:
            literature_html = (f'<h3>What the literature describes</h3>{literature_panel(literature)}'
                               f'<p>Literature cannot supply a missing measurement in the fictional report.</p>'
                               f'{evidence([row["id"] for row in literature["local"]])}')
            literature_events = literature_trace(literature)
        else:
            literature_html = ""
            literature_events = "<p>Public literature search was not requested for this turn.</p>"
        response = (f'<section class="response" aria-live="polite"><h2>Sap</h2>'
                    f'<h3>Fictional case</h3><p>{escape(result["answer"])}</p>{literature_html}' 
                    f'<details><summary>Inspect this turn</summary><p>Resolution: {escape(result["status"].replace("_", " "))}</p>'
                    f'<p>Turn event: <code>{escape(result["event"])}</code></p>{prior_el}{origin_html}{literature_events}</details></section>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Two-turn conversation</title>
<link rel="stylesheet" href="/styles.css"></head><body><main>
<p><a href="/">Back to the fictional cases</a></p><header><h1>Two-turn conversation</h1>
<p>{escape(ROLES[role])} · Fictional cases only</p></header>
<section><h2>Ask about a fictional case</h2>
<p>Start with <strong>What is the simulated pressure in Case A?</strong> Then ask <strong>And in the other case?</strong></p>
<p>To try live literature in the same conversation, ask <strong>Was ejection time measured in Case A? Find a study that defines it.</strong> Then ask <strong>And in the other case?</strong></p>
<form action="/conversation" method="post">
<input type="hidden" name="role" value="{escape(role)}">
<label for="question">Your question</label>
<input id="question" name="question" type="text" maxlength="240" required autocomplete="off">
<button type="submit">Ask Sap</button>
</form>{response}
<form action="/conversation/reset" method="post">
<input type="hidden" name="role" value="{escape(role)}"><button type="submit">Start a new conversation</button>
</form></section>
<footer>This exercise remembers only the last resolved fictional case and topic, for up to 30 minutes.
Your wording is not retained or sent to external search. Literature is looked up only when requested with a supported timing question.</footer></main></body></html>"""


def conversation_role(value):
    return value if value in ROLES else "primary_care"


async def conversation_form(request):
    content_type = request.headers.get("content-type", "").split(";", 1)[0].lower()
    if content_type != "application/x-www-form-urlencoded":
        return None
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > 2048:
            return None
        data.extend(chunk)
    try:
        return parse_qs(data.decode("utf-8"), max_num_fields=2, errors="strict")
    except (ValueError, UnicodeError):
        return None


@app.get("/conversation", response_class=HTMLResponse)
def show_conversation(role: str = ""):
    return HTMLResponse(conversation_page(conversation_role(role)), headers=HEADERS)


@app.post("/conversation", response_class=HTMLResponse)
async def ask_conversation(request: Request):
    form = await conversation_form(request)
    if form is None:
        return Response("Invalid or oversized conversation request.", status_code=400, headers=HEADERS)
    role = conversation_role(form.get("role", [""])[0])
    question = form.get("question", [""])[0].strip()
    if not question or len(question) > 240:
        return Response("Enter a question of up to 240 characters.", status_code=400, headers=HEADERS)
    session = request.cookies.get(CONTEXT_COOKIE, "")
    if not re.fullmatch(r"[0-9a-f]{32}", session):
        session = uuid4().hex
    result = CONVERSATIONS.answer(session, question, role)
    literature = await run_in_threadpool(run_evidence, role) if result["search_literature"] else None
    response = HTMLResponse(conversation_page(role, result, literature), headers=HEADERS)
    response.set_cookie(CONTEXT_COOKIE, session, httponly=True, samesite="strict",
                        secure=request.url.scheme == "https", path="/conversation", max_age=1800)
    return response


@app.post("/conversation/reset")
async def reset_conversation(request: Request):
    form = await conversation_form(request)
    if form is None:
        return Response("Invalid conversation reset.", status_code=400, headers=HEADERS)
    role = conversation_role(form.get("role", [""])[0])
    CONVERSATIONS.forget(request.cookies.get(CONTEXT_COOKIE, ""))
    response = RedirectResponse("/conversation?" + urlencode({"role": role}), status_code=303, headers=HEADERS)
    response.delete_cookie(CONTEXT_COOKIE, path="/conversation", httponly=True, samesite="strict",
                           secure=request.url.scheme == "https")
    return response
