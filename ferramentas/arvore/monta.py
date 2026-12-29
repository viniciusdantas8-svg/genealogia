#!/usr/bin/env python3
"""Gera uma árvore genealógica em HTML para consultar sem internet.

O arquivo reúne modelo, estilos, scripts, dados e fotos. A montagem avisa
quando ignora uma ficha inválida e mantém os dados de origem intactos.

Uso:
    python3 monta.py [pasta_dos_dados] [pasta_das_fotos] [saida] [--sem-vivos]

Por padrão, o programa lê ./dados e busca a pasta fotos ao lado da pasta
de dados. Grava arvore.html nesse mesmo diretório, ao lado de dados.

De pessoas vivas, a página mostra apenas nome e sexo. A opção --sem-vivos
oculta também os nomes e muda a saída padrão para arvore-sem-vivos.html.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import ClassVar, overload

AQUI = pathlib.Path(__file__).resolve().parent
TETO = (
    15 * 1024 * 1024
)  # tamanho máximo do arquivo, antes de encolher as fotos
# sem notícia de morte, quem nasceu há menos anos que isso conta como vivo
IDADE = 110
DESCENDENTES = ("conjuge", "filhos")  # só a pessoa da posição 1 tem
NIVEIS = {"provado", "certo", "provavel", "familia", "pista"}
DE = {
    4: "avô, pai do pai",
    5: "avó, mãe do pai",
    6: "avô, pai da mãe",
    7: "avó, mãe da mãe",
}
ESCONDIDO = "Pessoa viva"
MORTE = re.compile(
    r"\bmorr|\bfalec|\bóbito|\bfoi enterrad|\bfoi sepultad|†", re.IGNORECASE
)
NASCEU = re.compile(
    r"(?:[oa] )?(?:registrad|batizad|nascid|recém|beb[êé]|criança)",
    re.IGNORECASE,
)  # papel de quem o registro é
SEM_NOTICIA = re.compile(
    (
        r"não (?:se sabe|sabemos|há notícia)|sem notícia|se "
        r"(?:já )?morreu|não (?:morreu|faleceu)"
    ),
    re.IGNORECASE,
)
_COMECO = r"\W*(?:(?:nasceu|nascid[oa]|batizad[oa]|registrad[oa])\s+)?"
SEM_LIMITE = re.compile(
    _COMECO + r"(?:depois de|após|a partir de)\b", re.IGNORECASE
)  # nascimento sem ano máximo
ENTRE = re.compile(
    _COMECO + r"entre\b.*?(?<!\d)(\d{4})(?!\d).*?(?<!\d)(\d{4})(?!\d)",
    re.IGNORECASE,
)
BLOCOS = {
    "cap": "",
    "p": "x",
    "cita": "x",
    "saiba": "x",
    "papel": "docs",
    "candidatos": "l",
    "linha": "l",
    "conta": "l",
}  # tipo de bloco da história: o campo que não pode faltar
LIGACAO = {
    "da",
    "de",
    "do",
    "das",
    "dos",
    "e",
    "di",
    "della",
    "del",
    "von",
    "van",
}


# ---------- pequenas ajudas ----------


# As fichas JSON aceitam campos livres e estruturas distintas por arquivo.
Ficha = dict[str, object]
Fotos = dict[str, pathlib.Path]


def lista(v: object) -> Sequence[object]:
    return v if isinstance(v, list) else [v] if v else []


def _posicao(pessoa: Ficha) -> int:
    """Recupera a posição numérica de uma ficha já validada."""
    pos = pessoa["pos"]
    if not isinstance(pos, int) or isinstance(pos, bool) or pos < 1:
        raise ValueError(f"Posição inválida: {pos}")
    return pos


def _registros(valor: object) -> Iterable[Ficha]:
    """Percorre os objetos de uma lista de parentes ou fatos."""
    for item in lista(valor):
        if isinstance(item, dict):
            yield item


def ano_de(v: object) -> int | None:
    """1901, "1901" ou "cerca de 1901" viram 1901. Sem ano, None."""
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    m = re.search(r"(?<!\d)\d{4}(?!\d)", v) if isinstance(v, str) else None
    return int(m[0]) if m else None


def nasceu_ate(hoje: int, ano: object, *textos: object) -> int | None:
    """Estima o último ano de nascimento possível para proteger pessoas vivas.

    Para "entre 1900 e 1950", usa 1950. Uma data como "depois de 1900" não
    define limite superior, mas um ano recente já basta para proteger o nome.
    """
    t = next((str(t) for t in textos if ano_de(t) not in (None, 0)), "")
    if SEM_LIMITE.match(t):
        limite = ano_de(t)
        return limite if limite is not None and limite > hoje - IDADE else None
    m = ENTRE.match(t)
    return max(int(m[1]), int(m[2])) if m else ano_de(ano) or ano_de(t)


def outra_arvore(
    v: object, sem_vivos: bool, avisos: list[str]
) -> dict[str, str] | None:
    """Valida o link para outra árvore da família na mesma pasta."""
    if not v:
        return None
    arq, nome = (
        (str(v.get(k) or "").strip() for k in ("arquivo", "nome"))
        if isinstance(v, dict)
        else ("", "")
    )
    if not nome or not re.fullmatch(r"[\w][\w .-]*\.html", arq):
        avisos.append(
            'familia.json: "outra_arvore" precisa de "nome" '
            'e de "arquivo", que é o nome de um .html da '
            "mesma pasta. O botão não entrou"
        )
        return None
    if sem_vivos and not arq.endswith(
        "-sem-vivos.html"
    ):  # a página sem os nomes nunca leva para a que tem
        arq = arq[:-5] + "-sem-vivos.html"
    return {"arquivo": arq, "nome": nome}


def ger(pos: int) -> int:
    return pos.bit_length()


def dobra(s: str) -> str:
    """Remove acentos sem deslocar as posições das letras no texto."""
    if s.isascii():
        return s
    return "".join(unicodedata.normalize("NFD", c)[0] for c in s)


def sobrenome(nome: str | None) -> str:
    p = [w for w in str(nome or "").split()[1:] if w.lower() not in LIGACAO]
    while len(p) > 1 and re.fullmatch(
        r"filho|neto|j[úu]nior|sobrinho|segundo", p[-1], re.IGNORECASE
    ):
        p.pop()
    return p[-1] if p else ""


# ---------- ler os arquivos ----------


def le(
    pasta: pathlib.Path,
    nome: str,
    chave: str | None,
    avisos: list[str],
    obrigatorio: bool = False,
) -> Ficha:
    f = pasta / nome
    if not f.is_file():
        if obrigatorio:
            raise SystemExit(
                f"Não achei {f}. A página precisa pelo menos desse arquivo."
            )
        return {}
    try:
        d = json.loads(unicodedata.normalize("NFC", f.read_text("utf-8-sig")))
    except (OSError, ValueError) as e:
        if obrigatorio:
            raise SystemExit(f"Não deu para ler {f}: {e}") from e
        avisos.append(f"{nome}: não deu para ler ({e})")
        return {}
    if isinstance(d, dict):
        return {k: v for k, v in d.items() if isinstance(k, str)}
    if isinstance(d, list) and chave is not None and chave != "":
        return {chave: d}
    avisos.append(f"{nome}: formato desconhecido, ficou de fora")
    return {}


def fichas(d: Ficha, chave: str, nome: str, avisos: list[str]) -> list[Ficha]:
    """A lista de fichas, sem o que não for ficha."""
    r: list[Ficha] = []
    for x in lista(d.get(chave)):
        if isinstance(x, dict):
            r.append(x)
        else:
            avisos.append(
                f"{nome}: item pulado, não é uma ficha: {str(x)[:40]}"
            )
    return r


# ---------- quem está vivo ----------


def tem_morte(texto: object) -> bool:
    """Verifica se o texto traz indícios de óbito."""
    t = str(texto or "")
    faixas = re.sub(
        r"\bcitad[oa]s?\b[^,;.]*", "", t, flags=re.IGNORECASE
    )  # "citada de 1950 a 1960" não é nascimento e morte
    return not SEM_NOTICIA.search(t) and bool(
        MORTE.search(t)
        or re.search(r"\d{4}\s*(?:a|até|-|\u2013)\s*\d{4}", faixas)
    )


def parece_viva(p: Ficha, docs: list[Ficha], hoje: int) -> str | None:
    """Retorna o motivo para tratar a pessoa como viva ou None."""
    return parece_viva_grupo([p], docs, hoje)


def parece_viva_grupo(
    membros: list[Ficha], docs: list[Ficha], hoje: int
) -> str | None:
    """Avalia juntas as fichas da mesma pessoa ligadas por mesmo_que."""
    posicoes = {_posicao(m) for m in membros}
    anos, nascs = [], []
    for p in membros:
        m = p.get("morte")
        if isinstance(m, (str, int)) and not isinstance(m, bool):
            m = {"texto": str(m)}
        if isinstance(m, dict) and (
            ano_de(m.get("ano")) not in (None, 0)
            or tem_morte(m.get("texto"))
            or (
                ano_de(m.get("texto")) not in (None, 0)
                and not SEM_NOTICIA.search(str(m["texto"]))
            )
        ):
            return None
        if tem_morte(p.get("anos")):
            return None
        for f in lista(p.get("fatos")):
            if isinstance(f, dict):
                if re.match(
                    r"(?:Morre|Morreu|Falece|Faleceu)\b(?! (?:o|a) )",
                    str(f.get("texto") or ""),
                ):
                    return None
                anos.append(ano_de(f.get("ano")))
        n = p.get("nasc")
        if not isinstance(n, dict):
            n = {"texto": n}
        nasc = nasceu_ate(hoje, n.get("ano"), n.get("texto"), p.get("anos"))
        if nasc is not None and nasc != 0:
            nascs.append(nasc)
    for d in docs:
        for x in lista(d.get("papeis")):
            if isinstance(x, dict) and x.get("pos") in posicoes:
                if (
                    re.search("óbito", str(d.get("tipo")))
                    and re.match(
                        r"(?:[oa] )?falecid",
                        str(x.get("papel") or ""),
                        re.IGNORECASE,
                    )
                ) or re.search(
                    r"já falecid", str(x.get("papel") or ""), re.IGNORECASE
                ):
                    return None
                anos.append(ano_de(d.get("ano")))
    if nascs:
        nasc = max(nascs)
        return (
            f"nascimento em {nasc} e nenhuma notícia da morte"
            if nasc > hoje - IDADE
            else None
        )
    anos = [a for a in anos if a]
    if anos:
        return (
            f"primeira notícia em {min(anos)} e nenhuma da morte"
            if min(anos) > hoje - IDADE
            else None
        )
    return (
        "nenhuma data, e é de uma geração recente"
        if min(ger(pos) for pos in posicoes) <= 3
        else None
    )


def parente(x: Ficha, geracao: int, hoje: int, tratados: list[str]) -> Ficha:
    """Filtra a ficha de um parente para exibição na árvore.

    De quem pode estar vivo, conserva apenas nome, sexo e lugar na família.
    """
    x = dict(x)
    t = f"{x.get('anos') or ''} {x.get('nota') or ''}"
    vivo = x.get("vivo") is True
    if not vivo and not tem_morte(t):
        a = nasceu_ate(hoje, None, x.get("anos"), t)
        vivo = a > hoje - IDADE if a is not None and a != 0 else geracao <= 3
        if vivo:
            tratados.append(str(x["nome"]))
    for k, g in (("filhos", geracao - 1), ("irmaos", geracao)):
        if x.get(k):
            x[k] = [
                parente(y, g, hoje, tratados)
                for y in lista(x[k])
                if isinstance(y, dict) and y.get("nome")
            ]
    if vivo:
        x = {
            k: x[k]
            for k in (
                "nome",
                "sexo",
                "rel",
                "relacao",
                "lado",
                "par",
                "nivel",
                "filhos",
                "irmaos",
            )
            if x.get(k)
        }
    x["vivo"] = vivo
    return x


# ---------- tirar os nomes dos vivos de todos os textos ----------


class Esconde:
    """Substitui nos textos os nomes de pessoas vivas por "Pessoa viva".

    A busca ignora acentos e diferenças entre maiúsculas e minúsculas.
    Só substitui o primeiro nome isolado se nenhum falecido o compartilhar.
    Preserva os nomes completos dos falecidos.
    """

    ANTES, DEPOIS = r"(?<![^\W\d_])", r"(?![^\W\d_])"
    SANTO = "".join(
        f"(?<!{x} )"
        for x in (
            "Sao",
            "Santa",
            "Santo",
            "S.",
            "Sta.",
            "Senhora",
            "SAO",
            "SANTA",
            "SANTO",
            "SENHORA",
        )
    ).replace(".", r"\.")  # "Santa Clara" não é a Clara da família
    ARTIGO: ClassVar[dict[str, str]] = {
        "": "",
        "a": "",
        "o": "",
        "da": "de ",
        "do": "de ",
        "na": "em ",
        "no": "em ",
        "pela": "por ",
        "pelo": "por ",
        "ao": "a ",
        "à": "a ",
    }

    def __init__(
        self,
        vivos: Mapping[str, str | None],
        mortos: Iterable[str],
        lugares: Iterable[str] = (),
    ) -> None:
        self.vivos = {
            v: s for v, s in vivos.items() if v and v != ESCONDIDO
        }  # nome: sexo
        self.mortos = {m for m in mortos if m}
        self.trocas = 0

        def partes(n: str) -> list[str]:
            return [w for w in re.split(r"[\s.]+", dobra(n)) if w]

        def fortes(n: str) -> list[str]:
            return [
                w
                for w in partes(n)[1:]
                if w.lower() not in LIGACAO and len(w) > 1
            ]

        primeiros = {p[0].lower() for p in map(partes, self.mortos) if p}
        primeiros |= {
            dobra(n).lower() for n in lugares if " " not in n
        }  # uma cidade pode ter nome de gente
        todos = sorted(
            {re.escape(w) for v in self.vivos for w in fortes(v)},
            key=len,
            reverse=True,
        )
        self.regras, self.sos, self.ambiguos = [], set(), set()
        for v in sorted(self.vivos, key=len, reverse=True):
            p = partes(v)
            if not p:
                continue
            self.regras.append(
                (
                    re.compile(
                        self.ANTES
                        + r"[\W_]+".join(map(re.escape, p))
                        + self.DEPOIS,
                        re.IGNORECASE,
                    ),
                    self.vivos[v],
                )
            )
            so = p[0].lower() not in primeiros
            resto = todos if so else [re.escape(w) for w in fortes(v)]
            (self.sos if so else self.ambiguos).add(p[0])
            nome = f"(?:{re.escape(p[0])}|{re.escape(p[0].upper())})"
            liga = (
                r"(?:\s+(?:(?:d[aeo]s?|e)\s+)?(?i:" + "|".join(resto) + "))"
                if resto
                else ""
            )
            if so or liga:
                self.regras.append(
                    (
                        re.compile(
                            self.ANTES
                            + self.SANTO
                            + nome
                            + (liga + ("*" if so else "+") if liga else "")
                            + self.DEPOIS
                        ),
                        self.vivos[v],
                    )
                )
        fixos = {
            m for n in self.mortos for m in (n, " ".join(n.split()[:2]))
        } | {n for n in lugares if " " in n}
        fixos = sorted(
            (r"\s+".join(map(re.escape, dobra(m).split())) for m in fixos),
            key=len,
            reverse=True,
        )
        self.fixos = (
            re.compile(
                self.ANTES + "(?:" + "|".join(fixos) + ")" + self.DEPOIS,
                re.IGNORECASE,
            )
            if fixos
            else None
        )

    def texto(self, s: str) -> str:
        if not s or not self.regras:
            return s
        d = dobra(s)
        # Os intervalos protegidos só mudam quando há uma troca no texto.
        fixos = None
        for r, sexo in self.regras:
            sai: list[str] = []
            fim = 0
            for m in r.finditer(d):
                if fixos is None:
                    fixos = (
                        [f.span() for f in self.fixos.finditer(d)]
                        if self.fixos
                        else []
                    )
                a, b = m.span()
                if any(x <= a and y >= b and y - x > b - a for x, y in fixos):
                    continue
                art = re.search(
                    r"(?<![^\W_])([oa]|[dn][oa]|pel[oa]|ao|à) $",
                    s[:a],
                    re.IGNORECASE,
                )
                i = art.start(1) if art else a
                comeco = not s[:i].strip() or re.search(
                    r'[.!?:"\u201c]\s*$', s[:i]
                )
                t = art[1].lower() if art else ""
                t = (
                    "a " if t == "a" and sexo == "M" else self.ARTIGO[t]
                ) + "uma pessoa viva"  # "deu a Paulo" não é artigo
                if comeco:
                    t = ESCONDIDO if not art else t[0].upper() + t[1:]
                sai += [s[fim:i], t]
                fim = b
                self.trocas += 1
            if sai:
                s = "".join(sai) + s[fim:]
                d = dobra(s)
                fixos = None
        return s

    @overload
    def tudo(self, v: Ficha, menos: Collection[str] = ()) -> Ficha: ...

    @overload
    def tudo(
        self, v: list[Ficha], menos: Collection[str] = ()
    ) -> list[Ficha]: ...

    @overload
    def tudo(self, v: object, menos: Collection[str] = ()) -> object: ...

    def tudo(self, v: object, menos: Collection[str] = ()) -> object:
        if isinstance(v, str):
            return self.texto(v)
        if isinstance(v, list):
            return [self.tudo(x, menos) for x in v]
        if isinstance(v, dict):
            return {
                k: x if k in menos else self.tudo(x, menos)
                for k, x in v.items()
            }
        return v

    def restos(self, texto: str, tambem_primeiro: bool) -> list[str]:
        """Nomes de vivos que ainda aparecem no texto."""
        d, iguais = dobra(texto), {dobra(m).lower() for m in self.mortos}
        r: list[str] = []
        for v in self.vivos:
            if " " not in v or dobra(v).lower() in iguais:
                continue
            partes = dobra(v).split()
            # Sem o prenome nem vale testar os limites e os espaços do nome
            # completo.
            if partes and not re.search(
                re.escape(partes[0]), d, re.IGNORECASE
            ):
                continue
            padrao = (
                self.ANTES + r"\s+".join(map(re.escape, partes)) + self.DEPOIS
            )
            if any(
                not self.dentro(d, m.span())
                for m in re.finditer(padrao, d, re.IGNORECASE)
            ):
                r.append(v)
        if tambem_primeiro:
            for n in self.sos:
                if n not in d and n.upper() not in d:
                    continue
                padrao = (
                    self.ANTES
                    + self.SANTO
                    + f"(?:{re.escape(n)}|{re.escape(n.upper())})"
                    + self.DEPOIS
                )
                if any(
                    not self.dentro(d, m.span())
                    for m in re.finditer(padrao, d)
                ):
                    r.append(n)
        return r

    def dentro(
        self, d: str, span: tuple[int, int]
    ) -> bool:  # faz parte do nome de um falecido?
        a, b = span
        return bool(self.fixos) and any(
            m.start() <= a - max(0, a - 80)
            and m.end() >= b - max(0, a - 80)
            and m.end() - m.start() > b - a
            for m in self.fixos.finditer(d[max(0, a - 80) : b + 80])
        )


# ---------- a montagem ----------


def monta(
    dados: pathlib.Path,
    fotos: pathlib.Path,
    sem_vivos: bool = False,
    hoje: int | None = None,
) -> tuple[str, list[str], dict[str, int]]:
    """Monta uma página independente com os dados e as fotos da família.

    Args:
        dados: Pasta com os arquivos JSON da árvore.
        fotos: Pasta das imagens referenciadas nas fichas.
        sem_vivos: Oculta também os nomes das pessoas possivelmente vivas.
        hoje: Ano de referência para estimar idades. O padrão é o ano atual.

    Returns:
        Uma tupla com o HTML, os avisos e as contagens da montagem.

    Raises:
        SystemExit: Falta a pessoa na posição 1 ou a revisão final detectou
            nomes de pessoas vivas na versão que deveria ocultá-los.
    """
    dados, fotos = pathlib.Path(dados), pathlib.Path(fotos)
    ano_atual = hoje or dt.date.today().year
    avisos: list[str] = []
    bp = le(dados, "pessoas.json", "pessoas", avisos, obrigatorio=True)
    bd, bl = (
        le(dados, "documentos.json", "documentos", avisos),
        le(dados, "lugares.json", "lugares", avisos),
    )
    bh, bf = (
        le(dados, "historias.json", "historias", avisos),
        le(dados, "familia.json", None, avisos),
    )

    # familia.json: tudo nele é opcional
    fora = set()
    for q in lista(bf.get("fora")):
        if isinstance(q, int) and q > 1:
            fora.add(q)
        else:
            avisos.append(f'familia.json: posição de "fora" não vale: {q}')

    def e_fora(pos: int) -> bool:  # a posição fora e quem viria acima dela
        while pos > 1:
            if pos in fora:
                return True
            pos >>= 1
        return False

    # pessoas: primeiro resolve grupos de implexo (mesmo_que) e decide
    # vivo/morto por grupo
    # ANTES de aplicar 'fora', para que uma canônica viva em 'fora' continue
    # protegendo seus ponteiros.
    brutos_p = fichas(bp, "pessoas", "pessoas.json", avisos)
    brutos = fichas(bd, "documentos", "documentos.json", avisos)

    por_pos_todos: dict[int, Ficha] = {}
    for raw in brutos_p:
        pos = raw.get("pos")
        if (
            not isinstance(pos, int)
            or isinstance(pos, bool)
            or pos < 1
            or not raw.get("nome")
            or pos in por_pos_todos
        ):
            avisos.append(
                "pessoa pulada (sem posição, sem nome ou "
                f"repetida): {pos} {raw.get('nome')}"
            )
            continue
        p = dict(raw)
        p["nome"] = " ".join(str(p["nome"]).split())
        por_pos_todos[pos] = p

    # Resolve mesmo_que em cada ficha (sem ciclos nem alvos inexistentes)
    # considerando também quem está em 'fora'
    raiz_grupo = {}
    for pos, p in por_pos_todos.items():
        mq = p.get("mesmo_que")
        if mq is None:
            raiz_grupo[pos] = pos
            continue
        if (
            not isinstance(mq, int)
            or isinstance(mq, bool)
            or mq < 1
            or mq == pos
        ):
            if not e_fora(pos):
                avisos.append(
                    f"{pos} {p['nome']}: mesmo_que inválido ({mq}), ignorado"
                )
            p.pop("mesmo_que", None)
            raiz_grupo[pos] = pos
        elif mq not in por_pos_todos:
            if not e_fora(pos):
                avisos.append(
                    f"{pos} {p['nome']}: mesmo_que aponta "
                    f"para posição que não existe ({mq}), "
                    "ignorado"
                )
            p.pop("mesmo_que", None)
            raiz_grupo[pos] = pos
        else:
            vistos_mq, atual = {pos}, mq
            while (
                atual in por_pos_todos
                and por_pos_todos[atual].get("mesmo_que") is not None
            ):
                prox = por_pos_todos[atual].get("mesmo_que")
                if (
                    not isinstance(prox, int)
                    or isinstance(prox, bool)
                    or prox < 1
                    or prox in vistos_mq
                    or prox not in por_pos_todos
                ):
                    atual = None
                    break
                vistos_mq.add(prox)
                atual = prox
            if atual is None:
                if not e_fora(pos):
                    avisos.append(
                        f"{pos} {p['nome']}: ciclo em mesmo_que, ignorado"
                    )
                p.pop("mesmo_que", None)
                raiz_grupo[pos] = pos
            else:
                p["mesmo_que"] = atual
                raiz_grupo[pos] = atual

    # Agrupa canônica + ponteiros (incluindo quem está em 'fora') e decide
    # vivo/morto antes de chamar anota()
    grupos = {}
    for pos, p in por_pos_todos.items():
        grupos.setdefault(raiz_grupo[pos], []).append(p)

    grupo_vivo = {}
    motivo_por_grupo = {}
    for raiz_g, membros in grupos.items():
        if any(m.get("vivo") is True for m in membros):
            grupo_vivo[raiz_g] = True
            continue
        m_grupo = parece_viva_grupo(membros, brutos, ano_atual)
        if m_grupo is not None:
            grupo_vivo[raiz_g] = True
            motivo_por_grupo[raiz_g] = m_grupo
        else:
            grupo_vivo[raiz_g] = False

    # Agora aplica 'fora'; ponteiros cuja canônica saiu herdam dados e
    # proteções do grupo
    por_pos_bruto: dict[int, Ficha] = {}
    for pos, p in por_pos_todos.items():
        if e_fora(pos):
            avisos.append(
                f"posição {pos} fora por escolha da família: não entrou"
            )
            continue
        por_pos_bruto[pos] = p

    # Se a canônica de um grupo saiu por 'fora', promove o primeiro membro
    # visível (ou limpa mesmo_que)
    nova_canon = {}
    for pos, p in por_pos_bruto.items():
        raiz_g = raiz_grupo[pos]
        if p.get("mesmo_que") and p["mesmo_que"] not in por_pos_bruto:
            if raiz_g not in nova_canon:
                nova_canon[raiz_g] = pos
                p.pop("mesmo_que", None)
            else:
                p["mesmo_que"] = nova_canon[raiz_g]

    pessoas, vistos, vivos, nomes_vivos, nomes_mortos = (
        [],
        set(),
        set(),
        {},
        set(),
    )

    def anota(x: Ficha) -> None:
        if x.get("vivo"):
            nomes_vivos[str(x["nome"])] = x.get("sexo")
        else:
            nomes_mortos.add(str(x["nome"]))
            nomes_mortos.update(str(n) for n in lista(x.get("outros_nomes")))
        for y in _registros(x.get("filhos")):
            anota(y)
        for y in _registros(x.get("irmaos")):
            anota(y)

    def dos_lados(p: Ficha, campos: Iterable[str]) -> None:
        """Filtra os parentes da ficha conforme as regras de privacidade."""
        pos, tratados = _posicao(p), []
        for k in campos:
            ok = [
                x
                for x in lista(p.get(k))
                if isinstance(x, dict) and x.get("nome")
            ]
            if len(ok) < len(lista(p.get(k))):
                avisos.append(
                    f'{pos}: em "{k}", '
                    f"{len(lista(p.get(k))) - len(ok)} sem "
                    "nome, pulado"
                )
            parentes = [parente(x, ger(pos), ano_atual, tratados) for x in ok]
            p[k] = parentes
            for x in parentes:
                if k != "irmaos_e_filhos" and x.get("nivel") not in NIVEIS:
                    if x.get("nivel"):
                        avisos.append(
                            f'{pos}: nível desconhecido em "{k}": {x["nivel"]}'
                        )
                    x["nivel"] = (
                        "familia"
                        if x.get("nivel") or k == "pares"
                        else "certo"
                    )
                anota(x)
        if tratados:
            avisos.append(
                f"{pos} {p['nome']}: parentes sem notícia de "
                "morte, tratados como vivos: "
                f"{', '.join(tratados)}"
            )

    motivo_avisado = set()
    for pos, p in por_pos_bruto.items():
        vistos.add(pos)
        raiz_g = raiz_grupo[pos]
        canon = por_pos_todos[raiz_g]
        if pos != raiz_g and not grupo_vivo[raiz_g]:
            for k in ("sexo", "anos", "nasc", "morte", "titulo", "id"):
                if not p.get(k) and canon.get(k):
                    p[k] = canon[k]
            if not p.get("outros_nomes") and canon.get("outros_nomes"):
                p["outros_nomes"] = list(lista(canon["outros_nomes"]))
        motivo = motivo_por_grupo.get(raiz_g)
        if motivo is not None and raiz_g not in motivo_avisado:
            motivo_avisado.add(raiz_g)
            avisos.append(
                f"{pos} {p['nome']}: {motivo}. Foi tratada "
                'como viva. Se já morreu, preencha "morte" '
                '(sem data, escreva "Já morreu")'
            )
        if grupo_vivo[
            raiz_g
        ]:  # de quem está vivo só entram o nome, o sexo e os irmãos
            vivos.add(pos)
            nomes_grupo = []
            for m in grupos[raiz_g]:
                nomes_grupo.append(m["nome"])
                nomes_grupo.extend(map(str, lista(m.get("outros_nomes"))))
            nomes_vivos.update(
                {n: p.get("sexo") or canon.get("sexo") for n in nomes_grupo}
            )
            ficha_viva = {
                "pos": pos,
                "nome": p["nome"],
                "sexo": p.get("sexo") or canon.get("sexo"),
                "vivo": True,
                "nivel": "certo",
            }
            if p.get("mesmo_que"):
                ficha_viva["mesmo_que"] = p["mesmo_que"]
            elif p.get("irmaos"):
                ficha_viva["irmaos"] = p["irmaos"]
                dos_lados(ficha_viva, ("irmaos",))
            descendentes = [k for k in DESCENDENTES if pos == 1 and p.get(k)]
            ficha_viva.update({k: p[k] for k in descendentes})
            dos_lados(ficha_viva, descendentes)
            pessoas.append(ficha_viva)
            continue
        p["vivo"] = False
        if p.get("nivel") not in NIVEIS:
            avisos.append(
                f"{pos} {p['nome']}: nível desconhecido "
                f'({p.get("nivel")}), virou "familia"'
            )
            p["nivel"] = "familia"
        for k in ("nasc", "morte"):
            v = p.get(k)
            v = (
                {"texto": str(v)}
                if isinstance(v, (str, int)) and v
                else v
                if isinstance(v, dict)
                else None
            )
            if v is not None and v:
                v = {
                    "texto": str(v.get("texto") or v.get("ano") or ""),
                    "ano": ano_de(v.get("ano")),
                    "lugar": v.get("lugar") or None,
                }
            p[k] = v
        for k in ("outros_nomes", "historia", "duvidas"):
            p[k] = [str(x) for x in lista(p.get(k)) if x]
        fatos = []
        for f in lista(p.get("fatos")):
            if isinstance(f, dict) and f.get("texto"):
                fatos.append(
                    {
                        **f,
                        "texto": str(f["texto"]),
                        "ano": ano_de(f.get("ano")),
                        "docs": [str(x) for x in lista(f.get("docs"))],
                    }
                )
            else:
                avisos.append(f"{pos}: fato pulado, sem texto")
        p["fatos"] = fatos
        passo = p.get("passo")
        if not isinstance(passo, dict):
            passo = {}
        passo["docs"] = [str(x) for x in lista(passo.get("docs"))]
        p["passo"] = passo
        dos_lados(
            p,
            (
                "irmaos",
                "pares",
                "irmaos_e_filhos",
                *(k for k in DESCENDENTES if pos == 1 and p.get(k)),
            ),
        )
        anota(p)
        pessoas.append(p)
    if 1 not in vistos:
        raise SystemExit(
            "pessoas.json: falta a posição 1. É dela que a árvore sobe."
        )
    avisos.extend(
        f"{pos}: o filho dela ou dele ({pos >> 1}) não está na lista"
        for pos in sorted(vistos)
        if pos > 1 and pos >> 1 not in vistos
    )

    # avisa se há antepassados pendurados acima de um ponteiro mesmo_que
    # (eles ficam fora do desenho)
    ponteiros = {
        p["pos"]: p["mesmo_que"] for p in pessoas if p.get("mesmo_que")
    }
    for pos in sorted(vistos):
        anc = pos >> 1
        while anc >= 1:
            if anc in ponteiros:
                avisos.append(
                    f"{pos}: está acima de um ponteiro "
                    f"mesmo_que (posição {anc}); mova os "
                    "pais para a posição canônica "
                    f"{ponteiros[anc]}"
                )
                break
            anc >>= 1

    # documentos
    docs, slugs = [], set()
    for documento in brutos:
        d = documento
        s = d.get("slug")
        if (
            not isinstance(s, str)
            or not re.fullmatch(r"[\w-]+", s)
            or not d.get("titulo")
            or s in slugs
        ):
            avisos.append(
                "documento pulado (sem título, repetido ou "
                f"com slug que não vale): {s}"
            )
            continue
        slugs.add(s)
        d = {
            **d,
            "titulo": str(d["titulo"]),
            "ano": ano_de(d.get("ano")),
            "tipo": str(d.get("tipo") or "papel"),
        }
        d["papeis"] = [
            x
            for x in lista(d.get("papeis"))
            if isinstance(x, dict)
            and (x.get("pos") or x.get("nome"))
            and not (isinstance(x.get("pos"), int) and e_fora(x["pos"]))
        ]
        d["_vivo"] = any(x.get("pos") in vivos for x in d["papeis"])
        d["_nasc"] = any(
            x.get("pos") in vivos and NASCEU.match(str(x.get("papel") or ""))
            for x in d["papeis"]
        )
        if d["_nasc"]:
            avisos.append(
                f"{s}: é o registro de uma pessoa viva, o "
                "papel dela saiu. A data e o título do "
                "documento contam quando ela nasceu: veja "
                "se ele precisa estar aqui"
            )
        elif d["_vivo"]:
            avisos.append(f"{s}: cita pessoa viva, o papel dela saiu")
        if d["_vivo"]:
            d["papeis"] = [x for x in d["papeis"] if x.get("pos") not in vivos]
        link = d.get("link")
        if link is not None and link and not re.match(r"https?://", str(link)):
            avisos.append(f"{s}: o link não começa com http, saiu")
            d["link"] = None
        docs.append(d)

    # lugares
    lugares, ls = [], set()

    def coordenada(v: object, limite: int) -> bool:
        return (
            isinstance(v, (int, float))
            and not isinstance(v, bool)
            and abs(v) <= limite
        )

    for lugar in fichas(bl, "lugares", "lugares.json", avisos):
        if (
            lugar.get("slug")
            and lugar.get("nome")
            and coordenada(lugar.get("lat"), 85)
            and coordenada(lugar.get("lon"), 180)
            and lugar["slug"] not in ls
        ):
            ls.add(lugar["slug"])
            lugares.append(lugar)
        else:
            avisos.append(
                "lugar pulado (sem slug, sem nome, sem "
                "latitude e longitude, ou repetido): "
                f"{lugar.get('slug') or lugar.get('nome')}"
            )

    # histórias
    historias = []
    for historia in fichas(bh, "historias", "historias.json", avisos):
        h = historia
        blocos = h.get("blocos")
        if (
            not h.get("slug")
            or not h.get("titulo")
            or not isinstance(blocos, list)
            or any(x["slug"] == h["slug"] for x in historias)
        ):
            avisos.append(
                "história pulada (sem slug, sem título, sem "
                f"blocos ou repetida): {h.get('slug')}"
            )
            continue
        h = {"resumo": "", "lugar": "", **h, "anos": str(h.get("anos") or "?")}
        certos = [
            b
            for b in blocos
            if isinstance(b, dict)
            and b.get("t") in BLOCOS
            and (not BLOCOS[b["t"]] or b.get(BLOCOS[b["t"]]))
        ]
        if len(certos) < len(blocos):
            avisos.append(
                f"história {h['slug']}: blocos pulados, de "
                "tipo desconhecido ou vazios: "
                f"{len(blocos) - len(certos)}"
            )
        h["blocos"] = certos
        for b in certos:
            if b["t"] == "cap":
                b["data"], b["tit"] = (
                    str(b.get("data") or ""),
                    str(b.get("tit") or ""),
                )
            if b["t"] in ("candidatos", "linha"):
                b["l"] = [
                    {**x, "data": str(x.get("data") or "")}
                    for x in lista(b["l"])
                    if isinstance(x, dict)
                ]
            if b["t"] == "conta":
                b["l"] = [
                    x
                    for x in lista(b["l"])
                    if isinstance(x, list) and len(x) == 2
                ]
            for k in ("x", "docs", "l", "f"):
                if k in b:
                    b[k] = lista(b[k])
        for k in ("firme", "lado", "falta", "fontes"):
            h[k] = [str(x) for x in lista(h.get(k))]
        h["liga"] = [q for q in lista(h.get("liga")) if isinstance(q, int)]
        h["quem"] = [
            q
            for q in lista(h.get("quem"))
            if isinstance(q, list) and len(q) == 2
        ]
        historias.append(h)
        citados = [
            k
            for b in h["blocos"]
            for k in (b.get("docs") or [])
            + ([b["doc"]] if b.get("doc") else [])
        ] + re.findall(
            r"\[\[([\w-]+)\|", json.dumps(h["blocos"], ensure_ascii=False)
        )
        avisos += [
            f"história {h['slug']}: documento citado não existe: {k}"
            for k in citados
            if k not in slugs
        ]
        avisos += [
            f"história {h['slug']}: pessoa não existe: {q}"
            for q in [x[0] for x in h["quem"]] + h["liga"]
            if q not in vistos
        ]

    # citações que não levam a lugar nenhum
    for p in pessoas:
        citados = list((p.get("passo") or {}).get("docs") or [])
        lug = [(p.get(k) or {}).get("lugar") for k in ("nasc", "morte")]
        for f in _registros(p.get("fatos")):
            citados.extend(lista(f["docs"]))
            lug.append(f.get("lugar"))
        avisos += [
            f"{p['pos']}: documento citado não existe: {s}"
            for s in citados
            if s not in slugs
        ]
        avisos += [
            f"{p['pos']}: lugar sem ficha: {s}"
            for s in lug
            if s and s not in ls
        ]
    for d in docs:
        if d.get("lugar") and d["lugar"] not in ls:
            avisos.append(f"{d['slug']}: lugar sem ficha: {d['lugar']}")
        for x in d["papeis"]:
            if x.get("pos") and x["pos"] not in vistos:
                avisos.append(
                    f"{d['slug']}: papel aponta para posição "
                    f"que não existe: {x['pos']}"
                )

    # nomes dos ramos: os que a família escolheu, ou os sobrenomes
    nome_de = {p["pos"]: p["nome"] for p in pessoas}
    escolhidos = bf.get("ramos")
    if not isinstance(escolhidos, dict):
        escolhidos = {}
    ramos = {}
    for r, de in DE.items():
        e = escolhidos.get(str(r))
        e = e.get("nome") if isinstance(e, dict) else e
        ramos[r] = (
            str(e)
            if e
            else sobrenome(nome_de.get(r))
            or sobrenome(nome_de.get(2 * r))
            or de[0].upper() + de[1:]
        )
    for r, nome_ramo in ramos.items():
        if (
            not escolhidos.get(str(r))
            and list(ramos.values()).count(nome_ramo) > 1
        ):
            ramos[r] = f"{nome_ramo} ({DE[r]})"
    curtos = bf.get("nomes_curtos")
    if not isinstance(curtos, dict):
        curtos = {}
    familia: Ficha = {
        "titulo": str(bf.get("titulo") or "Nossa família"),
        "ramos": {r: {"nome": n} for r, n in ramos.items()},
        "fora": sorted(fora),
        "nomes_curtos": {
            k: str(v)
            for k, v in curtos.items()
            if str(k).isdigit() and int(k) not in vivos
        },
        "outra_arvore": outra_arvore(
            bf.get("outra_arvore"), sem_vivos, avisos
        ),
        "sem_vivos": bool(sem_vivos),
        "feita": dt.date.today().strftime("%d/%m/%Y"),
    }
    descartados = fichas(bp, "descartados", "pessoas.json", avisos)

    # fotos
    arqs = {}
    for d in docs:
        if not d.get("foto"):
            d["foto"] = None
            continue
        f = fotos / pathlib.Path(str(d["foto"])).name
        if not f.is_file():
            avisos.append(f"{d['slug']}: foto não encontrada: {d['foto']}")
            d["foto"] = None
        elif mime(f.read_bytes()[:16]) is None:
            avisos.append(
                f"{d['slug']}: a foto não é JPG, PNG nem WebP: {d['foto']}"
            )
            d["foto"] = None
        else:
            arqs[d["foto"]] = f

    esc = None
    if sem_vivos:
        esc = Esconde(
            nomes_vivos,
            nomes_mortos,
            {
                str(lugar[k])
                for lugar in lugares
                for k in ("nome", "regiao")
                if lugar.get(k)
            },
        )
        for n in sorted(set(nomes_vivos) & nomes_mortos):
            avisos.append(
                "há uma pessoa viva e uma falecida com o "
                f"mesmo nome ({n}): o nome da falecida ficou "
                "na ficha dela"
            )
        pessoas, docs, historias, arqs = tira_vivos(
            esc, pessoas, docs, historias, arqs, avisos
        )
        lugares, descartados, familia = (
            esc.tudo(lugares, ("slug", "nome", "regiao")),
            esc.tudo(descartados),
            esc.tudo(familia),
        )
        novos = {d["_era"]: d["slug"] for d in docs}
        for x in descartados:
            x["docs"] = [novos[k] for k in lista(x.get("docs")) if k in novos]
        if esc.ambiguos:
            t = json.dumps(
                [
                    [
                        {
                            k: v
                            for k, v in p.items()
                            if k not in ("nome", "outros_nomes")
                        }
                        for p in pessoas
                    ],
                    docs,
                    historias,
                    descartados,
                ],
                ensure_ascii=False,
            )
            t = esc.fixos.sub(" ", dobra(t)) if esc.fixos else dobra(t)
            for n in sorted(esc.ambiguos):
                if re.search(Esconde.ANTES + re.escape(n) + Esconde.DEPOIS, t):
                    avisos.append(
                        f'os textos citam "{n}" sem '
                        "sobrenome. Há gente viva e "
                        "falecida com esse primeiro nome: "
                        "confira quem é"
                    )
    for d in docs:
        d.pop("_vivo", None)
        d.pop("_nasc", None)
        d.pop("_era", None)

    css = "\n".join(
        f.read_text("utf-8")
        for f in [AQUI / "estilo.css", *sorted((AQUI / "css").glob("*.css"))]
    )
    js = "\n".join(
        f.read_text("utf-8") for f in sorted((AQUI / "js").glob("*.js"))
    )
    modelo = (
        (AQUI / "modelo.html")
        .read_text("utf-8")
        .replace("/*TITULO*/", html.escape(str(familia["titulo"])))
    )
    pacote = {
        "familia": familia,
        "pessoas": pessoas,
        "documentos": docs,
        "lugares": lugares,
        "historias": historias,
        "descartados": descartados,
    }

    def junta(imagens: dict[str, str]) -> str:
        t = json.dumps(
            {**pacote, "fotos": imagens},
            ensure_ascii=False,
            separators=(",", ":"),
        )
        t = (
            t.replace("<", "\\u003c")
            .replace("\u2028", "\\u2028")
            .replace("\u2029", "\\u2029")
        )
        h = modelo
        for k, v in (("/*CSS*/", css), ("/*DADOS*/", t), ("/*JS*/", js)):
            a, b = h.split(k, 1)
            h = a + v + b
        return h

    pagina = junta(embute(arqs))
    tamanho_antes = len(pagina.encode()) if arqs else 0
    if arqs and tamanho_antes > TETO * 0.97:
        prog = redimensionador()
        if prog is None:
            avisos.append(
                "o arquivo ficou grande. Nenhum programa "
                "para encolher fotos foi encontrado (sips "
                "no macOS, ImageMagick ou ffmpeg): elas "
                "ficaram no tamanho original. Se quiser um "
                "arquivo menor, encolha as fotos antes"
            )
        else:
            reduziu = False
            for lado, q in ((2000, 72), (1700, 66), (1400, 60), (1200, 55)):
                tentativa = junta(embute(arqs, lado, q, prog))
                tamanho = len(tentativa.encode())
                if tamanho < tamanho_antes:
                    pagina = tentativa
                    tamanho_antes = tamanho
                    reduziu = True
                    avisos.append(
                        "passou do tamanho: fotos "
                        f"encolhidas para {lado} pontos "
                        f"({prog})"
                    )
                if tamanho_antes <= TETO * 0.97:
                    break
            if not reduziu:
                avisos.append(
                    f"o arquivo ficou grande e {prog} não "
                    "conseguiu diminuir as fotos; encolha "
                    "antes se quiser um arquivo menor"
                )

    # última conferência, no arquivo já pronto. Se sobrou algum nome, nada é
    # gravado.
    if esc:
        sobrou = esc.restos(
            json.dumps(pacote, ensure_ascii=False), True
        ) + esc.restos(junta({}), False)
        if sobrou:
            raise SystemExit(
                f"Não gravei: ainda há {len(set(sobrou))} "
                "nome de gente viva no arquivo. Confira nos "
                f"dados: {', '.join(sorted(set(sobrou)))}"
            )
    conta = {
        "pessoas": len(pessoas),
        "documentos": len(docs),
        "fotos": len(arqs),
        "lugares": len(lugares),
        "historias": len(historias),
        "vivos": len(vivos),
    }
    return pagina, avisos, conta


def tira_vivos(
    esc: Esconde,
    pessoas: list[Ficha],
    docs: list[Ficha],
    historias: list[Ficha],
    arqs: Fotos,
    avisos: list[str],
) -> tuple[list[Ficha], list[Ficha], list[Ficha], Fotos]:
    """Oculta nomes de vivos e fotos de documentos que os mencionam."""

    def parentes(lista_parentes: object) -> list[Ficha]:
        r = []
        for x in _registros(lista_parentes):
            y = {
                k: v
                if k in ("nome", "outros_nomes", "filhos", "irmaos", "par")
                else esc.tudo(v, ("docs", "hist"))
                for k, v in x.items()
            }
            y["nome"] = ESCONDIDO if x["vivo"] else x["nome"]
            if y.get("par") in esc.vivos:
                y["par"] = ESCONDIDO
            for k in ("filhos", "irmaos"):
                if x.get(k):
                    y[k] = parentes(x[k])
            r.append(y)
        return r

    novas = []
    for p in pessoas:
        if p["vivo"]:
            q = p.copy()
            q["nome"] = ESCONDIDO
            for k in ("irmaos", *DESCENDENTES):
                if p.get(k):
                    q[k] = parentes(p[k])
            novas.append(q)
            continue
        q = {
            k: v
            if k
            in (
                "nome",
                "outros_nomes",
                "irmaos",
                "pares",
                "irmaos_e_filhos",
                "id",
            )
            else esc.tudo(v, ("lugar", "docs"))
            for k, v in p.items()
        }
        for k in ("irmaos", "pares", "irmaos_e_filhos"):
            q[k] = parentes(p[k])
        for k in DESCENDENTES:
            if p["pos"] == 1 and p.get(k):
                q[k] = parentes(p[k])
        novas.append(q)

    ficam: list[Ficha] = []
    troca: dict[object, str] = {}
    imagens: Fotos = {}
    for d in docs:
        if d["_nasc"] or (d["_vivo"] and not d["papeis"]):
            avisos.append(
                f"{d['slug']}: é de gente viva, não entrou nesta versão"
            )
            continue
        antes = esc.trocas
        n = {
            **esc.tudo(d, ("slug", "foto", "link", "lugar")),
            "_era": d["slug"],
            "slug": f"papel-{len(ficam) + 1}",
        }
        if (
            d["_vivo"] or esc.trocas > antes
        ):  # a foto e o original mostram o nome
            if d.get("foto"):
                avisos.append(
                    f"{d['slug']}: cita pessoa viva, a foto "
                    "não entrou nesta versão"
                )
            n["foto"] = n["link"] = None
        elif isinstance((foto := d.get("foto")), str) and foto:
            n["foto"] = f"foto-{len(ficam) + 1}"
            imagens[n["foto"]] = arqs[foto]
        troca[d["slug"]] = n["slug"]
        ficam.append(n)

    def segue(chaves: Iterable[object]) -> list[str]:
        return [troca[k] for k in chaves if k in troca]

    for p in novas:
        for x in _registros(p.get("fatos")):
            x["docs"] = segue(lista(x["docs"]))
        passo = p.get("passo")
        if isinstance(passo, dict) and passo:
            passo["docs"] = segue(lista(passo["docs"]))
        for x in _registros(p.get("pares")):
            if x.get("docs"):
                x["docs"] = segue(lista(x["docs"]))

    def liga(s: str) -> str:
        return re.sub(
            r"\[\[([\w-]+)\|([^\]]+)\]\]",
            lambda m: f"[[{troca[m[1]]}|{m[2]}]]" if m[1] in troca else m[2],
            s,
        )

    contos = []
    for i, historia in enumerate(historias, 1):
        h = historia
        h = json.loads(
            liga(
                json.dumps(
                    esc.tudo(h, ("slug", "doc", "docs")), ensure_ascii=False
                )
            )
        )
        for b in h["blocos"]:
            if b.get("docs"):
                b["docs"] = segue(b["docs"])
            if b.get("doc"):
                b["doc"] = troca.get(b["doc"])
        contos.append((h, i))
    renome = {h["slug"]: f"historia-{i}" for h, i in contos}
    for h, i in contos:
        h["slug"] = f"historia-{i}"
    for p in novas:
        for x in _registros(p.get("pares")):
            if x.get("hist"):
                x["hist"] = [
                    renome[k] for k in lista(x["hist"]) if k in renome
                ]
    return novas, ficam, [h for h, _ in contos], imagens


def mime(b: bytes) -> str | None:
    return (
        "image/png"
        if b[:4] == b"\x89PNG"
        else "image/webp"
        if b[8:12] == b"WEBP"
        else "image/jpeg"
        if b[:2] == b"\xff\xd8"
        else None
    )


def redimensionador() -> str | None:
    """Localiza o primeiro redimensionador disponível.

    A ordem de preferência é sips, magick, convert e ffmpeg.
    """
    # No Windows, "convert" no PATH costuma ser o utilitário de disco
    # System32\convert.exe.
    candidatos = (
        ("sips", "magick", "ffmpeg")
        if sys.platform == "win32"
        else ("sips", "magick", "convert", "ffmpeg")
    )
    for nome in candidatos:
        if shutil.which(nome) is not None:
            return nome
    return None


def embute(
    arqs: Fotos,
    lado: int | None = None,
    q: int | None = None,
    programa: str | None = None,
) -> dict[str, str]:
    """As fotos viram texto dentro da página. Com lado e q, encolhe antes."""
    out = {}
    prog = programa or (redimensionador() if lado not in (None, 0) else None)
    with tempfile.TemporaryDirectory() as t:
        for i, (nome, f) in enumerate(sorted(arqs.items())):
            b = f.read_bytes()
            if (
                lado is not None
                and lado != 0
                and prog is not None
                and q is not None
            ):
                s = pathlib.Path(t) / f"{i}.jpg"
                if prog == "sips":
                    cmd = [
                        "sips",
                        "-Z",
                        str(lado),
                        "-s",
                        "format",
                        "jpeg",
                        "-s",
                        "formatOptions",
                        str(q),
                        str(f),
                        "--out",
                        str(s),
                    ]
                elif prog in ("magick", "convert"):
                    cmd = [
                        prog,
                        str(f),
                        "-resize",
                        f"{lado}x{lado}>",
                        "-quality",
                        str(q),
                        str(s),
                    ]
                else:
                    qv = str(max(2, round((100 - q) / 3)))
                    cmd = [
                        "ffmpeg",
                        "-y",
                        "-loglevel",
                        "error",
                        "-i",
                        str(f),
                        "-vf",
                        (
                            f"scale='min({lado},iw)':'min({lado},"
                            "ih)':force_original_aspect_ratio=de"
                            "crease"
                        ),
                        "-q:v",
                        qv,
                        str(s),
                    ]
                r = subprocess.run(cmd, capture_output=True, check=False)
                if (
                    r.returncode == 0
                    and s.is_file()
                    and s.stat().st_size < len(b)
                ):
                    b = s.read_bytes()
            out[nome] = (
                f"data:{mime(b)};base64," + base64.b64encode(b).decode()
            )
    return out


def main(argv: list[str] | None = None) -> None:
    a = argparse.ArgumentParser(
        description=(
            "Junta os dados e as fotos da família em uma página "
            "só, que abre sem internet."
        )
    )
    a.add_argument(
        "dados",
        nargs="?",
        default="dados",
        help="pasta com pessoas.json e os outros (padrão: ./dados)",
    )
    a.add_argument(
        "fotos",
        nargs="?",
        help="pasta das fotos (padrão: fotos, ao lado da pasta dos dados)",
    )
    a.add_argument(
        "saida",
        nargs="?",
        help=(
            "arquivo que será criado (padrão: arvore.html, ao "
            "lado da pasta dos dados)"
        ),
    )
    a.add_argument(
        "--sem-vivos",
        action="store_true",
        help=(
            'troca o nome de quem está vivo por "Pessoa viva" '
            "dentro do próprio arquivo"
        ),
    )
    o = a.parse_args(argv)
    dados = pathlib.Path(o.dados).resolve()
    fotos = pathlib.Path(o.fotos) if o.fotos else dados.parent / "fotos"
    saida = (
        pathlib.Path(o.saida)
        if o.saida
        else dados.parent
        / ("arvore-sem-vivos.html" if o.sem_vivos else "arvore.html")
    )
    configura = getattr(sys.stdout, "reconfigure", None)
    if callable(configura):
        configura(encoding="utf-8", errors="replace")
    pagina, avisos, n = monta(dados, fotos, o.sem_vivos)
    saida.write_text(pagina, "utf-8")
    print(
        f"{saida}  {len(pagina.encode()) / 1048576:.1f} MB. "
        f"Pessoas: {n['pessoas']}, documentos: "
        f"{n['documentos']}, fotos: {n['fotos']}, lugares: "
        f"{n['lugares']}, histórias: {n['historias']}."
    )
    descricao = "pessoa viva" if n["vivos"] == 1 else "pessoas vivas"
    print(
        f" {n['vivos']} {descricao}: "
        + (
            "os nomes não estão no arquivo."
            if o.sem_vivos
            else (
                "só o nome, o sexo e os irmãos estão no arquivo."
                " Para mostrar a outras pessoas, use "
                "--sem-vivos."
            )
        )
    )
    for x in avisos:
        print(" aviso:", x)


if __name__ == "__main__":
    main()
