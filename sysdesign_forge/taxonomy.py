"""Topic taxonomy definitions and validation helpers."""

from __future__ import annotations

VALID_CATEGORIES: tuple[str, ...] = (
    "scaling",
    "caching",
    "database",
    "consistency",
    "queues",
    "networking",
    "performance",
    "security",
    "reliability",
    "cost",
    "classic_design",
)


def normalize_category(category: str) -> str:
    """Normalize free-form category text to canonical form."""
    return category.strip().lower().replace(" ", "_")


def is_valid_category(category: str) -> bool:
    """Return True when category is part of defined taxonomy."""
    return normalize_category(category) in VALID_CATEGORIES


def require_valid_category(category: str) -> str:
    """Validate category and return normalized value."""
    normalized = normalize_category(category)
    if normalized not in VALID_CATEGORIES:
        valid = ", ".join(VALID_CATEGORIES)
        raise ValueError(f"Invalid category '{category}'. Expected one of: {valid}.")
    return normalized

