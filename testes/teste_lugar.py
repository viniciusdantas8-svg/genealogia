"""Testa a identificação de municípios com trechos locais do IBGE."""

from __future__ import annotations

import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))
import lugar

(
    VOTORANTIM,
    SOROCABA,
    ITUIUTABA,
    CAXIAS_DO_SUL,
    MECEJANA,
    PRAINHA,
    BREJOLANDIA,
    PRESIDENTE_PRUDENTE,
) = (
    "3557006",
    "3552205",
    "3134202",
    "4305108",
    "2399910",
    "1506005",
    "2904407",
    "3541406",
)
TEXTO_VOTORANTIM = (
    """Distrito criado com a denominação de Votorantim, pela Lei """
    """Estadual n.º 1.250, de 18-08-1911, subordinado ao """
    """município de Sorocaba.\n"""
    """Em divisão administrativa referente ao ano de 1911, o """
    """distrito de Votorantim figura no município de Sorocaba.\n"""
    """Elevado à categoria de município com a denominação de """
    """Votorantim, pela Lei Estadual n.º 8.092, de 28-02-1964, """
    """desmembrado de Sorocaba. Sede no atual distrito de """
    """Votorantim. Constituído do distrito sede. Instalado em """
    """27-03-1965."""
)
TEXTO_PRAINHA = (
    """Distrito criado com a denominação de Prainha, em 1758.\n"""
    """Elevado à categoria de vila com a denominação de Prainha, """
    """pela Lei Provincial n.º 941, de 14-08-1879, desmembrada do """
    """município de Monte Alegre. Instalado em 07-01-1881.\n"""
    """Pelo Decreto Estadual n.º 78, de 27-12-1930, é extinto o """
    """município de Prainha, sendo seu território anexado ao """
    """município de Monte Alegre.\n"""
    """Elevado novamente à categoria de município com a """
    """denominação de Prainha, pela Lei Estadual n.º 8, de """
    """31-10-1935, desmembrado de Monte Alegre."""
)


def evs(texto: str, nome: str) -> list[lugar.Evento]:
    return lugar.eventos(
        lugar.paragrafos({"FORMACAO_ADMINISTRATIVA": texto}), nome
    )


def roda(*args: str) -> str:
    """Roda como na linha de comando e devolve o que saiu."""
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        lugar.main(list(args))
    return saida.getvalue()


class Constituicao(unittest.TestCase):
    def test_o_ano_e_o_da_lei_e_nao_o_da_constituicao(self) -> None:
        texto = (
            "Elevado à categoria de município com a "
            "denominação de Cajueiro da Praia, pelo artigo "
            "35 da Constituição Estadual de 05-10-1989, "
            "com limites estabelecidos pela Lei Estadual n."
            "º 4810, de 14-12-1995, desmembrado de Luís "
            "Correia."
        )
        self.assertEqual(
            [(e["ano"], e["tipo"]) for e in evs(texto, "Cajueiro da Praia")],
            [(1995, "município")],
        )
        # sem outra data, vale a da Constituição
        so = (
            "Elevado à categoria de município com a denominação "
            "de Cedro, pela Constituição Estadual de 05-10-1989,"
            " desmembrado de Ipê."
        )
        self.assertEqual([e["ano"] for e in evs(so, "Cedro")], [1989])


