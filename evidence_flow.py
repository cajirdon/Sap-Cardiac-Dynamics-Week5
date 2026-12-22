"""A bounded evidence-to-answer workflow for the fictional LVET exercise."""
from collections import Counter
from hashlib import sha256
from math import log
from os import getenv
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from time import monotonic
from threading import Lock
from urllib.parse import urlencode
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler
from uuid import uuid4
from xml.etree import ElementTree as ET

from sap_cardiaca import read_data

ROOT = Path(__file__).resolve().parent
PMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"
MODEL = "gemma4:e4b"
HOSTED_MODEL = "nvidia/nemotron-3.5-super-vl:free"
HOSTED_PROVIDER = "nvidia"
HOSTED_VERSION = "nvidia/nemotron-3.5-super-vl-20261015"
HOSTED_URL = "https://openrouter.ai/api/v1/chat/completions"
_HOSTED_LOCK = Lock()
_HOSTED_LAST = float("-inf")


def active_model():
    return HOSTED_MODEL if getenv("SAP_MODEL_BACKEND") == "openrouter-free" else MODEL


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def hosted_fetch(payload, key):
    request = Request(HOSTED_URL, data=json.dumps(payload).encode(),
                      headers={"Authorization": "Bearer " + key,
                               "Content-Type": "application/json",
                               "User-Agent": "SapCardiacDynamics/0.1"})
    # No redirects, no credential in the URL, bounded response.
    with build_opener(NoRedirect()).open(request, timeout=20) as response:
        raw = response.read(131073)
    if len(raw) > 131072:
        raise ValueError("Model response exceeded size limit")
    return raw


def hosted_model(messages, *, send=hosted_fetch):
    """One free model only; never send user input or case records."""
    global _HOSTED_LAST
    key = getenv("OPENROUTER_API_KEY")
    if not key:
        raise ValueError("Hosted model not configured")
    if not _HOSTED_LOCK.acquire(blocking=False):
        raise ValueError("Hosted model is busy")
    try:
        now = monotonic()
        if now - _HOSTED_LAST < 3:
            raise ValueError("Hosted model temporarily rate limited")
        _HOSTED_LAST = now
        raw = send({
            "model": HOSTED_MODEL, "stream": False, "temperature": 0,
            "max_tokens": 128, "reasoning": {"enabled": False}, "response_format": {"type": "json_object"},
            "provider": {"only": [HOSTED_PROVIDER], "allow_fallbacks": False,
                         "require_parameters": True,
                         "max_price": {"prompt": 0, "completion": 0, "request": 0}},
            "messages": messages,
        }, key)
        result = json.loads(raw)
        if result.get("model") not in {HOSTED_MODEL, HOSTED_MODEL.removesuffix(":free"), HOSTED_VERSION, HOSTED_VERSION + ":free"}:
            raise ValueError("Unexpected hosted model")
        choice = result["choices"][0]
        if choice.get("finish_reason") != "stop":
            raise ValueError("Hosted completion could not be verified")
        answer = json.loads(choice["message"]["content"])
        if not isinstance(answer, dict) or set(answer) != {"source_id"}:
            raise ValueError("Model returned invalid evidence selection")
        sid = answer["source_id"]
        if sid is not None and not isinstance(sid, str):
            raise ValueError("Invalid evidence identifier")
        return sid
    except (IndexError, AttributeError) as exc:
        raise ValueError("Malformed hosted response") from exc
    finally:
        _HOSTED_LOCK.release()

QUERY = 'TITLE_ABS:"cardiac timings" AND TITLE_ABS:echocardiography AND OPEN_ACCESS:Y'
QUESTION = "How does echocardiography define left ventricular ejection time?"
STOP = set("about and can could does during for how the what was when which with".split())
FINDING = "From aortic valve opening to aortic valve closure."
DEFINITION = re.compile(r"left ventricular ejection time \(LVET\), defined as the interval between aortic valve opening and closure events", re.I)

def words(text):
    return Counter(t for t in re.findall(r"[a-z]{3,}", text.lower()) if t not in STOP)

CORPUS = read_data("sources.json")
INDEX = [(row, words(row["note"] + " " + row["locator"])) for row in CORPUS["sources"]]

