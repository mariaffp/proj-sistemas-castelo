"""Lote: faixa de preço/estoque dentro de um evento (ex: 1º lote Pista).

Controla preço e estoque; é dono dos ingressos emitidos dele.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from usuario import _ids

if TYPE_CHECKING:
    # Só para type hints — evita import circular em runtime.
    from evento import Evento
    from ingresso import Ingresso


class Lote:
    """Lote com preço, estoque e flag ativo/inativo."""

    def __init__(self, evento: Evento, tipo: str, valor: float, estoque: int):
        self.id = next(_ids)
        self.evento = evento
        self.tipo = tipo
        # Preço em float (reais), igual ao schema (lotes.preco). Vendas antigas
        # não são afetadas: a Venda congela o preço — ver venda.py.
        self.valor = valor
        # TODO: separar `quantidade_total` de `quantidade_disponivel` (README)
        # para relatório de vendidos vs. restantes.
        self.estoque = estoque
        self.ativo = True
        self.ingressos: list[Ingresso] = []  # composição: Lote é dono dos Ingressos

    def mudar_valor(self, novo_valor: float) -> None:
        if novo_valor <= 0:
            raise ValueError("Valor deve ser positivo.")
        self.valor = novo_valor

    def decrementar_estoque(self, quantidade: int = 1) -> None:
        # Valida tudo antes de mexer no estoque (falha sem efeito colateral).
        # TODO(DB): reserva com UPDATE atômico (estoque >= qtd) p/ não vender
        # o mesmo ingresso 2x em picos de acesso.
        if quantidade <= 0:
            raise ValueError("Quantidade precisa ser maior que zero.")
        if not self.ativo or quantidade > self.estoque:
            raise ValueError("Lote inativo ou sem estoque suficiente.")
        self.estoque -= quantidade

    def __str__(self) -> str:
        return f"Lote {self.tipo} R$ {self.valor:.2f} (estoque: {self.estoque})"
