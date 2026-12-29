#!/usr/bin/env python3
"""Testes do monta.py. Só usa o que já vem no Python.

python3 teste_monta.py
"""

from __future__ import annotations

import contextlib
import io
import json
import pathlib
import re
import shutil
import sys
import tempfile
import unittest
from collections.abc import Iterable
from typing import TypedDict
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import monta

sys.dont_write_bytecode = True
AQUI = pathlib.Path(__file__).resolve().parent
EXEMPLO = AQUI.parent.parent / "exemplo" / "arvore" / "dados"
EXEMPLO_FOTOS = AQUI.parent.parent / "exemplo" / "arvore" / "fotos"
HOJE = 2026
PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 40


class Familia(TypedDict):
    """Opções de navegação e privacidade incorporadas à árvore."""

    outra_arvore: dict[str, str] | None
    sem_vivos: bool
    fora: list[int]
    titulo: str
    ramos: dict[str, dict[str, str]]


class Parente(TypedDict):
    """Campos consultados nos testes de parentes próximos."""

    vivo: bool
    nome: str
    filhos: list[Parente]
    anos: str
    nota: str
    lado: str


class Fato(TypedDict):
    """Dados de um evento usado na conferência de fontes."""

    ano: int | None
    docs: list[str]


class Pessoa(TypedDict):
    """Campos da árvore verificados nos testes."""

    pos: int
    nome: str
    vivo: bool
    nivel: str
    fatos: list[Fato]
    irmaos: list[Parente]
    filhos: list[Parente]
    conjuge: list[Parente]
    historia: list[str]
    mesmo_que: int
    anos: str
    outros_nomes: list[str]


class Documento(TypedDict):
    """Fonte publicada na página."""

    slug: str
    explicacao: str
    foto: str | None
    link: str | None
    data: str
    papeis: list[monta.Ficha]


class Historia(TypedDict):
    """Blocos de conteúdo da história."""

    blocos: list[monta.Ficha]


class Dados(TypedDict):
    """Dados da árvore incorporados ao HTML de teste."""

    historias: list[Historia]
    fotos: dict[str, str]
    familia: Familia
    pessoas: list[Pessoa]
    documentos: list[Documento]
    lugares: list[monta.Ficha]


def dados_de(pagina: str) -> Dados:
    dados = re.search(
        r'<script type="application/json" id="dados">(.*?)</script>',
        pagina,
        re.DOTALL,
    )
    if not dados:
        raise AssertionError("Faltam os dados da árvore no HTML")
    pacote = json.loads(dados[1])
    if not isinstance(pacote, dict):
        raise AssertionError("A árvore deve ser um objeto JSON")
    return {
        "familia": pacote["familia"],
        "pessoas": pacote["pessoas"],
        "documentos": pacote["documentos"],
        "historias": pacote["historias"],
        "lugares": pacote["lugares"],
        "fotos": pacote["fotos"],
    }


class Base(unittest.TestCase):
    # typing.override só existe na biblioteca padrão a partir do Python 3.12.
    def setUp(self) -> None:  # ty: ignore[missing-override-decorator]
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pasta = pathlib.Path(t.name)
        self.dados, self.fotos = self.pasta / "dados", self.pasta / "fotos"
        self.fotos.mkdir()

    def grava(self, **arquivos: object) -> None:
        self.dados.mkdir(exist_ok=True)
        for nome, x in arquivos.items():
            (self.dados / f"{nome}.json").write_text(
                json.dumps(x, ensure_ascii=False), "utf-8"
            )

    def monta(
        self, sem_vivos: bool = False
    ) -> tuple[str, Dados, list[str], dict[str, int]]:
        pagina, avisos, conta = monta.monta(
            self.dados, self.fotos, sem_vivos, hoje=HOJE
        )
        return pagina, dados_de(pagina), avisos, conta


class OutraArvore(Base):
    def link(
        self, v: object, sem_vivos: bool = False
    ) -> tuple[dict[str, str] | None, list[str]]:
        self.grava(
            pessoas=[
                {
                    "pos": 1,
                    "nome": "Rita Curió",
                    "nivel": "certo",
                    "morte": {"ano": 1950},
                }
            ],
            familia={"outra_arvore": v},
        )
        _, d, avisos, _ = self.monta(sem_vivos)
        link: dict[str, str] | None = d["familia"]["outra_arvore"]
        return link, [a for a in avisos if "outra_arvore" in a]

    def test_leva_para_a_outra_pagina(self) -> None:
        v = {"arquivo": "arvore-de-sangue.html", "nome": "Família de sangue"}
        self.assertEqual(self.link(v), (v, []))

    def test_sem_vivos_nunca_leva_para_a_pagina_com_nomes(self) -> None:
        for arq in (
            "arvore-de-sangue.html",
            "arvore-de-sangue-sem-vivos.html",
        ):
            link, _ = self.link(
                {"arquivo": arq, "nome": "Família de sangue"}, True
            )
            if link is None:
                self.fail("Faltou o link da árvore sem vivos")
            self.assertEqual(
                link["arquivo"], "arvore-de-sangue-sem-vivos.html"
            )

    def test_so_vale_arquivo_da_mesma_pasta(self) -> None:
        for arq in (
            "https://exemplo.com/a.html",
            "../a.html",
            "pasta/a.html",
            "javascript:alert(1)",
            ".html",
            "",
            None,
        ):
            link, avisos = self.link(
                {"arquivo": arq, "nome": "Família de sangue"}
            )
            self.assertIsNone(link, arq)
            self.assertEqual(len(avisos), 1, arq)
        self.assertIsNone(self.link("arvore.html")[0])
        self.assertEqual(self.link(None), (None, []))


