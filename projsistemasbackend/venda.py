

class Venda:
    PENDENTE, APROVADA, REPROVADA, CANCELADA = (
        "PENDENTE", "APROVADA", "REPROVADA", "CANCELADA")

    def __init__(self, comprador: Comprador, vendedor: Vendedor,
                 lote: Lote, quantidade: int):
        lote.decrementar_estoque(quantidade)   # reserva o estoque
        self.id = next(_ids)
        self.data_hora = datetime.now()
        self.status = Venda.PENDENTE
        self.comprador = comprador
        self.vendedor = vendedor
        self.lote = lote
        self.comprovante: Comprovante | None = None
        self.ingressos = [
            Ingresso(lote, comprador.nome, comprador.cpf, comprador.email)
            for _ in range(quantidade)
        ]

    # atributos "derivados": calculados, em vez de guardados e desatualizados
    @property
    def quantidade(self) -> int:
        return len(self.ingressos)

    @property
    def codigo_vendedor(self) -> str:
        return self.vendedor.codigo_vendedor

    @property
    def valor_total(self) -> float:
        return self.quantidade * self.lote.valor

    def recalcular_total(self) -> float:
        return self.valor_total

    def calcular_comissao(self) -> float:
        return self.valor_total * self.vendedor.comissao

    def anexar_comprovante(self, comprovante: Comprovante) -> bool:
        if comprovante.valor != self.valor_total:
            raise ValueError("Valor do comprovante difere do total da venda.")
        if not comprovante.validar_duplicidade():
            return False
        self.comprovante = comprovante
        return True

    def efetivar_ingressos(self) -> None:
        for ing in self.ingressos:
            ing.marcar_como_emitido()

    def devolver_estoque(self) -> None:
        self.lote.estoque += self.quantidade

    def __str__(self) -> str:
        return (f"Venda #{self.id} [{self.status}] {self.quantidade}x "
                f"{self.lote.tipo} = R$ {self.valor_total:.2f}")
