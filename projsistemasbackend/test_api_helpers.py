import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from api import validar_dinheiro, valores_iguais


class TestDinheiro(unittest.TestCase):
    def test_validos(self):
        self.assertEqual(validar_dinheiro("80"), 80.0)
        self.assertEqual(validar_dinheiro(19.99), 19.99)
        self.assertEqual(validar_dinheiro("0.50"), 0.5)

    def test_invalidos(self):
        for ruim in ("0", "0.00", "-5", "abc", "", None):
            with self.subTest(ruim=ruim):
                self.assertRaises(ValueError, validar_dinheiro, ruim)

    def test_total_arredondado(self):
        self.assertEqual(round(3 * 19.99, 2), 59.97)

    def test_tolerancia(self):
        self.assertTrue(valores_iguais(59.97, 3 * 19.99))
        self.assertTrue(valores_iguais(80.0, 80.004))
        self.assertFalse(valores_iguais(80.0, 80.05))
        self.assertFalse(valores_iguais(160.0, 80.0))


if __name__ == "__main__":
    unittest.main()
