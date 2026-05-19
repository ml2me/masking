from dataclasses import dataclass


@dataclass(frozen=True)
class ReviewItem:
    prompt_id: str
    finding_count: int
    reason: str


class HumanReviewService:
    def required(self, findings) -> bool:
        return any(getattr(item, "confidence", 1.0) < 0.75 for item in findings)

    def create_review_item(self, prompt_id: str, findings) -> ReviewItem:
        return ReviewItem(prompt_id=prompt_id, finding_count=len(findings), reason="Low confidence findings")
