import usuario

class adm(Usuario):
    def __init__(self, nome, email, cpf, senha, nivel_acesso: str = "padrao"):
        super().__init__(nome, email, cpf, senha)
        self.nivel_acesso = nivel_acesso

    def aprovar_venda(self, venda: Venda) -> None:
        venda.status = Venda.APROVADA
        venda.efetivar_ingressos()

    def reprovar_venda(self, venda: Venda) -> None:
        venda.status = Venda.REPROVADA
        venda.devolver_estoque()

    def cancelar_venda(self, venda: Venda) -> None:
        venda.status = Venda.CANCELADA
        venda.devolver_estoque()

    def corrigir_dados_venda(self, venda: Venda, **dados) -> None:
        for campo, valor in dados.items():
            if not hasattr(venda, campo):
                raise AttributeError(f"Venda não possui o campo '{campo}'")
            setattr(venda, campo, valor)
