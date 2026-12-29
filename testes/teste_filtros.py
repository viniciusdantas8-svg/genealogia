"""Testa os filtros de dados pessoais antes da publicação."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ferramentas"))
import confere


class Filtros(unittest.TestCase):
    def test_alertas_independentes_e_na_ordem(self) -> None:
        telefone = (
            "\uff11\uff12 \uff13\uff14\uff15\uff16-\uff17\uff18\uff19\uff10"
        )
        email = "curio" + "@invalid.test"
        codigo = "ABC1" + "-DEF"
        linha = f"{codigo} {email} {telefone}"
        self.assertEqual(
            confere.dados_pessoais(linha),
            ["telefone", "e-mail", "código de ficha do FamilySearch"],
        )
        self.assertEqual(
            confere.dados_pessoais(linha, codigo=False), ["telefone", "e-mail"]
        )
        self.assertEqual(confere.dados_pessoais(email), ["e-mail"])
        self.assertEqual(confere.dados_pessoais("55 - @ sem dados"), [])
