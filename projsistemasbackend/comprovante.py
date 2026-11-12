"""Comprovante Pix anexado à venda.

Regra crítica: 1 comprovante = 1 uso (transacao_id/hash único).
"""

from __future__ import annotations

from datetime import datetime

from usuario import _ids


class Comprovante:
    """Pix de uma venda. O `id_pix` nunca pode se repetir."""

    # BUG: set em memória — restart do servidor "esquece" os Pix usados e
    # permite reutilizar. TODO(DB): coluna `id_pix` UNIQUE no banco; a trava
    # vira constraint real, válida entre processos e deploys.
    _pix_usados: set[str] = set()

    def __init__(self, id_pix: str, valor: float, data_hora_pagamento: datetime):
        self.id = next(_ids)
        # TODO: normalizar (strip/upper) + guardar hash do comprovante; hoje
        # "PIX123" e " pix123 " passam como dois Pix diferentes.
        self.id_pix = id_pix
        self.valor = valor  # float em reais, igual ao schema (comprovantes.valor_total).
        self.data_hora_pagamento = data_hora_pagamento
        self.status_validacao = "PENDENTE"
        # TODO(DB): FK `venda_id` — hoje o vínculo só existe do lado da Venda.

    def validar_duplicidade(self) -> bool:
        """True se o comprovante é novo; False se esse Pix já foi usado."""
        # NOTA: valida E registra de uma vez. Se a venda falhar depois, o Pix
        # fica "queimado" à toa. TODO: separar `existe()` de `registrar_uso()`.
        if self.id_pix in Comprovante._pix_usados:
            self.status_validacao = "DUPLICADO"
            return False
        Comprovante._pix_usados.add(self.id_pix)
        self.status_validacao = "VALIDO"
        return True
