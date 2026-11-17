from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from lote import Lote
from usuario import _ids

if TYPE_CHECKING:
    from vendedor import Vendedor


class Evento:
    def __init__(self, vendedor: Vendedor, tema: str, artistas: str,
                 data_evento: datetime, classificacao_etaria: int = 0):
        self.codigo_evento = next(_ids)
        self.vendedor = vendedor
        self.tema = tema
        self.artistas = artistas
        self.data_evento = data_evento
        self.classificacao_etaria = classificacao_etaria
        self.lotes: list[Lote] = []

    def adicionar_lote(self, tipo: str, valor: float, estoque: int) -> Lote:
        lote = Lote(self, tipo, valor, estoque)
        self.lotes.append(lote)
        return lote

    def __str__(self) -> str:
        return f"{self.tema} ({self.data_evento:%d/%m/%Y}) - {self.artistas}"
