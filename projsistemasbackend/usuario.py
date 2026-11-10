"""Entidade base: Usuario.

Responsabilidade: dados de acesso comuns (nome, e-mail, CPF, senha, ativo).
As subclasses (Administrador, Vendedor, Comprador) especializam permissões.

NOTA DE ARQUITETURA: o README fala em RBAC com campo `role` + JWT, mas o
código usa herança. Para a API, prefira UMA tabela `users` com coluna `role`
(ADMIN/VENDEDOR/COMPRADOR/VALIDADOR) em vez de 3 tabelas — a herança some no DB.
O perfil VALIDADOR (portaria) ainda não existe como classe.
"""

from __future__ import annotations

import hashlib
from itertools import count

# TODO(DB): provisório! Contador em memória — zera a cada restart e não é
# único entre processos. No banco, use autoincrement (PK) ou UUID.
_ids = count(1)


class Usuario:
    """Base de todos os usuários do sistema."""

    def __init__(self, nome: str, email: str, cpf: str, senha: str):
        self.id = next(_ids)
        self.nome = nome
        self.email = email
        self.cpf = cpf
        # TODO(SEGURANÇA): SHA-256 puro sem salt é inseguro (rainbow table).
        # Troque por bcrypt/argon2 (ex: `pwdlib` ou `werkzeug.security`).
        self._senha_hash = self._hash(senha)
        # Soft delete / bloqueio: `ativo=False` em vez de deletar do banco.
        self.ativo = True
        # TODO: validar formato de e-mail e CPF aqui (hoje aceita qualquer string).
        # TODO(DB): `email` e `cpf` precisam de UNIQUE no banco.

    @staticmethod
    def _hash(senha: str) -> str:
        return hashlib.sha256(senha.encode()).hexdigest()

    def autenticar(self, senha: str) -> bool:
        """Confere a senha; usuário inativo nunca autentica."""
        return self.ativo and self._hash(senha) == self._senha_hash

    def __str__(self) -> str:
        return f"{type(self).__name__}: {self.nome} <{self.email}>"
