from dataclasses import dataclass

from app.detectors.dictionary_detector import DictionaryDetector
from app.detectors.regex_detector import RegexDetector
from app.masking.masking_engine import MaskedEntity, MaskingEngine
from app.masking.mapping_store import MappingStore
from app.pipeline.final_classifier import FinalClassifierResult, FinalPrivacyClassifier
from app.pipeline.preprocessor import Preprocessor
from app.pipeline.rule_engine import RuleEngine


@dataclass(frozen=True)
class SanitizationResult:
    session_id: str
    status: str
    sanitized_text: str
    masked_entities: list[MaskedEntity]
    final_classifier: FinalClassifierResult
    summary: str
    warnings: list[str]


class Sanitizer:
    def __init__(
        self,
        preprocessor: Preprocessor,
        regex_detector: RegexDetector,
        dictionary_detector: DictionaryDetector,
        rule_engine: RuleEngine,
        masking_engine: MaskingEngine,
        mapping_store: MappingStore,
        final_classifier: FinalPrivacyClassifier,
    ) -> None:
        self.preprocessor = preprocessor
        self.regex_detector = regex_detector
        self.dictionary_detector = dictionary_detector
        self.rule_engine = rule_engine
        self.masking_engine = masking_engine
        self.mapping_store = mapping_store
        self.final_classifier = final_classifier

    def sanitize(self, session_id: str, text: str) -> SanitizationResult:
        normalized = self.preprocessor.process(text)
        findings = self.regex_detector.detect(normalized) + self.dictionary_detector.detect(normalized)
        merged = self.rule_engine.merge(findings)
        masked = self.masking_engine.mask(session_id, normalized, merged)
        self.mapping_store.put_many(session_id, masked.mappings)
        final_result = self.final_classifier.classify(masked.sanitized_text)
        status = "masked" if final_result.verdict == "PASS" else "blocked"
        return SanitizationResult(
            session_id=session_id,
            status=status,
            sanitized_text=masked.sanitized_text,
            masked_entities=masked.entities,
            final_classifier=final_result,
            summary=self._summary(masked.entities, final_result),
            warnings=[],
        )

    @staticmethod
    def _summary(entities: list[MaskedEntity], final_result: FinalClassifierResult) -> str:
        counts: dict[str, int] = {}
        for entity in entities:
            counts[entity.type] = counts.get(entity.type, 0) + 1
        masked_part = ", ".join(f"{entity_type} - {count}" for entity_type, count in sorted(counts.items()))
        if final_result.verdict == "PASS":
            return f"Текст очищен. Замаскированы: {masked_part}. Финальная проверка {final_result.mode} пройдена."
        failed_type = final_result.findings[0].type if final_result.findings else "PII"
        return f"Запрос заблокирован. После маскирования обнаружен незакрытый {failed_type}. Отправка в LLM не выполнялась."
