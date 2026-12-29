"""Junta tudo o que há em minha-familia/ para o site: a árvore, a lista de nomes, os papéis e o diário de buscas.

Só lê, nunca muda um arquivo. Quem cuida de gente viva é o mesmo código da árvore em HTML (monta.py): dela entram o nome
e o sexo, e na versão sem os vivos nem isso. Quem está só na lista de nomes e pode estar vivo fica de fora.
"""
import datetime
import json
import os
import re
import sys
import urllib.parse
from pathlib import Path

AQUI = Path(__file__).resolve().parent
FERRAMENTAS = AQUI.parent
for pasta in (FERRAMENTAS / "arvore", FERRAMENTAS):
    if str(pasta) not in sys.path:
        sys.path.insert(0, str(pasta))
import arquivos  # noqa: E402
import buscas  # noqa: E402
import faltam  # noqa: E402
import lugar  # noqa: E402
import monta  # noqa: E402
import nomes  # noqa: E402

UFS = dict(zip("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split(),
               ("Acre|Alagoas|Amapá|Amazonas|Bahia|Ceará|Distrito Federal|Espírito Santo|Goiás|Maranhão|Mato Grosso|Mato Grosso do Sul|Minas Gerais|Pará|Paraíba|"
                "Paraná|Pernambuco|Piauí|Rio de Janeiro|Rio Grande do Norte|Rio Grande do Sul|Rondônia|Roraima|Santa Catarina|São Paulo|Sergipe|Tocantins").split("|")))
NA_TELA = {".jpg", ".jpeg", ".png", ".webp", ".gif"}  # as imagens que o navegador abre
TEXTO_MAXIMO = 20000  # letras de cada transcrição
DE_VIVOS = nomes.HOJE - nomes.VIVO  # papel até este ano não é de ninguém que ainda esteja vivo


def enxuga(d):
    """Sem os campos vazios: o arquivo fica menor e o código da página, mais simples."""
    return {k: v for k, v in d.items() if v not in (None, "", [], {}, False)}


# ---------- a árvore ----------

def le_arvore(casa, sem_vivos, hoje):
    """(o que a página da árvore leva dentro, a própria página, avisos). Sem árvore ainda, devolve ({}, "", [])."""
    dados = casa / "arvore" / "dados"
    if not (dados / "pessoas.json").is_file():
        return {}, "", []
    pagina, avisos, _ = monta.monta(dados, casa / "arvore" / "fotos", sem_vivos, hoje)
    dentro = re.search(r'<script type="application/json" id="dados">(.*?)</script>', pagina, re.S)
    return json.loads(dentro[1]), pagina, avisos


def gente_viva(pacote):
    """({nome: sexo} de quem está vivo, {nomes de quem já morreu}), com irmãos, tios e sobrinhos."""
    vivos, mortos = {}, set()

    def anota(x):
        if x.get("vivo"):
            vivos[x["nome"]] = x.get("sexo")
        else:
            mortos.update([x["nome"], *x.get("outros_nomes", [])])
        for campo in ("irmaos", "pares", "irmaos_e_filhos", "conjuge", "filhos"):
            for y in x.get(campo) or []:
                anota(y)
    for p in pacote.get("pessoas", []):
        anota(p)
    return vivos, mortos


# ---------- lugares ----------

