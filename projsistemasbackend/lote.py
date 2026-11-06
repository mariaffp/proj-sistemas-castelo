

class Lote:
    def __init__(self, evento: Evento, tipo: str, valor: float, estoque: int):
        self.id = next(_ids)
        self.evento = evento
        self.tipo = tipo
        self.valor = valor
        self.estoque = estoque
        self.ativo = True
        self.ingressos: list[Ingresso] = []  # composição: Lote é dono dos Ingressos

    def mudar_valor(self, novo_valor: float) -> None:
        if novo_valor <= 0:
            raise ValueError("Valor deve ser positivo.")
        self.valor = novo_valor

    def decrementar_estoque(self, quantidade: int = 1) -> None:
        if not self.ativo or quantidade > self.estoque:
            raise ValueError("Lote inativo ou sem estoque suficiente.")
        self.estoque -= quantidade

    def __str__(self) -> str:
        return f"Lote {self.tipo} R$ {self.valor:.2f} (estoque: {self.estoque})"
