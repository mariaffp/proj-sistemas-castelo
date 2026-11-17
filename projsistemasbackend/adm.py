from __future__ import annotations

from usuario import Usuario
from vendedor import Vendedor


class Administrador(Usuario):
    def cadastrar_vendedor(self, nome, email, cpf, senha,
                           codigo_vendedor: str, comissao: float = 0.10,
                           empresa: str = "") -> Vendedor:
        if not 0 <= comissao <= 1:
            raise ValueError("Comissão precisa estar entre 0 e 1.")
        return Vendedor(nome, email, cpf, senha,
                        codigo_vendedor, comissao, empresa)

    def bloquear_vendedor(self, vendedor: Vendedor) -> None:
        vendedor.ativo = False

    def desbloquear_vendedor(self, vendedor: Vendedor) -> None:
        vendedor.ativo = True

    def ajustar_comissao(self, vendedor: Vendedor, nova: float) -> None:
        if not 0 <= nova <= 1:
            raise ValueError("Comissão precisa estar entre 0 e 1.")
        vendedor.comissao = nova

    def redefinir_senha(self, vendedor: Vendedor, nova_senha: str) -> None:
        vendedor.definir_senha(nova_senha)
