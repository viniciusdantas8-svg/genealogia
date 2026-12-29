#!/usr/bin/env python3
"""Reúne e pesquisa os processos do índice de inventários do APEB.

O índice SICRO do Arquivo Público do Estado da Bahia está disponível no
Internet Archive. Extraia o texto do PDF com pdf_texto.py.

O problema: ao tirar o texto do PDF, cada processo se espalha por várias
linhas (nome comprido e lugar quebram) e os acentos saem trocados. Uma busca
simples por linha perde boa parte dos resultados.

O que o script faz:
  1. conserta os acentos trocados (texto Latin-1 lido como Mac Roman);
  2. tira cabeçalhos e rodapés de página;
  3. junta as linhas até o próximo número de processo;
  4. se solicitado, filtra com expressões regulares sem acentos em caixa alta.

Para outro arquivo público, adapte os padrões INICIO, RODAPE, TITULO e
CABECALHO ao índice dele.
O arquivo é dado de terceiros: rode com "python3 -I".

Uso:
  python3 -I indice_apeb.py ENTRADA.txt SAIDA.tsv
  python3 -I indice_apeb.py ENTRADA.txt --busca 'SOBRENOME' 'LUGAR'
  python3 -I indice_apeb.py ENTRADA.txt --busca 'NOME' --sem 'OUTRO LUGAR'

Todos os termos de --busca precisam aparecer no mesmo processo. Cada termo é
uma expressão regular: 'S[OU]U[SZ]A' cobre quatro grafias de uma vez.

Colunas do índice original: número, núcleo, série, estante, caixa, maço, data
inicial, data final, interessado, parte, lugar, folhas, número do documento,
observação. Elas NÃO são separadas aqui: o texto do PDF não marca onde acaba o
interessado e começa a parte. Confira sempre no PDF.
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata

# Um processo começa com o número seguido do nome do tribunal.
INICIO = re.compile(
    r"(?=\b\d{1,6} \|? ?(?:U?TRIBUNAL (?:DA |DE |SUP)|CORTE DE "
    r"APELA|NUCL\S+O TRIB))"
)
RODAPE = re.compile(
    r"Arquivo P\S+blico do Estado(?:\s+da Bahia\s+P\S+gina \d+ de \d+)?"
)
TITULO = re.compile(r"BASE DE DADOS - SICRO - INVENT\S+RIO")
CABECALHO = re.compile(
    r"(?m)^(?:ID NUCLEO SERIE ESTANTE.*|INICIAL|FINAL|DATA|"
    r"INTERESSADO PARTE LOCAL FOLHA.*)$\n?"
)


def consertar_acentos(texto: str) -> str:
    """Desfaz a leitura de texto Latin-1 como Mac Roman.

    Não recupera letras ausentes no PDF. Por exemplo, se o índice perdeu
    o "Ã" de "JOÃO", o resultado continua sendo "JOO".
    """
    troca = {}
    for letra in {c for c in texto if ord(c) > 126}:
        bruto = letra.encode("mac_roman", "ignore")
        if bruto:
            troca[ord(letra)] = bruto.decode("latin-1")
    return texto.translate(troca)


def sem_acento(texto: str) -> str:
    """Remove marcas de acento, reduz espaços e converte para maiúsculas."""
    decomposto = unicodedata.normalize("NFD", texto)
    limpo = "".join(c for c in decomposto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", limpo).strip().upper()


def montar(texto: str) -> list[tuple[str, str]]:
    """Reúne as linhas de cada processo na ordem do índice.

    Args:
        texto: Conteúdo extraído do PDF, com quebras de página ou linhas
            como "=== p12".

    Returns:
        Lista de pares com o número da página inicial em texto e o processo
        em uma linha. Uma continuação no alto da página seguinte ainda
        pertence ao processo anterior.
    """
    if re.search(r"(?m)^=== p\d+$", texto):  # páginas marcadas com "=== pN"
        partes = re.split(r"(?m)^=== p(\d+)\n", texto)
        paginas = list(zip(partes[1::2], partes[2::2]))
    else:  # páginas separadas por \f, como sai de pdf_texto.py
        paginas = [(str(n), t) for n, t in enumerate(texto.split("\f"), 1)]
    processos = []
    for pagina, texto_pagina in paginas:
        # Os padrões abaixo são aplicados antes do conserto dos acentos.
        corpo = CABECALHO.sub("", TITULO.sub("", RODAPE.sub("", texto_pagina)))
        corpo = re.sub(r"\s*\n\s*", " | ", corpo)
        pedacos = INICIO.split(corpo)
        # Sobra no topo da página: é o fim do processo da página anterior.
        if pedacos[0].strip(" |") and processos:
            processos[-1][1] += " " + pedacos[0]
        processos.extend([pagina, p] for p in pedacos[1:])
    return [
        (pagina, re.sub(r"[\s|]+", " ", consertar_acentos(p)).strip())
        for pagina, p in processos
    ]


def main() -> None:
    """Exporta o índice em TSV ou mostra os processos da busca."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("entrada", help="texto extraído do PDF do índice")
    ap.add_argument("saida", nargs="?", help="arquivo TSV (página, processo)")
    ap.add_argument("--busca", nargs="+", default=[], metavar="REGEX")
    ap.add_argument("--sem", nargs="+", default=[], metavar="REGEX")
    args = ap.parse_args()

    with open(args.entrada, encoding="utf-8", errors="replace") as f:
        processos = montar(f.read())

    # Em algumas páginas o PDF entrega o texto coluna por coluna. Ali os nomes
    # de várias pessoas caem num processo só: linha muito longa é sinal disso.
    longas = sum(len(p) > 330 for _, p in processos)
    print(
        (
            f"{len(processos)} processos; {longas} linhas longas, a "
            "conferir no PDF"
        ),
        file=sys.stderr,
    )

    if args.saida:
        with open(args.saida, "w", encoding="utf-8") as f:
            f.writelines(f"{pagina}\t{p}\n" for pagina, p in processos)

    if args.busca:
        for pagina, p in processos:
            alvo = sem_acento(p)
            if all(re.search(t, alvo) for t in args.busca) and not any(
                re.search(t, alvo) for t in args.sem
            ):
                print(f"p{pagina}\t{p}")


if __name__ == "__main__":
    from saida import acentos

    acentos()
    main()
