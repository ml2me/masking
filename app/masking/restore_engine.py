import re

from app.masking.mapping_store import MappingStore


class RestoreEngine:
    PLACEHOLDER_RE = re.compile(r"<[A-Z_]+_[0-9a-f]{4,16}>")

    def __init__(self, store: MappingStore) -> None:
        self.store = store

    def restore(self, session_id: str, text: str) -> tuple[str, list[str]]:
        mappings = self.store.get_items(session_id)
        warnings: list[str] = []

        def replace(match: re.Match[str]) -> str:
            placeholder = match.group(0)
            item = mappings.get(placeholder)
            if not item:
                warnings.append(f"Unknown placeholder left unchanged: {placeholder}")
                return placeholder
            return item["original"]

        return self.PLACEHOLDER_RE.sub(replace, text), warnings
