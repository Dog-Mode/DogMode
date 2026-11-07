"""PDM (padrao descritivo de materiais): tidy tables for the seed, and the class proposal.

The class heuristic and the search text are the canonical ones of the cadastro-service
(``cadastro.normaliza.classe``, plan D18): one classification logic for the seed, the cadastro and
the saneamento. This module only adapts the ETL's pandas tables to it.
"""

import logging
import re

import pandas as pd

from cadastro.normaliza.classe import OBSOLETE_MARKER, ClassProposal, HeuristicaClasse, search_text
from cadastro.pdm.modelo import Pdm as PdmServico

logger = logging.getLogger(__name__)

_CLASS_SOB = "PDM110"
_CLASS_CONEXAO = "PDM050"
_NCM_PATTERN = re.compile(r"\d{4}\.\d{2}\.\d{2}")

__all__ = ["OBSOLETE_MARKER", "ClassProposal", "Pdm", "search_text", "tidy_tables"]


def _split_ncm(value: str | None) -> list[str]:
    return _NCM_PATTERN.findall(value or "")


def tidy_tables(pdm: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Turn the PDM sheets into join-friendly tables, keeping source location columns.

    Args:
        pdm: Raw PDM sheets keyed by sheet name.

    Returns:
        Tables keyed by their SQLite name.
    """
    classes = pdm["CLASSES"].rename(columns=str.lower)

    ncm_rows: list[dict[str, object]] = []
    for row in pdm["NCM_REFERENCIA"].itertuples(index=False):
        for ncm in _split_ncm(row.NCM):
            ncm_rows.append(
                {
                    "id_pdm": row.ID_PDM,
                    "ncm": ncm,
                    "regra": row.REGRA,
                    "fonte_linha": row.fonte_linha,
                }
            )
    noun_rows = [
        {"id_pdm": id_pdm, "substantivo_qualificador": r.SUBSTANTIVO_E_QUALIFICADOR}
        for sheet, id_pdm in (
            ("SUBSTANTIVOS_SOBRESSALENTES", _CLASS_SOB),
            ("SUBSTANTIVOS_CONEXOES", _CLASS_CONEXAO),
        )
        for r in pdm[sheet].itertuples(index=False)
    ]
    return {
        "pdm_classe": classes,
        "pdm_atributo": pdm["ATRIBUTOS"].rename(columns=str.lower),
        "pdm_ncm": pd.DataFrame(ncm_rows),
        "pdm_unidade": pdm["UNIDADES"].rename(columns=str.lower),
        "pdm_grupo": pdm["GRUPOS_MERCADORIA"].rename(columns=str.lower),
        "pdm_substantivo": pd.DataFrame(noun_rows),
        "pdm_regra": pdm["REGRAS_GERAIS"].rename(columns=str.lower),
    }


class Pdm:
    """Lookup structures derived from the tidy PDM tables."""

    def __init__(self, tables: dict[str, pd.DataFrame]) -> None:
        """Build the lookups and the canonical class heuristic.

        Args:
            tables: Output of :func:`tidy_tables`.
        """
        classes = tables["pdm_classe"]
        self.classes: dict[str, dict[str, str | None]] = {
            r["id_pdm"]: r for r in classes.to_dict("records")
        }
        self.units: frozenset[str] = frozenset(tables["pdm_unidade"]["unidade"])
        self.ncm_by_class: dict[str, frozenset[str]] = {
            id_pdm: frozenset(group["ncm"])
            for id_pdm, group in tables["pdm_ncm"].groupby("id_pdm")
        }
        # The heuristic reads only classes and the umbrella nouns; attributes are not needed here.
        servico = PdmServico.de_linhas(
            classes.to_dict("records"),
            [],
            tables["pdm_ncm"].to_dict("records"),
            self.units,
            tables["pdm_substantivo"].to_dict("records"),
        )
        self._heuristica = HeuristicaClasse(servico)

    def propose_class(self, description: str | None, grupo: str | None = None) -> ClassProposal:
        """Propose a PDM class with the canonical heuristic of the cadastro-service.

        Args:
            description: Long (or short) description as written in the source.
            grupo: Commodity group of the record, used only to detect sibling-class ambiguity.

        Returns:
            The proposal; ``id_pdm`` is None when nothing or more than one class matched.
        """
        return self._heuristica.propose(description, grupo)
