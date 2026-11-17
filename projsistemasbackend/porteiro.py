from __future__ import annotations

from typing import TYPE_CHECKING

from usuario import Usuario

if TYPE_CHECKING:
    from ingresso import Ingresso


class Porteiro(Usuario):
    def validar_entrada(self, ingresso: Ingresso) -> bool:
        try:
            ingresso.usar_na_portaria()
        except ValueError:
            return False
        return True
