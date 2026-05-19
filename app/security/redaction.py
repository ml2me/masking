import re


def preview_value(value: str) -> str:
    if "@" in value:
        local, _, domain = value.partition("@")
        return f"{local[:1]}***@{domain}"
    digits = re.sub(r"\D", "", value)
    if len(digits) >= 6:
        return f"{value[:2]}***{value[-2:]}"
    if len(value) <= 2:
        return "***"
    return f"{value[:1]}***{value[-1:]}"
