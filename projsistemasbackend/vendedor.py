from __future__ import annotations

from evento import Evento
from usuario import Usuario
from venda import Venda


class Vendedor(Usuario):
    CAMPOS_EDITAVEIS_EVENTO = {"tema", "artistas", "data_evento",
                               "classificacao_etaria"}

    def __init__(self, nome, email, cpf, senha,
                 codigo_vendedor: str, comissao: float = 0.10,
                 empresa: str = ""):
        super().__init__(nome, email, cpf, senha)
        self.codigo_vendedor = codigo_vendedor
        self.comissao = comissao
        self.empresa = empresa
        self.eventos: list[Evento] = []
        self.vendas: list[Venda] = []

    def cadastrar_eventos(self, tema, artistas, data_evento,
                          classificacao_etaria: int = 0) -> Evento:
        evento = Evento(self, tema, artistas, data_evento, classificacao_etaria)
        self.eventos.append(evento)
        return evento

    def da_minha_equipe(self, outro: Vendedor) -> bool:
        return bool(self.empresa) and self.empresa == outro.empresa

    def pode_editar(self, evento: Evento) -> bool:
        return evento.vendedor is self or self.da_minha_equipe(evento.vendedor)

    def editar_evento(self, evento: Evento, **mudancas) -> Evento:
        if not self.pode_editar(evento):
            raise PermissionError("Só o dono ou a equipe pode editar este evento.")
        for campo, valor in mudancas.items():
            if campo not in Vendedor.CAMPOS_EDITAVEIS_EVENTO:
                raise AttributeError(f"Campo não editável: '{campo}'")
            setattr(evento, campo, valor)
        return evento

    def consultar_vendas(self) -> list[Venda]:
        return list(self.vendas)

    def _minha_venda(self, venda: Venda) -> None:
        if venda.vendedor is not self:
            raise PermissionError("Esta venda é de outro vendedor.")

    def aprovar_venda(self, venda: Venda) -> None:
        self._minha_venda(venda)
        if venda.status != Venda.PENDENTE:
            raise ValueError("Só vendas PENDENTES podem ser aprovadas.")
        if venda.comprovante is None:
            raise ValueError("Venda sem comprovante anexado.")
        venda.status = Venda.APROVADA
        venda.efetivar_ingressos()

    def reprovar_venda(self, venda: Venda) -> None:
        self._minha_venda(venda)
        if venda.status != Venda.PENDENTE:
            raise ValueError("Só vendas PENDENTES podem ser reprovadas.")
        venda.status = Venda.REPROVADA
        venda.devolver_estoque()

    def cancelar_venda(self, venda: Venda) -> None:
        self._minha_venda(venda)
        if venda.status in (Venda.CANCELADA, Venda.REPROVADA):
            raise ValueError("Venda já finalizada.")
        venda.status = Venda.CANCELADA
        venda.devolver_estoque()
