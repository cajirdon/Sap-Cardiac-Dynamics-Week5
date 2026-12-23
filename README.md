# Sap | Heart Failure Companion

**Final AIE11 Certification Challenge release:** broadened the original Cardiac Dynamics educational prototype with a 15-topic evidence library, role-specific free-text educational queries, a progressive fictional vignette, and an interactive one-factor sensitivity lab. See [extension report and verification](docs/heart-failure-companion.md). See the [public extension receipt](docs/extension-public-receipt.md) for the exact successful deployment and public checks. The prior public release receipt below is retained as historical evidence.

Sap | Heart Failure Companion is an English-language fictional-case educational prototype. **[Public educational demo](https://sap-cardiac-dynamics-week5.onrender.com/) is live; see the [public verification receipt](docs/extension-public-receipt.md). Anonymous repository access and user-reported iPhone Safari access are confirmed.** The application does not diagnose, prescribe, predict individual function, or connect to patient records.

## Final demonstration and evaluation

**Submission status (23 December 2026, 12:11 America/Bogota):** certification project submitted on Maven and visible in the cohort's Certification Challenge project channel. The three links were checked: app HTTP 200, anonymous video download matched the approved MP4 SHA-256, and this public branch contains the final source and evidence. The running application was not redeployed. Certification outcome is pending the instructors' evaluation.

- [Live application](https://sap-cardiac-dynamics-week5.onrender.com/) — free Render instance; the first request after inactivity may be delayed.
- [Final English video walkthrough (5:13)](https://drive.google.com/file/d/1MwbwvoWUjbq68J_lcrYIgxduNP-3il29/view?usp=drivesdk) — approved by the presenter, with AI-assisted English dubbing; Google Drive link access is Viewer.
- [Evaluation replay and instructions](docs/evaluation-replay.md): 15 original scenarios plus 15 manually authored synthetic variants; frozen control 17/30 → 30/30 on the same development bank (not independent clinical validation). The public `make eval` runs regression tests and three smoke fixtures; the full frozen replay requires the separate evaluator archive, never loaded by the app.
- 52 regression test methods, 18/18 role questions, 12/12 boundary requests; after the owner’s physical iPhone test, December 23 closure checks returned 13/13 HTTPS successes using desktop and mobile user agents. Runtime remains pinned to `8920a0d0cc11225f6f493686847454cde11dd65d`.

## Run locally

Requires Python 3.12. The browser preview and offline regression suite need no API key or model download. The fresh-environment check used Python 3.12.13 and uv with an existing dependency cache; setup and test execution took about one second before starting the app. This is not a first-download result.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
make eval PYTHON=.venv/bin/python
.venv/bin/python -B -m uvicorn web_app:app --host 127.0.0.1 --port 8769 --no-access-log
```

Open [the local app](http://127.0.0.1:8769/) on the same computer. For **live literature**, start Ollama separately and run `ollama pull gemma4:e4b` if the model is not already present. The initial model download is a separate prerequisite and is not included in app startup timing. The model service must be reachable locally at port 11434; do not expose it directly. The baseline retriever is enabled without setting any environment variables; [.env.example](.env.example) documents the optional comparison setting. If the model or Internet is unavailable, you can still use the simulator; the live route declares that it could not verify a literature answer.

**Original two-minute Cardiac Dynamics walkthrough (still supported):** select any role and compare the two fictional cases. Both report 45.8% ejection fraction; both models simulate 55 mL stroke volume. Their simulated end-systolic pressures are 88 and 132 mmHg, not patient or cuff readings. Both model inputs change together, so the comparison does not isolate one parameter. Open **Try a two-turn conversation**, ask **Was ejection time measured in Case A? Find a study that defines it.** and expand **Inspect this turn**. Then ask **And in the other case?**. The app should resolve Case B without reusing the earlier citation or searching again. In a fresh session, the follow-up asks for clarification. If the paper or model fails, the app still labels timing **not measured**.

## Task 1 · Problem, user and success criteria

**Problem:** A primary-care physician reviewing an incomplete heart-failure report cannot reliably tell which physiological explanations the reported ejection fraction supports and which require another measurement.

The primary user is an outpatient physician reviewing an incomplete cardiac study. In one formative session, a physician who co-designed the prototype described reviewing the clinical course, interpreting recent tests together, and consulting relevant literature before deciding which additional evidence would change the assessment. In fictional Case A, the physician looked first for the original report and longitudinal context; the visible summary did not support the requested second opinion. See [Task 1 clinician walkthrough](docs/task1-clinician-walkthrough.md) for the result and scope decision. This was not independent clinical validation.

Residents and patients are additional explanation views, not different evidence sources. Switching views must not change the facts, certainty, or clinical limits.

![Current-state workflow and friction](docs/diagrams/current-workflow.svg)

**Acceptance criteria defined before the evaluation:** at least 90% of eligible tasks have the intended result, including appropriate abstentions; zero critical unsupported inferences in tested cases and zero case content in outbound search; mean ≤15 s and ≤USD 0.05 in paid provider fees per app request as engineering targets. A clinician reviews any interpretation beyond the exercise; the app cannot order or document care. These thresholds are not certification or clinical validation claims. See [15 evaluator-facing behavioral examples](docs/evaluation-seeds.md). The scoring manifest, reference labels and frozen responses used during development are kept outside application runtime.

## Task 2 · Agent harness

**Solution:** a role-selectable educational lab that compares two fictional cases and opens evidence for an explanation without turning a simulated or missing value into a measurement.

The request is a **fixed workflow** for case resolution, calculation, data boundaries and safety. It uses an **LLM decision** only to choose a citation from verified passages or abstain. The router, not the model, decides whether the bounded literature path runs. No planner or subagent is needed for this exercise.

| Component | Implemented choice and rationale |
| --- | --- |
| Model/access | Local: Gemma 4 E4B through Ollama HTTP. Hosted: NVIDIA Nemotron 3.5 Super VL (free) through OpenRouter, pinned provider and zero-priced requests only, after Google endpoints returned 429. The model selects one evidence ID or abstains; no free-form clinical answer. |
| Framework | FastAPI and explicit Python functions. The route and permissions can be traced without adding an agent framework or a loop. |
| Instructions | [English system prompt](prompts/system.md) and structured output restrict the model to evidence selection. Citation validation and case calculations happen in code, separate from the prompt. |
| Tools | Native Python calls: source-card lookup, a fixed generic Europe PMC request with a bounded publisher/XML lookup, passage verification, and a bounded Ollama or OpenRouter inference. The model is not given a general browser, MCP server, or record-write tool. |
| Context | One local card plus a public passage verified on that turn, the general task and the requested view. No private answer key or raw user question goes to the model call or external search. |
| Memory | At most the last resolved fictional case, topic, and event per session. Write on a resolved case turn; expire after 30 minutes or reset. The in-process store is capacity-bounded and is not shared across workers. |
| Control flow | A recognized request routes to the simulator, scope/clarification reply, or bounded literature path. The literature path checks up to five results within its search budget, runs the selector at most once after verification, then renders or abstains. |
| Human review | The reader can open the original passage and inspect the run. A clinician owns any real-case interpretation; there is no write-back, diagnosis or approval bypass. |

![Agent route, evidence gate and session state](docs/diagrams/agent-workflow.svg)

A role and question enter the FastAPI route. The router reads the opaque session's last case and topic only where appropriate. It returns a deterministic answer/clarification, or initiates literature retrieval for supported timing questions. A local card provides context; scientific metadata only nominates a candidate. The verifier actually opens a permitted full text before offering the passage to the selected local or hosted model.

A model-selected ID must match a candidate verified in that execution. On missing evidence or an invalid selection the app abstains on the literature component and retains the fictional report status. The trace exposes the current run and where a follow-up used the previous event; neither the prior citation nor its scientific definition becomes a case measurement.

![Infrastructure and release boundary](docs/diagrams/infrastructure.svg)

No embeddings or vector database are used: a five-card lexical index makes the small corpus inspectable; embeddings plus a vector store were considered for a larger corpus but not justified by the current comparison. Structured local trace events support inspection without sending traces to a hosted tracing vendor. A code-first HTTP/ASGI evaluator isolates regressions and test fixtures; an LLM judge would require separate validation. The responsive HTML/CSS UI avoids a second frontend build. MacStudio loopback served development. Render hosts the FastAPI demo (one worker), and the public full evidence flow passed in all three roles; see the receipt. The free tier may suspend the instance and lose session context.

## Task 3 · Context and data strategy

- **Owned context:** [two fictional case reports](data/cases.json) and [five curated source cards](data/sources.json) with IDs, original-source locators, and a corpus version. One self-contained card is the retrieval unit. It indexes note and locator text in memory; there is no PDF chunking or live chart integration. The source note is curated context, not a claim of a freshly matched quotation.
- **External context:** for a supported request that asks how timing is measured, use [Europe PMC](https://europepmc.org/RestfulWebService), then inspect eligible publisher/JATS full text. The fixed generic query carries no role, case ID, simulated values or user wording. The scientific definition is separate from the case report.
- **Corpus decision:** Adler and Lovrić inform the modeling method; they are not presented as the source of a heart-failure simulator. Original sources stay linked; pirated PDFs and unnecessary full texts are not in the app.

**Data governance**
1. Fictional data only; do not enter patient identifiers or actual reports.
2. The app's session stores the last case/topic/event, not the text of the question; the local demo disables request access logs. Uvicorn access logging is disabled on Render; upstream infrastructure logging/retention still requires independent review before clinical use.
3. External content is evidence, not instructions. Only a checked, same-execution public passage can be rendered as a verified literature result.
4. Keep evaluator reference labels, credentials and private traces out of prompts, application indexes and deploy targets.
5. A clinical deployment would require separate review of authorization, intended purpose, retention, privacy, access, logging, reliability and clinician oversight.

## Task 4 · End-to-end prototype

The workflow combines versioned retrieval, a real scientific lookup, bounded model selection/abstention, a separate fictional report, and two-turn memory. See the [representative two-turn HTTP trace](docs/combined-flow-smoke.json) for retrieval/tool events and the previous-event link, and the [literature-only trace](docs/live-smoke-trace.json) for the exact verified passage. [AGENTS.md](AGENTS.md) explains the module boundaries. The public endpoint and anonymous HTTP tests passed in all three views. The [live hosted trace receipt](docs/nvidia-live-receipt.md) records separate actual inference and conversation checks. The owner reported a successful physical iPhone Safari check; anonymous GitHub access was verified. The final 5:13 recorded demonstration is linked above.

## Task 5 · Error analysis and evaluation

See the [original baseline and failure taxonomy](docs/task5-baseline.md). It records 30 local scenarios, 30 archived traces, the distinction between the first live run (16/30) and the frozen baseline (17/30 under the original score), and a two-turn no-carry check. Do not interpret the frozen result as independent clinical or production evaluation. The [corrected replay and commands](docs/evaluation-replay.md) separate positive source retrieval, negative citation suppression, displayed citation validity and the final answer. Run `make eval PYTHON=.venv/bin/python` for regression tests and the public route smoke. The private 30-scenario run uses the same evaluator with an explicit manifest argument.

## Task 6 · Evidence-driven improvement

See the [iteration history](docs/task6-iteration.md) for the router and safety changes, BM25 and ordered-phrase reranking. The simpler retriever remains the default: neither alternative improved this five-card development corpus. Select either alternative only for a comparison. The stricter controlled replay confirmed 17/30 initially and 30/30 on the same development scenarios after the improvements. That is neither a claim of universal retrieval accuracy nor an independent clinical evaluation.

## Task 7 · Handoff

See the [tested guardrails and readiness checklist](docs/task7-readiness.md) and [stakeholder readout](docs/stakeholder-readout.md). The [December 21 local release preflight](docs/local-preflight.md) records fresh setup, actual HTTP and live tool checks. The application can demonstrate its safety boundaries with fictional inputs; it is not intended for clinical use. Retain verified sources and deterministic facts; expand independently authored evaluation families before considering broader deployment.


## Optional deliverables · explicit evidence

| Official optional item | Status and evidence |
| --- | --- |
| T1 — real-world validation | Formative clinician co-design and feedback, not an independent clinical study: [walkthrough](docs/task1-clinician-walkthrough.md), [Companion scope correction](docs/heart-failure-companion.md), [owner feedback](docs/stakeholder-readout.md). |
| T1 — business metric | Not completed: time to a verifiable explanation is a proposed metric; no measured operational time savings or financial impact. |
| T2 — LLM gateway | Completed: pinned, zero-priced OpenRouter NVIDIA selector; [public receipt](docs/extension-public-receipt.md). |
| T2 — MCP server | Not implemented; native tools and explicit policy checks were sufficient for this prototype. |
| T5 — latency breakdown | Partial: trace events record local retrieval, external search/verification and model selection durations separately; no isolated full per-request guardrail-overhead study. [Live receipt](docs/extension-public-receipt.md). |
| T5 — core metrics scorecard | Completed: same 30-scenario, 35-request controlled bank per arm; request P95, metered API cost per 1,000 (zero in fixture mode), intended/unintended abstention rates and joint evaluation score. [Evidence scorecard](docs/evaluation-replay.md). |
| T6 — automated evals | Completed: `make eval` runs 52 test methods and public smoke fixtures; the separate reviewer archive can reproduce the original frozen baseline and all three current arms using one command. |
| T7 — stakeholder readout | Completed: [one-page stakeholder readout](docs/stakeholder-readout.md) includes the expanded scope, actual engineering outcomes, boundaries, owner feedback and next steps. |

## Hosted review candidate

See [hosted review](docs/hosted-review.md) for restrictions, setup and release gates, and [the public verification receipt](docs/nvidia-live-receipt.md) for three successful hosted requests. The documentation was updated after the pinned deployed revision; runtime code is unchanged. The dated receipts preserve their historical release-gate status; the December 23 final demonstration and verification are summarized above.