class Lugares:
    """Os lugares do site. Vale primeiro o ponto que a família marcou; depois o do município; por fim, o meio do estado ou do país."""

    def __init__(self, da_arvore=()):
        self.todos, self.por_nome = {}, {}
        for x in da_arvore:
            self.todos[x["slug"]] = {**enxuga({k: x.get(k) for k in ("slug", "nome", "regiao", "lat", "lon", "nota")}), "aprox": "aproximad" in str(x.get("nota") or "").lower()}
            self.por_nome.setdefault(nomes.limpo(x["nome"]), []).append(x["slug"])
        self.meios = self._meios()

    @staticmethod
    def _meios():
        """O centro dos estados e dos países, que já vem no desenho do mapa."""
        texto = (FERRAMENTAS / "arvore" / "js" / "1a-geo.js").read_text("utf-8")
        return {nomes.limpo(n): (n, lon, lat) for n, lon, lat, _ in json.loads(re.search(r"nomes: (\[\[.*?\]\])", texto)[1])}

    def acha(self, texto):
        """"Campinas, SP" vira o apelido do lugar no site. Lugar novo entra na lista, com ponto no mapa se der."""
        texto = " ".join(str(texto or "").split())
        partes, slug = [p.strip(" ()") for p in re.split(r"[,/(]|\s-\s", texto) if p.strip(" ()")], arquivos.apelido(texto)
        if not partes or not slug:  # vazio, ou só uma vírgula ou interrogação
            return ""
        regiao = UFS.get(partes[-1].upper(), partes[-1]) if len(partes) > 1 else ""
        iguais = [s for s in self.por_nome.get(nomes.limpo(partes[0]), []) if not regiao or nomes.limpo(self.todos[s].get("regiao", "")) in ("", nomes.limpo(regiao))]
        if iguais:
            return iguais[0]
        self.todos[slug] = enxuga({"slug": slug, "nome": partes[0], "regiao": regiao, **self._ponto(texto, regiao or partes[0])})
        self.por_nome.setdefault(nomes.limpo(partes[0]), []).append(slug)
        return slug

    def _ponto(self, texto, regiao):
        mostra, _ = lugar.escolhe(lugar.acha(texto))
        m = lugar.tabela()[mostra[0]["codigo"]] if len(mostra) == 1 else {}
        if m.get("lat"):
            return {"lat": float(mostra[0].get("lat") or m["lat"]), "lon": float(mostra[0].get("lon") or m["lon"]), "regiao": UFS.get(m["uf"], m["uf"])}
        meio = self.meios.get(nomes.limpo(regiao))
        return {"lat": meio[2], "lon": meio[1], "aprox": True} if meio else {}


# ---------- pessoas ----------

def ano_de(texto):
    """O mesmo de nomes.py, que também entende "c1850", tudo junto."""
    return nomes.ano_de(re.sub(r"(?i)\bc(?=\d{4})", "c. ", str(texto or "")))


def ultimo_ano(texto):
    """O último ano em que a pessoa pode ter nascido: "entre 1900 e 1950" vale 1950, para não tomar por falecido quem pode estar vivo."""
    return ano_de(re.sub(r"(?i)\d{4}\s*(?:-|–|/|a|e|ou|até)\s*(?:\d\d?/)*(?:c\.?\s*)?(?=\d{4})", "", texto))


def e_a_mesma(a, b):
    """A mesma pessoa em duas listas? "c1870" e "1870" valem como o mesmo ano."""
    if nomes.mesma(a, b):
        return True
    na, nb = ano_de(a["nasceu"]), ano_de(b["nasceu"])
    separa = a["pais"] and b["pais"] and nomes.limpo(a["pais"]) != nomes.limpo(b["pais"]) or "posição" in a["onde"] and "posição" in b["onde"]
    return not separa and nomes.limpo(a["nome"]) == nomes.limpo(b["nome"]) and (a["tipo"] == "não é") == (b["tipo"] == "não é") and bool(na and nb and abs(na - nb) <= 3)


def quando(texto):
    """"c. 1850" vira {"ano": 1850, "texto": "cerca de 1850"}. Sem ano, fica o que está escrito."""
    ano = ano_de(texto)
    cerca = re.match(r"\s*c|.*(?:cerca|volta|\?)", texto, re.I)
    return enxuga({"ano": ano, "texto": texto if not ano or re.search(r"antes|depois|\d/\d", texto) else f"{'cerca de ' if cerca else ''}{ano}"})


def todos_os_nomes(casa, sem_vivos):
    """(linhas, nomes que ficaram de fora porque a pessoa pode estar viva). É a conta de "nomes.py montar", sem gravar nada."""
    lista, vivas, por_nome = [], [], {}
    for x in [] if sem_vivos else nomes.ler(casa / "nomes.csv"):
        if nomes.pode_estar_viva(ultimo_ano(x["nasceu"]), x["morreu"]):
            vivas.append(x["nome"])
            continue
        lista.append(x)
        por_nome.setdefault(nomes.limpo(x["nome"]), []).append(x)
    if (casa / "arvore" / "dados" / "pessoas.json").is_file():
        for nova in nomes.da_arvore(casa / "arvore" / "dados")[0]:
            mesmas = por_nome.setdefault(nomes.limpo(nova["nome"]), [])
            igual = next((x for x in mesmas if e_a_mesma(x, nova)), None)
            if igual:
                nomes.completar(igual, nova)
                igual["onde"] = nova["onde"] or igual["onde"]
            else:
                lista.append(nova)
                mesmas.append(nova)
    return lista, vivas


