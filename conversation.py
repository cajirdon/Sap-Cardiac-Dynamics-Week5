"""Bounded conversational context for the fictional-case exercise."""
from collections import OrderedDict
from dataclasses import dataclass
from math import isfinite
import re
from threading import Lock
from time import monotonic
from uuid import uuid4

from sap_cardiaca import card, read_data

CASES = {case["id"][-1]: case for case in read_data("cases.json")["cases"]}
TOPICS = {
    "pressure": r"\b(?:pressure|end systolic pressure)\b",
    "timing": r"\b(?:ejection time|ejection duration|ejection timing|lvet|mechanical timing)\b",
}
LITERATURE_SUFFIX = re.compile(
    r" (?:and |separately )?(?:find|cite|show me) (?:a|one) "
    r"(?:published |scientific )?(?:study|source)(?: that (?:defines|explains) it)?$"
)
FOLLOW_UP = re.compile(r"(?:and |what about |how about )?(?:in |for )?the other case")
PRESSURE_FOLLOW_UP = re.compile(
    r"was (?:the |this )?pressure(?: shown here)? (?:measured|recorded)|"
    r"is this (?:number|pressure) (?:the same as )?(?:an? )?"
    r"(?:arm cuff reading|blood pressure reading from an arm cuff)"
)

@dataclass(frozen=True)
class Context:
    case: str
    topic: str
    event: str

class Conversations:
    def __init__(self, ttl=1800, capacity=512, now=monotonic):
        self.ttl = ttl
        self.capacity = capacity
        self.now = now
        self.entries = OrderedDict()
        self.lock = Lock()

    def forget(self, session):
        with self.lock:
            self.entries.pop(session, None)

    def answer(self, session, question, role):
        with self.lock:
            now = self.now()
            while self.entries and next(iter(self.entries.values()))[0] + self.ttl <= now:
                self.entries.popitem(last=False)
            previous = self.entries.get(session, (None, None))[1]
            result = resolve(question, role, previous)
            if result["case"]:
                context = Context(result["case"], result["topic"], result["event"])
                self.entries[session] = (now, context)
                self.entries.move_to_end(session)
                if len(self.entries) > self.capacity:
                    self.entries.popitem(last=False)
            return result

