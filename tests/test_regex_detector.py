from app.detectors.regex_detector import RegexDetector


def test_regex_detector_finds_required_entities():
    detector = RegexDetector()
    text = "Email user@example.test phone +7 000 000-00-00 passport 4510 123456 INN 771234567890 SNILS 123-456-789 00 Card 4242 4242 4242 4242"
    types = {finding.type for finding in detector.detect(text)}

    assert "EMAIL" in types
    assert "PHONE" in types
    assert "PASSPORT_RU" in types
    assert "INN_RU" in types
    assert "SNILS_RU" in types
    assert "BANK_CARD" in types
