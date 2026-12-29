#!/usr/bin/env python3
"""De que município era esse lugar naquele ano, e onde estão os papéis.

O Brasil tinha pouco mais de 640 municípios em 1872 e tem 5.571 hoje. Quem nasceu em Votorantim em 1930 nasceu
no município de Sorocaba, e é lá que o papel está. Procurar pelo nome de hoje dá zero, e o zero é falso.

  python3 ferramentas/lugar.py "Votorantim, SP" --ano 1930    de quem era naquele ano, e onde procurar
  python3 ferramentas/lugar.py "Votorantim, SP"               a história inteira do lugar
  python3 ferramentas/lugar.py "Villa Platina, MG"            nome antigo: diz que cidade é hoje

Sem internet, responde com a tabela do IBGE que está em ferramentas/lugares/, que vai de 1872 a 2010. Com
internet, lê também a "formação administrativa" do município no IBGE, que tem os distritos, os nomes de antes de
1872 e o dia de cada lei, e guarda em minha-familia/lugares/. Para o IBGE vai só o código do município: nenhum
nome da família sai do computador. Use --so-tabela para não acessar a internet.
"""
import argparse
import csv
import datetime
import difflib
import functools
import gzip
import json
import re
import sys
import unicodedata
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TABELA = AQUI / "lugares"
GUARDA = AQUI.parent / "minha-familia" / "lugares"
API = "https://servicodados.ibge.gov.br/api/v1/biblioteca?aspas=3&codmun="
SITE = "https://cidades.ibge.gov.br/brasil/{uf}/{nome}/historico"
PDF = ("https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/evolucao_da_divisao_territorial_do_brasil/"
       "evolucao_da_divisao_territorial_do_brasil_1872_2010/municipios_genealogia_e_alteracao_de_nome_e_grafia.pdf")
CENSOS = (1872, 1900, 1911, 1920, 1933, 1940, 1950, 1960, 1970, 1980, 1991, 2000, 2010)
HOJE = datetime.date.today().year
CIVIL = 1889  # começo do registro civil no país todo: metodos/07-certidoes.md
UFS = {"AC": "Acre", "AL": "Alagoas", "AM": "Amazonas", "AP": "Amapá", "BA": "Bahia", "CE": "Ceará", "DF": "Distrito Federal",
       "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MG": "Minas Gerais", "MS": "Mato Grosso do Sul", "MT": "Mato Grosso",
       "PA": "Pará", "PB": "Paraíba", "PE": "Pernambuco", "PI": "Piauí", "PR": "Paraná", "RJ": "Rio de Janeiro",
       "RN": "Rio Grande do Norte", "RO": "Rondônia", "RR": "Roraima", "RS": "Rio Grande do Sul", "SC": "Santa Catarina",
       "SE": "Sergipe", "SP": "São Paulo", "TO": "Tocantins"}
