import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from adm import Administrador
from comprador import Comprador
from comprovante import Comprovante
from porteiro import Porteiro
from venda import Venda


def montar_cenario(comissao=0.10, empresa="Produtora X"):
    admin = Administrador("Dona", "eu@ticket.com", "000.000.000-00", "admin123")
    vendedor = admin.cadastrar_vendedor(
        "Lucas", "lucas@ticket.com", "111.111.111-11", "senha123",
        codigo_vendedor="V101", comissao=comissao, empresa=empresa)
    show = vendedor.cadastrar_eventos("Show", "Banda", datetime(2026, 12, 15))
    lote = show.adicionar_lote("Pista", valor=80.0, estoque=10)
    maria = Comprador("Maria", "maria@gmail.com", "333.333.333-33", "abc",
                      data_nascimento=datetime(2000, 5, 10))
    return admin, vendedor, show, lote, maria


class TestAdmin(unittest.TestCase):
    def test_cadastrar_vendedor(self):
        admin, vendedor, _, _, _ = montar_cenario()
        self.assertEqual(vendedor.empresa, "Produtora X")
        self.assertTrue(vendedor.autenticar("senha123"))
        with self.assertRaises(ValueError):
            admin.cadastrar_vendedor("X", "x@x.com", "999", "s",
                                     codigo_vendedor="V999", comissao=10.0)

    def test_bloquear_e_desbloquear(self):
        admin, vendedor, _, _, _ = montar_cenario()
        admin.bloquear_vendedor(vendedor)
        self.assertFalse(vendedor.autenticar("senha123"))
        admin.desbloquear_vendedor(vendedor)
        self.assertTrue(vendedor.autenticar("senha123"))

    def test_ajustar_comissao(self):
        admin, vendedor, _, _, _ = montar_cenario()
        admin.ajustar_comissao(vendedor, 0.2)
        self.assertEqual(vendedor.comissao, 0.2)
        with self.assertRaises(ValueError):
            admin.ajustar_comissao(vendedor, 2.0)

    def test_redefinir_senha(self):
        admin, vendedor, _, _, _ = montar_cenario()
        admin.redefinir_senha(vendedor, "nova123")
        self.assertFalse(vendedor.autenticar("senha123"))
        self.assertTrue(vendedor.autenticar("nova123"))


class TestVendedorEventos(unittest.TestCase):
    def test_dono_edita(self):
        _, vendedor, show, _, _ = montar_cenario()
        vendedor.editar_evento(show, tema="Novo")
        self.assertEqual(show.tema, "Novo")
        with self.assertRaises(AttributeError):
            vendedor.editar_evento(show, lote="X")

    def test_equipe_edita_e_estranho_nao(self):
        admin, _, show, _, _ = montar_cenario()
        colega = admin.cadastrar_vendedor(
            "Ana", "ana@ticket.com", "222.222.222-22", "s",
            codigo_vendedor="V102", empresa="Produtora X")
        rival = admin.cadastrar_vendedor(
            "Rui", "rui@ticket.com", "555.555.555-55", "s",
            codigo_vendedor="V103", empresa="Outra")
        colega.editar_evento(show, tema="Da equipe")
        self.assertEqual(show.tema, "Da equipe")
        with self.assertRaises(PermissionError):
            rival.editar_evento(show, tema="Invasao")

    def test_sem_empresa_nao_e_equipe(self):
        admin, _, show, _, _ = montar_cenario(empresa="")
        solto = admin.cadastrar_vendedor(
            "Sol", "sol@ticket.com", "777.777.777-77", "s",
            codigo_vendedor="V105", empresa="")
        with self.assertRaises(PermissionError):
            solto.editar_evento(show, tema="Invasao")


class TestVendedorVendas(unittest.TestCase):
    def test_aprovar_exige_comprovante(self):
        _, vendedor, _, lote, maria = montar_cenario()
        venda = maria.comprar_ingressos(vendedor, lote, 1)
        with self.assertRaises(ValueError):
            vendedor.aprovar_venda(venda)
        venda.anexar_comprovante(
            Comprovante("PIX-A1", venda.valor_total, datetime.now()))
        vendedor.aprovar_venda(venda)
        self.assertEqual(venda.status, Venda.APROVADA)
        self.assertEqual(venda.ingressos[0].status_emissao, "EMITIDO")

    def test_so_pendente_e_so_minha(self):
        admin, vendedor, _, lote, maria = montar_cenario()
        outro = admin.cadastrar_vendedor(
            "Rui", "rui2@ticket.com", "666.666.666-66", "s",
            codigo_vendedor="V104", empresa="Outra")
        venda = maria.comprar_ingressos(vendedor, lote, 1)
        with self.assertRaises(PermissionError):
            outro.aprovar_venda(venda)
        with self.assertRaises(PermissionError):
            outro.cancelar_venda(venda)
        venda.anexar_comprovante(
            Comprovante("PIX-A2", venda.valor_total, datetime.now()))
        vendedor.aprovar_venda(venda)
        with self.assertRaises(ValueError):
            vendedor.reprovar_venda(venda)
        with self.assertRaises(ValueError):
            vendedor.aprovar_venda(venda)

    def test_cancelar_devolve_estoque_uma_vez(self):
        _, vendedor, _, lote, maria = montar_cenario()
        venda = maria.comprar_ingressos(vendedor, lote, 2)
        self.assertEqual(lote.estoque, 8)
        vendedor.cancelar_venda(venda)
        self.assertEqual(lote.estoque, 10)
        self.assertEqual(venda.calcular_comissao(), 0.0)
        with self.assertRaises(ValueError):
            vendedor.cancelar_venda(venda)
        self.assertEqual(lote.estoque, 10)


class TestPorteiro(unittest.TestCase):
    def test_entrada_unica(self):
        _, vendedor, _, lote, maria = montar_cenario()
        porteiro = Porteiro("João", "joao@ticket.com", "444.444.444-44", "p")
        venda = maria.comprar_ingressos(vendedor, lote, 1)
        ing = venda.ingressos[0]
        self.assertFalse(porteiro.validar_entrada(ing))
        venda.anexar_comprovante(
            Comprovante("PIX-P1", venda.valor_total, datetime.now()))
        vendedor.aprovar_venda(venda)
        self.assertTrue(porteiro.validar_entrada(ing))
        self.assertFalse(porteiro.validar_entrada(ing))


if __name__ == "__main__":
    unittest.main()