class Exemplo(Base):
    # typing.override só existe na biblioteca padrão a partir do Python 3.12.
    def setUp(self) -> None:  # ty: ignore[missing-override-decorator]
        super().setUp()
        shutil.copytree(EXEMPLO, self.dados)
        if EXEMPLO_FOTOS.is_dir():
            for arq in EXEMPLO_FOTOS.iterdir():
                if arq.is_file():
                    shutil.copy2(arq, self.fotos / arq.name)
        self.cru = json.loads((EXEMPLO / "pessoas.json").read_text("utf-8"))[
            "pessoas"
        ]
        self.vivos = [p["nome"] for p in self.cru if p.get("vivo")]
        self.vivos += [
            f["nome"]
            for p in self.cru
            for x in p.get("irmaos", [])
            for f in x.get("filhos", [])
            if f.get("vivo")
        ]

    def test_monta_pela_linha_de_comando(self) -> None:
        saida = self.pasta / "pagina.html"
        with contextlib.redirect_stdout(io.StringIO()) as o:
            monta.main([str(self.dados), str(self.fotos), str(saida)])
        self.assertIn(f"Pessoas: {len(self.cru)}", o.getvalue())
        pagina = saida.read_text("utf-8")
        for resto in ("/*CSS*/", "/*JS*/", "/*DADOS*/", "/*TITULO*/"):
            self.assertNotIn(resto, pagina)
        self.assertIn("<title>Família Jequitibá", pagina)
        # links para clicar podem existir. Buscar algo na internet ao abrir,
        # não.
        self.assertEqual(
            re.findall(
                (
                    r'src="https?://|<link[^>]+href="https?://|'
                    r'@import|url\(["\']?https?://|fetch\('
                ),
                pagina,
            ),
            [],
        )

    def test_exemplo_tem_de_tudo(self) -> None:
        _, d, _, conta = self.monta()
        self.assertEqual({p["nivel"] for p in d["pessoas"]}, monta.NIVEIS)
        self.assertEqual(max(monta.ger(p["pos"]) for p in d["pessoas"]), 6)
        self.assertEqual(conta["documentos"], len(d["documentos"]))
        for x in d["documentos"]:
            self.assertTrue(
                x["explicacao"].startswith("Exemplo inventado."), x["slug"]
            )
            self.assertIsNone(x["link"])

    def test_exemplo_so_avisa_dos_vivos(self) -> None:
        _, _, avisos, _ = self.monta()
        self.assertEqual([a for a in avisos if "pessoa viva" not in a], [])

    def test_de_quem_esta_vivo_so_nome_e_sexo(self) -> None:
        _, d, avisos, conta = self.monta()
        self.assertEqual(conta["vivos"], 3)
        for p in d["pessoas"]:
            if p["vivo"]:
                self.assertEqual(
                    set(p), {"pos", "nome", "sexo", "vivo", "nivel"}
                )
        vivas = {p["pos"] for p in d["pessoas"] if p["vivo"]}
        self.assertEqual(
            [
                x
                for doc in d["documentos"]
                for x in doc["papeis"]
                if x.get("pos") in vivas
            ],
            [],
        )
        self.assertTrue(any("cita pessoa viva" in a for a in avisos))

    def test_sem_vivos_tira_os_nomes_do_arquivo(self) -> None:
        saida = self.pasta / "sem.html"
        with contextlib.redirect_stdout(io.StringIO()):
            monta.main(
                [str(self.dados), str(self.fotos), str(saida), "--sem-vivos"]
            )
        pagina = saida.read_bytes()
        for nome in self.vivos:
            self.assertNotIn(nome.encode(), pagina)
            self.assertNotIn(nome.split()[0].encode(), pagina)
        d = dados_de(pagina.decode("utf-8"))
        self.assertTrue(d["familia"]["sem_vivos"])
        self.assertEqual(
            {p["nome"] for p in d["pessoas"] if p["vivo"]}, {"Pessoa viva"}
        )
        self.assertIn(
            "Otávio Jequitibá",
            {p["nome"] for p in d["pessoas"]},
            "o nome de quem morreu fica",
        )

    def test_registro_de_nascimento_de_vivo(self) -> None:
        _, d, avisos, _ = self.monta()
        self.assertTrue(
            any("registro de uma pessoa viva" in a for a in avisos)
        )
        self.assertIn("07/10/1958", [x["data"] for x in d["documentos"]])
        _, d, avisos, _ = self.monta(True)
        self.assertNotIn("07/10/1958", [x["data"] for x in d["documentos"]])
        self.assertTrue(any("não entrou nesta versão" in a for a in avisos))

    def test_sem_vivos_guarda_as_ligacoes(self) -> None:
        _, d, _, _ = self.monta(True)
        slugs = {x["slug"] for x in d["documentos"]}
        citados = [
            s
            for p in d["pessoas"]
            for f in p.get("fatos", [])
            for s in f["docs"]
        ]
        citados += re.findall(
            r"\[\[([\w-]+)\|", json.dumps(d["historias"], ensure_ascii=False)
        )
        self.assertTrue(citados)
        self.assertEqual([s for s in citados if s not in slugs], [])

    def test_posicao_fora(self) -> None:
        _, d, _, _ = self.monta()
        self.assertEqual(d["familia"]["fora"], [10])
        self.cru.append(
            {
                "pos": 20,
                "nome": "Fulano Ipê",
                "sexo": "M",
                "nivel": "pista",
                "anos": "1850 a 1900",
            }
        )
        self.grava(pessoas={"pessoas": self.cru})
        pagina, _, avisos, _ = self.monta()
        self.assertNotIn("Fulano", pagina)
        self.assertTrue(any("posição 20 fora" in a for a in avisos))

    def test_sem_familia_json(self) -> None:
        (self.dados / "familia.json").unlink()
        _, d, _, _ = self.monta()
        self.assertEqual(d["familia"]["titulo"], "Nossa família")
        self.assertEqual(d["familia"]["fora"], [])
        self.assertEqual(
            [d["familia"]["ramos"][str(i)]["nome"] for i in (4, 5, 6, 7)],
            ["Jequitibá", "Ipê", "Sabiá", "Aroeira"],
        )


