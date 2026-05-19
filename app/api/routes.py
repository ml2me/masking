from fastapi import APIRouter, HTTPException

from app.api.schemas import (
    ChatRequest,
    ChatResponse,
    FinalClassifierResponse,
    FinalFindingResponse,
    HealthResponse,
    MaskedEntityResponse,
    RestoreRequest,
    RestoreResponse,
    SanitizeRequest,
    SanitizeResponse,
)
from app.config import settings
from app.detectors.dictionary_detector import DictionaryDetector
from app.detectors.regex_detector import RegexDetector
from app.llm.target_llm_client import TargetLLMClient
from app.logging.training_logger import TrainingLogger
from app.masking.masking_engine import MaskingEngine
from app.masking.mapping_store import MappingStore
from app.masking.restore_engine import RestoreEngine
from app.pipeline.final_classifier import FinalPrivacyClassifier
from app.pipeline.preprocessor import Preprocessor
from app.pipeline.rule_engine import RuleEngine
from app.pipeline.sanitizer import Sanitizer

router = APIRouter()

regex_detector = RegexDetector()
dictionary_detector = DictionaryDetector()
mapping_store = MappingStore(settings.session_ttl_seconds)
sanitizer = Sanitizer(
    preprocessor=Preprocessor(settings.max_prompt_chars),
    regex_detector=regex_detector,
    dictionary_detector=dictionary_detector,
    rule_engine=RuleEngine(),
    masking_engine=MaskingEngine(settings.hmac_secret),
    mapping_store=mapping_store,
    final_classifier=FinalPrivacyClassifier(
        regex_detector=regex_detector,
        dictionary_detector=dictionary_detector,
        mode=settings.final_classifier_mode,
        model_path=settings.final_classifier_model_path,
        threshold=settings.final_classifier_threshold,
    ),
)
restore_engine = RestoreEngine(mapping_store)
target_llm_client = TargetLLMClient(
    provider=settings.target_llm_provider,
    base_url=settings.target_llm_base_url,
    api_key=settings.target_llm_api_key,
    model=settings.target_llm_model,
    timeout=settings.target_llm_timeout_seconds,
    system_prompt=settings.target_llm_system_prompt,
)
training_logger = TrainingLogger(settings.log_dir, settings.hmac_secret, settings.enable_training_logs)


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", version=settings.version)


def _masked_entities_response(entities) -> list[MaskedEntityResponse]:
    return [
        MaskedEntityResponse(
            type=item.type,
            placeholder=item.placeholder,
            source=item.source,
            confidence=item.confidence,
        )
        for item in entities
    ]


def _final_classifier_response(result) -> FinalClassifierResponse:
    return FinalClassifierResponse(
        verdict=result.verdict,
        reason=result.reason,
        mode=result.mode,
        score=result.score,
        findings=[
            FinalFindingResponse(type=item.type, value_preview=item.value_preview, source=item.source)
            for item in result.findings
        ],
    )


@router.post("/sanitize", response_model=SanitizeResponse)
def sanitize(request: SanitizeRequest) -> SanitizeResponse:
    try:
        result = sanitizer.sanitize(request.session_id, request.text)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    training_logger.log_event(
        session_id=request.session_id,
        sanitized_text=result.sanitized_text,
        masked_entities=result.masked_entities,
        final_classifier=result.final_classifier,
        blocked=result.status == "blocked",
    )
    return SanitizeResponse(
        session_id=result.session_id,
        status=result.status,
        original_text_received=True,
        sanitized_text=result.sanitized_text,
        masked_entities=_masked_entities_response(result.masked_entities),
        final_classifier=_final_classifier_response(result.final_classifier),
        summary=result.summary,
        warnings=result.warnings,
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    try:
        result = sanitizer.sanitize(request.session_id, request.text)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if result.final_classifier.verdict != "PASS":
        training_logger.log_event(
            session_id=request.session_id,
            sanitized_text=result.sanitized_text,
            masked_entities=result.masked_entities,
            final_classifier=result.final_classifier,
            blocked=True,
            target_llm_provider=settings.target_llm_provider,
        )
        return ChatResponse(
            session_id=request.session_id,
            status="blocked",
            target_llm_provider=None,
            sanitized_prompt=result.sanitized_text,
            masked_entities=_masked_entities_response(result.masked_entities),
            final_classifier=_final_classifier_response(result.final_classifier),
            blocked_reason="После маскирования в тексте остались признаки персональных данных",
            summary=result.summary,
        )

    try:
        llm_response = await target_llm_client.complete(result.sanitized_text, request.target_model)
    except Exception as exc:
        training_logger.log_event(
            session_id=request.session_id,
            sanitized_text=result.sanitized_text,
            masked_entities=result.masked_entities,
            final_classifier=result.final_classifier,
            blocked=False,
            target_llm_provider=settings.target_llm_provider,
            technical_error=exc.__class__.__name__,
        )
        raise HTTPException(status_code=502, detail="Target LLM unavailable") from exc

    restored_response, warnings = restore_engine.restore(request.session_id, llm_response)
    training_logger.log_event(
        session_id=request.session_id,
        sanitized_text=result.sanitized_text,
        masked_entities=result.masked_entities,
        final_classifier=result.final_classifier,
        blocked=False,
        target_llm_provider=settings.target_llm_provider,
    )
    return ChatResponse(
        session_id=request.session_id,
        status="completed",
        target_llm_provider=settings.target_llm_provider,
        sanitized_prompt=result.sanitized_text,
        restored_response=restored_response,
        masked_entities=_masked_entities_response(result.masked_entities),
        final_classifier=_final_classifier_response(result.final_classifier),
        summary=result.summary,
        warnings=warnings,
    )


@router.post("/restore", response_model=RestoreResponse)
def restore(request: RestoreRequest) -> RestoreResponse:
    restored_text, warnings = restore_engine.restore(request.session_id, request.text)
    return RestoreResponse(session_id=request.session_id, restored_text=restored_text, warnings=warnings)
