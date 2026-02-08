from __future__ import annotations

from threading import Lock
from typing import Any, Dict, List, Optional

from langchain_core.documents import Document

from app.config import Settings
from app.models import ChatCitation, ChatResponse, ChatTurn
from app.services.llm import VertexLLMService
from app.services.rag import RAGService

CHAT_SYSTEM_PROMPT = """You are a clinical decision support assistant.
Use only the provided NG12 retrieved excerpts for clinical statements.
Return strict JSON with keys: answer, citations.
- answer: string
- citations: array of objects with keys source, page, chunk_id, excerpt
If evidence is insufficient, explicitly say so.
If the question is outside clinical NG12 context, refuse briefly.
No markdown and no extra keys.
"""

_REFUSAL_TEXT = (
    "I can only help with clinical NG12 guideline questions related to suspected cancer "
    "assessment and referral/investigation pathways."
)

_INSUFFICIENT_EVIDENCE_TEXT = "I couldn't find sufficient support in the retrieved NG12 excerpts for that question."


class ChatService:
    def __init__(self, *, settings: Settings, rag_service: RAGService, llm_service: VertexLLMService):
        self._settings = settings
        self._rag = rag_service
        self._llm = llm_service
        self._lock = Lock()
        self._history: Dict[str, List[ChatTurn]] = {}

    def clear_history(self, session_id: str) -> None:
        with self._lock:
            self._history.pop(session_id, None)

    def get_history(self, session_id: str) -> List[ChatTurn]:
        with self._lock:
            return list(self._history.get(session_id, []))

    def chat(self, session_id: str, message: str, top_k: Optional[int] = None) -> ChatResponse:
        if not self._is_clinical_query_with_context(message, session_id):
            return ChatResponse(session_id=session_id, answer=_REFUSAL_TEXT, citations=[], refused=True)

        effective_top_k = top_k if top_k is not None else self._settings.rag_top_k
        retrieved = self._rag.similarity_search(
            query=f"NG12 suspected cancer guidance: {message}",
            k=effective_top_k,
        )

        fallback_citations = self._rag.build_chat_citations(retrieved)
        if not retrieved:
            answer = _INSUFFICIENT_EVIDENCE_TEXT
            self._append_history(session_id, role="user", content=message)
            self._append_history(session_id, role="assistant", content=answer)
            return ChatResponse(session_id=session_id, answer=answer, citations=[], refused=False)

        context = self._rag.build_context_block(retrieved)
        history_text = self._build_history_text(session_id)
        user_prompt = f"""
Conversation so far:
{history_text}

Retrieved NG12 evidence:
{context}

Current user question:
{message}

Rules:
1) Use only the evidence above for clinical claims.
2) If evidence is insufficient, say that explicitly.
3) Return strict JSON with keys answer and citations.
4) citations must be an array of objects with keys source, page, chunk_id, excerpt.
""".strip()

        parsed = self._llm.generate_json(
            system_prompt=CHAT_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=self._settings.temperature_chat,
            max_output_tokens=900,
        )

        answer = str(parsed.get("answer", _INSUFFICIENT_EVIDENCE_TEXT)).strip() or _INSUFFICIENT_EVIDENCE_TEXT
        citations = self._normalize_citations(parsed.get("citations", []), fallback_citations, retrieved)

        self._append_history(session_id, role="user", content=message)
        self._append_history(session_id, role="assistant", content=answer)

        return ChatResponse(
            session_id=session_id,
            answer=answer,
            citations=citations,
            refused=False,
        )

    def _build_history_text(self, session_id: str) -> str:
        with self._lock:
            turns = self._history.get(session_id, [])[-(self._settings.chat_history_turns * 2) :]

        if not turns:
            return "(no prior conversation)"

        rendered = []
        for item in turns:
            rendered.append(f"{item.role}: {item.content}")
        return "\n".join(rendered)

    def _append_history(self, session_id: str, *, role: str, content: str) -> None:
        with self._lock:
            history = self._history.setdefault(session_id, [])
            history.append(ChatTurn(role=role, content=content))

    def _normalize_citations(
        self,
        raw: Any,
        fallback: List[ChatCitation],
        retrieved_docs: List[Document],
    ) -> List[ChatCitation]:
        if isinstance(raw, list):
            normalized: List[ChatCitation] = []
            for item in raw:
                if not isinstance(item, dict):
                    continue
                citation = self._citation_from_dict(item)
                if citation is None:
                    continue
                normalized.append(citation)

            if normalized:
                return normalized

        return fallback[: len(retrieved_docs)]

    @staticmethod
    def _citation_from_dict(item: Dict[str, Any]) -> Optional[ChatCitation]:
        source = str(item.get("source", "NG12 PDF")).strip() or "NG12 PDF"
        chunk_id = str(item.get("chunk_id", "")).strip()
        excerpt = str(item.get("excerpt", "")).strip()

        page_raw = item.get("page", 0)
        try:
            page = int(page_raw)
        except (TypeError, ValueError):
            page = 0

        if not chunk_id or not excerpt:
            return None

        return ChatCitation(
            source=source,
            page=page,
            chunk_id=chunk_id,
            excerpt=excerpt,
        )

    def _is_clinical_query_with_context(self, text: str, session_id: str) -> bool:
        """
        Determine if a query is clinical, considering session history.

        Strategy:
        1. If message contains clinical keywords -> allow
        2. Else if session has prior clinical context -> allow (for follow-ups)
        3. Else -> refuse

        This supports multi-turn conversations per Part 2 spec requirements.
        """
        # Check if current message has clinical keywords
        if self._has_clinical_keywords(text):
            return True

        # Check if session has prior clinical context (for follow-up questions)
        with self._lock:
            history = self._history.get(session_id, [])

        if not history:
            return False

        # Look at recent user messages for clinical context
        # Check last 3 user messages to determine if session is clinical
        user_messages = [turn.content for turn in history if turn.role == "user"][-3:]

        return any(self._has_clinical_keywords(msg) for msg in user_messages)

    @staticmethod
    def _has_clinical_keywords(text: str) -> bool:
        """Check if text contains clinical keywords."""
        lowered = text.lower()
        clinical_terms = {
            "ng12",
            "cancer",
            "oncology",
            "symptom",
            "hemoptysis",
            "hoarseness",
            "dysphagia",
            "haematuria",
            "anaemia",
            "cough",
            "referral",
            "investigation",
            "urgent",
            "tumour",
            "tumor",
            "diagnosis",
            "patient",
            "clinical",
            "guideline",
        }
        return any(term in lowered for term in clinical_terms)
