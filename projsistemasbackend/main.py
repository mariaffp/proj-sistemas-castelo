from usuario import Usuario
from __future__ import annotations

import hashlib
import re
import uuid
from datetime import datetime
from itertools import count

# no futuro isso vem do banco de dados
_ids = count(1)



if __name__ == "__main__":
    vendedor = Vendedor("Lucas Andrade", "lucas@ticket.com", "111.111.111-11",
                        "senha123", codigo_vendedor="V101", comissao=0.10)
    admin = Administrador("Ana", "ana@ticket.com", "222.222.222-22", "admin")
    maria = Comprador("Maria", "maria@gmail.com", "333.333.333-33", "abc",
                      data_nascimento=datetime(2000, 5, 10))

    show = vendedor.cadastrar_eventos("Festival de Verão", "Banda X",
                                      datetime(2026, 12, 15),
                                      classificacao_etaria=18)
    pista = show.adicionar_lote("Pista", valor=80.0, estoque=100)

    venda = maria.comprar_ingressos(vendedor, pista, quantidade=2)
    vendedor.enviar_venda(venda)
    print(venda)

    pix = Comprovante("PIX123", venda.valor_total, datetime.now())
    print("Comprovante aceito?", venda.anexar_comprovante(pix))

    admin.aprovar_venda(venda)
    print(venda)
    print("Comissão:", venda.calcular_comissao())
    print("Estoque restante:", pista.estoque)
    for ing in maria.ver_ingressos():
        print(ing.status_emissao, ing.qr_code)

    # mesmo Pix de novo deve ser barrado
    outra = maria.comprar_ingressos(vendedor, pista, 1)
    print("Pix reutilizado aceito?",
          outra.anexar_comprovante(Comprovante("PIX123", 80.0, datetime.now())))