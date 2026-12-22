# Candidate only — alternate free Gemma 4 endpoint

On December 22, 2026 at 14:16 Bogotá, the original deployed Gemma 4 26B request reached Google AI Studio and returned HTTP 429, confirmed in OpenRouter Upstream Requests. No valid completion. A later retry also resulted in model abstention. The public text lookup succeeded independently. The API key was accepted by the gateway; do not buy credits or reuse an unrelated key.

The catalog lists the alternate google/gemma-4-31b-it:free endpoint on google-ai-studio, prompt/completion price zero, response_format supported, uptime_last_30m 100 at catalog check. This is metadata, not proof of inference or clinical performance.

Candidate changes only the hosted model literal. All provider restrictions, max_price zeros, no fallback, one-call limit, JSON-only validation, citation gate, case-data controls and local model remain unchanged. This is a distinct checkpoint; actual hosted inference, provider/cost trace and all role checks are required before adoption. Do not deploy this candidate without the owner's decision.

Owner authorized this reversible free-endpoint trial on December 22, 2026 at 14:23 Bogotá. Candidate remains unverified on the hosted endpoint. Local regression: 42/42 unit tests and 30/30 frozen replay; no live 31B inference claimed.
