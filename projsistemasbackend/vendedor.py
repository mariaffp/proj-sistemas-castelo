"""Perfil Vendedor / Promoter.

Responsabilidade: ingestão de pedidos (parser do WhatsApp), acompanhamento
de vendas e comissões. NÃO deveria cadastrar eventos (papel do Admin/produtor).
"""

from __future__ import annotations

from evento import Evento
from usuario import Usuario
from venda import Venda


class Vendedor(Usuario):
    """Promoter: vende, acompanha comissão, usa o parser do WhatsApp."""

    def __init__(self, nome, email, cpf, senha,
                 codigo_vendedor: str, comissao: float = 0.10):
        super().__init__(nome, email, cpf, senha)
        self.codigo_vendedor = codigo_vendedor  # TODO(DB): UNIQUE no banco.
        # TODO: validar 0 <= comissao <= 1 (hoje aceita 10.0 = 1000%).
        self.comissao = comissao
        # TODO(DB): listas em memória somem no restart. No banco viram
        # relacionamentos (vendedor_id nas tabelas de eventos/vendas).
        self.eventos: list[Evento] = []
        self.vendas: list[Venda] = []

    def cadastrar_eventos(self, tema, artistas, data_evento,
                          classificacao_etaria: int = 0) -> Evento:
        # SUGESTÃO: mover para Administrador.cadastrar_evento(). Vendedor
        # criando evento quebra o RBAC do README (admin = gestão).
        evento = Evento(self, tema, artistas, data_evento, classificacao_etaria)
        self.eventos.append(evento)
        return evento

    def consultar_vendas(self) -> list[Venda]:
        # Retorna cópia: quem chama não corrompe a lista interna. Bom!
        # TODO(API): virar GET /vendedores/{id}/vendas com paginação.
        return list(self.vendas)

    def enviar_venda(self, venda: Venda) -> None:
        """Envia a venda para o administrador aprovar."""
        # NOTA: a Venda já nasce PENDENTE, então este método hoje é redundante.
        # SUGESTÃO: aqui entraria o parser do WhatsApp (RF04): receber o texto
        # colado, extrair qtd/lote/comprador e CRIAR a venda pendente.
        venda.status = Venda.PENDENTE