class Gente:
    """Quem é quem no site. Quem está na árvore leva o número da posição; os outros, um apelido."""

    def __init__(self, pacote, linhas, lugares):
        self.todas, self.por_som = {}, {}
        ramos = {nomes.limpo(r["nome"]): int(n) for n, r in (pacote.get("familia", {}).get("ramos") or {}).items()}
        for p in pacote.get("pessoas", []):
            self.entra({**enxuga({**p, "codigo": p.get("id")}), "id": str(p["pos"]), "vivo": bool(p.get("vivo"))})
        for x in linhas:
            pos = re.search(r"posição (\d+)", x["onde"])
            dela = self.todas.get(pos[1]) if pos else None
            if dela and not dela["vivo"] and nomes.limpo(dela["nome"]) == nomes.limpo(x["nome"]):
                novas = [f for f in nomes.partes(x["outras_formas"]) if nomes.limpo(f) not in map(nomes.limpo, [dela["nome"], *dela.get("outros_nomes", [])])]
                if novas:
                    dela["outros_nomes"] = [*dela.get("outros_nomes", []), *novas]
                    self.lembra(dela, novas)
                continue
            base = n = arquivos.apelido(x["nome"]) or "sem-nome"
            i = 2
            while n in self.todas or n.isdigit():
                n, i = f"{base}-{i}", i + 1
            self.entra({**enxuga({"nome": x["nome"], "sexo": x["sexo"], "outros_nomes": nomes.partes(x["outras_formas"]), "quem": x["quem_e"], "ramo": ramos.get(nomes.limpo(x["ramo"]), 0),
                                  "ramo_nome": x["ramo"], "nasc": quando(x["nasceu"]), "morte": quando(x["morreu"]),
                                  "lugares": [s for s in map(lugares.acha, nomes.partes(x["lugares"])) if s], "pais": nomes.partes(x["pais"]), "conjuge": nomes.partes(x["conjuge"]),
                                  "onde": "" if "posição" in x["onde"] else x["onde"]}),
                        "id": n, "tipo": {"ligado": "ligado", "não é": "nao"}.get(x["tipo"], "familia"), "vivo": False})
        for p in self.todas.values():  # pais e cônjuge viram link quando dá para saber quem é
            for campo in ("pais", "conjuge"):
                if "tipo" in p and p.get(campo):
                    p[campo] = [enxuga({"nome": n, "id": self.acha(n, (p.get("nasc") or {}).get("ano"))}) for n in p[campo]]

    def entra(self, p):
        self.todas[p["id"]] = p
        self.lembra(p, [p["nome"], *p.get("outros_nomes", [])])

    def lembra(self, p, formas):
        for f in formas:
            grupo = self.por_som.setdefault(self.som(f), [])
            if p["id"] not in grupo:
                grupo.append(p["id"])

    @staticmethod
    def som(nome):
        return tuple(map(buscas.som, buscas.pedacos(nome)))

    def acha(self, nome, ano=None):
        """O id de quem tem esse nome e podia estar num papel daquele ano. Mais de uma pessoa possível? Não escolhe."""
        serve = []
        for i in self.por_som.get(self.som(nome), []):
            p = self.todas[i]
            nasc, morte = (p.get("nasc") or {}).get("ano"), (p.get("morte") or {}).get("ano")
            if p.get("mesmo_que") or p.get("tipo") == "nao" or ano and (nasc and ano < nasc - 5 or morte and ano > morte + 60 or p.get("vivo") and ano <= DE_VIVOS):
                continue
            serve.append(i)
        return serve[0] if len(serve) == 1 else ""


# ---------- papéis ----------

def endereco(alvo, saida):
    """O caminho do arquivo a partir da página, do jeito que o navegador entende."""
    try:
        return urllib.parse.quote(Path(os.path.relpath(alvo, saida.resolve().parent)).as_posix())
    except ValueError:  # no Windows, a página pode estar em outro disco
        return alvo.as_uri()


