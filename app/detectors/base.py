from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    type: str
    value: str
    start: int
    end: int
    source: str
    confidence: float = 1.0
    reason: str | None = None


class Detector:
    def detect(self, text: str) -> list[Finding]:
        raise NotImplementedError
