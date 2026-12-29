#!/usr/bin/env python3
"""Revisa contribuições e procura dados pessoais antes da publicação.

O comando ver lê minha-familia/PARA-O-REPOSITORIO.md. Para cada ficha,
indica campos incompletos, possíveis duplicatas e dados familiares.
Quando há conexão, consulta a versão mais recente do repositório.

O comando texto verifica arquivos avulsos. O comando mandada registra
na ficha o endereço de uma contribuição já enviada.

Uso:
    python3 ferramentas/novidades.py
    python3 ferramentas/novidades.py texto fontes/lista.md metodos/guia.md
    python3 ferramentas/novidades.py mandada "Livros da filarmônica" --link URL

Nenhum desses comandos publica arquivos ou cria um pedido de inclusão.
"""

from __future__ import annotations

import argparse
import functools
import io
import os
import re
import subprocess
import sys
import tarfile
from collections.abc import Iterable, Iterator
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grafias
import nomes
from confere import dados_pessoais

RAIZ = Path(__file__).resolve().parent.parent
FICHAS = RAIZ / "minha-familia" / "PARA-O-REPOSITORIO.md"
ONDE = ("fontes", "metodos", ".claude/skills")
PROJETO = "https://github.com/jotage0410/genealogia-brasil"
CAMPOS = {
    "método": [
        "Para que serve",
        "Como fazer",
        "Exemplo",
        "Testei",
        "Quando engana",
        "Dia",
    ],
    "": [
        "Endereço",
        "O que tem",
        "Para que serve",
        "Como usar",
        "Testei",
        "Dia",
    ],
}


Pares = dict[tuple[str, str], str]


def fichas(texto: str) -> list[tuple[str, dict[str, str], str]]:
    """[(título, {campo: valor}, texto da ficha)], sem os exemplos."""
    saida: list[tuple[str, dict[str, str], str]] = []
    for bloco in re.split(r"(?m)^## +", texto)[1:]:
        titulo, _, corpo = bloco.partition("\n")
        if titulo.lower().startswith("exemplo"):
            continue
        campos = {}
        for m in re.finditer(
            r"(?ms)^- ([^:\n]+):(.*?)(?=^- [^:\n]+:|\Z)", corpo
        ):
            campos[m.group(1).split(",")[0].strip().lower()] = m.group(
                2
            ).strip()
        saida.append((titulo.strip(), campos, bloco))
    return saida


def situacao(campos: dict[str, str]) -> str:
    s = campos.get("situação", "").lower()
    return (
        "mandada"
        if s.startswith("mandada")
        else "não vai"
        if s.startswith("não")
        else "nova"
    )


def faltam(campos: dict[str, str]) -> list[str]:
    tipo = (
        "método"
        if nomes.sem_acento(campos.get("tipo", ""))
        .lower()
        .startswith("metodo")
        else ""
    )
    return [
        c for c in CAMPOS[tipo] if not campos.get(c.split(",")[0].lower(), "")
    ]


def enderecos(texto: str) -> set[str]:
    """Endereços sem http, www, barra final e pontuação."""
    achados = re.findall(r"https?://[^\s)>\]\"'`|]+", texto)
    return {
        re.sub(r"^https?://(www\.)?", "", a).rstrip("/.,;") for a in achados
    }


def chave(texto: str) -> str:
    """Só as palavras, sem acento, em minúscula."""
    normalizado = nomes.sem_acento(texto).lower()
    return " ".join(m.group() for m in re.finditer(r"[a-z0-9]+", normalizado))


def ja_existe(
    titulo: str, bloco: str, repositorio: dict[str, str]
) -> Iterator[str]:
    """Localiza arquivos que já contêm o mesmo endereço ou título."""
    meus = {e for e in enderecos(bloco) if "/" in e}
    nome = chave(titulo)
    for arquivo, texto in repositorio.items():
        iguais = meus & enderecos(texto)
        if iguais:
            yield f"{arquivo} (endereço {min(iguais)})"
        elif len(nome.split()) >= 2 and f" {nome} " in f" {chave(texto)} ":
            yield f"{arquivo} (mesmo título)"


