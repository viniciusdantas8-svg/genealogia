#!/usr/bin/env python3
"""Procura vários sobrenomes de uma vez em livros e índices já em texto.

Ignora acento e maiúscula, junta letra separada ("M A R I A"), junta palavra
partida no fim da linha e mostra a página do PDF e o trecho.

Uso:
  python3 buscar_texto.py livro.txt Jatobá "Bento Curió"
  python3 buscar_texto.py livros/*.txt --lista sobrenomes.txt --grafias
  python3 buscar_texto.py livro.txt --regex 'curi[oó].{0,40}jatob'

O texto vem de pdf_texto.py, que separa as páginas. Achou? Abra a imagem da
página antes de usar: a leitura automática troca letra e data.
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from collections.abc import Iterable, Mapping
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grafias import expressao


def limpar(texto: str) -> str:
    """Reúne letras e palavras partidas e normaliza o texto para a busca."""
    texto = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", texto)  # palavra partida
    # letras separadas por um espaço só; dois espaços continuam separando
    # palavras
    texto = re.sub(
        r"(?<!\w)(?:\w ){3,}\w(?!\w)",
        lambda m: m.group().replace(" ", ""),
        texto,
    )
    if not texto.isascii():
        texto = "".join(
            c
            for c in unicodedata.normalize("NFD", texto)
            if not unicodedata.combining(c)
        )
    return re.sub(r"\s+", " ", texto).lower()


def paginas(texto: str) -> list[tuple[int, str]]:
    """Separa o texto sem perder a numeração das páginas.

    Args:
        texto: Texto extraído do documento.

    Returns:
        Pares de número e conteúdo. Marcadores como "=== p12" indicam o
        número original. Com quebras de página, a contagem começa em 1.
    """
    if re.search(r"(?m)^=== p\d+\r?$", texto):
        partes = re.split(r"(?m)^=== p(\d+)\r?\n", texto)
        return [(int(n), t) for n, t in zip(partes[1::2], partes[2::2])]
    return list(enumerate(texto.split("\f"), 1))


def limpar_regex(padrao: str) -> str:
    """Normaliza acentos e caixa sem alterar escapes da expressão regular."""
    saida: list[str] = []
    i = 0
    while i < len(padrao):
        if padrao[i] == "\\" and i + 1 < len(padrao):
            saida.append(padrao[i : i + 2])
            i += 2
            continue
        decomp = unicodedata.normalize("NFD", padrao[i])
        sem = "".join(c for c in decomp if not unicodedata.combining(c))
        saida.append(sem.lower())
        i += 1
    return "".join(saida)


def procurar(
    texto: str,
    padroes: Mapping[str, re.Pattern[str]],
    antes: int = 80,
    depois: int = 130,
) -> dict[str, list[tuple[int, str]]]:
    """Localiza os termos no texto normalizado de cada página.

    Args:
        texto: Conteúdo do documento com os delimitadores de página.
        padroes: Mapeamento de cada termo para sua expressão compilada.
        antes: Máximo de caracteres de contexto antes de cada ocorrência.
        depois: Máximo de caracteres de contexto depois de cada ocorrência.

    Returns:
        Dicionário que associa cada termo a uma lista de pares com a página
        e o trecho normalizado. Termos ausentes recebem listas vazias.
    """
    return _procurar_paginas(paginas(texto), padroes, antes, depois)


def _procurar_paginas(
    partes: Iterable[tuple[int, str]],
    padroes: Mapping[str, re.Pattern[str]],
    antes: int = 80,
    depois: int = 130,
) -> dict[str, list[tuple[int, str]]]:
    achados: dict[str, list[tuple[int, str]]] = {
        termo: [] for termo in padroes
    }
    for numero, texto in partes:
        corpo = limpar(texto)
        for termo, padrao in padroes.items():
            for m in padrao.finditer(corpo):
                achados[termo].append(
                    (
                        numero,
                        corpo[max(0, m.start() - antes) : m.end() + depois],
                    )
                )
    return achados


def main() -> None:
    """Mostra os trechos encontrados nos arquivos informados."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument(
        "arquivos_e_nomes", nargs="+", help="arquivos .txt e nomes a procurar"
    )
    ap.add_argument("--lista", help="arquivo com um nome por linha")
    ap.add_argument(
        "--grafias",
        action="store_true",
        help="aceita as grafias antigas de cada nome",
    )
    ap.add_argument(
        "--regex",
        action="append",
        default=[],
        help="expressão regular, sem acento",
    )
    ap.add_argument(
        "--max",
        type=int,
        default=8,
        help="trechos por nome e arquivo (padrão: 8)",
    )
    args = ap.parse_args()

    extensoes = (".txt", ".md", ".tsv", ".csv")
    arquivos, nomes = [], []
    for a in args.arquivos_e_nomes:
        if a.lower().endswith(extensoes):
            if not Path(a).is_file():
                ap.error(f"não achei o arquivo: {a}")
            arquivos.append(a)
        else:
            nomes.append(a)
    if args.lista:
        arquivos = [a for a in arquivos if a != args.lista]
        with Path(args.lista).open(encoding="utf-8") as lista_nomes:
            nomes.extend(
                x.strip()
                for x in lista_nomes
                if x.strip() and not x.startswith("#")
            )
    if not arquivos or not (nomes or args.regex):
        ap.error(
            "diga ao menos um arquivo de texto (.txt, .md, .tsv ou "
            ".csv) e um nome"
        )

    padroes = {}
    for nome in nomes:
        palavras = [
            expressao(p) if args.grafias else re.escape(limpar(p))
            for p in nome.split()
        ]
        padroes[nome] = re.compile(
            r"(?<!\w)" + r"\s+(?:d[aeo]s?\s+)?".join(palavras) + r"(?!\w)"
        )
    for r in args.regex:
        padroes[r] = re.compile(limpar_regex(r), re.IGNORECASE)

    for arquivo in arquivos:
        texto = Path(arquivo).read_text(encoding="utf-8", errors="replace")
        partes = paginas(texto)
        letras = len(re.sub(r"\s", "", texto))
        print(f"\n=== {arquivo}: {len(partes)} páginas, {letras} letras")
        if letras < 50 * len(partes):
            print(
                "  AVISO: quase sem texto. É foto? Rode pdf_texto."
                "py com --ocr. Zero aqui não diz nada."
            )
        for termo, lista in _procurar_paginas(partes, padroes).items():
            print(f"  {termo}: {len(lista)}")
            for numero, trecho in lista[: args.max]:
                print(f"    p. {numero}: ...{trecho}...")
            if len(lista) > args.max:
                print(f"    e mais {len(lista) - args.max} (use --max)")


if __name__ == "__main__":
    from saida import acentos

    acentos()
    main()
