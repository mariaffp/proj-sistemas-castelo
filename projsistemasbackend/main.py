from __future__ import annotations

from datetime import datetime

from adm import Administrador
from comprador import Comprador
from comprovante import Comprovante
from porteiro import Porteiro

# o main já não é mais válido para esse projeto: os gatilhos para as funções e etc tem que vir do front para o backend, os gatilhos vem do frontend, dos botos e etc
def main() -> None:
    eu = Administrador("Dona", "mariaf@ingressso.com", "000.000.000-00", "admin123")
    vendedor = eu.cadastrar_vendedor(
        "Arthur", "arthur@ingresso.com", "111.111.111-11", "senha123",
        codigo_vendedor="V101", comissao=0.10, empresa="Produtora X")
    maria = Comprador("Maria", "maria@gmail.com", "333.333.333-33", "abc",
                      data_nascimento=datetime(2000, 5, 10))
    porteiro = Porteiro("João", "joao@ticket.com", "444.444.444-44", "porta123")

    show = vendedor.cadastrar_eventos("Festival Spring Break", "Banda X",
                                      datetime(2026, 12, 15),
                                      classificacao_etaria=18)
    vendedor.editar_evento(show, tema="Spirng Break 2026")
    pista = show.adicionar_lote("Pista", valor=80.0, estoque=100)

    venda = maria.comprar_ingressos(vendedor, pista, quantidade=2)
    print(venda)

    pix = Comprovante("PIX123", venda.valor_total, datetime.now())
    print("Comprovante aceito?", venda.anexar_comprovante(pix))

    vendedor.aprovar_venda(venda)
    print(venda)
    print("Comissão:", venda.calcular_comissao())
    print("Estoque restante:", pista.estoque)
    for ing in maria.ver_ingressos():
        print(ing.status_emissao, ing.qr_code)

    primeiro = maria.ver_ingressos()[0]
    print("Entrada liberada?", porteiro.validar_entrada(primeiro))
    print("Segunda tentativa?", porteiro.validar_entrada(primeiro))

    outra = maria.comprar_ingressos(vendedor, pista, 1)
    print("Pix reutilizado aceito?",
          outra.anexar_comprovante(Comprovante("PIX123", 80.0, datetime.now())))


if __name__ == "__main__":
    main()
