from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from usuario import Usuario
from venda import Venda

if TYPE_CHECKING:
    from evento import Evento
    from ingresso import Ingresso
    from lote import Lote
    from vendedor import Vendedor


class Comprador(Usuario):
    def __init__(self, nome, email, cpf, senha, data_nascimento: datetime):
        super().__init__(nome, email, cpf, senha)
        self.data_nascimento = data_nascimento
        self.vendas: list[Venda] = []

    @property
    def idade(self) -> int:
        hoje = datetime.now()
        return hoje.year - self.data_nascimento.year - (
            (hoje.month, hoje.day) < (self.data_nascimento.month, self.data_nascimento.day)
        )

    def ver_eventos(self, eventos: list[Evento]) -> list[Evento]:
        return [e for e in eventos if self.idade >= e.classificacao_etaria]

    def ver_ingressos(self) -> list[Ingresso]:
        return [i for v in self.vendas for i in v.ingressos]

    def comprar_ingressos(self, vendedor: Vendedor, lote: Lote,
                          quantidade: int) -> Venda:
        if self.idade < lote.evento.classificacao_etaria:
            raise ValueError("Idade abaixo da classificação do evento.")
        venda = Venda(self, vendedor, lote, quantidade)
        self.vendas.append(venda)
        vendedor.vendas.append(venda)
        return venda
