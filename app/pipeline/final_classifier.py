from dataclasses import dataclass, field
from pathlib import Path

from app.detectors.base import Finding
from app.detectors.dictionary_detector import DictionaryDetector
from app.detectors.regex_detector import RegexDetector
from app.models.final_classifier_features import FinalClassifierFeatureExtractor
from app.security.redaction import preview_value


@dataclass(frozen=True)
class FinalClassifierFinding:
    type: str
    value_preview: str
    source: str


@dataclass(frozen=True)
class FinalClassifierResult:
    verdict: str
    reason: str
    mode: str
    score: float
    findings: list[FinalClassifierFinding] = field(default_factory=list)


class FinalPrivacyClassifier:
    def __init__(
        self,
        regex_detector: RegexDetector,
        dictionary_detector: DictionaryDetector,
        mode: str = "catboost",
        model_path: str | None = None,
        threshold: float = 0.5,
    ) -> None:
        self.regex_detector = regex_detector
        self.dictionary_detector = dictionary_detector
        self.mode = mode
        self.model_path = model_path
        self.threshold = threshold
        self.extractor = FinalClassifierFeatureExtractor(regex_detector, dictionary_detector)
        self._model = self._load_catboost_model(model_path) if mode == "catboost" else None

    def classify(self, text: str) -> FinalClassifierResult:
        guard_findings = self._guard_findings(text)
        if guard_findings:
            return FinalClassifierResult(
                verdict="FAIL",
                reason="В тексте после маскирования найдены признаки незакрытых персональных данных",
                mode=self.mode,
                score=1.0,
                findings=[
                    FinalClassifierFinding(item.type, preview_value(item.value), f"{item.source}_guard")
                    for item in guard_findings
                ],
            )

        features = self.extractor.extract(text)
        score = self._score(features.as_list())
        if score >= self.threshold:
            return FinalClassifierResult(
                verdict="FAIL",
                reason="Финальный классификатор обнаружил риск незакрытых персональных данных",
                mode=self.mode,
                score=score,
                findings=[],
            )
        return FinalClassifierResult(
            verdict="PASS",
            reason="Персональные данные после маскирования не обнаружены",
            mode=self.mode,
            score=score,
            findings=[],
        )

    def _guard_findings(self, text: str) -> list[Finding]:
        return self.regex_detector.detect(text) + self.dictionary_detector.detect(text)

    def _score(self, features: list[float]) -> float:
        if self._model is None:
            # MVP fallback for local startup. The hard guards above still enforce fail-closed
            # on visible PII; this score handles residual weak signals.
            regex_findings, dictionary_findings, _, _, _, email_like, phone_like, card_like, passport_like = features
            weak_score = 0.0
            weak_score += min(regex_findings, 2) * 0.35
            weak_score += min(dictionary_findings, 2) * 0.25
            weak_score += 0.2 if email_like else 0
            weak_score += 0.2 if phone_like else 0
            weak_score += 0.2 if card_like else 0
            weak_score += 0.2 if passport_like else 0
            return min(weak_score, 1.0)
        probability = self._model.predict_proba([features])[0][1]
        return float(probability)

    @staticmethod
    def _load_catboost_model(model_path: str | None):
        if not model_path or not Path(model_path).exists():
            return None
        try:
            from catboost import CatBoostClassifier

            model = CatBoostClassifier()
            model.load_model(model_path)
            return model
        except Exception:
            return None
