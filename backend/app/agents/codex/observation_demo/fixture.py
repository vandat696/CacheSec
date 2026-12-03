"""Synthetic, read-only source profile for the technical smoke, separate from research data."""

import hashlib
import json

FILES = {
    "quotation_validation.py": (
        "def review_expiration(expires_on):\n"
        "    return ['expiration_review'] if expires_on is None else []\n"
    ),
    "quotation_model.py": "class Quotation:\n    expires_on: str | None\n",
}
SYMBOL = "review_expiration"
SNAPSHOT = hashlib.sha256(json.dumps(FILES, sort_keys=True).encode()).hexdigest()
CONTRACT = "fixture-search-definition-read-file/v1"
