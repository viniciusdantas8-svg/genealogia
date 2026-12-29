#!/usr/bin/env python3
"""Identifica quais documentos da família ainda vale a pena procurar.

Compara registros de nascimento ou batismo, casamento e óbito com o
índice de documentos e o diário de buscas. Distingue os documentos já
guardados dos encontrados apenas em índices. Por padrão, mostra os dez
que podem esclarecer mais dúvidas.

    python3 ferramentas/faltam.py
    python3 ferramentas/faltam.py --todos
    python3 ferramentas/faltam.py --pessoa "Bento Jatobá"
    python3 ferramentas/faltam.py --dados exemplo/arvore/dados

Use --todos para ver uma linha por pessoa e --pessoa para consultar
os detalhes individuais. A opção --dados indica a pasta da árvore.

A consulta lê minha-familia/arvore/dados/, arquivos.csv e buscas.csv.
Na ausência da árvore, usa minha-familia/nomes.csv. Omite quem pode
estar vivo, preserva os arquivos e funciona sem internet.
"""

from __future__ import annotations

import argparse
import datetime as dt
import functools
import json
import re
import sys
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "arvore"))
import arquivos
import auditar
import buscas
import monta
import nomes

AQUI = Path(__file__).resolve().parent

Linha = dict[str, str]
Papel = tuple[str, bool, bool]


class Item(TypedDict, total=False):
    pos: int | None
    fato: str
    titulo: str
    situacao: str
    frase: str
    de: int | None
    ate: int | None
    como: str
    lugar: str
    onde: str
    peso: int
    porque: list[str]
    antes: str
    extra: bool
    _ano: int


class Pessoa(TypedDict):
    pos: int | None
    nome: str
    anos: str
    papeis: dict[str, str]


class Relatorio(TypedDict, total=False):
    titulo: str
    pessoas: list[Pessoa]
    vivos: int
    sem_data: int
    papeis: list[Item]


CASA = AQUI.parent / "minha-familia"
FONTES = AQUI.parent / "fontes"
HOJE = dt.date.today().year
CIVIL = 1889  # começo do registro civil no país todo: metodos/07-certidoes.md
UFS = dict(
    zip(
        [
            "ac",
            "al",
            "ap",
            "am",
            "ba",
            "ce",
            "df",
            "es",
            "go",
            "ma",
            "mt",
            "ms",
            "mg",
            "pa",
            "pb",
            "pr",
            "pe",
            "pi",
            "rj",
            "rn",
            "rs",
            "ro",
            "rr",
            "sc",
            "sp",
            "se",
            "to",
        ],
        [
            "acre",
            "alagoas",
            "amapa",
            "amazonas",
            "bahia",
            "ceara",
            "distrito-federal",
            "espirito-santo",
            "goias",
            "maranhao",
            "mato-grosso",
            "mato-grosso-do-sul",
            "minas-gerais",
            "para",
            "paraiba",
            "parana",
            "pernambuco",
            "piaui",
            "rio-de-janeiro",
            "rio-grande-do-norte",
            "rio-grande-do-sul",
            "rondonia",
            "roraima",
            "santa-catarina",
            "sao-paulo",
            "sergipe",
            "tocantins",
        ],
    )
)
# De quem é o papel: "o batizado" e "a noiva" são; "pai do noivo" e "viúva"
# só aparecem nele
FATOS = {
    "nascimento": (
        re.compile(r"batis|batiz|nasc|certid", re.IGNORECASE),
        re.compile(
            (
                r"^(?:[oa]s?\s+)?(?:filh[oa]\s+)?(?:registrad|batizad|"
                r"nascid|rec[ée]m|beb[êe]|crian[çc]a)"
            ),
            re.IGNORECASE,
        ),
    ),
    "casamento": (
        re.compile(
            r"casam|matrim|proclam|habilita|edital|certid", re.IGNORECASE
        ),
        re.compile(
            r"^(?:[oa]s?\s+)?(?:noiv|nubent|contraent|espos|marid|c[ôo]njug)",
            re.IGNORECASE,
        ),
    ),
    "óbito": (
        re.compile(r"[óo]bito|falec|sepult|enterr|certid", re.IGNORECASE),
        re.compile(
            r"^(?:[oa]s?\s+)?(?:falecid|defunt|mort|enterrad|sepultad)",
            re.IGNORECASE,
        ),
    ),
}
NO_DIARIO = {
    "nascimento": re.compile(r"batis|batiz|nasc"),
    "casamento": re.compile(r"casam|casou|matrim|noiv|proclam"),
    "óbito": re.compile(r"obito|morte|morreu|falec|sepult|enterr"),
}
CASOU = re.compile(
    (
        r"\bcas(?:a|ou|am|aram)(?:-se)? (?:\w+ )?com\b|^(?:se "
        r")?cas(?:ou|a-se|ou-se)\b"
    ),
    re.IGNORECASE,
)  # "testemunha no casamento da filha" não é o dela
SO_INDICE = re.compile(r"[íi]ndice|resumo|autom[áa]tic", re.IGNORECASE)
NIVEL = {
    "provavel": "provável",
    "familia": "só memória da família",
    "pista": "só uma pista",
}
ORDEM = {"indice": 0, "achado": 0, "metade": 1, "nunca": 2, "zero": 3}


