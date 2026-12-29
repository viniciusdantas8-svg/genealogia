#!/usr/bin/env python3
"""Confere se os links externos dos guias (fontes/ e metodos/) ainda abrem.

Agrupa URLs repetidas, respeita a pausa entre consultas ao
mesmo domínio, e separa o que está quebrado (404, 410, DNS) do que apenas
recusa robô ou pede verificação humana (403, 429, WAF) ou está instável
(tempo esgotado, erro de certificado SSL, 5xx).

Uso:
  python3 ferramentas/verificar_links.py
  python3 ferramentas/verificar_links.py fontes/bahia.md fontes/parana.md
  python3 ferramentas/verificar_links.py --markdown --saida relatorio-links.md

Acrescente --falhar-se-quebrado para sinalizar links quebrados na saída
do programa com um código de erro.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import http.client
import json
import re
import socket
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import Protocol, TypedDict

RAIZ = Path(__file__).resolve().parent.parent
PADRAO_PASTAS = ("fontes", "metodos")
PADRAO_ARQUIVOS = ("README.md", "CONTRIBUTING.md")
IGNORAR_DOMINIOS = (
    "exemplo.com",
    "exemplo.test",
    "example.com",
    "localhost",
    "127.0.0.1",
)
WAF_MARCAS = (
    "pardon our interruption",
    "incapsula",
    "cloudflare",
    "captcha",
    "access denied",
    "verify you are human",
)
# Página boa também carrega arquivo de cdnjs.cloudflare.com ou o recaptcha
# de um formulário: endereço não é aviso de bloqueio
ENDERECOS = re.compile(r"""\b(?:src|href)\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)""")
UA = (
    "Mozilla/5.0 (compatible; GenealogiaBrasilLinkCheck/1.0; "
    "+https://github.com/jotage0410/genealogia-brasil)"
)


class Resultado(TypedDict):
    """Registra a resposta de uma consulta e os guias que citam a URL."""

    url: str
    situacao: str
    detalhe: str
    arquivos: list[str]


class _Testador(Protocol):
    def __call__(self, url: str, /, *, timeout: float) -> tuple[str, str]:
        """Consulta uma URL e devolve a situação e o detalhe da resposta."""
        ...


def extrair_urls(
    arquivos: Iterable[str | Path], raiz: str | Path = RAIZ
) -> dict[str, list[str]]:
    """Agrupa por URL os arquivos que a citam fora de trechos de código.

    Args:
        arquivos: Caminhos dos documentos a ler em UTF-8.
        raiz: Diretório de referência para os caminhos relativos.

    Returns:
        Dicionário de URLs externas e listas de arquivos sem repetições.
        Para documentos fora da raiz, usa apenas o nome do arquivo.
    """
    raiz = Path(raiz).resolve()
    por_url: dict[str, list[str]] = {}
    for arq in arquivos:
        p = Path(arq)
        texto = p.read_text("utf-8", errors="replace")
        sem_codigo = re.sub(r"```.*?```", "", texto, flags=re.DOTALL)
        sem_codigo = re.sub(r"`[^`\n]+`", "", sem_codigo)
        caminho = p.resolve()
        rel = (
            caminho.relative_to(raiz).as_posix()
            if raiz in caminho.parents
            else p.name
        )
        for m in re.finditer(r"https?://[^\s<>\]\"'`]+", sem_codigo):
            url = m.group()
            while url:
                if url[-1] in ".,;:*" or (
                    url[-1] == ")" and url.count(")") > url.count("(")
                ):  # o * é do negrito em volta do link
                    url = url[:-1]
                else:
                    break
            parsed = urllib.parse.urlparse(url)
            host = (parsed.hostname or "").lower()
            if not host or any(
                host == d or host.endswith("." + d) for d in IGNORAR_DOMINIOS
            ):
                continue
            if any(
                ph in url
                for ph in (
                    "CODIGO",
                    "FRASE",
                    "NOME",
                    "SOBRENOME",
                    "LUGAR",
                    "<ID>",
                    "USUARIO",
                    "TÍTULO",
                    "LINK",
                    "...",
                )
            ):
                continue
            por_url.setdefault(url, [])
            if rel not in por_url[url]:
                por_url[url].append(rel)
    return por_url


def _preparar_url(url: str) -> str:
    """Codifica o domínio em IDNA e escapa os componentes da URL."""
    p = urllib.parse.urlsplit(url)
    host = p.hostname or ""
    try:
        host_ascii = host.encode("idna").decode("ascii")
    except UnicodeError:
        host_ascii = host
    netloc = host_ascii
    if p.username is not None and p.username != "":
        auth = urllib.parse.quote(p.username, safe="")
        if p.password is not None and p.password != "":
            auth += ":" + urllib.parse.quote(p.password, safe="")
        netloc = f"{auth}@{netloc}"
    if p.port is not None and p.port != 0:
        netloc = f"{netloc}:{p.port}"
    path = urllib.parse.quote(p.path, safe="/:@!$&'()*+,;=-._~%")
    query = urllib.parse.quote(p.query, safe="=&/:@!$'()*+,;?-._~%")
    fragment = urllib.parse.quote(p.fragment, safe="/:@!$&'()*+,;=-._~%")
    return urllib.parse.urlunsplit((p.scheme, netloc, path, query, fragment))


def testar_url(url: str, timeout: float = 12) -> tuple[str, str]:
    """Consulta o endereço e distingue falhas de acesso de links quebrados.

    Args:
        url: Endereço HTTP ou HTTPS a consultar.
        timeout: Limite em segundos para cada tentativa.

    Returns:
        Par com a situação (ok, bloqueado, quebrado ou instavel) e o
        detalhe da resposta ou da falha.
    """
    ctx = ssl.create_default_context()
    headers = {
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
    }
    url_req = _preparar_url(url)

    def tentar(metodo: str) -> tuple[str, str]:
        req = urllib.request.Request(url_req, headers=headers, method=metodo)
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            status = getattr(r, "status", 200)
            corpo = (
                r.read(2048).decode("utf-8", errors="ignore").lower()
                if metodo == "GET"
                else ""
            )
            corpo = ENDERECOS.sub("", corpo)
            if any(m in corpo for m in WAF_MARCAS):
                return (
                    "bloqueado",
                    f"HTTP {status} (verificação humana ou WAF)",
                )
            return "ok", f"HTTP {status}"

    try:
        return tentar("HEAD")
    except urllib.error.HTTPError as e:
        code = e.code
        e.close()
        if code == 429:
            return "bloqueado", "HTTP 429 (limite de pedidos)"
    except (OSError, http.client.HTTPException, ValueError):
        # Há servidores que encerram a conexão ao receber HEAD.
        pass

    # Só repetir com GET quando HEAD falhar sem indicar limite de pedidos.
    try:
        return tentar("GET")
    except urllib.error.HTTPError as e2:
        code2 = e2.code
        e2.close()
        if code2 in (403, 429):
            return "bloqueado", f"HTTP {code2} (recusa programa ou limite)"
        if code2 in (404, 410):
            return "quebrado", f"HTTP {code2}"
        return "instavel", f"HTTP {code2}"
    except (OSError, http.client.HTTPException, ValueError) as e2:
        return _classificar_erro(e2)


def _classificar_erro(erro: Exception) -> tuple[str, str]:
    if isinstance(erro, ssl.SSLError):
        return "instavel", f"SSL: {str(erro)[:80]}"
    if isinstance(erro, urllib.error.URLError):
        motivo = erro.reason
        if isinstance(motivo, ssl.SSLError):
            return "instavel", f"SSL: {str(motivo)[:80]}"
        if isinstance(motivo, socket.gaierror):
            # -2/-5: nome não existe; -3: falha temporária de DNS
            if getattr(motivo, "errno", None) == -3:
                return "instavel", f"DNS temporário: {motivo}"
            return "quebrado", f"DNS: {motivo}"
        if isinstance(motivo, (TimeoutError, socket.timeout)):
            return "instavel", "tempo esgotado"
        return "instavel", str(motivo)[:80]
    if isinstance(erro, (TimeoutError, socket.timeout)):
        return "instavel", "tempo esgotado"
    return "instavel", f"{type(erro).__name__}: {str(erro)[:80]}"


def arquivos_padrao(raiz: str | Path = RAIZ) -> list[Path]:
    """Lista os guias e arquivos avulsos previstos na verificação."""
    lista = []
    for d in PADRAO_PASTAS:
        pasta = Path(raiz) / d
        if pasta.is_dir():
            lista.extend(sorted(pasta.rglob("*.md")))
    for a in PADRAO_ARQUIVOS:
        p = Path(raiz) / a
        if p.is_file():
            lista.append(p)
    return lista


def verificar(
    arquivos: Iterable[str | Path],
    timeout: float = 12,
    pausa: float = 0.3,
    raiz: str | Path = RAIZ,
    testador: _Testador = testar_url,
    paralelo: int = 8,
    ao_terminar: Callable[[list[Resultado]], None] | None = None,
) -> list[Resultado]:
    """Verifica endereços em paralelo sem sobrepor consultas ao mesmo host.

    Args:
        arquivos: Caminhos dos guias a examinar.
        timeout: Limite em segundos por tentativa.
        pausa: Intervalo mínimo em segundos após cada consulta ao host.
        raiz: Diretório de referência para os nomes no relatório.
        testador: Função que recebe a URL e timeout e devolve a situação
            e o detalhe da consulta.
        paralelo: Número máximo de hosts consultados simultaneamente.
        ao_terminar: Função opcional que recebe os resultados acumulados
            em ordem de URL após cada consulta.

    Returns:
        Lista ordenada por URL com situação, detalhe e arquivos de origem.
    """
    por_url = extrair_urls(arquivos, raiz=raiz)
    por_host: dict[str, list[tuple[str, list[str]]]] = {}
    for url, onde in sorted(por_url.items()):
        host = (urllib.parse.urlparse(url).hostname or "").lower()
        por_host.setdefault(host, []).append((url, onde))

    resultados: list[Resultado] = []
    lock = threading.Lock()

    def rodar_host(itens: Iterable[tuple[str, list[str]]]) -> None:
        ultimo = None
        for url, onde in itens:
            if pausa > 0 and ultimo is not None:
                espera = pausa - (time.monotonic() - ultimo)
                if espera > 0:
                    time.sleep(espera)
            situacao, detalhe = testador(url, timeout=timeout)
            ultimo = time.monotonic()
            item: Resultado = {
                "url": url,
                "situacao": situacao,
                "detalhe": detalhe,
                "arquivos": onde,
            }
            with lock:
                resultados.append(item)
                if ao_terminar:
                    ao_terminar(sorted(resultados, key=lambda r: r["url"]))

    trabalhadores = max(1, min(paralelo, len(por_host) or 1))
    if trabalhadores == 1:
        for itens in por_host.values():
            rodar_host(itens)
    else:
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=trabalhadores
        ) as ex:
            futs = [
                ex.submit(rodar_host, itens) for itens in por_host.values()
            ]
            for fut in concurrent.futures.as_completed(futs):
                fut.result()

    resultados.sort(key=lambda r: r["url"])
    return resultados


def formatar_markdown(resultados: Sequence[Resultado]) -> str:
    """Gera um relatório Markdown agrupado pela situação dos links."""
    grupos = {
        k: [r for r in resultados if r["situacao"] == k]
        for k in ("quebrado", "instavel", "bloqueado", "ok")
    }
    linhas = [
        "# Conferência de links externos",
        "",
        (
            f"Total: {len(resultados)} URLs únicas "
            f"({len(grupos['ok'])} abrem, "
            f"{len(grupos['bloqueado'])} bloqueiam robô/pedem "
            f"verificação, {len(grupos['instavel'])} instáveis, "
            f"{len(grupos['quebrado'])} quebradas)."
        ),
        "",
    ]
    for chave, titulo in (
        ("quebrado", "Quebrados"),
        ("instavel", "Instáveis ou lentos"),
        ("bloqueado", "Bloqueiam programa ou pedem verificação"),
    ):
        if not grupos[chave]:
            continue
        linhas.append(f"## {titulo} ({len(grupos[chave])})")
        linhas.append("")
        linhas.extend(
            f"- {r['url']} ({r['detalhe']}) em {', '.join(r['arquivos'])}"
            for r in grupos[chave]
        )
        linhas.append("")
    return "\n".join(linhas)


def main(argv: Sequence[str] | None = None) -> None:
    """Consulta os links e apresenta o relatório solicitado.

    Args:
        argv: Argumentos sem o nome do programa ou None para usar sys.argv.
    """
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument(
        "arquivos",
        nargs="*",
        help=(
            "arquivos Markdown a verificar (padrão: fontes/, "
            "metodos/, README.md, CONTRIBUTING.md)"
        ),
    )
    ap.add_argument(
        "--timeout",
        type=int,
        default=12,
        help="tempo limite por endereço, em segundos (padrão: 12)",
    )
    ap.add_argument(
        "--pausa",
        type=float,
        default=0.3,
        help="pausa entre dois pedidos ao mesmo domínio (padrão: 0.3s)",
    )
    ap.add_argument(
        "--paralelo",
        type=int,
        default=8,
        help="quantos domínios diferentes testar ao mesmo tempo (padrão: 8)",
    )
    ap.add_argument(
        "--saida", help="grava o relatório aos poucos neste arquivo"
    )
    ap.add_argument(
        "--markdown", action="store_true", help="imprime relatório em Markdown"
    )
    ap.add_argument(
        "--json", action="store_true", help="imprime resultado em JSON"
    )
    ap.add_argument(
        "--falhar-se-quebrado",
        action="store_true",
        help="sai com código 1 se houver link quebrado",
    )
    args = ap.parse_args(argv)

    alvos = (
        [Path(a) for a in args.arquivos]
        if args.arquivos
        else arquivos_padrao(RAIZ)
    )
    saida = Path(args.saida) if args.saida else None

    def formatar(res: Sequence[Resultado]) -> str:
        if args.json:
            return json.dumps(res, ensure_ascii=False, indent=2) + "\n"
        if args.markdown:
            return formatar_markdown(res) + "\n"
        linhas = [
            (
                f"[{r['situacao'].upper()}] {r['url']}  "
                f"({r['detalhe']})  -> {', '.join(r['arquivos'])}"
            )
            for r in res
            if r["situacao"] != "ok"
        ]
        queb = sum(1 for r in res if r["situacao"] == "quebrado")
        inst = sum(1 for r in res if r["situacao"] == "instavel")
        bloq = sum(1 for r in res if r["situacao"] == "bloqueado")
        ok = sum(1 for r in res if r["situacao"] == "ok")
        linhas.append(
            f"\n{len(res)} URLs: {ok} ok, {bloq} bloqueiam "
            f"robô, {inst} instáveis, {queb} quebradas."
        )
        return "\n".join(linhas) + "\n"

    def gravar_parcial(res: Sequence[Resultado]) -> None:
        if saida:
            tmp = saida.with_name(saida.name + ".tmp")
            tmp.write_text(formatar(res), "utf-8")
            tmp.replace(saida)

    resultados = verificar(
        alvos,
        timeout=args.timeout,
        pausa=args.pausa,
        raiz=RAIZ,
        paralelo=args.paralelo,
        ao_terminar=gravar_parcial if saida else None,
    )
    texto = formatar(resultados)
    if saida:
        tmp = saida.with_name(saida.name + ".tmp")
        tmp.write_text(texto, "utf-8")
        tmp.replace(saida)
    else:
        print(texto, end="")
    if args.falhar_se_quebrado and any(
        r["situacao"] == "quebrado" for r in resultados
    ):
        sys.exit(1)


if __name__ == "__main__":
    from saida import acentos

    acentos()
    main()
