"""Ingresso: 1 unidade = 1 pessoa na portaria.

Cada ingresso tem QR próprio; validação precisa ser < 5s e anti-reutilização.
"""

from __future__ import annotations

import re
import uuid
from typing import TYPE_CHECKING

from usuario import _ids

if TYPE_CHECKING:
    # Só para type hints — evita import circular em runtime.
    from lote import Lote


class Ingresso:
    """Ingresso nominal com QR Code único (1 por pessoa)."""

    _EMAIL = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")

    def __init__(self, lote: Lote, nome_titular: str,
                 cpf_titular: str, email_titular: str):
        self.id = next(_ids)
        self.lote = lote
        self.nome_titular = nome_titular
        self.cpf_titular = cpf_titular
        self.email_titular = email_titular
        # TODO: status como string solta diverge do README (DISPONIVEL/
        # UTILIZADO/CANCELADO). Unificar com Enum + coluna no banco.
        self.status_emissao = "PENDENTE"
        self.qr_code: str | None = None
        # Efeito colateral escondido: se registrar no lote. Ok aqui, mas no
        # banco isso vira FK (ingresso.lote_id) — sem lista em memória.
        lote.ingressos.append(self)

    def validar_formato_email(self) -> bool:
        return bool(self._EMAIL.match(self.email_titular))

    def marcar_como_emitido(self) -> None:
        if not self.validar_formato_email():
            raise ValueError(f"E-mail inválido: {self.email_titular}")
        self.status_emissao = "EMITIDO"
        # BUG(SEGURANÇA): uuid aleatório não tem vínculo com a venda e não é
        # verificável. TODO: gerar payload (venda_id+ingresso_id+evento_id) +
        # HMAC-SHA256 com SECRET do servidor; QR = payload + assinatura.
        # TODO(DB): `qr_hash` UNIQUE + `data_checkin` + método `usar_na_portaria()`
        # com trava anti duplo check-in (UPDATE ... WHERE status=DISPONIVEL).
        self.qr_code = uuid.uuid4().hex
