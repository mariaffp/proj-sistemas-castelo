"""Perfil Comprador (cliente final).

Responsabilidade: ver eventos permitidos p/ sua idade, comprar e ver ingressos.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from usuario import Usuario
from venda import Venda

if TYPE_CHECKING:
    # Só para type hints — não executa em runtime, evita import circular.
    from evento import Evento
    from ingresso import Ingresso
    from lote import Lote
    from vendedor import Vendedor


class Comprador(Usuario):
    """Cliente: compra ingressos e consulta os seus QR Codes."""

    def __init__(self, nome, email, cpf, senha, data_nascimento: datetime):
        super().__init__(nome, email, cpf, senha)
        # TODO: validar data (hoje aceita nascimento no futuro).
        self.data_nascimento = data_nascimento
        self.vendas: list[Venda] = []  # TODO(DB): vira query por comprador_id.

    @property
    def idade(self) -> int:
        hoje = datetime.now()
        return hoje.year - self.data_nascimento.year - (
            (hoje.month, hoje.day) < (self.data_nascimento.month, self.data_nascimento.day)
        )

    def ver_eventos(self, eventos: list[Evento]) -> list[Evento]:
        """Só mostra eventos que a idade do comprador permite."""
        # TODO(API): filtrar também data futura + lote ativo (GET /eventos).
        return [e for e in eventos if self.idade >= e.classificacao_etaria]

    def ver_ingressos(self) -> list[Ingresso]:
        return [i for v in self.vendas for i in v.ingressos]

    def comprar_ingressos(self, vendedor: Vendedor, lote: Lote,
                          quantidade: int) -> Venda:
        if self.idade < lote.evento.classificacao_etaria:
            raise ValueError("Idade abaixo da classificação do evento.")
        # TODO: checar lote.ativo e quantidade > 0 ANTES de criar a Venda
        # (o construtor de Venda já mexe no estoque — ver venda.py).
        # TODO(DB): tudo dentro de 1 transação (criar venda + reservar estoque).
        venda = Venda(self, vendedor, lote, quantidade)
        self.vendas.append(venda)
        vendedor.vendas.append(venda)
        return venda
