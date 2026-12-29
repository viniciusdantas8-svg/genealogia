"""Testa a gravação e a consulta do diário de buscas."""

import contextlib
import csv
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))
import buscas

RAIZ = Path(__file__).resolve().parent.parent


class Diario(unittest.TestCase):
    # typing.override só existe a partir do Python 3.12.
    def setUp(self) -> None:  # ty: ignore[missing-override-decorator]
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        self.diario = Path(self.pasta.name) / "buscas.csv"

    def roda(self, *args: str) -> str:
        saida, velho = io.StringIO(), sys.argv
        sys.argv = ["x", "--diario", str(self.diario), *args]
        try:
            with contextlib.redirect_stdout(saida):
                buscas.main()
        except SystemExit as e:
            saida.write(str(e.code or ""))
        finally:
            sys.argv = velho
        return saida.getvalue()

    def anotar(self, **campos: str) -> str:
        padrao = {
            "onde": "FamilySearch, filme 004700000",
            "lugar": "Vila do Ipê",
            "anos": "1880-1885",
            "procurei": "Bento Jatobá",
            "como": "imagem",
            "li": "imagens 1 a 50",
            "resultado": "não achei",
        }
        padrao.update(campos)
        return self.roda(
            "anotar",
            *[x for c, v in padrao.items() if v for x in ("--" + c, v)],
        )

    def test_ultimas_preserva_ordem_quando_falta_site(self) -> None:
        def registro(onde: str, dia: str) -> dict[str, str]:
            return {
                "onde": onde,
                "dia": dia,
                "anos": "1890",
                "procurei": "Rita Curió",
                "como": "imagem",
            }

        a = registro("FS 123456", "01/01/2020")
        b = registro("FS 567890", "02/01/2020")
        c = registro("Ancestry 123456", "03/01/2020")
        d = registro("123456", "04/01/2020")
        self.assertEqual(buscas.ultimas([a, b, c, d, a]), [d, b, c])

    def test_ver_acha_sem_acento_e_respeita_os_anos(self) -> None:
        self.anotar()
        self.assertIn("Bento Jatobá", self.roda("ver", "vila do ipe"))
        self.assertIn(
            "Bento Jatobá",
            self.roda("ver", "004700000", "--anos", "1884-1890"),
        )
        self.assertIn(
            "Ninguém", self.roda("ver", "vila do ipe", "--anos", "1900-1910")
        )

    def test_aberto_nao_e_lido(self) -> None:
        self.assertIn("Aberto não é lido", self.anotar(li=""))
        self.assertFalse(self.diario.exists())

    def test_ver_ignora_zeros_da_frente_grafia_e_abreviacao(self) -> None:
        self.anotar(
            onde="FamilySearch, filme 4700000",
            lugar="Nossa Senhora do Ipê, Mogi",
            procurei="Manoel Curió, Virg*",
        )
        for pedido in (
            "004700000",
            "4700000",
            "N. S. do Ipê",
            "Moji",
            "Manuel Curió",
            "Virgínia",
        ):
            self.assertIn("4700000", self.roda("ver", pedido), pedido)
        for pedido in ("4700001", "Joaquim", "Maranhão"):
            self.assertIn("Ninguém", self.roda("ver", pedido), pedido)

    def test_faltando_fecha_quando_leu_o_resto(self) -> None:
        self.anotar()
        self.assertIn("Nada pela metade", self.roda("faltando"))
        self.anotar(li="imagens 1 a 30", falta="31 a 50")
        self.assertIn("FICOU PELA METADE: 1", self.roda("faltando"))
        self.anotar(li="imagens 31 a 50", anos="1890-1895")
        self.assertIn(
            "FICOU PELA METADE: 1",
            self.roda("faltando"),
            "outros anos não fecham",
        )
        self.assertIn(
            "Fechou", self.anotar(onde="filme 4700000", li="imagens 31 a 50")
        )
        self.assertIn("Nada pela metade", self.roda("faltando"))

    def test_zero_sem_teste(self) -> None:
        for i, zero in enumerate(
            (
                "não achei",
                "0",
                "00",
                "não encontrado",
                "sem resultado",
                "não apareceu",
                "ninguém",
            )
        ):
            self.assertIn(
                "sem teste",
                self.anotar(
                    onde=f"filme 480000{i}",
                    como="busca",
                    li="",
                    resultado=zero,
                ),
                zero,
            )
        self.assertIn("ZERO SEM TESTE: 7", self.roda("faltando"))
        self.assertIn(
            "sem teste",
            self.anotar(
                onde="filme 4900000", como="indice", li="", resultado="0"
            ),
        )
        self.assertIn(
            "Fechou",
            self.anotar(
                onde="filme 4900000",
                como="índice",
                li="",
                resultado="0",
                teste="Rita Curió",
            ),
        )
        for achou in ("05 resultados", "3 resultados, nenhum é ele"):
            self.assertNotIn(
                "sem teste",
                self.anotar(como="busca", li="", resultado=achou),
                achou,
            )

    def test_site_que_falhou_nao_some(self) -> None:
        self.anotar(li="", resultado="erro do site, não pesquisado")
        self.assertIn("O SITE FALHOU: REFAZER: 1", self.roda("faltando"))
        self.anotar()
        self.assertIn("Nada pela metade", self.roda("faltando"))

    def test_codigo_de_erro_do_site_nao_e_busca_feita(self) -> None:
        for i, recusa in enumerate(
            (
                "429",
                "429, uso passou da licença do site",
                "deu 503",
                "HTTP 403",
            )
        ):
            self.anotar(
                onde=f"filme 481000{i}", como="busca", li="", resultado=recusa
            )
        self.assertIn("O SITE FALHOU: REFAZER: 4", self.roda("faltando"))
        for i, achou in enumerate(
            (
                "429 resultados, nenhum é ele",
                "403 fichas",
                "achei na página 429",
            )
        ):
            self.anotar(
                onde=f"filme 482000{i}", como="busca", li="", resultado=achou
            )
        self.assertIn(
            "O SITE FALHOU: REFAZER: 4",
            self.roda("faltando"),
            "número de fichas ou de página não é erro",
        )

    def test_recado_de_falha_do_site_nao_e_busca_feita(self) -> None:
        recados = (
            "Faça sua busca novamente",
            "sessão vencida",
            "a sessão expirou",
            "tente novamente mais tarde",
            "tempo esgotado",
            "o site bloqueou a busca",
            "acesso bloqueado",
            "o site caiu no meio",
            "pediu captcha",
            "não respondeu",
            "não funcionou",
            "em manutenção",
        )
        for i, recado in enumerate(recados):
            self.anotar(
                onde=f"filme {4830000 + i}",
                como="busca",
                li="",
                resultado=recado,
            )
        self.assertIn(
            f"O SITE FALHOU: REFAZER: {len(recados)}", self.roda("faltando")
        )
        # Imagem trancada não é falha do site: não adianta refazer de casa
        self.anotar(
            onde="filme 4840000",
            como="índice",
            li="",
            resultado="achei a ficha, imagem bloqueada",
        )
        self.assertIn(
            f"O SITE FALHOU: REFAZER: {len(recados)}", self.roda("faltando")
        )

    def test_planilha_que_trocou_o_separador_ou_as_letras(self) -> None:
        self.anotar()
        original = self.diario.read_text("utf-8-sig")
        com_virgula = io.StringIO()
        csv.writer(com_virgula).writerows(
            csv.reader(io.StringIO(original), delimiter=";")
        )
        for texto, formato in (
            (com_virgula.getvalue(), "utf-8"),
            (original, "cp1252"),
        ):
            self.diario.write_bytes(texto.encode(formato))
            self.anotar(procurei="Rita Curió")
            self.assertEqual(
                [x["procurei"] for x in buscas.ler(self.diario)],
                ["Bento Jatobá", "Rita Curió"],
            )
        self.diario.write_text("uma coisa;outra\n1;2\n", "utf-8")
        self.assertIn("Não entendi o cabeçalho", self.roda("ver", "Ipê"))

    def test_anos_sem_quatro_numeros_avisam(self) -> None:
        self.anotar()
        for anos in ("188", "século XIX"):
            self.assertIn(
                "quatro números", self.roda("ver", "Ipê", "--anos", anos)
            )
            self.assertIn("quatro números", self.anotar(anos=anos))

    def test_sinais_de_busca_na_frente_do_nome(self) -> None:
        self.anotar(procurei="-Bento")
        self.anotar(procurei="+Bento")
        self.assertEqual(
            [x["procurei"] for x in buscas.ler(self.diario)],
            ["-Bento", "+Bento"],
        )
        self.assertIn(
            "; +Bento;",
            self.diario.read_text("utf-8-sig"),
            "sem o espaço, a planilha lê como conta",
        )

    def test_busca_antiga_guarda_o_dia_dela(self) -> None:
        self.anotar(dia="2026-12-01")
        self.assertIn("2026-12-01", self.roda("ver", "Ipê"))

    def test_ponto_e_virgula_e_arquivo_sem_fim_de_linha(self) -> None:
        self.anotar(procurei="Bento; Simão")
        self.diario.write_bytes(self.diario.read_bytes().rstrip(b"\n"))
        self.anotar(procurei="Rita")
        self.assertEqual(
            [x["procurei"] for x in buscas.ler(self.diario)],
            ["Bento; Simão", "Rita"],
        )

    def test_ficha_vazia_tem_as_mesmas_colunas(self) -> None:
        cabecalho = (
            (RAIZ / "modelos" / "buscas.csv").read_text("utf-8-sig").strip()
        )
        self.assertEqual(cabecalho.split(";"), buscas.COLUNAS)

    def test_sites_diferentes_com_mesmo_numero_nao_colidem(self) -> None:
        self.anotar(
            onde="FamilySearch, filme 4700000",
            li="imagens 1 a 10",
            falta="11 a 20",
        )
        self.anotar(onde="Digitarq, livro 4700000", li="imagens 1 a 20")
        self.assertIn("FICOU PELA METADE: 1", self.roda("faltando"))

    def test_apelido_e_titulo_fecham_mesmo_filme(self) -> None:
        self.anotar(
            onde="FamilySearch, filme 4700000",
            li="imagens 1 a 10",
            falta="11 a 20",
        )
        self.assertIn(
            "Fechou",
            self.anotar(onde="FS, filme 4700000", li="imagens 11 a 20"),
        )
        self.assertIn("Nada pela metade", self.roda("faltando"))

        self.anotar(
            onde="FamilySearch, filme 4800000",
            li="imagens 1 a 10",
            falta="11 a 20",
        )
        self.assertIn(
            "Fechou",
            self.anotar(
                onde="Batismos de Vila Rica, filme 4800000",
                li="imagens 11 a 20",
            ),
        )
        self.assertIn("Nada pela metade", self.roda("faltando"))

        # "Livro de tombo" é livro paroquial, não o site Digitarq
        self.anotar(
            onde="Livro de tombo, filme 4900000",
            li="imagens 1 a 10",
            falta="11 a 20",
        )
        self.assertIn(
            "Fechou",
            self.anotar(
                onde="FamilySearch, filme 4900000", li="imagens 11 a 20"
            ),
        )
        self.assertIn("Nada pela metade", self.roda("faltando"))

    def test_dia_retroativo_nao_reabre_busca_mais_recente(self) -> None:
        self.anotar(dia="2026-12-20", li="imagens 1 a 50")
        self.anotar(dia="2026-12-10", li="imagens 1 a 20", falta="21 a 50")
        self.assertIn("Nada pela metade", self.roda("faltando"))
        # Mesmo se o Excel regravar em DD/MM/AAAA, novembro não vence dezembro
        self.anotar(dia="27/11/2026", li="imagens 1 a 20", falta="21 a 50")
        self.assertIn("Nada pela metade", self.roda("faltando"))

    def test_placar_conta_o_que_rendeu(self) -> None:
        self.assertIn("Nenhuma busca anotada", self.roda("placar"))
        self.anotar(
            onde="FamilySearch, filme 4700001",
            resultado="achei o casamento, com os pais",
        )
        self.anotar(onde="FamilySearch, filme 4700002")
        self.anotar(
            onde="FamilySearch, filme 4700003",
            como="busca",
            li="",
            resultado="zero",
        )
        self.anotar(
            onde="Hemeroteca", como="busca", li="", resultado="o site deu erro"
        )
        saida = self.roda("placar")
        self.assertIn("4 busca(s)", saida)
        self.assertIn("imagem: achou em 1 de 2\n", saida)
        self.assertIn(
            "busca: achou em 0 de 1; zeros sem teste: 1; o site falhou: 1",
            saida,
        )
        self.assertIn(
            "familysearch: achou em 1 de 3; zeros sem teste: 1", saida
        )
        self.assertIn("hemeroteca: nenhuma terminou; o site falhou: 1", saida)
        self.assertLess(
            saida.index("imagem:"),
            saida.index("busca:"),
            "o que mais rende vem primeiro",
        )

    def test_placar_vale_a_ultima_anotacao(self) -> None:
        self.anotar(li="imagens 1 a 30", falta="31 a 50")
        self.assertIn("imagem: achou em 0 de 1", self.roda("placar"))
        self.anotar(li="imagens 31 a 50", resultado="achei na imagem 44")
        self.assertIn(
            "imagem: achou em 1 de 1",
            self.roda("placar"),
            "a mesma busca não conta duas vezes",
        )


if __name__ == "__main__":
    unittest.main()
