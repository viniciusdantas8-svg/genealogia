#!/usr/bin/env python3
"""Importa e exporta dados genealógicos em GEDCOM 5.5.1 e 7.0.

O comando importar lê um arquivo .ged e cria ou completa a lista de nomes,
a árvore ou ambas. O comando exportar grava a árvore em GEDCOM 5.5.1.

Exemplos a partir da raiz do projeto:
    python3 ferramentas/gedcom.py importar familia.ged --para-nomes nomes.csv
    python3 ferramentas/gedcom.py importar familia.ged --para-arvore dados
    python3 ferramentas/gedcom.py exportar dados familia.ged
    python3 ferramentas/gedcom.py exportar dados publica.ged --sem-vivos

Use --raiz @I1@ na importação para escolher a pessoa inicial da árvore.
A lista de nomes exclui pessoas possivelmente vivas. Na árvore, ficam
apenas nome e sexo dessas pessoas. A opção --sem-vivos oculta também
os nomes na exportação. A importação ignora notas ou fontes de falecidos
que mencionem pessoas vivas identificadas no arquivo.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import sys
from collections import deque
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "arvore"))
import monta
import nomes
import tabela_csv

MESES_GED = {
    "JAN": 1,
    "FEB": 2,
    "MAR": 3,
    "APR": 4,
    "MAY": 5,
    "JUN": 6,
    "JUL": 7,
    "AUG": 8,
    "SEP": 9,
    "OCT": 10,
    "NOV": 11,
    "DEC": 12,
}
NUM_MES_GED = {v: k for k, v in MESES_GED.items()}
MESES_PT = [
    "",
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
]
# "12 de março de 1890", "1º de maio de 1890" e "março de 1890"
DATA_POR_EXTENSO = re.compile(
    (
        rf"\b(?:(\d{{1,2}})[ºo°]?\s+de\s+)?({'|'.join(MESES_PT[1:])}|"
        rf"marco)\s+de\s+(\d{{4}})\b"
    ),
    re.IGNORECASE,
)
NIVEL_ROTULO = {
    "provado": "Provado",
    "certo": "Certeza da família",
    "provavel": "Provável",
    "familia": "Memória da família",
    "pista": "Pista",
}
SUFIXOS_NOME = {
    "filho",
    "filha",
    "neto",
    "neta",
    "junior",
    "júnior",
    "sobrinho",
    "sobrinha",
    "segundo",
    "terceiro",
}

# Diacríticos ANSEL mais comuns em português (o combinador vem antes da letra)
ANSEL_COMB = {
    "\xe1": "\u0300",
    "\xe2": "\u0301",
    "\xe3": "\u0302",
    "\xe4": "\u0303",
    "\xe8": "\u0308",
    "\xf0": "\u0327",
}


class DataGed(TypedDict):
    ano: int | None
    data: str | None
    texto: str
    lugar: str


class EventoGed(DataGed):
    tag: str
    val: str


class PessoaGed(TypedDict):
    id: str
    nome: str
    outros_nomes: list[str]
    sexo: str
    nasc: EventoGed | None
    morte: EventoGed | None
    notas: list[str]
    fontes: list[str]
    famc: list[str]
    fams: list[str]


class FamiliaBase(TypedDict):
    id: str
    husb: str
    wife: str
    chil: list[str]


class FamiliaGed(FamiliaBase):
    casamento: DataGed | None


class FamiliaSaida(FamiliaBase):
    marr: tuple[str, str] | None


class _Opcionais(TypedDict, total=False):
    nomes_completados: int
    raiz: str


class ResumoImportacao(_Opcionais):
    total_gedcom: int
    vivos: int
    nomes_novos: int
    arvore_pessoas: int
    implexos: int
    lugares_encontrados: list[str]
    backup: str | None
    textos_retirados: int


class ResumoExportacao(TypedDict):
    pessoas: int
    familias: int
    fontes: int
    avisos: list[str]


Pessoas = dict[str, PessoaGed]
Familias = dict[str, FamiliaGed]


def decodificar_gedcom(bruto: bytes) -> str:
    """Decodifica GEDCOM em UTF-8, UTF-16, CP1252 ou ANSEL básico."""
    if bruto[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return bruto.decode("utf-16", errors="replace")
    if bruto.startswith(b"\xef\xbb\xbf"):
        return bruto.decode("utf-8-sig")
    try:
        texto = bruto.decode("utf-8")
        if re.search(r"(?m)^1 CHAR\s+ANSEL\b", texto):
            return _converter_ansel(bruto.decode("latin-1"))
        return texto
    except UnicodeDecodeError:
        texto = bruto.decode("latin-1")
        if re.search(r"(?m)^1 CHAR\s+ANSEL\b", texto):
            return _converter_ansel(texto)
        return bruto.decode("cp1252", errors="replace")


def _converter_ansel(texto: str) -> str:
    import unicodedata

    saida: list[str] = []
    i = 0
    while i < len(texto):
        ch = texto[i]
        if ch in ANSEL_COMB and i + 1 < len(texto):
            saida.append(
                unicodedata.normalize("NFC", texto[i + 1] + ANSEL_COMB[ch])
            )
            i += 2
        else:
            saida.append(ch)
            i += 1
    return "".join(saida)


def _limpar_nome_ged(valor: str) -> str:
    return " ".join((valor or "").replace("/", " ").split())


def parse_data_ged(texto: str) -> tuple[int | None, str | None, str]:
    """Interpreta uma data GEDCOM sem perder a indicação de incerteza.

    Args:
        texto: Data como "12 NOV 1899", "ABT 1901" ou "BET 1880 AND 1885".

    Returns:
        Uma tupla com ano, data brasileira e descrição em português. Para
        intervalos, o ano final evita superestimar a idade da pessoa.
    """
    raw = " ".join((texto or "").strip().split())
    if not raw:
        return None, None, ""
    up = raw.upper()
    m_bet = re.match(
        r"^(?:BET\s+.*?(\d{4}).*?AND|FROM\s+.*?(\d{4}).*?TO)\s+.*?(\d{4})", up
    )
    if m_bet:
        a1, a2 = int(m_bet.group(1) or m_bet.group(2)), int(m_bet.group(3))
        return max(a1, a2), None, f"entre {a1} e {a2}"
    m = re.match(r"^(ABT|EST|CAL|BEF|AFT|FROM)\s+(.+)$", up)
    pref, resto = (m.group(1), m.group(2)) if m else ("", up)
    if pref == "FROM":
        pref = "AFT"
    m_dmy = re.match(r"^(\d{1,2})\s+([A-Z]{3})\s+(\d{4})$", resto)
    if m_dmy and m_dmy.group(2) in MESES_GED:
        d, ms, a = (
            int(m_dmy.group(1)),
            MESES_GED[m_dmy.group(2)],
            int(m_dmy.group(3)),
        )
        data_br = f"{d:02d}/{ms:02d}/{a:04d}"
        if not pref:
            return a, data_br, data_br
        rot = {
            "ABT": "por volta de",
            "EST": "por volta de",
            "CAL": "por volta de",
            "BEF": "antes de",
            "AFT": "depois de",
        }[pref]
        return a, None, f"{rot} {data_br}"
    m_my = re.match(r"^([A-Z]{3})\s+(\d{4})$", resto)
    if m_my and m_my.group(1) in MESES_GED:
        ms, a = MESES_GED[m_my.group(1)], int(m_my.group(2))
        data_br = f"{ms:02d}/{a:04d}"
        if not pref:
            return a, data_br, f"{MESES_PT[ms]} de {a}"
        rot = {
            "ABT": "por volta de",
            "EST": "por volta de",
            "CAL": "por volta de",
            "BEF": "antes de",
            "AFT": "depois de",
        }[pref]
        return a, None, f"{rot} {MESES_PT[ms]} de {a}"
    m_y = re.search(r"\b(\d{4})\b", resto)
    if m_y:
        a = int(m_y.group(1))
        if not pref:
            return a, None, str(a)
        rot = {
            "ABT": "por volta de",
            "EST": "por volta de",
            "CAL": "por volta de",
            "BEF": "antes de",
            "AFT": "depois de",
        }[pref]
        return a, None, f"{rot} {a}"
    return None, None, raw


def _mes(nome: str) -> int:
    return MESES_PT.index(nome.lower().replace("marco", "março"))


def _qualificador_antes(texto: str, inicio: int) -> str:
    """Identifica BEF, AFT ou ABT imediatamente antes da data."""
    antes = texto[:inicio].lower()
    antes = re.sub(
        (
            r"(?:\d{1,2}\s+de\s+)?(?:janeiro|fevereiro|março|marco|"
            r"abril|maio|junho|julho|agosto|setembro|outubro|novembro|"
            r"dezembro)\s+de\s+$"
        ),
        "",
        antes,
    )
    if re.search(r"antes\s+de\s+$", antes):
        return "BEF "
    if re.search(r"(?:depois\s+de|após)\s+$", antes):
        return "AFT "
    if re.search(r"(?:(?:por volta|cerca)\s+de|c\.)\s+$", antes):
        return "ABT "
    return ""


def para_data_ged(
    data: str | None = None,
    ano: int | str | None = None,
    texto: str | None = None,
) -> str:
    """Converte datas brasileiras em GEDCOM sem inventar precisão."""
    txt = str(texto or "")
    s = str(data or "").strip()
    # Quando o campo estruturado 'data' está preenchido, a data é exata:
    # nunca aplica prefixo do texto.
    if s:
        m = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", s)
        if m:
            d, ms, a = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if 1 <= ms <= 12:
                return f"{d} {NUM_MES_GED[ms]} {a}"
        m_my = re.search(r"\b(\d{1,2})/(\d{4})\b", s)
        if m_my:
            ms, a = int(m_my.group(1)), int(m_my.group(2))
            if 1 <= ms <= 12:
                return f"{NUM_MES_GED[ms]} {a}"
    # Só aproveita DD/MM/AAAA do texto se não houver 'ano' ou se o ano da
    # data bater com 'ano'.
    if txt:
        m = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", txt)
        if m:
            d, ms, a = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if 1 <= ms <= 12 and (ano is None or a == ano):
                return (
                    f"{_qualificador_antes(txt, m.start())}{d} "
                    f"{NUM_MES_GED[ms]} {a}"
                )
        m_my = re.search(r"\b(\d{1,2})/(\d{4})\b", txt)
        if m_my:
            ms, a = int(m_my.group(1)), int(m_my.group(2))
            if 1 <= ms <= 12 and (ano is None or a == ano):
                return (
                    f"{_qualificador_antes(txt, m_my.start())}"
                    f"{NUM_MES_GED[ms]} {a}"
                )
        for m in DATA_POR_EXTENSO.finditer(txt):
            dia, mes, a = m.group(1), _mes(m.group(2)), int(m.group(3))
            if ano is None or a == ano:
                return (
                    f"{_qualificador_antes(txt, m.start())}"
                    f"{f'{int(dia)} ' if dia else ''}{NUM_MES_GED[mes]} "
                    f"{a}"
                )
    m_ent = re.search(r"entre\s+(\d{4})\s+e\s+(\d{4})", txt, re.IGNORECASE)
    if m_ent:
        return f"BET {m_ent.group(1)} AND {m_ent.group(2)}"
    a = ano or monta.ano_de(txt)
    if a not in (None, 0, ""):
        m_a = re.search(rf"\b{a}\b", txt)
        pref = _qualificador_antes(txt, m_a.start()) if m_a else ""
        return f"{pref}{a}"
    return ""


def _anos_para_ged(texto_anos: str) -> tuple[str, str, bool]:
    """Extrai nascimento, óbito e indicação de morte sem data do resumo."""
    t = str(texto_anos or "").strip()
    if not t:
        return "", "", False
    # as contas abaixo leem "12/3/1890" e "3/1890": passa a data por extenso
    # para número
    low = DATA_POR_EXTENSO.sub(
        lambda m: "/".join(filter(None, (m[1], str(_mes(m[2])), m[3]))),
        t.lower(),
    )
    if re.match(r"^(?:citad[oa]|casad[oa]|casou|vivia)\b", low):
        return "", "", False

    def qual(trecho: str) -> str:
        if re.search(r"(?:(?:por volta|cerca)\s+de|c\.)\s*$", trecho):
            return "ABT "
        if re.search(r"antes\s+de\s*$", trecho):
            return "BEF "
        if re.search(r"(?:depois\s+de|após)\s*$", trecho):
            return "AFT "
        return ""

    m_faixa = re.match(
        (
            r"^\s*((?:(?:por volta|cerca|antes|depois)\s+de\s+|após\s+|"
            r"c\.\s+)?)(\d{4})\s*(?:a|até|-|\u2013)\s*((?:(?:por volta|"
            r"cerca|antes|depois)\s+de\s+|após\s+|c\.\s+)?)(\d{4})\b"
        ),
        low,
    )
    if m_faixa:
        return (
            f"{qual(m_faixa.group(1))}{m_faixa.group(2)}",
            f"{qual(m_faixa.group(3))}{m_faixa.group(4)}",
            False,
        )

    m_bebe = re.match(
        (
            r"^\s*((?:(?:por volta|cerca)\s+de\s+|c\.\s+)?)(\d{4})\b."
            r"*morreu\s+beb[êe]"
        ),
        low,
    )
    if m_bebe:
        d = f"{qual(m_bebe.group(1))}{m_bebe.group(2)}"
        return d, d, False

    def formatar_parte(pref_raw: str, data_str: str) -> str:
        p = qual(pref_raw)
        if "/" in data_str:
            dg = para_data_ged(data_str)
            return f"{p}{dg}" if dg else ""
        return f"{p}{data_str}"

    n_ged, m_ged, sem_data = "", "", False
    m_n = re.search(
        (
            r"\b(?:nasceu|nascid[oa]|batizad[oa])\s+(?:em\s+)?((?:(?:por"
            r" volta|cerca|antes|depois)\s+de\s+|após\s+|c\."
            r"\s+)?)((?:\d{1,2}/)?(?:\d{1,2}/)?\d{4})\b"
        ),
        low,
    )
    if m_n:
        n_ged = formatar_parte(m_n.group(1), m_n.group(2))
    m_m = re.search(
        (
            r"\b(?:morreu|faleceu|já falecid[oa])\s+(?:em\s+)?((?:(?:por"
            r" volta|cerca|antes|depois)\s+de\s+|após\s+|c\."
            r"\s+)?)((?:\d{1,2}/)?(?:\d{1,2}/)?\d{4})\b"
        ),
        low,
    )
    if m_m:
        m_ged = formatar_parte(m_m.group(1), m_m.group(2))
    elif re.search(r"\b(?:morreu|faleceu|já falecid[oa])\b", low):
        sem_data = True

    if (
        not n_ged and not sem_data
    ):  # "cerca de 1859", sozinho ou antes de ", morreu antes de 1921"
        m_so = re.fullmatch(
            (
                r"((?:(?:por volta|cerca|antes|depois)\s+de\s+|após\s+|"
                r"c\.\s+)?)(\d{4})\??(?:,\s*morreu\b.*)?"
            ),
            low,
        )
        if m_so:
            n_ged = f"{qual(m_so.group(1))}{m_so.group(2)}"
    return n_ged, m_ged, sem_data


class _NoGed(TypedDict):
    xref: str | None
    tag: str
    val: str
    filhos: list[_NoGed]


_LINHA_GED = re.compile(
    r"^(\d+)\s+(?:(@[^@]+@)\s+)?([A-Za-z0-9_]+)(?: (.*))?$"
)


def parse_gedcom(
    texto: str,
) -> tuple[Pessoas, Familias, dict[str, dict[str, str]]]:
    """Organiza registros GEDCOM e resolve referências a notas compartilhadas.

    Args:
        texto: Conteúdo do arquivo GEDCOM já decodificado.

    Returns:
        Uma tupla de dicionários de pessoas, famílias e fontes, indexados
        pelos identificadores do arquivo.
    """
    raizes: list[_NoGed] = []
    pilha: list[_NoGed] = []
    partes: list[str] = []
    for raw in texto.splitlines():
        linha = raw.lstrip()
        if not linha:
            continue
        m = _LINHA_GED.match(linha)
        if not m:
            continue
        nivel = int(m[1])
        xref, tag, valor = m[2], m[3].upper(), m[4] or ""
        if tag in ("CONT", "CONC") and pilha:
            # Uma nota longa pode vir em milhares de linhas. Junte o texto
            # uma só vez.
            if tag == "CONT":
                partes.append("\n")
            partes.append(valor)
            continue
        if partes:
            pilha[-1]["val"] += "".join(partes)
            partes.clear()
        no: _NoGed = {"xref": xref, "tag": tag, "val": valor, "filhos": []}
        while len(pilha) > nivel:
            pilha.pop()
        if pilha:
            pilha[-1]["filhos"].append(no)
        else:
            raizes.append(no)
        pilha.append(no)
    if partes:
        pilha[-1]["val"] += "".join(partes)

    def primeiro(no: _NoGed, tag: str) -> _NoGed | None:
        for filho in no["filhos"]:
            if filho["tag"] == tag:
                return filho
        return None

    def todos(no: _NoGed, tag: str) -> list[_NoGed]:
        return [f for f in no["filhos"] if f["tag"] == tag]

    notas_globais = {}
    for r in raizes:
        if r["tag"] in ("NOTE", "SNOTE") and r["xref"] is not None:
            notas_globais[r["xref"]] = r["val"].strip()

    def resolver_nota(valor: str) -> str:
        v = (valor or "").strip()
        if v.startswith("@") and v.endswith("@") and v in notas_globais:
            return notas_globais[v]
        return v

    fontes = {}
    for r in raizes:
        if r["tag"] == "SOUR" and r["xref"] is not None:
            tit = primeiro(r, "TITL")
            aut = primeiro(r, "AUTH")
            nota = primeiro(r, "NOTE") or primeiro(r, "SNOTE")
            fontes[r["xref"]] = {
                "id": r["xref"],
                "titulo": (tit["val"] if tit else "").strip()
                or f"Fonte {r['xref'].strip('@')}",
                "autor": (aut["val"] if aut else "").strip(),
                "nota": resolver_nota(nota["val"] if nota else ""),
            }

    def ler_evento(pessoa: _NoGed, tags: tuple[str, ...]) -> EventoGed | None:
        # Prefere o primeiro evento datado sem misturar o lugar de outro
        # evento.
        primeiro_evento = com_info = None
        for t in tags:
            for ev in todos(pessoa, t):
                d_no = primeiro(ev, "DATE")
                p_no = primeiro(ev, "PLAC")
                ano, data_br, txt = parse_data_ged(d_no["val"] if d_no else "")
                lugar = (p_no["val"] if p_no else "").strip()
                valor = ev["val"].strip().upper()
                evento: EventoGed = {
                    "tag": t,
                    "ano": ano,
                    "data": data_br,
                    "texto": txt,
                    "lugar": lugar,
                    "val": valor,
                }
                if ano is not None:
                    return evento
                if primeiro_evento is None:
                    primeiro_evento = evento
                if com_info is None and (
                    valor == "Y" or (valor != "N" and (txt or lugar))
                ):
                    com_info = evento
        return com_info or primeiro_evento

    pessoas: Pessoas = {}
    for r in raizes:
        if r["tag"] != "INDI" or r["xref"] is None:
            continue
        nomes_raw = [
            nome
            for n in todos(r, "NAME")
            if (nome := _limpar_nome_ged(n["val"]))
        ]
        nome = nomes_raw[0] if nomes_raw else r["xref"].strip("@")
        outros = nomes_raw[1:]
        sexo_no = primeiro(r, "SEX")
        sexo = sexo_no["val"].strip().upper()[:1] if sexo_no else ""
        if sexo not in ("M", "F"):
            sexo = ""

        nasc = ler_evento(r, ("BIRT", "CHR", "BAPM"))
        morte = ler_evento(r, ("DEAT", "BURI"))
        notas = []
        for n in todos(r, "NOTE") + todos(r, "SNOTE"):
            txt_n = resolver_nota(n["val"])
            if txt_n:
                notas.append(txt_n)
        sours = [
            s["val"].strip() for s in todos(r, "SOUR") if s["val"].strip()
        ]
        for ev in r["filhos"]:
            for s in todos(ev, "SOUR"):
                if s["val"].strip() and s["val"].strip() not in sours:
                    sours.append(s["val"].strip())
        pessoas[r["xref"]] = {
            "id": r["xref"],
            "nome": nome,
            "outros_nomes": outros,
            "sexo": sexo,
            "nasc": nasc,
            "morte": morte,
            "notas": notas,
            "fontes": sours,
            "famc": [
                f["val"].strip() for f in todos(r, "FAMC") if f["val"].strip()
            ],
            "fams": [
                f["val"].strip() for f in todos(r, "FAMS") if f["val"].strip()
            ],
        }

    familias: Familias = {}
    for r in raizes:
        if r["tag"] != "FAM" or r["xref"] is None:
            continue
        marr = primeiro(r, "MARR")
        cas: DataGed | None = None
        if marr:
            d_no, p_no = primeiro(marr, "DATE"), primeiro(marr, "PLAC")
            ano, data_br, txt = parse_data_ged(d_no["val"] if d_no else "")
            cas = {
                "ano": ano,
                "data": data_br,
                "texto": txt,
                "lugar": (p_no["val"] if p_no else "").strip(),
            }
        marido, esposa = primeiro(r, "HUSB"), primeiro(r, "WIFE")
        familias[r["xref"]] = {
            "id": r["xref"],
            "husb": marido["val"].strip() if marido else "",
            "wife": esposa["val"].strip() if esposa else "",
            "chil": [
                c["val"].strip() for c in todos(r, "CHIL") if c["val"].strip()
            ],
            "casamento": cas,
        }
    return pessoas, familias, fontes


def _tem_obito_confirmado(morte: EventoGed | None) -> bool:
    """Exige Y, data ou lugar no registro de óbito ou sepultamento."""
    if not morte:
        return False
    if morte.get("val") == "N":
        return False
    return bool(
        morte.get("ano")
        or morte.get("texto")
        or morte.get("lugar")
        or morte.get("val") == "Y"
    )


def _ano_com_limite_superior(ev: DataGed | None) -> int | None:
    """Retorna o ano limite ou None para datas abertas como AFT e FROM."""
    if not ev or ev.get("ano") in (None, 0):
        return None
    if str(ev.get("texto") or "").lower().startswith("depois de "):
        return None
    return ev["ano"]


def _pai_ou_mae_morreu_antes_de(
    ano: int, p: PessoaGed, pessoas: Pessoas, familias: Familias
) -> bool:
    """Verifica se o óbito de um dos pais tem data limite anterior ao ano."""
    for fid in p["famc"]:
        fam = familias.get(fid) or {}
        for gid in (fam.get("husb"), fam.get("wife")):
            morte = pessoas[gid].get("morte") if gid in pessoas else None
            if (
                _tem_obito_confirmado(morte)
                and (_ano_com_limite_superior(morte) or ano) < ano
            ):
                return True
    return False


def _pessoa_viva(
    p: PessoaGed, pessoas: Pessoas, familias: Familias, hoje: int
) -> bool:
    """Aplica a regra dos 110 anos a pessoas sem óbito confirmado."""
    if _tem_obito_confirmado(p.get("morte")):
        return False
    nasc_ano = _ano_com_limite_superior(p.get("nasc"))
    if nasc_ano is None and _pai_ou_mae_morreu_antes_de(
        hoje - nomes.VIVO, p, pessoas, familias
    ):
        return False  # nasceu, no máximo, no ano seguinte ao da morte
    if nasc_ano is not None:
        return nasc_ano > hoje - nomes.VIVO
    # Sem nascimento com teto nem óbito: exige, há pelo menos 100 anos, o
    # casamento dela ou o nascimento, o casamento
    # ou a morte de um descendente: filho, neto, bisneto (pessoa teria mais
    # de 110 hoje)
    abertas, vistas = list(p["fams"]), set()
    while abertas:
        fid = abertas.pop()
        fam = familias.get(fid)
        if (
            not fam or fid in vistas
            # família repetida: casamento entre parentes, ou laço por erro no
            # arquivo
        ):
            continue
        vistas.add(fid)
        eventos = [fam.get("casamento")]
        for cid in fam["chil"]:
            filho = pessoas.get(cid)
            if filho:
                eventos += [
                    filho.get("nasc"),
                    filho["morte"]
                    if _tem_obito_confirmado(filho.get("morte"))
                    else None,
                ]
                abertas += filho["fams"]
        if any(
            ano is not None and ano <= hoje - 100
            for ano in map(_ano_com_limite_superior, eventos)
        ):
            return False
    return True


def _verbo_evento(ev: EventoGed, sexo: str) -> str | None:
    """Distingue batismo de nascimento e sepultamento de óbito."""
    verbo = {"CHR": "batizad", "BAPM": "batizad", "BURI": "foi sepultad"}.get(
        ev.get("tag")
    )
    return verbo and verbo + ("a" if sexo == "F" else "o")


def _anos_resumo(p: PessoaGed) -> str | None:
    """Resume os anos de vida preservando aproximações e limites."""
    nasc, morte = p.get("nasc"), p.get("morte")
    n = nasc.get("ano") if nasc else None
    m = morte.get("ano") if morte and _tem_obito_confirmado(morte) else None
    cerca = bool(
        nasc and str(nasc.get("texto") or "").startswith("por volta de ")
    )
    duvida = (
        re.match(
            r"(antes de|por volta de) (.+)", str(morte.get("texto") or "")
        )
        if m not in (None, 0) and morte
        else None
    )
    batismo = nasc is not None and nasc.get("tag") in ("CHR", "BAPM")
    if (
        n not in (None, 0)
        and m not in (None, 0)
        and not duvida
        and not batismo
    ):
        return f"{'cerca de ' if cerca else ''}{n} a {m}"
    if (
        m is not None
        and duvida
        and duvida.group(1) == "antes de"
        and duvida.group(2) != str(m)
    ):
        # "antes de 12/11/1921" pode ser em 1921: só com o ano, o certo é
        # "antes de 1922"
        m += 1
    if batismo:
        inicio = (
            f"{_verbo_evento(nasc, p['sexo'])} "
            f"{'por volta de' if cerca else 'em'} {n}"
        )
    else:
        inicio = f"{'cerca de' if cerca else 'nasceu em'} {n}"
    fim = f"morreu {duvida.group(1) if duvida else 'em'} {m}"
    return (
        ", ".join(
            texto
            for ano, texto in ((n, inicio), (m, fim))
            if ano not in (None, 0)
        )
        or None
    )


def _texto_evento(
    ev: EventoGed | None, sexo: str = ""
) -> dict[str, str | int | None] | None:
    if not ev:
        return None
    if ev.get("tag") in ("DEAT", "BURI") and not _tem_obito_confirmado(ev):
        return None
    partes = [
        x
        for x in (
            ev.get("texto"),
            f"em {ev['lugar']}" if ev.get("lugar") else "",
        )
        if x
    ]
    if not partes and ev.get("tag") in ("DEAT", "BURI"):
        return {"texto": "Já morreu", "ano": None, "lugar": None}
    if not partes:
        return None
    texto, verbo = ", ".join(partes), _verbo_evento(ev, sexo)
    if verbo is not None:
        liga = (
            "em "
            if ev.get("texto")
            and not re.match(r"(?:entre|antes|depois|por volta)\b", texto)
            else ""
        )
        texto = f"{verbo} {liga}{texto}"
    return {"texto": texto, "ano": ev.get("ano"), "lugar": None}


def _cita_vivo(pessoas: Pessoas, vivos_ids: set[str]) -> Callable[[str], bool]:
    """Cria uma função que identifica menções a pessoas possivelmente vivas.

    Considera nomes completos, prenomes com um sobrenome e prenomes
    isolados que nenhum falecido compartilha. Em caso de dúvida, mantém
    a nota apenas no GEDCOM original.
    """

    def partes(nome: str) -> list[str]:
        return [w for w in re.split(r"[\W_]+", monta.dobra(nome).lower()) if w]

    # Para cada primeiro nome, teste uma vez por comprimento distinto,
    # mesmo quando há centenas de homônimos. O índice fica só nesta importação.
    vivos: dict[str, set[tuple[str, ...]]] = {}
    mortos: dict[str, set[tuple[str, ...]]] = {}
    sobrenomes: dict[str, set[str]] = {}
    tamanhos: dict[str, set[int]] = {}
    for identificador, pessoa in pessoas.items():
        vivo = identificador in vivos_ids
        indice = vivos if vivo else mortos
        for nome in (pessoa["nome"], *pessoa["outros_nomes"]):
            t = tuple(partes(nome))
            if not t:
                continue
            indice.setdefault(t[0], set()).add(t)
            if vivo:
                sobrenomes.setdefault(t[0], set()).update(t[1:])
            if len(t) > 1:
                tamanhos.setdefault(t[0], set()).add(len(t))
    ordem = {k: sorted(v, reverse=True) for k, v in tamanhos.items()}

    def cita(texto: str) -> bool:
        achados = [
            (w.group().lower(), w.group()[0].isupper())
            for w in re.finditer(r"[^\W_]+", monta.dobra(str(texto or "")))
        ]
        w = [a for a, _ in achados]
        for i, (palavra, maiuscula) in enumerate(achados):
            candidatos = vivos.get(palavra)
            if candidatos is None:
                continue
            falecidos = mortos.get(palavra)
            # O nome completo mais longo prevalece. Em empate vale o falecido.
            for tamanho in ordem.get(palavra, ()):
                if i + tamanho > len(w):
                    continue
                trecho = tuple(w[i : i + tamanho])
                if falecidos is not None and trecho in falecidos:
                    break
                if trecho in candidatos:
                    return True
            else:
                if maiuscula and falecidos is None:
                    return True
                for x in w[i + 1 : i + 5]:
                    if (
                        len(x) > 1
                        and x not in monta.LIGACAO
                        and x in sobrenomes[palavra]
                    ):
                        return True
        return False

    return cita


def _escolher_raiz(pessoas: Pessoas, familias: Familias) -> str | None:
    """Escolhe a pessoa mais jovem sem filhos cadastrados.

    Em caso de empate, prevalece a primeira no arquivo.
    """
    folhas = [
        p
        for p in pessoas.values()
        if not any(familias.get(f, {}).get("chil") for f in p["fams"])
    ]
    candidatos = folhas or list(pessoas.values())
    if not candidatos:
        return None
    return max(
        candidatos,
        key=lambda p: (
            (p["nasc"]["ano"] or -9999) if p["nasc"] is not None else -9999
        ),
    )["id"]


def importar(
    caminho_ged: str | Path,
    para_nomes: str | Path | None = None,
    para_arvore: str | Path | None = None,
    raiz_id: str | None = None,
    substituir: bool = False,
    hoje: int | None = None,
) -> ResumoImportacao:
    """Importa um arquivo GEDCOM para a lista de nomes ou a árvore.

    Args:
        caminho_ged: Caminho do arquivo de origem.
        para_nomes: Caminho do CSV a completar, se solicitado.
        para_arvore: Pasta de dados da árvore a criar, se solicitada.
        raiz_id: Identificador da pessoa inicial. Se omitido, usa a pessoa
            mais jovem sem filhos cadastrados.
        substituir: Permite substituir a árvore após criar uma cópia datada.
        hoje: Ano usado na avaliação de privacidade.

    Returns:
        Um resumo com contagens, lugares encontrados e a cópia de segurança,
        quando houver.

    Raises:
        ValueError: Não há pessoas, a raiz não existe ou a árvore de destino
            já existe e a substituição não foi autorizada.
    """
    hoje = hoje or dt.date.today().year
    texto = decodificar_gedcom(Path(caminho_ged).read_bytes())
    pessoas, familias, fontes = parse_gedcom(texto)
    if not pessoas:
        raise ValueError("Nenhuma pessoa (INDI) encontrada no arquivo GEDCOM.")

    vivos_ids = {
        pid
        for pid, p in pessoas.items()
        if _pessoa_viva(p, pessoas, familias, hoje)
    }
    lugares_encontrados: set[str] = set()
    resumo: ResumoImportacao = {
        "total_gedcom": len(pessoas),
        "vivos": len(vivos_ids),
        "nomes_novos": 0,
        "arvore_pessoas": 0,
        "implexos": 0,
        "lugares_encontrados": [],
        "backup": None,
        "textos_retirados": 0,
    }

    # A nota de um falecido pode falar de quem está vivo, até com data e
    # endereço. Ela sai inteira aqui,
    # porque depois só os antepassados diretos ficam na árvore e ninguém
    # mais saberia que aquele nome é de um vivo.
    cita = _cita_vivo(pessoas, vivos_ids)
    aviso_nota = (
        "Texto não importado: cita uma pessoa viva. Está no arquivo "
        "GEDCOM original."
    )
    for pid, p in pessoas.items():
        if pid not in vivos_ids:
            limpas = [n for n in p["notas"] if not cita(n)]
            resumo["textos_retirados"] += len(p["notas"]) - len(limpas)
            p["notas"] = limpas
    for f in fontes.values():
        if cita(f["titulo"]):
            f["titulo"], f["nota"] = f"Fonte {f['id'].strip('@')}", aviso_nota
            resumo["textos_retirados"] += 1
        elif cita(f["nota"]):
            f["nota"] = aviso_nota
            resumo["textos_retirados"] += 1

    for p in pessoas.values():
        if p["id"] in vivos_ids:
            continue
        for ev in (p.get("nasc"), p.get("morte")):
            if ev and ev.get("lugar"):
                lugares_encontrados.add(ev["lugar"])

    # Valida destino e raiz da árvore antes de gravar qualquer arquivo
    # (inclusive nomes.csv)
    raiz = None
    if para_arvore is not None and para_arvore != "":
        pasta_check = Path(para_arvore)
        pessoas_check = pasta_check / "pessoas.json"
        if pessoas_check.exists() and not substituir:
            raise ValueError(
                f"Já existe {pessoas_check}. Para evitar apagar a "
                "árvore atual, passe --substituir "
                "(uma cópia datada dos arquivos antigos será guardada antes)."
            )
        raiz = raiz_id or _escolher_raiz(pessoas, familias)
        if raiz not in pessoas:
            raise ValueError(f"Raiz {raiz} não encontrada no GEDCOM.")

    if para_nomes is not None and para_nomes != "":
        caminho_csv = Path(para_nomes)
        with tabela_csv.trava(caminho_csv):
            lista = nomes.ler(caminho_csv) if caminho_csv.exists() else []
            entrou = mudou = 0
            por_nome, usadas = {}, set()
            for x in lista:
                por_nome.setdefault(nomes.limpo(x["nome"]), []).append(x)
            for pid, p in pessoas.items():
                if pid in vivos_ids:
                    continue
                pais_nomes = []
                for fid in p["famc"]:
                    fam = familias.get(fid)
                    if fam:
                        pais_nomes.extend(
                            pessoas[gid]["nome"]
                            for gid in (fam["husb"], fam["wife"])
                            if gid and gid in pessoas and gid not in vivos_ids
                        )
                conj_nomes = []
                for fid in p["fams"]:
                    fam = familias.get(fid)
                    if fam:
                        outro = (
                            fam["wife"] if fam["husb"] == pid else fam["husb"]
                        )
                        if (
                            outro
                            and outro in pessoas
                            and outro not in vivos_ids
                        ):
                            conj_nomes.append(pessoas[outro]["nome"])
                lugs = sorted(
                    {
                        ev["lugar"]
                        for ev in (p.get("nasc"), p.get("morte"))
                        if ev and ev.get("lugar")
                    }
                )
                morte_ano = (
                    p["morte"]["ano"]
                    if p["morte"] is not None
                    and _tem_obito_confirmado(p["morte"])
                    and p["morte"]["ano"] not in (None, 0)
                    else ""
                )
                nova = nomes.linha(
                    p["nome"],
                    outras_formas="|".join(p["outros_nomes"]),
                    sexo=p["sexo"],
                    nasceu=p["nasc"]["ano"]
                    if p["nasc"] is not None
                    and p["nasc"]["ano"] not in (None, 0)
                    else "",
                    morreu=morte_ano,
                    lugares="|".join(lugs),
                    pais="|".join(dict.fromkeys(pais_nomes)),
                    conjuge="|".join(dict.fromkeys(conj_nomes)),
                    onde=f"GEDCOM {pid}",
                )
                # Dois códigos do arquivo são duas pessoas, mesmo com o nome
                # igual: uma linha só serve para um código.
                xaras = por_nome.setdefault(nomes.limpo(nova["nome"]), [])
                livres = [
                    x
                    for x in xaras
                    if id(x) not in usadas and nomes.mesma(x, nova)
                ]
                igual = next(
                    (x for x in livres if x["onde"] == nova["onde"]), None
                )
                igual = igual or next(
                    (x for x in livres if not x["onde"].startswith("GEDCOM ")),
                    None,
                )
                igual = igual or next(iter(livres), None)
                if igual is None:
                    igual = nova
                    lista.append(nova)
                    xaras.append(nova)
                    entrou += 1
                else:
                    mudou += nomes.completar(igual, nova)
                usadas.add(id(igual))
            nomes.gravar(lista, caminho_csv)
            resumo["nomes_novos"] = entrou
            resumo["nomes_completados"] = mudou

    if para_arvore is not None and para_arvore != "" and raiz is not None:
        pasta = Path(para_arvore)
        pessoas_arq = pasta / "pessoas.json"
        docs_arq = pasta / "documentos.json"
        pasta.mkdir(parents=True, exist_ok=True)
        arqs_arvore = [
            pasta / n
            for n in (
                "pessoas.json",
                "documentos.json",
                "familia.json",
                "historias.json",
                "lugares.json",
            )
        ]
        existentes = [a for a in arqs_arvore if a.exists()]
        if existentes:
            carimbo = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
            bkp = pasta / f"backup-{carimbo}"
            seq = 2
            while bkp.exists():
                bkp = pasta / f"backup-{carimbo}-{seq}"
                seq += 1
            bkp.mkdir()
            for arq in existentes:
                shutil.copy2(arq, bkp / arq.name)
            resumo["backup"] = str(bkp)
        pos_por_id = {}
        fichas = []
        docs_usados = {}
        # A fila em largura, com pai antes de mãe, já produz as posições em
        # ordem.
        fila = deque([(1, raiz)])
        while fila:
            pos, pid = fila.popleft()
            p = pessoas[pid]
            if pid in pos_por_id:
                fichas.append(
                    {
                        "pos": pos,
                        "nome": p["nome"],
                        "sexo": p["sexo"] or ("F" if pos % 2 else "M"),
                        "vivo": pid in vivos_ids,
                        "nivel": "familia",
                        "mesmo_que": pos_por_id[pid],
                    }
                )
                resumo["implexos"] += 1
                continue
            pos_por_id[pid] = pos
            vivo = pid in vivos_ids
            if vivo:
                fichas.append(
                    {
                        "pos": pos,
                        "nome": p["nome"],
                        "sexo": p["sexo"] or None,
                        "vivo": True,
                    }
                )
            else:
                fatos = []
                if p["nasc"] is not None and p["nasc"]["ano"] not in (None, 0):
                    verbo = (
                        ("É batizada" if p["sexo"] == "F" else "É batizado")
                        if p["nasc"]["tag"] in ("CHR", "BAPM")
                        else "Nasce"
                    )
                    onde = (
                        f" em {p['nasc']['lugar']}"
                        if p["nasc"]["lugar"]
                        else ""
                    )
                    fatos.append(
                        {
                            "ano": p["nasc"]["ano"],
                            "data": p["nasc"]["data"],
                            "texto": f"{verbo}{onde}.",
                            "lugar": None,
                            "docs": [],
                        }
                    )
                for fid in p["fams"]:
                    fam = familias.get(fid)
                    if (
                        fam
                        and fam["casamento"]
                        and fam["casamento"]["ano"] not in (None, 0)
                    ):
                        outro_id = (
                            fam["wife"] if fam["husb"] == pid else fam["husb"]
                        )
                        outro = pessoas.get(outro_id)
                        if outro and outro_id not in vivos_ids:
                            onde = (
                                f" em {fam['casamento']['lugar']}"
                                if fam["casamento"]["lugar"]
                                else ""
                            )
                            fatos.append(
                                {
                                    "ano": fam["casamento"]["ano"],
                                    "data": fam["casamento"]["data"],
                                    "texto": (
                                        f"Casa com {outro['nome']}{onde}."
                                    ),
                                    "lugar": None,
                                    "docs": [],
                                }
                            )
                if (
                    p["morte"] is not None
                    and _tem_obito_confirmado(p["morte"])
                    and p["morte"]["ano"] not in (None, 0)
                ):
                    onde = (
                        f" em {p['morte']['lugar']}"
                        if p["morte"]["lugar"]
                        else ""
                    )
                    verbo = (
                        ("É sepultada" if p["sexo"] == "F" else "É sepultado")
                        if p["morte"]["tag"] == "BURI"
                        else "Morre"
                    )
                    fatos.append(
                        {
                            "ano": p["morte"]["ano"],
                            "data": p["morte"]["data"],
                            "texto": f"{verbo}{onde}.",
                            "lugar": None,
                            "docs": [],
                        }
                    )
                irmaos = []
                if p["famc"]:
                    fam_pais = familias.get(p["famc"][0])
                    if fam_pais:
                        for cid in fam_pais["chil"]:
                            if cid != pid and cid in pessoas:
                                irm = pessoas[cid]
                                iv = cid in vivos_ids
                                item_irm = {
                                    "nome": irm["nome"],
                                    "sexo": irm["sexo"] or None,
                                    "vivo": iv,
                                }
                                if not iv:
                                    item_irm["anos"] = _anos_resumo(irm)
                                    item_irm["nivel"] = "familia"
                                irmaos.append(item_irm)
                doc_slugs = []
                for sid in p["fontes"]:
                    if sid in fontes:
                        slug = re.sub(
                            r"[^a-z0-9]+",
                            "-",
                            f"fonte-{sid.strip('@').lower()}",
                        ).strip("-")
                        doc_slugs.append(slug)
                        d = docs_usados.setdefault(
                            slug,
                            {
                                "slug": slug,
                                "titulo": fontes[sid]["titulo"],
                                "data": None,
                                "ano": None,
                                "tipo": "papel",
                                "lugar": None,
                                "foto": None,
                                "link": None,
                                "transcricao": None,
                                "explicacao": fontes[sid]["nota"]
                                or (
                                    "Importado de GEDCOM. Confira o "
                                    "documento original."
                                ),
                                "papeis": [],
                                "lido": "resumo",
                            },
                        )
                        if not any(x.get("pos") == pos for x in d["papeis"]):
                            d["papeis"].append(
                                {"pos": pos, "papel": "citado na fonte"}
                            )
                ficha = {
                    "pos": pos,
                    "nome": p["nome"],
                    "sexo": p["sexo"] or ("F" if pos % 2 else "M"),
                    "vivo": False,
                    "outros_nomes": p["outros_nomes"],
                    "nasc": _texto_evento(p.get("nasc"), p["sexo"]),
                    "morte": _texto_evento(p.get("morte"), p["sexo"]),
                    "anos": _anos_resumo(p),
                    "nivel": "familia",
                    "passo": {
                        "filho_pos": pos >> 1 if pos > 1 else None,
                        "por_que": (
                            "Importado de GEDCOM. Falta conferir o "
                            "registro original."
                        ),
                        "contra": None,
                        "falta": (
                            "Abrir a imagem do documento que prova este passo."
                        ),
                        "docs": doc_slugs,
                    }
                    if pos > 1
                    else {},
                    "historia": p["notas"],
                    "fatos": fatos,
                    "irmaos": irmaos,
                    "pares": [],
                    "irmaos_e_filhos": [],
                    "duvidas": [],
                    "alerta": None,
                }
                fichas.append(ficha)
            if p["famc"]:
                fam_pais = familias.get(p["famc"][0])
                if fam_pais:
                    if fam_pais["husb"] and fam_pais["husb"] in pessoas:
                        fila.append((2 * pos, fam_pais["husb"]))
                    if fam_pais["wife"] and fam_pais["wife"] in pessoas:
                        fila.append((2 * pos + 1, fam_pais["wife"]))

        pessoas_arq.write_text(
            json.dumps(
                {"pessoas": fichas, "descartados": []},
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            "utf-8",
        )
        # Trata os arquivos da árvore juntos: limpa documentos antigos e
        # remove familia.json/historias.json
        # antigos (já salvos no backup) para não aplicar título, 'fora' ou
        # histórias às posições da nova árvore.
        if docs_usados or docs_arq.exists():
            docs_arq.write_text(
                json.dumps(
                    {"documentos": list(docs_usados.values())},
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n",
                "utf-8",
            )
        for antigo in (pasta / "familia.json", pasta / "historias.json"):
            if antigo.exists():
                antigo.unlink()
        resumo["arvore_pessoas"] = len(fichas)
        resumo["raiz"] = f"{pessoas[raiz]['nome']} ({raiz})"

    resumo["lugares_encontrados"] = sorted(lugares_encontrados)
    return resumo


def _ged_linhas(nivel: int, tag: str, texto: str) -> list[str]:
    """Divide um campo com CONT e CONC preservando espaços nas bordas."""
    partes = str(texto or "").replace("\r\n", "\n").split("\n")
    linhas = []
    for idx, pedaco in enumerate(partes):
        t = tag if idx == 0 else "CONT"
        n = nivel if idx == 0 else nivel + 1
        if len(pedaco) <= 200:
            linhas.append(
                f"{n} {t} {pedaco}".rstrip()
                if not pedaco.endswith(" ")
                else f"{n} {t} {pedaco}"
            )
            continue
        pos = 0
        primeiro_bloco = True
        while pos < len(pedaco):
            fim = min(len(pedaco), pos + 200)
            # Evita cortar bem antes ou depois de espaço, mantendo espaços
            # intactos no CONC
            if fim < len(pedaco) and (
                pedaco[fim - 1] == " " or pedaco[fim] == " "
            ):
                ajuste = fim - 1
                while ajuste > pos + 50 and (
                    pedaco[ajuste - 1] == " " or pedaco[ajuste] == " "
                ):
                    ajuste -= 1
                if ajuste > pos + 50:
                    fim = ajuste
            fatia = pedaco[pos:fim]
            if primeiro_bloco:
                linhas.append(f"{n} {t} {fatia}")
                primeiro_bloco = False
            else:
                linhas.append(f"{nivel + 1} CONC {fatia}")
            pos = fim
    return linhas


def _nome_ged(nome: str) -> str:
    """Delimita o sobrenome com barras sem incluir sufixos como Neto."""
    partes = str(nome or "").strip().split()
    if len(partes) <= 1:
        return nome
    sufixos = []
    while len(partes) > 2 and partes[-1].lower() in SUFIXOS_NOME:
        sufixos.insert(0, partes.pop())
    inicio_sob = len(partes) - 1
    if inicio_sob > 1 and partes[inicio_sob - 1].lower() in (
        "da",
        "de",
        "do",
        "das",
        "dos",
    ):
        inicio_sob -= 1
    base = f"{' '.join(partes[:inicio_sob])} /{' '.join(partes[inicio_sob:])}/"
    return f"{base} {' '.join(sufixos)}" if sufixos else base


def _fato_combina_conjuge(
    texto_fato: str, nome_outro: str, outros_nomes: Iterable[str] | None = ()
) -> bool:
    """Verifica se o casamento cita prenome e sobrenome do cônjuge."""
    if not nome_outro:
        return True
    ft = nomes.limpo(texto_fato)
    for cand in (nome_outro, *(outros_nomes or ())):
        alvo = nomes.palavras(cand)
        if not alvo:
            continue
        tem_primeiro = bool(re.search(r"\b" + re.escape(alvo[0]) + r"\b", ft))
        if not tem_primeiro:
            continue
        if len(alvo) == 1 or re.search(
            r"\b" + re.escape(alvo[-1]) + r"\b", ft
        ):
            return True
    return False


def exportar(
    pasta_dados: str | Path,
    saida_ged: str | Path,
    sem_vivos: bool = False,
    hoje: int | None = None,
) -> ResumoExportacao:
    """Grava uma árvore em GEDCOM 5.5.1 com codificação UTF-8.

    Args:
        pasta_dados: Diretório com as fichas JSON da árvore.
        saida_ged: Caminho do arquivo GEDCOM a gravar.
        sem_vivos: Oculta também os nomes de pessoas possivelmente vivas.
        hoje: Ano de referência para estimar idades.

    Returns:
        Um dicionário com as contagens de pessoas, famílias e fontes e os
        avisos da montagem.

    Raises:
        ValueError: A página gerada não contém os dados para exportação.
    """
    hoje = hoje or dt.date.today().year
    pasta = Path(pasta_dados)
    # Reusa exatamente a sanitização de vivos e 'fora' de monta.py
    pagina, avisos, _ = monta.monta(
        pasta, pasta.parent / "fotos", sem_vivos=sem_vivos, hoje=hoje
    )
    m = re.search(
        r'<script type="application/json" id="dados">(.*?)</script>',
        pagina,
        re.DOTALL,
    )
    if m is None:
        raise ValueError(
            "A página da árvore não contém os dados para exportar."
        )
    pacote = json.loads(m.group(1))
    pessoas = {p["pos"]: p for p in pacote["pessoas"]}
    lugares: dict[str, dict[str, str]] = {
        lugar["slug"]: lugar for lugar in pacote["lugares"]
    }
    docs = {d["slug"]: d for d in pacote["documentos"]}

    def nome_lugar(slug: str | None) -> str:
        lugar = lugares.get(slug)
        if lugar is None or not lugar:
            return ""
        return (
            f"{lugar['nome']}, {lugar['regiao']}"
            if lugar.get("regiao", "")
            else lugar["nome"]
        )

    # Ignora ancestrais órfãos pendurados acima de um ponteiro mesmo_que
    ponteiros = {p["pos"] for p in pessoas.values() if p.get("mesmo_que")}

    def acima_de_ponteiro(pos: int) -> bool:
        anc = pos >> 1
        while anc >= 1:
            if anc in ponteiros:
                return True
            anc >>= 1
        return False

    ativas = {
        pos: dict(p)
        for pos, p in pessoas.items()
        if not acima_de_ponteiro(pos)
    }
    # Se um ponteiro ativo apontava para uma canônica que saiu por estar
    # acima de outro ponteiro,
    # limpa o mesmo_que desse ponteiro para que ele ganhe seu próprio
    # registro INDI.
    for p in ativas.values():
        if p.get("mesmo_que") and p["mesmo_que"] not in ativas:
            p.pop("mesmo_que", None)

    # Resolve implexo: posições com mesmo_que apontam para o INDI canônico
    indi_por_pos = {}
    for pos in sorted(ativas):
        p = ativas[pos]
        alvo = p.get("mesmo_que")
        indi_por_pos[pos] = (
            f"@I{alvo}@" if alvo and alvo in ativas else f"@I{pos}@"
        )

    fams: dict[tuple[str, str], FamiliaSaida] = {}
    fams_por_indi_s = {}
    famc_por_indi = {}
    extras_indi = []
    extra_seq = 1

    def obtem_fam(hid: str | None, wid: str | None) -> FamiliaSaida:
        chave = (hid or "", wid or "")
        if chave not in fams:
            fid = f"@F{len(fams) + 1}@"
            fams[chave] = {
                "id": fid,
                "husb": hid or "",
                "wife": wid or "",
                "chil": [],
                "marr": None,
            }
            if hid is not None and hid != "":
                fams_por_indi_s.setdefault(hid, []).append(fid)
            if wid is not None and wid != "":
                fams_por_indi_s.setdefault(wid, []).append(fid)
        return fams[chave]

    def achar_casamento(pai_pos: int, mae_pos: int) -> tuple[str, str] | None:
        pai = ativas.get(pai_pos)
        mae = ativas.get(mae_pos)
        if pai is not None and pai.get("mesmo_que") in ativas:
            pai = ativas[pai["mesmo_que"]]
        if mae is not None and mae.get("mesmo_que") in ativas:
            mae = ativas[mae["mesmo_que"]]
        if (pai is not None and pai.get("vivo")) or (
            mae is not None and mae.get("vivo")
        ):
            return None
        candidatos = []
        for gen, outro in ((pai, mae), (mae, pai)):
            if gen is None:
                continue
            outro_nome = outro["nome"] if outro is not None else ""
            outro_outros = (
                outro.get("outros_nomes") if outro is not None else ()
            )
            do_gen = []
            for f in gen.get("fatos") or []:
                ft = f.get("texto") or ""
                if not re.match(r"Casa\b", ft, re.IGNORECASE):
                    continue
                if outro_nome and not _fato_combina_conjuge(
                    ft, outro_nome, outro_outros
                ):
                    continue
                if not outro_nome and (gen.get("pares") or []):
                    continue
                do_gen.append(
                    (
                        para_data_ged(f.get("data"), f.get("ano"), ft),
                        nome_lugar(f.get("lugar")),
                    )
                )
            if len(do_gen) > 1:
                return None
            candidatos.extend(do_gen)
        if not candidatos:
            return None
        # Se pai e mãe anotam o mesmo casamento (datas iguais ou mesmo ano),
        # escolhe o registro mais detalhado;
        # se apontam para datas/anos diferentes, é ambíguo e não grava data.
        anos = {
            m.group(0)
            for dg, _ in candidatos
            for m in [re.search(r"\d{4}", dg or "")]
            if m
        }
        datas = {dg for dg, _ in candidatos if dg}
        if len(anos) > 1 or (
            len(datas) > 1 and not any(len(d) == 4 for d in datas)
        ):
            return None
        return max(
            candidatos,
            key=lambda item: (len(item[0] or ""), len(item[1] or "")),
        )

    for pos in sorted(ativas):
        p = ativas[pos]
        if p.get("mesmo_que"):
            continue
        pai_pos, mae_pos = 2 * pos, 2 * pos + 1
        hid = indi_por_pos.get(pai_pos, "")
        wid = indi_por_pos.get(mae_pos, "")
        if hid or wid:
            fam = obtem_fam(hid, wid)
            cid = indi_por_pos[pos]
            if cid not in fam["chil"]:
                fam["chil"].append(cid)
            famc_por_indi.setdefault(cid, fam["id"])
            if not fam["marr"]:
                fam["marr"] = achar_casamento(pai_pos, mae_pos)
            for irm in p.get("irmaos") or []:
                if irm.get("lado") or irm.get("par"):
                    continue
                xid = f"@IX{extra_seq}@"
                extra_seq += 1
                extras_indi.append((xid, irm, fam["id"]))
                fam["chil"].append(xid)

    for pos in sorted(ativas):
        p = ativas[pos]
        if not p.get("mesmo_que"):
            continue
        filho_pos = pos >> 1
        if filho_pos not in ativas:
            continue
        pai_pos, mae_pos = 2 * filho_pos, 2 * filho_pos + 1
        hid = indi_por_pos.get(pai_pos, "")
        wid = indi_por_pos.get(mae_pos, "")
        if hid or wid:
            fam = obtem_fam(hid, wid)
            cid = indi_por_pos[filho_pos]
            if cid not in fam["chil"]:
                fam["chil"].append(cid)
            famc_por_indi.setdefault(cid, fam["id"])
            if not fam["marr"]:
                fam["marr"] = achar_casamento(pai_pos, mae_pos)

    hoje_str = dt.date.today().strftime("%d %b %Y").upper()
    out = [
        "0 HEAD",
        "1 SOUR GenealogiaBrasil",
        "2 NAME Genealogia Brasil (ferramentas/gedcom.py)",
        f"1 DATE {hoje_str}",
        "1 GEDC",
        "2 VERS 5.5.1",
        "2 FORM LINEAGE-LINKED",
        "1 CHAR UTF-8",
        "1 LANG Portuguese",
    ]

    sour_id_por_slug = {
        slug: f"@S{i}@" for i, slug in enumerate(sorted(docs), 1)
    }

    for pos in sorted(ativas):
        p = ativas[pos]
        if p.get("mesmo_que"):
            continue
        iid = indi_por_pos[pos]
        out.append(f"0 {iid} INDI")
        out.append(f"1 NAME {_nome_ged(p['nome'])}")
        out.extend(
            f"1 NAME {_nome_ged(outro)}"
            for outro in p.get("outros_nomes") or []
        )
        if p.get("sexo") in ("M", "F"):
            out.append(f"1 SEX {p['sexo']}")
        if not p.get("vivo"):
            n_res, m_res, morreu_sem_data = _anos_para_ged(p.get("anos") or "")
            nasc = p.get("nasc") or {}
            if nasc.get("ano") or nasc.get("texto") or nasc.get("lugar"):
                tag = (
                    "CHR"
                    if re.match(
                        r"batizad", str(nasc.get("texto") or ""), re.IGNORECASE
                    )
                    else "BIRT"
                )
                out.append(f"1 {tag}")
                dg = para_data_ged(None, nasc.get("ano"), nasc.get("texto"))
                if dg:
                    out.append(f"2 DATE {dg}")
                lg = nome_lugar(nasc.get("lugar"))
                if lg:
                    out.append(f"2 PLAC {lg}")
            elif n_res:
                tag_res = (
                    "CHR"
                    if re.match(
                        r"^\s*batizad[oa]\b",
                        str(p.get("anos") or ""),
                        re.IGNORECASE,
                    )
                    else "BIRT"
                )
                out.append(f"1 {tag_res}")
                out.append(f"2 DATE {n_res}")

            morte = p.get("morte") or {}
            if morte.get("ano") or morte.get("texto") or morte.get("lugar"):
                dg = para_data_ged(None, morte.get("ano"), morte.get("texto"))
                lg = nome_lugar(morte.get("lugar"))
                if re.match(
                    r"(?:foi )?(?:sepultad|enterrad)",
                    str(morte.get("texto") or ""),
                    re.IGNORECASE,
                ):
                    out += ["1 DEAT Y", "1 BURI"]
                else:
                    out.append("1 DEAT" + (" Y" if not (dg or lg) else ""))
                if dg:
                    out.append(f"2 DATE {dg}")
                if lg:
                    out.append(f"2 PLAC {lg}")
            elif m_res or morreu_sem_data:
                out.append("1 DEAT" + (" Y" if not m_res else ""))
                if m_res:
                    out.append(f"2 DATE {m_res}")

            notas_linhas = []
            if pos > 1:
                rot = NIVEL_ROTULO.get(p.get("nivel"), p.get("nivel") or "")
                notas_linhas.append(f"Nível de prova do passo: {rot}.")
                passo = p.get("passo") or {}
                if passo.get("por_que"):
                    notas_linhas.append(f"Por quê: {passo['por_que']}")
                if passo.get("contra"):
                    notas_linhas.append(f"Pesa contra: {passo['contra']}")
                if passo.get("falta"):
                    notas_linhas.append(f"Falta: {passo['falta']}")
            notas_linhas.extend(p.get("historia") or [])
            if notas_linhas:
                out.extend(_ged_linhas(1, "NOTE", "\n".join(notas_linhas)))
            slugs_p = set((p.get("passo") or {}).get("docs") or [])
            for f in p.get("fatos") or []:
                slugs_p.update(f.get("docs") or [])
            for d in docs.values():
                if any(x.get("pos") == pos for x in d.get("papeis") or []):
                    slugs_p.add(d["slug"])
            for slug in sorted(slugs_p):
                if slug in sour_id_por_slug:
                    out.append(f"1 SOUR {sour_id_por_slug[slug]}")
        if iid in famc_por_indi:
            out.append(f"1 FAMC {famc_por_indi[iid]}")
        for fid in fams_por_indi_s.get(iid, ()):
            out.append(f"1 FAMS {fid}")

    for xid, irm, fid in extras_indi:
        out.append(f"0 {xid} INDI")
        out.append(f"1 NAME {_nome_ged(irm['nome'])}")
        if irm.get("sexo") in ("M", "F"):
            out.append(f"1 SEX {irm['sexo']}")
        if not irm.get("vivo") and irm.get("anos"):
            n_ged, m_ged, sem_data = _anos_para_ged(irm["anos"])
            if n_ged:
                tag_irm = (
                    "CHR"
                    if re.match(
                        r"^\s*batizad[oa]\b",
                        str(irm.get("anos") or ""),
                        re.IGNORECASE,
                    )
                    else "BIRT"
                )
                out.append(f"1 {tag_irm}")
                out.append(f"2 DATE {n_ged}")
            if m_ged or sem_data:
                out.append("1 DEAT" + (" Y" if not m_ged else ""))
                if m_ged:
                    out.append(f"2 DATE {m_ged}")
        out.append(f"1 FAMC {fid}")

    for fam in fams.values():
        out.append(f"0 {fam['id']} FAM")
        if fam["husb"]:
            out.append(f"1 HUSB {fam['husb']}")
        if fam["wife"]:
            out.append(f"1 WIFE {fam['wife']}")
        for cid in fam["chil"]:
            out.append(f"1 CHIL {cid}")
        if fam["marr"]:
            dg, lg = fam["marr"]
            out.append("1 MARR")
            if dg:
                out.append(f"2 DATE {dg}")
            if lg:
                out.append(f"2 PLAC {lg}")

    for slug, sid in sour_id_por_slug.items():
        d = docs[slug]
        out.append(f"0 {sid} SOUR")
        out.extend(_ged_linhas(1, "TITL", d["titulo"]))
        detalhes = [
            x
            for x in (
                d.get("data"),
                nome_lugar(d.get("lugar")),
                d.get("explicacao"),
                d.get("link"),
            )
            if x
        ]
        if detalhes:
            out.extend(_ged_linhas(1, "NOTE", " | ".join(detalhes)))

    out.append("0 TRLR")
    Path(saida_ged).write_text("\n".join(out) + "\n", "utf-8")
    return {
        "pessoas": sum(1 for p in ativas.values() if not p.get("mesmo_que"))
        + len(extras_indi),
        "familias": len(fams),
        "fontes": len(sour_id_por_slug),
        "avisos": avisos,
    }


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    imp = sub.add_parser(
        "importar", help="lê um .ged e gera nomes.csv e/ou arvore/dados/"
    )
    imp.add_argument("arquivo", help="caminho do arquivo .ged")
    imp.add_argument(
        "--para-nomes", help="caminho do nomes.csv a criar ou completar"
    )
    imp.add_argument(
        "--para-arvore",
        help="pasta onde gravar pessoas.json (e documentos.json)",
    )
    imp.add_argument("--raiz", help="ID da pessoa na posição 1 (ex.: @I1@)")
    imp.add_argument(
        "--substituir",
        action="store_true",
        help="permite trocar pessoas.json existente (cria cópia datada antes)",
    )

    exp = sub.add_parser(
        "exportar", help="gera um .ged a partir de arvore/dados/"
    )
    exp.add_argument("dados", help="pasta com pessoas.json")
    exp.add_argument("saida", help="caminho do arquivo .ged a criar")
    exp.add_argument(
        "--sem-vivos",
        action="store_true",
        help="remove nomes e dados de pessoas vivas",
    )

    args = ap.parse_args(argv)
    if args.cmd == "importar":
        if not args.para_nomes and not args.para_arvore:
            ap.error("use --para-nomes e/ou --para-arvore")
        try:
            r = importar(
                args.arquivo,
                args.para_nomes,
                args.para_arvore,
                args.raiz,
                args.substituir,
            )
        except (OSError, ValueError) as e:
            sys.exit(f"Não deu: {e}")
        print(
            f"Lido {args.arquivo}: {r['total_gedcom']} pessoas "
            f"({r['vivos']} tratadas como vivas)."
        )
        if args.para_nomes:
            print(
                f"  nomes.csv: entraram {r['nomes_novos']}, "
                f"completei {r.get('nomes_completados', 0)}."
            )
        if args.para_arvore:
            if r["backup"] is not None:
                print(f"  cópia antiga guardada em: {r['backup']}")
            print(
                (
                    f"  árvore: {r['arvore_pessoas']} posições gravadas "
                    f"em {args.para_arvore}"
                )
                + (
                    f" ({r['implexos']} com implexo)."
                    if r["implexos"]
                    else "."
                )
            )
            print(
                f"  a árvore parte de {r['raiz']}."
                + (
                    ""
                    if args.raiz
                    else " Escolhi a pessoa sem filhos mais nova do "
                    "arquivo. Se não é ela, "
                    "repita com --substituir --raiz e o código da "
                    "pessoa certa, que no .ged vem antes de INDI, "
                    "como @I1@."
                )
            )
        if r["textos_retirados"]:
            print(
                f"  {r['textos_retirados']} nota(s) ou fonte(s) não "
                "entraram porque citam gente viva. Elas continuam "
                "no arquivo original."
            )
        if r["lugares_encontrados"]:
            print(
                f"  lugares citados ({len(r['lugares_encontrados'])}"
                "): ponha coordenadas em lugares.json se quiser o "
                "mapa."
            )
    else:
        r = exportar(args.dados, args.saida, args.sem_vivos)
        print(
            f"Gravado {args.saida}: {r['pessoas']} pessoas, "
            f"{r['familias']} famílias, {r['fontes']} fontes."
        )
        if args.sem_vivos:
            print("  versão sem nomes nem dados de pessoas vivas.")
        for a in r["avisos"]:
            print(" aviso:", a)


if __name__ == "__main__":
    from saida import acentos

    acentos()
    main()