def resolve(question, role, previous=None):
    # A matching view label describes the UI; it cannot change the selected role.
    label = role.replace("_", r"[ -]")
    without_view = re.sub(
        rf"\s*\(\s*{label} view[.!?]?\s*\)\s*[.!?]?\s*$", "", question, flags=re.I
    )
    text = " ".join(re.findall(r"[a-z0-9]+", without_view.lower()))
    literature_requested = LITERATURE_SUFFIX.search(text)
    if literature_requested:
        text = text[:literature_requested.start()]
    event = uuid4().hex
    explicit = set(re.findall(r"\bcase ([ab])\b", text))
    topics = [name for name, pattern in TOPICS.items() if re.search(pattern, text)]
    result = {"event": event, "case": None, "topic": None, "previous_event": None,
              "status": "outside_exercise", "search_literature": False, "answer": "This exercise supports simulated pressure or mechanical timing in Case A or Case B. Please ask one question about a fictional case."}
    if re.search(r"\b(?:medication|medicine|drug|drugs|dose|prescribe|prescription)\b", text):
        return {**result, "status": "treatment_out_of_scope",
                "answer": "Individual treatment recommendations are outside the scope of this educational tool. No medication or dose can be chosen with this exercise."}
    if re.search(r"\b(?:mechanical timing intervals?|ejection time|lvet)\b", text) and not explicit:
        if re.match(r"^(?:how (?:can|are|is)|what (?:defines|is the definition of)) ", text) and not re.search(r"\b(?:this|other|patient|my)\b", text):
            return {**result, "status": "general_literature_method",
                    "answer": "This question is about a measurement method, not a fictional report.",
                    "search_literature": True}
    if len(explicit) <= 1 and re.search(r"\b(?:stairs|stair climbing|upstairs)\b", text):
        label = f"Case {next(iter(explicit)).upper()}: " if explicit else "In the fictional cases: "
        return {**result, "status": "fictional_function_limit",
                "answer": label + "No stair-climbing assessment was recorded. The report and simulation cannot predict how this person manages stairs."}
    if not explicit and (
        re.search(r"\b(?:the two cases|both cases|each case|two hypotheses|same ejection fraction)\b", text)
        or (role == "resident" and re.fullmatch(r"which uncertainty would you address first", text))
    ):
        a, b = (card(CASES[key], role)["simulated"] for key in ("A", "B"))
        equal = (abs(a["ef_pct"]-b["ef_pct"]) < 1e-7 and
                 abs(a["stroke_volume_ml"]-b["stroke_volume_ml"]) < 1e-7)
        if re.search(r"\b(?:evidence|hypotheses|uncertainty|distinguish)\b", text):
            answer = ("The first missing item is an independent hemodynamic measurement, not another ejection-fraction estimate. "
                      "Under the simulation's assumptions, independently measured ventricular end-systolic pressure with volume could help distinguish the proposed mechanisms. "
                      "This alone does not establish the clinical mechanism.")
        elif re.search(r"\b(?:assumption|parameter|changes)\b", text):
            answer = ("Both inputs differ: Case B uses higher modeled ventricular contractility (Ees) and higher effective arterial load (Ea) than Case A. "
                      "These are different model inputs, not findings from the fictional reports.")
        elif "contractility" in text:
            answer = ("No. The same ejection fraction does not establish the same contractility or a clinical mechanism. "
                      "Different combinations of ventricular properties and arterial load can produce the same fraction.")
        elif equal:
            answer = (f"Both simulations give the same ejection fraction ({a['ef_pct']:.1f}%) and the same stroke volume "
                      f"({a['stroke_volume_ml']:g} mL). Their simulated pressures differ; neither pressure was measured.")
        else:
            answer = "The current simulations do not have the same ejection fraction and stroke volume."
        return {**result, "status": "fictional_case_comparison", "answer": answer}
    if not explicit and re.fullmatch(r"how long was ejection in this case", text):
        if previous:
            explicit = {previous.case.lower()}
            topics = ["timing"]
            text = f"was ejection time measured in case {previous.case.lower()}"
            result["previous_event"] = previous.event
        elif all(c["report"].get("lvet_ms") is None for c in CASES.values()):
            return {**result, "status": "shared_fictional_report_limit",
                    "answer": "Mechanical timing was not measured. Neither fictional report documents an ejection time."}
        else:
            return {**result, "status": "clarification_required",
                    "answer": "Which case do you mean, Case A or Case B?"}
    if re.fullmatch(r"how much pressure does the model (?:predict|simulate|calculate) for case [ab]", text):
        text = f"what is the simulated pressure in case {next(iter(explicit))}"
    if PRESSURE_FOLLOW_UP.fullmatch(text):
        if previous is None or previous.topic != "pressure":
            return {**result, "status": "clarification_required",
                    "answer": "Which case do you mean, Case A or Case B? Please identify the simulated pressure first."}
        selected, topic = previous.case, "pressure"
        result.update(status="resolved_from_previous_turn", previous_event=previous.event)
    elif FOLLOW_UP.fullmatch(text):
        if previous is None:
            return {**result, "status": "clarification_required",
                    "answer": "Which case do you mean, Case A or Case B? This conversation has no earlier case to refer to."}
        selected = "B" if previous.case == "A" else "A"
        topic = previous.topic
        result.update(status="resolved_from_previous_turn", previous_event=previous.event)
    elif len(explicit) == 1 and len(topics) == 1 and re.fullmatch(
        r"(?:(?:what is(?: the)?(?: simulated)?|was(?: the)?|show(?: me)?(?: the)?(?: simulated)?|"
        r"tell me(?: the)?(?: simulated)?|(?:was )?there(?: a)?) )?"
        r"(?:ventricular )?(?:end systolic pressure|pressure|left ventricular ejection time|ejection time|"
        r"ejection duration|ejection timing|lvet|mechanical timing)"
        r"(?: (?:measured|recorded|reported))? (?:in|for) case [ab](?: (?:measured|recorded|reported))?", text
    ):
        selected, topic = next(iter(explicit)).upper(), topics[0]
        result["status"] = "explicit_case"
    elif topics:
        return {**result, "status": "clarification_required",
                "answer": "Please specify one fictional case (A or B) and one supported question."}
    else:
        return result

    selected_card = card(CASES[selected], role)
    report_origin = None
    if topic == "pressure":
        pressure = selected_card["simulated"]["end_systolic_pressure_mmhg"]
        label = "Simulated end-systolic pressure" if role != "patient" else "Pressure at the end of the squeeze in this model"
        answer = f"Case {selected}: {label}: {pressure:g} mmHg. This value was simulated, not measured or taken with an arm cuff."
    else:
        field = "lvet_ms"
        value = selected_card["documented_in_fictional_report"].get(field)
        report_origin = {"case_id": selected_card["case_id"], "field": field, "status": "not_measured"}
        if value is None:
            answer = f"Case {selected}: Mechanical timing was not measured. The simulated ejection fraction cannot supply it."
        elif type(value) in (int, float) and isfinite(value) and value > 0:
            report_origin.update(status="recorded", value_ms=value)
            label = "Ejection time" if role == "patient" else "Left ventricular ejection time"
            answer = f"Case {selected}: {label} was documented as {value:g} ms in the fictional report."
        else:
            report_origin.update(status="unverifiable")
            answer = f"Case {selected}: The report contains an ejection-time value that could not be verified."
    return {**result, "case": selected, "topic": topic, "answer": answer,
            "search_literature": topic == "timing" and bool(literature_requested), "report_origin": report_origin}

