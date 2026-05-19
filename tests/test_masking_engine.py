from app.detectors.base import Finding
from app.masking.masking_engine import MaskingEngine


def test_masking_engine_uses_hmac_placeholders_and_reuses_value_in_session():
    engine = MaskingEngine("secret")
    text = "Email john@example.com and john@example.com"
    findings = [
        Finding("EMAIL", "john@example.com", 6, 22, "regex", 1.0),
        Finding("EMAIL", "john@example.com", 27, 43, "regex", 1.0),
    ]

    result = engine.mask("s1", text, findings)

    assert "john@example.com" not in result.sanitized_text
    assert result.sanitized_text.count("<EMAIL_") == 2
    assert len(result.mappings) == 1
