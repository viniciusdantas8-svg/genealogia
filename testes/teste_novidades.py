"""Testa a revisão das contribuições antes do envio."""

from __future__ import annotations

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))
import nomes
import novidades

RAIZ = Path(__file__).resolve().parent.parent

FICHAS = """# Para dividir

## exemplo: Livro de sócios
- Tipo: arquivo
- Endereço: não conta

## Livros da filarmônica
- Tipo: arquivo
- Endereço: https://exemplo.com/filarmonica
- O que tem, lugar e anos: sócios, 1890 a 1940
- Para que serve: achar a profissão
- Como usar: pedir ao secretário
- Testei: procurei um nome que estava lá
- Dia: 26/12/2026
- Situação: nova

## Ler a margem primeiro
- Tipo: método
- Para que serve: andar depressa no livro
- Como fazer:
  1. Abrir a folha.
  2. Ler só o nome na margem.
- Exemplo: Bento, 1850
- Testei:
- Quando engana: margem cortada
- Dia: 26/12/2026

## Coisa antiga
- Tipo: arquivo
- Situação: mandada, https://exemplo.com/1
"""


class Novidades(unittest.TestCase):
    def test_repeticoes_preservam_linha_e_prioridade_do_par_exato(
        self,
    ) -> None:
        pares = {("bento", "silva"): "A", ("bento", "sylva"): "B"}
        texto = "Bento Sylva\nBento Souza\nBento Silva\nBento Sylva"
        self.assertEqual(
            novidades.ocorrencias_da_familia(texto, pares),
            [(1, "B"), (3, "A"), (4, "B")],
        )
        self.assertTrue(novidades._casa_palavra("sylva", "silva"))

    # typing.override só está disponível a partir do Python 3.12.
    def setUp(self) -> None:  # ty: ignore[missing-override-decorator]
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.casa = Path(pasta.name)
        self.fichas = self.casa / "PARA.md"
        self.fichas.write_text(FICHAS, "utf-8")
        self.lista = self.casa / "nomes.csv"
        nomes.gravar(
            [
                nomes.linha(
                    "Capitão Bento de Souza Jatobá",
                    outras_formas="Bento Jathobá",
                ),
                nomes.linha("Rita Curió"),
            ],
            self.lista,
        )
        for d in novidades.ONDE:
            (self.casa / d).mkdir(parents=True)
        self.guia = self.casa / "fontes" / "bahia.md"
        self.guia.write_text("# Bahia\n", "utf-8")

    def roda(self, *args: str | Path) -> tuple[int | str, str]:
        saida, velho = io.StringIO(), sys.argv
        sys.argv = [
            "x",
            "--fichas",
            str(self.fichas),
            "--lista",
            str(self.lista),
            "--raiz",
            str(self.casa),
            *map(str, args),
        ]
        codigo = 0
        try:
            with contextlib.redirect_stdout(saida):
                novidades.main()
        except SystemExit as e:
            if not isinstance(e.code, (int, str, type(None))):
                raise
            codigo = e.code or 0
        finally:
            sys.argv = velho
        return codigo, saida.getvalue()

    def test_mostra_so_as_novas_e_o_que_falta(self) -> None:
        codigo, s = self.roda("ver")
        self.assertEqual(codigo, 0)
        self.assertIn("2 para mandar", s)
        self.assertNotIn("exemplo", s)
        self.assertNotIn("Coisa antiga", s)
        self.assertRegex(s, r"Livros da filarmônica  \[arquivo\]\n  pronta")
        self.assertRegex(
            s, r"Ler a margem primeiro  \[método\]\n  falta: Testei"
        )

    def test_so_o_titulo_nao_basta(self) -> None:
        for tipo, campos in (
            ("método", novidades.CAMPOS["método"]),
            ("arquivo", novidades.CAMPOS[""]),
        ):
            self.fichas.write_text(
                f"## Filtrar por lugar\n- Tipo: {tipo}\n", "utf-8"
            )
            s = self.roda()[1]
            self.assertIn("falta: " + ", ".join(campos), s)
            self.assertNotIn("pronta", s)

    def test_sem_comando_mostra(self) -> None:
        self.assertIn("2 para mandar", self.roda()[1])

    def test_avisa_quando_ja_existe(self) -> None:
        self.guia.write_text(
            "Veja [aqui](http://www.exemplo.com/filarmonica/).\n", "utf-8"
        )
        self.assertIn(
            "já está em fontes/bahia.md (endereço exemplo.com/filarmonica)",
            self.roda()[1],
        )
        self.guia.write_text("- **Ler a MARGEM primeiro**: sempre.\n", "utf-8")
        self.assertIn(
            "já está em fontes/bahia.md (mesmo título)", self.roda()[1]
        )

    def test_compara_com_o_projeto_de_hoje(self) -> None:
        def git(onde: Path, *args: str) -> None:
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(onde),
                    "-c",
                    "user.name=x",
                    "-c",
                    "user.email=x@users.noreply.github.com",
                    *args,
                ],
                check=True,
                capture_output=True,
            )

        projeto = self.casa / "projeto"
        (projeto / "fontes").mkdir(parents=True)
        (projeto / "fontes" / "bahia.md").write_text("# Bahia\n", "utf-8")
        git(projeto, "init", "-q", "-b", "main")
        git(projeto, "add", ".")
        git(projeto, "commit", "-qm", "começo")
        copia = self.casa / "copia"
        git(self.casa, "clone", "-q", str(projeto), str(copia))
        em_dia = self.roda("--raiz", copia, "--projeto", projeto)[1]
        self.assertNotIn("atrás", em_dia)
        self.assertNotIn("já está em", em_dia)

        (projeto / "fontes" / "bahia.md").write_text(
            "# Bahia\n\nhttps://exemplo.com/filarmonica\n", "utf-8"
        )
        git(projeto, "commit", "-qam", "outra pessoa mandou antes")
        velha = self.roda("--raiz", copia, "--projeto", projeto)[1]
        self.assertIn("1 mudança atrás", velha)
        self.assertIn(
            "já está em fontes/bahia.md (endereço exemplo.com/filarmonica)",
            velha,
        )
        self.assertEqual(
            (copia / "fontes" / "bahia.md").read_text("utf-8"), "# Bahia\n"
        )

        self.assertIn(
            "Comparei só com esta cópia",
            self.roda("--raiz", copia, "--projeto", self.casa / "sumiu")[1],
        )
        self.assertIn("não tem git", self.roda()[1])

    def test_pega_nome_da_familia(self) -> None:
        for frase in (
            "achei Bento Jatobá ali",
            "o cap. Bento Jathobá",
            "BENTO DE SOUZA assinou",
            "família Souza Jatobá",
            "Rita  Curio",
            "o padre B.to Jatubá",
            "Rita\nCurió apareceu",
        ):
            self.fichas.write_text(
                FICHAS.replace("sócios, 1890", frase + ", 1890"), "utf-8"
            )
            codigo, s = self.roda()
            self.assertEqual(codigo, 1, frase)
            self.assertIn("OLHE ANTES: pode ser da sua família", s, frase)

    def test_texto_pega_quebra_de_linha_e_grafia(self) -> None:
        self.guia.write_text(
            "# Bahia\n\nVimos Rita\nCurio e B.to Jatubá\n", "utf-8"
        )
        codigo, s = self.roda("texto", self.guia)
        self.assertEqual(codigo, 1)
        self.assertIn("bahia.md:3: pode ser da sua família: Rita Curió", s)
        self.assertIn(
            (
                "bahia.md:4: pode ser da sua família: Capitão "
                "Bento de Souza Jatobá"
            ),
            s,
        )

    def test_texto_pega_nome_partido_por_hifen(self) -> None:
        self.guia.write_text(
            (
                "# Bahia\n\nNa lista estava Bento Jato-\nbá e "
                "Rita Curió no livro 2.\n"
            ),
            "utf-8",
        )
        codigo, s = self.roda("texto", self.guia)
        self.assertEqual(codigo, 1)
        self.assertIn(
            (
                "bahia.md:3: pode ser da sua família: Capitão "
                "Bento de Souza Jatobá"
            ),
            s,
        )
        self.assertIn("bahia.md:4: pode ser da sua família: Rita Curió", s)

    def test_hifen_nao_descarta_resto_da_linha_seguinte(self) -> None:
        self.guia.write_text(
            "Vinha de lon-\nge, a senhora Rita Curió morava ali.\n", "utf-8"
        )
        codigo, s = self.roda("texto", self.guia)
        self.assertEqual(codigo, 1)
        self.assertIn("bahia.md:2: pode ser da sua família: Rita Curió", s)

    def test_hifen_como_traco_e_sobrenome_composto_partido(self) -> None:
        nomes.gravar(
            [
                nomes.linha("Ana Imbuia"),
                nomes.linha("Firmina Bem-te-vi"),
            ],
            self.lista,
        )
        for texto, linha_esp, quem in (
            ("Livro de 1850-\nAna Imbuia, batizada\n", 2, "Ana Imbuia"),
            ("Madrinha-\nAna Imbuia\n", 2, "Ana Imbuia"),
            (
                "Aparece Firmina Bem-\nte-vi no livro.\n",
                1,
                "Firmina Bem-te-vi",
            ),
        ):
            self.guia.write_text(texto, "utf-8")
            codigo, s = self.roda("texto", self.guia)
            self.assertEqual(codigo, 1, texto)
            self.assertIn(
                f"bahia.md:{linha_esp}: pode ser da sua família: {quem}",
                s,
                texto,
            )

    def test_nome_solto_nao_alarma(self) -> None:
        self.fichas.write_text(
            FICHAS.replace(
                "sócios, 1890",
                "rua São Bento, Santa Rita, árvore jatobá, 1890",
            ),
            "utf-8",
        )
        self.assertEqual(self.roda()[0], 0)

    def test_texto_olha_outros_arquivos(self) -> None:
        self.guia.write_text("# Bahia\n\nLivro com Rita Curió\n", "utf-8")
        codigo, s = self.roda("texto", self.guia)
        self.assertEqual(codigo, 1)
        self.assertIn("bahia.md:3: pode ser da sua família: Rita Curió", s)
        self.guia.write_text("# Bahia\n", "utf-8")
        self.assertEqual(self.roda("texto", self.guia)[0], 0)

    def test_mandada_muda_so_a_ficha_certa(self) -> None:
        self.assertEqual(
            self.roda(
                "mandada",
                "livros da filarmonica",
                "--link",
                "https://exemplo.com/2",
            )[0],
            0,
        )
        self.assertEqual(
            self.roda(
                "mandada",
                "Ler a margem primeiro",
                "--link",
                "https://exemplo.com/3",
            )[0],
            0,
        )
        t = self.fichas.read_text("utf-8")
        self.assertIn(
            "- Situação: mandada, https://exemplo.com/2\n\n## Ler", t
        )
        self.assertIn(
            "- Situação: mandada, https://exemplo.com/3\n\n## Coisa antiga", t
        )
        self.assertIn("mandada, https://exemplo.com/1", t)
        self.assertIn(
            (
                "## exemplo: Livro de sócios\n- Tipo: "
                "arquivo\n- Endereço: não conta\n"
            ),
            t,
        )
        self.assertIn("Nada novo", self.roda()[1])
        self.assertEqual(
            self.roda("mandada", "não existe", "--link", "x")[0], 1
        )

    def test_sem_lista_e_sem_fichas_avisa(self) -> None:
        self.lista.unlink()
        self.assertIn("sem minha-familia/nomes.csv", self.roda()[1])
        self.fichas.unlink()
        self.assertIn("Ainda não há", self.roda()[1])

    def test_modelo_nao_conta_como_novidade(self) -> None:
        modelo = (RAIZ / "modelos" / "PARA-O-REPOSITORIO.md").read_text(
            "utf-8"
        )
        self.assertEqual(novidades.fichas(modelo), [])
        for _, campos, _ in novidades.fichas(
            modelo.replace("## exemplo: ", "## ")
        ):
            self.assertEqual(novidades.faltam(campos), [])


if __name__ == "__main__":
    unittest.main()
