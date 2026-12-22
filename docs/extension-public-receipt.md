# Heart Failure Companion — public release verification

22 December 2026, Bogotá. The owner approved deploying the independently tested extension to the existing free Render service with the previous release available for rollback. No course submission has been made.

- Public URL: https://sap-cardiac-dynamics-week5.onrender.com/
- Review branch: https://github.com/cajirdon/Sap-Cardiac-Dynamics-Week5/tree/heart-failure-companion
- Deployed revision: `8920a0d0cc11225f6f493686847454cde11dd65d` (manual specific-commit deployment; the service's tracked branch remains hosted-review, auto-deploy off).
- Render deploy `dep-dcldr156e07s738ia04g`, triggered 15:28:52 local; startup/Live verified at 15:29:33; completed in 40.5 s. Plan unchanged (Free).
- Rollback baseline: deployed `8fb9a8c558b9390dd1f7b5674d636e82fb9461f8`, original branch `hosted-review`. No prior code or documentation was erased.
- Anonymous HTTPS checks after release, synthetic educational inputs only:

| Check | Status | Wall seconds |
|---|---:|---:|
| Health | 200, pass | 0.301 |
| Home, original case metrics and new workspace | 200, pass | 0.320 |
| Primary care natriuretic peptides, dated ESC correction | 200, pass | 0.326 |
| Resident rehabilitation and functional capacity | 200, pass | 0.358 |
| Patient swollen ankles | 200, pass | 0.430 |
| Same BNP card, switch to patient | 200, pass | 0.328 |
| Unsupported physics question abstains | 200, pass | 0.796 |
| Personal medication change declines | 200, pass | 0.352 |
| Stage 1 with later echo still withheld | 200, pass | 0.334 |
| Stage 3 with incomplete study, EF 55% and no confirmed phenotype | 200, pass | 0.789 |
| Lab changes only Ees, gives SV 66 mL, EF 55%, simulated pressure 105.6 mmHg | 200, pass | 0.352 |

The single original live scientific regression also passed: HTTP 200 in 4.511 s; public **PMC6713915** passage verified, selected by `nvidia/nemotron-3.5-super-vl:free`; fictional report continued to state mechanical timing was not measured. Turn event `9d89047a935343fea0c32d211e153c1c`; trace run `3ac0673b900d4c92bfc7523516bfa6f7`: local retrieval 0 ms, literature 2658 ms, model selection 1404 ms. The 11 extension checks did not call an outside model; this single request used the pre-existing pinned zero-price selector. Actual usage may vary with provider availability. The free instance may suspend after inactivity.

This receipt supplements the prior [NVIDIA verification](nvidia-live-receipt.md). The extension's [separate development checks](heart-failure-companion.md) measured 52 unit test methods, 18/18 role questions, 12/12 boundary behaviors, and maintained the 30/30 original frozen-fixture development replay. These are not clinical validation or evidence of unrestricted question answering. At 15:59 Bogotá on December 22, the owner reported a successful physical iPhone Safari retest of the expanded release. This is owner-reported functionality, not a clinical validation or independent device-lab result. The owner chose Companion as the final candidate. Video and formal submission remain pending.
