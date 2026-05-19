from dataclasses import dataclass

from app.detectors.base import Finding
from app.security.hashing import hmac_digest


@dataclass(frozen=True)
class MaskedEntity:
    type: str
    placeholder: str
    source: str
    confidence: float


@dataclass(frozen=True)
class MaskingResult:
    sanitized_text: str
    entities: list[MaskedEntity]
    mappings: dict[str, dict[str, str]]


class MaskingEngine:
    def __init__(self, secret: str, hash_len: int = 8) -> None:
        self.secret = secret
        self.hash_len = hash_len

    def mask(self, session_id: str, text: str, findings: list[Finding]) -> MaskingResult:
        parts: list[str] = []
        cursor = 0
        entities: list[MaskedEntity] = []
        mappings: dict[str, dict[str, str]] = {}
        value_to_placeholder: dict[tuple[str, str], str] = {}

        for finding in sorted(findings, key=lambda item: item.start):
            if finding.start < cursor:
                continue
            normalized = finding.value.casefold().strip()
            key = (finding.type, normalized)
            placeholder = value_to_placeholder.get(key)
            if not placeholder:
                payload = f"{session_id}|{finding.type}|{normalized}"
                placeholder = f"<{finding.type}_{hmac_digest(self.secret, payload, self.hash_len)}>"
                value_to_placeholder[key] = placeholder

            parts.append(text[cursor : finding.start])
            parts.append(placeholder)
            cursor = finding.end
            mappings[placeholder] = {"original": finding.value, "type": finding.type}
            entities.append(MaskedEntity(finding.type, placeholder, finding.source, finding.confidence))

        parts.append(text[cursor:])
        return MaskingResult("".join(parts), entities, mappings)
