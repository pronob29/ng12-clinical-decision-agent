from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class PatientRecord(BaseModel):
    patient_id: str
    name: str
    age: int
    gender: str
    smoking_history: str
    symptoms: List[str]
    symptom_duration_days: int


class RiskAssessmentRequest(BaseModel):
    patient_id: str = Field(..., description="Patient identifier, e.g. PT-101")


class RiskAssessmentResponse(BaseModel):
    patient_id: str
    decision: str
    reasoning: str
    citations: List[str]


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Client-managed chat session id")
    message: str = Field(..., min_length=1)
    top_k: Optional[int] = Field(default=None, ge=1, le=20)


class ChatCitation(BaseModel):
    source: str
    page: int
    chunk_id: str
    excerpt: str


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    citations: List[ChatCitation]
    refused: bool = False


class ClearHistoryRequest(BaseModel):
    session_id: str


class ClearHistoryResponse(BaseModel):
    session_id: str
    cleared: bool


class ChatHistoryResponse(BaseModel):
    session_id: str
    history: List[ChatTurn]


class HealthResponse(BaseModel):
    status: str
    chroma_path: str
    patients_count: int


class PatientListResponse(BaseModel):
    patients: List[PatientRecord]
