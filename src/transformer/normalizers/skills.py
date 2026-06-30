"""
Phase 3 normalizer: skills -> canonical lowercase names.

Handles the "cyclic skill syntax" edge case from the design doc:
"ML", "Machine-Learning", "machine learning", "ml/ai" should all collapse
to a small set of canonical names rather than being treated as distinct skills.
"""

from __future__ import annotations

import re

_ALIASES = {
    "ml": "machine learning",
    "machine-learning": "machine learning",
    "machinelearning": "machine learning",
    "ai": "artificial intelligence",
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
    "k8s": "kubernetes",
    "postgres": "postgresql",
    "reactjs": "react",
    "react.js": "react",
    "nodejs": "node.js",
}


def normalize_skill(raw: str) -> str:
    """Lowercase, strip punctuation except dots in things like 'node.js', collapse whitespace, alias-map."""
    token = raw.strip().lower()
    token = re.sub(r"[^\w\s.]", "", token)   # keep dots for "node.js"-style names
    token = re.sub(r"\s+", " ", token).strip()
    # also check a dot/hyphen-stripped form against the alias table
    stripped = token.replace(".", "").replace("-", "").replace(" ", "")
    return _ALIASES.get(token, _ALIASES.get(stripped, token))


def split_skill_blob(raw: str) -> list[str]:
    """
    Handles inputs like "ml/ai" or "python, django; flask" by splitting on
    common separators before normalizing each token individually.
    """
    parts = re.split(r"[\/,;|]", raw)
    return [normalize_skill(p) for p in parts if p.strip()]
