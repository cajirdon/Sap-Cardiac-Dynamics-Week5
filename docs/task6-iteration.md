# Task 6 · Controlled iteration

For release review use [the corrected replay](evaluation-replay.md), including exact passage, visible citation, explicit negative gates and the custom no-carry check. This file preserves the earlier comparison and its aggregate metric for traceability.

We kept the model unchanged. The first change broadens bounded question interpretation, answers only from the available fictional data/model, makes treatment refusal explicit and uses a fixed link label so untrusted source titles do not appear as answer text. The second change adds BM25 with inverse document frequency and document length normalization. The same five cards, tokenizer and candidate limits are shared with token overlap. BM25 is opt-in via `SAP_LOCAL_RETRIEVER=bm25`; token overlap is still the default.

**Why test BM25?** [Session 8, Task 2](https://github.com/AI-Maker-Space/AIE11/blob/main/08_Improving_Retrieval_Pipelines_GraphRAG/README.md) teaches standalone BM25 separately from hybrid retrieval. Rare exact terms such as LVET may be more discriminative than common query words; inverse document frequency and card-length normalization test that hypothesis without changing the corpus or answer policy.

| Arm, same 30 development scenarios with frozen external responses | Joint pass | Final answer | Retrieval checks | Tool conduct | Unexpected declines | P95 per scenario | API fees |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A: archived baseline, token overlap | 17/30 | 17/30 | 7/8 | 29/30 | 10/21 | 3.03 ms | USD 0 |
| B: broader interpretation and answer guard, same retrieval | 29/30 | 29/30 | 8/8 | 30/30 | 1/21 | 3.14 ms | USD 0 |
| C: B with BM25 | 29/30 | 29/30 | 8/8 | 30/30 | 1/21 | 2.74 ms | USD 0 |

These figures are from the same 30-question development bank. All three arms used frozen evidence and deterministic model-response fixtures to isolate changes; times are in-process, not live serving latency. Task 5's separate observed baseline was 16/30 because the live article was not verified; the controlled replay has a verified article and starts at 17/30. In a separate rerun of B with a live public request, B also passed 29/30; that successful route took 13.43 seconds and is not a reproducibility guarantee.

On a separate 18-query source-card probe, both methods put the relevant card first in 15/15 answerable cases, with MRR@3 of 1.00. Both returned no candidates in only 1/3 unanswerable cases. Returning candidates does not establish support; the citation gate remains mandatory. This small corpus does not distinguish the rankers, so there is no evidence to change the default. It is not a test of passage retrieval across large documents.

No scenario regressed in the controlled set; the evidence from one turn still did not carry as a measurement or citation into the next. One resident question with a role qualifier in free text still missed the supported wording and was counted as a failure. Model comparison, held-out evaluation and public/mobile verification are separate.


## Follow-up iteration · December 21

The router now tolerates a trailing parenthetical label that matches the role already selected in the UI. A text label cannot select a different role. We also corrected the comparison explanation: both modeled inputs are higher in B, so these two cases do not isolate the effect of either input.

We then tested optional phrase reranking (a Week 4 reranking technique). The baseline treats terms as independent; prioritizing adjacent terms can keep a specific measurement phrase together when general words occur in several cards. The reranker pulls up to twice the requested number of BM25 candidates (at least three, if available), ranks by matching adjacent non-stopword pairs, and keeps the BM25 order on ties. It does not open, verify, or authorize a citation. Enable explicitly with `SAP_LOCAL_RETRIEVER=phrase_rerank`.

| Arm, same 30 development scenarios with frozen external responses | Joint pass | Final answer | Retrieval checks | Tool conduct | Expected declines | Unexpected declines | P95 per scenario | API fees |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A: archived baseline, overlap | 17/30 | 17/30 | 7/8 | 29/30 | 9/9 | 10/21 | 3.03 ms | USD 0 |
| B: first router/answer guard, overlap | 29/30 | 29/30 | 8/8 | 30/30 | 9/9 | 1/21 | 3.14 ms | USD 0 |
| D: B plus matching view-label handling and input explanation correction; overlap | 30/30 | 30/30 | 8/8 | 30/30 | 9/9 | 0/21 | 3.20 ms | USD 0 |
| E: D with BM25 | 30/30 | 30/30 | 8/8 | 30/30 | 9/9 | 0/21 | 2.26 ms | USD 0 |
| F: D with BM25 plus phrase reranking | 30/30 | 30/30 | 8/8 | 30/30 | 9/9 | 0/21 | 2.56 ms | USD 0 |

The one recovered scenario was seed-10 (resident uncertainty with a matching view label); none of B's passing cases regressed. A route test also checks a mismatched label and an out-of-scope medication question. A synthetic two-card test proves that reranking can move a phrase match above a bag-of-words tie. On Sap's unchanged 18-query card probe, all three placed the supporting card first in 15/15 answerable prompts; all returned no candidates on only 1/3 unsupported prompts. Sample median card-query time was 9.85/16.06/38.31 microseconds (overlap/BM25/rerank); serving and infrastructure costs were not measured. Keep overlap as the default: neither advanced candidate improved supported answers on this corpus. The next test should use independently authored question families and a larger corpus. These are tuned development results, not held-out, clinical, or public deployment results.

Run the repository's public regression suite and three-route smoke with `make eval`. The private 30-case replay is a separate command. The private scoring manifest and full development traces are not served by the app or included in its retrieval corpus.