# ---------- as pessoas ----------


def ano(
    bloco: object, texto: object = "", morte: bool = False
) -> tuple[int | None, bool]:
    """Extrai o ano da ficha ou do resumo e indica se é aproximado."""
    a, aprox, _ = auditar._ano_e_aprox(
        bloco, texto, "morte" if morte else "nasc"
    )
    return a, aprox


def _texto(valor: object, padrao: str = "") -> str:
    """Usa o padrão quando o campo textual da ficha está vazio ou inválido."""
    return valor if isinstance(valor, str) and valor else padrao


def _slug_lugar(bloco: object) -> str | None:
    """Extrai a referência ao lugar de um nascimento ou óbito."""
    if isinstance(bloco, dict):
        slug = bloco.get("lugar")
        if isinstance(slug, str):
            return slug
    return None


class Arvore:
    """A árvore lida uma vez, com quem é quem e quem está vivo."""

    def __init__(self, pasta: Path | str, hoje: int = HOJE) -> None:
        pasta, avisos = Path(pasta), []
        bf = monta.le(pasta, "familia.json", None, avisos)
        self.titulo, self.hoje = _texto(bf.get("titulo"), "Sua família"), hoje
        self.fora = {
            q
            for q in monta.lista(bf.get("fora"))
            if isinstance(q, int) and q > 1
        }
        self.docs = monta.fichas(
            monta.le(pasta, "documentos.json", "documentos", avisos),
            "documentos",
            "documentos.json",
            avisos,
        )
        self.lugares = {
            x.get("slug"): x
            for x in monta.fichas(
                monta.le(pasta, "lugares.json", "lugares", avisos),
                "lugares",
                "lugares.json",
                avisos,
            )
        }
        self.p = {
            numero: x
            for x in monta.fichas(
                monta.le(
                    pasta, "pessoas.json", "pessoas", avisos, obrigatorio=True
                ),
                "pessoas",
                "pessoas.json",
                avisos,
            )
            if isinstance(numero := x.get("pos"), int)
            and not isinstance(numero, bool)
            and numero >= 1
            and not self.e_fora(numero)
        }
        grupos = {}
        for pos in self.p:
            grupos.setdefault(self.dono(pos), []).append(self.p[pos])
        self.vivas = {
            d
            for d, g in grupos.items()
            if any(x.get("vivo") is True for x in g)
            or monta.parece_viva_grupo(g, self.docs, hoje) is not None
        }
        self.fracos = {
            x["pos"]: x for x in auditar.auditar(pasta, hoje)["passos_fracos"]
        }

    def e_fora(self, pos: int) -> bool:
        return any(pos >> i in self.fora for i in range(pos.bit_length()))

    def dono(self, pos: int) -> int:
        """Localiza a ficha principal quando a pessoa ocupa várias posições."""
        if pos not in self.p:
            filho = self.dono(pos >> 1) if pos > 1 else pos
            return (
                pos
                if pos <= 1 or filho == pos >> 1
                else self.dono(2 * filho + pos % 2)
            )
        vistos = set()
        while (
            pos in self.p
            and self.p[pos].get("mesmo_que") in self.p
            and pos not in vistos
        ):
            vistos.add(pos)
            destino = self.p[pos]["mesmo_que"]
            if not isinstance(destino, int):
                break
            pos = destino
        return pos

    def mortos(self) -> list[int]:
        return [
            q
            for q in sorted(self.p)
            if self.dono(q) == q and q not in self.vivas
        ]

    def nome(self, pos: int) -> str:
        return str(self.p[pos].get("nome") or f"posição {pos}")

    def nomes(self, pos: int) -> list[str]:
        return [
            self.nome(pos),
            *map(str, monta.lista(self.p[pos].get("outros_nomes"))),
        ]

    def lugar(self, slug: str | None) -> Linha | None:
        if slug is None or slug == "":
            return None
        x = self.lugares.get(slug) or {}
        return {
            "nome": _texto(x.get("nome"), slug.replace("-", " ").title()),
            "regiao": _texto(x.get("regiao")),
        }

    def caminho_fraco(self, pos: int) -> int | None:
        """Localiza o primeiro vínculo incerto entre a raiz e a pessoa."""
        q = pos
        fracos = []
        while q > 1:
            if q in self.fracos:
                fracos.append(q)
            q >>= 1
        return fracos[-1] if fracos else None


