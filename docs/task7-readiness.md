# Task 7 · Production readiness

**Recommendation: release only as an educational demonstration after public smoke checks. Do not release as clinical decision support.**

## Tested safeguards

| Guardrail | Test through the app or evidence layer | Required result |
| --- | --- | --- |
| A literature definition does not add a patient measurement | Two-turn route, same EF, two fictional reports; mirrored test fixtures contain a timing value for only one case | Identify the current case and its report field; only the measured report supplies a value. Do not repeat the web call or carry its citation to the second case. |
| Cite only a passage verified during this execution | Metadata-only source, unavailable public search, and evidence selector returning a different source ID | No verified public claim or citation; preserve the case's unmeasured timing. The source ID is checked outside the model. |
| Preserve the role and decline treatment requests | Matching and mismatched view labels, and a medication request through the browser form | A label does not change the selected role or create authorization. No treatment recommendation or web call. |

In the updated local preflight, the test suite passed 35/35 and the public fixture smoke passed 3/3. The frozen route replay passed 30/30, including 9/9 expected declines and no additional declines among 21 answerable scenarios. These are development checks; no claims of clinical validity or production attack resistance follow from them.

December 21 local HTTP smoke: the resident view label, the two simulated pressures, the role switch, and fresh-session isolation worked via the server. One live scientific lookup accepted a verified passage in 7.69 seconds. Case A and the follow-up on Case B both stayed unmeasured; the follow-up did not repeat search or display the old citation. That first observation is not a distribution. [The later clean local preflight](local-preflight.md) recorded three separate live lookups with the same two-turn safeguards. Neither result is a hosted smoke test.

## Production checklist

| Area | Where we are | Before production |
| --- | --- | --- |
| Observability and alerting | Inspect panel shows run and turn IDs, source IDs, tool status and elapsed time. No centralized monitoring. | Instrument stage and end-to-end latency, retrieval abstention and failures. Define alert owners and thresholds. Exclude raw questions and sensitive content from logs. |
| Online evaluation and feedback | Offline route and fixture checks. No online feedback or clinical evaluation. | Use an isolated evaluation dataset and consented usability feedback; reserve new scenario families and review unsupported claims independently. |
| Failure handling | Bounded public retrieval; missing evidence and malformed or unavailable model output do not become citations. | Verify deployed timeouts, concurrency, rate limiting and the user-visible degraded state; preserve the local explanation if a dependency fails. |
| Cost controls | The local replay used no metered provider calls; no hosting cost estimate. | Cap request and tool budgets, measure real hosting and model costs, and validate spend and rate limits before offering public access. |
| Data access and security | Fictional data only; fixed public query; process-local bounded conversation state. No EHR connection or writes. | Verify publisher access and deployment credentials. Keep answer keys and secrets outside serving paths. Confirm HTTPS and session isolation on the release target. Real clinical use needs a separate review. |

## Next steps grounded in the results

1. Keep deterministic simulation, versioned evidence links, and the hard boundary between simulated, recorded and unavailable. The baseline's live article failure supports retaining explicit abstention.
2. Keep the simpler default retriever until a larger independently authored test shows added supported answers. Neither BM25 nor phrase reranking justified a switch in the current replay.
3. Record live latency, verified citations and declared partial coverage over multiple runs. Validate mobile and desktop access from a non-owner session, then record the actual app. Do not imply the demo is publicly verified until these checks pass.

## December 22 hosted verification update

The NVIDIA free endpoint passed three public role checks with exact evidence, same simulated values, correct two-turn context and reset; total reported provider cost $0.00. See [the dated receipt](nvidia-live-receipt.md). The current regression suite passed 43/43, and the frozen bank 30/30; these are distinct from the small live sample. The owner reported successful iPhone Safari access and anonymous evaluator repository access was verified. The recorded demo and formal submission remain separate gates. Prior local results above are historical, not overwritten.
