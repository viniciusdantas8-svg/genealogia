"""Testa a importação, a exportação e a privacidade de GEDCOM."""

from __future__ import annotations

import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))
import gedcom
import nomes

RAIZ = Path(__file__).resolve().parent.parent

EXEMPLO = RAIZ / "exemplo" / "arvore" / "dados"
HOJE = 2026

GED_EXEMPLO = """0 HEAD
1 GEDC
2 VERS 5.5.1
1 CHAR UTF-8
0 @I1@ INDI
1 NAME Clara /Sabiá/
1 SEX F
1 BIRT
2 DATE 10 MAY 1995
2 PLAC São Paulo, Brasil
1 FAMC @F1@
0 @I2@ INDI
1 NAME Otávio /Jequitibá/
1 SEX M
1 BIRT
2 DATE 14 MAR 1931
2 PLAC São Paulo, Brasil
1 DEAT
2 DATE 02 AUG 2004
2 PLAC São Paulo, Brasil
1 FAMC @F2@
1 FAMS @F1@
0 @I3@ INDI
1 NAME Dalva /Ipê/
1 SEX F
1 BIRT
2 DATE ABT 1935
1 DEAT
2 DATE 11 DEC 2011
1 FAMC @F3@
1 FAMS @F1@
0 @I4@ INDI
1 NAME Bento /Jatobá/
1 NAME Bento /Jatubá/
1 SEX M
1 BIRT
2 DATE BEF 1900
2 PLAC Campinas, São Paulo
1 DEAT
2 DATE 1965
1 SOUR @S1@
1 NOTE Era carpinteiro.
2 CONT Morou na vila antiga.
1 FAMS @F2@
1 FAMS @F3@
0 @I5@ INDI
1 NAME Hélio /Jequitibá/
1 SEX M
1 BIRT
2 DATE 1937
1 DEAT
2 DATE 2010
1 FAMC @F2@
0 @S1@ SOUR
1 TITL Casamento de Bento Jatobá
1 NOTE Livro 2, folha 15.
0 @F1@ FAM
1 HUSB @I2@
1 WIFE @I3@
1 CHIL @I1@
1 MARR
2 DATE 19 MAY 1956
2 PLAC Curitiba, Paraná
0 @F2@ FAM
1 HUSB @I4@
1 CHIL @I2@
1 CHIL @I5@
0 @F3@ FAM
1 HUSB @I4@
1 CHIL @I3@
0 TRLR
"""


def pessoa_ged(identificador: str) -> gedcom.PessoaGed:
    """Cria uma ficha neutra para isolar os campos de cada teste."""
    return {
        "id": identificador,
        "nome": "",
        "outros_nomes": [],
        "sexo": "",
        "nasc": None,
        "morte": None,
        "notas": [],
        "fontes": [],
        "famc": [],
        "fams": [],
    }


