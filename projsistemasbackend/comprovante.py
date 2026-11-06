# ----------------------------------------------------------------------
# Venda -> Comprovante
# ----------------------------------------------------------------------
class Comprovante:
    _pix_usados: set[str] = set()  # compartilhado por toda a classe

    def __init__(self, id_pix: str, valor: float, data_hora_pagamento: datetime):
        self.id = next(_ids)
        self.id_pix = id_pix
        self.valor = valor
        self.data_hora_pagamento = data_hora_pagamento
        self.status_validacao = "PENDENTE"

    def validar_duplicidade(self) -> bool:
        """True se o comprovante é novo; False se esse Pix já foi usado."""
        if self.id_pix in Comprovante._pix_usados:
            self.status_validacao = "DUPLICADO"
            return False
        Comprovante._pix_usados.add(self.id_pix)
        self.status_validacao = "VALIDO"
        return True
