import json

from app.detectors.base import Detector, Finding
from app.detectors.local_llm_client import LocalLLMClient


class NERDetector(Detector):
    def __init__(self, client: LocalLLMClient) -> None:
        self.client = client
        self.warnings: list[str] = []

    def detect(self, text: str) -> list[Finding]:
        raise RuntimeError("Use detect_async for the local LLM NER detector")

    async def detect_async(self, text: str) -> list[Finding]:
        prompt = (
            "Найди в тексте персональные данные. Верни только JSON. "
            "Типы: PERSON, EMAIL, PHONE, ADDRESS, PASSPORT_RU, INN_RU, SNILS_RU, "
            "BANK_CARD, DATE_OF_BIRTH, IP_ADDRESS.\n\n"
            f"Текст:\n{text}"
        )
        try:
            content = await self.client.chat([{"role": "user", "content": prompt}], temperature=0.0)
            payload = json.loads(content)
        except Exception:
            self.warnings.append("local_ner_invalid_or_unavailable")
            return []

        findings: list[Finding] = []
        for item in payload.get("entities", []):
            value = str(item.get("value", "")).strip()
            if not value:
                continue
            start = text.find(value)
            if start < 0:
                continue
            findings.append(
                Finding(
                    type=str(item.get("type", "PERSON")),
                    value=value,
                    start=start,
                    end=start + len(value),
                    source="ner",
                    confidence=float(item.get("confidence", 0.7)),
                    reason=item.get("reason"),
                )
            )
        return findings