class Gedcom(unittest.TestCase):
    # O Python 3.9 ainda não tem typing.override.
    def setUp(self) -> None:  # ty: ignore[missing-override-decorator]
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pasta = Path(self.tmp.name)

    def test_continuacoes_e_prioridade_dos_eventos(self) -> None:
        texto = """0 @N@ NOTE registro
1 CONT
1 CONC seguinte
0 @I@ INDI
1 BIRT
2 PLAC Vila Ipê
1 CHR
2 DATE 1891
1 BAPM
2 DATE 1892
1 DEAT N
1 BURI Y
1 NOTE @N@
1 NOTE fim
2 CONT outra
2 CONC linha"""
        pessoas, _, _ = gedcom.parse_gedcom(texto)
        pessoa = pessoas["@I@"]
        self.assertEqual(
            pessoa["notas"], ["registro\nseguinte", "fim\noutralinha"]
        )
        if pessoa["nasc"] is None or pessoa["morte"] is None:
            self.fail("Faltam os eventos de nascimento ou sepultamento")
        self.assertEqual(pessoa["nasc"]["ano"], 1891)
        self.assertEqual(pessoa["nasc"]["lugar"], "")
        self.assertEqual(pessoa["morte"]["tag"], "BURI")

    def test_homonimos_na_protecao_de_notas(self) -> None:
        pessoas: gedcom.Pessoas = {
            "1": {
                **pessoa_ged("1"),
                "nome": "Rita Curió",
                "outros_nomes": ["Rita Ipê Jatobá", "Clara Bem-te-vi"],
            },
            "2": {
                **pessoa_ged("2"),
                "nome": "Rita Curió da Mata",
                "outros_nomes": ["Rita Ipê", "Rita Curió"],
            },
        }
        cita = gedcom._cita_vivo(pessoas, {"1"})
        self.assertFalse(cita("Rita Curió da Mata"))
        self.assertFalse(cita("Rita Curió"))
        self.assertFalse(cita("Rita Ipê"))
        self.assertTrue(cita("Rita Ipê Jatobá"))
        self.assertTrue(cita("Rita Curió e Clara"))
        self.assertTrue(cita("rita de curio"))
        self.assertFalse(cita("Rita de outra família"))

    def test_parse_datas(self) -> None:
        self.assertEqual(
            gedcom.parse_data_ged("12 NOV 1899"),
            (1899, "12/11/1899", "12/11/1899"),
        )
        self.assertEqual(
            gedcom.parse_data_ged("ABT 1901"),
            (1901, None, "por volta de 1901"),
        )
        self.assertEqual(
            gedcom.parse_data_ged("BEF 1890"), (1890, None, "antes de 1890")
        )
        self.assertEqual(
            gedcom.parse_data_ged("BET 1880 AND 1885"),
            (1885, None, "entre 1880 e 1885"),
        )
        self.assertEqual(gedcom.para_data_ged("06/02/1926"), "6 FEB 1926")
        self.assertEqual(
            gedcom.para_data_ged(None, 1901, "por volta de 1901"), "ABT 1901"
        )
        # Não fabrica data exata quando o texto cita outro ano (ex.: batismo
        # no ano seguinte)
        self.assertEqual(
            gedcom.para_data_ged(
                None, 1870, "Nasceu em 1870, batizado em 03/02/1871"
            ),
            "1870",
        )
        self.assertEqual(
            gedcom.para_data_ged(None, 1871, "Batizado em 03/02/1871"),
            "3 FEB 1871",
        )
        # Data estruturada exata não vira aproximada por causa de "depois
        # de" no texto do fato
        self.assertEqual(
            gedcom.para_data_ged(
                "12/05/1880", 1880, "Casa com Ana Jatobá depois de enviuvar"
            ),
            "12 MAY 1880",
        )
        self.assertEqual(
            gedcom.para_data_ged(
                None, 1880, "Casa com Ana Jatobá depois de enviuvar"
            ),
            "1880",
        )
        self.assertEqual(
            gedcom.para_data_ged(None, 1880, "Morreu antes de 12/05/1880"),
            "BEF 12 MAY 1880",
        )
        self.assertEqual(
            gedcom.para_data_ged(None, 1901, "por volta de maio de 1901"),
            "ABT MAY 1901",
        )
        self.assertEqual(
            gedcom.para_data_ged(None, 1850, "antes de 12 de março de 1850"),
            "BEF 12 MAR 1850",
        )
        self.assertEqual(
            gedcom.para_data_ged(None, 1850, "c. 1850"), "ABT 1850"
        )
        self.assertEqual(
            gedcom._anos_para_ged("nascido em 12/03/1850"),
            ("12 MAR 1850", "", False),
        )
        self.assertEqual(
            gedcom._anos_para_ged("1850\u20131910"), ("1850", "1910", False)
        )

    def test_data_por_extenso_nao_perde_dia_nem_mes(self) -> None:
        for texto, espera in [
            ("12 de março de 1890", "12 MAR 1890"),
            ("1º de Março de 1890", "1 MAR 1890"),
            ("março de 1890", "MAR 1890"),
            ("nasceu em marco de 1890, na Vila do Ipê", "MAR 1890"),
        ]:
            self.assertEqual(
                gedcom.para_data_ged(None, 1890, texto), espera, texto
            )
        self.assertEqual(
            gedcom.para_data_ged(None, 1890, "citado em março de 1892"), "1890"
        )
        for ged in (
            "MAR 1890",
            "ABT MAR 1890",
            "BEF MAR 1890",
            "AFT MAR 1890",
        ):
            ano, _, texto = gedcom.parse_data_ged(ged)
            self.assertEqual(gedcom.para_data_ged(None, ano, texto), ged)

    def test_data_por_extenso_no_resumo_do_irmao(self) -> None:
        for texto, espera in [
            ("nasceu em março de 1890", ("MAR 1890", "", False)),
            (
                "nasceu em 1º de março de 1890, morreu antes de maio de 1950",
                ("1 MAR 1890", "BEF MAY 1950", False),
            ),
            ("morreu em 12 de maio de 1950", ("", "12 MAY 1950", False)),
        ]:
            self.assertEqual(gedcom._anos_para_ged(texto), espera, texto)

    def test_importar_protege_vivos_e_marca_implexo(self) -> None:
        arq = self.pasta / "fam.ged"
        arq.write_text(GED_EXEMPLO, "utf-8")
        csv_out = self.pasta / "nomes.csv"
        arv_out = self.pasta / "arvore"
        r = gedcom.importar(
            arq,
            para_nomes=csv_out,
            para_arvore=arv_out,
            raiz_id="@I1@",
            hoje=HOJE,
        )
        self.assertEqual(r["vivos"], 1)
        self.assertEqual(r["implexos"], 1)

        # Clara (nascida em 1995, sem óbito) não entra em nomes.csv
        lista = nomes.ler(csv_out)
        nomes_csv = {x["nome"] for x in lista}
        self.assertNotIn("Clara Sabiá", nomes_csv)
        self.assertIn("Bento Jatobá", nomes_csv)
        bento = next(x for x in lista if x["nome"] == "Bento Jatobá")
        self.assertIn("Bento Jatubá", bento["outras_formas"])

        # Na árvore, Clara entra só com vivo=True, e Bento aparece em pos 4
        # e pos 6 (mesmo_que=4)
        dados = json.loads((arv_out / "pessoas.json").read_text("utf-8"))[
            "pessoas"
        ]
        por_pos = {p["pos"]: p for p in dados}
        self.assertTrue(por_pos[1]["vivo"])
        self.assertEqual(set(por_pos[1]), {"pos", "nome", "sexo", "vivo"})
        self.assertEqual(por_pos[4]["nome"], "Bento Jatobá")
        self.assertEqual(por_pos[6]["mesmo_que"], 4)
        self.assertIn(
            "Hélio Jequitibá", [x["nome"] for x in por_pos[2]["irmaos"]]
        )

        # O lugar do casamento vai junto, para o marido e para a mulher, e a
        # data volta inteira na exportação
        self.assertIn(
            "Casa com Dalva Ipê em Curitiba, Paraná.",
            [f["texto"] for f in por_pos[2]["fatos"]],
        )
        self.assertIn(
            "Casa com Otávio Jequitibá em Curitiba, Paraná.",
            [f["texto"] for f in por_pos[3]["fatos"]],
        )
        gedcom.exportar(arv_out, self.pasta / "volta.ged", hoje=HOJE)
        self.assertIn(
            "1 MARR\n2 DATE 19 MAY 1956",
            (self.pasta / "volta.ged").read_text("utf-8"),
        )

        docs = json.loads((arv_out / "documentos.json").read_text("utf-8"))[
            "documentos"
        ]
        self.assertEqual(len(docs), 1)
        self.assertIn("Casamento de Bento Jatobá", docs[0]["titulo"])

    def test_exportar_exemplo_e_sem_vivos(self) -> None:
        normal = self.pasta / "exemplo.ged"
        r1 = gedcom.exportar(EXEMPLO, normal, sem_vivos=False, hoje=HOJE)
        self.assertGreater(r1["pessoas"], 10)
        self.assertGreater(r1["familias"], 5)
        txt1 = normal.read_text("utf-8")
        self.assertTrue(txt1.startswith("0 HEAD\n"))
        self.assertTrue(txt1.rstrip().endswith("0 TRLR"))
        self.assertIn("Otávio /Jequitibá/", txt1)
        self.assertIn("Nível de prova do passo:", txt1)
        # Posição 10 está em familia.json["fora"]
        self.assertNotIn("@I10@", txt1)

        pub = self.pasta / "publica.ged"
        gedcom.exportar(EXEMPLO, pub, sem_vivos=True, hoje=HOJE)
        txt2 = pub.read_text("utf-8")
        for vivo in ("Clara", "Renato", "Lúcia", "Marcos"):
            self.assertNotIn(vivo, txt2)
        self.assertIn("Pessoa /viva/", txt2)
        self.assertIn("Otávio /Jequitibá/", txt2)

    def test_exportar_implexo_sem_duplicar_indi(self) -> None:
        dados = self.pasta / "imp"
        dados.mkdir()
        (dados / "pessoas.json").write_text(
            json.dumps(
                {
                    "pessoas": [
                        {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                        {
                            "pos": 2,
                            "nome": "Pai Sabiá",
                            "anos": "1900 a 1970",
                            "nivel": "certo",
                        },
                        {
                            "pos": 3,
                            "nome": "Mãe Sabiá",
                            "anos": "1902 a 1980",
                            "nivel": "certo",
                        },
                        {
                            "pos": 4,
                            "nome": "Bento Jatobá",
                            "sexo": "M",
                            "anos": "1870 a 1940",
                            "nivel": "provado",
                        },
                        {
                            "pos": 5,
                            "nome": "Rita Curió",
                            "sexo": "F",
                            "anos": "1874 a 1950",
                            "nivel": "provado",
                        },
                        {
                            "pos": 6,
                            "nome": "Bento Jatobá",
                            "mesmo_que": 4,
                            "nivel": "provavel",
                        },
                        {
                            "pos": 7,
                            "nome": "Ana Imbuia",
                            "sexo": "F",
                            "anos": "1878 a 1960",
                            "nivel": "provado",
                        },
                    ]
                },
                ensure_ascii=False,
            ),
            "utf-8",
        )
        saida = self.pasta / "imp.ged"
        gedcom.exportar(dados, saida, hoje=HOJE)
        txt = saida.read_text("utf-8")
        self.assertEqual(txt.count("Bento /Jatobá/"), 1)
        self.assertNotIn("0 @I6@ INDI", txt)
        self.assertEqual(txt.count("1 HUSB @I4@"), 2)

    def test_data_em_duvida_continua_em_duvida_no_resumo(self) -> None:
        def evento(tag: str, ged: str) -> gedcom.EventoGed | None:
            ano, data, texto = gedcom.parse_data_ged(ged)
            return (
                {
                    "tag": tag,
                    "ano": ano,
                    "texto": texto,
                    "data": data,
                    "lugar": "",
                    "val": "",
                }
                if ged
                else None
            )

        for nasc, morte, resumo, volta in (
            ("1859", "1921", "1859 a 1921", ("1859", "1921")),
            ("1859", "", "nasceu em 1859", ("1859", "")),
            ("ABT 1859", "", "cerca de 1859", ("ABT 1859", "")),
            ("ABT 1859", "1921", "cerca de 1859 a 1921", ("ABT 1859", "1921")),
            ("", "BEF 1921", "morreu antes de 1921", ("", "BEF 1921")),
            (
                "1859",
                "BEF 1921",
                "nasceu em 1859, morreu antes de 1921",
                ("1859", "BEF 1921"),
            ),
            (
                "ABT 1859",
                "BEF 1921",
                "cerca de 1859, morreu antes de 1921",
                ("ABT 1859", "BEF 1921"),
            ),
            (
                "ABT 1859",
                "ABT 1921",
                "cerca de 1859, morreu por volta de 1921",
                ("ABT 1859", "ABT 1921"),
            ),
            # antes de 12 de novembro de 1921 ainda pode ser em 1921
            (
                "1859",
                "BEF 12 NOV 1921",
                "nasceu em 1859, morreu antes de 1922",
                ("1859", "BEF 1922"),
            ),
        ):
            pessoa: gedcom.PessoaGed = {
                **pessoa_ged("1"),
                "sexo": "M",
                "nasc": evento("BIRT", nasc),
                "morte": evento("DEAT", morte),
            }
            self.assertEqual(gedcom._anos_resumo(pessoa), resumo)
            self.assertEqual(
                gedcom._anos_para_ged(resumo), (*volta, False), resumo
            )
        batizada: gedcom.PessoaGed = {
            **pessoa_ged("2"),
            "sexo": "F",
            "nasc": evento("CHR", "ABT 1859"),
            "morte": evento("DEAT", "BEF 1921"),
        }
        self.assertEqual(
            gedcom._anos_resumo(batizada),
            "batizada por volta de 1859, morreu antes de 1921",
        )

    def test_decodificar_ansel(self) -> None:
        bruto = (
            b"0 HEAD\n1 CHAR ANSEL\n0 @I1@ INDI\n"
            b"1 NAME Jo\xe4ao /Curi\xe2o/\n0 TRLR\n"
        )
        txt = gedcom.decodificar_gedcom(bruto)
        self.assertIn("Jo\u00e3o", txt)
        self.assertIn("Curi\u00f3", txt)

    def test_importar_nao_sobrescreve_sem_flag_e_faz_backup_com_substituir(
        self,
    ) -> None:
        arq_com_fonte = self.pasta / "com.ged"
        arq_com_fonte.write_text(GED_EXEMPLO, "utf-8")
        arv = self.pasta / "arvore"
        gedcom.importar(
            arq_com_fonte, para_arvore=arv, raiz_id="@I1@", hoje=HOJE
        )
        self.assertTrue((arv / "documentos.json").exists())

        ged_sem_fonte = (
            "0 HEAD\n0 @I1@ INDI\n1 NAME Bento /Jatobá/\n1 "
            "BIRT\n2 DATE 1850\n1 DEAT\n2 DATE 1920\n0 TRLR\n"
        )
        arq_novo = self.pasta / "novo.ged"
        arq_novo.write_text(ged_sem_fonte, "utf-8")
        # Sem --substituir, recusa sobrescrever pessoas.json
        with self.assertRaises(ValueError):
            gedcom.importar(
                arq_novo, para_arvore=arv, raiz_id="@I1@", hoje=HOJE
            )
        self.assertEqual(
            json.loads((arv / "pessoas.json").read_text("utf-8"))["pessoas"][
                0
            ]["nome"],
            "Clara Sabiá",
        )

        # Com --substituir, cria backup datado (inclusive familia.json e
        # historias.json), limpa arquivos antigos
        # e nunca sobrescreve backup anterior no mesmo segundo.
        (arv / "familia.json").write_text(
            json.dumps({"titulo": "Família Antiga", "fora": [3]}), "utf-8"
        )
        (arv / "historias.json").write_text(
            json.dumps({"historias": [{"slug": "h1", "titulo": "Velha"}]}),
            "utf-8",
        )
        r = gedcom.importar(
            arq_novo,
            para_arvore=arv,
            raiz_id="@I1@",
            substituir=True,
            hoje=HOJE,
        )
        backup = r["backup"]
        if backup is None or not backup:
            self.fail("A substituição não gerou backup")
        self.assertTrue((Path(backup) / "pessoas.json").exists())
        self.assertTrue((Path(backup) / "documentos.json").exists())
        self.assertTrue((Path(backup) / "familia.json").exists())
        self.assertTrue((Path(backup) / "historias.json").exists())
        self.assertFalse((arv / "familia.json").exists())
        self.assertFalse((arv / "historias.json").exists())
        self.assertEqual(
            json.loads((arv / "pessoas.json").read_text("utf-8"))["pessoas"][
                0
            ]["nome"],
            "Bento Jatobá",
        )
        self.assertEqual(
            json.loads((arv / "documentos.json").read_text("utf-8"))[
                "documentos"
            ],
            [],
        )
        r2 = gedcom.importar(
            arq_novo,
            para_arvore=arv,
            raiz_id="@I1@",
            substituir=True,
            hoje=HOJE,
        )
        self.assertNotEqual(r["backup"], r2["backup"])
        self.assertTrue(Path(backup).exists())
        segundo = r2["backup"]
        if segundo is None or not segundo:
            self.fail("A segunda substituição não gerou backup")
        self.assertTrue(Path(segundo).exists())

    def test_importar_trata_bet_deat_n_e_casamento_recente_como_vivos(
        self,
    ) -> None:
        ged = """0 HEAD
0 @I1@ INDI
1 NAME Beto /Jatobá/
1 BIRT
2 DATE BET 1900 AND 1950
0 @I2@ INDI
1 NAME Nadir /Curió/
1 BIRT
2 DATE 1950
1 DEAT N
0 @I3@ INDI
1 NAME Vazio /Ipê/
1 BIRT
2 DATE 1950
1 DEAT
0 @I4@ INDI
1 NAME Finado /Aroeira/
1 BIRT
2 DATE 1950
1 DEAT Y
0 @I5@ INDI
1 NAME CasadoNoventa /Sabiá/
1 FAMS @F1@
0 @I6@ INDI
1 NAME CasadoCem /Sabiá/
1 FAMS @F2@
0 @F1@ FAM
1 HUSB @I5@
1 MARR
2 DATE 1934
0 @F2@ FAM
1 HUSB @I6@
1 MARR
2 DATE 1924
0 TRLR
"""
        arq = self.pasta / "vivos.ged"
        arq.write_text(ged, "utf-8")
        csv_out = self.pasta / "nomes.csv"
        gedcom.importar(arq, para_nomes=csv_out, hoje=HOJE)
        presentes = {x["nome"] for x in nomes.ler(csv_out)}
        self.assertNotIn("Beto Jatobá", presentes)
        self.assertNotIn("Nadir Curió", presentes)
        self.assertNotIn("Vazio Ipê", presentes)
        self.assertNotIn("CasadoNoventa Sabiá", presentes)
        self.assertIn("Finado Aroeira", presentes)
        self.assertIn("CasadoCem Sabiá", presentes)

    def test_importar_olha_netos_de_quem_nao_tem_data(self) -> None:
        ged = """0 HEAD
0 @I1@ INDI
1 NAME AvoAntiga /Curió/
1 FAMS @F1@
0 @I2@ INDI
1 NAME Simão /Jatobá/
1 FAMC @F1@
1 FAMS @F2@
0 @I3@ INDI
1 NAME Bento /Jatobá/
1 BIRT
2 DATE 1899
1 FAMC @F2@
0 @I4@ INDI
1 NAME AvoRecente /Ipê/
1 FAMS @F3@
0 @I5@ INDI
1 NAME Otávio /Ipê/
1 FAMC @F3@
1 FAMS @F4@
0 @I6@ INDI
1 NAME Marina /Ipê/
1 BIRT
2 DATE 1940
1 FAMC @F4@
0 @I7@ INDI
1 NAME Laço /Imbuia/
1 FAMC @F5@
1 FAMS @F5@
0 @F1@ FAM
1 WIFE @I1@
1 CHIL @I2@
0 @F2@ FAM
1 HUSB @I2@
1 CHIL @I3@
0 @F3@ FAM
1 WIFE @I4@
1 CHIL @I5@
0 @F4@ FAM
1 HUSB @I5@
1 CHIL @I6@
0 @F5@ FAM
1 HUSB @I7@
1 CHIL @I7@
0 TRLR
"""
        arq = self.pasta / "netos.ged"
        arq.write_text(ged, "utf-8")
        csv_out = self.pasta / "nomes.csv"
        gedcom.importar(arq, para_nomes=csv_out, hoje=HOJE)
        presentes = {x["nome"] for x in nomes.ler(csv_out)}
        self.assertIn("AvoAntiga Curió", presentes)
        # Neto de 1940 não basta: na dúvida, viva. E um laço no arquivo não
        # trava a leitura
        self.assertNotIn("AvoRecente Ipê", presentes)
        self.assertNotIn("Laço Imbuia", presentes)

    def test_importar_conta_obito_antigo_de_filho_sem_nascimento(self) -> None:
        ged = """0 HEAD
0 @I1@ INDI
1 NAME PaiDeMorto /Sabiá/
1 FAMS @F1@
0 @I2@ INDI
1 NAME Inácio /Sabiá/
1 DEAT
2 DATE BEF 1912
1 FAMC @F1@
0 @I3@ INDI
1 NAME PaiSemTeto /Aroeira/
1 FAMS @F2@
0 @I4@ INDI
1 NAME Gaspar /Aroeira/
1 DEAT
2 DATE AFT 1900
1 FAMC @F2@
0 @F1@ FAM
1 HUSB @I1@
1 CHIL @I2@
0 @F2@ FAM
1 HUSB @I3@
1 CHIL @I4@
0 TRLR
"""
        arq = self.pasta / "filho_morto.ged"
        arq.write_text(ged, "utf-8")
        csv_out = self.pasta / "nomes.csv"
        gedcom.importar(arq, para_nomes=csv_out, hoje=HOJE)
        presentes = {x["nome"] for x in nomes.ler(csv_out)}
        self.assertIn("PaiDeMorto Sabiá", presentes)
        # "Depois de 1900" não tem teto: o filho pode ter morrido há pouco
        self.assertNotIn("PaiSemTeto Aroeira", presentes)

    def test_exportar_anos_reserva_casamento_correto_irmaos_e_sufixo(
        self,
    ) -> None:
        self.assertEqual(
            gedcom._nome_ged("Bento Curió Filho"), "Bento /Curió/ Filho"
        )
        self.assertEqual(
            gedcom._nome_ged("João da Silva Júnior"), "João /da Silva/ Júnior"
        )
        dados = self.pasta / "dados"
        dados.mkdir()
        (dados / "pessoas.json").write_text(
            json.dumps(
                {
                    "pessoas": [
                        {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                        {
                            "pos": 2,
                            "nome": "Pai Sabiá",
                            "anos": "1900 a 1980",
                            "nivel": "certo",
                            "irmaos": [
                                {
                                    "nome": "Citado Sabiá",
                                    "sexo": "M",
                                    "anos": "citado em 1905",
                                },
                                {
                                    "nome": "Aprox Sabiá",
                                    "sexo": "M",
                                    "anos": "cerca de 1903",
                                },
                            ],
                        },
                        {
                            "pos": 3,
                            "nome": "Mãe Sabiá",
                            "anos": "1905 a 1985",
                            "nivel": "certo",
                        },
                        {
                            "pos": 4,
                            "nome": "Bento Jatobá",
                            "sexo": "M",
                            "anos": "1870 a 1940",
                            "nivel": "provado",
                            "fatos": [
                                {"ano": 1890, "texto": "Casa com Rita Curió."},
                                {"ano": 1905, "texto": "Casa com Ana Imbuia."},
                            ],
                        },
                        {
                            "pos": 5,
                            "nome": "Rita Curió",
                            "sexo": "F",
                            "anos": "1872 a 1900",
                            "nivel": "provado",
                        },
                        {
                            "pos": 6,
                            "nome": "Bento Jatobá",
                            "mesmo_que": 4,
                            "nivel": "provado",
                        },
                        {
                            "pos": 7,
                            "nome": "Ana Imbuia",
                            "sexo": "F",
                            "anos": "1880 a 1950",
                            "nivel": "provado",
                        },
                    ]
                },
                ensure_ascii=False,
            ),
            "utf-8",
        )
        saida = self.pasta / "out.ged"
        gedcom.exportar(dados, saida, hoje=HOJE)
        txt = saida.read_text("utf-8")
        # M4: Pai Sabiá só tinha anos="1900 a 1980" -> gera BIRT 1900 e DEAT
        # 1980
        bloco_pai = txt.split("0 @I2@ INDI")[1].split("\n0 @")[0]
        self.assertIn("1 BIRT\n2 DATE 1900", bloco_pai)
        self.assertIn("1 DEAT\n2 DATE 1980", bloco_pai)
        # M3 irmãos: "citado em 1905" não vira BIRT 1905; "cerca de 1903"
        # vira ABT 1903
        self.assertNotIn("Citado /Sabiá/\n1 SEX M\n1 BIRT", txt)
        self.assertIn("Aprox /Sabiá/\n1 SEX M\n1 BIRT\n2 DATE ABT 1903", txt)
        # M3 casamento: FAM com Rita pega 1890, FAM com Ana pega 1905
        fams = [b for b in txt.split("\n0 @F") if "1 HUSB @I4@" in b]
        fam_rita = next(b for b in fams if "1 WIFE @I5@" in b)
        fam_ana = next(b for b in fams if "1 WIFE @I7@" in b)
        self.assertIn("1 MARR\n2 DATE 1890", fam_rita)
        self.assertIn("1 MARR\n2 DATE 1905", fam_ana)

    def test_raiz_no_empate_e_a_primeira_do_arquivo(self) -> None:
        def raiz(*datas: str) -> str | None:
            ged = (
                "0 HEAD\n"
                + "".join(
                    (
                        f"0 @I{i}@ INDI\n1 NAME Rita{i} "
                        f"/Curió/\n1 BIRT\n2 DATE {d}\n"
                    )
                    for i, d in enumerate(datas, 1)
                )
                + "0 TRLR\n"
            )
            return gedcom._escolher_raiz(*gedcom.parse_gedcom(ged)[:2])

        self.assertEqual(raiz("", "", ""), "@I1@")
        self.assertEqual(raiz("1990", "2001", "2001"), "@I2@")

    def test_cli_importar_diz_de_quem_a_arvore_parte(self) -> None:
        arq = self.pasta / "raiz.ged"
        arq.write_text(
            "0 HEAD\n0 @I1@ INDI\n1 NAME Clara /Sabiá/\n1 BIRT\n2 DATE 1980\n"
            "0 @I2@ INDI\n1 NAME Breno /Sabiá/\n1 BIRT\n2 DATE 1999\n0 TRLR\n",
            "utf-8",
        )
        arv = str(self.pasta / "arv_raiz")

        def roda(*extra: str) -> str:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                gedcom.main(
                    ["importar", str(arq), "--para-arvore", arv, *extra]
                )
            return buf.getvalue()

        saida = roda()
        self.assertIn("a árvore parte de Breno Sabiá (@I2@). Escolhi", saida)
        self.assertIn("--raiz", saida)
        saida = roda("--substituir", "--raiz", "@I1@")
        self.assertIn("a árvore parte de Clara Sabiá (@I1@).", saida)
        self.assertNotIn("Escolhi", saida)

    def test_cli_exportar_imprime_avisos_de_privacidade(self) -> None:
        dados = self.pasta / "homonimo"
        dados.mkdir()
        (dados / "pessoas.json").write_text(
            json.dumps(
                {
                    "pessoas": [
                        {
                            "pos": 1,
                            "nome": "Renato Sabiá",
                            "sexo": "M",
                            "vivo": True,
                        },
                        {
                            "pos": 2,
                            "nome": "Renato Jatobá",
                            "sexo": "M",
                            "anos": "1880 a 1950",
                            "nivel": "certo",
                            "historia": ["Renato comprou a fazenda em 1920."],
                        },
                    ]
                },
                ensure_ascii=False,
            ),
            "utf-8",
        )
        saida = self.pasta / "hom.ged"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            gedcom.main(["exportar", str(dados), str(saida), "--sem-vivos"])
        self.assertIn("aviso:", buf.getvalue())
        self.assertIn("primeiro nome", buf.getvalue())

    def test_notas_referencia_e_quebra_conc_preservam_espacos(self) -> None:
        ged = """0 HEAD
0 @I1@ INDI
1 NAME Bento /Jatobá/
1 BIRT
2 DATE 1850
1 DEAT
2 DATE 1920
1 NOTE @N1@
1 SNOTE @N2@
0 @N1@ NOTE Primeira parte
1 CONC  com espaco preservado
1 CONT Segunda linha.
0 @N2@ SNOTE Nota compartilhada.
0 TRLR
"""
        arq = self.pasta / "notas.ged"
        arq.write_text(ged, "utf-8")
        arv = self.pasta / "arv_notas"
        gedcom.importar(arq, para_arvore=arv, raiz_id="@I1@", hoje=HOJE)
        hist = json.loads((arv / "pessoas.json").read_text("utf-8"))[
            "pessoas"
        ][0]["historia"]
        self.assertNotIn("@N1@", " ".join(hist))
        self.assertIn(
            "Primeira parte com espaco preservado\nSegunda linha.", hist
        )
        self.assertIn("Nota compartilhada.", hist)

        # Exporta nota longa (>200 chars com espaços) e relê sem colar palavras
        texto_longo = " ".join(f"palavra{i}" for i in range(45))
        linhas = gedcom._ged_linhas(1, "NOTE", texto_longo)
        ged_rt = (
            "0 HEAD\n0 @I1@ INDI\n1 NAME Bento /Jatobá/\n"
            + "\n".join(linhas)
            + "\n0 TRLR\n"
        )
        indis, _, _ = gedcom.parse_gedcom(ged_rt)
        self.assertEqual(indis["@I1@"]["notas"][0], texto_longo)

    def test_importar_evento_vazio_nao_esconde_chr_buri_e_aft_nao_mata(
        self,
    ) -> None:
        ged = """0 HEAD
0 @I1@ INDI
1 NAME Batizado /Jatobá/
1 BIRT
2 PLAC São Paulo, Brasil
1 CHR
2 DATE 1850
0 @I2@ INDI
1 NAME Sepultado /Curió/
1 BIRT
2 DATE 1950
1 DEAT
1 BURI
2 DATE 1995
0 @I3@ INDI
1 NAME Depois /Ipê/
1 BIRT
2 DATE AFT 1900
0 @I4@ INDI
1 NAME Desde /Ipê/
1 BIRT
2 DATE FROM 1900
0 TRLR
"""
        arq = self.pasta / "eventos.ged"
        arq.write_text(ged, "utf-8")
        csv_out = self.pasta / "nomes.csv"
        arv_out = self.pasta / "arv_ev"
        gedcom.importar(
            arq,
            para_nomes=csv_out,
            para_arvore=arv_out,
            raiz_id="@I1@",
            hoje=HOJE,
        )
        por_nome = {x["nome"]: x for x in nomes.ler(csv_out)}
        self.assertIn("Batizado Jatobá", por_nome)
        self.assertEqual(por_nome["Batizado Jatobá"]["nasceu"], "1850")
        # Não transfere o lugar de BIRT sem data para o fato de CHR (não
        # inventa "É batizado em São Paulo")
        ficha_bat = json.loads((arv_out / "pessoas.json").read_text("utf-8"))[
            "pessoas"
        ][0]
        self.assertNotIn(
            "São Paulo", " ".join(f["texto"] for f in ficha_bat["fatos"])
        )
        self.assertIn("Sepultado Curió", por_nome)
        self.assertEqual(por_nome["Sepultado Curió"]["morreu"], "1995")
        self.assertNotIn("Depois Ipê", por_nome)
        self.assertNotIn("Desde Ipê", por_nome)

        # Raiz inválida não grava nomes.csv pela metade
        csv_vazio = self.pasta / "nao_grava.csv"
        with self.assertRaises(ValueError):
            gedcom.importar(
                arq,
                para_nomes=csv_vazio,
                para_arvore=self.pasta / "arv_erro",
                raiz_id="@I999@",
                hoje=HOJE,
            )
        self.assertFalse(csv_vazio.exists())

    def test_casamento_exige_sobrenome_e_datas_na_canonica_orfa(
        self,
    ) -> None:
        dados = self.pasta / "marias"
        dados.mkdir()
        (dados / "pessoas.json").write_text(
            json.dumps(
                {
                    "pessoas": [
                        {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                        {
                            "pos": 2,
                            "nome": "Pai Sabiá",
                            "anos": "nasceu em 1850 e morreu em 1910",
                            "nivel": "certo",
                            "irmaos": [
                                {
                                    "nome": "Batiz Sabiá",
                                    "sexo": "M",
                                    "anos": "batizado em 1890",
                                }
                            ],
                        },
                        {
                            "pos": 3,
                            "nome": "Mãe Sabiá",
                            "anos": "batizada em 1855",
                            "morte": "Já morreu",
                            "nivel": "certo",
                        },
                        {
                            "pos": 4,
                            "nome": "João Jatobá",
                            "sexo": "M",
                            "anos": "1825 a 1900",
                            "nivel": "provado",
                            "fatos": [
                                {
                                    "ano": 1870,
                                    "data": "01/02/1870",
                                    "texto": "Casa com Maria Imbuia.",
                                },
                                {
                                    "ano": 1885,
                                    "data": "05/06/1885",
                                    "texto": "Casa com Maria Jatobá.",
                                },
                            ],
                        },
                        {
                            "pos": 5,
                            "nome": "Maria Imbuia",
                            "sexo": "F",
                            "anos": "1830 a 1880",
                            "nivel": "provado",
                        },
                        {
                            "pos": 6,
                            "nome": "João Jatobá",
                            "mesmo_que": 4,
                            "nivel": "provado",
                        },
                        {
                            "pos": 7,
                            "nome": "Maria Jatobá",
                            "sexo": "F",
                            "anos": "1840 a 1910",
                            "nivel": "provado",
                        },
                        # Canônica 12 está acima do ponteiro 6 (órfã), e pos
                        # 14 (pai de 7) aponta para 12: não pode gerar @I14@
                        # ausente
                        {
                            "pos": 12,
                            "nome": "Órfão Acima",
                            "anos": "1790 a 1860",
                            "nivel": "familia",
                        },
                        {
                            "pos": 14,
                            "nome": "Órfão Acima",
                            "anos": "1790 a 1860",
                            "mesmo_que": 12,
                            "nivel": "familia",
                        },
                    ]
                },
                ensure_ascii=False,
            ),
            "utf-8",
        )
        saida = self.pasta / "marias.ged"
        gedcom.exportar(dados, saida, hoje=HOJE)
        txt = saida.read_text("utf-8")
        # Pai Sabiá: nasceu em 1850 e morreu em 1910 -> BIRT e DEAT
        bloco_pai = txt.split("0 @I2@ INDI")[1].split("\n0 @")[0]
        self.assertIn("1 BIRT\n2 DATE 1850", bloco_pai)
        self.assertIn("1 DEAT\n2 DATE 1910", bloco_pai)
        # Batizado/batizada em 'anos' -> CHR
        self.assertIn("Batiz /Sabiá/\n1 SEX M\n1 CHR\n2 DATE 1890", txt)
        bloco_mae = txt.split("0 @I3@ INDI")[1].split("\n0 @")[0]
        self.assertIn("1 CHR\n2 DATE 1855", bloco_mae)
        # Casamentos de duas Marias distintos pelo sobrenome
        fams = [b for b in txt.split("\n0 @F") if "1 HUSB @I4@" in b]
        fam_imbuia = next(b for b in fams if "1 WIFE @I5@" in b)
        fam_jatoba = next(b for b in fams if "1 WIFE @I7@" in b)
        self.assertIn("1 MARR\n2 DATE 1 FEB 1870", fam_imbuia)
        self.assertIn("1 MARR\n2 DATE 5 JUN 1885", fam_jatoba)
        # Toda referência @I...@ em FAM existe como INDI (inclusive @I14@)
        indis_definidos = set(re.findall(r"(?m)^0 (@I\w+@) INDI$", txt))
        refs_fam = set(re.findall(r"(?m)^1 (?:HUSB|WIFE|CHIL) (@I\w+@)$", txt))
        self.assertIn("@I14@", refs_fam)
        self.assertTrue(
            refs_fam.issubset(indis_definidos), refs_fam - indis_definidos
        )

        # Dois fatos de casamento ambíguos para a mesma esposa não gravam
        # data errada
        dados_amb = self.pasta / "amb"
        dados_amb.mkdir()
        (dados_amb / "pessoas.json").write_text(
            json.dumps(
                {
                    "pessoas": [
                        {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                        {
                            "pos": 2,
                            "nome": "João Jatobá",
                            "anos": "1825 a 1900",
                            "nivel": "provado",
                            "fatos": [
                                {
                                    "ano": 1870,
                                    "texto": "Casa com Maria Jatobá.",
                                },
                                {
                                    "ano": 1885,
                                    "texto": "Casa com Maria Jatobá.",
                                },
                            ],
                        },
                        {
                            "pos": 3,
                            "nome": "Maria Jatobá",
                            "anos": "1830 a 1905",
                            "nivel": "provado",
                        },
                    ]
                },
                ensure_ascii=False,
            ),
            "utf-8",
        )
        gedcom.exportar(dados_amb, self.pasta / "amb.ged", hoje=HOJE)
        self.assertNotIn("1 MARR", (self.pasta / "amb.ged").read_text("utf-8"))

        # Pai falecido com casamento anterior + mãe viva: nunca atribui MARR
        # à mãe viva (normal nem --sem-vivos)
        dados_viva = self.pasta / "mae_viva"
        dados_viva.mkdir()
        (dados_viva / "pessoas.json").write_text(
            json.dumps(
                {
                    "pessoas": [
                        {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                        {
                            "pos": 2,
                            "nome": "João Jatobá",
                            "anos": "1920 a 1990",
                            "nivel": "certo",
                            "fatos": [
                                {
                                    "ano": 1950,
                                    "data": "10/05/1950",
                                    "texto": "Casa com Rita Curió.",
                                }
                            ],
                        },
                        {
                            "pos": 3,
                            "nome": "Olívia Imbuia",
                            "sexo": "F",
                            "vivo": True,
                        },
                    ]
                },
                ensure_ascii=False,
            ),
            "utf-8",
        )
        for sem in (False, True):
            out_v = self.pasta / f"mae_viva_{sem}.ged"
            gedcom.exportar(dados_viva, out_v, sem_vivos=sem, hoje=HOJE)
            self.assertNotIn("1 MARR", out_v.read_text("utf-8"))


GED_VIVOS = (
    """0 HEAD\n"""
    """0 @I1@ INDI\n"""
    """1 NAME Clara /Sabiá/\n"""
    """1 SEX F\n"""
    """1 FAMC @F1@\n"""
    """0 @I2@ INDI\n"""
    """1 NAME Otávio /Sabiá/\n"""
    """1 SEX M\n"""
    """1 CHR\n"""
    """2 DATE 20 SEP 1868\n"""
    """1 BURI\n"""
    """2 DATE 3 MAR 1940\n"""
    """2 PLAC Vila do Ipê\n"""
    """1 NOTE Morava com a neta Marina Imbuia, nascida em """
    """12/05/1985, na rua do Cedro 40.\n"""
    """1 NOTE Era ferreiro na Vila do Ipê.\n"""
    """1 NOTE Quem conta é a Marina.\n"""
    """1 NOTE O pai se chamava Bento Jatobá.\n"""
    """1 SOUR @S1@\n"""
    """1 SOUR @S2@\n"""
    """1 FAMS @F1@\n"""
    """0 @I3@ INDI\n"""
    """1 NAME Rita /Curió/\n"""
    """1 SEX F\n"""
    """1 DEAT Y\n"""
    """1 FAMS @F1@\n"""
    """0 @I4@ INDI\n"""
    """1 NAME Marina /Imbuia/\n"""
    """1 SEX F\n"""
    """1 BIRT\n"""
    """2 DATE 12 MAY 1985\n"""
    """0 @I5@ INDI\n"""
    """1 NAME Bento /Jatobá/ Neto\n"""
    """1 SEX M\n"""
    """1 BIRT\n"""
    """2 DATE 1990\n"""
    """0 @I6@ INDI\n"""
    """1 NAME Bento /Jatobá/\n"""
    """1 SEX M\n"""
    """1 DEAT\n"""
    """2 DATE 1901\n"""
    """0 @F1@ FAM\n"""
    """1 HUSB @I2@\n"""
    """1 WIFE @I3@\n"""
    """1 CHIL @I1@\n"""
    """0 @S1@ SOUR\n"""
    """1 TITL Certidão de nascimento de Marina Imbuia\n"""
    """0 @S2@ SOUR\n"""
    """1 TITL Livro de batismos\n"""
    """1 NOTE Achado por Bento Jatobá Neto.\n"""
    """0 TRLR\n"""
)


class Privacidade(unittest.TestCase):
    # O Python 3.9 ainda não tem typing.override.
    def setUp(self) -> None:  # ty: ignore[missing-override-decorator]
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pasta = Path(self.tmp.name)

    def importa(
        self,
        ged: str | bytes,
        *,
        para_nomes: Path | None = None,
        para_arvore: Path | None = None,
        raiz_id: str | None = None,
    ) -> gedcom.ResumoImportacao:
        arq = self.pasta / "x.ged"
        arq.write_bytes(ged if isinstance(ged, bytes) else ged.encode("utf-8"))
        return gedcom.importar(
            arq,
            hoje=HOJE,
            para_nomes=para_nomes,
            para_arvore=para_arvore,
            raiz_id=raiz_id,
        )

    def test_nota_que_cita_vivo_fora_da_linha_direta_nao_vaza(self) -> None:
        dados = self.pasta / "arvore" / "dados"
        r = self.importa(GED_VIVOS, para_arvore=dados, raiz_id="@I1@")
        self.assertEqual(r["textos_retirados"], 4)
        gravado = "".join(a.read_text("utf-8") for a in dados.glob("*.json"))
        gedcom.exportar(dados, self.pasta / "p.ged", sem_vivos=True, hoje=HOJE)
        publico = (self.pasta / "p.ged").read_text("utf-8")
        pagina = gedcom.monta.monta(
            dados, self.pasta, sem_vivos=True, hoje=HOJE
        )[0]
        for texto in (gravado, publico, pagina):
            for segredo in (
                "Marina",
                "12/05/1985",
                "rua do Cedro",
                "Jatobá Neto",
            ):
                self.assertNotIn(segredo, texto)
            # o que não fala de gente viva continua
            self.assertIn("Era ferreiro", texto)
            self.assertIn("O pai se chamava Bento Jatobá", texto)

    def test_filho_sem_data_de_quem_morreu_ha_mais_de_110_anos(self) -> None:
        def filho_de(morte_do_pai: str, nascimento: str = "") -> int:
            return self.importa(
                "0 HEAD\n0 @I1@ INDI\n1 NAME Gaspar /Sabiá/\n1 DEAT\n2 DATE "
                + morte_do_pai
                + "\n1 FAMS @F1@\n"
                "0 @I2@ INDI\n1 NAME Rita /Sabiá/\n"
                + nascimento
                + "1 FAMC @F1@\n"
                "0 @F1@ FAM\n1 HUSB @I1@\n1 CHIL @I2@\n0 TRLR\n"
            )["vivos"]

        self.assertEqual(filho_de("1868"), 0)
        self.assertEqual(filho_de("BEF 1915"), 0)
        # Filho póstumo de 1916 pode ter nascido em 1917: ainda não passou
        # dos 110 em 2026
        self.assertEqual(filho_de("1916"), 1)
        # Sem teto na morte, ou com nascimento recente no arquivo: na
        # dúvida, viva
        self.assertEqual(filho_de("AFT 1868"), 1)
        self.assertEqual(filho_de("1868", "1 BIRT\n2 DATE 1950\n"), 1)

    def test_batismo_e_enterro_nao_viram_nascimento_e_morte(self) -> None:
        dados = self.pasta / "arvore" / "dados"
        self.importa(GED_VIVOS, para_arvore=dados, raiz_id="@I1@")
        ficha = next(
            p
            for p in json.loads((dados / "pessoas.json").read_text("utf-8"))[
                "pessoas"
            ]
            if p["pos"] == 2
        )
        self.assertEqual(ficha["nasc"]["texto"], "batizado em 20/09/1868")
        self.assertEqual(
            ficha["morte"]["texto"],
            "foi sepultado em 03/03/1940, em Vila do Ipê",
        )
        self.assertEqual(ficha["anos"], "batizado em 1868, morreu em 1940")
        gedcom.exportar(dados, self.pasta / "v.ged", hoje=HOJE)
        bloco = (
            (self.pasta / "v.ged")
            .read_text("utf-8")
            .split("0 @I2@ INDI")[1]
            .split("\n0 @")[0]
        )
        self.assertIn("1 CHR\n2 DATE 20 SEP 1868", bloco)
        self.assertNotIn("1 BIRT", bloco)
        self.assertIn("1 DEAT Y\n1 BURI\n2 DATE 3 MAR 1940", bloco)

    def test_xaras_com_codigos_diferentes_sao_duas_linhas(self) -> None:
        ged = (
            "0 HEAD\n"
            + "".join(
                f"0 @I{i}@ INDI\n1 NAME Maria /Jatobá/\n1 SEX F\n1 DEAT Y\n"
                for i in (1, 2)
            )
            + "0 TRLR\n"
        )
        csv = self.pasta / "nomes.csv"
        self.importa(ged, para_nomes=csv)
        self.assertEqual(
            [x["onde"] for x in nomes.ler(csv)], ["GEDCOM @I1@", "GEDCOM @I2@"]
        )
        self.importa(ged, para_nomes=csv)  # de novo: não dobra
        self.assertEqual(len(nomes.ler(csv)), 2)

    def test_le_utf16(self) -> None:
        csv = self.pasta / "nomes.csv"
        self.importa(
            (
                "0 HEAD\n0 @I1@ INDI\n1 NAME Inácio /Curió/\n1 "
                "DEAT Y\n0 TRLR\n"
            ).encode("utf-16"),
            para_nomes=csv,
        )
        self.assertEqual(nomes.ler(csv)[0]["nome"], "Inácio Curió")


if __name__ == "__main__":
    unittest.main()
