"""Venda: o coração financeiro do sistema.

Ciclo: PENDENTE -> APROVADA (emite ingressos) | REPROVADA/CANCELADA (devolve estoque).
Regras críticas: comprovante único, cancelamento sem apagar registro.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ingresso import Ingresso
from usuario import _ids

if TYPE_CHECKING:
    # Só para type hints — evita import circular em runtime.
    from comprovante import Comprovante
    from comprador import Comprador
    from lote import Lote
    from vendedor import Vendedor


class Venda:
    # Status como strings: funciona, mas Enum evita typo ("APROVADA" vs "APROVADO").
    # TODO: trocar por `class StatusVenda(str, Enum)` — vira CHECK no banco.
    PENDENTE, APROVADA, REPROVADA, CANCELADA = (
        "PENDENTE", "APROVADA", "REPROVADA", "CANCELADA")

    def __init__(self, comprador: Comprador, vendedor: Vendedor,
                 lote: Lote, quantidade: int):
        # Reserva o estoque; decrementar_estoque valida qtd > 0, lote ativo e
        # saldo ANTES de mexer no estoque (se falhar, não há efeito colateral).
        lote.decrementar_estoque(quantidade)   # reserva o estoque
        self.id = next(_ids)
        self.data_hora = datetime.now()
        self.status = Venda.PENDENTE
        self.comprador = comprador
        self.vendedor = vendedor
        self.lote = lote
        # Preço CONGELADO na venda: mudança futura no lote não afeta esta venda.
        self.preco_unitario = lote.valor
        self._estoque_devolvido = False
        self.comprovante: Comprovante | None = None
        self.ingressos = [
            Ingresso(lote, comprador.nome, comprador.cpf, comprador.email)
            for _ in range(quantidade)
        ]

    # atributos "derivados": calculados, em vez de guardados e desatualizados
    @property
    def quantidade(self) -> int:
        # Derivado da lista real de ingressos: nunca desatualiza. Bom padrão!
        return len(self.ingressos)

    @property
    def codigo_vendedor(self) -> str:
        return self.vendedor.codigo_vendedor

    @property
    def valor_total(self) -> float:
        return self.quantidade * self.preco_unitario

    def recalcular_total(self) -> float:
        # NOTA: redundante com a property `valor_total` — pode apagar.
        return self.valor_total

    def calcular_comissao(self) -> float:
        # Cancelada/reprovada não gera comissão (zera sem apagar o registro).
        if self.status in (Venda.CANCELADA, Venda.REPROVADA):
            return 0.0
        return self.valor_total * self.vendedor.comissao

    def anexar_comprovante(self, comprovante: Comprovante) -> bool:
        # NOTA: comparar float com != dá problema (0.1+0.2); a API usa
        # tolerância (ver valores_iguais em api.py).
        if comprovante.valor != self.valor_total:
            raise ValueError("Valor do comprovante difere do total da venda.")
        # NOTA: mistura retorno bool com exceção — padronize (sugestão: exceção
        # sempre). E Pix duplicado deveria ser exceção, não `False` silencioso.
        if not comprovante.validar_duplicidade():
            return False
        self.comprovante = comprovante
        return True

    def efetivar_ingressos(self) -> None:
        # Emite o QR de todos os ingressos (chamado ao aprovar). Ok!
        for ing in self.ingressos:
            ing.marcar_como_emitido()

    def devolver_estoque(self) -> None:
        # Idempotente: reprovar + cancelar (ou duplo clique) devolve 1x só.
        if self._estoque_devolvido:
            return
        self._estoque_devolvido = True
        self.lote.estoque += self.quantidade

    def __str__(self) -> str:
        return (f"Venda #{self.id} [{self.status}] {self.quantidade}x "
                f"{self.lote.tipo} = R$ {self.valor_total:.2f}")