def pares_da_lista(lista: Iterable[dict[str, str]]) -> Pares:
    """{(nome, sobrenome): pessoa} para cada forma de cada nome da lista."""
    pares: Pares = {}
    for pessoa in lista:
        for forma in [pessoa["nome"], *nomes.partes(pessoa["outras_formas"])]:
            p = nomes.palavras(forma)
            if len(p) >= 2:
                for palavra in p[1:]:
                    pares.setdefault((p[0], palavra), pessoa["nome"])
                pares.setdefault((p[-2], p[-1]), pessoa["nome"])
    return pares


def _tokens_com_linha(texto: str) -> list[tuple[str, int]]:
    """Associa palavras normalizadas às linhas do texto.

    Reúne palavras hifenizadas sem perder abreviações como M.el.
    """
    limpo = (
        texto.replace("º", "o")
        .replace("ª", "a")
        .replace("°", "o")
        .replace("\u2019", "'")
        .replace("\u02bc", "'")
    )
    linhas = limpo.splitlines()
    # Junta palavra partida por hífen no fim da linha (ex.: "Jato-\nbá" ->
    # "Jatobá") mantendo a linha inicial
    # e devolvendo o resto da linha seguinte para ser lido no número dela.
    juntadas = []
    idx = 0
    while idx < len(linhas):
        atual = linhas[idx]
        num = idx + 1
        while idx + 1 < len(linhas) and re.search(r"\w-\s*$", atual):
            prox = linhas[idx + 1]
            m_prox = re.match(r"^\s*(\w+(?:-\w+)*-?)(.*)$", prox)
            if not m_prox:
                break
            pedaco, resto = m_prox.group(1), m_prox.group(2)
            if pedaco[0].isupper():
                break
            atual = re.sub(r"-\s*$", "", atual) + pedaco
            linhas[idx + 1] = resto
            if resto.strip():
                break
            idx += 1
        juntadas.append((num, atual))
        idx += 1

    saida = []
    for num, ln in juntadas:
        sem = "".join(
            c
            for c in nomes.unicodedata.normalize("NFD", ln)
            if not nomes.unicodedata.combining(c)
        )
        sem = re.sub(r"\b([dD])'(?=\w)", r"\1 ", sem)
        sem = re.sub(r"\b([Ss])ant[ao]?[ ']+[Aa]nn?a\b", r"\1antana", sem)
        sem = re.sub(r"(?<=\w)['-](?=\w)", "", sem)
        for m in nomes.PEDACO.finditer(sem):
            w = m.group().lower()
            if re.match(r"[a-z0-9]", w) and w not in nomes.PARTICULAS:
                saida.append((w, num))
    return saida


def _casa_palavra(
    palavra_texto: str,
    palavra_lista: str,
    prenome: bool = False,
    rx_cache: dict[str, re.Pattern[str]] | None = None,
) -> bool:
    if palavra_texto == palavra_lista:
        return True
    if prenome and (grupo := nomes.GRUPO.get(palavra_lista)) is not None:
        if palavra_texto in nomes.PRENOMES[grupo]:
            return True
        if nomes.GRUPO.get(palavra_texto, grupo) != grupo:
            return False
    if (
        len(palavra_lista) > 3
        and palavra_lista.isalpha()
        and palavra_texto.isalpha()
    ):
        if rx_cache is None:
            rx_cache = {}
        rx = rx_cache.get(palavra_lista)
        if rx is None:
            rx = re.compile(grafias.expressao(palavra_lista))
            rx_cache[palavra_lista] = rx
        if rx.fullmatch(palavra_texto):
            return True
    return False


