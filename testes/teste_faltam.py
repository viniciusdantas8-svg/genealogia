"""faltam.py: que papel falta de cada pessoa. As famílias são inventadas."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from collections.abc import Mapping, Sequence
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))
import arquivos
import buscas
import faltam
import nomes

RAIZ = Path(__file__).resolve().parent.parent

EXEMPLO = RAIZ / "exemplo" / "arvore" / "dados"
LUGARES = [
    {"slug": "ipe", "nome": "Vila do Ipê", "regiao": "Bahia"},
    {"slug": "porto", "nome": "Porto", "regiao": "Portugal"},
]


Ficha = dict[str, object]


def ficha(
    pos: int,
    nome: str,
    nasc: int | str | None = None,
    morte: int | str | None = None,
    nivel: str = "provado",
    lugar: str = "ipe",
    **mais: object,
) -> Ficha:
    return {
        "pos": pos,
        "nome": nome,
        "nivel": nivel,
        **(
            {"nasc": {"ano": nasc, "lugar": lugar}} if nasc is not None else {}
        ),
        **(
            {"morte": {"ano": morte, "lugar": lugar}}
            if morte is not None
            else {}
        ),
        **mais,
    }


def busca(**campos: str) -> faltam.Linha:
    return {
        **dict.fromkeys(buscas.COLUNAS, ""),
        "dia": "2026-12-01",
        "onde": "FamilySearch, filme 004700000",
        "como": "imagem",
        "li": "tudo",
        **campos,
    }


def papel(**campos: str) -> faltam.Linha:
    return {**dict.fromkeys(arquivos.COLUNAS, ""), **campos}


def roda(*args: str) -> str:
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        faltam.main(list(args))
    return saida.getvalue()


class Faltam(unittest.TestCase):
    # typing.override só existe na biblioteca padrão a partir do Python 3.12.
    def setUp(self) -> None:  # ty: ignore[missing-override-decorator]
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dados = Path(self.tmp.name)

    def le(
        self,
        pessoas: Sequence[Mapping[str, object]],
        documentos: Sequence[Mapping[str, object]] = (),
        indice: Sequence[faltam.Linha] = (),
        diario: Sequence[faltam.Linha] = (),
        **familia: object,
    ) -> faltam.Relatorio:
        for nome, conteudo in (
            ("pessoas", {"pessoas": pessoas}),
            ("documentos", {"documentos": list(documentos)}),
            ("lugares", {"lugares": LUGARES}),
            ("familia", familia),
        ):
            (self.dados / f"{nome}.json").write_text(
                json.dumps(conteudo, ensure_ascii=False), "utf-8"
            )
        return faltam.da_arvore(self.dados, indice, diario, hoje=2026)

    def procura_item(
        self, r: faltam.Relatorio, pos: int, fato: str
    ) -> faltam.Item | None:
        return next(
            (i for i in r["papeis"] if (i["pos"], i["fato"]) == (pos, fato)),
            None,
        )

    def item(self, r: faltam.Relatorio, pos: int, fato: str) -> faltam.Item:
        item = self.procura_item(r, pos, fato)
        if item is None:
            self.fail(f"Faltou {fato} na posição {pos}")
        return item

    def bento(self) -> list[Ficha]:
        return [
            ficha(1, "Clara Jatobá", vivo=True),
            ficha(2, "Bento Jatobá", 1901, 1970),
        ]

    def test_exemplo(self) -> None:
        r = faltam.da_arvore(EXEMPLO, hoje=2026)
        self.assertEqual((len(r["pessoas"]), r["vivos"]), (20, 3))
        self.assertEqual(
            r["papeis"][0]["titulo"], "Registro de nascimento de Nestor Sabiá"
        )
        self.assertEqual(
            r["papeis"][0]["situacao"], "indice"
        )  # só há o resumo do batismo
        gaspar = self.item(r, 18, "casamento")
        self.assertNotEqual(
            gaspar["de"],
            1926,
            "1926 é o casamento da filha, em que ele foi testemunha",
        )

    def test_gente_viva_nao_aparece_nem_a_que_pode_estar_viva(self) -> None:
        r = self.le(
            [
                ficha(1, "Clara Jatobá", vivo=True),
                ficha(2, "Tomé Jatobá", 1950),
                ficha(3, "Rita Curió", 1930, 1990),
                ficha(4, "Bento Jatobá", 1901, 1970),
            ]
        )
        texto = json.dumps(r, ensure_ascii=False)
        self.assertEqual(r["vivos"], 2)
        for nome in ("Clara", "Tomé", "1950"):
            self.assertNotIn(nome, texto)
        self.assertIsNone(
            self.procura_item(r, 3, "casamento"),
            "o marido dela pode estar vivo",
        )
        self.assertIsNone(
            self.procura_item(
                self.le(
                    [
                        *self.bento(),
                        ficha(4, "Tomé Jatobá", 1920, 1990),
                        ficha(5, "Ana Ipê", 1925, vivo=True),
                    ]
                ),
                4,
                "casamento",
            ),
            "a mulher dele está viva",
        )
        self.assertNotIn(
            "filho",
            self.item(r, 4, "casamento")["como"],
            "a data do filho vivo não pode sair na conta",
        )
        irmaos = [
            {"nome": "Davi Jatobá", "anos": "nasceu em 1921"},
            {"nome": "Elza Jatobá", "anos": "1923 a 1999"},
        ]
        r = self.le(
            [
                ficha(1, "Clara Jatobá", vivo=True),
                ficha(2, "Bento Jatobá", 1925, 1970, irmaos=irmaos),
                ficha(4, "Tomé Jatobá", 1890, 1960),
            ]
        )
        self.assertEqual(
            self.item(r, 4, "casamento")["ate"], 1924
        )  # conta com Elza, que morreu. Davi pode estar vivo e não entra

    def test_papel_que_segura_mais_gente_vem_primeiro(self) -> None:
        r = self.le(
            [
                *self.bento(),
                ficha(3, "Rita Curió", 1903, 1980),
                ficha(4, "Tomé Jatobá", 1870, 1930, nivel="provavel"),
                ficha(5, "Ana Ipê", 1875, 1940),
                ficha(8, "Caetano Jatobá", 1840, 1900),
                ficha(16, "Ciro Jatobá", 1800, 1870),
                ficha(6, "João Curió", 1870, 1920, nivel="provavel"),
                ficha(7, "Rosa Sabiá", 1875, 1930),
            ]
        )
        primeiro = r["papeis"][0]
        self.assertEqual(
            (primeiro["pos"], primeiro["fato"]), (2, "nascimento")
        )
        self.assertEqual(
            (primeiro["peso"], self.item(r, 3, "nascimento")["peso"]),
            (7, 6),
            # Tomé segura dois acima, e João ninguém; mas do lado dela faltam
            # mais nomes
        )
        self.assertIn(
            "Tomé Jatobá (provável, com 2 acima)", " ".join(primeiro["porque"])
        )
        self.assertEqual(
            self.item(r, 8, "nascimento")["antes"], "Tomé Jatobá"
        )  # antes de subir por Caetano, confirme Tomé

    def test_batismo_em_casa_ainda_deixa_o_registro_civil_que_diz_os_avos(
        self,
    ) -> None:
        batismo = {
            "slug": "b",
            "titulo": "Batismo de Bento",
            "tipo": "batismo",
            "ano": 1901,
            "lido": "foto",
            "papeis": [
                {"pos": 2, "papel": "o batizado"},
                {"pos": 4, "papel": "pai"},
            ],
        }
        r = self.le(
            [*self.bento(), ficha(4, "Tomé Jatobá", 1870, 1930)], [batismo]
        )
        i = self.item(r, 2, "nascimento")
        self.assertTrue(i["extra"])
        self.assertIn("os avós", i["frase"])
        self.assertEqual(r["pessoas"][0]["papeis"]["nascimento"], "tem")
        self.assertEqual(
            self.item(r, 4, "nascimento")["situacao"],
            "nunca",
            "o batismo do filho não é o papel do pai",
        )

    def test_so_resumo_nao_conta_como_lido(self) -> None:
        obito = {
            "slug": "o",
            "titulo": "Óbito de Bento",
            "tipo": "óbito",
            "ano": 1970,
            "lido": "resumo",
            "papeis": [{"pos": 2, "papel": "o falecido"}],
        }
        self.assertEqual(
            self.item(self.le(self.bento(), [obito]), 2, "óbito")["situacao"],
            "indice",
        )
        self.assertIsNone(
            self.procura_item(
                self.le(self.bento(), [{**obito, "lido": "foto"}]), 2, "óbito"
            )
        )

    def test_o_diario_muda_a_situacao(self) -> None:
        casos = {
            "zero": busca(
                procurei="batismo de Bento Jatobá",
                anos="1900-1902",
                resultado="não achei",
            ),
            "metade": busca(
                procurei="Bento Jathobá",
                anos="1901",
                li="imagens 1 a 30",
                falta="31 a 50",
                resultado="não achei",
            ),
            "achado": busca(
                procurei="nascimento de Bento Jatobá",
                resultado="achei, imagem 33",
            ),
            "nunca": busca(
                procurei="batismo de Rita Jatobá",
                anos="1901",
                resultado="não achei",
            ),
        }
        for esperado, b in casos.items():
            self.assertEqual(
                self.item(self.le(self.bento(), diario=[b]), 2, "nascimento")[
                    "situacao"
                ],
                esperado,
                b["procurei"],
            )
        self.assertEqual(
            self.item(
                self.le(
                    self.bento(),
                    diario=[
                        busca(
                            procurei="Bento Jatobá",
                            anos="1840-1850",
                            resultado="não achei",
                        )
                    ],
                ),
                2,
                "nascimento",
            )["situacao"],
            "nunca",
            "outros anos",
        )
        self.assertEqual(
            self.item(
                self.le(
                    self.bento(),
                    diario=[
                        busca(
                            procurei="óbito de Bento Jatobá",
                            resultado="erro, fora do ar",
                        )
                    ],
                ),
                2,
                "óbito",
            )["situacao"],
            "metade",
        )

    def test_busca_com_curinga_e_anotacao_refeita(self) -> None:
        velha, nova = (
            busca(
                procurei="batismo de Bento Jatob*",
                anos="1901",
                falta="31 a 50",
                resultado="não achei",
            ),
            busca(
                dia="2026-12-05",
                procurei="batismo de Bento Jatob*",
                anos="1901",
                resultado="não achei",
            ),
        )
        self.assertEqual(
            self.item(self.le(self.bento(), diario=[velha]), 2, "nascimento")[
                "situacao"
            ],
            "metade",
        )
        self.assertEqual(
            self.item(
                self.le(self.bento(), diario=[velha, nova]), 2, "nascimento"
            )["situacao"],
            "zero",
        )  # a linha nova fecha a velha

    def test_ja_procurado_sem_achar_vai_para_o_fim(self) -> None:
        r = self.le(
            [*self.bento(), ficha(3, "Rita Curió", 1903, 1980)],
            diario=[
                busca(
                    procurei="batismo de Bento Jatobá",
                    anos="1901",
                    resultado="não achei",
                )
            ],
        )
        self.assertEqual(
            (r["papeis"][-1]["pos"], r["papeis"][-1]["situacao"]), (2, "zero")
        )

    def test_indice_de_papeis_so_vale_para_o_dono(self) -> None:
        linha = papel(
            arquivo="1901_batismo_bento-jatoba.jpg",
            ano="1901",
            tipo="batismo",
            pessoas="Bento Jathobá|Tomé Jatobá",
            lido="imagem",
        )
        r = self.le(
            [*self.bento(), ficha(4, "Tomé Jatobá", 1870, 1930)],
            indice=[linha],
        )
        self.assertEqual(
            [p["papeis"]["nascimento"] for p in r["pessoas"]], ["tem", "nunca"]
        )
        viuva = papel(
            arquivo="1970_obito_rita-curio.jpg",
            ano="1970",
            tipo="obito",
            pessoas="Rita Curió|Bento Jatobá",
            lido="imagem",
        )
        self.assertEqual(
            self.le(self.bento(), indice=[viuva])["pessoas"][0]["papeis"][
                "óbito"
            ],
            "nunca",
            "ele só é citado no óbito dela",
        )
        homonimo = papel(
            arquivo="1850_batismo_bento-jatoba.jpg",
            ano="1850",
            tipo="batismo",
            pessoas="Bento Jatobá",
            lido="imagem",
        )
        self.assertEqual(
            self.le(self.bento(), indice=[homonimo])["pessoas"][0]["papeis"][
                "nascimento"
            ],
            "nunca",
        )  # 51 anos antes: é outro Bento
        certidao = papel(
            arquivo="1970_certidao_bento-jatoba.jpg",
            ano="1970",
            tipo="certidao",
            pessoas="Bento Jatobá",
            lido="imagem",
        )
        self.assertEqual(
            self.le(self.bento(), indice=[certidao])["pessoas"][0]["papeis"],
            {"nascimento": "nunca", "casamento": "nunca", "óbito": "tem"},
        )  # ele morreu em 1970

    def test_igreja_cartorio_e_outro_pais(self) -> None:
        def onde(nasc: int, morte: int, lugar: str = "ipe") -> faltam.Item:
            return self.item(
                self.le(
                    [
                        ficha(1, "Clara Jatobá", vivo=True),
                        ficha(2, "Bento Jatobá", nasc, morte, lugar=lugar),
                    ]
                ),
                2,
                "nascimento",
            )

        antigo, novo, fora = (
            onde(nasc=1860, morte=1930),
            onde(nasc=1901, morte=1970),
            onde(nasc=1890, morte=1970, lugar="porto"),
        )
        self.assertTrue(
            antigo["onde"].startswith(
                "igreja (batismo). Guia: fontes/bahia.md"
            )
        )
        self.assertTrue(
            novo["onde"].startswith("cartório (nascimento) e igreja")
        )
        self.assertIn("Portugal", fora["onde"])
        self.assertEqual(
            [x["titulo"].split(" de ")[0] for x in (antigo, novo, fora)],
            ["Batismo", "Registro", "Nascimento ou batismo"],
        )
        self.assertEqual(
            (novo["peso"], antigo["peso"], fora["peso"]), (6, 2, 2)
        )  # só o registro civil do Brasil promete os quatro avós
        self.assertEqual(
            [
                faltam.no_brasil({"regiao": r})
                for r in ("SP", "Bahia, Brasil", "Brasil", "", "Portugal")
            ],
            ["sao-paulo", "bahia", "", "", None],
        )

    def test_posicao_fora_e_pessoa_em_dois_lugares(self) -> None:
        r = self.le(
            [
                *self.bento(),
                ficha(5, "Ana Ipê", 1875, 1940),
                ficha(3, "Rita Curió", 1903, 1980),
                {"pos": 7, "nome": "Ana Ipê", "mesmo_que": 5},
            ],
            fora=[4],
        )
        self.assertEqual([p["nome"] for p in r["pessoas"]].count("Ana Ipê"), 1)
        self.assertIsNone(
            self.procura_item(r, 5, "casamento"),
            "o par está marcado para não pesquisar",
        )
        self.assertNotIn(4, [p["pos"] for p in r["pessoas"]])
        self.assertEqual(
            self.item(r, 2, "nascimento")["porque"],
            ["pode dizer 2 nomes que faltam"],
        )  # os pais de Ana; os do pai, marcado, não contam

    def test_avos_de_quem_aparece_em_dois_lugares_sao_os_mesmos(self) -> None:
        """Conta os pais de Ana nas posições 10 e 11 uma única vez."""
        r = self.le(
            [
                *self.bento(),
                ficha(3, "Rita Curió", 1903, 1980),
                ficha(5, "Ana Ipê", 1875, 1940),
                ficha(6, "João Curió", 1870, 1920),
                {"pos": 7, "nome": "Ana Ipê", "mesmo_que": 5},
                ficha(10, "Ciro Ipê", 1840, 1900),
                ficha(11, "Rosa Sabiá", 1845, 1910),
                ficha(12, "Davi Curió", 1840, 1900),
                ficha(13, "Elza Angico", 1845, 1910),
            ]
        )
        self.assertEqual(
            (
                self.item(r, 3, "nascimento")["peso"],
                self.item(r, 3, "nascimento")["porque"],
            ),
            (0, []),
        )  # pais e avós dela já têm nome e prova

    def test_lista_de_nomes_casamento_so_com_os_dois_mortos(self) -> None:
        bento, rita = (
            nomes.linha(
                "Bento Jatobá",
                nasceu="1870",
                morreu="1930",
                conjuge="Rita Curió",
            ),
            nomes.linha("Rita Curió", nasceu="1880", conjuge="Bento Jatobá"),
        )

        def titulos(*linhas: faltam.Linha) -> list[str]:
            return [
                i["titulo"]
                for i in faltam.da_lista(linhas, hoje=2026)["papeis"]
                if i["fato"] == "casamento"
            ]

        self.assertEqual(
            titulos(bento, rita), ["Casamento de Bento Jatobá com Rita Curió"]
        )  # um papel só para os dois
        self.assertEqual(
            titulos(bento, {**rita, "nasceu": "1960"}),
            [],
            "ela pode estar viva",
        )

    def test_sem_arvore_usa_a_lista_de_nomes(self) -> None:
        linhas = [
            nomes.linha(
                "Bento Jatobá",
                nasceu="1870",
                morreu="1930",
                lugares="Vila do Ipê, BA",
                pais="Tomé Jatobá e Ana Ipê",
            ),
            nomes.linha("Rita Curió", nasceu="1880"),
            nomes.linha("Tomé Vivo", nasceu="1960"),
            nomes.linha("Sem Data"),
            nomes.linha(
                "Padre Ciro", nasceu="1850", morreu="1900", tipo="ligado"
            ),
        ]
        r = faltam.da_lista(linhas, hoje=2026)
        self.assertEqual(
            ([p["nome"] for p in r["pessoas"]], r["vivos"], r["sem_data"]),
            (["Bento Jatobá", "Rita Curió"], 1, 1),
        )
        self.assertIn(
            "Rita Curió", r["papeis"][0]["titulo"]
        )  # dela não se sabe os pais
        self.assertIn(
            "fontes/bahia.md",
            next(i for i in r["papeis"] if "Bento" in i["titulo"])["onde"],
        )

    def test_comando(self) -> None:
        self.assertIn("Comece por estes", roda("--dados", str(EXEMPLO)))
        self.assertIn(
            (
                "Joaquim Jequitibá (1899 a 1968): nascimento em "
                "casa; casamento em casa; óbito falta"
            ),
            roda("--dados", str(EXEMPLO), "--todos"),
        )
        self.assertIn(
            "1 pessoa que já morreu",
            roda("--dados", str(EXEMPLO), "--pessoa", "Joaquim Jequitibá"),
        )
        self.assertEqual(
            json.loads(roda("--dados", str(EXEMPLO), "--json"))["titulo"],
            "Família Jequitibá",
        )
        for args in (
            ["--dados", str(self.dados / "nada")],
            ["--dados", str(EXEMPLO), "--pessoa", "Clara Sabiá"],
        ):  # Clara está viva
            with self.assertRaises(SystemExit) as c:
                roda(*args)
            self.assertIsInstance(c.exception.code, str)

    def test_a_pasta_da_familia_inteira(self) -> None:
        casa = self.dados / "minha-familia"
        casa.mkdir()
        nomes.gravar(
            [nomes.linha("Bento Jatobá", nasceu="1870", morreu="1930")],
            casa / "nomes.csv",
        )
        with (
            mock.patch.object(faltam, "CASA", casa),
            mock.patch.object(buscas, "DIARIO", casa / "buscas.csv"),
            mock.patch.object(nomes, "LISTA", casa / "nomes.csv"),
            mock.patch.object(
                nomes.ler, "__defaults__", (casa / "nomes.csv",)
            ),
        ):
            s = roda("--dados", str(casa / "arvore" / "dados"))
        self.assertIn("Óbito de Bento Jatobá", s)
        self.assertEqual(
            [x.name for x in casa.iterdir()],
            ["nomes.csv"],
            "o script não escreve nada",
        )


if __name__ == "__main__":
    unittest.main()