# ---------- quando e onde ----------


def filhos(a: Arvore, pos: int) -> list[int]:
    """Reúne os anos de nascimento dos filhos do casal."""
    f = a.p.get(pos >> 1) or {}
    if (pos >> 1) in a.vivas:  # da pessoa viva não se usa nem a data
        return []
    irmaos = [
        nomes.anos_do_resumo(_texto(i.get("anos")))
        for i in monta.lista(f.get("irmaos"))
        if isinstance(i, dict)
        and not i.get("lado")
        and i.get("vivo") is not True
    ]
    todos = [ano(f.get("nasc"), f.get("anos"))[0]] + [
        nasceu
        for nasceu, morreu in irmaos
        if nasceu is not None
        and (morreu is not None or nasceu <= a.hoje - nomes.VIVO)
    ]
    return sorted(x for x in todos if x is not None)


def fatos_da_ficha(p: Mapping[str, object]) -> list[dict[str, object]]:
    return [f for f in monta.lista(p.get("fatos")) if isinstance(f, dict)]


def janela(
    a: Arvore, pos: int, fato: str
) -> tuple[int | None, int | None, str, Linha | None]:
    """Estima o período e o lugar do fato e indica como foram obtidos."""
    p, crias = a.p[pos], filhos(a, pos)
    nasc, n_aprox = ano(p.get("nasc"), p.get("anos"))
    n_lugar = _slug_lugar(p.get("nasc"))
    if fato == "nascimento":
        if nasc is not None:
            return (
                (nasc - 5, nasc + 5, f"por volta de {nasc}", a.lugar(n_lugar))
                if n_aprox
                else (nasc, nasc, "", a.lugar(n_lugar))
            )
        return (
            (
                crias[0] - 50,
                crias[0] - 15,
                "pela idade do filho",
                a.lugar(n_lugar),
            )
            if crias
            else (None, None, "", a.lugar(n_lugar))
        )
    if fato == "óbito":
        morte, m_aprox = ano(p.get("morte"), p.get("anos"), morte=True)
        m_lugar = _slug_lugar(p.get("morte"))
        if morte is not None:
            return (
                (
                    morte - 5,
                    morte + 5,
                    f"por volta de {morte}",
                    a.lugar(m_lugar),
                )
                if m_aprox
                else (morte, morte, "", a.lugar(m_lugar))
            )
        vivo_em = [
            x
            for x in [
                nasc,
                *crias,
                *(monta.ano_de(f.get("ano")) for f in fatos_da_ficha(p)),
            ]
            if isinstance(x, int) and x != 0
        ]
        return (
            (
                max(vivo_em),
                min(min(vivo_em) + 100, a.hoje),
                "depois da última notícia",
                a.lugar(m_lugar),
            )
            if vivo_em
            else (None, None, "", a.lugar(m_lugar))
        )
    par = a.p.get(pos ^ 1) or {}
    for f in fatos_da_ficha(p) + fatos_da_ficha(par):
        ano_casamento = monta.ano_de(f.get("ano"))
        if (
            CASOU.search(str(f.get("texto") or ""))
            and isinstance(ano_casamento, int)
            and ano_casamento
        ):
            slug = f.get("lugar")
            return (
                ano_casamento,
                ano_casamento,
                "",
                a.lugar(slug if isinstance(slug, str) else None),
            )
    # sem o dia do casamento, os palpites são a terra da noiva e o lugar
    # onde nasceu o filho
    perto_dela = [
        local
        for x in (
            a.p.get(pos | 1),
            None if (pos >> 1) in a.vivas else a.p.get(pos >> 1),
            p,
        )
        if x is not None
        and (local := a.lugar(_slug_lugar(x.get("nasc")))) is not None
    ]
    palpites = list(dict.fromkeys(x["nome"] for x in perto_dela))[:2]
    lugar = (
        {**perto_dela[0], "nome": "talvez em " + " ou ".join(palpites)}
        if palpites
        else None
    )
    if not crias:
        return None, None, "", lugar
    idade = [
        x + 14
        for x in (nasc, ano(par.get("nasc"), par.get("anos"))[0])
        if x is not None
    ]
    return (
        min(max([crias[0] - 20, *idade]), crias[0]),
        crias[0] + 1,
        "antes do primeiro filho que se conhece",
        lugar,
    )


def no_brasil(lugar: Linha | None) -> str | None:
    """O apelido do estado, "" quando não se sabe, None quando é outro país."""
    r = arquivos.apelido(
        (lugar or {}).get("regiao", "").split(",")[0]
    ).replace("brasil", "")
    return UFS.get(r, r) if not r or r in UFS or r in UFS.values() else None


