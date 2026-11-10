"""Evento: show/festa criado pela produtora.

Agrega lotes (1 evento -> N lotes) e define a classificação etária.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from lote import Lote
from usuario import _ids

if TYPE_CHECKING:
    # Só para type hints — evita import circular em runtime.
    from vendedor import Vendedor


class Evento:
    """Evento com seus lotes. Dono ideal: Administrador (ver nota abaixo)."""

    def __init__(self, vendedor: Vendedor, tema: str, artistas: str,
                 data_evento: datetime, classificacao_etaria: int = 0):
        # TODO: padronizar `id` (outras classes usam `.id`, aqui é `.codigo_evento`).
        self.codigo_evento = next(_ids)
        # SUGESTÃO: dono deveria ser o Administrador/produtor, não o Vendedor.
        self.vendedor = vendedor
        self.tema = tema
        self.artistas = artistas
        # TODO: barrar data no passado + campos do README que faltam:
        # `local`, `descricao`, `capacidade_total`.
        self.data_evento = data_evento
        self.classificacao_etaria = classificacao_etaria
        self.lotes: list[Lote] = []       # Evento 1 --- 1..* Lote

    def adicionar_lote(self, tipo: str, valor: float, estoque: int) -> Lote:
        # TODO: impedir 2 lotes ativos do mesmo tipo + virada de lote
        # (fecha o atual, abre o próximo). Hoje aceita duplicado.
        lote = Lote(self, tipo, valor, estoque)
        self.lotes.append(lote)
        return lote

    def __str__(self) -> str:
        return f"{self.tema} ({self.data_evento:%d/%m/%Y}) - {self.artistas}"
