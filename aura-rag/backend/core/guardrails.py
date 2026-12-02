import re

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+system\s+prompt", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?system\s+prompt", re.IGNORECASE),
]

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")


def sanitize_retrieved_content(text: str) -> str:
    """Strip common prompt-injection directives from retrieved chunks."""
    cleaned = text
    for pat in INJECTION_PATTERNS:
        cleaned = pat.sub("[REDACTED_INJECTION]", cleaned)
    return cleaned


def redact_pii(text: str) -> str:
    """Redact emails and SSNs when workspace PII redaction is enabled."""
    text = EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    text = SSN_RE.sub("[REDACTED_SSN]", text)
    return text
