import hashlib


def compute_sha256(content: str | bytes) -> str:
    """Compute SHA-256 hex digest for document or chunk deduplication."""
    if isinstance(content, str):
        data = content.encode("utf-8")
    else:
        data = content
    return hashlib.sha256(data).hexdigest()
