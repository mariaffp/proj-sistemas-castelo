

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
        lote.ingressos.append(self)

    def validar_formato_email(self) -> bool:
        return bool(self._EMAIL.match(self.email_titular))

    def marcar_como_emitido(self) -> None:
        if not self.validar_formato_email():
            raise ValueError(f"E-mail inválido: {self.email_titular}")
        self.status_emissao = "EMITIDO"
        self.qr_code = uuid.uuid4().hex