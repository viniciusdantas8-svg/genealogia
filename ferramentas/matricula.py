#!/usr/bin/env python3
"""Diz em que livro, folha e termo está o registro, pela matrícula da certidão.

São 32 números (art. 473 do Provimento 149/2023 do CNJ e Anexo IV do
Provimento 63/2017). Vale para certidão de nascimento, casamento e óbito, e
confere os dois dígitos verificadores no fim.

Uso:
  python3 matricula.py "000000 01 55 1935 1 00012 034 0000567 17"

Matrícula de pessoa viva é dado pessoal: não publique.
"""

from __future__ import annotations

import datetime as dt
import re
import sys

TIPOS = {
    "1": "nascimento (livro A)",
    "2": "casamento (livro B)",
    "3": "casamento religioso com efeito civil (livro B auxiliar)",
    "4": "óbito (livro C)",
    "5": "natimorto (livro C auxiliar)",
    "6": "proclamas (livro D)",
    "7": "outros atos (livro E)",
}

# Consulta pública do CNJ: endereço, telefone, data de criação e que
# cartório fechado ele recolheu.
FICHA = (
    "https://justicaaberta.cnj.jus.br/produtividade-serventia-extrajudicial/"
)


def digito(base30: str | int) -> str:
    """Calcula os dois dígitos verificadores da matrícula civil.

    Usa o módulo 11 dos Provimentos 3/2009 e 63/2017 do CNJ.

    Args:
        base30: Base da matrícula, com ou sem pontuação.

    Returns:
        Dois dígitos em texto, preservando o zero inicial.

    Raises:
        ValueError: A base não contém exatamente 30 algarismos.
    """
    b = re.sub(r"\D", "", str(base30))
    if len(b) != 30:
        raise ValueError(
            f"a base da matrícula tem 30 números; aqui há {len(b)}"
        )
    r1 = sum(int(b[i]) * ((i + 2) % 11) for i in range(30)) % 11
    d1 = 1 if r1 == 10 else r1
    s31 = b + str(d1)
    r2 = sum(int(s31[i]) * ((i + 1) % 11) for i in range(31)) % 11
    d2 = 1 if r2 == 10 else r2
    return f"{d1}{d2}"


def conferir(matricula: str | int) -> tuple[bool, str]:
    """Devolve (certo?, dígito esperado) para uma matrícula de 32 números."""
    n = re.sub(r"\D", "", str(matricula))
    if len(n) != 32:
        raise ValueError(f"a matrícula tem 32 números; aqui há {len(n)}")
    esperado = digito(n[:30])
    return n[30:] == esperado, esperado


def ler(matricula: str) -> dict[str, str]:
    """Separa os campos da matrícula de registro civil.

    Args:
        matricula: Número completo, com ou sem pontuação.

    Returns:
        Campos identificados e avisos sobre o ano e os dígitos.

    Raises:
        ValueError: Tamanho, código de registro ou tipo de livro inválido.
    """
    n = re.sub(r"\D", "", matricula)
    if len(n) != 32:
        raise ValueError(f"a matrícula tem 32 números; aqui há {len(n)}")
    if n[8:10] != "55":
        raise ValueError(
            "os números 9 e 10 deviam ser 55 (registro civil); "
            "confira se copiou certo"
        )
    if n[14] not in TIPOS:
        raise ValueError(f"tipo de livro desconhecido: {n[14]}")
    ano = int(n[10:14])
    hoje = dt.date.today().year
    ano_txt = (
        n[10:14]
        if 1874 <= ano <= hoje + 1
        else f"{n[10:14]} (fora do comum para registro civil; confira)"
    )
    certo, esperado = conferir(n)
    dv_txt = (
        f"{n[30:]} (certo)"
        if certo
        else f"{n[30:]} (não bate; o certo seria {esperado})"
    )
    return {
        "cartório (código nacional)": n[:6],
        "ficha do cartório": FICHA + n[:6],
        "acervo": "do próprio cartório"
        if n[6:8] == "01"
        else (
            f'{n[6:8]}, de cartório incorporado (veja "Acervos '
            'recolhidos" na ficha)'
        ),
        "ano do registro": ano_txt,
        "tipo": TIPOS[n[14]],
        "livro": str(int(n[15:20])),
        "folha": str(int(n[20:23])),
        "termo": str(int(n[23:30])),
        "dígito verificador": dv_txt,
    }


if __name__ == "__main__":
    from saida import acentos

    acentos()
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    try:
        for campo, valor in ler(" ".join(sys.argv[1:])).items():
            print(f"{campo}: {valor}")
    except ValueError as erro:
        sys.exit(f"Não deu: {erro}")