def papeis(casa, saida, pacote, gente, lugares, vivos, avisos):
    """Os documentos da árvore mais os do índice arquivos.csv, sem repetir."""
    r = [{**enxuga(d), "papeis": [enxuga({"id": str(x["pos"]) if x.get("pos") else gente.acha(str(x.get("nome")), d.get("ano")), "nome": x.get("nome"), "papel": x.get("papel")}) for x in d["papeis"]]} for d in pacote.get("documentos", [])]
    pela_foto, por_ano, slugs = {}, {}, {d["slug"] for d in r}
    for d in r:
        foto = d.pop("foto", None)
        d["imagem"] = pacote["fotos"].get(foto)
        pela_foto[foto] = d
        por_ano.setdefault((d.get("ano"), arquivos.apelido(d.get("tipo", ""))), []).append(d)
    if saida is None:  # versão sem os vivos: só o que a árvore já conferiu
        return [enxuga(d) for d in r]
    vivos, de_vivo, sumidos = {nomes.limpo(n) for n in vivos}, 0, 0
    for x in arquivos.ler(casa):
        quem, ano, alvo = nomes.partes(x["pessoas"]), ano_de(x["ano"]), (casa / x["arquivo"]).resolve()
        esconder = {n for n in quem if nomes.limpo(n) in vivos and not (ano and ano <= DE_VIVOS)}  # num papel antigo, o nome é de um avô
        if quem and quem[0] in esconder:
            de_vivo += 1
            continue
        dentro = alvo.is_file() and casa.resolve() in alvo.parents
        sumidos += not dentro
        fim, tipo = alvo.suffix.lower(), arquivos.apelido(x["tipo"])
        ids = [(n, gente.acha(n, ano)) for n in quem if n not in esconder]
        texto = next((t.read_text("utf-8", errors="replace")[:TEXTO_MAXIMO].strip() for t in (alvo.with_suffix(".txt"), alvo.with_suffix(".md")) if dentro and t.is_file()), "")
        novo = enxuga({"arquivo": x["arquivo"], "ano": ano, "tipo": x["tipo"], "lugar": lugares.acha(x["lugar"]), "lido": x["lido"], "explicacao": x["resumo"], "transcricao": texto, "guardado": data_iso(x["guardado_em"]),
                       "link": x["link"] if re.match(r"https?://", x["link"]) else "", "imagem": endereco(alvo, saida) if dentro and fim in NA_TELA else "",
                       "abre": endereco(alvo, saida) if dentro and fim not in NA_TELA else "", "som": dentro and fim in arquivos.AUDIO})
        # o mesmo papel já veio da árvore? Pelo nome da foto, ou pelo ano, tipo e uma pessoa em comum
        igual = pela_foto.get(alvo.name) or next((d for d in por_ano.get((ano, tipo), []) if {i for _, i in ids if i} & {y.get("id") for y in d["papeis"]}), None)
        if igual and "arquivo" not in igual:
            igual.update({k: v for k, v in novo.items() if k in ("arquivo", "guardado") or not igual.get(k)})
            continue
        base = slug = arquivos.apelido(Path(x["arquivo"]).stem) or "papel"
        n = 2
        while slug in slugs:
            slug, n = f"{base}-{n}", n + 1
        slugs.add(slug)
        dono = ids[0][0] if ids else ""
        r.append({"slug": slug, "titulo": f"{x['tipo'][:1].upper()}{x['tipo'][1:] or 'Papel'}{f' de {dono}' if dono else ''}", "papeis": [enxuga({"nome": n, "id": i}) for n, i in ids], **novo})
    if de_vivo:
        avisos.append(f"{de_vivo} {'papel pode' if de_vivo == 1 else 'papéis podem'} ser de gente viva, ficou de fora")
    if sumidos:
        avisos.append(f"{sumidos} {'papel do índice não está' if sumidos == 1 else 'papéis do índice não estão'} na pasta: rode python3 ferramentas/arquivos.py ver")
    for d in r:  # retrato de uma pessoa só vira a foto da ficha dela
        so = d["papeis"][0].get("id") if len(d["papeis"]) == 1 else ""
        if so in gente.todas and d.get("imagem") and arquivos.apelido(d.get("tipo", "")) in ("foto", "retrato"):
            gente.todas[so].setdefault("retrato", d["imagem"])
    return [enxuga(d) for d in r]


# ---------- buscas e o que falta ----------

def data_iso(texto):
    d = buscas.dia_ordenavel(texto)
    return "%04d-%02d-%02d" % d if any(d) else ""


def ultimas_buscas(diario, lugares):
    """Uma linha por busca, a mais nova, com o estado: achou, metade (falta ler, falhou ou o zero não foi testado) ou zero."""
    grupos = {}
    for b in diario:
        grupos.setdefault(buscas.chave(b), []).append(b)
    r = []
    for b in (x for g in grupos.values() for x in buscas.ultimas(g)):
        falta = "o site falhou" if buscas.falhou(b) else f"falta ler {b['falta']}" if b["falta"] else "o zero não foi testado" if buscas.sem_teste(b) else ""
        zero = bool(buscas.ZERO.match(nomes.limpo(b["resultado"])))
        r.append(enxuga({**{k: b[k] for k in ("onde", "anos", "procurei", "como", "li", "resultado")}, "dia": data_iso(b["dia"]), "link": b["link"] if re.match(r"https?://", b["link"]) else "",
                         "lugar": lugares.acha(b["lugar"]), "estado": "metade" if falta else "zero" if zero or not b["resultado"] else "achou", "porque": falta}))
    return sorted(r, key=lambda b: b.get("dia", ""), reverse=True)


