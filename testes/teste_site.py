import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "ferramentas" / "site"), str(RAIZ / "ferramentas")]
import arquivos  # noqa: E402
import buscas  # noqa: E402
import faltam  # noqa: E402
import monta_site  # noqa: E402
import nomes  # noqa: E402
import reune  # noqa: E402
import tabela_csv  # noqa: E402

EXEMPLO = RAIZ / "exemplo"
VIVOS = ("Clara", "Renato", "Lúcia")


def dados(html):
    return json.loads(re.search(r'<script type="application/json" id="dados">(.*?)</script>', html, re.S)[1])


class Base(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.casa = Path(pasta.name) / "minha-familia"
        self.casa.mkdir()

    def exemplo(self):
        shutil.copytree(EXEMPLO, self.casa, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.html"))

    def tabela(self, modulo, *linhas):
        """Grava nomes.csv, arquivos.csv ou buscas.csv na pasta de teste."""
        tabela_csv.gravar(self.casa / f"{modulo.__name__}.csv", [{**dict.fromkeys(modulo.COLUNAS, ""), **x} for x in linhas], modulo.COLUNAS)

    def arvore(self, *pessoas, documentos=(), **familia):
        d = self.casa / "arvore" / "dados"
        d.mkdir(parents=True, exist_ok=True)
        for nome, x in (("pessoas", {"pessoas": pessoas}), ("documentos", {"documentos": documentos}), ("familia", familia)):
            (d / f"{nome}.json").write_text(json.dumps(x), "utf-8")

    def monta(self, *op):
        """Roda o programa e devolve (dados que foram para o site, a página, o que apareceu na tela)."""
        tela, arq = io.StringIO(), self.casa / "pagina.html"
        with contextlib.redirect_stdout(tela):
            monta_site.main(["--casa", str(self.casa), "--saida", str(arq), *op])
        html = arq.read_text("utf-8")
        return dados(html), html, tela.getvalue()

    def pessoa(self, d, nome):
        achadas = [p for p in d["pessoas"] if p["nome"] == nome and not p.get("mesmo_que")]
        self.assertEqual(len(achadas), 1, f"{nome} aparece {len(achadas)} vezes")
        return achadas[0]


class Junta(Base):
    def test_a_mesma_pessoa_na_arvore_e_na_lista_e_uma_so(self):
        self.exemplo()
        d, _, _ = self.monta()
        manuel = self.pessoa(d, "Manuel Jequitibá")
        self.assertEqual(manuel["id"], "16")
        self.assertIn("Manoel Jiquitibá", manuel["outros_nomes"], "a grafia da lista entra na ficha")
        tome = self.pessoa(d, "Tomé Cambuci")  # só está na lista
        self.assertEqual((tome["tipo"], tome["nasc"]), ("familia", {"ano": 1850, "texto": "cerca de 1850"}))
        # anotado à mão, sem dizer que é o da árvore
        self.tabela(nomes, {"nome": "Manuel Jequitibá", "outras_formas": "Maneco Jequitibá", "nasceu": "c1868"})
        self.assertIn("Maneco Jequitibá", self.pessoa(self.monta()[0], "Manuel Jequitibá")["outros_nomes"])

    def test_o_mesmo_lugar_escrito_de_outro_jeito_e_um_so(self):
        self.exemplo()
        da_arvore = {x["nome"]: x for x in json.loads((EXEMPLO / "arvore" / "dados" / "lugares.json").read_text("utf-8"))["lugares"]}
        d, _, _ = self.monta()
        for nome in ("Ouro Preto", "Guimarães"):  # a lista e o diário dizem "Ouro Preto" e "Guimarães, Portugal"
            achados = [x for x in d["lugares"] if x["nome"] == nome]
            self.assertEqual([(x["lat"], x["lon"]) for x in achados], [(da_arvore[nome]["lat"], da_arvore[nome]["lon"])], nome)

    def test_o_mesmo_papel_no_indice_e_na_arvore_e_um_so(self):
        self.exemplo()
        papeis = [p for p in self.monta()[0]["papeis"] if p.get("ano") == 1868]
        self.assertEqual(len(papeis), 1)
        self.assertEqual((papeis[0]["slug"], papeis[0]["guardado"]), ("batismo-1868-manuel", "2026-12-08"))

    def test_papel_so_do_indice_leva_o_texto_que_esta_ao_lado(self):
        self.exemplo()
        d, _, _ = self.monta()
        obito = next(p for p in d["papeis"] if p.get("ano") == 1941)
        self.assertIn("sessenta e quatro anos", obito["transcricao"])
        self.assertEqual(obito["papeis"], [{"nome": "Eulália Pitanga", "id": self.pessoa(d, "Eulália Pitanga")["id"]}])

    def test_dois_com_o_mesmo_nome_nao_se_misturam(self):
        self.tabela(nomes, {"nome": "João Ipê", "nasceu": "1800", "morreu": "1850", "pais": "Tomé Ipê"}, {"nome": "João Ipê", "nasceu": "1880", "morreu": "1950", "pais": "Bento Ipê"})
        self.tabela(arquivos, {"arquivo": "a.jpg", "ano": "1890", "tipo": "carta", "pessoas": "João Ipê"}, {"arquivo": "b.jpg", "ano": "1940", "tipo": "carta", "pessoas": "João Ipê"})
        d, _, _ = self.monta()
        velho, novo = sorted(d["pessoas"], key=lambda p: p["nasc"]["ano"])
        self.assertNotEqual(velho["id"], novo["id"])
        self.assertEqual([p["papeis"][0].get("id") for p in d["papeis"]], [None, novo["id"]], "em 1890 podia ser qualquer um dos dois; em 1940, só o mais novo")

    def test_retrato_de_uma_pessoa_vira_a_foto_dela(self):
        self.tabela(nomes, {"nome": "Bento Jatobá", "nasceu": "1870"}, {"nome": "Rita Curió", "nasceu": "1872", "morreu": "1940"})
        for nome in ("a.png", "b.png"):
            (self.casa / nome).write_bytes(b"foto")
        self.tabela(arquivos, {"arquivo": "a.png", "ano": "1900", "tipo": "retrato", "pessoas": "Bento Jatobá"}, {"arquivo": "b.png", "ano": "1901", "tipo": "retrato", "pessoas": "Rita Curió|Bento Jatobá"})
        d, _, _ = self.monta()
        self.assertEqual([self.pessoa(d, n).get("retrato") for n in ("Bento Jatobá", "Rita Curió")], ["a.png", None], "foto de dois não diz quem é quem")

    def test_so_com_a_lista_de_nomes_ja_ha_site(self):
        self.tabela(nomes, {"nome": "Bento Jatobá", "nasceu": "1870", "tipo": "família", "pais": "Simão Jatobá", "lugares": "Vila do Ipê, MG|,|?"},
                    {"nome": "Simão Jatobá", "nasceu": "c1840", "tipo": "família"})
        d, _, tela = self.monta()
        self.assertFalse(d["familia"]["arvore"])
        self.assertEqual(self.pessoa(d, "Bento Jatobá")["pais"], [{"nome": "Simão Jatobá", "id": self.pessoa(d, "Simão Jatobá")["id"]}])
        self.assertEqual([(x["nome"], x["aprox"]) for x in d["lugares"]], [("Vila do Ipê", True)], "lugar que não é município fica no meio do estado; vírgula solta não é lugar")
        self.assertNotIn("--sem-vivos", tela, "sem árvore não há versão sem os vivos para oferecer")

    def test_pasta_vazia_diz_por_onde_comecar(self):
        with self.assertRaises(SystemExit) as parou:
            self.monta()
        self.assertIn("nomes dos seus avós", str(parou.exception))
        self.assertEqual(list(self.casa.iterdir()), [])

    def test_so_le_a_pasta(self):
        self.exemplo()
        antes = {f: f.read_bytes() for f in self.casa.rglob("*") if f.is_file()}
        self.monta()
        self.assertEqual(antes, {f: f.read_bytes() for f in self.casa.rglob("*") if f.is_file() and f.suffix != ".html"})

    def test_ano_escrito_de_varios_jeitos(self):
        for texto, certo in (("1868", {"ano": 1868, "texto": "1868"}), ("c. 1850", {"ano": 1850, "texto": "cerca de 1850"}), ("c1850", {"ano": 1850, "texto": "cerca de 1850"}),
                             ("1850?", {"ano": 1850, "texto": "cerca de 1850"}), ("antes de 1907", {"ano": 1907, "texto": "antes de 1907"}), ("12/11/1899", {"ano": 1899, "texto": "12/11/1899"}), ("", {})):
            self.assertEqual(reune.quando(texto), certo, texto)


class Pesquisa(Base):
    def busca(self, onde, **x):
        return {"dia": "2026-12-20", "onde": onde, "procurei": "Bento Jatobá", "como": "imagem", "li": "tudo", **x}

    def test_estado_de_cada_busca(self):
        self.tabela(nomes, {"nome": "Bento Jatobá", "nasceu": "1870"})
        self.tabela(buscas, self.busca("Livro 1", resultado="achei o batismo"), self.busca("Livro 2", resultado="não achei"),
                    self.busca("Livro 3", resultado="não achei", falta="imagens 91 a 188"), self.busca("Livro 4", resultado="o site estava fora do ar"),
                    self.busca("Índice 5", resultado="nada", como="índice", li=""))
        d, _, _ = self.monta()
        self.assertEqual({b["onde"]: b["estado"] for b in d["buscas"]}, {"Livro 1": "achou", "Livro 2": "zero", "Livro 3": "metade", "Livro 4": "metade", "Índice 5": "metade"})

    def test_o_que_falta_vem_do_faltam(self):
        self.tabela(nomes, {"nome": "Bento Jatobá", "nasceu": "1870", "morreu": "1931", "lugares": "Recife, PE"})
        so_lista = self.monta()[0]["falta"]
        self.assertTrue(so_lista["itens"])
        self.assertTrue(all("Bento Jatobá" in i["titulo"] and i["quando"] and not i.get("id") for i in so_lista["itens"]), so_lista["itens"])
        self.exemplo()
        falta = self.monta()[0]["falta"]
        self.assertEqual([i["titulo"] for i in falta["itens"]], [i["titulo"] for i in faltam.da_arvore(EXEMPLO / "arvore" / "dados", arquivos.ler(EXEMPLO), buscas.ler(EXEMPLO / "buscas.csv"))["papeis"]])
        self.assertIn("16", falta["papeis"], "a tabela de quem já tem cada papel")

    def test_cidade_do_brasil_ganha_o_ponto_certo(self):
        self.tabela(nomes, {"nome": "Bento Jatobá", "nasceu": "1870", "lugares": "Recife, PE"})
        ponto = self.monta()[0]["lugares"][0]
        self.assertEqual((ponto["nome"], ponto["regiao"], ponto.get("aprox")), ("Recife", "Pernambuco", None))
        self.assertTrue(-8.3 < ponto["lat"] < -7.9 and -35.1 < ponto["lon"] < -34.8, ponto)


class Privacidade(Base):
    def test_de_quem_esta_vivo_so_nome_e_sexo(self):
        self.exemplo()
        vivos = [p for p in self.monta()[0]["pessoas"] if p["vivo"]]
        self.assertEqual({p["nome"].split()[0] for p in vivos}, set(VIVOS))
        for p in vivos:
            self.assertFalse(set(p) & {"nasc", "morte", "fatos", "historia", "nota", "lugares", "codigo", "passo"}, p)

    def test_quem_pode_estar_vivo_na_lista_fica_de_fora(self):
        vivas = {"Rita Curió": "1980", "Nair Ipê": "c1950", "Zulmira Sabiá": "entre 1900 e 1950", "Ondina Jatobá": "1900-1950", "Iara Imbuia": "05/1900 a 06/1950"}
        self.tabela(nomes, {"nome": "Bento Jatobá", "nasceu": "1870"}, {"nome": "Elias Curió", "nasceu": "1868, registro de 1938"}, *({"nome": n, "nasceu": ano} for n, ano in vivas.items()))
        self.tabela(arquivos, {"arquivo": "evidencias/rita.jpg", "ano": "1980", "tipo": "nascimento", "pessoas": "Rita Curió", "resumo": "Tem o endereço."})
        d, html, tela = self.monta()
        self.assertEqual({p["nome"] for p in d["pessoas"]}, {"Bento Jatobá", "Elias Curió"})
        self.assertEqual([x for x in (*vivas, "Tem o endereço") if x in html], [])
        self.assertIn("5 pessoas da lista de nomes podem estar vivas", tela)

    def test_sem_o_obito_na_lista_vale_o_da_arvore(self):
        self.arvore({"pos": 1, "nome": "Rosa Jatobá", "nasc": {"ano": 1930}, "morte": {"ano": 2001}})
        self.tabela(nomes, {"nome": "Rosa Jatobá", "nasceu": "1930"})
        self.tabela(arquivos, {"arquivo": "evidencias/rosa.jpg", "ano": "1930", "tipo": "nascimento", "pessoas": "Rosa Jatobá"})
        d, _, tela = self.monta()
        self.assertEqual([p["papeis"][0] for p in d["papeis"]], [{"nome": "Rosa Jatobá", "id": "1"}])
        self.assertNotIn("estar viva", tela)

    def test_avo_e_neto_com_o_mesmo_nome(self):
        self.exemplo()
        self.tabela(nomes, {"nome": "Renato Jequitibá", "nasceu": "1840", "morreu": "1899", "quem_e": "o bisavô"})
        self.tabela(arquivos, {"arquivo": "evidencias/a.jpg", "ano": "1862", "tipo": "casamento", "pessoas": "Renato Jequitibá"},
                    {"arquivo": "evidencias/b.jpg", "ano": "1962", "tipo": "casamento", "pessoas": "Renato Jequitibá"})
        d, _, _ = self.monta()
        neto, bisavo = sorted((p for p in d["pessoas"] if p["nome"] == "Renato Jequitibá"), key=lambda p: not p["vivo"])
        self.assertEqual((neto["vivo"], bisavo["vivo"], bisavo["quem"]), (True, False, "o bisavô"))
        dele = [p for p in d["papeis"] if "Renato Jequitibá" in [x.get("nome") for x in p["papeis"]]]
        self.assertEqual([(p["ano"], p["papeis"][0].get("id")) for p in dele], [(1862, bisavo["id"])], "o papel antigo é do bisavô, e o novo fica de fora")

    def test_nome_de_quem_esta_vivo_na_arvore_sai_da_lista(self):
        self.exemplo()
        self.tabela(nomes, {"nome": "Renato Jequitibá", "nasceu": "1900", "quem_e": "anotado com o ano errado"})
        self.assertNotIn("ano errado", self.monta()[1])

    def test_papel_de_quem_esta_vivo_fica_de_fora(self):
        self.exemplo()
        self.tabela(arquivos, {"arquivo": "evidencias/1985.jpg", "ano": "1985", "tipo": "nascimento", "pessoas": "Clara Sabiá Jequitibá", "resumo": "Registro com endereço."},
                    {"arquivo": "evidencias/1951.jpg", "ano": "1951", "tipo": "escritura", "pessoas": "Manuel Jequitibá | Clara Sabiá Jequitibá"})
        d, html, tela = self.monta()
        self.assertNotIn("Registro com endereço", html)
        self.assertIn("1 papel pode ser de gente viva", tela)
        escritura = next(p for p in d["papeis"] if p.get("tipo") == "escritura" and p["ano"] == 1951)
        self.assertEqual([x["nome"] for x in escritura["papeis"]], ["Manuel Jequitibá"], "no papel de outra pessoa, o nome de quem está vivo sai")

    def test_versao_sem_os_vivos(self):
        self.exemplo()
        d, html, _ = self.monta("--sem-vivos")
        for nome in VIVOS:
            self.assertNotIn(nome, html)
        self.assertIn("Pessoa viva", html)
        self.assertEqual((d["buscas"], d["familia"]["arvore"]), ([], ""), "nem o diário, nem endereço de arquivo deste computador")
        self.assertFalse([p for p in d["papeis"] if p.get("arquivo") or p.get("abre")])
        self.assertFalse((self.casa / "arvore" / "arvore.html").exists())

    def test_sem_os_vivos_nem_em_quem_so_foi_citado(self):
        self.arvore({"pos": 1, "nome": "Caetana Ipê", "vivo": True}, documentos=[{"slug": "carta-1900", "titulo": "Carta guardada por Caetana Ipê", "tipo": "carta", "ano": 1900, "papeis": [{"nome": "Bento Curió", "papel": "quem escreveu"}]}])
        self.assertEqual(self.pessoa(self.monta()[0], "Bento Curió")["quem"], "quem escreveu, Carta guardada por Caetana Ipê")
        d, html, _ = self.monta("--sem-vivos")
        self.assertEqual(self.pessoa(d, "Bento Curió")["quem"], "quem escreveu, Carta guardada por uma pessoa viva")
        self.assertNotIn("Caetana", html)

    def test_sem_os_vivos_precisa_da_arvore(self):
        self.tabela(nomes, {"nome": "Bento Jatobá", "nasceu": "1870"})
        with self.assertRaises(SystemExit) as parou:
            self.monta("--sem-vivos")
        self.assertIn("ainda não há árvore", str(parou.exception))

    def test_nao_abre_arquivo_de_fora_da_pasta(self):
        (self.casa.parent / "segredo.txt").write_text("nada de ler isto", "utf-8")
        self.tabela(nomes, {"nome": "Bento Jatobá", "nasceu": "1870"})
        self.tabela(arquivos, {"arquivo": "../segredo.txt", "ano": "1890", "tipo": "carta", "pessoas": "Bento Jatobá"})
        _, html, tela = self.monta()
        self.assertNotIn("nada de ler isto", html)
        self.assertIn("não está na pasta", tela)


class Pagina(Base):
    def test_texto_da_familia_nao_vira_codigo(self):
        mal = "</script><script>alert(1)</script><!--"
        self.tabela(nomes, {"nome": f"Bento {mal}", "nasceu": "1870"})
        d, html, _ = self.monta()
        self.assertNotIn("alert(1)</script>", html)
        self.assertIn("alert(1)", d["pessoas"][0]["nome"])
        self.arvore({"pos": 1, "nome": "Ana Ipê", "vivo": True}, titulo=f"Família {mal}")
        self.assertNotIn("alert(1)</script>", self.monta()[1])

    def test_so_link_da_internet_vira_link(self):
        self.tabela(nomes, {"nome": "Bento Jatobá", "nasceu": "1870"})
        self.tabela(arquivos, {"arquivo": "a.jpg", "ano": "1890", "tipo": "carta", "link": "javascript:alert(1)"}, {"arquivo": "b.jpg", "ano": "1891", "tipo": "carta", "link": "https://exemplo.org/b"})
        self.tabela(buscas, {"dia": "2026-12-20", "onde": "Livro 1", "resultado": "não achei", "link": "file:///c:/x"})
        d, _, _ = self.monta()
        self.assertEqual([p.get("link") for p in d["papeis"]], [None, "https://exemplo.org/b"])
        self.assertNotIn("link", d["buscas"][0])

    def test_abre_sem_internet(self):
        self.exemplo()
        _, html, _ = self.monta()
        self.assertFalse(re.findall(r'(?:src|href)="https?:|@import|url\(["\']?https?:', html))
        self.assertIn("default-src 'none'", html)
        self.assertFalse(re.findall(r"/\*(?:CSS|DADOS|JS|TITULO)\*/", html))


if __name__ == "__main__":
    unittest.main()
