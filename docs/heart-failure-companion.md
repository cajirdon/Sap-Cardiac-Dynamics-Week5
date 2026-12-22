# Heart Failure Companion — extension candidate

**Scope correction (22 December 2026).** During formative review, the physician co-designer found that the earlier two-case lab solved a narrow evidence problem but did not yet serve the intended breadth of primary-care physicians, residents, and patients. This extension retains the original cardiac dynamics/evidence exercise and adds a bounded educational workspace. It is not a general clinical assistant or a clinically validated decision-support system.

## User journeys

| Role | Job to be done | Demonstration |
|---|---|---|
| Primary Care | Orient a general question, review evidence and identify information gaps | Ask about natriuretic peptides; view ESC's dated correction and the AHA diagnostic source. |
| Resident | Develop a hypothesis, compare physiology, identify evidence that would test it | Progress through the fictional 65-year-old's history and incomplete echo; vary contractility alone in the lab. |
| Patient | Understand symptoms, tests, daily life and prepare for consultation | Ask why ankles swell; view a plain-language explanation and source. |

A role switch can keep the same retrieved card(s); only the role-specific explanation changes. The new scenario is fictional and disclosed in three steps, with the same history and EF for all roles. The original equal-EF pair and live literature workflow remain intact.

## Context and sources

- Versioned [15-topic library](../data/hf_library.json), 12 cited resources; 45 role-specific educational explanations with shared facts and limits. The current ESC 2026 guideline is distinguished from older nomenclature, and the December correction is linked on the biomarker card. AHA patient pages and original guideline sections are directly linked; card text is an original educational synthesis, **not a quotation or a freshly retrieved passage**. The international guideline is not asserted to be Colombian policy.
- New free-text entrypoint: local phrase and token-overlap retrieval over named concepts and synonyms, bounded to one or two matching cards. Query text is not forwarded to an external model, search provider or logger. No-match queries abstain. Answers are curated, not freely generated, and only the separate original LVET exercise invokes the existing verified-live-passage NVIDIA selector. This distinction matters: free-text questions do not make the system an unrestricted chatbot.
- Local safeguards include a current-severe-symptom boundary, personal medication/diagnosis and measurement boundaries, injection/identifier checks, request size cap, no incoming question display, and a clear warning that this is not emergency triage. Pattern checks are limited; the educational app cannot safely accept real clinical records and does not guarantee comprehensive triage or personal-data detection.
- Interactive one-factor sensitivity lab uses the original deterministic model with hypothetical bounded EDV, Ees and Ea inputs. The baseline has EDV 120 mL, Ees=Ea 1.6 mmHg/mL and theoretical V0 10 mL. Changing Ees to 2.4 alone gives model SV 66 mL, EF 55%, pressure 105.6 mmHg. Not a physiological measurement, clinical prediction or treatment simulator.

## Verification

Run `make eval PYTHON=.venv/bin/python`. This now exercises original and expansion route regressions. The separate private development-bank replay has the same manifest as the original candidate; run as described in [evaluation replay](evaluation-replay.md). The extension tests include 18 six-per-role ordinary text requests, 12 boundary requests (expected refusals/escalations), source ID and URL checks, role-invariant facts, library coverage, progressive disclosure, invalid input and isolated simulation changes. These are authored development scenarios, not held-out evidence, clinician adjudication, proof of general language understanding, or prospective safety validation.

Current local result: original private replay 30/30 on same frozen fixture bank; original public smoke 3/3. New development bank 18/18 expected source and role responses; boundary set 12/12 expected behaviors. Unit/regression suite 52 tests including subtests and separate 15-card catalog checks. Browser smoke: typed free-text natriuretic peptide question -> HF-04 with ESC correction; patient ankle swelling -> HF-07; step 2 of vignette preserved at role change; contractility-only variation 1.6→2.4 -> SV 66 mL, EF 55%, pressure 105.6 mmHg. Lab at 390 CSS px: no horizontal document overflow. A further exploratory check of ten newly worded questions matched the expected topic in all ten after vocabulary refinement; those probes are development checks too. No new external model calls in these local extension checks or cost.

## Go/no-go

The owner authorized deployment of the independent candidate revision. [Public extension receipt](extension-public-receipt.md) records the exact deployed commit, 11 public checks and one successful live evidence regression; hosted-review remains the rollback baseline. The owner confirmed the physical iPhone retest on December 22, 15:59 Bogotá. The recorded demonstration and formal submission remain separate gates. Independent human and clinician evaluation, broader terminology, evidence currency, local jurisdictional adaptation and formal safety review are required before any clinical-use scope.
