import re
from pathlib import Path

from app.detectors.base import Detector, Finding


class DictionaryDetector(Detector):
    def __init__(self, dictionary_dir: str | Path = "data/dictionaries") -> None:
        self.dictionary_dir = Path(dictionary_dir)
        self.first_names_ru = self._load_words("first_names_ru.txt")
        self.last_names_ru = self._load_words("last_names_ru.txt")
        self.common_names_en = self._load_words("common_names_en.txt")

    def detect(self, text: str) -> list[Finding]:
        findings: list[Finding] = []
        occupied: list[tuple[int, int]] = []

        for finding in self._detect_full_names(text):
            findings.append(finding)
            occupied.append((finding.start, finding.end))

        for finding in self._detect_single_names(text):
            if not any(self._overlaps(finding.start, finding.end, start, end) for start, end in occupied):
                findings.append(finding)
        return findings

    def _detect_full_names(self, text: str) -> list[Finding]:
        findings: list[Finding] = []
        words = list(re.finditer(r"\b[А-ЯЁA-Z][А-ЯЁа-яёA-Za-z-]+\b", text))
        for left, right in zip(words, words[1:]):
            if text[left.end() : right.start()].strip():
                gap = text[left.end() : right.start()]
                if not re.fullmatch(r"[\s-]+", gap):
                    continue
            left_word = left.group(0)
            right_word = right.group(0)
            if self._is_ru_first(left_word) and self._is_ru_last(right_word):
                findings.append(self._person(text, left.start(), right.end(), "dictionary_full_name", 0.9))
            elif self._is_en_name(left_word) and self._is_en_name(right_word):
                findings.append(self._person(text, left.start(), right.end(), "dictionary_full_name", 0.85))
        return findings

    def _detect_single_names(self, text: str) -> list[Finding]:
        findings: list[Finding] = []
        for match in re.finditer(r"\b[А-ЯЁA-Z][А-ЯЁа-яёA-Za-z-]+\b", text):
            word = match.group(0)
            if self._is_ru_first(word) or self._is_en_name(word):
                findings.append(self._person(text, match.start(), match.end(), "dictionary_single_name", 0.72))
        return findings

    def _load_words(self, filename: str) -> set[str]:
        path = self.dictionary_dir / filename
        if not path.exists():
            return set()
        return {line.strip().casefold() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}

    def _is_ru_first(self, value: str) -> bool:
        return value.casefold() in self.first_names_ru

    def _is_ru_last(self, value: str) -> bool:
        return value.casefold() in self.last_names_ru

    def _is_en_name(self, value: str) -> bool:
        return value.casefold() in self.common_names_en

    @staticmethod
    def _person(text: str, start: int, end: int, source: str, confidence: float) -> Finding:
        return Finding("PERSON", text[start:end], start, end, source, confidence)

    @staticmethod
    def _overlaps(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
        return a_start < b_end and b_start < a_end
