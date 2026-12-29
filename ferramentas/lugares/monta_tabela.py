#!/usr/bin/env python3
"""Gera municipios.csv e distritos.csv a partir dos arquivos do IBGE.

Só é preciso refazer as tabelas quando o IBGE publicar dados novos.
Baixe os dois arquivos na mesma pasta:

    municipios_genealogia_e_alteracao_de_nome_e_grafia.pdf
        Origem e nomes dos municípios nos censos de 1872 a 2010.
        https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/evolucao_da_divisao_territorial_do_brasil/evolucao_da_divisao_territorial_do_brasil_1872_2010/
    Localidades_Brasil_shp.zip
        Localização das sedes e vilas em 2022.
        https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/localidades/Localidades_do_Brasil/2022/

Com pdftotext disponível, execute:

    python3 ferramentas/lugares/monta_tabela.py PASTA

A coluna "historia" de municipios.csv usa " | " para separar os
acontecimentos em ordem cronológica. Exemplos de leitura:

    de Prata              desmembrado de Prata
    para Mantena          anexado a Mantena, deixou de ser município
    1911 Villa Platina    nome no censo ou na divisão de 1911
    1940-2010             período em que usou o nome atual
    1933 sede em Silves   município com sede em outro lugar
    (?)                   fontes divergentes ou incompletas segundo o IBGE
"""

from __future__ import annotations

import csv
import re
import struct
import subprocess
import sys
import zipfile
from collections.abc import Iterator, Sequence
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PDF = "municipios_genealogia_e_alteracao_de_nome_e_grafia.pdf"
ZIP = "Localidades_Brasil_shp.zip"
CABECALHO = "Código e ano"
SOBRA = (
    "Fontes:",
    "(1) Diverg",
    "Municípios, genealogia",
    "Evolução da divisão",
)
UFS = {
    "11": "RO",
    "12": "AC",
    "13": "AM",
    "14": "RR",
    "15": "PA",
    "16": "AP",
    "17": "TO",
    "21": "MA",
    "22": "PI",
    "23": "CE",
    "24": "RN",
    "25": "PB",
    "26": "PE",
    "27": "AL",
    "28": "SE",
    "29": "BA",
    "31": "MG",
    "32": "ES",
    "33": "RJ",
    "35": "SP",
    "41": "PR",
    "42": "SC",
    "43": "RS",
    "50": "MS",
    "51": "MT",
    "52": "GO",
    "53": "DF",
}
# Criados depois de 2010, fora do PDF. De onde saíram: histórico do IBGE
# Cidades e, para Pescaria Brava, a Wikipédia (29/12/2026).
NOVOS = {
    "1504752": "de Santarém",
    "4212650": "de Laguna",
    "4220000": "de Içara",
    "4314548": "de Bento Gonçalves",
    "5006275": "de Água Clara, Costa Rica e Chapadão do Sul",
    "5101837": "de Sorriso e Nova Ubiratã",
}


def colunas(pagina: str) -> list[list[str]]:
    """Separa as colunas de uma página na ordem de leitura."""
    linhas = pagina.splitlines()
    topo = next(
        (n for n, linha in enumerate(linhas) if CABECALHO in linha), None
    )
    if topo is None:
        return []
    inicio = [m.start() for m in re.finditer(CABECALHO, linhas[topo])]
    cols: list[list[str]] = [[] for _ in inicio]
    for linha in linhas[topo + 1 :]:
        if linha.lstrip().startswith(SOBRA):
            continue
        partes = [[] for _ in inicio]
        for m in re.finditer(r"\S+(?: \S+)*", linha):
            partes[
                max(
                    [k for k, x in enumerate(inicio) if m.start() >= x - 4]
                    or [0]
                )
            ].append(m.group())
        for c, p in enumerate(partes):
            if p:
                cols[c].append(" ".join(p))
    return cols


def genealogia(texto: str) -> dict[str, tuple[str, list[list[str | int]]]]:
    """Agrupa os fatos da divisão territorial por município.

    Args:
        texto: Texto do PDF com as colunas e quebras de página preservadas.

    Returns:
        Dicionário que associa cada código ao nome do município e à lista
        de fatos. Cada fato contém o período e o nome ou um ato territorial.

    Raises:
        ValueError: Se um fato aparecer antes do primeiro código municipal.
    """
    todos: dict[str, tuple[str, list[list[str | int]]]] = {}
    topo, atual, sobra = None, None, None
    for pagina in texto.split("\f"):
        for coluna in colunas(pagina):
            for linha in coluna:
                s = linha
                # O título pode vir junto do primeiro nome ou fato.
                if s.startswith("censitário"):
                    s = (
                        s[len("censitário") :]
                        .replace(
                            (
                                "Município, genealogia e "
                                "alteração de nome e grafia"
                            ),
                            "",
                        )
                        .strip()
                    )
                    if not re.match(r"\d{4}\b|desmem|anex", s):
                        topo = s or None
                        continue
                s = re.sub(
                    (
                        r"\((?:continua|continuação|conclusão)\)|"
                        r"^Município, genealogia e alteração de "
                        r"nome e grafia$"
                    ),
                    "",
                    s,
                ).strip()
                if not s or re.fullmatch(r"\d{1,3}", s):
                    continue
                codigo = re.match(r"(\d{7})\b\s*(.*)", s)
                if codigo:
                    nome = codigo[2] or topo
                    if (
                        (nome is None or nome == "") and sobra is not None
                        # na primeira linha da coluna, o nome vem acima do
                        # código
                    ):
                        fato, nome = sobra
                        fato[-1] = str(fato[-1])[: -len(nome)].strip()
                    if not isinstance(nome, str):
                        raise ValueError(
                            f"Nome ausente para o município {codigo[1]}"
                        )
                    atual: list[list[str | int]] = []
                    todos[str(codigo[1])] = (nome, atual)
                    topo = sobra = None
                    continue
                if atual is None:
                    raise ValueError(
                        f"Fato antes do primeiro código de município: {s}"
                    )
                periodo = re.match(
                    r"(\d{4})(?:\s*(?:a|e)\s*(\d{4}))?\s+(.+)", s
                )
                if periodo:
                    atual.append(
                        [
                            int(periodo[1]),
                            int(periodo[2] or periodo[1]),
                            periodo[3],
                        ]
                    )
                elif re.match(r"(?:desmem|anex)", s):
                    atual.append(["ato", s])
                elif atual:
                    atual[-1][-1] = f"{atual[-1][-1]} {s}"
                    sobra = (atual[-1], s)
                else:
                    atual.append(["ato", s])
    return todos