class Nomes(unittest.TestCase):
    def test_repetir_consulta_preserva_grafias_e_separa_nomes_distintos(
        self,
    ) -> None:
        for _ in range(2):
            self.assertEqual(lugar.chave("Nictheroy"), lugar.chave("Niterói"))
            self.assertNotEqual(
                lugar.chave("Abaeté"), lugar.chave("Abaetetuba")
            )
            self.assertEqual(lugar.chave(None), "")
            self.assertEqual(
                lugar.lista_de(
                    "Pontes e Lacerda e Viana", ["Pontes e Lacerda"]
                ),
                (["Pontes e Lacerda", "Viana"], ""),
            )

    def test_grafia_antiga_e_nova_dao_a_mesma_chave(self) -> None:
        for velho, novo in (
            ("Villa Platina", "Vila Platina"),
            ("Manhuassú", "Manhuaçu"),
            ("Nictheroy", "Niterói"),
            ("Goyaz", "Goiás"),
            ("São Sebastião do Cahy", "São Sebastião do Caí"),
            ("Parahyba do Sul", "Paraíba do Sul"),
            ("Triumpho", "Triunfo"),
            ("Pão de Assucar", "Pão de Açúcar"),
            ("Iguassú", "Iguaçu"),
        ):
            self.assertEqual(lugar.chave(velho), lugar.chave(novo), velho)
        self.assertNotEqual(lugar.chave("Prata"), lugar.chave("Prado"))

    def test_o_estado_pode_vir_de_varios_jeitos(self) -> None:
        for texto in (
            "Votorantim, SP",
            "Votorantim (SP)",
            "Votorantim/SP",
            "Votorantim - SP",
            "Votorantim SP",
            "Votorantim (São Paulo)",
            "votorantim, são paulo",
        ):
            nome, uf = lugar.separa(texto)
            self.assertEqual((nome.lower(), uf), ("votorantim", "SP"), texto)
        self.assertEqual(
            lugar.separa("São João del-Rei"), ("São João del-Rei", "")
        )


class Tabela(unittest.TestCase):
    def test_tem_os_municipios_de_hoje_e_toda_historia_se_le(self) -> None:
        t = lugar.tabela()
        self.assertEqual(
            sum(m["existe"] for m in t.values()),
            5570,
            # os 5.571 da lista do IBGE sem Fernando de Noronha, que é distrito
            # estadual
        )
        self.assertTrue(
            all(
                m["fatos"] and m["nome"] and re.fullmatch(r"\d{7}", c)
                for c, m in t.items()
            )
        )
        for m in t.values():
            if m["existe"]:
                self.assertTrue(
                    -34 < float(m["lat"]) < 6 and -74 < float(m["lon"]) < -32,
                    m["nome"],
                )

    def test_quase_toda_mae_e_achada_na_propria_tabela(self) -> None:
        achou, falta = 0, []
        for m in lugar.tabela().values():
            for f in m["fatos"]:
                if f["tipo"] == "de" and f["maes"]:
                    ok = any(lugar.mae(n, m, f["uf"]) for n in f["maes"])
                    if ok:
                        achou += 1
                    else:
                        falta.append(m["nome"])
        self.assertGreater(achou / (achou + len(falta)), 0.998, falta[:20])

    def test_erro_de_digitacao_da_fonte_e_nome_com_e_no_meio(self) -> None:
        """Preserva Pontes e Lacerda e corrige Garanhus e Carauaru."""
        por_nome = {(m["nome"], m["uf"]): m for m in lugar.tabela().values()}
        origem = lugar.mae("Garanhus", por_nome["Angelim", "PE"])
        if origem is None:
            self.fail("Município de origem não encontrado")
        self.assertEqual(
            origem["nome"],
            "Garanhuns",
        )
        self.assertIsNone(
            lugar.mae("Lugar Que Não Existe", por_nome["Angelim", "PE"])
        )
        self.assertIn(
            ["Pontes e Lacerda"],
            [
                f["maes"]
                for f in por_nome["Vale de São Domingos", "MT"]["fatos"]
                if f["tipo"] == "de"
            ],
        )

    def test_so_com_a_tabela(self) -> None:
        t = lugar.tabela()
        antes, depois = (
            lugar.pela_tabela(t[VOTORANTIM], 1930),
            lugar.pela_tabela(t[VOTORANTIM], 1980),
        )
        self.assertEqual(
            (antes["nivel"], antes["maes"], depois["nivel"]),
            ("parte", ["Sorocaba"], "município"),
        )
        self.assertEqual(
            lugar.pela_tabela(t[ITUIUTABA], 1911)["nome"], "Villa Platina"
        )
        no_meio = lugar.pela_tabela(
            t[CAXIAS_DO_SUL],
            1885,
            # criado entre 1872 e 1900: a tabela não sabe o ano, e diz que não
            # sabe
        )
        self.assertEqual(
            (no_meio["nivel"], no_meio["entre"]), ("?", (1872, 1900))
        )
        prudente = dict(
            lugar.onde(
                lugar.sobe(PRESIDENTE_PRUDENTE, 1921, lambda c: ()), 1921
            )
        )  # não sabe: manda procurar nos dois
        self.assertEqual(
            prudente["Cartório"],
            (
                "em Presidente Prudente, se já era município, "
                "ou em Conceição do Monte Alegre"
            ),
        )

    def test_municipio_que_acabou(self) -> None:
        t = lugar.tabela()[MECEJANA]
        self.assertFalse(t["existe"])
        self.assertEqual(lugar.pela_tabela(t, 1900)["nivel"], "município")
        self.assertEqual(lugar.pela_tabela(t, 1905)["nivel"], "?")
        self.assertEqual(
            (
                lugar.pela_tabela(t, 1950)["nivel"],
                lugar.pela_tabela(t, 1950)["maes"],
            ),
            ("parte", ["Fortaleza"]),
        )