def ocorrencias_da_familia(texto: str, pares: Pares) -> list[tuple[int, str]]:
    """Localiza pares de nomes consecutivos, inclusive entre linhas.

    Args:
        texto: Conteúdo a revisar antes da publicação.
        pares: Mapa de pares de palavras para pessoas, criado por
            pares_da_lista.

    Returns:
        Uma lista de pares de linha e pessoa, incluindo variantes de grafia
        e abreviações.
    """
    if not pares:
        return []
    tokens = _tokens_com_linha(texto)
    rx_cache = {}
    achados = []
    # Vários pares podem começar pelo mesmo nome. Compare cada forma uma vez.
    # A ordem dos pares continua decidindo o desempate entre grafias.
    primeiros = tuple(dict.fromkeys(a for a, _ in pares))

    repetidos = len(primeiros) < len(pares) or len(
        {w for w, _ in tokens}
    ) < len(tokens)

    @functools.lru_cache(maxsize=2048)
    def candidatos(palavra: str) -> frozenset[str]:
        return frozenset(
            a
            for a in primeiros
            if _casa_palavra(palavra, a, prenome=True, rx_cache=rx_cache)
        )

    for idx in range(len(tokens) - 1):
        w1, linha = tokens[idx]
        w2, _ = tokens[idx + 1]
        if (w1, w2) in pares:
            achados.append((linha, pares[(w1, w2)]))
            continue
        aceitos = candidatos(w1) if repetidos else None
        if aceitos is not None and not aceitos:
            continue
        for (a, b), pessoa in pares.items():
            if aceitos is None:
                if not _casa_palavra(w1, a, prenome=True, rx_cache=rx_cache):
                    continue
            elif a not in aceitos:
                continue
            if _casa_palavra(w2, b, rx_cache=rx_cache):
                achados.append((linha, pessoa))
                break
    return achados


def nomes_da_familia(texto: str, pares: Pares) -> list[str]:
    """Busca pessoas por nome e sobrenome ou por dois sobrenomes."""
    return [pessoa for _, pessoa in ocorrencias_da_familia(texto, pares)]


def alertas(texto: str, pares: Pares) -> list[str]:
    avisos = [
        f"parece {t}"
        for linha in texto.split("\n")
        for t in dados_pessoais(linha)
    ]
    avisos += [
        f"pode ser da sua família: {n}" for n in nomes_da_familia(texto, pares)
    ]
    return list(dict.fromkeys(avisos))


def repositorio(raiz: Path = RAIZ) -> dict[str, str]:
    return {
        p.relative_to(raiz).as_posix(): p.read_text("utf-8")
        for d in ONDE
        for p in sorted((raiz / d).rglob("*.md"))
    }


def projeto_de_hoje(
    raiz: Path = RAIZ, projeto: str = PROJETO
) -> tuple[dict[str, str], str]:
    """Consulta o repositório sem alterar a cópia local.

    Args:
        raiz: Diretório da cópia local.
        projeto: Identificador do repositório remoto.

    Returns:
        Um par com o mapa de arquivos para textos e a mensagem da consulta.
    """
    if not (raiz / ".git").exists():
        return (
            {},
            (
                "Esta cópia não tem git, então não sei se está em dia. "
                "Antes de mandar, baixe o projeto de novo e compare."
            ),
        )

    def git(*args: str) -> bytes:
        r = subprocess.run(
            ["git", "-C", str(raiz), *args],
            capture_output=True,
            check=False,
            timeout=40,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        )
        if r.returncode:
            raise OSError(r.stderr.decode("utf-8", "replace"))
        return r.stdout

    try:
        git("fetch", "--quiet", "--no-tags", projeto, "main")
        atras = int(git("rev-list", "--count", "HEAD..FETCH_HEAD"))
        with tarfile.open(
            fileobj=io.BytesIO(git("archive", "--format=tar", "FETCH_HEAD"))
        ) as t:
            hoje = {}
            pastas = tuple(f"{d}/" for d in ONDE)
            for m in t:
                if not (
                    m.isfile()
                    and m.name.endswith(".md")
                    and m.name.startswith(pastas)
                ):
                    continue
                arquivo = t.extractfile(m)
                if arquivo is None:
                    raise OSError(f"Não consegui ler {m.name}")
                with arquivo:
                    hoje[m.name] = arquivo.read().decode("utf-8")
    except (OSError, ValueError, subprocess.SubprocessError, tarfile.TarError):
        return (
            {},
            (
                "Não consegui ver o projeto de hoje. Comparei só com "
                "esta cópia, que pode estar velha."
            ),
        )
    if not atras:
        return hoje, ""
    return (
        hoje,
        (
            f"Esta cópia está {atras} "
            f"{'mudança' if atras == 1 else 'mudanças'} atrás do "
            "projeto. Comparei com o projeto de hoje. Atualize a cópia "
            "antes de mandar."
        ),
    )


