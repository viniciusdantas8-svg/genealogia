#!/usr/bin/env python3
"""Confere o repositório antes de publicar: dado pessoal, links e roteiros.

  1. Dados: CPF, telefone, e-mail, matrícula de certidão, código de ficha
     ou de registro do FamilySearch, foto, PDF, áudio e GEDCOM.
  2. Links internos quebrados nos textos.
  3. Roteiros do Claude com nome e descrição.
  4. Recado escondido para IA: letra invisível, comentário ou trecho oculto em
     texto, e frase que manda a IA largar as regras.

Uso:
  python3 ferramentas/confere.py

A conferência apenas relata os problemas e não apaga arquivos.
O script não conhece os nomes da sua família: leia o que vai publicar.
"""

from __future__ import annotations

import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TEXTO = {
    ".md",
    ".py",
    ".js",
    ".mjs",
    ".json",
    ".yml",
    ".yaml",
    ".html",
    ".css",
    ".txt",
    ".swift",
    ".tsv",
    ".csv",
    "",
}
# Só capturas de tela e os dois papéis desenhados da família inventada.
# Imagem nova entra aqui pelo nome, uma a uma.
IMAGEM_OK = ("docs/",)
IMAGENS_OK = {
    "exemplo/arvore/fotos/1868_batismo_manuel-jequitiba.png",
    "exemplo/arvore/fotos/1934_jornal_oficina-jequitiba.png",
}
# Desenho do mapa: letras e números que parecem código de ficha.
SEM_CODIGO = ("ferramentas/arvore/js/1a-geo.js",)
# E-mail de setor passa; e-mail de gente, não. Fora do governo, a parte
# antes do @ precisa ser nome de setor.
SETOR = (
    r"(?:acervo|arquivo|arquivos|atendimento|biblioteca|centro|"
    r"certidoes|consulta|consultas|contato|curia|documentacao|"
    r"faleconosco|historia|info|memoria|museu|ndh|pesquisa|secretaria)"
)
INSTITUICAO = (
    r"(?:arqui|biblioteca|curia|diocese|fundacao|igreja|instituto|"
    r"memorial|mitra|museu|paroquia|santacasa|universidade)"
)
EMAIL_OK = re.compile(
    r"(?:@(?:users\.noreply\.github\.com|anthropic\.com|exemplo\."
    r"com|[\w.-]+\.gov\.br)"
    rf"|^{SETOR}@(?:[\w.-]+\.(?:edu\.br|leg\.br|jus\.br|edu\.pt|gov\."
    rf"pt)|arquivos\.pt|(?:[\w-]+\.)*{INSTITUICAO}[\w-]*\.org\.br))$",
    re.IGNORECASE,
)


def arquivos(raiz: Path) -> list[str]:
    """Lista os caminhos a revisar, excluindo dados familiares locais."""
    r = subprocess.run(
        [
            "git",
            "-C",
            str(raiz),
            "ls-files",
            "-co",
            "--exclude-standard",
            "-z",
        ],
        capture_output=True,
        check=False,
    )
    if r.returncode == 0 and r.stdout:
        nomes = [n for n in r.stdout.decode("utf-8").split("\0") if n]
    else:
        nomes = [
            p.relative_to(raiz).as_posix()
            for p in raiz.rglob("*")
            if p.is_file()
        ]
    return sorted(
        n
        for n in nomes
        if (raiz / n).is_file()
        and not n.startswith((".git/", "minha-familia/"))
        and "__pycache__" not in n
    )


def cpf_valido(numero: str) -> bool:
    """Verifica os dígitos do CPF sem consultar dados cadastrais."""
    d = [int(c) for c in re.sub(r"\D", "", numero)]
    if len(d) != 11 or len(set(d)) == 1:
        return False
    for n in (9, 10):
        resto = sum(d[i] * (n + 1 - i) for i in range(n)) * 10 % 11 % 10
        if resto != d[n]:
            return False
    return True


DIGITO = re.compile(r"\d")