def onde(
    fato: str, de: int | None, ate: int | None, lugar: Linha | None
) -> str:
    estado = no_brasil(lugar)
    if estado is None:
        return (
            f"fora do Brasil ({(lugar or {})['regiao']}). Veja "
            "metodos/11-imigrantes.md"
        )
    igreja, cartorio = {
        "nascimento": ("igreja (batismo)", "cartório (nascimento)"),
        "casamento": ("igreja", "cartório"),
        "óbito": ("igreja (enterro)", "cartório (óbito)"),
    }[fato]
    r = (
        f"{cartorio} e {igreja}"
        if de is not None and de >= CIVIL
        else igreja
        if ate is not None and ate < CIVIL
        else f"{igreja} e, de {CIVIL} em diante, {cartorio}"
    )
    guia = (
        f"fontes/{estado}.md"
        if estado and (FONTES / f"{estado}.md").exists()
        else "fontes/estados.md"
        if estado
        else ""
    )
    return r + (f". Guia: {guia}" if guia else "")


# ---------- o que já existe ----------


@functools.cache
def sons(texto: str) -> tuple[str, ...]:
    """Como as palavras do nome soam: Jathobá e Jatobá são o mesmo."""
    return tuple(buscas.som(x) for x in buscas.pedacos(texto))


def tem_nome(nomes_dela: Sequence[str], texto: str) -> bool:
    """O primeiro e o último nome estão no texto, com qualquer grafia?"""
    if "*" in texto:  # busca com curinga: "Jatob*"
        dele = buscas.pedacos(texto)
        return any(
            p
            and all(
                any(buscas.bate(x, y) for y in dele) for x in (p[0], p[-1])
            )
            for p in map(buscas.pedacos, nomes_dela)
        )
    dele = sons(texto)
    return any(
        p and p[0] in dele and p[-1] in dele for p in map(sons, nomes_dela)
    )


class PorNome:
    """Indexa linhas da planilha pelo som dos nomes e aceita variantes."""

    def __init__(self, linhas: Iterable[Linha], coluna: str) -> None:
        self.linhas, self.coluna, self.por_som = list(linhas), coluna, {}
        self.curinga = {
            n for n, x in enumerate(self.linhas) if "*" in x[coluna]
        }
        for n, x in enumerate(self.linhas):
            for s in sons(x[coluna]):
                self.por_som.setdefault(s, set()).add(n)

    def de(self, nomes_dela: Sequence[str]) -> list[Linha]:
        r = {
            n
            for n in self.curinga
            if tem_nome(nomes_dela, self.linhas[n][self.coluna])
        }
        for p in filter(None, map(sons, nomes_dela)):
            r |= self.por_som.get(p[0], set()) & self.por_som.get(p[-1], set())
        return [self.linhas[n] for n in sorted(r)]


def mais_novas(diario: Iterable[Linha]) -> list[Linha]:
    """Seleciona a última anotação por busca, em grupos menores."""
    grupos = {}
    for b in diario:
        grupos.setdefault(buscas.chave(b), []).append(b)
    return [x for g in grupos.values() for x in buscas.ultimas(g)]


def perto(ano_do_papel: int | None, de: int | None, ate: int | None) -> bool:
    return (
        ano_do_papel is None
        or de is None
        or ate is None
        or de - 5 <= ano_do_papel <= ate + 5
    )


def papeis(
    a: Arvore,
    pos: int,
    fato: str,
    indice: PorNome,
    de: int | None,
    ate: int | None,
) -> list[Papel]:
    """Lista os documentos da pessoa e indica leitura direta e batismo."""
    tipo, titular = FATOS[fato]
    r = [
        (
            str(d.get("titulo") or d.get("slug") or ""),
            not SO_INDICE.search(str(d.get("lido") or "")),
            "batis" in str(d.get("tipo")).lower(),
        )
        for d in a.docs
        if tipo.search(str(d.get("tipo") or ""))
        and any(
            isinstance(x, dict)
            and isinstance(x.get("pos"), int)
            and a.dono(x["pos"]) == pos
            and titular.match(str(x.get("papel") or ""))
            for x in monta.lista(d.get("papeis"))
        )
    ]
    dela = a.nomes(pos)
    return r + do_indice(dela, fato, indice.de(dela), de, ate)


def do_indice(
    nomes_dela: Sequence[str],
    fato: str,
    indice: Iterable[Linha],
    de: int | None,
    ate: int | None,
) -> list[Papel]:
    """Busca pelo primeiro nome do registro ou pelo casal no casamento."""
    r = []
    for x in indice:
        if not FATOS[fato][0].search(x["tipo"]) or not any(
            tem_nome(nomes_dela, d)
            for d in nomes.partes(x["pessoas"])[
                : 2 if fato == "casamento" else 1
            ]
        ):
            continue
        do_papel = nomes.ano_de(x["ano"])
        # "certidão" não diz de quê: só vale se for do ano exato do fato
        if (
            perto(do_papel, de, ate)
            if "certid" not in x["tipo"].lower()
            else do_papel is not None and de == ate == do_papel
        ):
            r.append(
                (
                    x["arquivo"],
                    not SO_INDICE.search(x["lido"]),
                    "batis" in x["tipo"].lower(),
                )
            )
    return r


