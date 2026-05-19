import hashlib
import hmac


def hmac_digest(secret: str, payload: str, length: int = 8) -> str:
    digest = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return digest[:length]
