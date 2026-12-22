"""Deterministic educational model, not a clinical decision tool or agent."""
import argparse
import json
from math import isfinite
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
ROLES = {
    "primary_care": "Separate the fictional report, the simulation, and the missing measurements. Ejection fraction alone does not establish the clinical mechanism.",
    "resident": "Predict which model parameter changed and what independent measurement would test your hypothesis. Then compare the simulated scenarios.",
    "patient": "That percentage does not tell us on its own why the problem occurred or how you would manage stairs.",
}

# Backward compatibility for commands shared before the English submission pass.
ROLE_ALIASES = {"atencion_primaria": "primary_care", "residente": "resident", "paciente": "patient"}

def read_data(filename):
    return json.loads((DATA / filename).read_text(encoding="utf-8"))

def simulate(edv_ml, v0_ml, ees_mmhg_per_ml, ea_mmhg_per_ml):
    edv, v0, ees, ea = edv_ml, v0_ml, ees_mmhg_per_ml, ea_mmhg_per_ml
    if not all(isfinite(x) for x in (edv, v0, ees, ea)):
        raise ValueError("Parameters must be finite")
    if not (0 <= v0 < edv and edv > 0 and ees > 0 and ea > 0):
        raise ValueError("Parameters are outside the model domain")
    sv = ees * (edv - v0) / (ees + ea)
    esv = edv - sv
    return {"edv_ml": edv, "esv_ml": esv, "stroke_volume_ml": sv,
            "ef_pct": 100 * sv / edv, "end_systolic_pressure_mmhg": ea * sv}

def card(case, role):
    if role not in ROLES:
        raise ValueError("Unknown role")
    return {
        "case_id": case["id"],
        "role": role,
        "documented_in_fictional_report": case["report"],
        "simulated": simulate(**case["simulation"]),
        "not_measured": {
            "cardiac_mechanical_intervals": None,
            "exercise_tolerance": None,
            "ventricular_end_systolic_pressure": None,
        },
        "clinical_mechanism": "undetermined",
        "explanation": ROLES[role],
        "evidence": ["EF-ASE-2015", "VA-SUN-1983", "VA-KELLY-1992", "CTI-FDA-K252736"]
                    + (["FUNC-AHA"] if role == "patient" else []),
    }

def main():
    parser = argparse.ArgumentParser(description="Compare two fictional cardiac dynamics cases.")
    parser.add_argument("--role", type=lambda value: ROLE_ALIASES.get(value, value),
                        choices=ROLES, default="primary_care")
    parser.add_argument("--case", choices=("HF-EF-A", "HF-EF-B"))
    args = parser.parse_args()
    cases = [c for c in read_data("cases.json")["cases"] if not args.case or c["id"] == args.case]
    print(json.dumps([card(c, args.role) for c in cases], ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
