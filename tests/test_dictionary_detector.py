from app.detectors.dictionary_detector import DictionaryDetector


def test_dictionary_detector_masks_full_and_single_names():
    detector = DictionaryDetector()

    full = detector.detect("Напиши письмо Ивану Петрову")
    single = detector.detect("Напиши Ивану")
    english = detector.detect("John Smith asked")

    assert any(finding.type == "PERSON" and finding.value == "Ивану Петрову" for finding in full)
    assert any(finding.type == "PERSON" and finding.value == "Ивану" for finding in single)
    assert any(finding.type == "PERSON" and finding.value == "John Smith" for finding in english)
