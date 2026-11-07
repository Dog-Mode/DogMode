"""Safe normalization for the seed: re-exports the canonical implementation of the cadastro-service.

The normalization lives in ``services/cadastro-service`` (``cadastro.normaliza.texto``, plan D9) so
the seed and the running service can never diverge; a divergence would make duplicate search fail
silently. Each normalizer returns the normalized value and the rule that produced it.
"""

from cadastro.normaliza.texto import (
    PACKAGING_UNITS,
    RULE_NCM,
    RULE_REF,
    RULE_TEXT,
    RULE_UNIT,
    UNIT_SYNONYMS,
    normalize_ncm,
    normalize_reference,
    normalize_text,
    normalize_unit,
    strip_accents,
)

__all__ = [
    "PACKAGING_UNITS",
    "RULE_NCM",
    "RULE_REF",
    "RULE_TEXT",
    "RULE_UNIT",
    "UNIT_SYNONYMS",
    "normalize_ncm",
    "normalize_reference",
    "normalize_text",
    "normalize_unit",
    "strip_accents",
]
