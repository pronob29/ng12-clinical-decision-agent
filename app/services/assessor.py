from __future__ import annotations

from typing import Any

from app.config import Settings
from app.models import RiskAssessmentResponse
from app.services.llm import VertexLLMService
from app.services.patient_store import PatientStore
from app.services.rag import RAGService

ASSESSOR_SYSTEM_PROMPT = """You are an oncologist assistant.
You must use ONLY the provided NG12 guideline excerpts.
Return STRICT JSON with keys: decision, reasoning, citations.
Allowed decision values only: \"Urgent Referral\", \"Urgent Investigation\", \"Insufficient Evidence\".
If evidence is weak, contradictory, or missing, use \"Insufficient Evidence\".
Do not include markdown or extra keys.
"""


class RiskAssessor:
    def __init__(
        self,
        *,
        settings: Settings,
        patient_store: PatientStore,
        rag_service: RAGService,
        llm_service: VertexLLMService,
    ):
        self._settings = settings
        self._patient_store = patient_store
        self._rag = rag_service
        self._llm = llm_service

    def assess_risk(self, patient_id: str) -> RiskAssessmentResponse:
        patient = self._resolve_patient_via_tool(patient_id)

        search_query = self._build_search_query(patient.age, patient.symptoms)
        retrieved = self._rag.similarity_search(search_query, k=5)

        context = self._rag.build_context_block(retrieved)
        fallback_citations = self._rag.build_citations(retrieved)

        user_prompt = f"""
Patient profile:
- patient_id: {patient.patient_id}
- age: {patient.age}
- gender: {patient.gender}
- smoking_history: {patient.smoking_history}
- symptoms: {", ".join(patient.symptoms)}
- symptom_duration_days: {patient.symptom_duration_days}

Retrieved NG12 evidence:
{context}

Task:
1) Decide one of: Urgent Referral, Urgent Investigation, Insufficient Evidence.
2) Explain reasoning briefly and clinically.
3) Include citations as an array of strings formatted exactly as: "Page X: short evidence".
4) Base the decision ONLY on NG12 evidence above.
""".strip()

        parsed = self._llm.generate_json(
            system_prompt=ASSESSOR_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=self._settings.temperature_assessor,
            max_output_tokens=800,
        )

        decision = str(parsed.get("decision", "Insufficient Evidence")).strip()
        if decision not in {"Urgent Referral", "Urgent Investigation", "Insufficient Evidence"}:
            decision = "Insufficient Evidence"

        reasoning = str(parsed.get("reasoning", "Unable to determine from available NG12 excerpts.")).strip()

        raw_citations = parsed.get("citations", [])
        citations = self._normalize_citations(raw_citations, fallback_citations)

        return RiskAssessmentResponse(
            patient_id=patient_id,
            decision=decision,
            reasoning=reasoning,
            citations=citations,
        )

    @staticmethod
    def _build_search_query(age: int, symptoms: list[str]) -> str:
        symptom_text = ", ".join(symptoms)
        return f"NG12 suspected cancer guidance age {age}; symptoms: {symptom_text}"

    @staticmethod
    def _normalize_citations(raw: Any, fallback: list[str]) -> list[str]:
        if isinstance(raw, list):
            cleaned = [str(item).strip() for item in raw if str(item).strip()]
            if cleaned:
                return cleaned
        return fallback[:5]

    def _resolve_patient_via_tool(self, patient_id: str):
        tool_args = self._llm.call_single_function(
            user_prompt=(
                f"Retrieve patient data by calling get_patient for patient_id '{patient_id}'. "
                "Return only function call arguments."
            ),
            function_name="get_patient",
            function_description="Fetch a patient record from the local patient store by patient_id.",
            parameters_schema={
                "type": "object",
                "properties": {
                    "patient_id": {
                        "type": "string",
                        "description": "Patient identifier (e.g., PT-101).",
                    }
                },
                "required": ["patient_id"],
            },
            system_prompt=(
                "You orchestrate tools for oncology triage. "
                "When asked to fetch a patient, call the get_patient tool."
            ),
        )
        resolved_patient_id = str(tool_args.get("patient_id", "")).strip()
        if resolved_patient_id != patient_id:
            resolved_patient_id = patient_id
        return self._patient_store.get_patient(resolved_patient_id)
