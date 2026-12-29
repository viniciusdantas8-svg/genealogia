"""Testa os acentos na saída dos comandos."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))
import pdf_texto

RAIZ = Path(__file__).resolve().parent.parent
FERRAMENTAS = RAIZ / "ferramentas"

FALTA = """no fim do script, antes do main(), ponha:
    from saida import acentos
    acentos()"""


class Acentos(unittest.TestCase):
    """Simula a saída do Windows com PYTHONIOENCODING."""

    def roda(
        self, *comando: str | Path, tabela: str = "cp1252"
    ) -> tuple[int, bytes, bytes]:
        ambiente = {**os.environ, "PYTHONIOENCODING": tabela}
        r = subprocess.run(
            [sys.executable, "-B", *map(str, comando)],
            capture_output=True,
            check=False,
            env=ambiente,
            timeout=60,
        )
        return r.returncode, r.stdout, r.stderr

    def scripts(self) -> list[Path]:
        return [
            p
            for p in sorted(FERRAMENTAS.glob("*.py"))
            if "\nif __name__ ==" in p.read_text("utf-8")
        ]

    def test_todo_script_escreve_em_utf8(self) -> None:
        self.assertGreater(len(self.scripts()), 10)
        for script in self.scripts():
            with self.subTest(script.name):
                _, saida, erro = self.roda(script, "--help")
                self.assertRegex(
                    (saida + erro).decode("utf-8", "replace"),
                    "[áéíóúâêôãõç]",
                    FALTA,
                )
                self.assertNotIn(
                    "\ufffd", (saida + erro).decode("utf-8", "replace"), FALTA
                )

    def test_nome_com_letra_de_fora_da_tabela_nao_derruba(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            lista = Path(t) / "nomes.csv"
            for comando in (
                ["anotar", "Władysław Jesion", "--nasceu", "1870"],
                ["quem", "Jesion"],
            ):
                codigo, saida, erro = self.roda(
                    FERRAMENTAS / "nomes.py", *comando, "--lista", lista
                )
                self.assertEqual(codigo, 0, erro.decode("utf-8", "replace"))
                self.assertIn("Władysław Jesion", saida.decode("utf-8"))

    def test_a_arvore_diz_o_resultado_com_acento(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            exemplo = RAIZ / "exemplo" / "arvore"
            codigo, saida, erro = self.roda(
                FERRAMENTAS / "arvore" / "monta.py",
                exemplo / "dados",
                exemplo / "fotos",
                Path(t) / "a.html",
            )
            self.assertEqual(codigo, 0, erro.decode("utf-8", "replace"))
            self.assertIn("histórias", saida.decode("utf-8"))

    def test_programa_de_pdf_e_lido_em_utf8(self) -> None:
        with (
            mock.patch.object(pdf_texto.subprocess, "run") as chamada,
            mock.patch.object(
                pdf_texto.shutil, "which", return_value="/usr/bin/pdfinfo"
            ),
        ):
            chamada.return_value = mock.Mock(
                returncode=0, stdout="Title: Álbum\nPages: 12\n", stderr=""
            )
            self.assertEqual(pdf_texto.contar_paginas_pdf("livro.pdf"), 12)
            pdf_texto.rodar(["pdftotext", "livro.pdf"])
        self.assertEqual(
            {c.kwargs["encoding"] for c in chamada.call_args_list}, {"utf-8"}
        )


if __name__ == "__main__":
    unittest.main()
