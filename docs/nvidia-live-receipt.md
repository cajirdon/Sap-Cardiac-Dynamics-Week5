# Public deployment verification — December 22, 2026

**Application:** https://sap-cardiac-dynamics-week5.onrender.com/  
**Running revision:** [8fb9a8c558b9390dd1f7b5674d636e82fb9461f8](https://github.com/cajirdon/Sap-Cardiac-Dynamics-Week5/tree/8fb9a8c558b9390dd1f7b5674d636e82fb9461f8). Render deployment `dep-dcld1tavcj2c73eqhjng`, manual deployment started 14:35:17 Bogotá. This receipt is a documentation-only update after the deployed revision; no runtime change.

The same bounded evidence selector was tested with Google AI Studio's Gemma 4 26B and 31B free endpoints; both returned 429. [31B receipt](gemma31b-live-receipt.md). The owner approved one distinct free provider, NVIDIA. Local Gemma 4 E4B remains the offline reference; hosted NVIDIA Nemotron 3.5 Super VL is a separate model checkpoint, not the subject of the local paired Gemma/MedGemma experiment. No paid fallback or newly exposed credential.

## Online smoke sample (three requests, no cookies or sign-in required)

All returned HTTP 200, displayed the same independently verified source `PMC6713915` and exact definition (source link: [Frontiers, DOI 10.3389/fphys.2019.01057](https://www.frontiersin.org/journals/physiology/articles/10.3389/fphys.2019.01057/full)), kept the fictional timing unmeasured and reported `accepted evidence` from `nvidia/nemotron-3.5-super-vl:free`. No actual patient information. Local source card `CTI-FDA-K252736` remained separate.

| Role / fictional case | Run ID | Wall time | Verified retrieval | Selection |
|---|---|---:|---:|---:|
| Primary Care / A | f685b69baa20449da1d94da2f28cf5cb | 11.178 s | 2281 ms | 8514 ms |
| Resident / A | 46167faa05014009864556512502672d | 2.460 s | 1152 ms | 956 ms |
| Patient / B | d22e33742e054437bcbfe9192dd81300 | 2.814 s | 1179 ms | 852 ms |

First request completed 19:36:28 UTC; other two immediately followed at 3+ second spacing. Three-request mean 5.484 s (range 2.460–11.178 s); not a representative distribution or clinical evaluation. Provider dashboard showed three completed requests with total $0.00 at 14:37–14:38 Bogotá. Individual generation record verified free variant, NVIDIA, `stop`, and $0.00; upstream example `gen-1797968214-bvzCbISHdiisSVeDMAXO` status 200, one attempt. This does not promise future availability or no hosting charges in other plans. Render Free suspends after inactivity; its cold-start delay is separate and not measured here.

## Separate public functional checks

All three home routes showed EF 45.8%, simulated pressures 88 and 132 mmHg. Resident context test: event `2397ac8cceef4248891319e7cfa8b035` explicitly resolved A/88 mmHg; event `f89322c2ff2740e2b4dc759877fbae25` resolved B/132 mmHg using the previous event; both explicitly simulated. After reset event `bba425f1c718437992b1f6d115a330ec` asked which case was meant. No literature call on the pressure turns. No carryover. Three home requests took 0.451, 1.194 and 0.352 s. Physical iPhone and evaluator access were subsequently confirmed; see the access addendum below. Video and formal submission remain distinct gates.

## Offline regression checkpoint

43/43 unit tests, 3/3 route smoke and 30/30 frozen development scenarios (35 routed requests, 9/9 intended declines, no unexpected declines). Fixture-driven replay does not exercise actual NVIDIA inference. Do not equate it with the three live tests, a holdout benchmark, clinical accuracy, or user time savings.

## Access addendum (December 22, 2026)

At 14:49 Bogotá the owner reported a successful physical iPhone Safari check following the mobile walkthrough request. This is owner-reported usability confirmation, not an independently recorded device test or a new inference benchmark. At approximately 14:58 Bogotá the standalone GitHub repository was verified public via an unauthenticated API request (HTTP 200, private=false). The branch `hosted-review` and its README returned HTTP 200 anonymously, pointed to the verified NVIDIA runtime and receipt, and contained no tags or releases. Use the [branch-qualified reviewer link](https://github.com/cajirdon/Sap-Cardiac-Dynamics-Week5/tree/hosted-review), not the earlier `main` README. The running code remains pinned to the revision above; this is a documentation-only access update. Demo and formal submission are still pending.
