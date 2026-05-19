import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.security.hashing import hmac_digest


class TrainingLogger:
    def __init__(self, log_dir: str, hmac_secret: str, enabled: bool = True) -> None:
        self.log_dir = Path(log_dir)
        self.hmac_secret = hmac_secret
        self.enabled = enabled
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.path = self.log_dir / "training_events.jsonl"

    def log_event(
        self,
        session_id: str,
        sanitized_text: str,
        masked_entities: list,
        final_classifier: object,
        blocked: bool,
        target_llm_provider: str | None = None,
        technical_error: str | None = None,
    ) -> str:
        prompt_id = f"p_{uuid4().hex[:12]}"
        if not self.enabled:
            return prompt_id
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "prompt_id": prompt_id,
            "session_hash": hmac_digest(self.hmac_secret, session_id, 16),
            "sanitized_text": sanitized_text,
            "masked_entity_types": [item.type for item in masked_entities],
            "detectors": sorted({item.source for item in masked_entities}),
            "final_classifier_mode": getattr(final_classifier, "mode", None),
            "final_score": getattr(final_classifier, "score", None),
            "final_verdict": getattr(final_classifier, "verdict", None),
            "blocked": blocked,
            "target_llm_provider": target_llm_provider,
            "technical_error": technical_error,
        }
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event, ensure_ascii=False) + "\n")
        return prompt_id
