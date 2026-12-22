# Local release preflight · December 21, 2026

**Status:** Local content and workflow checks completed. No public app URL, shared repository, finished video, or submission was created. The approved access boundary stays in place.

| Check | Result |
| --- | --- |
| Rubric navigation | README links the seven tasks, three checked-in SVG diagrams, an evaluator-facing example set, harness configuration and representative traces. |
| Clean environment | MacStudio, Python 3.12.13; temporary new environment and 17 dependencies resolved and installed from the existing uv cache. Setup plus tests took about 1 second. Home page returned HTTP 200 after 0.68 s on local loopback. This excludes a cold dependency/model download and is not hosted timing. |
| Tests and replay | 35 unit/route tests, 3 public fixture smoke scenarios, and 30 private development scenarios replayed. See [strict denominators and comparison](evaluation-replay.md). |
| Original wording | Real HTTP, both fictional cases: asking if the pressure was measured or whether it is a cuff reading references the prior pressure case only. No earlier pressure context → clarify. |
| Three live lookups | Resident 8.69 s, Primary Care 3.82 s, Patient 5.98 s. All three selected a verified scientific passage while keeping the timing of the fictional case unmeasured. Each Case B follow-up kept that status without another search or inherited citation. Mean 6.16 s, range 3.82–8.69 s. This is a local smoke sample only. |
| Confidentiality | The external scientific request is fixed and public. The release tree does not contain the private evaluation manifest; the smoke runner accepts it only as an external evaluator argument. |

## External verification still required

1. Select and configure a hosted application and model runtime that execute the same complete flow. Localhost/Ollama on the Mac is not a public endpoint; do not expose it directly. If the serving model changes, repeat the relevant application comparisons and document the change.
2. Verify a standalone shared or public repo; do not expose prior course work, private manifests, credentials or traces with private context. Confirm release identity and exact links from a non-owner session.
3. On both signed-out laptop and phone, run the same case, open the literature evidence, verify the no-carry follow-up and confirm fresh-session isolation; test safe behavior when external search cannot verify a passage. Record time and the observed result separately on each target.
4. Record a live demo no longer than 10 minutes, check sound/player access as a viewer and use the instructor-accepted video route. Submit once and keep the receipt.
