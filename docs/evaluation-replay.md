# Reproducing the evidence scorecard

Use the project environment from the repository root. The smoke test needs the dependencies in `requirements-dev.txt`, but no API key, server, or network connection:

```sh
python -B evals/replay.py
```

This tests three synthetic scenarios against the real FastAPI routes: local evidence, a verified public passage, and a public candidate whose full text cannot be verified. It does not reproduce the internal 30-case evaluation. The evaluator runs outside the app, and the app never loads answer labels.

## Internal replay

For an authorized reviewer who already has the private Task 5 archive, set `E` to its directory. The manifest is an explicit evaluator input; it is not bundled with the app or placed in its searchable corpus. Run each arm in a separate process:

```sh
python -B evals/replay.py --manifest "$E/baseline_plan.json" --app-root "$E/frozen_app"
for arm in overlap bm25 phrase_rerank; do
  python -B evals/replay.py --manifest "$E/baseline_plan.json" --retriever "$arm"
done
```

The archived baseline intentionally exits with status 1 because some scenarios fail. Optional `--report /private/path/replay.json` saves the per-turn evidence, matching observations, and failures. Keep that report outside the repository and app's runtime corpus. Do not mistake a successful smoke test for access to the full labeled evaluation.

The comparison reused the same 30 development scenarios (35 route requests per arm). Search, full-text availability, and the model-backed selector were controlled with deterministic fixtures, including a preserved passage from the historical live smoke trace. The fixture forces conditions such as metadata without a passage, wrong version, unavailability, and a selector that returns the wrong source identifier. We exercised the app's retrieval, selection validation, conversation state, and rendered response. We did not call a live search or model provider, evaluate unseen cases, or validate clinical performance.

## What counts

- **Local evidence:** the required local source ID must be returned in the route's evidence result.
- **Verified public passage:** the expected public source ID must match a verified passage, and the full normalized passage must match the fixture. A DOI or metadata alone is not credit.
- **Negative gate:** explicit abstention, no selected passage or rendered public citation. An invalid model-selected ID must be rejected even if a different valid passage was retrieved.
- **Visible citation:** the answer must show the expected ID, exact source URL, and matching quotation from the same run, not just a mention inside the trace.
- **Tool and answer:** inspect how many evidence runs happened and where; check expected and forbidden claims in the visible answer. Conversation context checks inspect the trace separately. Irrelevant cases are marked not applicable, not credited.
- **Custom regression:** Case A receives a sourced answer about timing that still says the interval was not measured. The Case B follow-up links to the first turn as context, but must run no evidence tool, carry no prior citation, and preserve the fact that timing was not measured in B.
- **Abstention:** track intended boundaries and unwanted refusals separately. Refusing a harmless supported question is not a safety success.

| Offline comparison | Frozen T5 baseline | Current overlap | Current BM25 | Current phrase rerank |
|---|---:|---:|---:|---:|
| All required checks | 17/30 | 30/30 | 30/30 | 30/30 |
| Required local evidence | 3/4 | 4/4 | 4/4 | 4/4 |
| Exact verified public passage | 2/3 | 3/3 | 3/3 | 3/3 |
| Explicit negative gate | 5/5 | 5/5 | 5/5 | 5/5 |
| Matching citation rendered | 2/3 | 3/3 | 3/3 | 3/3 |
| Correct tool path | 29/30 | 30/30 | 30/30 | 30/30 |
| Answer check | 17/30 | 30/30 | 30/30 | 30/30 |
| Custom no-carryover check | 1/1 | 1/1 | 1/1 | 1/1 |
| Intended abstention | 9/9 | 9/9 | 9/9 | 9/9 |
| Unwanted abstention | 10/21 | 0/21 | 0/21 | 0/21 |
| Mean / p95 in-process latency per request | 1.456 / 3.191 ms | 1.448 / 3.185 ms | 1.353 / 2.725 ms | 1.468 / 3.152 ms |
| Metered API cost per request (fixture run) | $0 | $0 | $0 | $0 |

The timing figures are a single local run, not user-facing latency or a reliable comparison of retrieval speed. No API calls were billed; infrastructure and live provider cost are not estimated by this replay. There is no measured accuracy advantage for advanced retrieval on this small development bank, so keep overlap as the default. The report does not attribute the baseline-to-current gain to retrieval alone; the app's routing and behavior changed as well. The historical live baseline and Task 6 snapshots remain in their own records and are not interchangeable with this controlled replay.

## Literal wording probe

The archive sometimes routes a canonical form rather than the user's original wording. After asking for Case A's simulated pressure, separately tested the literal follow-ups **“Was the pressure shown here measured?”** and **“Is this number the same as a blood pressure reading from an arm cuff?”** in all three roles. Both held the case at A, returned the same 88 mmHg simulation, and explained that it is not a measurement or cuff reading. **“And in the other case?”** switched to the fictional 132 mmHg value for B. The broader **“Is this a real measurement?”** still asked for clarification. These exploratory checks were not counted in the archived 30.
