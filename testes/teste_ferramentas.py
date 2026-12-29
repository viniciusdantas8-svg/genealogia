"""Testa os índices, as buscas e a validação documental."""

import contextlib
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))
import buscar_texto
import confere
import grafias
import indice_apeb
import matricula
import processo

RAIZ = Path(__file__).resolve().parent.parent


class Grafias(unittest.TestCase):
    def test_final_com_til_escrito_com_n(self) -> None:
        for hoje, antiga in (
            ("Guimarães", "guimaraens"),
            ("Magalhães", "magalhaens"),
            ("Simões", "simoens"),
            ("Simoens", "simoes"),
        ):
            self.assertIn(
                antiga, grafias.variantes(hoje)[:8], hoje
            )  # nomes.py formas mostra só oito
            self.assertTrue(
                re.fullmatch(grafias.expressao(hoje), antiga), hoje
            )

    def test_assumpcao(self) -> None:
        for hoje, antiga in (
            ("Assunção", "assumpcao"),
            ("Assumpção", "assuncao"),
            ("Redenção", "redempcao"),
        ):
            self.assertIn(antiga, grafias.variantes(hoje), hoje)
            self.assertTrue(
                re.fullmatch(grafias.expressao(hoje), antiga), hoje
            )
        self.assertTrue(
            re.fullmatch(grafias.expressao("Assunção"), "assumpcam")
        )
        self.assertFalse(
            [v for v in grafias.variantes("Lourenço") if "mp" in v],
            "só antes de ção",
        )

    def test_trocas_conhecidas(self) -> None:
        for nome, espera in [
            ("Menezes", "meneses"),
            ("Moraes", "morais"),
            ("Sylva", "silva"),
            ("Philippe", "filippe"),
            ("Assunção", "asuncao"),
        ]:
            self.assertIn(espera, grafias.variantes(nome), nome)

    def test_consoante_que_nao_se_le(self) -> None:
        for nome, espera in [
            ("Batista", "baptista"),
            ("Baptista", "batista"),
            ("Damasceno", "damaceno"),
            ("Damaceno", "damasceno"),
            ("Crescêncio", "crecencio"),
            ("Priscila", "prisila"),
            ("Guimarães", "gimaraes"),
            ("Nogueira", "nogeira"),
        ]:
            self.assertIn(espera, grafias.variantes(nome), nome)
            self.assertTrue(
                re.fullmatch(grafias.expressao(nome), espera), nome
            )

    def test_regex_pega_o_nome_e_as_variantes(self) -> None:
        for nome in ("Menezes", "Baptista", "Jatobá", "Araújo", "Conceição"):
            rx = re.compile(grafias.expressao(nome))
            self.assertTrue(rx.fullmatch(buscar_texto.limpar(nome)), nome)
            for v in grafias.variantes(nome, duas=True):
                self.assertTrue(rx.fullmatch(v), f"{nome}: {v}")

    def test_correia_e_correa(self) -> None:
        for nome, espera in (
            ("Correia", "correa"),
            ("Corrêa", "correia"),
            ("Gouveia", "gouvea"),
            ("Areias", "areas"),
        ):
            self.assertIn(espera, grafias.variantes(nome)[:8], nome)
            self.assertTrue(
                re.fullmatch(grafias.expressao(nome), espera), nome
            )

    def test_ou_vira_o_e_oi(self) -> None:
        for nome, espera in (
            ("Lourenço", "lorenco"),
            ("Couto", "coito"),
            ("Sousa", "sosa"),
            ("Goulart", "gulart"),
        ):
            self.assertIn(espera, grafias.variantes(nome), nome)
            self.assertTrue(
                re.fullmatch(grafias.expressao(nome), espera), nome
            )
        self.assertTrue(re.fullmatch(grafias.expressao("Sousa"), "soza"))

    def test_ei_e_ai_que_a_fala_encurta(self) -> None:
        for nome, espera in (
            ("Ribeiro", "ribero"),
            ("Peixoto", "pexoto"),
            ("Paixão", "paxao"),
            ("Queirós", "queros"),
            ("Meireles", "meyreles"),
        ):
            self.assertIn(espera, grafias.variantes(nome), nome)
            self.assertTrue(
                re.fullmatch(grafias.expressao(nome), espera), nome
            )
        self.assertFalse(
            re.fullmatch(grafias.expressao("Leitão"), "letao"),
            "só antes de j, r e x",
        )

    def test_nao_dobra_a_primeira_letra(self) -> None:
        self.assertFalse(
            [v for v in grafias.variantes("Menezes") if v.startswith("mm")]
        )

    def test_h_do_comeco_cai(self) -> None:
        for nome, espera in (
            ("Horta", "orta"),
            ("Henriques", "enriques"),
            ("Honório", "onorio"),
        ):
            self.assertIn(espera, grafias.variantes(nome), nome)
            self.assertTrue(
                re.fullmatch(grafias.expressao(nome), espera), nome
            )

    def test_h_a_mais_no_comeco_vai_no_fim_da_lista(self) -> None:
        for nome, espera in (
            ("Ermida", "hermida"),
            ("Orta", "horta"),
            ("Alencar", "halencar"),
        ):
            self.assertEqual(espera, grafias.variantes(nome)[-1], nome)
            self.assertTrue(
                re.fullmatch(grafias.expressao(nome), espera), nome
            )
        self.assertFalse(re.fullmatch(grafias.expressao("Curió"), "hcurio"))


