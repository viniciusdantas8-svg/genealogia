#!/usr/bin/env python3
"""Monta o site da família: um arquivo HTML com tudo o que já foi achado, que abre sem internet.

  python3 ferramentas/site/monta_site.py                 minha-familia/site.html
  python3 ferramentas/site/monta_site.py --abrir         monta e abre no navegador
  python3 ferramentas/site/monta_site.py --sem-vivos     site-sem-vivos.html, para mandar a parentes
  python3 ferramentas/site/monta_site.py --casa exemplo  a família inventada do repositório

Lê a árvore, a lista de nomes, os papéis e o diário de buscas. Serve desde o primeiro dia: basta a lista de nomes. Não
muda nada na pasta e não acessa a internet. Havendo árvore, a página dela sai junto, e o site a abre no botão Leque.
"""
import argparse
import html
import json
import sys
import webbrowser
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(AQUI))
import reune  # noqa: E402


def pagina(pacote, arvore=""):
    """O HTML do site. O desenho do mapa é o mesmo da árvore. arvore: o endereço da página da árvore, ou vazio."""
    dados = json.dumps({**pacote, "familia": {**pacote["familia"], "arvore": arvore}}, ensure_ascii=False, separators=(",", ":"))
    dados = dados.replace("<", "\\u003c")  # nenhum texto da família fecha o <script>
    codigo = [reune.FERRAMENTAS / "arvore" / "js" / "1a-geo.js", *sorted((AQUI / "js").glob("*.js"))]
    r = (AQUI / "modelo.html").read_text("utf-8").replace("/*TITULO*/", html.escape(pacote["familia"]["titulo"]))
    for marca, texto in (("/*CSS*/", (AQUI / "estilo.css").read_text("utf-8")), ("/*DADOS*/", dados), ("/*JS*/", "\n".join(f.read_text("utf-8") for f in codigo))):
        antes, depois = r.split(marca, 1)
        r = antes + texto + depois
    return r


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--casa", type=Path, default=RAIZ / "minha-familia", help="a pasta da família (padrão: minha-familia)")
    a.add_argument("--saida", type=Path, help="arquivo que será criado (padrão: site.html, dentro da pasta da família)")
    a.add_argument("--sem-vivos", action="store_true", help="sem o nome de quem está vivo e sem os papéis e as buscas da pasta")
    a.add_argument("--abrir", action="store_true", help="abre o site no navegador")
    o = a.parse_args(argv)
    if not (o.casa / "arvore" / "dados" / "pessoas.json").is_file() and not reune.nomes.ler(o.casa / "nomes.csv"):
        sys.exit(f"Ainda não há nada para mostrar em {o.casa}. Comece pela conversa: diga ao Claude os nomes dos seus avós. Quer só ver como fica? Use --casa exemplo")
    saida = (o.saida or o.casa / ("site-sem-vivos.html" if o.sem_vivos else "site.html")).resolve()
    pacote, arvore, avisos = reune.reune(o.casa, saida, o.sem_vivos)
    da_arvore = o.casa.resolve() / "arvore" / "arvore.html" if arvore and not o.sem_vivos else None  # quem recebe a versão sem os vivos tem só o site
    if da_arvore:
        da_arvore.write_text(arvore, "utf-8")
    texto = pagina(pacote, reune.endereco(da_arvore, saida) if da_arvore else "")
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(texto, "utf-8")
    vivos = sum(p["vivo"] for p in pacote["pessoas"])
    print(f"{saida}  {len(texto.encode()) / 1048576:.1f} MB. Pessoas: {len(pacote['pessoas'])}, papéis: {len(pacote['papeis'])}, buscas: {len(pacote['buscas'])}, lugares: {len(pacote['lugares'])}.")
    if da_arvore:
        print(f" A árvore foi junto: {da_arvore}")
    print(" Esta versão não tem o nome de quem está vivo. Confira apelidos e pistas nos textos antes de mandar." if o.sem_vivos else
          f" É só para este computador: tem dados da família{f' e o nome de quem está vivo ({vivos})' if vivos else ''}.{' Para mandar a parentes, use --sem-vivos.' if arvore else ''}")
    for x in avisos:
        print(" aviso:", x)
    if o.abrir:
        webbrowser.open(saida.as_uri())


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
