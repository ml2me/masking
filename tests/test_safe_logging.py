from pathlib import Path

from app.logging.training_logger import TrainingLogger
from app.masking.masking_engine import MaskedEntity
from app.pipeline.final_classifier import FinalClassifierResult


def test_training_logger_does_not_write_original_pii(tmp_path: Path):
    logger = TrainingLogger(str(tmp_path), "secret", enabled=True)
    logger.log_event(
        session_id="demo-session",
        sanitized_text="Напиши <PERSON_abcd> на <EMAIL_1234>",
        masked_entities=[MaskedEntity("EMAIL", "<EMAIL_1234>", "regex", 1.0)],
        final_classifier=FinalClassifierResult("PASS", "ok", "catboost", 0.0),
        blocked=False,
        target_llm_provider="mock",
    )

    content = (tmp_path / "training_events.jsonl").read_text(encoding="utf-8")

    assert "user@example.test" not in content
    assert "demo-session" not in content
    assert "<EMAIL_1234>" in content
