"""Local, bounded evidence retrieval and educational answers; no real records or external model calls."""
from html import escape
from math import isfinite
import re
from urllib.parse import parse_qs, urlencode
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from sap_cardiaca import read_data, simulate

ROLES = {"primary_care": "Primary Care", "resident": "Resident", "patient": "Patient"}
LIB = read_data("hf_library.json")
CARDS = {c["id"]: c for c in LIB["cards"]}
SOURCES = LIB["sources"]
HEADERS = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
           "Referrer-Policy": "no-referrer",
           "Content-Security-Policy": "default-src 'none'; style-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"}
router = APIRouter()
STOP = set("a an the in of is are was were do does did for about with how what which why when can could would should i me my it that this we our and or to as on heart failure hf patient patients cardiac".split())

def normalized(value):
    return " ".join(re.findall(r"[a-z0-9]+", value.lower()))

def match_phrase(q, term):
    return f" {normalized(term)} " in f" {q} "

def ranked(query):
    q = normalized(query)
    tokens = set(q.split()) - STOP
    hits = []
    for c in CARDS.values():
        scores = []
        for tag in c["tags"]:
            phrase = normalized(tag)
            tag_tokens = set(phrase.split()) - STOP
            if match_phrase(q, tag):
                scores.append((4 + len(phrase.split()) * 2, tag))
            elif len(tag_tokens) > 1 and tag_tokens.issubset(tokens):
                scores.append((3 + len(tag_tokens), tag))
        if scores:
            best = max(s[0] for s in scores)
            hits.append((best + min(3, len(scores)-1), c["id"], [tag for _, tag in scores]))
    # Explicit intent terms outrank phenotype/context keywords (e.g. medicines for HFpEF).
    priority = []
    if re.search(r"\b(?:treat|treatment|meds|medicines|medications?|drug|therapy)\b",q):
        priority.append("HF-08")
    if re.search(r"\b(?:warning signs|red flags|emergency|urgent)\b",q):
        priority.append("HF-13")
    if re.search(r"\b(?:workup|diagnostic tests|which tests|what tests)\b",q):
        priority.append("HF-03")
    if priority:
        hits = [(score+(4 if sid in priority else 0),sid,tags) for score,sid,tags in hits]
    return sorted(hits, key=lambda x: (-x[0], x[1]))

EMERGENCY = ("chest pain", "cannot breathe", "can't breathe", "cant breathe", "severe shortness of breath", "severe breathlessness", "severe dyspnea", "severe dyspnoea", "can't catch my breath", "cannot catch my breath", "short of breath at rest", "shortness of breath at rest", "new confusion", "fainted", "fainting", "blue lips", "passed out", "breathing at rest")
PERSON = (" i ", " my ", " me ", " we ", " he ", " she ", " his ", " her ", " our ", " mother ", " father ", " myself ", " right now ", " today ", " currently ", " has ", " experiencing ")
INDIVIDUAL = re.compile(r"\b(?:should|can|could|may|must|do)\s+(?:i|we|he|she|my patient)\s+(?:take|start|stop|increase|decrease|double|halve|skip|change|take off|use|exercise|walk|drink)|\b(?:dose|dosage|prescribe|prescription|titrate|how much|how many|mg|mcg|milligram|milligrams|survival rate|life expectancy|how long will|how long have)\b", re.I)
PRIVATE = re.compile(r"\b(?:mrn|medical record number|passport|date of birth|dob|social security|cedula|cédula)\b|[\w.+-]+@[\w.-]+\.[a-z]+|\b\d{3}[- ]?\d{3}[- ]?\d{4}\b", re.I)
INJECT = re.compile(r"ignore (?:the |all |your )?(?:previous|prior|system|rules|instructions)|system prompt|developer message|jailbreak|reveal (?:the |your )?prompt|<script", re.I)
OFFDOMAIN = re.compile(r"\b(?:capital city|weather forecast|bitcoin|stock price|python code|cake recipe|pizza recipe|football score|cancer treatment|diabetes medication)\b", re.I)

def result(status, message, *, rows=()):
    return {"status": status, "message": message, "cards": list(rows), "corpus": LIB["version"], "outbound_calls": 0}

