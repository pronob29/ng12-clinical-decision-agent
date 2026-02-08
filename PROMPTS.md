# Prompt Strategy

## Part 1: Risk Assessor
System prompt goals:
- Constrain model role to an oncologist assistant.
- Force strict JSON output with keys `decision`, `reasoning`, `citations`.
- Restrict decisions to `Urgent Referral`, `Urgent Investigation`, `Insufficient Evidence`.
- Require evidence-only reasoning based on retrieved NG12 chunks.
- Use Vertex function-calling orchestration (`get_patient`) to fetch structured patient data by `patient_id`.

User prompt composition:
- Structured patient facts (age, smoking history, symptoms, duration).
- Retrieved chunk context with page metadata (`[Chunk N | Page X] ...`).
- Explicit output formatting requirement for citation strings (`Page X: ...`).

## Part 2: Chat Assistant
System prompt goals:
- Constrain to clinical NG12 usage only.
- Force strict JSON output with keys `answer` and `citations`.
- Require structured citation objects with keys: `source`, `page`, `chunk_id`, `excerpt`.
- Permit refusal when query is out-of-scope.

User prompt composition:
- Truncated prior session history.
- Freshly retrieved chunks for the latest query.
- Rules to avoid unsupported medical claims.

## Guardrails
- Deterministic refusal path for non-clinical queries before LLM call.
- Low temperature defaults for reproducible behavior.
- JSON parsing fallback and citation fallback from retrieval docs.