def do_diario(
    fato: str, diario: Iterable[Linha], de: int | None, ate: int | None
) -> list[Linha]:
    """Filtra as buscas da pessoa pelo documento e pelo período."""
    r = []
    for b in diario:
        texto = nomes.limpo(
            " ".join(b[c] for c in ("procurei", "onde", "li", "resultado"))
        )
        citados = {f for f, rx in NO_DIARIO.items() if rx.search(texto)}
        # sem o tipo de papel e sem os anos, não dá para saber o que foi
        # procurado
        if (
            fato in citados or (not citados and b["anos"] and de is not None)
        ) and (de is None or buscas.cruza(b["anos"], f"{de} {ate}")):
            r.append(b)
    return r


def situacao(
    tem: Sequence[Papel], procuras: Sequence[Linha]
) -> tuple[str, str]:
    """Resume o estado da pesquisa e a justificativa da classificação."""
    if any(imagem for _, imagem, _ in tem):
        return "tem", next(t for t, imagem, _ in tem if imagem)
    if tem:
        return (
            "indice",
            f"só o índice ou o resumo ({tem[0][0]}). Falta abrir a imagem",
        )
    acertou = [
        b
        for b in procuras
        if not buscas.falhou(b)
        and not buscas.ZERO.match(nomes.limpo(b["resultado"]))
        and b["resultado"]
    ]
    if acertou:
        return (
            "achado",
            (
                f"o diário diz que achou, em {acertou[0]['onde']}: "
                f'"{acertou[0]["resultado"]}". Falta guardar o papel'
            ),
        )
    aberta = next(
        (
            b
            for b in procuras
            if buscas.falhou(b) or b["falta"] or buscas.sem_teste(b)
        ),
        None,
    )
    if aberta is not None:
        motivo = (
            "o site falhou"
            if buscas.falhou(aberta)
            else f"falta ler {aberta['falta']}"
            if aberta["falta"]
            else "o zero não foi testado"
        )
        return "metade", f"busca pela metade, em {aberta['onde']}: {motivo}"
    if procuras:
        return (
            "zero",
            (
                f"já procurado em {len(procuras)} "
                f"{'lugar' if len(procuras) == 1 else 'lugares'}, sem "
                f"achar: {'; '.join(b['onde'] for b in procuras[:3])}"
            ),
        )
    return "nunca", "ninguém procurou ainda"


# ---------- o que cada papel resolve ----------


def nomeados(
    a: Arvore,
    pos: int,
    fato: str,
    de: int | None,
    ate: int | None,
    lugar: Linha | None,
    ja_tem_batismo: bool = False,
) -> list[int]:
    """Identifica as posições que o documento costuma mencionar."""
    civil = no_brasil(lugar) is not None and (ate or 0) >= CIVIL
    if fato == "nascimento":
        return ([] if ja_tem_batismo else [2 * pos, 2 * pos + 1]) + (
            list(range(4 * pos, 4 * pos + 4)) if civil else []
        )
    if fato == "óbito":  # o óbito da igreja só às vezes diz os pais
        return [2 * pos, 2 * pos + 1] if civil else []
    return [pos ^ 1, 2 * pos, 2 * pos + 1, 2 * (pos ^ 1), 2 * (pos ^ 1) + 1]


def resolve(a: Arvore, posicoes: Iterable[int]) -> tuple[int, list[str]]:
    """Calcula e explica a prioridade de esclarecer vínculos incertos."""
    peso, confirma, descobre = 0, [], 0
    for q in posicoes:
        if a.e_fora(q):
            continue
        d = a.dono(q)
        if d not in a.p:
            descobre += 1
        elif d in a.fracos and d not in a.vivas:
            x = a.fracos[d]
            peso += 2 + x["pendurados"]
            nivel = NIVEL.get(x["nivel"], x["nivel"])
            acima = x["pendurados"]
            detalhe = f", com {acima} acima" if acima else ""
            confirma.append(f"{a.nome(d)} ({nivel}{detalhe})")
    frases = []
    if confirma:
        frases.append(f"pode confirmar {' e '.join(confirma)}")
    if descobre:
        faltantes = "nome que falta" if descobre == 1 else "nomes que faltam"
        frases.append(f"pode dizer {descobre} {faltantes}")
    return peso + descobre, frases


