import re


class Preprocessor:
    def __init__(self, max_chars: int) -> None:
        self.max_chars = max_chars

    def process(self, text: str) -> str:
        if not isinstance(text, str):
            raise ValueError("text must be a string")
        normalized = re.sub(r"\s+", " ", text).strip()
        if not normalized:
            raise ValueError("text must not be empty")
        if len(normalized) > self.max_chars:
            raise ValueError(f"text exceeds max length {self.max_chars}")
        return normalized