class Achar(unittest.TestCase):
    def codigos(self, texto: str) -> list[str]:
        return [a["codigo"] for a in lugar.acha(texto)]

    def test_nome_antigo_vila_e_cidade(self) -> None:
        self.assertEqual(self.codigos("Villa Platina, MG"), [ITUIUTABA])
        self.assertEqual(self.codigos("votorantim"), [VOTORANTIM])
        sarandira = lugar.acha("Sarandira, MG")
        self.assertEqual(
            [
                (a["como"], lugar.tabela()[a["codigo"]]["nome"])
                for a in sarandira
            ],
            [("vila", "Juiz de Fora")],
        )
        self.assertEqual(lugar.acha("Lugar Que Não Existe, MG"), [])

    def test_estado_pedido_vem_antes_do_estado_de_que_a_terra_era(
        self,
    ) -> None:
        self.assertEqual(
            {lugar.tabela()[c]["uf"] for c in self.codigos("Leopoldina, PE")},
            {"PE"},
        )
        self.assertEqual(
            {
                lugar.tabela()[c]["uf"]
                for c in self.codigos("Porto Nacional, GO")
            },
            {"TO"},
        )  # Goiás até 1988

    def test_homonimo_vira_lista_e_nao_chute(self) -> None:
        mostra, resto = lugar.escolhe(lugar.acha("Santa Cruz"))
        self.assertEqual(mostra, [])
        self.assertGreater(len(resto), 5)
        self.assertIn(
            "Rode de novo com o estado",
            roda("Santa Cruz", "--ano", "1905", "--so-tabela"),
        )


