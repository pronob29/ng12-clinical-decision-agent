from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from app.config import Settings, get_settings
from app.models import (
    ChatRequest,
    ChatResponse,
    ChatHistoryResponse,
    ClearHistoryRequest,
    ClearHistoryResponse,
    HealthResponse,
    PatientListResponse,
    RiskAssessmentRequest,
    RiskAssessmentResponse,
)
from app.services.assessor import RiskAssessor
from app.services.chat import ChatService
from app.services.llm import VertexLLMService
from app.services.patient_store import PatientStore
from app.services.rag import RAGService


@dataclass
class ServiceContainer:
    settings: Settings
    patient_store: PatientStore
    rag: RAGService
    llm: Optional[VertexLLMService]
    assessor: Optional[RiskAssessor]
    chat: Optional[ChatService]
    init_error: Optional[str]


settings = get_settings()
app = FastAPI(title=settings.app_name, version=settings.app_version)
templates = Jinja2Templates(directory=str(settings.templates_dir))


def _build_services() -> ServiceContainer:
    patient_store = PatientStore(settings.resolved_patients_file)
    rag = RAGService(
        persist_dir=settings.resolved_chroma_dir,
        collection_name=settings.chroma_collection_name,
    )

    llm: Optional[VertexLLMService] = None
    assessor: Optional[RiskAssessor] = None
    chat: Optional[ChatService] = None
    init_error: Optional[str] = None

    try:
        llm = VertexLLMService(settings)
        assessor = RiskAssessor(
            settings=settings,
            patient_store=patient_store,
            rag_service=rag,
            llm_service=llm,
        )
        chat = ChatService(settings=settings, rag_service=rag, llm_service=llm)
    except Exception as exc:  # pragma: no cover
        init_error = str(exc)

    return ServiceContainer(
        settings=settings,
        patient_store=patient_store,
        rag=rag,
        llm=llm,
        assessor=assessor,
        chat=chat,
        init_error=init_error,
    )


services = _build_services()


@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    patient_ids = [p.patient_id for p in services.patient_store.list_patients()]
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "patient_ids": patient_ids,
        },
    )


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        chroma_path=str(services.rag.persist_dir),
        patients_count=services.patient_store.count(),
    )


@app.get("/api/patients", response_model=PatientListResponse)
def list_patients() -> PatientListResponse:
    return PatientListResponse(patients=services.patient_store.list_patients())


@app.post("/api/assess", response_model=RiskAssessmentResponse)
def assess(payload: RiskAssessmentRequest) -> RiskAssessmentResponse:
    if services.assessor is None:
        raise HTTPException(status_code=500, detail=f"LLM service not initialized: {services.init_error}")

    try:
        return services.assessor.assess_risk(payload.patient_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    if services.chat is None:
        raise HTTPException(status_code=500, detail=f"LLM service not initialized: {services.init_error}")

    return services.chat.chat(session_id=payload.session_id, message=payload.message, top_k=payload.top_k)


@app.post("/chat", response_model=ChatResponse)
def chat_spec(payload: ChatRequest) -> ChatResponse:
    if services.chat is None:
        raise HTTPException(status_code=500, detail=f"LLM service not initialized: {services.init_error}")

    return services.chat.chat(session_id=payload.session_id, message=payload.message, top_k=payload.top_k)


@app.post("/api/chat/clear", response_model=ClearHistoryResponse)
def clear_history(payload: ClearHistoryRequest) -> ClearHistoryResponse:
    if services.chat is None:
        raise HTTPException(status_code=500, detail=f"LLM service not initialized: {services.init_error}")

    services.chat.clear_history(payload.session_id)
    return ClearHistoryResponse(session_id=payload.session_id, cleared=True)


@app.get("/chat/{session_id}/history", response_model=ChatHistoryResponse)
def get_chat_history(session_id: str) -> ChatHistoryResponse:
    if services.chat is None:
        raise HTTPException(status_code=500, detail=f"LLM service not initialized: {services.init_error}")

    return ChatHistoryResponse(session_id=session_id, history=services.chat.get_history(session_id))


@app.delete("/chat/{session_id}", response_model=ClearHistoryResponse)
def delete_chat_session(session_id: str) -> ClearHistoryResponse:
    if services.chat is None:
        raise HTTPException(status_code=500, detail=f"LLM service not initialized: {services.init_error}")

    services.chat.clear_history(session_id)
    return ClearHistoryResponse(session_id=session_id, cleared=True)
