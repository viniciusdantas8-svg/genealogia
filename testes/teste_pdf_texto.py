"""Testa a extração de texto de PDFs e imagens."""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))
import pdf_texto


class PdfTexto(unittest.TestCase):
    # O Python 3.9 ainda não tem typing.override.
    def setUp(self) -> None:  # ty: ignore[missing-override-decorator]
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pasta = Path(self.tmp.name)
        self.pdf = self.pasta / "livro.pdf"
        self.pdf.write_bytes(b"%PDF-1.4\n")
        self.img = self.pasta / "certidao.jpg"
        self.img.write_bytes(b"\xff\xd8\xff")
        self.saida = self.pasta / "saida.txt"

    def test_pdftotext_com_intervalo_de_paginas(self) -> None:
        chamado = []

        def fake_rodar(cmd: list[str], timeout: float | None = None) -> None:
            chamado.append((cmd, timeout))
            self.saida.write_text("pagina dez texto suficiente " * 5, "utf-8")

        with (
            mock.patch.object(
                pdf_texto.shutil,
                "which",
                side_effect=lambda x: (
                    "/usr/bin/pdftotext" if x == "pdftotext" else None
                ),
            ),
            mock.patch.object(pdf_texto, "rodar", side_effect=fake_rodar),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            pdf_texto.main(
                [
                    str(self.pdf),
                    str(self.saida),
                    "--de",
                    "10",
                    "--ate",
                    "20",
                    "--timeout",
                    "30",
                ]
            )
        self.assertEqual(
            chamado[0][0][:7],
            ["pdftotext", "-enc", "UTF-8", "-f", "10", "-l", "20"],
        )
        self.assertEqual(chamado[0][1], 30)

    def test_ocr_imagem_usa_tesseract_fora_do_mac(self) -> None:
        chamado = []

        def fake_rodar(cmd: list[str], timeout: float | None = None) -> None:
            chamado.append(cmd)
            self.saida.write_text("Certidão de Bento Jatobá", "utf-8")

        with (
            mock.patch.object(pdf_texto.sys, "platform", "linux"),
            mock.patch.object(
                pdf_texto.shutil,
                "which",
                side_effect=lambda x: (
                    "/usr/bin/tesseract" if x == "tesseract" else None
                ),
            ),
            mock.patch.object(pdf_texto, "rodar", side_effect=fake_rodar),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            pdf_texto.main([str(self.img), str(self.saida)])
        self.assertEqual(chamado[0][0], "tesseract")
        self.assertIn("-l", chamado[0])
        self.assertIn("por", chamado[0])

    def test_ocr_mac_passa_flags_de_faixa_e_sem_cortar(self) -> None:
        chamado = []

        def fake_rodar(cmd: list[str], timeout: float | None = None) -> None:
            chamado.append(cmd)
            self.saida.write_text("texto lido", "utf-8")

        with (
            mock.patch.object(pdf_texto.sys, "platform", "darwin"),
            mock.patch.object(
                pdf_texto.shutil,
                "which",
                side_effect=lambda x: (
                    "/usr/bin/swift" if x == "swift" else None
                ),
            ),
            mock.patch.object(pdf_texto, "rodar", side_effect=fake_rodar),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            pdf_texto.main(
                [
                    str(self.pdf),
                    str(self.saida),
                    "--ocr",
                    "--rapido",
                    "--sem-cortar",
                    "--de",
                    "2",
                    "--ate",
                    "5",
                ]
            )
        cmd = chamado[0]
        self.assertEqual(cmd[0], "swift")
        for flag in ("rapido", "--sem-cortar", "--de", "2", "--ate", "5"):
            self.assertIn(flag, cmd)

    def test_ocr_pdf_linux_passa_pages_no_ocrmypdf(self) -> None:
        chamado = []

        def fake_rodar(cmd: list[str], timeout: float | None = None) -> None:
            chamado.append(cmd)
            self.saida.write_text("texto lido", "utf-8")

        with (
            mock.patch.object(pdf_texto.sys, "platform", "linux"),
            mock.patch.object(
                pdf_texto.shutil,
                "which",
                side_effect=lambda x: (
                    "/usr/bin/ocrmypdf" if x == "ocrmypdf" else None
                ),
            ),
            mock.patch.object(pdf_texto, "rodar", side_effect=fake_rodar),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            pdf_texto.main(
                [
                    str(self.pdf),
                    str(self.saida),
                    "--ocr",
                    "--de",
                    "3",
                    "--ate",
                    "8",
                ]
            )
        self.assertEqual(chamado[0][0], "ocrmypdf")
        self.assertIn("--pages", chamado[0])
        self.assertIn("3-8", chamado[0])

    def test_recusa_intervalo_invalido(self) -> None:
        with self.assertRaises(SystemExit):
            pdf_texto.main(
                [str(self.pdf), str(self.saida), "--de", "10", "--ate", "5"]
            )
        with self.assertRaises(SystemExit):
            pdf_texto.main([str(self.pdf), str(self.saida), "--de", "0"])

    def test_de_grava_marcadores_de_pagina_reais(self) -> None:
        import buscar_texto

        def fake_rodar(cmd: list[str], timeout: float | None = None) -> None:
            self.saida.write_text(
                "pagina nove texto suficiente " * 4
                + "\f"
                + "pagina dez Bento Jatobá " * 4,
                "utf-8",
            )

        with (
            mock.patch.object(
                pdf_texto.shutil,
                "which",
                side_effect=lambda x: (
                    "/usr/bin/pdftotext" if x == "pdftotext" else None
                ),
            ),
            mock.patch.object(pdf_texto, "rodar", side_effect=fake_rodar),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            pdf_texto.main(
                [str(self.pdf), str(self.saida), "--de", "9", "--ate", "10"]
            )

        conteudo = self.saida.read_text("utf-8")
        self.assertIn("=== p9\n", conteudo)
        self.assertIn("=== p10\n", conteudo)
        pags = dict(buscar_texto.paginas(conteudo))
        self.assertIn(10, pags)
        self.assertIn("Bento Jatobá", pags[10])

    def test_ocr_pdf_linux_com_de_sem_ate_usa_end(self) -> None:
        import buscar_texto

        chamado = []
        self.pdf.write_bytes(
            b"%PDF-1.4\n1 0 obj << /Type /Pages /Count 15 >> endobj\n"
        )

        def fake_rodar(cmd: list[str], timeout: float | None = None) -> None:
            chamado.append(cmd)
            self.saida.write_text(
                (
                    "[OCR skipped on page(s) 1-9]\fpagina dez "
                    "Bento Jatobá\fpagina onze Rita Curió\f[OCR "
                    "skipped on page(s) 12-15]"
                ),
                "utf-8",
            )

        with (
            mock.patch.object(pdf_texto.sys, "platform", "linux"),
            mock.patch.object(
                pdf_texto.shutil,
                "which",
                side_effect=lambda x: (
                    "/usr/bin/ocrmypdf" if x == "ocrmypdf" else None
                ),
            ),
            mock.patch.object(pdf_texto, "rodar", side_effect=fake_rodar),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            pdf_texto.main(
                [str(self.pdf), str(self.saida), "--ocr", "--de", "10"]
            )
        self.assertIn("--pages", chamado[0])
        self.assertIn("10-15", chamado[0])
        conteudo = self.saida.read_text("utf-8")
        self.assertNotIn("OCR skipped", conteudo)
        self.assertIn("=== p10\n", conteudo)
        self.assertIn("=== p11\n", conteudo)
        pags = dict(buscar_texto.paginas(conteudo))
        self.assertIn("Bento Jatobá", pags[10])
        self.assertIn("Rita Curió", pags[11])

    def test_ocr_pdf_ate_descarta_bloco_final_pulado(self) -> None:
        import buscar_texto

        def fake_rodar(cmd: list[str], timeout: float | None = None) -> None:
            self.saida.write_text(
                "pagina um\fpagina dois\f[OCR skipped on page(s) 3-10]",
                "utf-8",
            )

        with (
            mock.patch.object(pdf_texto.sys, "platform", "linux"),
            mock.patch.object(
                pdf_texto.shutil,
                "which",
                side_effect=lambda x: (
                    "/usr/bin/ocrmypdf" if x == "ocrmypdf" else None
                ),
            ),
            mock.patch.object(pdf_texto, "rodar", side_effect=fake_rodar),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            pdf_texto.main(
                [str(self.pdf), str(self.saida), "--ocr", "--ate", "2"]
            )
        conteudo = self.saida.read_text("utf-8")
        self.assertNotIn("OCR skipped", conteudo)
        self.assertEqual(
            sorted(dict(buscar_texto.paginas(conteudo)).keys()), [1, 2]
        )


if __name__ == "__main__":
    unittest.main()
