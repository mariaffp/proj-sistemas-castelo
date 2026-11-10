"""Perfil Administrador (produtor).

Responsabilidade: aprovar/reprovar/cancelar vendas e corrigir dados.
É quem deveria cadastrar eventos (hoje isso está no Vendedor — ver vendedor.py).

BUG CORRIGIDO: a classe se chamava `adm` (minúsculo) mas o main.py usava
`Administrador`. Renomeada para o padrão CamelCase.
"""

from __future__ import annotations

from usuario import Usuario
from venda import Venda


class Administrador(Usuario):
    """Admin da produtora: gestão de vendas e eventos."""

    def __init__(self, nome, email, cpf, senha, nivel_acesso: str = "padrao"):
        super().__init__(nome, email, cpf, senha)
        self.nivel_acesso = nivel_acesso
        # SUGESTÃO: `nivel_acesso` solto ("padrao"?) vira bagunça.
        # Prefira o `role` do RBAC (ADMIN) + permissões fixas por endpoint.

    def aprovar_venda(self, venda: Venda) -> None:
        # TODO: máquina de estados! Hoje aprova qualquer venda, até sem
        # comprovante ou já cancelada. Exigir: status==PENDENTE e comprovante ok.
        venda.status = Venda.APROVADA
        venda.efetivar_ingressos()

    def reprovar_venda(self, venda: Venda) -> None:
        # TODO: só reprovar se PENDENTE; senão devolve estoque 2x (ver venda.py).
        venda.status = Venda.REPROVADA
        venda.devolver_estoque()

    def cancelar_venda(self, venda: Venda) -> None:
        # Regra crítica: cancelada zera faturamento/comissão sem apagar registro.
        # TODO: venda.calcular_comissao() ainda retorna valor cheio quando
        # CANCELADA — corrigir lá (retornar 0 ou filtrar nos relatórios).
        venda.status = Venda.CANCELADA
        venda.devolver_estoque()

    def corrigir_dados_venda(self, venda: Venda, **dados) -> None:
        # TODO(SEGURANÇA): setattr genérico deixa sobrescrever `id`, `status`,
        # `ingressos`... Use allowlist, ex: {"nome_titular", "email"}.
        for campo, valor in dados.items():
            if not hasattr(venda, campo):
                raise AttributeError(f"Venda não possui o campo '{campo}'")
            setattr(venda, campo, valor)