def resumo(nome: str, fatos: Sequence[Sequence[str | int]]) -> str:
    """A história de um município em uma linha só."""
    r = []
    for f in fatos:
        if f[0] == "ato":
            duvida = " (?)" if "(1)" in str(f[1]) else ""
            ato = re.sub(r"\s*\(1\)\s*", " ", str(f[1])).strip()
            volta = re.match(
                r"anexado (?:a|ao|à) (.+?),? e desmembrado de (.+)", ato
            )
            if volta:
                r += [f"para {volta[1]}{duvida}", f"de {volta[2]}{duvida}"]
            elif re.match(r"anexado e desmembrado de ", ato):
                x = re.sub(r"^anexado e desmembrado de ", "", ato)
                r += [f"para {x}{duvida}", f"de {x}{duvida}"]
            elif re.match(r"anexado (?:a|ao|à) ", ato):
                r.append(
                    re.sub(r"^anexado (?:a|ao|à) ", "para ", ato) + duvida
                )
            else:
                r.append(
                    re.sub(r"^desmembrado (?:de|do|da|e) ", "de ", ato)
                    + duvida
                )
        else:
            anos, como, _, volta = (
                str(f[0]) if f[0] == f[1] else f"{f[0]}-{f[1]}",
                *re.sub(
                    r"(desmembrado de) \d{4} ", r"\1 ", str(f[2])
                ).partition(" e desmembrado de "),
            )
            r.append(anos if como == nome else f"{anos} {como}")
            r += [f"de {volta}"] if volta else []
    return re.sub(r"^sede em ", "de ", " | ".join(r))


def localidades(caminho: Path | str) -> Iterator[dict[str, str]]:
    """Lê os registros da primeira tabela DBF do arquivo do IBGE.

    Args:
        caminho: Caminho para o ZIP de localidades.

    Yields:
        Um dicionário por registro, com os campos decodificados como texto.

    Raises:
        zipfile.BadZipFile: Se o arquivo ZIP for inválido.
    """
    with zipfile.ZipFile(caminho) as z:
        b = z.read(next(n for n in z.namelist() if n.lower().endswith(".dbf")))
    total, cabecalho, tamanho = struct.unpack("<IHH", b[4:12])
    campos, p, onde = {}, 32, 1
    while b[p] != 13:
        campos[b[p : p + 11].split(b"\0")[0].decode()] = (
            onde,
            onde + b[p + 16],
        )
        onde += b[p + 16]
        p += 32
    for i in range(total):
        q = cabecalho + i * tamanho
        yield {
            k: b[q + x : q + y].decode("utf-8", "replace").strip()
            for k, (x, y) in campos.items()
        }


def main(argv: Sequence[str] | None = None) -> None:
    a = argv if argv is not None else sys.argv[1:]
    if len(a) != 1:
        sys.exit(__doc__)
    pasta = Path(a[0])
    texto = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", str(pasta / PDF), "-"],
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8")
    antigos = genealogia(texto)
    sedes, vilas = {}, []
    for r in localidades(pasta / ZIP):
        ponto = (
            r["CD_MUN"],
            r["NM_LOCALID"],
            r["LAT_LOCALI"],
            r["LONG_LOCAL"],
        )
        if r["SCT_LOCALI"] == "Sede Municipal" or r["CT_LOCALID"] == "Cidade":
            sedes[r["CD_MUN"]] = (r["NM_MUN"], *ponto[2:])
        elif r["CT_LOCALID"] == "Vila":
            vilas.append(ponto)
    with open(AQUI / "municipios.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["codigo", "uf", "nome", "lat", "lon", "historia"])
        for codigo in sorted(set(antigos) | set(sedes)):
            velho, fatos = antigos.get(codigo, (None, []))
            nome, lat, lon = sedes.get(codigo, (velho, "", ""))
            w.writerow(
                [
                    codigo,
                    UFS[codigo[:2]],
                    nome,
                    *(f"{float(x):.3f}" if x else "" for x in (lat, lon)),
                    resumo(nome, fatos) or NOVOS.get(codigo, ""),
                ]
            )
    with open(AQUI / "distritos.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["codigo", "nome", "lat", "lon"])
        for codigo, nome, lat, lon in sorted(set(vilas)):
            w.writerow(
                [codigo, nome, f"{float(lat):.3f}", f"{float(lon):.3f}"]
            )
    print(
        f"{len(set(antigos) | set(sedes))} municípios, {len(set(vilas))} vilas"
    )


if __name__ == "__main__":
    main()
