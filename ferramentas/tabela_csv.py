"""Leitura e escrita de planilhas CSV usadas pelas ferramentas.

O Excel e o Numbers às vezes trocam ponto e vírgula por vírgula e UTF-8 por
Windows-1252 ao salvar. Este módulo lê qualquer um dos dois jeitos e protege
células que começam com =, +, - ou @ para não virarem fórmula na planilha.
"""

from __future__ import annotations

import contextlib
import csv
import io
import os
import sys
import tempfile
from collections.abc import Generator, Iterable, Mapping, Sequence
from pathlib import Path

FORMULAS = tuple("=+-@")


def detectar(
    caminho: str | Path, obrigatorias: Iterable[str]
) -> tuple[str, str, str, list[str]] | None:
    """Devolve (texto, separador, formato, colunas) de um CSV existente."""
    dados = Path(caminho).read_bytes()
    try:
        texto, formato = dados.decode("utf-8-sig"), "utf-8"
    except UnicodeDecodeError:
        texto, formato = dados.decode("cp1252", errors="replace"), "cp1252"
    cabecalho = texto.split("\n", 1)[0].rstrip("\r").replace('"', "").strip()
    obrig = set(obrigatorias)
    for sinal in ";,\t":
        colunas = [c.strip() for c in cabecalho.split(sinal)]
        if obrig <= set(colunas):
            return texto, sinal, formato, colunas
    return None


def ler(
    caminho: str | Path,
    colunas: Sequence[str],
    obrigatorias: Iterable[str],
    chave: str,
) -> list[dict[str, str]]:
    """Lê registros de uma planilha em UTF-8 ou Windows-1252.

    Args:
        caminho: Arquivo CSV a consultar.
        colunas: Campos esperados, preenchidos com texto vazio se ausentes.
        obrigatorias: Colunas que devem constar no cabeçalho.
        chave: Coluna que precisa ter valor para a linha entrar na lista.

    Returns:
        Lista de dicionários, vazia se o arquivo não existir. Preserva as
        colunas adicionais encontradas no arquivo.

    Raises:
        SystemExit: Não foi possível identificar o cabeçalho.
    """
    p = Path(caminho)
    if not p.exists():
        return []
    achado = detectar(p, obrigatorias)
    if achado is None:
        sys.exit(
            f"Não entendi o cabeçalho de {p}. A primeira "
            f"linha precisa ser: {';'.join(colunas)}"
        )
    texto, sinal, _, _ = achado
    saida: list[dict[str, str]] = []
    for bruto in csv.DictReader(
        io.StringIO(texto, newline=""), delimiter=sinal
    ):
        bruto.pop(None, None)
        item: dict[str, str] = {}
        for c in colunas:
            item[c] = (bruto.get(c) or "").strip()
        for c, v in bruto.items():
            if (
                isinstance(c, str)
                and c not in item
                and isinstance(v, (str, type(None)))
            ):
                item[c] = (v or "").strip()
        if item.get(chave, ""):
            saida.append(item)
    return saida


def proteger(valor: object) -> str:
    """Põe um espaço antes de =, +, - ou @ para evitar fórmulas."""
    texto = str(valor or "")
    return " " + texto if texto[:1] in FORMULAS else texto


def em_texto(valores: Iterable[object], sinal: str = ";") -> str:
    buf = io.StringIO()
    csv.writer(buf, delimiter=sinal, lineterminator="\n").writerow(
        [proteger(v) for v in valores]
    )
    return buf.getvalue()


def gravar(
    caminho: str | Path,
    linhas: Sequence[Mapping[str, object]],
    colunas: Sequence[str],
    sinal: str = ";",
) -> None:
    """Substitui a planilha após concluir a escrita do arquivo temporário.

    Args:
        caminho: Destino da planilha.
        linhas: Registros em forma de dicionários.
        colunas: Campos iniciais, na ordem de saída.
        sinal: Separador entre campos.
    """
    p = Path(caminho)
    p.parent.mkdir(parents=True, exist_ok=True)
    todas = list(colunas) + sorted(
        {c for x in linhas for c in x if c not in colunas}
    )
    fd, tmp_nome = tempfile.mkstemp(
        dir=str(p.parent), prefix=p.name + ".", suffix=".novo"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=sinal, lineterminator="\n")
            w.writerow(todas)
            for x in linhas:
                w.writerow([proteger(x.get(c, "")) for c in todas])
        os.replace(tmp_nome, p)
    except Exception:
        with contextlib.suppress(OSError):
            os.unlink(tmp_nome)
        raise


@contextlib.contextmanager
def trava(caminho: str | Path) -> Generator[None, None, None]:
    """Evita que dois times gravem no mesmo CSV no mesmo instante."""
    cadeado = Path(caminho).with_name(Path(caminho).name + ".lock")
    cadeado.parent.mkdir(parents=True, exist_ok=True)
    with open(cadeado, "a+", encoding="utf-8") as f:
        bloqueou = False
        try:
            if os.name == "nt":
                import msvcrt

                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
                bloqueou = True
            else:
                import fcntl

                fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                bloqueou = True
        except OSError:
            pass
        try:
            yield
        finally:
            if bloqueou:
                try:
                    if os.name == "nt":
                        import msvcrt

                        f.seek(0)
                        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
                    else:
                        import fcntl

                        fcntl.flock(f.fileno(), fcntl.LOCK_UN)
                except OSError:
                    pass