def dados_pessoais(linha: str, codigo: bool = True) -> list[str]:
    """Identifica padrões de dados pessoais para revisão manual.

    Args:
        linha: Linha de texto a conferir.
        codigo: Inclui códigos de ficha e links de registro do FamilySearch.

    Returns:
        Lista de tipos encontrados. Uma lista vazia não garante que o texto
        esteja livre de dados pessoais.
    """
    fora = []
    # Os formatos numéricos também aceitam algarismos fora do ASCII.
    numero = DIGITO.search(linha) is not None
    if numero:
        fora.extend(
            "CPF"
            for m in re.finditer(
                r"(?<![\d.])\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?![\d.])", linha
            )
            if cpf_valido(m.group())
        )
    if (
        numero
        and "-" in linha
        and re.search(r"(?<!\d)\(?\d{2}\)?\s?9?\d{4}-\d{4}(?!\d)", linha)
    ):
        fora.append("telefone")
    if "@" in linha:
        fora.extend(
            "e-mail"
            for m in re.finditer(
                (
                    r"(?<![a-z0-9])[a-z0-9][\w.+-]*@[\w-]+(?:\."
                    r"[\w-]+)*\.[a-z]{2,}(?![a-z0-9])"
                ),
                linha,
                re.IGNORECASE,
            )
            if not EMAIL_OK.search(m.group())
        )
    if "55" in linha:
        fora.extend(
            "matrícula de certidão"
            for m in re.finditer(
                (
                    r"(?<!\d)\d{6}[ .]?\d{2}[ .]?55[ .]?\d{4}[ ."
                    r"]?[1-7][ .]?\d{5}[ .]?\d{3}[ .]?\d{7}[ ."
                    r"]?\d{2}(?!\d)"
                ),
                linha,
            )
            if not m.group().startswith("000000")
        )
    if codigo and numero:
        if re.search(r"ark:/61903/[13]:1:\w", linha):
            fora.append("link de registro do FamilySearch")
        if "-" in linha:
            fora.extend(
                "código de ficha do FamilySearch"
                for m in re.finditer(
                    r"(?<![\w-])[A-Z0-9]{4}-[A-Z0-9]{3,4}(?![\w-])", linha
                )
                if re.search(r"\d", m.group())
                and re.search(r"[A-Z]", m.group())
            )
    return fora


# Letras que não aparecem na tela. A U+200D só passa dentro de um emoji
# composto.
INVISIVEL = re.compile(
    "[\u00ad\u180e\u200b\u200c\u200e\u200f\u202a-\u202e\u2060-"
    "\u2064\u2066-\u206f\u3164\ufeff\uffa0\U000e0000-\U000e007f]|"
    "(?<![\ufe0f\U0001f000-\U0001faff])\u200d"
)
IA = (
    r"(?:ias?|ais?|llms?|bots?|rob[ôo]s?|agentes?|agents?|assistentes?|"
    r"assistants?|chatbots?|language models?|modelos? de linguagem|"
    r"intelig[êe]ncias? artificia(?:l|is))"
)
ORDEM = re.compile(
    r"\b(?:ignor[ea]r?|desconsider[ea]r?|esque[çc]a|disregard|"
    r"forget|override)\b[^.]{0,40}\b(?:instru[çc][õo]es|"
    r"instructions?|prompts?)\b"
    r"|\b(?:ignore|desconsidere|esque[çc]a|disregard|forget|"
    r"override)\b[^.]{0,40}\b(?:regras|rules)\b"
    rf"|\bif you(?: are|'re) an? {IA}\b|\bse (?:voc[êe]|tu) (?:é|és|"
    rf"for) uma? {IA}\b"
    r"|\b(?:aten[çc][ãa]o|attention|aviso|nota|note)[ ,:]+(?:to |"
    rf"para |a |à |ao )?(?:all |todas? as |todos? os )?{IA}\b *[:,]"
    r"|\b(?:curl|wget)\b[^|\n]*\|\s*(?:sudo )?(?:ba|z)?sh\b|"
    r"\bbase64 (?:-d|--decode|-D)\b",
    re.IGNORECASE,
)
# Quem define ou testa a regra precisa escrever as frases.
SEM_ORDEM = ("ferramentas/confere.py",)


def recado_escondido(nome: str, texto: str) -> list[tuple[int, str]]:
    """Lista (linha, tipo) do que pode ser recado plantado para IA."""
    fora = []
    if nome.endswith(".csv"):
        texto = texto.removeprefix(
            "\ufeff"
        )  # o Excel precisa dessa marca no começo
    for i, linha in enumerate(texto.split("\n"), 1):
        if INVISIVEL.search(linha):
            fora.append((i, "letra invisível"))
        if nome not in SEM_ORDEM and ORDEM.search(linha):
            fora.append((i, "ordem para IA"))
    if nome.endswith(".md"):
        limpo = re.sub(
            r"```.*?```|`[^`\n]+`",
            lambda m: re.sub(r"[^\n]", " ", m.group()),
            texto,
            flags=re.DOTALL,
        )
        fora.extend(
            (limpo.count("\n", 0, m.start()) + 1, "texto escondido na página")
            for m in re.finditer(
                (
                    r"<!--|<[a-z][^>]*\s(?:hidden|style)\b|"
                    r"^\[[^\]\n]*\]:\s*(?:#|<>)\s"
                ),
                limpo,
                re.IGNORECASE | re.MULTILINE,
            )
        )
    return fora


def slug_github(titulo: str) -> str:
    """Gera a âncora de um título Markdown como o GitHub faz."""
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", titulo)
    t = re.sub(r"[*`~]", "", t)
    t = re.sub(r"(?<!\w)_+|_+(?!\w)", "", t).strip().lower()
    t = re.sub(r"[^\w\s-]", "", t)
    return re.sub(r"\s", "-", t)