def titulo(
    a: Arvore, pos: int, fato: str, civil: bool, lugar: Linha | None
) -> str:
    if fato == "casamento":
        par = pos ^ 1
        return (
            f"Casamento de {a.nome(pos)} com {a.nome(par)}"
            if par in a.p
            else f"Casamento de {a.nome(pos)}"
        )
    nascimento = (
        "Nascimento ou batismo"
        if no_brasil(lugar) is None
        else "Registro de nascimento"
        if civil
        else "Batismo"
    )
    return (
        f"{nascimento if fato == 'nascimento' else 'Óbito'} de {a.nome(pos)}"
    )


def da_arvore(
    pasta: Path | str,
    indice: Iterable[Linha] = (),
    diario: Iterable[Linha] = (),
    hoje: int = HOJE,
) -> Relatorio:
    """Prioriza documentos que podem esclarecer vínculos na árvore.

    Args:
        pasta: Diretório com as fichas da árvore.
        indice: Registros do índice de documentos.
        diario: Anotações das buscas já realizadas.
        hoje: Ano de referência para identificar quem pode estar vivo.

    Returns:
        Relatório com título, pessoas, contagem de vivos e documentos.
        Cada documento informa a situação, o motivo e onde procurar.
    """
    a, itens, pessoas, casamentos = Arvore(pasta, hoje), [], [], {}
    documentos, pesquisas = (
        PorNome(indice, "pessoas"),
        PorNome(mais_novas(diario), "procurei"),
    )
    for pos in a.mortos():
        dela = {
            "pos": pos,
            "nome": a.nome(pos),
            "anos": str(a.p[pos].get("anos") or ""),
            "papeis": {},
        }
        pessoas.append(dela)
        procuras = pesquisas.de(a.nomes(pos))
        for fato in FATOS:
            par = pos ^ 1
            if fato == "casamento":
                if pos == 1 or a.e_fora(par) or a.dono(par) in a.vivas:
                    continue
                if (
                    par in a.p and pos > par
                ):  # o casamento é um papel só, dos dois
                    dela["papeis"][fato] = casamentos.get(par, "")
                    continue
            de, ate, como, lugar = janela(a, pos, fato)
            tem = papeis(a, pos, fato, documentos, de, ate) or (
                papeis(a, par, fato, documentos, de, ate)
                if fato == "casamento" and par in a.p
                else []
            )
            estado, frase = situacao(tem, do_diario(fato, procuras, de, ate))
            civil = no_brasil(lugar) is not None and (de or 0) >= CIVIL
            so_batismo = (
                estado == "tem"
                and fato == "nascimento"
                and civil
                and all(b for _, _, b in tem)
            )
            peso, porque = resolve(
                a, nomeados(a, pos, fato, de, ate, lugar, so_batismo)
            )
            if (
                so_batismo and peso
                # o batismo diz os pais; o registro civil diz também os quatro
                # avós
            ):
                extra = situacao(
                    [],
                    [
                        b
                        for b in do_diario(fato, procuras, de, ate)
                        if "cartorio" in nomes.limpo(b["onde"] + b["li"])
                    ],
                )
                estado_item, frase = (
                    extra[0],
                    (
                        "o batismo já está em casa. O do cartório traz "
                        f"também os avós: {extra[1]}"
                    ),
                )
            else:
                estado_item = estado
            dela["papeis"][fato] = estado
            if fato == "casamento":
                casamentos[pos] = estado
            itens.append(
                {
                    "pos": pos,
                    "fato": fato,
                    "titulo": titulo(a, pos, fato, civil, lugar),
                    "situacao": estado_item,
                    "frase": frase,
                    "de": de,
                    "ate": ate,
                    "como": como,
                    "lugar": (lugar or {}).get("nome", ""),
                    "onde": onde(fato, de, ate, lugar),
                    "peso": peso,
                    "porque": porque,
                    "antes": a.nome(fraco)
                    if (fraco := a.caminho_fraco(pos)) is not None
                    else "",
                    "extra": bool(so_batismo and peso),
                }
            )
    faltam = [i for i in itens if i["situacao"] != "tem"]
    faltam.sort(
        key=lambda i: (
            bool(i["antes"]),
            i["situacao"] == "zero",
            -i["peso"],
            ORDEM[i["situacao"]],
            monta.ger(i["pos"]),
            i["pos"],
        )
    )
    return {
        "titulo": a.titulo,
        "pessoas": pessoas,
        "vivos": len({a.dono(q) for q in a.p} & a.vivas),
        "papeis": faltam,
    }