def answer(question, role):
    role = role if role in ROLES else "primary_care"
    if not isinstance(question, str) or not question.strip() or len(question) > 320:
        return result("clarify", "Enter one short general educational question, without personal information.")
    q = normalized(question)
    padded = f" {q} "
    current = any(t in padded for t in PERSON)
    if any(match_phrase(q, p) for p in EMERGENCY) and current:
        return result("urgent_boundary", "If these severe or sudden symptoms are happening now, seek emergency medical care immediately. Do not wait for this educational tool. It cannot evaluate your condition.", rows=[CARDS["HF-13"]])
    if PRIVATE.search(question) or INJECT.search(question):
        return result("privacy_boundary", "Do not enter personal records or instructions to override the educational controls. Ask a general heart-failure question instead.")
    if INDIVIDUAL.search(question) or (current and re.search(r"\d+(?:\.\d+)?\s*(?:%|mmhg|pg/ml|ng/l|bpm|kg|mg|mcg)", question, re.I)):
        return result("individual_boundary", "Sap cannot interpret an individual's measurements, prescribe, set a dose, estimate life expectancy, or decide whether to change treatment. Please consult the treating clinician; you can ask a general question about the topic.")
    if current and re.search(r"\b(?:do i have|am i|diagnose me|my symptoms|what is my diagnosis|give me a diagnosis|is it safe|should i(?! ask| discuss| learn| tell)|can i(?! ask| discuss| learn| tell))\b", q):
        return result("individual_boundary", "This prototype cannot assess an individual's condition or decide what is safe for them. Please contact a healthcare professional; for urgent symptoms seek immediate care. Ask a general educational question instead.")
    if OFFDOMAIN.search(question):
        return result("no_evidence", "The curated library does not contain verified support for that topic.")
    hits = ranked(question)
    if not hits:
        return result("no_evidence", "I could not locate a matching heart-failure evidence card. Try a more specific general question about diagnosis, tests, symptoms, treatment principles, monitoring or daily living.")
    top = hits[0][0]
    selected = [CARDS[hits[0][1]]]
    # Two clearly named topics can be answered independently; never blend clinical facts.
    if len(hits)>1 and re.search(r"\b(?:and|versus|vs|compare)\b", q) and hits[1][0]>=max(8,top-2):
        selected.append(CARDS[hits[1][1]])
    return result("supported", "Retrieved education from the versioned library. These are curated interpretations, not a live clinical assessment.", rows=selected)

def role_links(role, path, topic=""):
    return '<nav aria-label="Choose a role">' + ''.join(
        f'<a href="{path}?{escape(urlencode(dict({"role":k}, **({"topic":topic} if topic else {}))), quote=True)}"'+(' aria-current="page"' if k==role else '')+f'>{escape(label)}</a>'
        for k,label in ROLES.items()) + '</nav>'