def cmd_ver(args: argparse.Namespace, pares: Pares) -> int:
    if not args.fichas.exists():
        print(
            f"Ainda não há {args.fichas.name}. Copie de modelos/ "
            "para minha-familia/."
        )
        return 0
    todas = fichas(args.fichas.read_text("utf-8"))
    novas = [f for f in todas if situacao(f[1]) == "nova"]
    if not novas:
        print(f"Nada novo para mandar ({len(todas)} fichas no total)")
        return 0
    repo, parar = repositorio(args.raiz), 0
    hoje, recado = projeto_de_hoje(args.raiz, args.projeto)
    for arquivo, texto in hoje.items():
        repo[arquivo] = f"{repo.get(arquivo, '')}\n{texto}"
    if recado:
        print(recado)
    for titulo, campos, bloco in novas:
        print(f"\n{titulo}  [{campos.get('tipo') or 'sem tipo'}]")
        avisos = alertas(bloco, pares)
        parar += bool(avisos)
        for a in avisos:
            print(f"  OLHE ANTES: {a}")
        for a in ja_existe(titulo, bloco, repo):
            print(f"  já está em {a}: complete a linha, não repita")
        if faltam(campos):
            print(f"  falta: {', '.join(faltam(campos))}")
        if not avisos and not faltam(campos):
            print("  pronta")
    print(
        f"\n{len(novas)} para mandar"
        + (f", {parar} para olhar antes" if parar else "")
    )
    return 1 if parar else 0


def cmd_texto(args: argparse.Namespace, pares: Pares) -> int:
    ruim = 0
    for caminho in args.arquivos:
        conteudo = Path(caminho).read_text("utf-8")
        por_linha = {}
        for i, linha in enumerate(conteudo.split("\n"), 1):
            for t in dados_pessoais(linha):
                por_linha.setdefault(i, []).append(f"parece {t}")
        for i, nome in ocorrencias_da_familia(conteudo, pares):
            por_linha.setdefault(i, []).append(
                f"pode ser da sua família: {nome}"
            )
        for i in sorted(por_linha):
            for a in dict.fromkeys(por_linha[i]):
                print(f"{caminho}:{i}: {a}")
                ruim += 1
    print(
        f"\n{ruim} para olhar"
        if ruim
        else "Nenhum nome da sua lista nem dado pessoal"
    )
    return 1 if ruim else 0


def cmd_mandada(args: argparse.Namespace) -> int:
    texto = args.fichas.read_text("utf-8")
    alvo = [t for t, _, _ in fichas(texto) if chave(t) == chave(args.titulo)]
    if len(alvo) != 1:
        print(f"Achei {len(alvo)} fichas com esse título")
        return 1
    partes = re.split(r"(?m)^(?=## )", texto)
    for i, bloco in enumerate(partes):
        p = bloco
        if p.startswith("## ") and p[3:].partition("\n")[0].strip() == alvo[0]:
            linha = f"- Situação: mandada, {args.link}"
            if re.search(r"(?m)^- Situação:.*$", p):
                p = re.sub(
                    r"(?m)^- Situação:.*$",
                    lambda _, linha=linha: linha,
                    p,
                    count=1,
                )
            else:
                p = p.rstrip("\n") + f"\n{linha}\n\n"
            partes[i] = p
    args.fichas.write_text("".join(partes), "utf-8")
    print(f"Marcada como mandada: {alvo[0]}")
    return 0


def main() -> None:
    p = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--fichas", type=Path, default=FICHAS)
    p.add_argument("--lista", type=Path, default=nomes.LISTA)
    p.add_argument("--raiz", type=Path, default=RAIZ, help=argparse.SUPPRESS)
    p.add_argument("--projeto", default=PROJETO, help=argparse.SUPPRESS)
    s = p.add_subparsers(dest="cmd")
    s.add_parser("ver")
    t = s.add_parser("texto")
    t.add_argument("arquivos", nargs="+")
    m = s.add_parser("mandada")
    m.add_argument("titulo")
    m.add_argument("--link", required=True)
    args = p.parse_args()
    if args.cmd == "mandada":
        sys.exit(cmd_mandada(args))
    lista = nomes.ler(args.lista) if args.lista.exists() else []
    if not lista:
        print(
            "Aviso: sem minha-familia/nomes.csv, não consigo "
            "procurar os nomes da sua família. Monte a lista antes "
            "(roteiro nomes)."
        )
    pares = pares_da_lista(lista)
    sys.exit(
        cmd_texto(args, pares) if args.cmd == "texto" else cmd_ver(args, pares)
    )


if __name__ == "__main__":
    from saida import acentos

    acentos()
    main()
