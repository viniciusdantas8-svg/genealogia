"""Preserva a acentuação na saída dos scripts, inclusive no Windows.

Ao redirecionar a saída para outro programa ou arquivo no Windows,
a codificação padrão pode corromper nomes como "Ofélia" ou impedir
a escrita de "Władysław". Configure os canais antes da primeira mensagem.

Exemplo:
    if __name__ == "__main__":
        from saida import acentos

        acentos()
        main()
"""

from __future__ import annotations

import sys


def acentos() -> None:
    """Configura a saída padrão e a de erros para usar UTF-8.

    Mantém os canais que não oferecem o método reconfigure.
    """
    for canal in (sys.stdout, sys.stderr):
        reconfigurar = getattr(canal, "reconfigure", None)
        if callable(reconfigurar):
            reconfigurar(encoding="utf-8", errors="replace")