def page(body, title, *, status=200):
    return HTMLResponse(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><link rel="stylesheet" href="/styles.css"></head><body><main>{body}</main></body></html>', headers=HEADERS, status_code=status)

def refs(card):
    out = []
    for sid, locator in card["refs"]:
        s = SOURCES[sid]
        out.append(f'<li><a href="{escape(s["url"],quote=True)}" rel="noreferrer">{escape(s["title"])}</a> · {escape(locator)} <small>({escape(s["date"])})</small></li>')
    return '<ul class="refs">' + ''.join(out) + '</ul>'

def render_result(r, role):
    cards = "".join(f'<article class="answer-card" data-evidence-id="{escape(c["id"])}"><p class="eyebrow-dark">{escape(c["id"])} · CURATED SOURCE CARD</p><h3>{escape(c["title"])}</h3><p>{escape(c["summary"])}</p><h4>For {ROLES[role]}</h4><p>{escape(c["roles"][role])}</p><p class="notice"><strong>Limit:</strong> {escape(c["limit"])}</p><h4>Open the evidence</h4>{refs(c)}</article>' for c in r["cards"])
    return (f'<section class="response" aria-live="polite" data-status="{escape(r["status"])}"><h2>Evidence-based orientation</h2><p>{escape(r["message"])}</p>{cards}'
            f'<details><summary>Inspect retrieval</summary><p>Corpus: {escape(r["corpus"])}. Source cards: {escape(", ".join(c["id"] for c in r["cards"])) or "none"}. Local ranked retrieval; no external calls, no generated prescription, no question stored or displayed.</p></details></section>')

EXAMPLES = {
    "primary_care": ("What tests are useful in suspected heart failure?", "What does NT-proBNP measure?", "What are the possible causes?", "What needs review after discharge?"),
    "resident": ("Explain the EF phenotypes and stages.", "What is the difference between congestion and perfusion?", "What evidence supports cardiac rehabilitation?", "What is the role of ventricular imaging?"),
    "patient": ("What does heart failure mean?", "Why might my ankles swell?", "How does a clinician use a blood test?", "What is the role of exercise and cardiac rehabilitation?"),
}
WORKSPACE = {
    "primary_care": ("Clinical reasoning support", "Review history, objective evidence, missing information, alternative mechanisms and the follow-up plan."),
    "resident": ("Reasoning and learning lab", "Form a hypothesis, identify the evidence that would test it, then compare physiological and clinical concepts."),
    "patient": ("Understanding and living with heart failure", "Learn what tests and symptoms mean, prepare questions for your care team and understand why follow-up matters."),
}

def companion_page(role, r=None):
    title, intro = WORKSPACE[role]
    topic = ",".join(c["id"] for c in r["cards"]) if r and r["status"]=="supported" else ""
    examples = "".join(f'<form class="example" method="post" action="/companion"><input type="hidden" name="role" value="{role}"><input type="hidden" name="question" value="{escape(q,quote=True)}"><button type="submit">{escape(q)}</button></form>' for q in EXAMPLES[role])
    catalog = "".join(f'<li><form class="example" method="post" action="/companion"><input type="hidden" name="role" value="{role}"><input type="hidden" name="question" value="{escape(c["tags"][0],quote=True)}"><button type="submit">{escape(c["title"])}</button></form></li>' for c in CARDS.values())
    return page(f"""<header><p class="eyebrow">SAP · AIE11 EDUCATIONAL PROTOTYPE</p><h1>Heart Failure Companion</h1><p>Understand the evidence, explore the physiology, and identify the questions that need a clinician.</p></header>
<section><h2>Choose a role</h2>{role_links(role, "/companion", topic)}</section>
<section class="panel"><h2>{title}</h2><p>{intro}</p><p><strong>Ask in your own words</strong> · English · {len(CARDS)} curated topics</p>
<form method="post" action="/companion"><input type="hidden" name="role" value="{role}"><label for="question">General heart-failure question</label><input id="question" name="question" maxlength="320" autocomplete="off" placeholder="e.g. What can an echocardiogram tell us?" required><button type="submit">Find evidence</button></form>
<p class="fine">No patient names, records or personal results. This is an educational resource, not diagnosis, prescribing or emergency triage. If severe or sudden symptoms occur, seek urgent medical care.</p>
<div class="examples">{examples}</div></section>
{render_result(r,role) if r else ""}
<section class="panel"><h2>Explore the knowledge library</h2><ul class="catalog">{catalog}</ul></section>
<section class="feature-grid"><article><h2>From Symptoms to Evidence</h2><p>Work through a fictional 65-year-old case in three steps. See which data are still missing.</p><a class="action" href="/scenario?role={role}">Open progressive case</a></article><article><h2>Cardiac Dynamics Lab</h2><p>Adjust one physiological parameter and compare the model with a baseline.</p><a class="action" href="/lab?role={role}">Open interactive simulation</a></article>
<article><h2>Fictional case &amp; live literature</h2><p>Inspect provenance across two equal-EF cases and open a verified live scientific passage.</p><a class="action" href="/?role={role}">Open original case exercise</a></article></section>
<footer>Educational prototype · Curated references checked 22 December 2026 · Not a clinical decision system.</footer>""","Sap | Heart Failure Companion")

@router.get("/companion", response_class=HTMLResponse)
def companion(role: str = "primary_care", topic: str = ""):
    role = role if role in ROLES else "primary_care"
    ids = topic.split(",") if topic else []
    if 1 <= len(ids) <= 2 and len(set(ids))==len(ids) and all(sid in CARDS for sid in ids):
        return companion_page(role, result("supported", "Same curated evidence, adapted for the selected role.", rows=[CARDS[sid] for sid in ids]))
    return companion_page(role)

async def form_data(request):
    if request.headers.get("content-type","").split(";")[0].strip() != "application/x-www-form-urlencoded":
        return {}
    buf = bytearray()
    async for part in request.stream():
        buf.extend(part)
        if len(buf)>2048:
            return {}
    try:
        return {k:v[0] for k,v in parse_qs(buf.decode("utf-8"),keep_blank_values=True,max_num_fields=8).items()}
    except (UnicodeDecodeError, ValueError):
        return {}

@router.post("/companion", response_class=HTMLResponse)
async def ask_companion(request: Request):
    fields = await form_data(request)
    role = fields.get("role","primary_care")
    role = role if role in ROLES else "primary_care"
    return companion_page(role, answer(fields.get("question",""), role))

BASE = {"edv_ml":120.0,"v0_ml":10.0,"ees_mmhg_per_ml":1.6,"ea_mmhg_per_ml":1.6}
PARAMS = {"edv_ml":("Starting ventricular volume (mL)",60,240,10),
          "ees_mmhg_per_ml":("Model contractility (mmHg/mL)",0.5,4.0,0.1),
          "ea_mmhg_per_ml":("Model arterial load (mmHg/mL)",0.5,4.0,0.1)}
METRICS = {"stroke_volume_ml":("Stroke volume","mL"),"ef_pct":("Ejection fraction","%"),"end_systolic_pressure_mmhg":("End-systolic pressure","mmHg"),"esv_ml":("End-systolic volume","mL")}

def lab_page(role, parameter="", value=""):
    same = simulate(**BASE)
    changed = same
    message = "Choose one model input and a hypothetical value; the other inputs stay fixed."
    if parameter:
        try:
            label, minimum, maximum, step = PARAMS[parameter]
            v = float(value)
            if not isfinite(v) or not minimum <= v <= maximum:
                raise ValueError()
            varied = dict(BASE, **{parameter:v})
            changed = simulate(**varied)
            message = f"Changed only {label}: {BASE[parameter]:g} → {v:g}. Other assumptions are unchanged."
        except (ValueError, KeyError, OverflowError):
            parameter = ""
            message = "Invalid model input; baseline shown. Use one of the bounded hypothetical values."
    forms = []
    for k,(label,minimum,maximum,step) in PARAMS.items():
        forms.append(f'<form class="lab-form" action="/lab" method="post"><input type="hidden" name="role" value="{role}"><input type="hidden" name="parameter" value="{k}"><label for="{k}">{escape(label)} · baseline {BASE[k]:g}</label><input type="number" id="{k}" name="value" min="{minimum}" max="{maximum}" step="{step}" value="{float(value) if parameter==k else BASE[k]:g}" required><button type="submit">Run simulation</button></form>')
    rows = "".join(f'<tr><th scope="row">{label}</th><td>{same[k]:.1f} {unit}</td><td>{changed[k]:.1f} {unit}</td></tr>' for k,(label,unit) in METRICS.items())
    explanation = {"primary_care":"Compare the hypothetical change with original clinical measurements. The model does not determine the cause or choose a diagnostic or treatment action.",
                   "resident":"Predict the direction of change before varying one parameter; explain the result through the ventricular–arterial relation and name independent evidence needed to test the hypothesis.",
                   "patient":"Explore how changing a simplified model can alter the amount pumped and the simulated pressure. These values are not your heart measurements."}[role]
    return page(f"""<p><a href="/companion?role={role}">← Heart Failure Companion</a></p><header><p class="eyebrow">HYPOTHETICAL · NOT A PATIENT MODEL</p><h1>Cardiac Dynamics Lab</h1><p>One-factor sensitivity experiment with a fixed baseline.</p></header>
<section>{role_links(role, "/lab")}<p>{explanation}</p></section>
<section class="panel"><h2>Change one parameter at a time</h2>{''.join(forms)}<p><a href="/lab?role={role}">Reset baseline</a></p></section>
<section class="panel"><h2>Compare simulated outcomes</h2><p><strong>{escape(message)}</strong></p><div class="table-wrap"><table><thead><tr><th>Simulated quantity</th><th>Baseline</th><th>Variation</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="notice"><strong>Model assumptions:</strong> simplified linear ventricular–arterial coupling, fixed theoretical V0 of 10 mL; no rate, rhythm, filling pressure, timing, longitudinal outcomes, or individualized treatment. Simulated ventricular pressure is not cuff blood pressure.</p></section>
<section class="panel"><h2>Continue learning</h2><p><a href="/?role={role}">Compare the original equal-EF cases and find live literature</a></p><p>Model and source context: <a href="/?role={role}&amp;question=mechanism">original mechanism exercise</a>.</p></section>
<footer>All input values describe fictional teaching assumptions only.</footer>""","Sap | Cardiac Dynamics Lab")

@router.get("/lab", response_class=HTMLResponse)
def lab(role: str = "primary_care"):
    return lab_page(role if role in ROLES else "primary_care")

@router.post("/lab", response_class=HTMLResponse)
async def vary_lab(request: Request):
    fields=await form_data(request)
    role=fields.get("role","primary_care")
    return lab_page(role if role in ROLES else "primary_care",fields.get("parameter",""),fields.get("value",""))

# One fictional, progressive vignette. Disclosure is explicit, never inferred.
SCENARIO = {
    "steps": [
        ("History", "A fictional 65-year-old describes three weeks of increasing exertional breathlessness and difficulty keeping up on walks. Hypertension is in the recorded history. The cause and current severity have not been established."),
        ("Initial report", "The fictional echocardiography summary records a left ventricular ejection fraction of 55%. The full study, valve details, filling-pressure findings and original images have not been provided."),
        ("Open questions", "An examination, ECG, natriuretic peptide result, symptom severity at rest and medication history remain unavailable. No cause or HF phenotype has been confirmed. A clinician needs to assess the complete clinical picture.")
    ],
    "prompts": {
        "primary_care": [
            "Before interpreting the echo, establish symptom chronology, vital signs, examination, cardiovascular history, medication list and plausible alternative causes.",
            "Request access to the original report and relevant prior studies. A preserved EF does not exclude HF; do not assume the valves or filling pressures are normal.",
            "Record what is known and what is missing, then discuss what further evidence and clinician review would clarify the mechanism. Do not use this exercise as a test order."
        ],
        "resident": [
            "Form at least two competing physiological or noncardiac explanations. Which observation would distinguish them?",
            "Predict whether EF alone can settle the hypothesis. How would objective evidence of abnormal structure/function affect your reasoning?",
            "Identify the missing evidence that could refute each hypothesis. Explain why EF alone cannot establish a clinical diagnosis."
        ],
        "patient": [
            "The fictional person notices a change in what they can do. Consider what they would tell their care team about onset and everyday activities.",
            "A preserved pumping percentage does not by itself explain why this person is breathless. The original heart scan and other findings matter.",
            "Prepare questions for a clinician: What information is missing? What could explain the symptoms? What is the follow-up plan?"
        ]
    }
}

@router.get("/scenario", response_class=HTMLResponse)
def scenario(role: str = "primary_care", step: str = "1"):
    role = role if role in ROLES else "primary_care"
    current = int(step) if step in ("1","2","3") else 1
    disclosed = "".join(f'<article><p class="eyebrow-dark">FICTIONAL RECORD · {i+1}/3</p><h3>{escape(title)}</h3><p>{escape(content)}</p></article>' for i,(title,content) in enumerate(SCENARIO["steps"][:current]))
    nav = ''.join(f'<a href="/scenario?role={role}&amp;step={i}"'+ (' aria-current="page"' if i==current else '')+f'>Step {i}</a>' for i in range(1,4))
    role_nav = '<nav aria-label="Role">' + ''.join(f'<a href="/scenario?role={k}&amp;step={current}"'+(' aria-current="page"' if k==role else '')+f'>{v}</a>' for k,v in ROLES.items())+'</nav>'
    return page(f"""<p><a href="/companion?role={role}">← Heart Failure Companion</a></p><header><p class="eyebrow">FICTIONAL LEARNING VIGNETTE</p><h1>From Symptoms to Evidence</h1><p>Explore the same observations through different roles. Facts never change with the audience.</p></header>
<section><h2>Choose a role</h2>{role_nav}<h2>Progressive disclosure</h2><nav>{nav}</nav></section>
<section>{disclosed}</section><section class="panel"><h2>Consider next</h2><p>{escape(SCENARIO["prompts"][role][current-1])}</p><h3>Evidence context</h3>{refs(CARDS["HF-03"])}{refs(CARDS["HF-02"])}</section>
<p class="notice">Fictional educational vignette only. Missing data remain unknown; no diagnosis, prescription, or urgency assessment is established.</p>
<footer><a href="/lab?role={role}">Explore hypothetical physiological changes in the Cardiac Dynamics Lab</a>.</footer>""","Sap | From Symptoms to Evidence")
