"""Zero-dependency T20 / IPL fantasy cricket scoring and XI validation engine."""

from .engine import (
    DEFAULT_RULES_PATH,
    load_rules,
    overs_to_decimal,
    score_player,
    score_squad,
    validate_squad,
)

__all__ = [
    "DEFAULT_RULES_PATH",
    "load_rules",
    "overs_to_decimal",
    "score_player",
    "score_squad",
    "validate_squad",
]
