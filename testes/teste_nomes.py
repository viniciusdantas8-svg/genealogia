"""Testa a busca por nomes e a organização de documentos."""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))
import arquivos
import nomes

RAIZ = Path(__file__).resolve().parent.parent

DADOS = RAIZ / "exemplo" / "arvore" / "dados"


def roda(modulo: ModuleType, *args: str | Path) -> str:
    saida, velho = io.StringIO(), sys.argv
    sys.argv = ["x", *map(str, args)]
    try:
        with contextlib.redirect_stdout(saida):
            modulo.main()
    except SystemExit as e:
        saida.write(str(e.code or ""))
    finally:
        sys.argv = velho
    return saida.getvalue()


class Base(unittest.TestCase):
    # typing.override só existe a partir do Python 3.12.
    def setUp(self) -> None:  # ty: ignore[missing-override-decorator]
        self.pasta = tempfile.TemporaryDirectory()
        self.casa = Path(self.pasta.name) / "minha-familia"
        self.casa.mkdir()
        self.lista = self.casa / "nomes.csv"
        self.addCleanup(self.pasta.cleanup)

    def nomes(self, *args: str | Path) -> str:
        return roda(nomes, *args, "--lista", self.lista)


class Lista(Base):
    def test_arvore_invalida_preserva_lista_existente(self) -> None:
        original = "nome;ano\nRita Curió;1871\n"
        self.lista.write_text(original, encoding="utf-8")
        for dados in (
            [],
            {"pessoas": "texto"},
            {"pessoas": [None]},
            {"pessoas": [{"pos": True, "nome": "Rita Curió"}]},
            {"pessoas": [{"pos": 0}]},
        ):
            with self.subTest(dados=dados):
                (self.casa / "pessoas.json").write_text(
                    json.dumps(dados), encoding="utf-8"
                )
                aviso = self.nomes("montar", self.casa)
                self.assertIn("Não foi possível ler a árvore", aviso)
                self.assertNotIn("Rita Curió", aviso)
                self.assertEqual(self.lista.read_text("utf-8"), original)

    def test_montar_nao_poe_vivo_nem_repete(self) -> None:
        self.nomes("montar", DADOS)
        antes = self.lista.read_text("utf-8-sig")
        for vivo in ("Clara", "Renato", "Lúcia"):
            self.assertNotIn(vivo, antes)
        self.assertIn("Olívia Embuia", antes)
        self.assertIn(
            "Sílvia Andiroba",
            antes,
            "sobrinha falecida em irmaos[].filhos deve entrar",
        )
        self.assertNotIn(
            "Marcos Andiroba",
            antes,
            "sobrinho vivo em irmaos[].filhos não deve entrar",
        )
        self.nomes("montar", DADOS)
        self.assertEqual(antes, self.lista.read_text("utf-8-sig"))

    def test_excel_virgula_cp1252_e_formula_em_nomes(self) -> None:
        self.nomes("anotar", "Bento Jatobá", "--quem", "=nota")
        cru = self.lista.read_text("utf-8-sig")
        self.assertIn("; =nota;", cru)
        virg = cru.replace(";", ",")
        self.lista.write_bytes(virg.encode("cp1252"))
        self.assertEqual(nomes.ler(self.lista)[0]["nome"], "Bento Jatobá")

    def test_sobrenome_de_casada_ignora_sufixo_filho(self) -> None:
        self.nomes(
            "anotar",
            "Rita Curió",
            "--sexo",
            "F",
            "--conjuge",
            "Bento Jatobá Filho",
        )
        p = nomes.Pessoa(nomes.ler(self.lista)[0])
        self.assertIn(["rita", "jatoba"], p.formas)
        self.assertNotIn(["rita", "filho"], p.formas)

    def test_montar_guarda_o_que_a_pessoa_escreveu(self) -> None:
        self.nomes("montar", DADOS)
        self.nomes("anotar", "Firmina Bem-te-vi", "--forma", "Firmina Bentevy")
        self.nomes(
            "anotar",
            "Tomé Imbuia",
            "--tipo",
            "ligado",
            "--quem",
            "testemunha em 1871",
        )
        self.nomes("montar", DADOS)
        depois = self.lista.read_text("utf-8-sig")
        self.assertIn("Firmina Bentevy", depois)
        self.assertIn("testemunha em 1871", depois)

    def test_completar_nascimento_com_obito_ja_anotado(self) -> None:
        self.nomes("anotar", "Rita Curió", "--morreu", "2010")
        self.nomes("anotar", "Rita Curió", "--nasceu", "1930")
        (pessoa,) = nomes.ler(self.lista)
        self.assertEqual(
            (pessoa["nasceu"], pessoa["morreu"]), ("1930", "2010")
        )

    def test_obito_nao_vale_para_homonimo_ou_nascimento_posterior(
        self,
    ) -> None:
        self.nomes("anotar", "Rita Curió", "--morreu", "2010")
        antes = self.lista.read_bytes()
        self.assertIn(
            "não entra",
            self.nomes("anotar", "Rita Curió", "--novo", "--nasceu", "1930"),
        )
        self.assertIn(
            "não entra", self.nomes("anotar", "Rita Curió", "--nasceu", "2012")
        )
        self.assertEqual(self.lista.read_bytes(), antes)

    def test_vivo_nao_entra_por_anotar(self) -> None:
        self.assertIn(
            "não entra",
            self.nomes(
                "anotar", "Bento Curió", "--nasceu", str(nomes.HOJE - 40)
            ),
        )
        self.assertFalse(self.lista.exists())

    def test_pai_e_filho_com_o_mesmo_nome(self) -> None:
        self.nomes("anotar", "Bento Jatobá", "--nasceu", "1840")
        self.nomes("anotar", "Bento Jatobá", "--nasceu", "1870", "--novo")
        self.assertEqual(len(nomes.ler(self.lista)), 2)
        self.assertIn(
            "mais de uma",
            self.nomes("anotar", "Bento Jatobá", "--forma", "Bento Jatubá"),
        )

    def test_avisa_datas_diferentes_sem_substituir(self) -> None:
        self.nomes(
            "anotar", "Bento Jatobá", "--nasceu", "1810", "--morreu", "1880"
        )
        aviso = self.nomes(
            "anotar", "Bento Jatobá", "--nasceu", "1811", "--morreu", "1881"
        )
        for valor in ("1810", "1811", "1880", "1881"):
            self.assertIn(valor, aviso)
        self.assertNotIn("Nada novo", aviso)
        (pessoa,) = nomes.ler(self.lista)
        self.assertEqual(
            (pessoa["nasceu"], pessoa["morreu"]), ("1810", "1880")
        )
        self.assertIn(
            "Nada novo",
            self.nomes("anotar", "Bento Jatobá", "--morreu", "1880"),
        )

    def test_avisa_data_mesmo_ao_completar_outro_campo(self) -> None:
        self.nomes("anotar", "Rita Curió", "--morreu", "1870")
        aviso = self.nomes(
            "anotar", "Rita Curió", "--morreu", "1871", "--lugar", "Vila Ipê"
        )
        self.assertIn("1871", aviso)
        (pessoa,) = nomes.ler(self.lista)
        self.assertEqual(
            (pessoa["morreu"], pessoa["lugares"]), ("1870", "Vila Ipê")
        )

    def test_anotar_concorrente_nao_perde_nomes(self) -> None:
        script = RAIZ / "ferramentas" / "nomes.py"
        procs = [
            subprocess.Popen(
                [
                    sys.executable,
                    str(script),
                    "anotar",
                    f"Pessoa{i} Jatobá",
                    "--nasceu",
                    "1850",
                    "--lista",
                    str(self.lista),
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            for i in range(8)
        ]
        for p in procs:
            _, err = p.communicate(timeout=20)
            self.assertEqual(p.returncode, 0, err)
        gravados = {x["nome"] for x in nomes.ler(self.lista)}
        self.assertEqual(len(gravados), 8)

    def test_sobrinho_antigo_sem_data_entra_e_mesmo_que_invalido_nao_some(
        self,
    ) -> None:
        dados = self.casa / "dados"
        dados.mkdir()
        (dados / "pessoas.json").write_text(
            json.dumps(
                {
                    "pessoas": [
                        {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                        {
                            "pos": 4,
                            "nome": "Avô Jequitibá",
                            "anos": "1900 a 1970",
                            "nivel": "certo",
                            "irmaos": [
                                {
                                    "nome": "Tio Recente",
                                    "anos": "1905 a 1980",
                                    "filhos": [{"nome": "Primo Sem Data"}],
                                }
                            ],
                        },
                        {
                            "pos": 16,
                            "nome": "Bento Jatobá",
                            "anos": "1700 a 1760",
                            "nivel": "provado",
                            "irmaos": [
                                {
                                    "nome": "Tio Antigo",
                                    "filhos": [{"nome": "Sobrinho Antigo"}],
                                }
                            ],
                        },
                        {
                            "pos": 17,
                            "nome": "Rita Curió",
                            "anos": "1705 a 1770",
                            "nivel": "provado",
                            "mesmo_que": 999,
                        },
                    ]
                },
                ensure_ascii=False,
            ),
            "utf-8",
        )
        self.nomes("montar", dados)
        presentes = {x["nome"] for x in nomes.ler(self.lista)}
        self.assertIn("Sobrinho Antigo", presentes)
        self.assertNotIn("Primo Sem Data", presentes)
        self.assertIn("Rita Curió", presentes)

    def test_da_arvore_protege_vivo_por_implexo_e_nao_descarta_ciclo(
        self,
    ) -> None:
        dados = self.casa / "dados_imp"
        dados.mkdir()
        (dados / "familia.json").write_text(json.dumps({"fora": [7]}), "utf-8")
        (dados / "pessoas.json").write_text(
            json.dumps(
                {
                    "pessoas": [
                        {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                        {"pos": 5, "nome": "Vanda Ipê", "mesmo_que": 10},
                        {
                            "pos": 6,
                            "nome": "Jurema Sabiá",
                            "vivo": True,
                            "mesmo_que": 9,
                        },
                        {"pos": 7, "nome": "Leda Aroeira", "vivo": True},
                        {"pos": 9, "nome": "Jurema Sabiá"},
                        {"pos": 10, "nome": "Vanda Ipê"},
                        {"pos": 12, "nome": "Leda Aroeira", "mesmo_que": 7},
                        {
                            "pos": 16,
                            "nome": "Ciclo Um Jatobá",
                            "anos": "1800 a 1870",
                            "mesmo_que": 18,
                        },
                        {
                            "pos": 18,
                            "nome": "Ciclo Dois Curió",
                            "anos": "1805 a 1875",
                            "mesmo_que": 16,
                        },
                    ]
                },
                ensure_ascii=False,
            ),
            "utf-8",
        )
        self.nomes("montar", dados)
        presentes = {x["nome"] for x in nomes.ler(self.lista)}
        for vivo in (
            "Clara Sabiá",
            "Jurema Sabiá",
            "Vanda Ipê",
            "Leda Aroeira",
        ):
            self.assertNotIn(vivo, presentes)
        self.assertIn("Ciclo Um Jatobá", presentes)
        self.assertIn("Ciclo Dois Curió", presentes)

    def test_da_arvore_protege_vivo_que_aponta_nos_dois_sentidos(self) -> None:
        dados = self.casa / "dados_volta"
        dados.mkdir()
        (dados / "pessoas.json").write_text(
            json.dumps(
                {
                    "pessoas": [
                        {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                        {
                            "pos": 4,
                            "nome": "Bento Jatobá",
                            "sexo": "M",
                            "anos": "1900 a 1970",
                            "pares": [
                                {
                                    "nome": "Dora Imbuia",
                                    "anos": "nasceu em 1950",
                                }
                            ],
                        },
                        {
                            "pos": 5,
                            "nome": "Vanda Ipê",
                            "vivo": True,
                            "mesmo_que": 9,
                        },
                        {
                            "pos": 9,
                            "nome": "Vanda Ipê",
                            "anos": "1890 a 1960",
                            "mesmo_que": 5,
                        },
                    ]
                },
                ensure_ascii=False,
            ),
            "utf-8",
        )
        self.nomes("montar", dados)
        texto = self.lista.read_text("utf-8")
        self.assertIn("Bento Jatobá", texto)
        self.assertNotIn("Vanda Ipê", texto)
        self.assertNotIn(
            "Dora Imbuia", texto
        )  # nasceu em 1950 e ninguém disse que morreu

    def test_da_arvore_protege_parente_que_pode_ter_nascido_ha_pouco(
        self,
    ) -> None:
        dados = self.casa / "dados_faixa"
        dados.mkdir()
        (dados / "pessoas.json").write_text(
            json.dumps(
                {
                    "pessoas": [
                        {"pos": 1, "nome": "Clara Sabiá", "vivo": True},
                        {
                            "pos": 2,
                            "nome": "Renato Jatobá",
                            "sexo": "M",
                            "anos": "1920 a 2001",
                            "irmaos": [
                                {
                                    "nome": "Olívia Jatobá",
                                    "anos": "nasceu entre 1900 e 1950",
                                },
                                {
                                    "nome": "Nadir Jatobá",
                                    "nasc": {
                                        "ano": 1900,
                                        "texto": "depois de 1900",
                                    },
                                },
                                {
                                    "nome": "Gaspar Jatobá",
                                    "anos": "nasceu entre 1880 e 1890",
                                },
                            ],
                        },
                    ]
                },
                ensure_ascii=False,
            ),
            "utf-8",
        )
        self.nomes("montar", dados)
        presentes = {x["nome"] for x in nomes.ler(self.lista)}
        self.assertEqual(
            {"Renato Jatobá", "Gaspar Jatobá"} & presentes,
            {"Renato Jatobá", "Gaspar Jatobá"},
        )
        self.assertFalse({"Olívia Jatobá", "Nadir Jatobá"} & presentes)

    def test_anos_do_resumo(self) -> None:
        for texto, esperado in {
            "1901 a 1980": (1901, 1980),
            "cerca de 1901 a 1980": (1901, 1980),
            "nasceu em 1901": (1901, None),
            "morreu em 1950": (None, 1950),
            "batizado em 1890": (1890, None),
            "citado em 1900": (None, None),
            "1901, morreu bebê": (1901, 1901),
            "nasceu em 1850, casou em 1875": (1850, None),
            "citada de 1860 a 1870": (None, None),
            "batizada em 1868, morreu em 1940": (1868, 1940),
            "": (None, None),
        }.items():
            self.assertEqual(nomes.anos_do_resumo(texto), esperado, texto)


class Grafias(unittest.TestCase):
    def test_troca_da_inicial_nao_perde_grafias(self) -> None:
        leitor = nomes.Leitor(
            {"elena", "helena", "pharia", "faria", "guerino", "xaria"}
            | {f"termo{i}" for i in range(300)}
        )
        for nome, variante in (
            ("elena", "helena"),
            ("helena", "elena"),
            ("faria", "pharia"),
            ("querino", "guerino"),
        ):
            with self.subTest(nome=nome):
                formas = leitor.formas(nome)
                self.assertEqual(formas[variante], 1)
                self.assertNotIn("xaria", formas)

    def test_erro_na_primeira_letra_ainda_e_pista_fraca(self) -> None:
        leitor = nomes.Leitor({"xequitiba", "xxquitiba"})
        self.assertEqual(leitor.formas("jequitiba"), {"xequitiba": 2})


class Aparece(Base):
    # typing.override só existe a partir do Python 3.12.
    def setUp(self) -> None:  # ty: ignore[missing-override-decorator]
        super().setUp()
        self.nomes("montar", DADOS)

    def partes(
        self, texto: str, *args: str | Path, nome: str = "papel.txt"
    ) -> dict[str, str]:
        p = self.casa / nome
        p.write_text(texto, "utf-8")
        partes: dict[str, str] = {}
        saida, atual = self.nomes("texto", p, *args), ""
        for linha in saida.split("\n"):
            if linha[:1].isupper():
                atual = linha.split(",")[0].split(" (")[0]
            partes[atual] = partes.get(atual, "") + linha + "\n"
        return partes

    def test_avisa_quem_nao_foi_procurado(self) -> None:
        p = self.partes(
            (
                "recebi em matrimonio a Gaspar Jatubá e "
                "Carolina de tal, filha de Thomé Cambuci. "
                "Testemunhas M.el\nJiquitibá, casado, e o "
                "Alferes Raul Jatobá."
            ),
            "--procurava",
            "Gaspar Jatobá",
            nome="1901_casamento_x.txt",
        )
        self.assertIn("Gaspar Jatobá", p["QUEM VOCÊ PROCURAVA"])
        self.assertIn("Manuel Jequitibá", p["APARECEU SEM VOCÊ PROCURAR"])
        self.assertIn("Carolina Cambuci", p["APARECEU SEM VOCÊ PROCURAR"])
        self.assertIn("Thome Cambuci", p["SOBRENOME DA FAMÍLIA"])
        self.assertIn("Raul Jatobá", p["JÁ VISTO"])
        self.assertNotIn("Raul Jatobá", p["APARECEU SEM VOCÊ PROCURAR"])

    def test_filho_de_nao_vira_nome(self) -> None:
        p = self.partes(
            "Gaspar, filho de Bento Aroeira, e Manuel, "
            "morador com Simão Jatobá."
        )
        self.assertNotIn("Gaspar Jatobá,", p.get("QUEM DA LISTA APARECE", ""))
        self.assertNotIn(
            "Manuel Jequitibá,", p.get("QUEM DA LISTA APARECE", "")
        )

    def test_nome_de_casada_e_indice_invertido(self) -> None:
        self.assertIn(
            "Firmina Bem-te-vi",
            self.partes("faleceu Firmina Jequitibá, viuva")[
                "QUEM DA LISTA APARECE"
            ],
        )
        self.assertIn(
            "Benedita Jatobá",
            self.partes("Jatobá, Benedicta, 1920")["QUEM DA LISTA APARECE"],
        )

    def test_sobrenome_abreviado(self) -> None:
        gente = {
            "Simão Magalhães": "Mag.es",
            "Ana Nogueira": "Nogr.ª",
            "Gaspar Medeiros": "Med.os",
            "Clara Vasconcelos": "Vasc.los",
            "Bento Carvalho": "Carv.º",
            "Tomé Guimarães": "Guim.es",
        }
        for nome, papel in gente.items():
            primeiro = nome.split()[0]
            pessoa = nomes.Pessoa(nomes.linha(nome))
            achados, _ = nomes.procurar(
                [(1, f"Testemunhas {primeiro} de {papel} e outros.")], [pessoa]
            )
            self.assertEqual(
                [a["escrito"] for a in achados[id(pessoa)]],
                [nomes.sem_acento(f"{primeiro} de {papel}")],
                nome,
            )
        # letra que não existe no nome, fim diferente ou começo curto
        # demais: não é
        for papel in ("Nogt.ª", "Nogr.º", "No.ª"):
            self.assertFalse(
                nomes.abrevia(nomes.limpo(papel), "nogueira"), papel
            )

    def test_abreviacao_em_minuscula_nao_e_sobrenome(self) -> None:
        for nome, texto in (
            ("Rita Moraes", "Madrinha Rita Curió mor.es nesta villa."),
            ("Bento Natal", "Bento Jatobá nat.al do Cedro."),
            ("Bento Moraes", "Gaspar e Rita mor.es, Bento Jatobá e outros."),
        ):
            pessoa = nomes.Pessoa(nomes.linha(nome))
            self.assertEqual(
                nomes.procurar([(1, texto)], [pessoa])[0][id(pessoa)], [], nome
            )

    def test_abreviacao_de_sobrenome_comum_nao_vira_o_raro(self) -> None:
        leitor = nomes.Leitor({"ferr.a"})
        self.assertEqual(
            (leitor.formas("ferreira"), leitor.formas("ferrara")),
            ({"ferr.a": 1}, {"ferr.a": 2}),
        )

    def test_ano(self) -> None:
        self.assertIn(
            "Olívia Imbuia",
            self.partes("a madrinha Olivia Embuia", "--ano", "1880")[
                "O ANO NÃO DEIXA"
            ],
        )
        self.assertIn(
            "era criança",
            self.partes("a madrinha Olivia Embuia", "--ano", "1905")[
                "QUEM DA LISTA APARECE"
            ],
        )
        # sem o ano do papel, vale o que está escrito na página
        p = self.partes("inventario de 1790, herdeira Olivia Embuia")
        self.assertNotIn("QUEM DA LISTA APARECE", p)
        self.assertIn(
            "Olivia Embuia", p["SOBRENOME DA FAMÍLIA"]
        )  # pode ser uma antepassada

    def test_tabela_diz_a_linha(self) -> None:
        self.assertIn(
            "linha 2",
            self.partes("nome\tano\nGASPAR JATOBA\t1920\n", nome="indice.tsv")[
                "QUEM DA LISTA APARECE"
            ],
        )

    def test_nome_novo_nos_papeis_antigos(self) -> None:
        (self.casa / "velho.txt").write_text("testemunha Tomé Imbuia", "utf-8")
        self.nomes("anotar", "Tomé Imbuia")
        self.assertIn(
            "velho.txt", self.nomes("texto", self.casa, "--so", "Tomé Imbuia")
        )

    def test_quem(self) -> None:
        self.assertIn(
            "Pode ser:\n  Manuel Jequitibá",
            self.nomes("quem", "M.el Gequitibá", "--ano", "1900"),
        )
        self.assertIn(
            "outro primeiro nome", self.nomes("quem", "Tomé Cambuci")
        )
        self.assertIn(
            "Ninguém parecido", self.nomes("quem", "Honório Gameleira")
        )

    def test_formas(self) -> None:
        s = self.nomes("formas", "Manuel Jequitibá")
        for x in ("M.el", "Gequitiba", "Inácio Jequitibá"):
            self.assertIn(x, s)

    def test_prenome_com_grafia_antiga(self) -> None:
        for hoje, antiga in (
            ("Inês", "Ignez"),
            ("Madalena", "Magdalena"),
            ("Raquel", "Rachel"),
            ("Escolástica", "Escholastica"),
            ("Bárbara", "Barbora"),
            ("Ezequiel", "Ezechiel"),
            ("Petronilha", "Petronilla"),
            ("Hermenegildo", "Ermenegildo"),
            ("Ildefonso", "Idelfonso"),
        ):
            self.nomes("anotar", f"{hoje} Gameleira")
            self.assertIn(
                f"{hoje} Gameleira",
                self.partes(f"compareceu {antiga} Gameleira").get(
                    "QUEM DA LISTA APARECE", ""
                ),
                antiga,
            )

    def test_joao_nao_e_joana(self) -> None:
        self.nomes("anotar", "Joana Gameleira")
        self.assertNotIn(
            "Joana Gameleira",
            self.partes("compareceu João Gameleira").get(
                "QUEM DA LISTA APARECE", ""
            ),
        )

    def test_benedito_abreviado_e_benedita_separados(self) -> None:
        self.nomes("anotar", "Benedito Gameleira")
        for antiga in ("Bened.º", "Bened.to", "Benedicto"):
            self.assertIn(
                "Benedito Gameleira",
                self.partes(f"compareceu {antiga} Gameleira").get(
                    "QUEM DA LISTA APARECE", ""
                ),
                antiga,
            )
        self.assertNotIn(
            "Benedito Gameleira",
            self.partes("compareceu Bened.ª Gameleira").get(
                "QUEM DA LISTA APARECE", ""
            ),
        )


class Arquivos(Base):
    def arquivos(self, *args: str | Path) -> str:
        return roda(arquivos, *args, "--casa", self.casa)

    # typing.override só existe a partir do Python 3.12.
    def setUp(self) -> None:  # ty: ignore[missing-override-decorator]
        super().setUp()
        self.entrada = self.casa / "entrada"
        self.entrada.mkdir()
        self.foto = self.entrada / "IMG_1.jpg"
        self.foto.write_bytes(b"um")
        self.foto.with_suffix(".txt").write_text("Bento", "utf-8")

    def guarda(self, arquivo: str | Path, ano: str = "1871") -> str:
        return self.arquivos(
            "guardar",
            arquivo,
            "--ano",
            ano,
            "--tipo",
            "casamento",
            "--de",
            "Bento Jatobá",
            "--de",
            "Rita Curió",
            "--resumo",
            "Casam",
        )

    def test_guarda_com_texto_e_indice(self) -> None:
        self.guarda(self.foto)
        novo = self.casa / "evidencias" / "1871_casamento_bento-jatoba.jpg"
        self.assertEqual(novo.read_bytes(), b"um")
        self.assertTrue(novo.with_suffix(".txt").exists())
        self.assertFalse(self.foto.exists())
        self.assertIn("1871_casamento", self.arquivos("achar", "Ritta Curio"))
        self.assertIn("Tudo no lugar", self.arquivos("ver"))

    def test_nunca_escreve_por_cima(self) -> None:
        self.guarda(self.foto)
        outra = self.entrada / "IMG_2.jpg"
        outra.write_bytes(b"dois")
        self.guarda(outra)
        self.assertEqual(
            (
                self.casa / "evidencias" / "1871_casamento_bento-jatoba.jpg"
            ).read_bytes(),
            b"um",
        )
        self.assertEqual(
            (
                self.casa / "evidencias" / "1871_casamento_bento-jatoba_2.jpg"
            ).read_bytes(),
            b"dois",
        )

    def test_repetido_fica_onde_esta(self) -> None:
        self.guarda(self.foto)
        copia = self.entrada / "IMG_1 (1).jpg"
        copia.write_bytes(b"um")
        self.assertIn("já está guardado", self.guarda(copia))
        self.assertTrue(copia.exists())
        self.assertIn("REPETIDOS", self.arquivos("ver"))
        # Mesmo se tentar guardar em outra pasta (fotos vs evidencias),
        # barra duplicata
        self.assertIn(
            "já está guardado",
            self.arquivos(
                "guardar",
                copia,
                "--ano",
                "1871",
                "--tipo",
                "foto",
                "--de",
                "Bento Jatobá",
            ),
        )

    def test_de_fora_so_copia(self) -> None:
        fora = Path(self.pasta.name) / "baixado.jpg"
        fora.write_bytes(b"tres")
        self.assertIn("Copiei", self.guarda(fora))
        self.assertTrue(fora.exists())

    def test_avisa_quando_o_nome_antigo_esta_citado(self) -> None:
        self.guarda(self.foto)
        (self.casa / "proposta.md").write_text(
            "veja 1871_casamento_bento-jatoba.jpg", "utf-8"
        )
        self.assertIn(
            "proposta.md",
            self.guarda(
                self.casa / "evidencias" / "1871_casamento_bento-jatoba.jpg",
                "1872",
            ),
        )

    def test_ano_errado(self) -> None:
        self.assertIn("quatro números", self.guarda(self.foto, "71"))
        self.assertTrue(self.foto.exists())


if __name__ == "__main__":
    unittest.main()