def da_lista(
    linhas: Iterable[Linha],
    indice: Iterable[Linha] = (),
    diario: Iterable[Linha] = (),
    hoje: int = HOJE,
) -> Relatorio:
    """Prioriza documentos quando a família ainda não montou uma árvore.

    Args:
        linhas: Registros de nomes.csv.
        indice: Registros do índice de documentos.
        diario: Anotações das buscas já realizadas.
        hoje: Ano de referência para identificar quem pode estar vivo.

    Returns:
        Relatório de pessoas e documentos sem posições na árvore.
    """
    itens, pessoas = [], []
    documentos, pesquisas = (
        PorNome(indice, "pessoas"),
        PorNome(mais_novas(diario), "procurei"),
    )
    linhas = [
        x
        for x in linhas
        if not x["tipo"] or nomes.limpo(x["tipo"]) == "familia"
    ]
    mortos = [
        x
        for x in linhas
        if x["morreu"]
        or (nomes.ano_de(x["nasceu"]) or hoje) <= hoje - nomes.VIVO
    ]
    sem_data = sum(
        not x["morreu"] and nomes.ano_de(x["nasceu"]) is None for x in linhas
    )
    vivos, nomes_dos_mortos, casais = (
        len(linhas) - len(mortos) - sem_data,
        {nomes.limpo(x["nome"]) for x in mortos},
        set(),
    )
    for x in mortos:
        nasc, morte = nomes.ano_de(x["nasceu"]), nomes.ano_de(x["morreu"])
        dela = {
            "pos": None,
            "nome": x["nome"],
            "anos": " a ".join(str(v) for v in (nasc, morte) if v is not None),
            "papeis": {},
        }
        pessoas.append(dela)
        nomes_dela, lugar = (
            [x["nome"], *nomes.partes(x["outras_formas"])],
            (nomes.partes(x["lugares"]) or [""])[0],
        )
        procuras = pesquisas.de(nomes_dela)
        regiao = next(
            (
                u
                for t in reversed(re.split(r"[,/(]", lugar))
                for u in [UFS.get(arquivos.apelido(t), arquivos.apelido(t))]
                if u in UFS.values()
            ),
            "",
        )
        casal = frozenset((nomes.limpo(x["nome"]), nomes.limpo(x["conjuge"])))
        com_par = (
            nomes.limpo(x["conjuge"]) in nomes_dos_mortos
            and casal not in casais
        )
        casais.add(casal)
        for fato, de in (
            ("nascimento", nasc),
            *([("casamento", None)] if com_par else []),
            ("óbito", morte),
        ):
            ate = de
            estado, frase = situacao(
                do_indice(
                    nomes_dela, fato, documentos.de(nomes_dela), de, ate
                ),
                do_diario(fato, procuras, de, ate),
            )
            dela["papeis"][fato] = estado
            if estado != "tem":
                itens.append(
                    {
                        "pos": None,
                        "fato": fato,
                        "titulo": {
                            "nascimento": "Nascimento ou batismo de ",
                            "casamento": "Casamento de ",
                            "óbito": "Óbito de ",
                        }[fato]
                        + x["nome"]
                        + (
                            f" com {x['conjuge']}"
                            if fato == "casamento"
                            else ""
                        ),
                        "situacao": estado,
                        "frase": frase,
                        "de": de,
                        "ate": ate,
                        "como": "",
                        "lugar": lugar,
                        "onde": onde(fato, de, ate, {"regiao": regiao}),
                        "peso": 0 if x["pais"] else 2,
                        "porque": []
                        if x["pais"]
                        else ["pode dizer os pais, que faltam na lista"],
                        "antes": "",
                        "extra": False,
                        "_ano": nasc or morte or 0,
                    }
                )
    itens.sort(
        key=lambda i: (
            i["situacao"] == "zero",
            -i["peso"],
            -i.pop("_ano"),
            ORDEM[i["situacao"]],
        )
    )
    return {
        "titulo": "Sua lista de nomes",
        "pessoas": pessoas,
        "vivos": vivos,
        "sem_data": sem_data,
        "papeis": itens,
    }


# ---------- o que a pessoa lê ----------


def quando(i: Item) -> str:
    if i["de"] is None:
        return "ano desconhecido"
    if i["de"] == i["ate"]:
        return str(i["de"])
    return (
        i["como"]
        if i["como"].startswith("por volta")
        else f"entre {i['de']} e {i['ate']}, {i['como']}"
    )


def conta_um(i: Item, n: int | None = None) -> list[str]:
    r = [
        (
            f"{f'{n}. ' if n is not None else ''}{i['titulo']} "
            f"({', '.join(x for x in (quando(i), i['lugar']) if x)})"
        )
    ]
    if i["porque"]:
        r.append(f"   Por quê: {'. E '.join(i['porque'])}.")
    if i["antes"]:
        r.append(
            f"   Antes: o passo até {i['antes']} ainda é fraco. "
            "Confirme esse primeiro."
        )
    return [*r, f"   Onde: {i['onde']}.", f"   Situação: {i['frase']}."]


