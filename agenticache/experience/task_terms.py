"""Lexical task features shared by hosts using experience ranking."""

import hashlib
import re
import unicodedata


def task_terms(prompt: str) -> tuple[str, ...]:
    words = re.findall(r"\w{3,}", unicodedata.normalize("NFKC", prompt).casefold())
    # Keep room for action/provenance in the store's 16 KiB evidence envelope.
    distinct = list(dict.fromkeys(words))[:128]
    return tuple(sorted(hashlib.sha256(word.encode()).hexdigest() for word in distinct))