class Texto(unittest.TestCase):
    def test_distrito_depois_municipio(self) -> None:
        e = evs(TEXTO_VOTORANTIM, "Votorantim")
        self.assertEqual(
            [
                lugar.pelo_texto(e, a, "Votorantim")["nivel"]
                for a in (1905, 1930, 1980)
            ],
            ["", "distrito", "município"],
        )
        self.assertEqual(
            {
                lugar.pelo_texto(e, a, "Votorantim")["mae"]
                for a in (1905, 1930)
            },
            {"Sorocaba"},
        )

    def test_extinto_e_recriado(self) -> None:
        e = evs(TEXTO_PRAINHA, "Prainha")
        self.assertEqual(
            [
                lugar.pelo_texto(e, a, "Prainha")["nivel"]
                for a in (1800, 1890, 1932, 1950)
            ],
            ["distrito", "município", "distrito", "município"],
        )
        self.assertEqual(
            {lugar.pelo_texto(e, a, "Prainha")["mae"] for a in (1800, 1932)},
            {"Monte Alegre"},
        )

    def test_troca_de_nome_com_data_escrita_de_varios_jeitos(self) -> None:
        e = evs(
            (
                """Elevado à categoria de vila com a denominação """
                """de Regente, por Alvará de 06-06-1755.\n"""
                """Pela Lei Provincial de 06-03-1835, a vila """
                """Regente passou a denominar-se Porto Alegre.\n"""
                """Pelo Decreto Estadual n.º 603, de 31 de """
                """outubro de 1938, o município aparece grafado """
                """Portalegre."""
            ),
            "Portalegre",
        )
        self.assertEqual(
            [
                lugar.pelo_texto(e, a, "Portalegre")["nome"]
                for a in (1800, 1900, 1950)
            ],
            ["Regente", "Porto Alegre", "Portalegre"],
        )
        self.assertEqual(
            [
                sorted(set(lugar.anos(x)))
                for x in (
                    "de 26-061894",
                    "de 0112-1961",
                    "em 1º de março de 1890",
                    "Lei n.º 1.894",
                )
            ],
            [[1894], [1961], [1890], []],
        )

    def test_nome_que_mudou_em_um_distrito_nao_muda_o_do_municipio(
        self,
    ) -> None:
        e = evs(
            (
                """Elevado à categoria de município com a """
                """denominação de Pilões, pela lei nº 775, de """
                """04-12-1883, desmembrado de Areia.\n"""
                """Pilões para Serraria, alterado pela lei """
                """estadual nº 80, de 13-10-1897.\n"""
                """Pela lei estadual nº 1164, de 15-11-1938, o """
                """distrito de Pilões passou a denominar-se Entre """
                """Rios."""
            ),
            "Serraria",
        )
        self.assertEqual(
            [
                lugar.pelo_texto(e, a, "Serraria")["nome"]
                for a in (1890, 1920, 1950)
            ],
            ["Pilões", "Serraria", "Serraria"],
        )

    def test_vila_antes_de_1938_era_municipio_e_depois_e_distrito(
        self,
    ) -> None:
        antes = evs(
            (
                "Elevado à categoria de vila com a denominação "
                "de Curió, pela Lei n.º 5, de 02-03-1880, "
                "desmembrado de Ipê."
            ),
            "Curió",
        )
        depois = evs(
            (
                "Elevado à categoria de vila com a denominação "
                "de Curió, pelo Decreto n.º 5, de 02-03-1940."
            ),
            "Curió",
        )
        self.assertEqual(
            (antes[0]["tipo"], depois[0]["tipo"]), ("município", "distrito")
        )


class Juntar(unittest.TestCase):
    def test_sobe_ate_o_municipio_que_valia(self) -> None:
        textos = {VOTORANTIM: TEXTO_VOTORANTIM}

        def linhas(c: str) -> tuple[str, ...]:
            return tuple(
                lugar.paragrafos(
                    {"FORMACAO_ADMINISTRATIVA": textos.get(c, "")}
                )
            )

        passos = lugar.sobe(VOTORANTIM, 1930, linhas)
        self.assertEqual(
            [(p["hoje"], p["nivel"]) for p in passos],
            [("Votorantim", "distrito"), ("Sorocaba", "município")],
        )
        campos = dict(lugar.onde(passos, 1930))
        self.assertIn("Sorocaba", campos["Cartório"])
        self.assertTrue(
            campos["Nomes para pôr no campo do lugar"].startswith("Sorocaba")
        )
        self.assertIn("1889", dict(lugar.onde(passos, 1880))["Cartório"])

    def test_texto_de_outra_cidade_nao_vale(self) -> None:
        """Rejeita o texto de Tabocas do Brejo Velho para Brejolândia."""
        errado = (
            "Elevado à categoria de município com a denominação "
            "de Tabocas do Brejo Velho, pela Lei Estadual nº "
            "1676, de 13-04-1962, desmembrado do Município de "
            "Angical."
        )
        e = lugar.estado(
            BREJOLANDIA,
            1980,
            lambda c: tuple(
                lugar.paragrafos({"FORMACAO_ADMINISTRATIVA": errado})
            ),
        )
        self.assertEqual(
            (e["nivel"], e["nomes"]), ("município", ["Brejolândia"])
        )

    def test_texto_sem_o_fim_da_historia_nao_rebaixa_o_municipio(self) -> None:
        def so_o_distrito(c: str) -> tuple[str, ...]:
            return (
                (
                    (
                        "Distrito criado com a denominação de "
                        "Sorocaba, pela Lei n.º 5, de "
                        "02-03-1800, subordinado ao município "
                        "de Itu."
                    ),
                )
                if c == SOROCABA
                else ()
            )

        self.assertEqual(
            lugar.estado(SOROCABA, 1950, so_o_distrito)["nivel"], "município"
        )

    def test_fontes_que_brigam_saem_com_aviso(self) -> None:
        def antes_do_censo(c: str) -> tuple[str, ...]:
            return (
                (
                    (
                        "Elevado à categoria de município com a "
                        "denominação de Votorantim, pela Lei n."
                        "º 5, de 02-03-1905, desmembrado de "
                        "Sorocaba."
                    ),
                )
                if c == VOTORANTIM
                else ()
            )

        self.assertIn(
            "procure dos dois jeitos",
            lugar.estado(VOTORANTIM, 1920, antes_do_censo)["aviso"],
        )


