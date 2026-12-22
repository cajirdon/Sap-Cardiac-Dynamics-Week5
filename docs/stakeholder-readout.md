# Sap | Cardiac Dynamics · Stakeholder readout

**Decision: continue as an educational prototype. Do not use it to diagnose, predict a patient's course, or choose treatment.**

A primary-care clinician receives a cardiac report with a number but not enough information to explain what caused it. Sap makes three things visible: what the fictional report actually records, what a simple model produces under stated assumptions, and what remains unmeasured. Residents, primary-care clinicians and patients can select their own view without changing the facts or their certainty.

The two fictional reports show the same ejection fraction (45.8%). The models produce different simulated end-systolic pressures (88 and 132 mmHg). Both model inputs change together; this comparison is not a way to infer contractility, pressure or ejection time in a patient. If users ask how ejection time is measured, Sap can locate a public scientific definition while keeping the case's timing labeled as unmeasured.

The controlled development test improved from 17/30 to 30/30 on the same scenarios, with no previously successful case worsening and all nine intended declines preserved. Two alternative retrieval methods did not improve results on this small corpus. A fresh local check verified all three live lookups (mean 6.16 seconds, range 3.82–8.69); an earlier live sample could not verify full text. The app kept timing unmeasured and did not reuse the citation without a new search. The controlled development score met the 90% engineering bar; the three-request timing sample is too small to certify the 15-second target for deployed users. Provider fees were zero in the offline comparison, not a hosted-cost estimate. These are local observations, not clinical validation, independent test results, a production latency estimate, or evidence that Sap saves time for users.

Next: validate the same release on mobile and desktop; then ask a primary-care clinician to identify the simulated number, the missing measurement and the source without help. Measure time to a verifiable explanation and count unsupported conclusions separately. No patient data are needed.

## December 22 hosted verification update

The NVIDIA free endpoint passed three public role checks with exact evidence, same simulated values, correct two-turn context and reset; total reported provider cost $0.00. See [the dated receipt](nvidia-live-receipt.md). The current regression suite passed 43/43, and the frozen bank 30/30; these are distinct from the small live sample. The owner reported successful iPhone Safari access and anonymous evaluator repository access was verified. The recorded demo and formal submission remain separate gates. Prior local results above are historical, not overwritten.