# De que estado era a terra antes de o estado existir: serve para achar o município-mãe do outro lado da divisa
ERA_DE = {"TO": ("GO",), "MS": ("MT",), "RO": ("MT", "AM"), "RR": ("AM",), "AP": ("PA",), "DF": ("GO",), "PR": ("SP",), "AC": ("AM",), "AL": ("PE",)}
MESES = {m: i for i, m in enumerate("janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split(), 1)}


# ---------- nomes ----------

def chave(nome):
    """O nome sem o que mudou com o tempo: Villa Platina = Vila Platina, Manhuassú = Manhuaçu, Nictheroy = Niterói."""
    s = unicodedata.normalize("NFC", str(nome or "").lower()).replace("ç", "s")  # antes de tirar os acentos, senão o cedilha some junto
    s = unicodedata.normalize("NFD", s)
    s = re.sub(r"\([^)]*\)", " ", "".join(c for c in s if not unicodedata.combining(c)))
    s = " ".join(p for p in re.sub(r"[^a-z0-9]+", " ", s).split() if p not in ("de", "da", "do", "das", "dos", "d", "e"))
    for velho, novo in ((r"mph", "nf"), (r"ph", "f"), (r"chr", "cr"), (r"cth?|pt|th", "t"), (r"rh", "r"), (r"y", "i"), (r"k", "c"), (r"w", "v"),
                        (r"sc(?=[ei])|c(?=[ei])|z", "s"), (r"g(?=[ei])", "j"), (r"([b-df-hj-np-tv-z])\1", r"\1"),
                        (r"(?<=[aeiou])h(?=[aeiou])", ""), (r"\bh", ""), (r"mn|gn(?=[aeiou])", "n")):
        s = re.sub(velho, novo, s)
    return s


def sigla_uf(texto):
    """"SP", "sp" ou "São Paulo" viram "SP". Se não for estado do Brasil, devolve ""."""
    t = " ".join(str(texto or "").split())
    if not t:
        return ""
    return t.upper() if t.upper() in UFS else next((s for s, n in UFS.items() if chave(n) == chave(t)), "")


def separa(texto, uf=""):
    """"Votorantim, SP", "Votorantim (São Paulo)" ou "Votorantim/SP" viram ("Votorantim", "SP")."""
    t = " ".join(str(texto or "").split())
    uf_norm = sigla_uf(uf) or " ".join(str(uf or "").split()).upper()
    m = re.fullmatch(r"(.+?)\s*(?:[,/(]|\s-|-\s|\s–)\s*([^,/()]+?)\)?", t) or re.fullmatch(r"(.+?) ([A-Z]{2})", t)
    if m:
        achado = sigla_uf(m[2])
        if achado:
            return m[1].strip(" ,"), uf_norm or achado
    return t, uf_norm


# ---------- a tabela de 1872 a 2010 ----------

def lista_de(texto, compostos=()):
    """"São João Batista, Matinha e Viana" vira três nomes. A sigla no fim, quando há, é o estado daquela época."""
    texto, _, uf = texto.partition(", ") if re.search(r", [A-Z]{2}$", texto) and texto.count(",") == 1 else (texto, "", "")
    for n in compostos:  # "Pontes e Lacerda" é uma cidade só
        texto = texto.replace(n, n.replace(" e ", " \0 "))
    return [x.replace("\0", "e").strip() for x in re.split(r", | e (?=[A-ZÀ-Ú])", texto) if x.strip()], uf


def fatos(historia, nome, compostos=()):
    """Lê a coluna "historia": o formato está explicado em ferramentas/lugares/monta_tabela.py."""
    r = []
    for parte in filter(None, historia.split(" | ")):
        duvida, parte = "(?)" in parte, parte.replace("(?)", "").strip()
        m = re.fullmatch(r"(\d{4})(?:-(\d{4}))?(?: (.+))?", parte)
        if m:
            como, _, sede = (m[3] or nome).partition("sede em ")
            como = re.sub(r", [A-Z]{2}$", "", como.strip(" ,")) or nome
            r.append({"tipo": "sede" if sede else "nome", "de": int(m[1]), "ate": int(m[2] or m[1]), "nome": como, "maes": lista_de(sede)[0] if sede else []})
        else:
            tipo, _, resto = parte.partition(" ")
            maes, uf = lista_de(resto, compostos)
            r.append({"tipo": tipo, "maes": maes, "uf": uf, "duvida": duvida})
    return r


@functools.lru_cache(maxsize=None)
def tabela():
    with open(TABELA / "municipios.csv", encoding="utf-8", newline="") as f:
        linhas = list(csv.DictReader(f))
    compostos = [r["nome"] for r in linhas if " e " in r["nome"]]
    todos = {r["codigo"]: {**r, "fatos": fatos(r["historia"], r["nome"], compostos)} for r in linhas}
    for m in todos.values():
        m["existe"] = bool(m["lat"])
    return todos


@functools.lru_cache(maxsize=None)
def vilas():
    """As vilas de hoje, que são sedes de distrito: {chave: [(código do município, nome, lat, lon)]}."""
    r = {}
    with open(TABELA / "distritos.csv", encoding="utf-8", newline="") as f:
        for v in csv.DictReader(f):
            r.setdefault(chave(v["nome"]), []).append((v["codigo"], v["nome"], v["lat"], v["lon"]))
    return r


@functools.lru_cache(maxsize=None)
def indice():
    """{chave do nome: [(código, "hoje" ou "antigo", nome, de, até)]}, com o nome de hoje primeiro."""
    r = {}
    for codigo, m in tabela().items():
        if m["existe"]:
            r.setdefault(chave(m["nome"]), []).append((codigo, "hoje", m["nome"], None, None))
        for f in m["fatos"]:
            if f["tipo"] == "nome" and (chave(f["nome"]) != chave(m["nome"]) or not m["existe"]):
                r.setdefault(chave(f["nome"]), []).append((codigo, "antigo", f["nome"], f["de"], f["ate"]))
    for l in r.values():
        l.sort(key=lambda x: x[1] != "hoje")
    return r


def acha(nome, uf=""):
    """Os lugares com esse nome: [{codigo, como, nome, de, ate}]. como é "hoje", "antigo" ou "vila"."""
    nome, uf = separa(nome, uf)
    for tentativa in (nome, re.sub(r"(?i)^(?:vil+a|cidade|freguesia|arraial|povoado|distrito|munic[ií]pio)(?: d[aeo]s?)? ", "", nome)):
        k = chave(tentativa)
        achados = [dict(zip(("codigo", "como", "nome", "de", "ate"), x)) for x in indice().get(k, [])]
        achados += [{"codigo": c, "como": "vila", "nome": n, "de": None, "ate": None, "lat": la, "lon": lo} for c, n, la, lo in vilas().get(k, [])
                    if k != chave(tabela()[c]["nome"])]
        if uf:
            achados = [a for a in achados if tabela()[a["codigo"]]["uf"] == uf] or [a for a in achados if uf in ERA_DE.get(tabela()[a["codigo"]]["uf"], ())]
        if achados:
            return achados
    return []


def mae(nome, filho, uf=""):
    """O município-mãe pelo nome da época. Procura no estado certo e, se não houver, no estado de que a terra era."""
    ufs = [uf] if uf else [filho["uf"], *ERA_DE.get(filho["uf"], ())]
    for u in ufs:
        nomes = [a for a in indice().get(chave(nome), []) if a[0] != filho["codigo"] and tabela()[a[0]]["uf"] == u]
        if nomes:
            return tabela()[nomes[0][0]]
    if uf and uf in ERA_DE.get(filho["uf"], ()):  # "Colinas de Goiás, GO" hoje é do Tocantins
        return mae(nome, filho)
    # erro de digitação da fonte ("Garanhus", "Carauaru"): vale o nome mais parecido do mesmo estado
    do_estado = {k: a[0] for k, l in indice().items() for a in l if tabela()[a[0]]["uf"] == ufs[0] and a[0] != filho["codigo"]}
    perto = difflib.get_close_matches(chave(nome), do_estado, 1, .87)
    return tabela()[do_estado[perto[0]]] if perto else None


def pela_tabela(m, ano):
    """Como estava o município naquele ano, só com a tabela. nivel: município, parte (de outro), ? (mudou nesse meio) ou nada."""
    fs, nomes = m["fatos"], [f for f in m["fatos"] if f["tipo"] in ("nome", "sede")]
    if not nomes:
        return {"nivel": "parte", "nome": m["nome"], "maes": fs[0]["maes"], "uf": fs[0]["uf"]} if fs else {"nivel": ""}
    for f in nomes:
        if f["de"] <= ano <= f["ate"]:
            return {"nivel": "parte" if f["tipo"] == "sede" else "município", "nome": f["nome"], "maes": f["maes"], "uf": ""}
    antes = [f for f in nomes if f["ate"] < ano]
    depois = [f for f in nomes if f["de"] > ano]
    i, j = (fs.index(antes[-1]) if antes else -1), (fs.index(depois[0]) if depois else len(fs))
    meio = [f for f in fs[i + 1:j] if f["tipo"] in ("de", "para")]
    if antes and not depois:
        if not meio:
            return {"nivel": "município", "nome": m["nome"], "maes": [], "uf": ""}
        some = next((c for c in CENSOS if c > antes[-1]["ate"]), HOJE)  # o primeiro censo em que ele já não aparece
        return {"nivel": "?" if ano < some else "parte", "nome": antes[-1]["nome"], "maes": meio[0]["maes"], "uf": meio[0]["uf"], "entre": (antes[-1]["ate"], some), "acabou": ano >= some}
    if antes and not meio:
        outro = depois[0]["nome"] if chave(depois[0]["nome"]) != chave(antes[-1]["nome"]) else ""
        return {"nivel": "município", "nome": antes[-1]["nome"], "outro": outro, "maes": [], "uf": ""}
    if not meio:  # sem mãe anotada: em 1872 já existia, ou o IBGE não sabe
        return {"nivel": "", "nome": depois[0]["nome"], "desde": depois[0]["de"]}
    censo = max((c for c in CENSOS if c < depois[0]["de"]), default=0)
    nivel = "?" if antes or ano > censo else "parte"
    return {"nivel": nivel, "nome": depois[0]["nome"], "maes": meio[-1]["maes"], "uf": meio[-1]["uf"], "entre": (antes[-1]["ate"] if antes else censo, depois[0]["de"])}


# ---------- o texto do IBGE, com distrito e dia ----------

def baixa(codigo, tempo=15):
    """O texto de um município: do que já foi guardado ou do IBGE. Devolve {} quando não deu."""
    arquivo = GUARDA / f"{codigo}.json"
    if arquivo.exists():
        return json.loads(arquivo.read_text("utf-8"))
    pedido = urllib.request.Request(API + codigo[:6], headers={"User-Agent": "lugar.py (Python)", "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(pedido, timeout=tempo) as r:
            b = r.read()
        dados = json.loads(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b)
    except (OSError, ValueError):
        return {}
    d = dados.get(codigo) or next(iter(dados.values()), {}) if isinstance(dados, dict) else {}
    d = {k: d.get(k) or "" for k in ("MUNICIPIO", "ESTADO", "FORMACAO_ADMINISTRATIVA", "HISTORICO")}
    if GUARDA.parent.is_dir() and any(d.values()):
        GUARDA.mkdir(exist_ok=True)
        arquivo.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")
    return d


def paragrafos(dados):
    """A formação administrativa, um fato por linha. Alguns municípios trazem isso dentro do histórico."""
    t = dados.get("FORMACAO_ADMINISTRATIVA") or ""
    if not t.strip():
        t = re.split(r"(?i)forma[çc][ãa]o administrativa\s*:?", dados.get("HISTORICO") or "")[-1]
    t = unicodedata.normalize("NFC", t).replace("\xad", "").replace("\r", "\n")
    juntas = []
    for linha in (" ".join(l.split()) for l in t.split("\n")):
        if linha and juntas and not re.search(r"[.:;]$", juntas[-1]) and re.match(r"[a-zà-ú0-9(]", linha):
            juntas[-1] += " " + linha
        elif linha:
            juntas.append(linha)
    return [f for l in juntas for f in re.split(r"(?<=[a-zà-ú0-9)])\. (?=(?:Foi (?:desmembrad|elevad)|Elevad[oa] |Pel[ao] (?:[Ll]ei|[Dd]ecreto|[Rr]esolução|[Aa]to) ))", l)]


DIA = r"\d{1,2}[ºo°]?\s*[-./]\s*(?:\d{1,2}|[IVXl1]+)\s*[-./]\s*(\d{4})\b"


def anos(frase):
    """Todos os anos de uma frase, sem confundir com número de lei."""
    r = [int(m[1]) for m in re.finditer(DIA, frase)]
    r += [int(m[1]) for m in re.finditer(r"\b(?:0[1-9]|[12]\d|3[01])(?:0[1-9]|1[0-2])-(\d{4})\b", frase)]  # "0112-1961" no lugar de "01-12-1961"
    r += [int(m[1]) for m in re.finditer(r"\b(?:0[1-9]|[12]\d|3[01])-(?:0[1-9]|1[0-2])(\d{4})\b", frase)]  # "26-061894"
    r += [int(m[1]) for m in re.finditer(r"(?i)\d{1,2}[ºo°]? de (?:%s) de (\d{4})\b" % "|".join(MESES), frase)]
    r += [int(m[1]) for m in re.finditer(r"(?i)\b(?:em|de|ano|período de|qüinqüênio|quinquênio)\s+(1[5-9]\d\d|20\d\d)\b", frase)]
    return [a for a in r if 1500 <= a <= HOJE]


# "da Constituição Estadual de 05-10-1989 ... pela Lei n.º 4.810, de 14-12-1995": quem cria o município é a lei
CONSTITUICAO = re.compile(r"(?i)\bconstituição\b[^,;.]{0,40}?\b(?:de|em)\s+(?:\d{1,2}[ºo°]?\s*[-./]\s*\d{1,2}\s*[-./]\s*)?\d{4}")


NOME = r"((?:[^,.;()]|\.(?=\S))+?)"
FIM = r"(?=\s*(?:[,.;()]|$|\s(?:pel[ao]s?|pala|por|em \d|ex-|sendo|com [aos]|sede|sob|e (?:o|os|a|as|anexad\w+|adquir\w+|sub\w+)|que|para|foi|é|figura|constitu\w+|instalad\w+|atual|mais tarde|depois)\b))"
LUGAR = r"(?i:(?:d[aeo]s?\s+)?(?:(?:novos?|antig[ao]s?|atual)\s+)?(?:munic[ií]pios?|vilas?|termos?|cidades?)?\s*(?:da antigas? vilas?\s*)?(?:d[aeo]s?\s+)?)"
MAE = re.compile(r"(?i:(subordinad)[oa]s?|desmembr[ad]*[oa]s?|pertencentes?|, no munic[ií]pio)\s+(?i:ao?s?|à|d[aeo]s?)?\s*" + LUGAR + r"(?=[A-ZÀ-Ú]|são |santa )" + NOME
                 + r"(?=\s*(?:[.;()]|$|,(?! [A-ZÀ-Ú][^,.]+(?:,| e ))|\s(?i:sede|constitu\w+|instalad\w+|pel[ao]|passou|depois|ex-)))")
QUEM = r"(?i:(munic[ií]pio|vila|cidade|distrito|freguesia))(?: e capital)?(?: d[aeo])? "
TROCAS = [re.compile(QUEM + NOME + r",? " + x + NOME + FIM) for x in (
    r"(?i:pass(?:ou|a)|volt(?:ou|a))(?: novamente| também)?(?: a)? (?i:denominar|chamar|designar)(?:-se)?(?: simplesmente| apenas| novamente| de)*:? ",
    r"(?i:tom(?:ou|aram)|receb(?:eu|e)) (?i:a denominação|o nome|o topônimo)(?: de)? ",
    r"(?:foi|é) (?i:renomead[oa]|alterad[oa])(?: como| para) ",
    r"teve (?:a |o |sua |seu )?(?i:denominação|grafia|nome|topônimo)(?: de)?(?: alterad[oa])?(?: de [^,.]+?)? para ",
    r"para ")]
MUNICIPIO = re.compile(r"(?i)\b(?:o munic[ií]pio|a vila)\b")


def limpa(nome):
    nome = re.sub(r"^(?:vila|munic[ií]pio|distrito)\s+(?:d[aeo]s?\s+)(?=[A-ZÀ-Ú])|^(?:d[aeo]s?|munic[ií]pio)\s+(?=[A-ZÀ-Ú])", "", nome.strip(" ,.'\"“”"), flags=re.I if nome[:1].islower() or nome.startswith("Munic") else 0)
    nome = nome.strip(" ,.'\"“”")
    return "" if nome.lower() in ("município", "municipio", "distrito", "vila") else nome[:1].upper() + nome[1:]


def trocas_de_nome(linhas, hoje):
    """[(linha, tipo, de, para)]: "o município de X passou a denominar-se Y" e as outras formas de dizer isso."""
    r = []
    for l in linhas:
        for i, rx in enumerate(TROCAS):
            if i < 4 or re.search(r"(?i)altera (?:a denominação|o topônimo|o nome) d", l):
                r += [(l, m[1].lower(), limpa(m[2]), limpa(m[3])) for m in rx.finditer(l)]
        m = re.match(NOME + r" para " + NOME + r",? (?:alterad[oa]|teve)", l)  # a lista "Alteração toponímica" do fim do texto
        if m:
            r.append((l, "topônimo", limpa(m[1]), limpa(m[2])))
        m = re.search(r"(?i:nome do município)(?: foi)? (?i:alterado) para " + NOME + FIM, l)
        if m:
            r.append((l, "município", hoje, limpa(m[1])))
        m = re.search(r"passando (?:o munic[ií]pio|a vila) a (?:denominar|chamar)-se " + NOME + FIM, l) or re.search(r"munic[ií]pio (?:aparece|é|passou a ser|passa a ser) grafado " + NOME + FIM, l)
        if m:
            r.append((l, "município", hoje, limpa(m[1])))
        m = re.search(r"(?i:denominação alterada) de " + NOME + " para " + NOME + FIM, l)
        if m:
            r.append((l, "município", limpa(m[1]), limpa(m[2])))
    return [x for x in r if x[2] and x[3]]


def eventos(linhas, hoje):
    """O que aconteceu com o lugar: [{ano, tipo, nome, mae, frase}]. tipo: distrito, município, nome, figura, extinto."""
    trocas, meus, r = trocas_de_nome(linhas, hoje), {chave(hoje)}, []
    for l in linhas:  # os nomes que o próprio lugar já teve
        m = re.match(r"(?:Elevad[oa]|Distrito|Freguesia|Par[óo]quia|Capela|Povoa\w+)\b.{0,90}?(?i:denominação)(?: de)? " + NOME + FIM, l)
        if m:
            meus.add(chave(limpa(m[1])))
    for _ in range(5):
        meus |= {chave(a) for _, _, a, b in trocas if chave(b) in meus} | {chave(b) for _, q, a, b in trocas if chave(a) in meus and q in ("município", "vila", "cidade")}
    for l in linhas:
        lei, _, instalado = re.sub(r"(?i)\b(instalad[oa])\b", r"\0", l, count=1).partition("\0")
        instalado = (anos(instalado[:40]) or [None])[0]
        ano = min(anos(CONSTITUICAO.sub("", lei)) or anos(lei) or [instalado or 0])  # sem o dia da lei, vale o da instalação
        if not ano:
            continue
        nome = re.search(r"(?i:(?:com ?a?|\ba) denominação)(?: de)? " + NOME + FIM, l)
        nome, de = limpa(nome[1]) if nome else "", sorted(MAE.finditer(l), key=lambda m: not m[1])
        de = limpa(de[0][2]) if de else ""
        cria = re.match(r"(Distrito|Freguesia|Par[óo]quia|Capela|Povoa\w+)\b.{0,60}?(?:criad[oa]|denominação)|Tornou-se [Dd]istrito|.{0,60}foi criado o [Dd]istrito", l)
        sobe = re.match(r"(?:.{0,140}?\b(?:é|foi) )?(?:desmembrad[oa] e )?[Ee]lev(?:ad[oa]|ou-se)(?: novamente)? (?:[àáa] )?(?:(?:categoria|condição)(?: de| e)? )?([\wíéê]+)", l)
        if sobe and not re.match(r"Elev|Foi (?:desmembrad[oa] e )?elev", l):  # "Pela lei X, Fulano foi elevado": só vale se Fulano for o lugar
            quem = re.search(r"(?:^|, )(?:o distrito de |o povoado de )?" + NOME + r" (?:é|foi) elevado", l)
            nome = limpa(quem[1]) if quem and chave(limpa(quem[1])) in meus else ""
            sobe = sobe if nome else None
        volta = re.search(r"(?i)(?:é|foi) (?:restabelecido|restaurado|recriado) o munic[ií]pio(?: d[aeo] " + NOME + r")?(?:,| com|\.|$)|o munic[ií]pio (?:é|foi) (?:restabelecido|restaurado)", l)
        if sobe:
            grau, saiu = sobe[1].lower(), re.search(r"(?i)desmembrad", l)
            so_distrito = grau.startswith("distr") and not re.match(r" e (?:de )?munic", l[sobe.end():])
            nivel = "distrito" if so_distrito or grau.startswith("vila") and ano >= 1938 and not saiu else "município"  # desde 1938, vila é sede de distrito
            r.append({"ano": ano, "tipo": nivel, "nome": nome, "mae": de, "frase": l, "instalado": instalado})
        elif volta and (not volta[1] or chave(limpa(volta[1])) in meus):
            r.append({"ano": ano, "tipo": "município", "nome": "", "mae": de, "frase": l, "instalado": instalado})
        elif cria:
            r.append({"ano": ano, "tipo": "distrito", "nome": nome, "mae": de, "frase": l, "igreja": (cria[1] or "")[:4] in ("Freg", "Paró", "Paro")})
        fim = re.search(r"(?i:extint[oa]|suprimid[oa]|extinguiu)(?: a| o)?\s*(?:(munic[ií]pio|vila)(?: d[aeo] " + NOME + r")?(?=,| sendo| e | \())?.*?(?i:anexad[oa]|incorporad[oa]|anexá-lo|anexa-lo|anexando seu território) (?:ao?|à) " + LUGAR + NOME + FIM, l)
        if fim:
            antes = l[:fim.start()]
            dono = fim[2] or (re.findall(r"(?:munic[ií]pio|vila) d[aeo] " + NOME + r" (?:é|foi)? ?$", antes) or [""])[-1]
            distrito = re.search(r"distritos?\b[^,]*$", antes) or re.match(r"(?i)extint\w+ os? distritos?", l[fim.start():])
            if not distrito and (fim[1] or MUNICIPIO.search(antes)) and (not dono or chave(limpa(dono)) in meus):
                r.append({"ano": ano, "tipo": "extinto", "nome": "", "mae": limpa(fim[3]), "frase": l})
        elif re.search(r"(?i)anulad[oa] a criação do munic[ií]pio", l):
            r.append({"ano": ano, "tipo": "extinto", "nome": "", "mae": "", "frase": l})
        for m in re.finditer(r"distrito de " + NOME + r",? (?:já denominado .+? )?(?i:figura|permanece|aparece|é transferido|foi transferido|deixa de pertencer|passou a pertencer|é desmembrado)(?:.{0,90}?(?:para o|para ser anexado ao|e anexado ao|ao|no)) (?:novo )?" + LUGAR + NOME + FIM, l):
            if chave(limpa(m[1])) in meus and limpa(m[2]):
                r.append({"ano": min(anos(l)), "tipo": "figura", "nome": limpa(m[1]), "mae": limpa(m[2]), "frase": l})
        r += [{"ano": ano, "tipo": "nome", "nome": b, "de_que": q, "mae": "", "frase": l} for frase, q, a, b in trocas if frase is l and chave(a) in meus and chave(b) in meus]
    ordem = {"nome": 1, "figura": 2}
    return [e for _, e in sorted(enumerate(r), key=lambda x: (x[1]["ano"], ordem.get(x[1]["tipo"], 0), x[0]))]


def pelo_texto(evs, ano, hoje):
    """Como estava o lugar naquele ano, pelo texto do IBGE. O fato do próprio ano já conta."""
    est = {"nivel": "", "nome": hoje, "mae": "", "desde": None, "frases": []}
    for e in evs:
        if e["ano"] > ano:
            break
        if e["tipo"] == "nome":
            if est["nivel"] == "município" and e.get("de_que") in ("distrito", "freguesia"):
                continue  # mudou o nome de um distrito, não o do município
            est["nome"] = e["nome"]
        elif e["tipo"] == "extinto":
            est.update(nivel="distrito", mae=e["mae"] or est["mae"], desde=e["ano"])
        elif e["tipo"] == "figura":
            if est["nivel"] != "município":
                est.update(nivel="distrito", mae=e["mae"], nome=e["nome"], desde=est["desde"] or e["ano"])
        elif e["tipo"] == "município":
            est.update(nivel="município", nome=e["nome"] or est["nome"], desde=e["ano"] if est["nivel"] != "município" else est["desde"], mae=e["mae"] or est["mae"])
        elif est["nivel"] != "município":  # a sede de um município também é distrito: criar o distrito não rebaixa ninguém
            est.update(nivel="distrito", nome=e["nome"] or est["nome"], mae=e["mae"] or est["mae"], desde=e["ano"])
        est["frases"].append(e)
    if not est["nivel"]:
        prox = next((e for e in evs if e["ano"] > ano and e["mae"]), None)
        nasce = next((e for e in evs if e["ano"] > ano and e["tipo"] in ("distrito", "município", "figura")), None)
        est.update(mae=prox["mae"] if prox else "", antes_de=nasce["ano"] if nasce else None, nome=(nasce or {}).get("nome") or hoje, frases=[nasce] if nasce else [])
    if est["nivel"] == "distrito" and not est["mae"]:
        est["mae"] = next((e["mae"] for e in evs if e["ano"] > ano and e["mae"]), "")
    est["depois"] = next((e for e in evs if e["ano"] > ano and e["tipo"] in ("município", "nome")), None)
    est["no_ano"] = [e for e in evs if e["ano"] == ano and e["tipo"] != "figura"]
    return est


def do_distrito(linhas, nome, municipio):
    """Os fatos de um distrito, tirados do texto do município a que ele pertence hoje."""
    trocas, meus, r = [x for x in trocas_de_nome(linhas, municipio) if x[1] in ("distrito", "topônimo", "freguesia")], {chave(nome)}, []
    ex = [(limpa(m[1]), limpa(m[2])) for l in linhas for m in re.finditer(r"(?:[:,] | e |^)" + NOME + r" \(ex[- ]+" + NOME + r"\)", l)]
    for _ in range(5):
        meus |= {chave(a) for _, _, a, b in trocas if chave(b) in meus} | {chave(a) for b, a in ex if chave(b) in meus}
    for l in linhas:
        ano = min(anos(l) or [0])
        if not ano:
            continue
        m = re.search(r"(?i)criad[oa]s? (?:novamente )?os? distritos? de (.+?)(?: com terras?[^,.]*| \(ex[^)]*\))?,? (?:e|é|ambos.*? e) anexad[oa]s? (?:ao?|à) " + LUGAR + NOME + FIM, l)
        if m:
            r += [{"ano": ano, "tipo": "distrito", "nome": n, "mae": limpa(m[2]), "frase": l} for n in re.split(r", | e ", m[1]) if chave(n) in meus]
        m = re.search(r"(?i)adquiriu (?:novamente )?d[oa] " + LUGAR + NOME + r" os? distritos? de ([^.;]+)", l)
        if m and any(chave(n) in meus for n in re.split(r", | e ", m[2])):
            r += [{"ano": 1, "tipo": "figura", "nome": nome, "mae": limpa(m[1]), "frase": l}, {"ano": ano, "tipo": "figura", "nome": nome, "mae": municipio, "frase": l}]
        m = re.search(r"constitu[ií]d[oa] (?:de|por|do) (?:\w+ )?distritos?:? (.+)", l)
        achado = m and next((n for n in re.split(r", | e ", re.sub(r" \(ex[^)]*\)|\.$", "", m[1])) if chave(n) in meus), "")
        if achado:
            r.append({"ano": ano, "tipo": "figura", "nome": achado, "mae": municipio, "frase": l})
        r += [{"ano": ano, "tipo": "nome", "nome": b, "mae": "", "frase": l} for frase, _, a, b in trocas if frase is l and chave(a) in meus and chave(b) in meus]
    ordem = {"nome": 1, "figura": 2}
    return [e for _, e in sorted(enumerate(r), key=lambda x: (x[1]["ano"], ordem.get(x[1]["tipo"], 0), x[0]))]


# ---------- juntar as duas fontes ----------

def nomes_de(texto):
    """"Bonfim e Pará" são dois municípios; "Passa e Fica" é um só."""
    return [texto] if chave(texto) in indice() else lista_de(texto)[0]


def estado(codigo, ano, textos, vila=""):
    """Como estava o lugar naquele ano. textos: função que dá as linhas do IBGE de um município, ou lista vazia."""
    m, linhas = tabela()[codigo], textos(codigo)
    if vila:
        evs = do_distrito(linhas, vila, m["nome"])
        x = pelo_texto(evs, ano, vila) if evs else {"nivel": "", "nome": vila, "mae": m["nome"], "desde": None, "frases": [], "no_ano": [], "depois": None}
        maes = nomes_de(x["mae"] or m["nome"])
        return {"codigo": codigo, "hoje": vila, "uf": m["uf"], "nivel": x["nivel"] or "parte", "nomes": [x["nome"]], "maes": maes, "mae_uf": "", "aviso": "", **{k: x.get(k) for k in ("desde", "antes_de", "depois", "frases", "no_ano")}}
    evs, tab = eventos(linhas, m["nome"]), pela_tabela(m, ano)
    x, r = pelo_texto(evs, ano, m["nome"]) if evs else None, {"codigo": codigo, "hoje": m["nome"], "uf": m["uf"], "aviso": "", "mae_uf": ""}
    # Conferência do leitor: a história tem que acabar em município, com o nome de hoje. Não acabou? Faltou um fato, ou o IBGE pôs ali o texto de outra cidade
    fim = pelo_texto(evs, HOJE, m["nome"])
    inteiro, nome_certo = fim["nivel"] == "município", chave(fim["nome"]) == chave(m["nome"])
    sabe = tab["nivel"] in ("município", "parte")
    if x and (x["nivel"] or x["mae"]) and (inteiro or not sabe or (tab["nivel"] == "município") == (x["nivel"] == "município")):
        r.update({k: x.get(k) for k in ("nivel", "desde", "antes_de", "depois", "frases", "no_ano")}, maes=nomes_de(x["mae"]) if x["mae"] else [], nomes=[x["nome"]])
        r["nivel"] = r["nivel"] or "parte"
        if r["nivel"] != "município" and not r["maes"]:
            r["maes"], r["mae_uf"] = tab.get("maes", []), tab.get("uf", "")
        if sabe and (tab["nivel"] == "município") != (r["nivel"] == "município") and abs((r["desde"] or r["antes_de"] or 0) - ano) > 2:
            de = f"parte de {' e '.join(tab['maes'])}" if tab["maes"] else "parte de outro"
            r["aviso"] = f"o texto do IBGE diz {'município' if r['nivel'] == 'município' else 'distrito'}, e a tabela dos censos diz {'município' if tab['nivel'] == 'município' else de}: procure dos dois jeitos"
        if tab["nivel"] == "município" and r["nivel"] == "município" and chave(x["nome"]) not in (chave(tab["nome"]), chave(tab.get("outro"))):
            r["nomes"] = [tab["nome"], tab.get("outro") or "", x["nome"] if nome_certo else ""]  # o nome que o censo usava vem primeiro
    else:
        r.update(nivel=tab["nivel"] or ("município" if ano >= (tab.get("desde") or 9999) else ""), nomes=[tab.get("nome") or m["nome"], tab.get("outro") or ""], maes=tab.get("maes", []), mae_uf=tab.get("uf", ""),
                 desde=None, antes_de=None, entre=tab.get("entre"), acabou=tab.get("acabou"), depois=None, frases=[], no_ano=[])
    r["nomes"] = [n for i, n in enumerate(r["nomes"]) if n and chave(n) not in map(chave, r["nomes"][:i])]
    return r


def sobe(codigo, ano, textos, vila=""):
    """Do lugar até o município que valia naquele ano: [estado do lugar, estado da mãe, estado da avó...]."""
    passos, vistos = [], set()
    while len(passos) < 6:
        e = estado(codigo, ano, textos, vila)
        passos.append(e)
        vistos.add("" if vila else codigo)
        if e["nivel"] == "município" or not e["maes"]:
            break
        filho = tabela()[codigo]
        achadas = [x for x in (filho if vila and chave(n) == chave(filho["nome"]) else mae(n, filho, e["mae_uf"]) for n in e["maes"]) if x]
        vila = ""
        if not achadas or achadas[0]["codigo"] in vistos:
            break
        codigo = achadas[0]["codigo"]
    return passos


def saiu_daqui(codigo):
    """Os municípios que nasceram da terra deste: os papéis deles de antes estão aqui."""
    m, r = tabela()[codigo], []
    for x in tabela().values():
        if x["codigo"] == codigo or x["uf"] != m["uf"] and m["uf"] not in ERA_DE.get(x["uf"], ()):
            continue
        fs = x["fatos"]
        for i, f in enumerate(fs):
            if f["tipo"] == "de" and any((d := mae(n, x, f["uf"])) and d["codigo"] == codigo for n in f["maes"]):
                r.append((next((g["de"] for g in fs[i:] if g["tipo"] == "nome"), HOJE), x["nome"]))
                break
    return sorted(r)


# ---------- o que a pessoa lê ----------

def e_lista(nomes):
    nomes = [n for n in nomes if n]
    return " e ".join([", ".join(nomes[:-1]), nomes[-1]] if len(nomes) > 1 else nomes)


def diz(e, ano):
    """Um estado em uma frase."""
    nome, outros = e["nomes"][0], [n for n in e["nomes"][1:]]
    chama = "" if chave(nome) == chave(e["hoje"]) and not outros else f", com o nome de {' ou '.join([nome, *outros])}"
    maes = e_lista(e["maes"])
    if e["nivel"] == "município":
        return f"já era município{f' desde {e_desde}' if (e_desde := e.get('desde')) else ''}{chama}."
    if e["nivel"] == "distrito":
        futuro = e.get("depois")
        vira = f" Só virou município em {futuro['ano']}." if futuro and futuro["tipo"] == "município" else ""
        return f"era distrito{f' de {maes}' if maes else ''}{chama}.{vira}"
    if e["nivel"] == "?":
        return f"mudou de situação entre {e['entre'][0]} e {e['entre'][1]}: pode ter sido município ou parte de {maes}."
    if e.get("acabou"):
        return f"já não era município. Era parte de {maes}."
    if maes:
        quando = f": isso só veio em {e['antes_de']}" if e.get("antes_de") else ""
        return f"ainda não era distrito nem município{quando}. A terra era de {maes}." if e.get("antes_de") or not e.get("entre") else f"ainda não era município. Era parte de {maes}."
    return "o IBGE não conta a quem pertencia nessa época."


def onde(passos, ano):
    """Onde procurar um papel daquele ano, e que nomes pôr no campo do lugar."""
    base, topo = passos[0], passos[-1]
    sede = topo["nomes"][0] if topo["nivel"] == "município" or topo is not base else e_lista(topo["maes"]) or topo["nomes"][0]
    if topo["nivel"] != "município" and topo["maes"]:
        sede = e_lista(topo["maes"])
    distritos = [e["nomes"][0] for e in passos if e["nivel"] == "distrito"]
    igreja = next((f["ano"] for f in base.get("frases") or [] if f and f.get("igreja") and f["ano"] <= ano), None)
    r = []
    if ano >= CIVIL:
        talvez = f"em {base['nomes'][0]}, se já era município, ou " if base["nivel"] == "?" else ""
        r.append(("Cartório", f"o do distrito de {e_lista(distritos)}, se já tinha, e o da sede, em {sede}" if distritos else f"{talvez}em {sede}"))
    else:
        r.append(("Cartório", f"o registro civil só vale no país todo desde {CIVIL}. Poucas cidades têm livro antes disso"))
    r.append(("Igreja", f"a paróquia do lugar, que já existia em {igreja}" if igreja else f"a paróquia do lugar, se já havia, ou a de {sede}"))
    r.append(("Inventário e escritura", f"{sede}, ou a sede da comarca daquele ano"))
    nomes = [n for e in reversed(passos) for n in (*e["nomes"], e["hoje"])]
    nomes += [n for e in passos if e["nivel"] != "município" or ano - (e.get("desde") or 0) <= 2 for n in e["maes"]]
    r.append(("Nomes para pôr no campo do lugar", ", ".join(n for i, n in enumerate(nomes) if chave(n) not in map(chave, nomes[:i]))))
    return r


def link(m):
    s = unicodedata.normalize("NFD", m["nome"].lower())
    return SITE.format(uf=m["uf"].lower(), nome=re.sub(r"[^a-z0-9]+", "-", "".join(c for c in s if not unicodedata.combining(c)).replace("'", "")).strip("-"))


def conta_ano(a, ano, textos):
    passos, m = sobe(a["codigo"], ano, textos, a["nome"] if a["como"] == "vila" else ""), tabela()[a["codigo"]]
    r = [f"{a['nome'] if a['como'] == 'vila' else m['nome']} ({m['uf']}) em {ano}: {diz(passos[0], ano)}"]
    r += [f"  {e['hoje']} em {ano}: {diz(e, ano)}" for e in passos[1:]]
    r += ["  Mudou nesse mesmo ano: procure como era antes e como ficou depois."] if passos[0].get("no_ano") else []
    r += [f"  Atenção, em {e['hoje']}: {e['aviso']}." for e in passos if e["aviso"]]
    r += ["", f"Onde procurar um papel de {ano}"] + [f"  {k}: {v}." for k, v in onde(passos, ano)]
    provas = [(e, f) for i, e in enumerate(passos) for f in [x for x in e.get("frases") or [] if x and x["tipo"] != "figura" or i][-1 if i else -2:] if f]
    if provas:
        r += ["", "O que o IBGE escreve"] + [f"  Sobre {e['hoje']}: \"{f['frase'][:240]}{'...' if len(f['frase']) > 240 else ''}\"" for e, f in provas]
    return r


def conta_tudo(a, textos):
    m = tabela()[a["codigo"]]
    linhas = textos(a["codigo"])
    evs = do_distrito(linhas, a["nome"], m["nome"]) if a["como"] == "vila" else eventos(linhas, m["nome"])
    r, visto = [f"{a['nome']}, distrito de {m['nome']} ({m['uf']})" if a["como"] == "vila" else f"{m['nome']} ({m['uf']})"], None
    for e in evs:
        o = {"distrito": f"vira distrito{f' de {e_mae}' if (e_mae := e['mae']) else ''}, com o nome de {e['nome']}", "município": f"vira município{', com o nome de ' + e['nome'] if e['nome'] else ''}{'. Saiu de ' + e['mae'] if e['mae'] else ''}",
             "nome": f"passa a se chamar {e['nome']}", "extinto": f"deixa de ser município{' e vai para ' + e['mae'] if e['mae'] else ''}", "figura": f"aparece como distrito de {e['mae']}"}[e["tipo"]]
        if e["tipo"] == "município" and visto == "município":
            o = f"passa a cidade{', com o nome de ' + e['nome'] if e['nome'] else ''}"
        if e["tipo"] == "figura" and (visto or e["ano"] < 2):
            continue
        visto = e["tipo"] if e["tipo"] != "nome" else visto
        r.append(f"  {e['ano']}  {o}")
    if a["como"] != "vila":
        nomes = [f"{f['de']}{'' if f['de'] == f['ate'] else ' a ' + str(f['ate'])} {f['nome']}" + (f" (sede em {e_lista(f['maes'])})" if f["maes"] else "") for f in m["fatos"] if f["tipo"] in ("nome", "sede")]
        maes = [e_lista(f["maes"]) for f in m["fatos"] if f["tipo"] == "de"]
        r += ["  Nos censos: " + "; ".join(nomes)] if nomes else []
        r += ["  Saiu de: " + "; ".join(dict.fromkeys(maes))] if maes else []
        filhos = saiu_daqui(a["codigo"])
        r += ["  Saíram daqui, e os papéis de antes podem estar aqui: " + ", ".join(f"{n} (até {q})" for q, n in filhos)] if filhos else []
    return r


def apresenta(x):
    """Um lugar achado pelo nome, em uma linha."""
    m = tabela()[x["codigo"]]
    if x["como"] == "vila":
        return f"{x['nome']}, vila de {m['nome']} ({m['uf']})"
    if x["como"] == "hoje":
        return f"{m['nome']} ({m['uf']})"
    quando = f"em {x['de']}" if x["de"] == x["ate"] else f"de {x['de']} a {x['ate']}"
    return f"{x['nome']} é nome antigo de {m['nome']} ({m['uf']}), {quando}" if m["existe"] else f"{x['nome']} ({m['uf']}) foi município e acabou: aparece {quando}"


def escolhe(achados):
    """O que contar por inteiro e o que só citar. Município de hoje ganha de vila e de nome antigo; homônimos demais viram lista."""
    unicos = list({(x["codigo"], x["nome"] if x["como"] == "vila" else ""): x for x in reversed(achados)}.values())[::-1]
    hoje = [x for x in unicos if x["como"] == "hoje"]
    if len(hoje) == 1:
        return hoje, [x for x in unicos if x is not hoje[0]]
    return (unicos, []) if len(unicos) <= 3 and not hoje else ([], unicos)


def sem_achar(nome, uf):
    nome, uf = separa(nome, uf)
    estado_nome = UFS.get(uf, "")
    nomes = {chave(m["nome"]): f"{m['nome']} ({m['uf']})" for m in tabela().values() if not uf or m["uf"] == uf}
    perto = [nomes[k] for k in difflib.get_close_matches(chave(nome), nomes, 4, .8)]
    return [f"Não achei \"{nome}\"{' em ' + uf if uf else ''} entre os municípios, as vilas e os nomes antigos de município."] + \
        ([f"  Nome parecido: {', '.join(perto)}."] if perto else []) + \
        ["  Pode ser povoado, fazenda ou nome antigo de distrito, que a tabela não tem. Descubra a cidade de hoje e rode de novo com ela:",
         f"  procure na internet \"{nome}\" com a palavra município{' e ' + estado_nome if estado_nome else ' e o estado'}, e confira no texto do IBGE se o nome antigo está lá."]


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("lugar", help='cidade, vila ou nome antigo, de preferência com o estado: "Votorantim, SP"')
    a.add_argument("--uf", default="", help="sigla ou nome do estado")
    a.add_argument("--ano", type=int, nargs="+", help="ano do papel, ou mais de um")
    a.add_argument("--so-tabela", action="store_true", help="não acessa a internet")
    a.add_argument("--texto", action="store_true", help="mostra o texto do IBGE inteiro")
    o = a.parse_args(argv)
    if o.uf and not sigla_uf(o.uf):
        a.error(f"estado desconhecido: {o.uf}. Use a sigla (como SP ou MG) ou o nome do estado")
    if o.ano and not all(1500 <= x <= HOJE for x in o.ano):
        a.error(f"o ano tem que estar entre 1500 e {HOJE}")
    achados = acha(o.lugar, o.uf)
    if not achados:
        sys.exit("\n".join(sem_achar(o.lugar, o.uf)))
    mostra, resto = escolhe(achados)
    if not mostra:
        print(f"{len(resto)} lugares com esse nome. Rode de novo com o estado, ou com o nome de hoje:")
    falhou = []

    @functools.lru_cache(maxsize=None)
    def textos(codigo):
        if o.so_tabela or not tabela()[codigo]["existe"]:
            return ()
        d = baixa(codigo)
        if not d:
            falhou.append(codigo)
        return tuple(paragrafos(d)) if d else ()

    for x in mostra:
        m = tabela()[x["codigo"]]
        if x["como"] == "antigo":
            print(apresenta(x) + ".")
        print("\n".join(l for ano in o.ano or [] for l in (*conta_ano(x, ano, textos), "")) if o.ano else "\n".join(conta_tudo(x, textos)))
        if o.texto:
            print("\n".join(textos(x["codigo"])) or "O IBGE não tem o texto deste município.")
        print(f"Fonte: IBGE. Confira em {link(m) if m['existe'] else PDF}\n")
    if mostra and resto:
        print("Há outro lugar com esse nome:" if len(resto) == 1 else "Há outros lugares com esse nome:")
    print("".join(f"  {apresenta(x)}\n" for x in resto), end="")
    if falhou:
        print("Sem resposta do IBGE agora: o que está acima veio só da tabela de 1872 a 2010, que não tem os distritos nem o dia da mudança.")


if __name__ == "__main__":
    for saida in (sys.stdout, sys.stderr):  # o Windows usa outra letra por padrão, e o acento quebra
        if hasattr(saida, "reconfigure"):
            saida.reconfigure(encoding="utf-8", errors="replace")
    main()
