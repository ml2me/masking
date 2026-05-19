from app.detectors.dictionary_detector import DictionaryDetector
from app.detectors.regex_detector import RegexDetector
from app.pipeline.final_classifier import FinalPrivacyClassifier


def test_final_classifier_passes_sanitized_text():
    classifier = FinalPrivacyClassifier(RegexDetector(), DictionaryDetector(), mode="catboost")

    result = classifier.classify("Напиши письмо <PERSON_abcd1234> на <EMAIL_1234abcd>")

    assert result.verdict == "PASS"


def test_final_classifier_fails_unmasked_pii():
    classifier = FinalPrivacyClassifier(RegexDetector(), DictionaryDetector(), mode="catboost")

    result = classifier.classify("Напиши письмо Ивану на user@example.test")

    assert result.verdict == "FAIL"
    assert result.findings
