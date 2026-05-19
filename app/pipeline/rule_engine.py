from app.detectors.base import Finding


STRICT_SOURCES = {"regex"}


class RuleEngine:
    def merge(self, findings: list[Finding]) -> list[Finding]:
        if not findings:
            return []

        sorted_findings = sorted(
            findings,
            key=lambda item: (item.start, -(item.end - item.start), self._source_priority(item.source)),
        )
        merged: list[Finding] = []

        for finding in sorted_findings:
            if not merged:
                merged.append(finding)
                continue
            previous = merged[-1]
            if finding.start < previous.end:
                merged[-1] = self._choose_better(previous, finding)
            else:
                merged.append(finding)
        return merged

    @staticmethod
    def _choose_better(left: Finding, right: Finding) -> Finding:
        left_len = left.end - left.start
        right_len = right.end - right.start
        if left.source in STRICT_SOURCES and right.source not in STRICT_SOURCES:
            return left
        if right.source in STRICT_SOURCES and left.source not in STRICT_SOURCES:
            return right
        if right_len > left_len:
            return right
        if right.confidence > left.confidence:
            return right
        return left

    @staticmethod
    def _source_priority(source: str) -> int:
        return 0 if source == "regex" else 1
