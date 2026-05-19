from datetime import datetime, timedelta, timezone
from threading import Lock


class MappingStore:
    def __init__(self, ttl_seconds: int) -> None:
        self.ttl = timedelta(seconds=ttl_seconds)
        self._items: dict[str, dict] = {}
        self._lock = Lock()

    def put_many(self, session_id: str, mappings: dict[str, dict[str, str]]) -> None:
        now = datetime.now(timezone.utc)
        with self._lock:
            self._purge_expired(now)
            session = self._items.setdefault(
                session_id,
                {"created_at": now, "expires_at": now + self.ttl, "items": {}},
            )
            session["expires_at"] = now + self.ttl
            session["items"].update(mappings)

    def get_items(self, session_id: str) -> dict[str, dict[str, str]]:
        now = datetime.now(timezone.utc)
        with self._lock:
            self._purge_expired(now)
            session = self._items.get(session_id)
            if not session:
                return {}
            return dict(session["items"])

    def _purge_expired(self, now: datetime) -> None:
        expired = [session_id for session_id, value in self._items.items() if value["expires_at"] <= now]
        for session_id in expired:
            self._items.pop(session_id, None)
