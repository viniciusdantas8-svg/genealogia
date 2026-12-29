"""Testa a revisão de vínculos e datas da árvore."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))
import auditar

RAIZ = Path(__file__).resolve().parent.parent

EXEMPLO = RAIZ / "exemplo" / "arvore" / "dados"


class Auditar(unittest.TestCase):
    # typing.override só existe na biblioteca padrão a partir do Python 3.12.
    def setUp(self) -> None:  # ty: ignore[missing-override-decorator]
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dados = Path(self.tmp.name)

    def grava(self, **arquivos: object) -> None:
        for nome, conteudo in arquivos.items():
            (self.dados / f"{nome}.json").write_text(
                json.dumps(conteudo, ensure_ascii=False), "utf-8"
            )

    def test_pendurados_atravessam_lacunas_sem_contar_pistas(self) -> None:
        self.grava(
            pessoas={
                "pessoas": [
                    {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                    {"pos": 2, "nome": "Bento Jatobá", "nivel": "provavel"},
                    {"pos": 3, "nome": "Rita Curió", "nivel": "familia"},
                    {"pos": 4, "nome": "Bento Sabiá", "nivel": "pista"},
                    {"pos": 8, "nome": "Rita Jatobá", "nivel": "familia"},
                    {"pos": 10, "nome": "Rita Sabiá", "nivel": "familia"},
                ]
            }
        )
        passos = auditar.auditar(self.dados, hoje=2026)["passos_fracos"]
        self.assertEqual(
            [(p["pos"], p["pendurados"]) for p in passos],
            [(2, 2), (4, 1), (3, 0), (8, 0), (10, 0)],
        )

    def test_exemplo_sem_erros_e_com_passos_fracos(self) -> None:
        r = auditar.auditar(EXEMPLO, hoje=2026)
        self.assertEqual(r["erros"], [])
        self.assertEqual(r["avisos"], [])
        self.assertTrue(r["passos_fracos"])
        # Evaristo (12) passou a provável: o batismo de 1928 foi lido só em
        # resumo. Por isso ele abre a lista.
        self.assertEqual(r["passos_fracos"][0]["pos"], 12)

    def test_passo_provado_com_documento_lido_so_em_resumo_gera_aviso(
        self,
    ) -> None:
        self.grava(
            pessoas={
                "pessoas": [
                    {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                    {
                        "pos": 2,
                        "nome": "Filho Inventado",
                        "nasc": {"ano": 1900},
                        "nivel": "provado",
                        "passo": {
                            "filho_pos": 1,
                            "docs": ["batismo-inventado"],
                        },
                    },
                    {
                        "pos": 4,
                        "nome": "Pai Inventado",
                        "nasc": {"ano": 1870},
                        "nivel": "certo",
                        "passo": {
                            "filho_pos": 2,
                            "docs": ["batismo-inventado", "foto-inventada"],
                        },
                    },
                ]
            },
            documentos={
                "documentos": [
                    {
                        "slug": "batismo-inventado",
                        "ano": 1900,
                        "tipo": "batismo",
                        "lido": "resumo",
                        "papeis": [],
                    },
                    {
                        "slug": "foto-inventada",
                        "ano": 1900,
                        "tipo": "batismo",
                        "lido": "foto",
                        "papeis": [],
                    },
                ]
            },
        )
        r = auditar.auditar(self.dados, hoje=2026)
        self.assertEqual(
            len([a for a in r["avisos"] if "resumo ou índice" in a]), 1
        )
        self.assertTrue(
            any(
                a.startswith("pos 2 ") and "resumo ou índice" in a
                for a in r["avisos"]
            )
        )
        self.assertFalse(
            any(
                a.startswith("pos 4 ") and "resumo ou índice" in a
                for a in r["avisos"]
            )
        )

    def test_contas_impossiveis_geram_erros(self) -> None:
        self.grava(
            pessoas={
                "pessoas": [
                    {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                    {
                        "pos": 2,
                        "nome": "Filho Sabiá",
                        "nasc": {"texto": "10/05/1920", "ano": 1920},
                        "morte": {"ano": 1910},
                        "nivel": "certo",
                        "fatos": [{"ano": 1915, "texto": "Casa com alguém."}],
                        "irmaos": [
                            {
                                "nome": "Irmão Curto",
                                "anos": "10/08/1920 a 1990",
                            }
                        ],
                    },
                    {
                        "pos": 4,
                        "nome": "Pai Novo",
                        "nasc": {"ano": 1925},
                        "morte": {"ano": 1980},
                        "nivel": "familia",
                    },
                    {
                        "pos": 5,
                        "nome": "Mãe Morta Antes",
                        "nasc": {"ano": 1880},
                        "morte": {"texto": "01/01/1918", "ano": 1918},
                        "nivel": "familia",
                    },
                ]
            },
            documentos={
                "documentos": [
                    {
                        "slug": "batismo-ruim",
                        "titulo": "Batismo",
                        "tipo": "batismo",
                        "ano": 1910,
                        "papeis": [{"pos": 2, "papel": "o batizado"}],
                    },
                ]
            },
        )
        r = auditar.auditar(self.dados, hoje=2026)
        erros = "\n".join(r["erros"])
        avisos = "\n".join(r["avisos"])
        self.assertIn("morte (1910) antes do nascimento (1920)", erros)
        self.assertIn("fato em 1915 antes do nascimento (1920)", erros)
        self.assertIn(
            "nasceu em 1925, depois ou no mesmo ano do filho (1920)", erros
        )
        self.assertIn(
            "morreu em 01/01/1918, antes do nascimento do filho (10/05/1920)",
            erros,
        )
        self.assertIn(
            "citado em batismo-ruim (1910) antes de nascer (1920)", erros
        )
        self.assertIn("apenas 92 dias de diferença", avisos)
        self.assertIn("difere 10 anos de batismo-ruim", avisos)

    def test_mae_acima_de_55_e_pai_morto_mais_de_um_ano_antes(self) -> None:
        self.grava(
            pessoas={
                "pessoas": [
                    {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                    {
                        "pos": 2,
                        "nome": "Filho Sabiá",
                        "nasc": {"ano": 1920},
                        "morte": {"ano": 1990},
                        "nivel": "certo",
                    },
                    {
                        "pos": 4,
                        "nome": "Pai Morto Cedo",
                        "nasc": {"ano": 1870},
                        "morte": {"ano": 1915},
                        "nivel": "familia",
                    },
                    {
                        "pos": 5,
                        "nome": "Mãe Velha",
                        "nasc": {"ano": 1860},
                        "morte": {"ano": 1930},
                        "nivel": "familia",
                    },
                ]
            }
        )
        r = auditar.auditar(self.dados, hoje=2026)
        self.assertTrue(
            any("mais de um ano antes do filho" in e for e in r["erros"])
        )
        self.assertTrue(
            any(
                "teria 60 anos no nascimento do filho" in a
                for a in r["avisos"]
            )
        )

    def test_implexo_invalido_e_sexo_trocado(self) -> None:
        self.grava(
            pessoas={
                "pessoas": [
                    {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                    {
                        "pos": 2,
                        "nome": "Pai",
                        "anos": "1900 a 1970",
                        "sexo": "M",
                        "nivel": "certo",
                    },
                    {
                        "pos": 3,
                        "nome": "Mãe",
                        "anos": "1902 a 1980",
                        "sexo": "F",
                        "nivel": "certo",
                    },
                    {
                        "pos": 4,
                        "nome": "Bento Jatobá",
                        "anos": "1870 a 1940",
                        "sexo": "M",
                        "nivel": "provado",
                    },
                    {
                        "pos": 6,
                        "nome": "Bento Jatobá",
                        "sexo": "F",
                        "mesmo_que": 4,
                        "nivel": "provavel",
                    },
                    {
                        "pos": 7,
                        "nome": "Invalido",
                        "mesmo_que": 99,
                        "nivel": "familia",
                    },
                ]
            }
        )
        r = auditar.auditar(self.dados, hoje=2026)
        erros = "\n".join(r["erros"])
        self.assertIn("sexo diferente da posição canônica 4", erros)
        self.assertIn("mesmo_que inválido (99)", erros)

    def test_antepassado_acima_de_ponteiro_gera_erro(self) -> None:
        self.grava(
            pessoas={
                "pessoas": [
                    {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                    {
                        "pos": 2,
                        "nome": "Pai",
                        "anos": "1900 a 1970",
                        "nivel": "certo",
                    },
                    {
                        "pos": 3,
                        "nome": "Mãe",
                        "anos": "1902 a 1980",
                        "nivel": "certo",
                    },
                    {
                        "pos": 4,
                        "nome": "Bento Jatobá",
                        "anos": "1870 a 1940",
                        "nivel": "provado",
                    },
                    {
                        "pos": 6,
                        "nome": "Bento Jatobá",
                        "mesmo_que": 4,
                        "nivel": "provavel",
                    },
                    {
                        "pos": 12,
                        "nome": "Avô Perdido",
                        "anos": "1840 a 1910",
                        "nivel": "familia",
                    },
                ]
            }
        )
        r = auditar.auditar(self.dados, hoje=2026)
        self.assertTrue(
            any(
                "pos 12" in e
                and "acima de um ponteiro mesmo_que (posição 6)" in e
                for e in r["erros"]
            )
        )

    def test_data_aproximada_e_nasc_sem_ano_usando_anos(self) -> None:
        self.grava(
            pessoas={
                "pessoas": [
                    {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                    {
                        "pos": 2,
                        "nome": "Bento Aprox",
                        "nasc": {"ano": 1870, "texto": "por volta de 1870"},
                        "morte": {"ano": 1940},
                        "fatos": [
                            {"ano": 1868, "texto": "Batizado na matriz."}
                        ],
                        "nivel": "certo",
                    },
                    {
                        "pos": 3,
                        "nome": "Rita Sem Ano",
                        "nasc": {"lugar": "vila-do-ipe"},
                        "anos": "1920 a 1910",
                        "nivel": "certo",
                    },
                ]
            },
            documentos={
                "documentos": [
                    {
                        "slug": "bat-aprox",
                        "titulo": "Batismo",
                        "tipo": "batismo",
                        "ano": 1868,
                        "papeis": [{"pos": 2, "papel": "o batizado"}],
                    },
                ]
            },
        )
        r = auditar.auditar(self.dados, hoje=2026)
        self.assertFalse(
            any("Bento Aprox" in e for e in r["erros"]), r["erros"]
        )
        self.assertTrue(
            any(
                "Rita Sem Ano" in e
                and "morte (1910) antes do nascimento (1920)" in e
                for e in r["erros"]
            )
        )

    def test_casamento_e_citacao_nao_viram_morte(self) -> None:
        self.grava(
            pessoas={
                "pessoas": [
                    {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                    {
                        "pos": 2,
                        "nome": "Bento Jatobá",
                        "anos": "1890 a 1950",
                        "nivel": "certo",
                    },
                    {
                        "pos": 3,
                        "nome": "Rita Curió",
                        "anos": "1892 a 1960",
                        "nivel": "certo",
                    },
                    {
                        "pos": 4,
                        "nome": "Simão Jatobá",
                        "anos": "nasceu em 1850, casou em 1875",
                        "nivel": "certo",
                    },
                    {
                        "pos": 5,
                        "nome": "Ana Ipê",
                        "sexo": "F",
                        "anos": "citada de 1860 a 1870",
                        "nivel": "certo",
                    },
                ]
            }
        )
        r = auditar.auditar(self.dados, hoje=2026)
        self.assertEqual(r["erros"], [])


if __name__ == "__main__":
    unittest.main()