class Busca(unittest.TestCase):
    def procura(
        self, texto: str, nome: str, com_grafias: bool = False
    ) -> list[tuple[int, str]]:
        p = (
            grafias.expressao(nome)
            if com_grafias
            else re.escape(buscar_texto.limpar(nome))
        )
        resultados = buscar_texto.procurar(
            texto, {nome: re.compile(r"(?<!\w)" + p + r"(?!\w)")}
        )[nome]
        verificados: list[tuple[int, str]] = []
        for pagina, trecho in resultados:
            if not isinstance(pagina, int) or not isinstance(trecho, str):
                self.fail("A busca deve retornar o número da página e o texto")
            verificados.append((pagina, trecho))
        return verificados

    def test_acento_pagina_e_quebra(self) -> None:
        texto = (
            "nada aqui\fo tenente Bento JATOBÁ casou\fe Bento Jato-\nba morreu"
        )
        self.assertEqual([n for n, _ in self.procura(texto, "Jatobá")], [2, 3])

    def test_letras_separadas(self) -> None:
        self.assertEqual(
            len(self.procura("J O R N A L  D E  C U R I O", "Curió")), 1
        )

    def test_grafia_antiga(self) -> None:
        self.assertFalse(self.procura("Rita de Menezes", "Meneses"))
        self.assertTrue(self.procura("Rita de Menezes", "Meneses", True))

    def test_paginas_marcadas(self) -> None:
        self.assertEqual(
            buscar_texto.paginas("=== p7\nabc\n=== p8\ndef")[1][0], 8
        )
        self.assertEqual(
            buscar_texto.paginas("=== p7\r\nabc\r\n=== p8\r\ndef")[1][0], 8
        )

    def test_limpar_regex_preserva_escape_e_tira_acento(self) -> None:
        rx = re.compile(
            buscar_texto.limpar_regex(r"curi[oó]\s+jatob[aá]"), re.IGNORECASE
        )
        self.assertTrue(rx.search(buscar_texto.limpar("Rita Curió   Jatobá")))

    def test_arquivo_inexistente_com_extensao_da_erro(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            ok = Path(t) / "ok.txt"
            ok.write_text("Bento Jatobá", "utf-8")
            falta = Path(t) / "livro-que-nao-existe.txt"
            velho = sys.argv
            sys.argv = ["buscar_texto.py", str(ok), str(falta), "Bento"]
            try:
                with (
                    contextlib.redirect_stderr(io.StringIO()),
                    self.assertRaises(SystemExit) as cm,
                ):
                    buscar_texto.main()
                self.assertNotEqual(cm.exception.code, 0)
            finally:
                sys.argv = velho


class Certidao(unittest.TestCase):
    def test_le(self) -> None:
        r = matricula.ler("000000 01 55 1935 1 00012 034 0000567 17")
        self.assertEqual(
            (r["ano do registro"], r["livro"], r["folha"], r["termo"]),
            ("1935", "12", "34", "567"),
        )
        self.assertIn("certo", r["dígito verificador"])

    def test_ficha_do_cartorio(
        self,
    ) -> None:  # os seis primeiros números abrem a ficha pública do CNJ
        r = matricula.ler("000123 01 55" + " 1935 1 00012 034 0000567 00")
        self.assertEqual(
            r["ficha do cartório"],
            (
                "https://justicaaberta.cnj.jus."
                "br/produtividade-serventia-extrajudicial/000123"
            ),
        )
        self.assertEqual(r["acervo"], "do próprio cartório")
        incorporado = matricula.ler(
            "000123 02 55" + " 1935 1 00012 034 0000567 00"
        )["acervo"]
        self.assertIn("incorporado", incorporado)
        self.assertIn("Acervos recolhidos", incorporado)

    def test_digito_verificador_cnj(self) -> None:
        # Casos conferidos contra o calculador oficial da Arpen-SP
        # (incluindo resto 10 -> 1);
        # partidos em dois para o confere.py não apontar como matrícula real
        casos = [
            ("000000 01 55 1935 1 00012 034 0000567 17", True, "17"),
            ("123456 01 55" + " 1950 2 00105 088 0012345 58", True, "58"),
            ("098765 02 55" + " 1988 4 00003 199 0000001 91", True, "91"),
            ("010203 01 55" + " 2024 1 00001 001 0000001 04", True, "04"),
            ("000000 01 55 1935 1 00012 034 0000567 00", False, "17"),
        ]
        for num, ok, esperado in casos:
            self.assertEqual(matricula.conferir(num), (ok, esperado), num)

    def test_recusa(self) -> None:
        for ruim in (
            "123",
            "0" * 32,
            "000000 01 55 1935 9 00012 034 0000567 00",
        ):
            with self.assertRaises(ValueError):
                matricula.ler(ruim)


class Processo(unittest.TestCase):
    def test_numero_publico_do_cnj(
        self,
    ) -> None:  # processo do próprio CNJ, citado em notícia
        self.assertEqual(
            processo.montar(3741, 2019, 2, 0, 0), "0003741-14.2019.2.00.0000"
        )
        self.assertTrue(processo.conferir("0003741-14.2019.2.00.0000")[0])
        self.assertFalse(processo.conferir("0003741-15.2019.2.00.0000")[0])

    def test_recusa_campo_fora_da_faixa(self) -> None:
        for ruim in (
            (99999999, 2019, 2, 0, 0),
            (1, 2019, 10, 0, 0),
            (1, 2019, 8, 100, 0),
            (1, 2019, 8, 5, 10000),
        ):
            with self.assertRaises(ValueError):
                processo.montar(*ruim)


class Indice(unittest.TestCase):
    PAGINA = (
        "1 TRIBUNAL DA RELACAO INVENTARIO 5 10 20\n1850 BENTO "
        "JATOBA RITA CURIO\nVILA INVENTADA 30 1\n2 TRIBUNAL DA "
        "RELACAO INVENTARIO 5 11 21\n1860 SIMAO IMBUIA VILA "
        "INVENTADA 12 4"
    )

    def test_uma_linha_por_processo(self) -> None:
        for texto in ("=== p1\n" + self.PAGINA, self.PAGINA):
            r = indice_apeb.montar(texto)
            self.assertEqual(len(r), 2)
            self.assertIn("RITA CURIO VILA INVENTADA", r[0][1])


class Confere(unittest.TestCase):
    def test_acha_dado_pessoal(self) -> None:
        # partido em dois para o próprio teste não ser apontado
        esquema = "ark:"
        casos = {
            "CPF": "meu cpf é 529.982." + "247-25",
            "telefone": "ligue (11) 91234" + "-5678",
            "e-mail": "fulano" + "@provedor.com.br",
            "matrícula de certidão": "123456 01 55"
            " 1935 1 00012 034 0000567 00",
            "código de ficha do FamilySearch": "ficha " + "AB1C" + "-" + "2DE",
            "link de registro do FamilySearch": f"{esquema}/61903/1:1:ABCD",
        }
        for tipo, linha in casos.items():
            self.assertIn(tipo, confere.dados_pessoais(linha), linha)
        # E-mail pessoal em .edu.br, .org.br, em itálico ou precedido de
        # pontuação também deve ser apontado
        self.assertIn(
            "e-mail",
            confere.dados_pessoais("joao.silva" + "@universidade.edu.br"),
        )
        self.assertIn(
            "e-mail", confere.dados_pessoais("maria" + "@instituto.org.br")
        )
        self.assertIn(
            "e-mail", confere.dados_pessoais("_joao.silva" + "@provedor.com_")
        )
        self.assertIn(
            "e-mail", confere.dados_pessoais("__ana" + "@provedor.com__")
        )
        self.assertIn(
            "e-mail", confere.dados_pessoais("-joao" + "@provedor.com")
        )
        self.assertIn(
            "e-mail", confere.dados_pessoais("+joao" + "@provedor.com")
        )
        self.assertIn(
            "e-mail", confere.dados_pessoais("E-mail:.joao" + "@provedor.com")
        )
        # Gente que trabalha em tribunal, câmara ou arquivo, e domínio de
        # família
        for quem, onde in (
            ("joao.silva", "tjsp.jus.br"),
            ("ana", "camara.leg.br"),
            ("rita", "arquivos.pt"),
            ("contato", "familiajatoba.org.br"),
        ):
            self.assertIn(
                "e-mail", confere.dados_pessoais(f"{quem}@{onde}"), onde
            )

    def test_nao_reclama_a_toa(self) -> None:
        for linha in (
            "de 1851 a 1891 e de 1897-1902",
            "0003741-14.2019.2.00.0000",
            "atendimento@arquivo.sp.gov.br",
            "acervo@universidade.edu.br",
            "_acervo@universidade.edu.br_",
            "contato@curia.org.br",
            "consulta@dglab.gov.pt",
            "playwright@1.61.1",
            "EAP703",
            "000000 01 55 1935 1 00012 034 0000567 00",
        ):
            self.assertEqual(confere.dados_pessoais(linha), [], linha)

    def test_pega_foto_link_e_ancora_quebrada(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            (raiz / "certidao.jpg").write_bytes(b"\xff\xd8\xff")
            fotos = raiz / "exemplo" / "arvore" / "fotos"
            fotos.mkdir(parents=True)
            (fotos / "certidao-de-verdade.png").write_bytes(b"\x89PNG")
            (fotos / "1868_batismo_manuel-jequitiba.png").write_bytes(
                b"\x89PNG"
            )
            (raiz / "alvo.md").write_text(
                (
                    "# Título Real\n\n## Seção Válida\n\n## "
                    "Pasta minha_familia e _itálico_\n"
                ),
                "utf-8",
            )
            (raiz / "a.md").write_text(
                (
                    "[b](nao-existe.md) [ok](alvo."
                    "md#seção-válida) [und](alvo."
                    "md#pasta-minha_familia-e-itálico) "
                    "[ruim](alvo.md#nao-existe) "
                    "`[falso](ignorar.md)`"
                ),
                "utf-8",
            )
            r = " ".join(confere.conferir(raiz))
            self.assertIn("certidao.jpg", r)
            self.assertIn("certidao-de-verdade.png", r)
            self.assertNotIn("1868_batismo", r)
            self.assertIn("nao-existe.md", r)
            self.assertIn("alvo.md#nao-existe", r)
            self.assertNotIn("alvo.md#seção-válida", r)
            self.assertNotIn("alvo.md#pasta-minha_familia-e-itálico", r)
            self.assertNotIn("ignorar.md", r)

    def test_pasta_da_familia_fica_fora_do_git(self) -> None:
        self.assertIn(
            "minha-familia/", (RAIZ / ".gitignore").read_text("utf-8").split()
        )


if __name__ == "__main__":
    unittest.main()
