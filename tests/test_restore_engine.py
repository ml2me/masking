from app.masking.mapping_store import MappingStore
from app.masking.restore_engine import RestoreEngine


def test_restore_engine_restores_known_placeholders():
    store = MappingStore(ttl_seconds=3600)
    store.put_many("s1", {"<EMAIL_abcd>": {"original": "john@example.com", "type": "EMAIL"}})
    engine = RestoreEngine(store)

    restored, warnings = engine.restore("s1", "Mail <EMAIL_abcd>")

    assert restored == "Mail john@example.com"
    assert warnings == []


def test_restore_engine_keeps_unknown_placeholders():
    engine = RestoreEngine(MappingStore(ttl_seconds=3600))

    restored, warnings = engine.restore("s1", "Mail <EMAIL_abcd>")

    assert restored == "Mail <EMAIL_abcd>"
    assert warnings
