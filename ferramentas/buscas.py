#!/usr/bin/env python3
r"""Registra e consulta o andamento das buscas em minha-familia/buscas.csv.

Antes de abrir um livro, use ver para conferir as buscas anteriores.
A consulta aceita grafias antigas, como Mogi e Moji, e números de filme
com ou sem zeros à esquerda.

    python3 buscas.py ver "Vila do Ipê" --anos 1880-1885
    python3 buscas.py ver 4700000

Depois da pesquisa, acrescente uma linha ao diário com anotar:

    python3 buscas.py anotar --onde "FamilySearch, filme 004700000" \
        --lugar "Vila do Ipê" --anos 1880-1885 --procurei "Bento Jatobá" \
        --como imagem --li "imagens 1 a 30" --falta "31 a 50" \
        --resultado "não achei"

Ao concluir a leitura, repita os dados da busca sem --falta. Se o site
falhar, registre a mensagem em --resultado, por exemplo "429" ou
"sessão vencida". A busca ficará marcada para refazer.

Use faltando para ver buscas incompletas e resultados negativos sem
teste de controle. Use placar para comparar os resultados por método e
por site. O diário pode ser aberto no Excel.

    python3 buscas.py faltando
    python3 buscas.py placar
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import re
import sys
from collections.abc import Iterable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nomes import GRUPO, PARTICULAS, limpo
from tabela_csv import detectar, em_texto, trava

Linha = dict[str, str]

DIARIO = (
    Path(__file__).resolve().parent.parent / "minha-familia" / "buscas.csv"
)
COLUNAS = [
    "dia",
    "onde",
    "lugar",
    "anos",
    "procurei",
    "como",
    "li",
    "falta",
    "teste",
    "resultado",
    "link",
    "quem",
]
COMO = ("imagem", "transcrição", "busca", "índice", "livro")
ZERO = re.compile(
    r"(nada|zero|0+(?!\d)|nao (ha|achei|achou|achado|encontr|"
    r"aparece|consta|tem)|nenhum|ninguem|sem resultado)"
)
FALHA = re.compile(
    r"\b(erro|falh|nao abri|nao carreg|fora do ar|nao pesquisad|nao "
    r"respond|nao funcion|em manutencao|tempo esgotado|captcha|"
    r"faca sua busca novamente|tente (novamente )?mais tarde|sessao "
    r"(venc|expir)|(site|busca|acesso) (\w+ )?(bloque|caiu|travou))"
)
# "429", "deu 503" e "403, acesso negado" são o site recusando. "403 fichas"
# é resultado de busca.
CODIGO_DO_SITE = re.compile(
    r"(^|\b(http|deu|veio|codigo|resposta) )(401|403|429|"
    r"50[234])(?=$|[,.;:)]| (do|da|no|na|e|por)\b)"
)
SOLTAS = PARTICULAS | {
    "n",
    "s",
    "nossa",
    "senhora",
}  # "N. S. do Monte" e "Nossa Senhora do Monte"
SITES_CONHECIDOS = {
    "familysearch": "familysearch",
    "fs": "familysearch",
    "digitarq": "digitarq",
    "antt": "digitarq",
    "hemeroteca": "hemeroteca",
    "bn": "hemeroteca",
    "hdb": "hemeroteca",
    "sian": "arquivonacional",
    "arquivonacional": "arquivonacional",
    "apeb": "apeb",
    "apesp": "apesp",
    "deap": "deap",
    "apers": "apers",
    "ahrs": "ahrs",
    "siaapm": "apm",
    "apm": "apm",
    "aperj": "aperj",
    "apeje": "apeje",
    "apesc": "apesc",
    "archive": "archive",
    "antenati": "antenati",
    "porgener": "porgener",
    "pares": "pares",
    "myheritage": "myheritage",
    "ancestry": "ancestry",
    "eap": "eap",
    "tjba": "tjba",
    "tjpr": "tjpr",
    "tjsp": "tjsp",
    "tjmg": "tjmg",
    "tjrs": "tjrs",
    "tjrj": "tjrj",
    "tjpe": "tjpe",
}
SOM = [
    (r"ph", "f"),
    (r"th", "t"),
    (r"ch", "x"),
    (r"qu(?=[eiy])", "k"),
    (r"c(?=[eiy])|ss|z", "s"),
    (r"g(?=[eiy])", "j"),
    (r"[cq]", "k"),
    (r"h", ""),
    (r"[ye]", "i"),
    (r"u", "o"),
    (r"w", "v"),
    (r"(ao|am|an)$", "an"),
    (r"(.)\1+", r"\1"),
]


def abrir(caminho: Path) -> tuple[str, str, str, list[str]]:
    """Identifica o formato do diário salvo por uma planilha.

    Args:
        caminho: Caminho para o diário em CSV.

    Returns:
        Tupla com texto, separador, codificação e nomes das colunas.

    Raises:
        SystemExit: Se o cabeçalho não contiver as colunas obrigatórias.
        OSError: Se não for possível ler o arquivo.
    """
    achado = detectar(caminho, ("onde", "procurei", "resultado"))
    if achado is None:
        sys.exit(
            f"Não entendi o cabeçalho de {caminho}. A primeira "
            f"linha precisa ser: {';'.join(COLUNAS)}"
        )
    return achado


def ler(caminho: Path) -> list[Linha]:
    if not caminho.exists():
        return []
    texto, sinal, _, _ = abrir(caminho)
    return [
        {c: (x.get(c) or "").strip() for c in COLUNAS}
        for x in csv.DictReader(
            io.StringIO(texto, newline=""), delimiter=sinal
        )
        if x.get("onde") not in (None, "")
    ]


def acrescentar(caminho: Path, linha: Linha) -> None:
    with trava(caminho):
        try:
            with open(caminho, "x", encoding="utf-8-sig", newline="") as f:
                f.write(em_texto(COLUNAS))
        except FileExistsError:
            pass
        texto, sinal, formato, colunas = abrir(caminho)
        comeco = "" if texto.endswith("\n") else "\n"
        with open(
            caminho, "a", encoding=formato, errors="replace", newline=""
        ) as f:
            f.write(
                comeco + em_texto([linha.get(c, "") for c in colunas], sinal)
            )


def pedacos(texto: str) -> list[str]:
    p = [m.group() for m in re.finditer(r"[a-z0-9]+\*?", limpo(texto))]
    return [x for x in p if x not in SOLTAS] or p


def som(palavra: str, familia: bool = True) -> str:
    """Agrupa grafias pelo som e, se solicitado, por família de prenomes."""
    if palavra.isdigit():
        return palavra.lstrip("0") or "0"
    if familia and palavra in GRUPO:
        return f"={GRUPO.get(palavra)}"
    for padrao, troca in SOM:
        palavra = re.sub(padrao, troca, palavra)
    return palavra


def bate(pedido: str, palavra: str) -> bool:
    if "*" not in pedido + palavra:
        return som(pedido) == som(palavra)
    # "Virg*": o som do g e do c no fim depende da letra que falta, então
    # ele sai da conta
    a, b = (
        som(x.rstrip("*cg") if "*" in x else x, familia=False)
        for x in (pedido, palavra)
    )
    return min(len(a), len(b)) > 2 and (
        a.startswith(b) if palavra.endswith("*") else b.startswith(a)
    )


def periodo(texto: str) -> tuple[int, int] | None:
    anos = [
        int(a)
        for a in re.findall(r"(?<!\d)(?:1[4-9]|20)\d\d(?!\d)", texto or "")
    ]
    return (min(anos), max(anos)) if anos else None


def cruza(a: str, b: str) -> bool:
    primeiro, segundo = periodo(a), periodo(b)
    return (
        primeiro is None
        or segundo is None
        or (primeiro[0] <= segundo[1] and segundo[0] <= primeiro[1])
    )


def sem_teste(x: Linha) -> bool:
    return (
        bool(ZERO.match(limpo(x["resultado"])))
        and limpo(x["como"]) in ("busca", "indice", "transcricao")
        and not x["teste"]
    )


def falhou(x: Linha) -> bool:
    return bool(
        FALHA.search(limpo(x["resultado"] + " " + x["falta"]))
        or CODIGO_DO_SITE.search(limpo(x["resultado"]))
    )


def site_de(onde: str) -> tuple[str, ...]:
    """Reconhece sites e arquivos por nome ou apelido, como FS."""
    texto = limpo(onde)
    achados = set()
    for token in re.findall(r"[a-z0-9]+", texto):
        if token in SITES_CONHECIDOS:
            achados.add(SITES_CONHECIDOS[token])
    if "arquivo nacional" in texto:
        achados.add("arquivonacional")
    if "internet archive" in texto:
        achados.add("archive")
    return tuple(sorted(achados))


def chave(
    x: Linha,
) -> tuple[tuple[str, ...], tuple[str, ...], tuple[int, int] | None, str]:
    """Agrupa buscas por livro, nome, período e método de consulta."""
    onde = [
        p for p in pedacos(x["onde"]) if p.isdigit() and len(p) > 4
    ] or pedacos(x["onde"])
    return (
        tuple(sorted(map(som, onde))),
        tuple(sorted(map(som, pedacos(x["procurei"])))),
        periodo(x["anos"]),
        str(limpo(x["como"])),
    )


def mesmo_alvo(a: Linha, b: Linha) -> bool:
    """Compara as chaves e distingue sites conhecidos sem nome em comum."""
    if chave(a) != chave(b):
        return False
    sa, sb = site_de(a["onde"]), site_de(b["onde"])
    return not sa or not sb or bool(set(sa) & set(sb))


def dia_ordenavel(texto: str | None) -> tuple[int, int, int]:
    """Converte YYYY-MM-DD ou DD/MM/YYYY (Excel) para tupla comparável."""
    s = (texto or "").strip()
    m_iso = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})$", s)
    if m_iso:
        return (int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)))
    m_br = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", s)
    if m_br:
        return (int(m_br.group(3)), int(m_br.group(2)), int(m_br.group(1)))
    return (0, 0, 0)


def ultimas(linhas: Iterable[Linha]) -> list[Linha]:
    """Seleciona a anotação mais recente de cada busca.

    Args:
        linhas: Registros do diário em ordem de inclusão. O campo dia
            aceita AAAA-MM-DD ou DD/MM/AAAA.

    Returns:
        Uma anotação por grupo, na ordem em que os grupos apareceram.
        Em caso de empate na data, prevalece a última linha lida.
    """
    grupos: list[tuple[tuple[tuple[int, int, int], int], Linha]] = []
    por_chave = {}
    for ordem, x in enumerate(linhas):
        tempo = (dia_ordenavel(x.get("dia")), ordem)
        # Um livro sem site explícito pode corresponder a mais de um grupo.
        # Preserve a ordem de chegada e compare o site da anotação mais
        # recente.
        candidatos = por_chave.setdefault(chave(x), [])
        achou = next(
            (i for i in candidatos if mesmo_alvo(grupos[i][1], x)), None
        )
        if achou is None:
            candidatos.append(len(grupos))
            grupos.append((tempo, x))
        elif tempo >= grupos[achou][0]:
            grupos[achou] = (tempo, x)
    return [x for _, x in grupos]


def mostrar(x: Linha) -> None:
    print(
        f"{x['dia']}  {x['onde']}"
        + "".join(f" | {x[c]}" for c in ("lugar", "anos") if x[c])
    )
    print(f"    procurou {x['procurei']}, por {x['como']}: {x['resultado']}")
    for rotulo, c in (
        ("leu", "li"),
        ("FALTA", "falta"),
        ("teste", "teste"),
        ("link", "link"),
        ("quem", "quem"),
    ):
        if x[c]:
            print(f"    {rotulo}: {x[c]}")
    if sem_teste(x):
        print(
            "    ZERO SEM TESTE: busque ali um nome que você sabe que existe"
        )


def cmd_ver(args: argparse.Namespace) -> None:
    if args.anos and not periodo(args.anos):
        sys.exit("Escreva os anos com quatro números, como 1880-1885.")
    pedido = pedacos(args.texto)
    achadas = []
    for x in ler(args.diario):
        dela = pedacos(
            " ".join(v for c, v in x.items() if c not in ("dia", "link"))
        )
        if all(any(bate(p, q) for q in dela) for p in pedido) and cruza(
            x["anos"], args.anos
        ):
            achadas.append(x)
    if not achadas:
        print(
            "Ninguém anotou busca assim. Tente também só o lugar, "
            "ou só o número do filme."
        )
    for x in achadas:
        mostrar(x)


def cmd_anotar(args: argparse.Namespace) -> None:
    linha = {
        c: " ".join((getattr(args, c, "") or "").split()) for c in COLUNAS
    }
    linha["dia"] = linha["dia"] or dt.date.today().isoformat()
    if (
        linha["como"] in ("imagem", "livro")
        and not linha["li"]
        and not falhou(linha)
    ):
        sys.exit(
            'Diga até onde leu, com --li (por exemplo: "imagens 1 '
            'a 30"). Aberto não é lido.'
        )
    if linha["anos"] and not periodo(linha["anos"]):
        sys.exit("Escreva os anos com quatro números, como 1880-1885.")
    antes = [
        x
        for x in ultimas(ler(args.diario))
        if mesmo_alvo(x, linha) and (x["falta"] or sem_teste(x) or falhou(x))
    ]
    acrescentar(args.diario, linha)
    print("Anotado.")
    if (
        antes
        and not linha["falta"]
        and not sem_teste(linha)
        and not falhou(linha)
    ):
        print(
            f"Fechou a anotação de {antes[0]['dia']} que estava pela metade."
        )
    if sem_teste(linha):
        print(
            "Zero sem teste. Busque, no mesmo livro ou filme, um "
            "nome que você sabe que existe e anote com --teste."
        )


def cmd_faltando(args: argparse.Namespace) -> None:
    abertas = ultimas(ler(args.diario))
    listas = [("O SITE FALHOU: REFAZER", [x for x in abertas if falhou(x)])]
    listas.append(
        (
            "FICOU PELA METADE",
            [x for x in abertas if x["falta"] and not falhou(x)],
        )
    )
    listas.append(
        (
            "ZERO SEM TESTE",
            [
                x
                for x in abertas
                if sem_teste(x) and not x["falta"] and not falhou(x)
            ],
        )
    )
    for titulo, lista in listas:
        if lista:
            print(f"{titulo}: {len(lista)}")
            for x in lista:
                mostrar(x)
    if not any(lista for _, lista in listas):
        print("Nada pela metade.")


def rendeu(x: Linha) -> bool:
    return not falhou(x) and not ZERO.match(limpo(x["resultado"]))


def cmd_placar(args: argparse.Namespace) -> None:
    buscas = ultimas(ler(args.diario))
    if not buscas:
        print("Nenhuma busca anotada ainda.")
        return
    print(
        f"O QUE RENDEU ATÉ AQUI: {len(buscas)} busca(s). Vale a "
        "última anotação de cada uma."
    )
    for titulo, grupo in (
        ("POR JEITO DE PROCURAR", lambda x: modo(x["como"])),
        ("POR SITE OU ARQUIVO", lambda x: " e ".join(site_de(x["onde"]))),
    ):
        conta = {}
        for x in buscas:
            conta.setdefault(grupo(x) or "outros", []).append(x)
        linhas = []
        for nome, lista in conta.items():
            valeram = [
                x for x in lista if not falhou(x)
            ]  # site fora do ar não é tentativa
            boas, secos, caiu = (
                sum(map(rendeu, valeram)),
                sum(map(sem_teste, valeram)),
                len(lista) - len(valeram),
            )
            texto = (
                f"achou em {boas} de {len(valeram)}"
                if valeram
                else "nenhuma terminou"
            )
            texto += (f"; zeros sem teste: {secos}" if secos else "") + (
                f"; o site falhou: {caiu}" if caiu else ""
            )
            linhas.append(
                (-boas / max(len(valeram), 1), -len(valeram), nome, texto)
            )
        print(titulo)
        for _, _, nome, texto in sorted(linhas):
            print(f"    {nome}: {texto}")
    print("Menos de dez buscas numa linha é pouco para concluir.")


def modo(texto: str) -> str:
    return next((c for c in COMO if limpo(c) == limpo(texto)), texto)


def main() -> None:
    p = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument(
        "--diario", type=Path, default=DIARIO, help=argparse.SUPPRESS
    )
    s = p.add_subparsers(dest="acao", required=True)
    v = s.add_parser("ver", help="alguém já procurou aqui?")
    v.add_argument("texto", help="lugar, filme, livro ou nome")
    v.add_argument("--anos", default="")
    v.set_defaults(faz=cmd_ver)
    a = s.add_parser("anotar", help="guarda uma busca")
    a.add_argument(
        "--onde", required=True, help="site e número do filme, livro ou jornal"
    )
    a.add_argument("--procurei", required=True, help="nomes e grafias")
    a.add_argument("--como", required=True, type=modo, choices=COMO)
    a.add_argument("--resultado", required=True)
    for c, h in (
        ("lugar", ""),
        ("anos", "1880-1885"),
        ("li", "o que foi lido"),
        ("falta", "o que ficou sem ler"),
        ("teste", "nome que existe no mesmo livro e a busca achou"),
        ("link", ""),
        ("quem", "que time"),
        ("dia", "só para busca antiga: 2026-12-24"),
    ):
        a.add_argument("--" + c, default="", help=h)
    a.set_defaults(faz=cmd_anotar)
    f = s.add_parser("faltando", help="o que ficou pela metade")
    f.set_defaults(faz=cmd_faltando)
    r = s.add_parser("placar", help="o que rendeu até aqui")
    r.set_defaults(faz=cmd_placar)
    pedido = []
    for x in sys.argv[1:]:  # "-Bento" é nome a excluir da busca, não opção
        if (
            pedido
            and re.fullmatch(r"--\w+", pedido[-1])
            and re.match(r"-[^-]", x)
        ):
            pedido[-1] += "=" + x
        else:
            pedido.append(x)
    args = p.parse_args(pedido)
    if not args.diario.parent.is_dir():
        sys.exit(
            f"Não achei {args.diario.parent}. Crie minha-familia/ "
            "primeiro (roteiro comecar)."
        )
    args.faz(args)


if __name__ == "__main__":
    from saida import acentos

    acentos()
    main()