def local_search(query, k=3, method=None):
    """Rank source cards; ranked candidates never establish evidence on their own."""
    method = method or retrieval_method()
    if k < 1:
        return []
    if method == "phrase_rerank":
        candidates = local_search(query, k=max(3, 2 * k), method="bm25")
        query_pairs = adjacent_pairs(query)

        def phrase_matches(row):
            # Never manufacture a two-word phrase across note/locator boundaries.
            pairs = adjacent_pairs(row["note"]) | adjacent_pairs(row["locator"])
            return len(query_pairs & pairs)

        return sorted(candidates, key=phrase_matches, reverse=True)[:k]
    target = words(query)
    if method == "overlap":
        scored = [(sum(min(count, terms[token]) for token, count in target.items()), row)
                  for row, terms in INDEX]
    elif method == "bm25":
        count_docs = len(INDEX)
        average_length = sum(sum(terms.values()) for _, terms in INDEX) / (count_docs or 1)
        average_length = average_length or 1
        frequencies = {token: sum(token in terms for _, terms in INDEX) for token in target}
        k1, b = 1.2, 0.75
        def score(terms):
            norm = k1 * (1 - b + b * sum(terms.values()) / average_length)
            return sum(log(1 + (count_docs - frequencies[token] + 0.5) / (frequencies[token] + 0.5))
                       * (terms[token] * (k1 + 1)) / (terms[token] + norm)
                       for token in target if terms[token])
        scored = [(score(terms), row) for row, terms in INDEX]
    else:
        raise ValueError("Unknown local retrieval method")
    return [row for score, row in sorted(scored, key=lambda x: (-x[0], x[1]["id"]))[:k] if score]


def adjacent_pairs(text):
    tokens = re.findall(r"[a-z]{2,}", text.lower())
    return {(a, b) for a, b in zip(tokens, tokens[1:]) if a not in STOP and b not in STOP}


def retrieval_method():
    candidate = getenv("SAP_LOCAL_RETRIEVER")
    return candidate if candidate in {"bm25", "phrase_rerank"} else "overlap"


def fetch(url, payload=None, timeout=8, max_bytes=2_000_000):
    request = Request(url, data=None if payload is None else json.dumps(payload).encode(),
                      headers={"User-Agent": "SapCardiacDynamics/0.1", "Content-Type": "application/json"})
    deadline = monotonic() + timeout
    with urlopen(request, timeout=timeout) as response:
        body = bytearray()
        while len(body) <= max_bytes:
            if monotonic() >= deadline:
                raise TimeoutError("Network read exceeded the time budget")
            block = response.read1(min(65_536, max_bytes + 1 - len(body)))
            if not block:
                break
            body.extend(block)
        data = bytes(body)
    if len(data) > max_bytes:
        raise ValueError("Response exceeded the size limit")
    return data

def section_match(raw, pmcid, title):
    if b"<!ENTITY" in raw.upper():
        return None
    root = ET.fromstring(raw)
    for section in root.findall(".//body//sec"):
        for paragraph in section.findall("./p"):
            value = " ".join("".join(paragraph.itertext()).split())
            match = DEFINITION.search(value)
            if match:
                return {"id": pmcid, "title": title, "locator": section.findtext("title") or "Article body",
                        "url": f"https://europepmc.org/articles/{pmcid}",
                        "passage": match.group(), "xml_sha256": sha256(raw).hexdigest()}
    return None


class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.parts = []
        self.paragraphs = []

    def handle_starttag(self, tag, attrs):
        if tag == "p":
            self.active, self.parts = True, []

    def handle_endtag(self, tag):
        if tag == "p" and self.active:
            self.paragraphs.append(" ".join("".join(self.parts).split()))
            self.active = False

    def handle_data(self, data):
        if self.active:
            self.parts.append(data)


def publisher_match(item, pmcid, get):
    doi = item.get("doi") or ""
    if not re.fullmatch(r"10\.3389/fphys\.\d{4}\.\d{3,9}", doi):
        return None, False
    url = f"https://www.frontiersin.org/journals/physiology/articles/{doi}/full"
    raw = get(url, timeout=10)
    page = Paragraphs()
    page.feed(raw.decode("utf-8", errors="replace"))
    for paragraph in page.paragraphs:
        match = DEFINITION.search(paragraph)
        if match:
            from urllib.parse import quote
            return ({"id": pmcid, "title": item.get("title", "Research article"),
                     "locator": "Article body, LVET definition", "passage": match.group(),
                     "url": url + "#:~:text=" + quote(match.group(), safe=""),
                     "document_sha256": sha256(raw).hexdigest()}, True)
    return None, True


