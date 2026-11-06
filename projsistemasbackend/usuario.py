from usuario import Usuario

class Usuario:
    def __init__(self, nome: str, email: str, cpf: str, senha: str):
        self.id = next(_ids)
        self.nome = nome
        self.email = email
        self.cpf = cpf
        self._senha_hash = self._hash(senha)
        self.ativo = True

    @staticmethod
    def _hash(senha: str) -> str:
        return hashlib.sha256(senha.encode()).hexdigest()

    def autenticar(self, senha: str) -> bool:
        return self.ativo and self._hash(senha) == self._senha_hash

    def __str__(self) -> str:
        return f"{type(self).__name__}: {self.nome} <{self.email}>"

    