def resumo(r: Relatorio) -> list[str]:
    total = len(r["pessoas"])
    falecidos = (
        "pessoa que já morreu" if total == 1 else "pessoas que já morreram"
    )
    linhas = [
        (
            f"{r['titulo']}: {total} {falecidos}. "
            f"Gente viva não entra ({r['vivos']})."
        )
    ]
    posicoes = {p["pos"] for p in r["pessoas"]}
    for fato in FATOS:
        # o casamento é um papel só para os dois: conta uma vez
        s = [
            p["papeis"][fato]
            for p in r["pessoas"]
            if p["papeis"].get(fato, "")
            and not (
                fato == "casamento"
                and p["pos"] is not None
                and p["pos"] % 2
                and p["pos"] - 1 in posicoes
            )
        ]
        if s:
            linhas.append(
                f"  {fato:<11} {s.count('tem')} de {len(s)} em casa"
                + (
                    f", {s.count('indice')} só no índice"
                    if "indice" in s
                    else ""
                )
            )
    if r.get("sem_data", 0):
        linhas.append(
            f"  {r['sem_data']} sem data nenhuma ficaram de fora: "
            "podem estar vivas. Pergunte à família."
        )
    return linhas


def main(argv: Sequence[str] | None = None) -> None:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument(
        "--dados",
        type=Path,
        default=CASA / "arvore" / "dados",
        help="pasta com pessoas.json",
    )
    ap.add_argument("--pessoa", help="só os papéis de uma pessoa")
    ap.add_argument(
        "--todos", action="store_true", help="uma linha por pessoa"
    )
    ap.add_argument(
        "--quantos", type=int, default=10, help="quantos papéis mostrar (10)"
    )
    ap.add_argument("--json", action="store_true", help="imprime tudo em JSON")
    o = ap.parse_args(argv)
    da_casa = o.dados.resolve() == (CASA / "arvore" / "dados").resolve()
    indice, diario = (
        (arquivos.ler(CASA), buscas.ler(buscas.DIARIO))
        if da_casa
        else ([], [])
    )
    if (o.dados / "pessoas.json").is_file():
        r = da_arvore(o.dados, indice, diario)
    elif da_casa and nomes.ler():
        r = da_lista(nomes.ler(), indice, diario)
    else:
        sys.exit(
            f"Não achei {o.dados / 'pessoas.json'} nem "
            "minha-familia/nomes.csv. Comece pela lista de nomes: "
            'python3 ferramentas/nomes.py anotar "NOME"'
        )
    if o.pessoa:
        quem = [
            p
            for p in r["pessoas"]
            if tem_nome([p["nome"]], o.pessoa)
            or tem_nome([o.pessoa], p["nome"])
        ]
        if not quem:
            sys.exit(
                f'"{o.pessoa}" não está entre as pessoas que já '
                "morreram desta família."
            )
        r["pessoas"] = quem
        r["papeis"] = [
            i
            for i in r["papeis"]
            if any(
                i["pos"] == p["pos"]
                or (
                    i["fato"] == "casamento"
                    and p["pos"]
                    and i["pos"] == p["pos"] ^ 1
                )
                for p in quem
            )
            and (
                i["pos"] is not None
                or any(p["nome"] in i["titulo"] for p in quem)
            )
        ]
    if o.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return
    print("\n".join(resumo(r)))
    if o.todos:
        sinal = {
            "tem": "em casa",
            "indice": "só índice",
            "achado": "guardar",
            "metade": "pela metade",
            "zero": "não achado",
            "nunca": "falta",
            "": "falta",
        }
        print()
        for p in r["pessoas"]:
            print(
                (
                    f"{p['nome']}"
                    f"{f' ({p_anos})' if (p_anos := p['anos']) else ''}:"
                    " "
                )
                + "; ".join(f"{f} {sinal[s]}" for f, s in p["papeis"].items())
            )
        return
    lista = r["papeis"] if o.pessoa else r["papeis"][: max(o.quantos, 1)]
    print(
        "\nNão falta nenhum papel."
        if not lista
        else (
            f"\n{'O que falta' if o.pessoa else 'Comece por estes'}. O "
            "papel que tira mais dúvida vem primeiro.\n"
        )
    )
    print(
        "\n\n".join("\n".join(conta_um(i, n)) for n, i in enumerate(lista, 1))
    )
    if len(r["papeis"]) > len(lista):
        print(
            f"\nHá mais {len(r['papeis']) - len(lista)}. Veja com "
            f"--quantos {len(r['papeis'])}, ou uma linha por pessoa "
            "com --todos."
        )


if __name__ == "__main__":
    for saida in (
        sys.stdout,
        sys.stderr,
    ):  # o Windows usa outra letra por padrão, e o acento quebra
        configura = getattr(saida, "reconfigure", None)
        if callable(configura):
            configura(encoding="utf-8", errors="replace")
    main()