def o_que_falta(casa, linhas, pacote, indice, diario, hoje):
    """{itens, papeis}: o papel que falta de cada pessoa, na ordem do faltam.py, e quem já tem cada papel. Sem árvore ainda, sai da lista de nomes."""
    r = faltam.da_arvore(casa / "arvore" / "dados", indice, diario, hoje) if pacote else faltam.da_lista(linhas, indice, diario, hoje)
    itens = [enxuga({"id": str(i["pos"] or ""), "titulo": i["titulo"], "quando": faltam.quando(i), "lugar": i["lugar"], "porque": i["porque"], "onde": i["onde"], "estado": i["situacao"], "frase": i["frase"], "antes": i["antes"]}) for i in r["papeis"]]
    return {"itens": itens, "papeis": {str(p["pos"]): p["papeis"] for p in r["pessoas"] if p["pos"]}}


# ---------- tudo junto ----------

def reune(casa, saida, sem_vivos=False, hoje=None):
    """Lê a pasta da família e devolve (pacote do site, página da árvore, avisos). O pacote é o que vai dentro do site."""
    casa, saida, hoje = Path(casa), Path(saida), hoje or datetime.date.today().year
    pacote, arvore, avisos = le_arvore(casa, sem_vivos, hoje)
    if sem_vivos and not pacote:
        raise SystemExit("A versão sem os vivos sai da árvore, e ainda não há árvore. Monte primeiro com o roteiro arvore-html.")
    linhas, vivas = todos_os_nomes(casa, sem_vivos)
    completo = le_arvore(casa, False, hoje)[0] if sem_vivos else pacote
    vivos, mortos = gente_viva(completo)
    esconde = None
    if sem_vivos:
        esconde = monta.Esconde(vivos, mortos, {str(x[k]) for x in completo["lugares"] for k in ("nome", "regiao") if x.get(k)})
        linhas = [{k: v if k in ("nome", "outras_formas") else esconde.texto(v) for k, v in x.items()} for x in linhas]
    falecidos = {nomes.limpo(n) for n in mortos}
    vivas = [n for n in vivas if nomes.limpo(n) not in falecidos]  # na lista falta o óbito, mas a árvore já sabe dele
    de_vivo = {nomes.limpo(n) for n in vivos} - falecidos
    linhas = [x for x in linhas if nomes.limpo(x["nome"]) not in de_vivo or ano_de(x["morreu"])]
    lugares = Lugares(pacote.get("lugares", []))
    gente = Gente(pacote, linhas, lugares)
    indice, diario = ([], []) if sem_vivos else (arquivos.ler(casa), buscas.ler(casa / "buscas.csv"))
    r = {
        "familia": {**{k: v for k, v in pacote.get("familia", {}).items() if k in ("titulo", "ramos", "fora", "nomes_curtos")}, "titulo": pacote.get("familia", {}).get("titulo") or "Nossa família",
                    "sem_vivos": sem_vivos, "feita": datetime.date.today().isoformat(), "arvore": bool(pacote)},
        "papeis": papeis(casa, None if sem_vivos else saida, pacote, gente, lugares, [*vivos, *vivas], avisos),
        "buscas": ultimas_buscas(diario, lugares),
        "falta": o_que_falta(casa, linhas, pacote, indice, diario, hoje),
        "historias": pacote.get("historias", []),
        "descartados": pacote.get("descartados", []),
    }
    r["pessoas"], r["lugares"] = list(gente.todas.values()), list(lugares.todos.values())
    if vivas:
        avisos.append(f"{len(vivas)} {'pessoa da lista de nomes pode estar viva' if len(vivas) == 1 else 'pessoas da lista de nomes podem estar vivas'}, ficou de fora")
    if esconde:
        r["falta"] = esconde.tudo(r["falta"])
        sobrou = esconde.restos(json.dumps(r, ensure_ascii=False), True)
        if sobrou:
            raise SystemExit(f"Não gravei: ainda há nome de gente viva no site. Confira nos dados: {', '.join(sorted(set(sobrou)))}")
    return r, arvore, avisos
