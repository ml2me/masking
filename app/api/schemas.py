from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    version: str


class SanitizeRequest(BaseModel):
    session_id: str = Field(min_length=1)
    text: str


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1)
    text: str
    target_model: str | None = None


class RestoreRequest(BaseModel):
    session_id: str = Field(min_length=1)
    text: str


class MaskedEntityResponse(BaseModel):
    type: str
    placeholder: str
    source: str
    confidence: float


class FinalFindingResponse(BaseModel):
    type: str
    value_preview: str
    source: str


class FinalClassifierResponse(BaseModel):
    verdict: str
    reason: str
    mode: str
    score: float
    findings: list[FinalFindingResponse] = []


class SanitizeResponse(BaseModel):
    session_id: str
    status: str
    original_text_received: bool
    sanitized_text: str
    masked_entities: list[MaskedEntityResponse]
    final_classifier: FinalClassifierResponse
    summary: str
    warnings: list[str] = []


class ChatResponse(BaseModel):
    session_id: str
    status: str
    target_llm_provider: str | None = None
    sanitized_prompt: str
    restored_response: str | None = None
    masked_entities: list[MaskedEntityResponse]
    final_classifier: FinalClassifierResponse
    blocked_reason: str | None = None
    summary: str
    warnings: list[str] = []


class RestoreResponse(BaseModel):
    session_id: str
    restored_text: str
    warnings: list[str] = []
