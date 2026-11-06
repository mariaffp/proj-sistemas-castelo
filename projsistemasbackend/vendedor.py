class Vendedor(Usuario):
    def __init__(self, nome, email, cpf, senha,
                 codigo_vendedor: str, comissao: float = 0.10):
        super().__init__(nome, email, cpf, senha)
        self.codigo_vendedor = codigo_vendedor
        self.comissao = comissao
        self.eventos: list[Evento] = [] 
        self.vendas: list[Venda] = []   

    def cadastrar_eventos(self, tema, artistas, data_evento,
                          classificacao_etaria: int = 0) -> Evento:
        evento = Evento(self, tema, artistas, data_evento, classificacao_etaria)
        self.eventos.append(evento)
        return evento

    def consultar_vendas(self) -> list[Venda]:
        return list(self.vendas)

    def enviar_venda(self, venda: Venda) -> None:
        """Envia a venda para o administrador aprovar."""
        venda.status = Venda.PENDENTE