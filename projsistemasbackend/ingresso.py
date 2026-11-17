from __future__ import annotations

import re
import uuid
from typing import TYPE_CHECKING

from usuario import _ids

if TYPE_CHECKING:
    from lote import Lote


class Ingresso:
    _EMAIL = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")

    def __init__(self, lote: Lote, nome_titular: str,
                 cpf_titular: str, email_titular: str):
        self.id = next(_ids)
        self.lote = lote
        self.nome_titular = nome_titular
        self.cpf_titular = cpf_titular
        self.email_titular = email_titular
        self.status_emissao = "PENDENTE"
        self.qr_code: str | None = None
        self.ja_utilizado = False
        lote.ingressos.append(self)

    def validar_formato_email(self) -> bool:
        return bool(self._EMAIL.match(self.email_titular))

    def marcar_como_emitido(self) -> None:
        if not self.validar_formato_email():
            raise ValueError(f"E-mail inválido: {self.email_titular}")
        self.status_emissao = "EMITIDO"
        self.qr_code = uuid.uuid4().hex

    def usar_na_portaria(self) -> None:
        if self.status_emissao != "EMITIDO":
            raise ValueError("Ingresso ainda não foi emitido.")
        if self.ja_utilizado:
            raise ValueError("Ingresso já utilizado.")
        self.ja_utilizado = True