class Vivos(Base):
    """Quem não tem notícia de morte e pode estar vivo é tratado como vivo."""

    def situacao(self, **p: object) -> tuple[bool, list[str]]:
        self.grava(
            pessoas={
                "pessoas": [
                    {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                    {
                        "pos": 2,
                        "nome": "Renato Jequitibá",
                        "sexo": "M",
                        "nivel": "certo",
                        **p,
                    },
                ]
            }
        )
        _, d, avisos, _ = self.monta()
        vivo = d["pessoas"][1]["vivo"]
        if not isinstance(vivo, bool):
            self.fail("O campo vivo precisa ser booleano")
        return vivo, [a for a in avisos if "tratada como viva" in a]

    def test_novo_e_sem_morte(self) -> None:
        for p in (
            {"nasc": {"ano": 1950}},
            {"nasc": {"texto": "por volta de 1950"}},
            {"anos": "nasceu em 1950"},
            {},
            {
                "nasc": {"ano": 1950},
                "morte": {"texto": "não se sabe se já morreu"},
            },
        ):
            vivo, avisos = self.situacao(**p)
            self.assertTrue(vivo, p)
            self.assertEqual(len(avisos), 1, p)

    def test_com_morte_ou_muito_antigo(self) -> None:
        for p in (
            {"nasc": {"ano": 1950}, "morte": {"ano": 2001}},
            {"anos": "1950 a 2001"},
            {"morte": "Já morreu"},
            {"nasc": {"ano": 1950}, "morte": {"texto": "já falecido"}},
            {"nasc": {"ano": HOJE - monta.IDADE}},
        ):
            vivo, avisos = self.situacao(**p)
            self.assertFalse(vivo, p)
            self.assertEqual(avisos, [], p)

    def test_data_que_vai_ate_um_ano_recente_nao_prova_que_morreu(
        self,
    ) -> None:
        for p in (
            {"nasc": {"texto": "entre 1900 e 1950"}},
            {"nasc": {"ano": 1900, "texto": "entre 1900 e 1950"}},
            {"anos": "nasceu entre 1900 e 1950"},
            {"nasc": {"texto": "batizado entre 05/1900 e 06/1950"}},
            {"nasc": {"texto": "depois de 1900"}},
            {"anos": "nasceu depois de 1950"},
        ):
            self.assertTrue(self.situacao(**p)[0], p)
        for p in (
            {"nasc": {"texto": "entre 1880 e 1890"}},
            {
                "nasc": {
                    "ano": 1901,
                    "texto": "12/05/1901, registrado depois de 1950",
                }
            },
            {"anos": "nasceu depois de 1900, morreu em 1980"},
        ):
            self.assertFalse(self.situacao(**p)[0], p)

    def test_vivo_perde_o_resto_da_ficha(self) -> None:
        self.situacao(
            nasc={"ano": 1950, "lugar": "recife"},
            historia=["Mora na rua das Flores."],
        )
        self.assertNotIn("rua das Flores", self.monta()[0])

    def test_parentes(self) -> None:
        self.grava(
            pessoas={
                "pessoas": [
                    {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                    {
                        "pos": 2,
                        "nome": "Renato Jequitibá",
                        "nivel": "certo",
                        "anos": "1940 a 2001",
                        "irmaos": [
                            {
                                "nome": "Zeca Jequitibá",
                                "sexo": "M",
                                "anos": "nasceu em 1945",
                                "nota": "Mora na rua das Flores.",
                            },
                            {
                                "nome": "Nina Jequitibá",
                                "sexo": "F",
                                "anos": "1938 a 1990",
                            },
                        ],
                    },
                ]
            }
        )
        _, d, avisos, _ = self.monta()
        zeca, nina = d["pessoas"][1]["irmaos"]
        self.assertTrue(zeca["vivo"])
        self.assertFalse({"anos", "nota"} & set(zeca))
        self.assertEqual((nina["vivo"], nina["anos"]), (False, "1938 a 1990"))
        self.assertTrue(any("Zeca" in a for a in avisos))

    def test_irmao_com_data_que_vai_ate_um_ano_recente(self) -> None:
        irmaos = [
            {
                "nome": f"Irmão{i} Jequitibá",
                "sexo": "M",
                "anos": a,
                "nota": "Mora na rua do Cedro.",
            }
            for i, a in enumerate(
                (
                    "nasceu entre 1900 e 1950",
                    "nasceu depois de 1900",
                    "nasceu entre 1880 e 1890",
                )
            )
        ]
        self.grava(
            pessoas={
                "pessoas": [
                    {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                    {
                        "pos": 2,
                        "nome": "Renato Jequitibá",
                        "nivel": "certo",
                        "anos": "1920 a 2001",
                        "irmaos": irmaos,
                    },
                ]
            }
        )
        _, d, _, _ = self.monta()
        self.assertEqual(
            [x["vivo"] for x in d["pessoas"][1]["irmaos"]], [True, True, False]
        )
        self.assertEqual(
            ["nota" in x for x in d["pessoas"][1]["irmaos"]],
            [False, False, True],
        )

    def familia_com_tios(self) -> None:
        self.grava(
            pessoas={
                "pessoas": [
                    {
                        "pos": 1,
                        "nome": "Clara Sabiá",
                        "sexo": "F",
                        "vivo": True,
                        "irmaos": [
                            {"nome": "Breno Sabiá", "sexo": "M", "vivo": True}
                        ],
                    },
                    {
                        "pos": 2,
                        "nome": "Renato Sabiá",
                        "sexo": "M",
                        "vivo": True,
                        "nasc": {"ano": 1955},
                        "irmaos": [
                            {
                                "nome": "Rita Curió",
                                "sexo": "F",
                                "anos": "nasceu em 1950",
                                "nota": "Mora na rua do Cedro.",
                                "filhos": [
                                    {"nome": "Iara Curió", "sexo": "F"}
                                ],
                            },
                            {
                                "nome": "Bento Sabiá",
                                "sexo": "M",
                                "anos": "1948 a 1999",
                                "nota": "Morava com Rita Curió.",
                                "lado": "pai",
                            },
                        ],
                    },
                ]
            }
        )

    def test_irmaos_de_quem_esta_vivo_aparecem(self) -> None:
        self.familia_com_tios()
        pagina, d, _, _ = self.monta()
        self.assertEqual(
            [x["nome"] for x in d["pessoas"][0]["irmaos"]], ["Breno Sabiá"]
        )
        rita, bento = d["pessoas"][1]["irmaos"]
        self.assertEqual(
            rita,
            {
                "nome": "Rita Curió",
                "sexo": "F",
                "nivel": "certo",
                "filhos": [{"nome": "Iara Curió", "sexo": "F", "vivo": True}],
                "vivo": True,
            },
        )
        self.assertEqual(
            (bento["vivo"], bento["anos"], bento["lado"]),
            (False, "1948 a 1999", "pai"),
        )
        self.assertNotIn("rua do Cedro", pagina)
        self.assertNotIn("nasc", d["pessoas"][1])

    def test_irmaos_de_quem_esta_vivo_sem_vivos_nao_vazam(self) -> None:
        self.familia_com_tios()
        _, d, _, _ = self.monta(sem_vivos=True)
        escrito = json.dumps(d, ensure_ascii=False)
        for nome in (
            "Clara",
            "Breno",
            "Renato",
            "Rita",
            "Curió",
            "Iara",
            "rua do Cedro",
        ):
            self.assertFalse(nome in escrito, nome)
        rita, bento = d["pessoas"][1]["irmaos"]
        self.assertEqual(
            (rita["nome"], rita["filhos"][0]["nome"]),
            (monta.ESCONDIDO, monta.ESCONDIDO),
        )
        self.assertEqual(
            (bento["nome"], bento["nota"]),
            ("Bento Sabiá", "Morava com uma pessoa viva."),
        )


class Descendentes(Base):
    """Cônjuge e filhos da pessoa da posição 1."""

    def grava_familia(self) -> None:
        self.grava(
            pessoas={
                "pessoas": [
                    {
                        "pos": 1,
                        "nome": "Clara Sabiá",
                        "sexo": "F",
                        "vivo": True,
                        "conjuge": [
                            {
                                "nome": "Otávio Curió",
                                "sexo": "M",
                                "vivo": True,
                                "nasc": "03/04/1980",
                            }
                        ],
                        "filhos": [
                            {
                                "nome": "Lia Curió",
                                "sexo": "F",
                                "vivo": True,
                                "nasc": "05/06/2012",
                            }
                        ],
                    }
                ]
            }
        )

    def test_entram_so_com_nome_e_sexo(self) -> None:
        self.grava_familia()
        pagina, d, _, _ = self.monta()
        eu = d["pessoas"][0]
        self.assertEqual(
            eu["conjuge"],
            [
                {
                    "nome": "Otávio Curió",
                    "sexo": "M",
                    "nivel": "certo",
                    "vivo": True,
                }
            ],
        )
        self.assertEqual(
            eu["filhos"],
            [
                {
                    "nome": "Lia Curió",
                    "sexo": "F",
                    "nivel": "certo",
                    "vivo": True,
                }
            ],
        )
        self.assertNotIn("05/06/2012", pagina)

    def test_sem_vivos_nao_vazam(self) -> None:
        self.grava_familia()
        _, d, _, _ = self.monta(sem_vivos=True)
        eu = d["pessoas"][0]
        self.assertEqual(
            [x["nome"] for x in eu["conjuge"] + eu["filhos"]],
            ["Pessoa viva", "Pessoa viva"],
        )
        self.assertNotIn("Curió", json.dumps(d, ensure_ascii=False))


class SemNomes(Base):
    def troca(
        self,
        texto: str,
        vivos: dict[str, str] | None = None,
        mortos: Iterable[str] = ("Otávio Jequitibá",),
        lugares: Iterable[str] = (),
    ) -> str:
        return monta.Esconde(
            vivos or {"Clara Sabiá Jequitibá": "F", "Renato Jequitibá": "M"},
            set(mortos),
            lugares,
        ).texto(texto)

    def test_textos(self) -> None:
        for antes, depois in {
            "A carta está com a Clara.": "A carta está com uma pessoa viva.",
            "A foto da Clara e do Renato.": (
                "A foto de uma pessoa viva e de uma pessoa viva."
            ),
            "Deu o livro a Renato.": "Deu o livro a uma pessoa viva.",
            "CLARA SABIA JEQUITIBA guardou.": "Pessoa viva guardou.",
            "Clara Jequitibá guardou.": "Pessoa viva guardou.",
            "Otávio Jequitibá morreu.": "Otávio Jequitibá morreu.",
            "A manhã estava clara.": "A manhã estava clara.",
            "Batizado em Santa Clara.": "Batizado em Santa Clara.",
        }.items():
            self.assertEqual(self.troca(antes), depois)

    def test_primeiro_nome_repetido_na_familia(self) -> None:
        e = {"vivos": {"Renato Jequitibá": "M"}, "mortos": ("Renato Curió",)}
        self.assertEqual(
            self.troca("Renato Curió e Renato Jequitibá.", **e),
            "Renato Curió e uma pessoa viva.",
        )
        self.assertEqual(
            self.troca("Renato era ferreiro.", **e), "Renato era ferreiro."
        )

    def test_recalcula_posicoes_depois_de_ocultar_nome(self) -> None:
        esc = monta.Esconde({"Clara Sabiá": "F", "Rita": "F"}, {"Rita Curió"})
        self.assertEqual(
            esc.texto("Clara Sabiá viu Rita Curió e Rita."),
            "Pessoa viva viu Rita Curió e uma pessoa viva.",
        )
        self.assertEqual(esc.trocas, 2)
        self.assertEqual(esc.texto("Rita Curió"), "Rita Curió")
        self.assertEqual(esc.trocas, 2)

    def test_conferencia_final_com_acento_espaco_e_prenome(self) -> None:
        esc = monta.Esconde({"Clara Sabiá": "F"}, {"Rita Curió"})
        self.assertEqual(esc.restos("CLARA   SABIA", False), ["Clara Sabiá"])
        self.assertEqual(esc.restos("CLARA", True), ["Clara"])
        self.assertEqual(esc.restos("Santa Clara e Rita Curió", True), [])

    def test_foto_de_papel_com_vivo_nao_entra(self) -> None:
        for n in ("a.png", "b.png"):
            (self.fotos / n).write_bytes(PNG)
        self.grava(
            pessoas={
                "pessoas": [
                    {
                        "pos": 1,
                        "nome": "Clara Sabiá",
                        "sexo": "F",
                        "vivo": True,
                    },
                    {
                        "pos": 2,
                        "nome": "Otávio Sabiá",
                        "nivel": "certo",
                        "anos": "1940 a 2001",
                    },
                ]
            },
            documentos={
                "documentos": [
                    {
                        "slug": "carta-de-clara",
                        "titulo": "Carta",
                        "tipo": "carta",
                        "foto": "a.png",
                        "link": "https://exemplo.test/clara",
                        "papeis": [
                            {"pos": 1, "papel": "quem escreveu"},
                            {"pos": 2, "papel": "quem recebeu"},
                        ],
                    },
                    {
                        "slug": "obito-otavio",
                        "titulo": "Óbito de Otávio",
                        "tipo": "óbito",
                        "foto": "b.png",
                        "papeis": [{"pos": 2, "papel": "o falecido"}],
                    },
                ]
            },
        )
        self.assertEqual(self.monta()[3]["fotos"], 2)
        pagina, d, avisos, conta = self.monta(True)
        self.assertEqual(conta["fotos"], 1)
        self.assertIsNone(d["documentos"][0]["foto"])
        self.assertIsNone(d["documentos"][0]["link"])
        self.assertIn(d["documentos"][1]["foto"], d["fotos"])
        self.assertNotIn("carta-de-clara", pagina)
        self.assertTrue(any("foto não entrou" in a for a in avisos))


class DadosRuins(Base):
    def test_pula_e_avisa(self) -> None:
        self.grava(
            pessoas={
                "pessoas": [
                    {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                    {"pos": 1, "nome": "Repetida"},
                    {"pos": "dois", "nome": "Sem posição"},
                    {"pos": 3},
                    "texto solto",
                    {
                        "pos": 4,
                        "nome": "Otávio Jequitibá",
                        "nivel": "inventado",
                        "anos": "1900 a 1950",
                        "fatos": [
                            {"ano": 1900},
                            {
                                "ano": "1901",
                                "texto": "Nasce.",
                                "lugar": "sem-ficha",
                                "docs": ["nao-existe"],
                            },
                        ],
                    },
                ]
            },
            documentos={
                "documentos": [
                    {
                        "slug": "bom",
                        "titulo": "Bom",
                        "link": "javascript:alert(1)",
                        "foto": "nao-tem.jpg",
                        "papeis": [{"pos": 99, "papel": "pai"}],
                    },
                    {"slug": "bom", "titulo": "Repetido"},
                    {"slug": "sem titulo"},
                    7,
                ]
            },
            lugares={
                "lugares": [{"slug": "x", "nome": "X", "lat": "dez", "lon": 1}]
            },
            historias={
                "historias": [
                    {
                        "slug": "h",
                        "titulo": "H",
                        "blocos": [
                            {"t": "p", "x": "Um [[some|papel]]."},
                            {"t": "cita"},
                            {"t": "dança"},
                            {"t": "cap"},
                        ],
                    },
                    {"slug": "vazia"},
                ]
            },
        )
        _, d, avisos, conta = self.monta()
        self.assertEqual([p["pos"] for p in d["pessoas"]], [1, 4])
        self.assertEqual([x["slug"] for x in d["documentos"]], ["bom"])
        self.assertIsNone(d["documentos"][0]["link"])
        self.assertIsNone(d["documentos"][0]["foto"])
        self.assertEqual((conta["lugares"], conta["historias"]), (0, 1))
        self.assertEqual(
            [b["t"] for b in d["historias"][0]["blocos"]], ["p", "cap"]
        )
        self.assertEqual(d["pessoas"][1]["nivel"], "familia")
        self.assertEqual(d["pessoas"][1]["fatos"][0]["ano"], 1901)
        tudo = "\n".join(avisos)
        for t in (
            "pessoa pulada",
            "item pulado",
            "nível desconhecido",
            "fato pulado",
            "documento pulado",
            "o link não começa com http",
            "foto não encontrada",
            "lugar pulado",
            "história pulada",
            "blocos pulados, de tipo desconhecido ou vazios: 2",
            "documento citado não existe: nao-existe",
            "documento citado não existe: some",
            "lugar sem ficha: sem-ficha",
            "posição que não existe: 99",
            "o filho dela ou dele (2)",
        ):
            self.assertIn(t, tudo)

    def test_json_quebrado(self) -> None:
        self.grava(
            pessoas={
                "pessoas": [{"pos": 1, "nome": "Clara Sabiá", "vivo": True}]
            }
        )
        (self.dados / "documentos.json").write_text(
            '{"documentos": [', "utf-8"
        )
        self.assertTrue(
            any(
                "documentos.json: não deu para ler" in a
                for a in self.monta()[2]
            )
        )

    def test_sem_pessoas_para_com_recado(self) -> None:
        self.dados.mkdir()
        with self.assertRaises(SystemExit):
            self.monta()
        self.grava(pessoas={"pessoas": [{"pos": 2, "nome": "Otávio"}]})
        with self.assertRaises(SystemExit):
            self.monta()

    def test_texto_nao_fecha_o_script(self) -> None:
        self.grava(
            pessoas={
                "pessoas": [
                    {
                        "pos": 1,
                        "nome": "Otávio </script><b>",
                        "anos": "1900 a 1950",
                        "nivel": "certo",
                    }
                ]
            },
            familia={"titulo": "A & <b>"},
        )
        pagina, d, _, _ = self.monta()
        self.assertEqual(d["pessoas"][0]["nome"], "Otávio </script><b>")
        self.assertIn("<title>A &amp; &lt;b&gt;", pagina)

    def test_sem_sips_avisa_e_segue(self) -> None:
        (self.fotos / "a.png").write_bytes(PNG)
        self.grava(
            pessoas={
                "pessoas": [{"pos": 1, "nome": "Clara Sabiá", "vivo": True}]
            },
            documentos={
                "documentos": [{"slug": "a", "titulo": "A", "foto": "a.png"}]
            },
        )
        with (
            patch.object(monta, "TETO", 1000),
            patch.object(monta.shutil, "which", return_value=None),
        ):
            _, d, avisos, _ = self.monta()
        self.assertEqual(len(d["fotos"]), 1)
        self.assertTrue(any("sips" in a for a in avisos))

    def test_implexo_herda_dados_e_recusa_ciclo(self) -> None:
        self.grava(
            pessoas={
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
                        "outros_nomes": ["Bento Jatubá"],
                    },
                    {
                        "pos": 6,
                        "nome": "Bento Jatobá",
                        "nivel": "provavel",
                        "mesmo_que": 4,
                        "passo": {"por_que": "Casamento da filha."},
                    },
                    {
                        "pos": 7,
                        "nome": "Ciclo Ruim",
                        "anos": "1870 a 1940",
                        "nivel": "familia",
                        "mesmo_que": 99,
                    },
                ]
            }
        )
        _, d, avisos, _ = self.monta()
        por_pos = {p["pos"]: p for p in d["pessoas"]}
        self.assertEqual(por_pos[6]["mesmo_que"], 4)
        self.assertEqual(por_pos[6]["anos"], "1870 a 1940")
        self.assertEqual(por_pos[6]["outros_nomes"], ["Bento Jatubá"])
        self.assertNotIn("mesmo_que", por_pos[7])
        self.assertTrue(
            any(
                "mesmo_que aponta para posição que não existe" in a
                for a in avisos
            )
        )

    def test_implexo_de_pessoa_viva_protege_as_duas_posicoes(self) -> None:
        self.grava(
            pessoas={
                "pessoas": [
                    {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                    {
                        "pos": 2,
                        "nome": "Renato Jequitibá",
                        "sexo": "M",
                        "vivo": True,
                    },
                    {"pos": 3, "nome": "Renato Jequitibá", "mesmo_que": 2},
                ]
            }
        )
        _, d, _, _ = self.monta(sem_vivos=True)
        self.assertEqual({p["nome"] for p in d["pessoas"]}, {"Pessoa viva"})

    def test_implexo_vivo_por_geracao_nao_vaza_primeiro_nome(self) -> None:
        # A1: canônica na geração 3 sem datas (tratada como viva) e ponteiro
        # na geração 4
        self.grava(
            pessoas={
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
                        "anos": "1870 a 1940",
                        "nivel": "provado",
                        "historia": ["Jurema contou isto em casa."],
                    },
                    {
                        "pos": 5,
                        "nome": "Jurema Curió",
                        "sexo": "F",
                        "nivel": "certo",
                    },
                    {
                        "pos": 6,
                        "nome": "Simão Ipê",
                        "anos": "1875 a 1945",
                        "nivel": "certo",
                    },
                    {
                        "pos": 12,
                        "nome": "Jurema Curió",
                        "mesmo_que": 5,
                        "nivel": "provavel",
                    },
                ]
            }
        )
        pagina, d, _, _ = self.monta(sem_vivos=True)
        self.assertNotIn("Jurema", pagina)
        por_pos = {p["pos"]: p for p in d["pessoas"]}
        self.assertTrue(por_pos[5]["vivo"])
        self.assertTrue(por_pos[12]["vivo"])
        self.assertEqual(
            por_pos[4]["historia"][0], "Pessoa viva contou isto em casa."
        )

    def test_implexo_inverso_ponteiro_vivo_esconde_canonica_em_geracao_alta(
        self,
    ) -> None:
        # A1 inverso: ponteiro vivo (ou em geração <= 3 sem datas) apontando
        # para canônica em geração >= 4 sem datas
        for vivo_flag in (True, False):
            ponteiro = {
                "pos": 5,
                "nome": "Jurema Curió",
                "mesmo_que": 12,
                "nivel": "certo",
            }
            if vivo_flag:
                ponteiro["vivo"] = True
            self.grava(
                pessoas={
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
                            "pos": 6,
                            "nome": "Simão Ipê",
                            "anos": "1875 a 1945",
                            "nivel": "certo",
                        },
                        {
                            "pos": 12,
                            "nome": "Jurema Curió",
                            "sexo": "F",
                            "nivel": "provavel",
                            "historia": ["Morou perto do rio."],
                        },
                        ponteiro,
                    ]
                }
            )
            pagina, d, _, _ = self.monta(sem_vivos=True)
            self.assertNotIn("Jurema", pagina)
            self.assertNotIn("Morou perto do rio", pagina)
            por_pos = {p["pos"]: p for p in d["pessoas"]}
            self.assertTrue(por_pos[5]["vivo"])
            self.assertTrue(por_pos[12]["vivo"])

    def test_implexo_canonica_com_morte_so_em_fatos_mantem_ponteiro_falecido(
        self,
    ) -> None:
        self.grava(
            pessoas={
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
                        "anos": "nasceu em 1940",
                        "nivel": "provado",
                        "fatos": [
                            {"ano": 2005, "texto": "Morre em Vila do Ipê."}
                        ],
                    },
                    {
                        "pos": 6,
                        "nome": "Bento Jatobá",
                        "mesmo_que": 4,
                        "nivel": "provavel",
                    },
                ]
            }
        )
        _, d, _, _ = self.monta()
        por_pos = {p["pos"]: p for p in d["pessoas"]}
        self.assertFalse(por_pos[4]["vivo"])
        self.assertFalse(por_pos[6]["vivo"])

    def test_canonica_viva_em_fora_ainda_protege_ponteiro(self) -> None:
        self.grava(
            familia={"fora": [5]},
            pessoas={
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
                        "pos": 5,
                        "nome": "Jurema Curió",
                        "sexo": "F",
                        "vivo": True,
                    },
                    {
                        "pos": 6,
                        "nome": "Simão Ipê",
                        "anos": "1875 a 1945",
                        "nivel": "certo",
                    },
                    {
                        "pos": 12,
                        "nome": "Jurema Curió",
                        "mesmo_que": 5,
                        "nivel": "provavel",
                    },
                ]
            },
        )
        pagina, d, _, _ = self.monta(sem_vivos=True)
        self.assertNotIn("Jurema", pagina)
        por_pos = {p["pos"]: p for p in d["pessoas"]}
        self.assertNotIn(5, por_pos)
        self.assertTrue(por_pos[12]["vivo"])

    def test_avisa_antepassado_acima_de_ponteiro(self) -> None:
        self.grava(
            pessoas={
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
                        "nome": "Pai Esquecido",
                        "anos": "1840 a 1910",
                        "nivel": "familia",
                    },
                ]
            }
        )
        _, _, avisos, _ = self.monta()
        self.assertTrue(
            any(
                "12: está acima de um ponteiro mesmo_que (posição 6)" in a
                for a in avisos
            )
        )

    def test_redimensionador_escolhe_fallback_e_ignora_convert_no_windows(
        self,
    ) -> None:
        # No Windows, System32\convert.exe é outro programa.
        for plataforma, programas, esperado in (
            ("linux", ("magick",), "magick"),
            ("linux", ("ffmpeg",), "ffmpeg"),
            ("linux", (), None),
            ("win32", ("convert", "ffmpeg"), "ffmpeg"),
        ):
            caminhos = {nome: f"/bin/{nome}" for nome in programas}
            with (
                self.subTest(plataforma=plataforma, programas=programas),
                patch.object(monta.sys, "platform", plataforma),
                patch.object(monta.shutil, "which", caminhos.get),
            ):
                self.assertEqual(monta.redimensionador(), esperado)

    def test_nao_avisa_fotos_encolhidas_quando_tamanho_nao_diminuiu(
        self,
    ) -> None:
        (self.fotos / "a.png").write_bytes(PNG)
        self.grava(
            pessoas={
                "pessoas": [{"pos": 1, "nome": "Clara Sabiá", "vivo": True}]
            },
            documentos={
                "documentos": [{"slug": "a", "titulo": "A", "foto": "a.png"}]
            },
        )
        imagens = {"a.png": "data:image/png;base64," + "A" * 400}
        with (
            patch.object(monta, "TETO", 1000),
            patch.object(monta, "redimensionador", return_value="ffmpeg"),
            patch.object(monta, "embute", return_value=imagens),
        ):
            _, _, avisos, _ = self.monta()
        self.assertFalse(any("fotos encolhidas" in a for a in avisos))
        self.assertTrue(any("não conseguiu diminuir" in a for a in avisos))


if __name__ == "__main__":
    unittest.main()