class Comando(unittest.TestCase):
    def test_so_tabela_nao_usa_a_internet(self) -> None:
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=AssertionError("usou a internet"),
        ):
            s = roda("Votorantim, SP", "--ano", "1930", "--so-tabela")
        self.assertIn(
            "era parte de Sorocaba", s.lower().replace("sorocaba", "Sorocaba")
        )
        self.assertIn(
            "https://cidades.ibge.gov.br/brasil/sp/votorantim/historico", s
        )

    def test_sem_internet_responde_com_a_tabela_e_avisa(self) -> None:
        with (
            tempfile.TemporaryDirectory() as d,
            mock.patch.object(lugar, "GUARDA", Path(d) / "nada" / "lugares"),
            mock.patch(
                "urllib.request.urlopen", side_effect=OSError("sem rede")
            ),
        ):
            s = roda("Votorantim, SP", "--ano", "1930")
        self.assertIn("Sorocaba", s)
        self.assertIn("Sem resposta do IBGE", s)

    def test_para_o_ibge_vai_so_o_codigo_e_a_copia_fica_em_minha_familia(
        self,
    ) -> None:
        pedidos = []

        def finge(
            pedido: urllib.request.Request, timeout: float
        ) -> io.BytesIO:
            pedidos.append(pedido.full_url)
            return io.BytesIO(
                json.dumps(
                    {
                        pedido.full_url[-6:]: {
                            "MUNICIPIO": "Votorantim",
                            "FORMACAO_ADMINISTRATIVA": TEXTO_VOTORANTIM,
                        }
                    }
                ).encode()
            )

        with (
            tempfile.TemporaryDirectory() as d,
            mock.patch.object(lugar, "GUARDA", Path(d) / "lugares"),
            mock.patch("urllib.request.urlopen", finge),
        ):
            primeira = roda("Votorantim, SP", "--ano", "1930")
            roda("Votorantim, SP", "--ano", "1930")
            self.assertTrue(
                (Path(d) / "lugares" / f"{VOTORANTIM}.json").exists()
            )
        self.assertIn(
            "era distrito de Sorocaba. Só virou município em 1964", primeira
        )
        self.assertEqual(
            len(pedidos),
            len(set(pedidos)),
            "a segunda vez tem que vir da cópia",
        )
        self.assertTrue(
            all(
                re.fullmatch(re.escape(lugar.API) + r"\d{6}", u)
                for u in pedidos
            ),
            pedidos,
        )

    def test_sem_minha_familia_nao_cria_pasta(self) -> None:
        with (
            tempfile.TemporaryDirectory() as d,
            mock.patch.object(
                lugar, "GUARDA", Path(d) / "minha-familia" / "lugares"
            ),
            mock.patch(
                "urllib.request.urlopen",
                lambda p, timeout: io.BytesIO(
                    json.dumps(
                        {
                            "355700": {
                                "FORMACAO_ADMINISTRATIVA": TEXTO_VOTORANTIM
                            }
                        }
                    ).encode()
                ),
            ),
        ):
            self.assertTrue(lugar.baixa(VOTORANTIM)["FORMACAO_ADMINISTRATIVA"])
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_nao_achou_sugere_nome_parecido(self) -> None:
        with self.assertRaises(SystemExit) as c:
            roda("Vitorantim, SP")
        self.assertIn("Votorantim (SP)", str(c.exception))

    def test_ano_impossivel(self) -> None:
        with (
            self.assertRaises(SystemExit),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            roda("Votorantim, SP", "--ano", "193")


if __name__ == "__main__":
    unittest.main()