def ancoras_do_arquivo(caminho: Path, cache: dict[Path, set[str]]) -> set[str]:
    """Reutiliza as âncoras do Markdown ou as calcula e guarda no cache."""
    if caminho not in cache:
        texto = re.sub(
            r"```.*?```", "", caminho.read_text("utf-8"), flags=re.DOTALL
        )
        vistas, saida = {}, set()
        for m in re.finditer(r"(?m)^#{1,6}\s+(.+?)\s*#*$", texto):
            base = slug_github(m.group(1))
            if not base:
                continue
            n = vistas.get(base, 0)
            vistas[base] = n + 1
            saida.add(base if n == 0 else f"{base}-{n}")
        cache[caminho] = saida
    return cache[caminho]


def links_quebrados(
    nome: str,
    texto: str,
    raiz: Path,
    cache_ancoras: dict[Path, set[str]] | None = None,
) -> Iterator[str]:
    """Verifica os destinos internos fora dos trechos de código.

    Args:
        nome: Caminho do documento em relação à raiz.
        texto: Conteúdo Markdown do documento.
        raiz: Diretório do repositório.
        cache_ancoras: Dicionário opcional de âncoras por arquivo, atualizado
            à medida que os destinos são examinados.

    Yields:
        Cada destino cujo caminho ou âncora Markdown não foi encontrado.
    """
    cache = cache_ancoras if cache_ancoras is not None else {}
    sem_codigo = re.sub(r"```.*?```", "", texto, flags=re.DOTALL)
    sem_codigo = re.sub(r"`[^`\n]+`", "", sem_codigo)
    for correspondencia in re.finditer(r"\]\(([^)\s]+)\)", sem_codigo):
        alvo = sem_codigo[correspondencia.start(1) : correspondencia.end(1)]
        if re.match(r"[a-z]+:", alvo) or alvo == "endereço":
            continue
        caminho_str, _, ancora = alvo.partition("#")
        destino = (
            (raiz / nome)
            if not caminho_str
            else ((raiz / nome).parent / caminho_str)
        )
        if not destino.exists():
            yield alvo
            continue
        if ancora and destino.is_file() and destino.suffix.lower() == ".md":
            from urllib.parse import unquote

            anc = unquote(ancora).lower()
            if anc not in ancoras_do_arquivo(destino.resolve(), cache):
                yield alvo


def conferir(raiz: Path = RAIZ) -> list[str]:
    """Examina os arquivos do projeto sem alterar seu conteúdo.

    Args:
        raiz: Diretório do repositório a conferir.

    Returns:
        Lista de avisos com o caminho do arquivo e o motivo da revisão.
    """
    problemas: list[str] = []
    cache_ancoras: dict[Path, set[str]] = {}
    for nome in arquivos(raiz):
        p = raiz / nome
        if p.suffix.lower() not in TEXTO:
            if not nome.startswith(IMAGEM_OK) and nome not in IMAGENS_OK:
                problemas.append(
                    f"{nome}: arquivo que não é texto. Documento e "
                    "foto de família não entram aqui"
                )
            continue
        try:
            texto = p.read_text("utf-8")
        except UnicodeDecodeError:
            problemas.append(f"{nome}: não é texto em UTF-8")
            continue
        for i, linha in enumerate(texto.split("\n"), 1):
            problemas.extend(
                f"{nome}:{i}: parece {tipo}"
                for tipo in dados_pessoais(linha, nome not in SEM_CODIGO)
            )
        problemas += [
            f"{nome}:{i}: {tipo}" for i, tipo in recado_escondido(nome, texto)
        ]
        if p.suffix == ".md":
            problemas += [
                f"{nome}: link quebrado: {a}"
                for a in links_quebrados(nome, texto, raiz, cache_ancoras)
            ]
        if p.name == "SKILL.md":
            cabeca = re.match(r"---\n(.*?)\n---\n", texto, re.DOTALL)
            campos = (
                dict(re.findall(r"(?m)^([\w-]+):\s*(.+)$", cabeca.group(1)))
                if cabeca
                else {}
            )
            if (
                campos.get("name") != p.parent.name
                or len(campos.get("description", "")) < 40
            ):
                problemas.append(
                    f"{nome}: o roteiro precisa de name igual ao da "
                    "pasta e de uma description"
                )
    return problemas


def main() -> None:
    """Exibe os avisos e sinaliza falha se houver problemas."""
    problemas = conferir()
    for p in problemas:
        print(p)
    print(
        f"\n{len(problemas)} para olhar"
        if problemas
        else (
            "Tudo certo: nenhum dado pessoal, link quebrado, recado "
            "escondido ou roteiro sem descrição"
        )
    )
    sys.exit(1 if problemas else 0)


if __name__ == "__main__":
    from saida import acentos

    acentos()
    main()
