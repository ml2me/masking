import re

from app.detectors.base import Detector, Finding


class RegexDetector(Detector):
    PATTERNS: list[tuple[str, str]] = [
        ("EMAIL", r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        ("PHONE", r"(?<!\d)(?:\+7|8)\s?\(?\d{3}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)"),
        ("BANK_CARD", r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)"),
        ("IP_ADDRESS", r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
        ("PASSPORT_RU", r"(?<!\d)\d{4}\s?\d{6}(?!\d)"),
        ("INN_RU", r"(?<!\d)(?:\d{10}|\d{12})(?!\d)"),
        ("SNILS_RU", r"(?<!\d)\d{3}-\d{3}-\d{3}\s?\d{2}(?!\d)"),
        ("DATE_OF_BIRTH", r"\b(?:0?[1-9]|[12]\d|3[01])[./-](?:0?[1-9]|1[0-2])[./-](?:19|20)\d{2}\b"),
    ]

    def __init__(self) -> None:
        self._compiled = [(entity_type, re.compile(pattern)) for entity_type, pattern in self.PATTERNS]

    def detect(self, text: str) -> list[Finding]:
        findings: list[Finding] = []
        for entity_type, pattern in self._compiled:
            for match in pattern.finditer(text):
                value = match.group(0)
                if entity_type == "BANK_CARD" and not self._looks_like_card(value):
                    continue
                if entity_type == "IP_ADDRESS" and not self._valid_ip(value):
                    continue
                findings.append(
                    Finding(
                        type=entity_type,
                        value=value,
                        start=match.start(),
                        end=match.end(),
                        source="regex",
                        confidence=1.0,
                    )
                )
        return findings

    @staticmethod
    def _looks_like_card(value: str) -> bool:
        digits = re.sub(r"\D", "", value)
        if not 13 <= len(digits) <= 19:
            return False
        total = 0
        reverse_digits = digits[::-1]
        for index, char in enumerate(reverse_digits):
            digit = int(char)
            if index % 2 == 1:
                digit *= 2
                if digit > 9:
                    digit -= 9
            total += digit
        return total % 10 == 0

    @staticmethod
    def _valid_ip(value: str) -> bool:
        return all(0 <= int(part) <= 255 for part in value.split("."))