def public_search(get=fetch):
    deadline = monotonic() + 16
    params = urlencode({"query": QUERY, "format": "json", "pageSize": 5})
    def timed_get(url, timeout=8):
        budget = deadline - monotonic()
        if budget <= 0:
            raise TimeoutError("Search time budget expired")
        return get(url, timeout=min(timeout, budget))
    candidates = json.loads(timed_get(f"{PMC}/search?{params}"))["resultList"]["result"]
    verified = []
    opened = 0
    failed = 0
    for item in candidates[:5]:
        if monotonic() >= deadline:
            failed += 1
            break
        pmcid = item.get("pmcid", "")
        if not re.fullmatch(r"PMC[0-9]+", pmcid):
            continue
        try:
            match, publisher_opened = publisher_match(item, pmcid, timed_get)
            opened += int(publisher_opened)
            if not match and not publisher_opened:
                raw = timed_get(f"{PMC}/{pmcid}/fullTextXML", timeout=4)
                opened += 1
                match = section_match(raw, pmcid, item.get("title", "Research article"))
        except (OSError, ValueError, ET.ParseError):
            failed += 1
            continue
        if match:
            verified.append(match)
            break
    return verified, {"candidates": len(candidates), "opened": opened, "failed": failed}

def local_model(local, public, role, get=fetch):
    prompt = (ROOT / "prompts" / "system.md").read_text(encoding="utf-8")
    prompt += ("\nFor this exercise, choose an evidence identifier only if its passage explicitly "
               "defines the requested interval. Reply with JSON containing exactly one key, source_id. "
               "Its value must be the verified public evidence ID, or null if unsupported. "
               "Do not emit clinical advice, numbers, or additional claims.")
    payload = {"role": role, "question": QUESTION,
               "case_measurement_status": "not measured", "local_evidence": local,
               "verified_public_evidence": [{k: row[k] for k in ("id", "passage")} for row in public]}
    messages = [{"role": "system", "content": prompt},
                {"role": "user", "content": json.dumps(payload)}]
    backend = getenv("SAP_MODEL_BACKEND", "ollama")
    if backend == "openrouter-free":
        return hosted_model(messages)
    if backend != "ollama":
        raise ValueError("Unknown model backend")
    raw = get("http://127.0.0.1:11434/api/chat", payload={
        "model": MODEL, "stream": False, "think": False,
        "format": {"type": "object", "properties": {"source_id": {"type": ["string", "null"]}},
                   "required": ["source_id"], "additionalProperties": False},
        "options": {"temperature": 0, "num_predict": 128},
        "messages": messages}, timeout=24)
    result = json.loads(raw)
    if result.get("model") != MODEL or not result.get("done") or result.get("done_reason") == "length":
        raise ValueError("Local model completion could not be verified")
    answer = json.loads(result["message"]["content"])
    if not isinstance(answer, dict) or set(answer) != {"source_id"}:
        raise ValueError("Model returned invalid evidence selection")
    return answer["source_id"]

def run_evidence(role, *, search=public_search, choose=local_model):
    trace = []
    run_id = uuid4().hex
    started = monotonic()

    def record(stage, status, since, **details):
        trace.append({"event_id": f"{run_id}:{len(trace)+1}", "stage": stage, "status": status,
                      "elapsed_ms": round((monotonic() - since) * 1000), **details})

    local = local_search("ejection timing intervals aortic valve recorded signals", k=1)
    record("local retrieval", "found" if local else "no match", started,
           version=CORPUS["version"], method=retrieval_method(), ids=[row["id"] for row in local])
    tick = monotonic()
    try:
        public, search_details = search()
        status = ("verified passage" if public else "full text unavailable" if search_details.get("failed") and not search_details.get("opened") else "partial coverage; no verified passage" if search_details.get("failed") else "no verified passage")
    except (OSError, ValueError, KeyError, ET.ParseError):
        public, search_details, status = [], {}, "unavailable"
    record("live literature search", status, tick,
           query=QUERY, ids=[row["id"] for row in public], **search_details)
    selected = None
    tick = monotonic()
    if public:
        try:
            source_id = choose(local, public, role)
            selected = next((row for row in public if row["id"] == source_id), None)
            status = ("accepted evidence" if selected else
                      "abstained" if source_id is None else "rejected invalid citation")
        except (OSError, ValueError, KeyError, TypeError):
            status = "model unavailable or invalid response"
    else:
        status = "not run without verified evidence"
    record("model evidence selection", status, tick, model=active_model(),
           offered_ids=[row["id"] for row in public], accepted_id=selected["id"] if selected else None)
    return {"run_id": run_id, "case_status": "Mechanical timing was not measured.",
            "definition": FINDING if selected else None, "selected": selected,
            "verified_public": public, "local": local, "trace": trace}

