#!/usr/bin/env python3
"""Junta modelo, css, js, dados e fotos em um arquivo HTML só, que abre sem internet.

Uso:
  python3 monta.py [pasta_dos_dados] [pasta_das_fotos] [saida] [--sem-vivos]

Se faltar um caminho, vale: dados = ./dados, fotos = ../fotos (ao lado da pasta dos dados),
saida = arvore.html, também ao lado da pasta dos dados. Com --sem-vivos, a saída padrão é arvore-sem-vivos.html.

Não altera os dados. O que vier fora do formato é pulado e avisado na tela.
De quem está vivo, só o nome e o sexo entram na página. Com --sem-vivos, nem o nome.
"""
import argparse, base64, datetime, html, json, pathlib, re, shutil, subprocess, sys, tempfile, unicodedata

AQUI = pathlib.Path(__file__).resolve().parent
TETO = 15 * 1024 * 1024  # tamanho máximo do arquivo, antes de encolher as fotos
IDADE = 110              # sem notícia de morte, quem nasceu há menos anos que isso conta como vivo
DESCENDENTES = ('conjuge', 'filhos')  # só a pessoa da posição 1 tem
NIVEIS = {'provado', 'certo', 'provavel', 'familia', 'pista'}
DE = {4: 'avô, pai do pai', 5: 'avó, mãe do pai', 6: 'avô, pai da mãe', 7: 'avó, mãe da mãe'}
ESCONDIDO = 'Pessoa viva'
MORTE = re.compile(r'\bmorr|\bfalec|\bóbito|\bfoi enterrad|\bfoi sepultad|†', re.I)
NASCEU = re.compile(r'(?:[oa] )?(?:registrad|batizad|nascid|recém|beb[êé]|criança)', re.I)  # papel de quem o registro é
SEM_NOTICIA = re.compile(r'não (?:se sabe|sabemos|há notícia)|sem notícia|se (?:já )?morreu|não (?:morreu|faleceu)', re.I)
_COMECO = r'\W*(?:(?:nasceu|nascid[oa]|batizad[oa]|registrad[oa])\s+)?'
SEM_LIMITE = re.compile(_COMECO + r'(?:depois de|após|a partir de)\b', re.I)  # nascimento sem ano máximo
ENTRE = re.compile(_COMECO + r'entre\b.*?(?<!\d)(\d{4})(?!\d).*?(?<!\d)(\d{4})(?!\d)', re.I)
BLOCOS = {'cap': '', 'p': 'x', 'cita': 'x', 'saiba': 'x', 'papel': 'docs', 'candidatos': 'l', 'linha': 'l', 'conta': 'l'}  # tipo de bloco da história: o campo que não pode faltar
LIGACAO = {'da', 'de', 'do', 'das', 'dos', 'e', 'di', 'della', 'del', 'von', 'van'}


# ---------- pequenas ajudas ----------

def lista(v):
    return v if isinstance(v, list) else [v] if v else []


def ano_de(v):
    """1901, "1901" ou "cerca de 1901" viram 1901. Sem ano, None."""
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    m = re.search(r'(?<!\d)\d{4}(?!\d)', v) if isinstance(v, str) else None
    return int(m[0]) if m else None


def nasceu_ate(hoje, ano, *textos):
    """O último ano em que a pessoa pode ter nascido, para não tratar como morto quem pode estar vivo.

    "Entre 1900 e 1950" vale 1950, e não 1900. "Depois de 1900" não tem limite: vale como se não houvesse data,
    a não ser que o próprio ano já seja recente."""
    t = next((str(t) for t in textos if ano_de(t)), '')
    if SEM_LIMITE.match(t):
        return ano_de(t) if ano_de(t) > hoje - IDADE else None
    m = ENTRE.match(t)
    return max(int(m[1]), int(m[2])) if m else ano_de(ano) or ano_de(t)


def outra_arvore(v, sem_vivos, avisos):
    """O link para a segunda página da família, como a do casal que criou e a do casal de sangue. Só vale arquivo da mesma pasta."""
    if not v:
        return None
    arq, nome = (str(v.get(k) or '').strip() for k in ('arquivo', 'nome')) if isinstance(v, dict) else ('', '')
    if not nome or not re.fullmatch(r'[\w][\w .-]*\.html', arq):
        avisos.append('familia.json: "outra_arvore" precisa de "nome" e de "arquivo", que é o nome de um .html da mesma pasta. O botão não entrou')
        return None
    if sem_vivos and not arq.endswith('-sem-vivos.html'):  # a página sem os nomes nunca leva para a que tem
        arq = arq[:-5] + '-sem-vivos.html'
    return {'arquivo': arq, 'nome': nome}


def ger(pos):
    return pos.bit_length()


def dobra(s):
    """Tira os acentos sem mudar o número de letras, para achar a mesma palavra escrita de outro jeito."""
    return ''.join(unicodedata.normalize('NFD', c)[0] for c in s)


def sobrenome(nome):
    p = [w for w in str(nome or '').split()[1:] if w.lower() not in LIGACAO]
    while len(p) > 1 and re.fullmatch(r'filho|neto|j[úu]nior|sobrinho|segundo', p[-1], re.I):
        p.pop()
    return p[-1] if p else ''


# ---------- ler os arquivos ----------

def le(pasta, nome, chave, avisos, obrigatorio=False):
    f = pasta / nome
    if not f.is_file():
        if obrigatorio:
            raise SystemExit(f'Não achei {f}. A página precisa pelo menos desse arquivo.')
        return {}
    try:
        d = json.loads(unicodedata.normalize('NFC', f.read_text('utf-8-sig')))
    except (OSError, ValueError) as e:
        if obrigatorio:
            raise SystemExit(f'Não deu para ler {f}: {e}')
        avisos.append(f'{nome}: não deu para ler ({e})')
        return {}
    if isinstance(d, dict):
        return d
    if isinstance(d, list) and chave:
        return {chave: d}
    avisos.append(f'{nome}: formato desconhecido, ficou de fora')
    return {}


def fichas(d, chave, nome, avisos):
    """A lista de fichas, sem o que não for ficha."""
    r = []
    for x in lista(d.get(chave)):
        if isinstance(x, dict):
            r.append(x)
        else:
            avisos.append(f'{nome}: item pulado, não é uma ficha: {str(x)[:40]}')
    return r


# ---------- quem está vivo ----------

def tem_morte(texto):
    """O texto diz que a pessoa morreu? Vale data, "já falecida", "1901 a 1980"."""
    t = str(texto or '')
    faixas = re.sub(r'\bcitad[oa]s?\b[^,;.]*', '', t, flags=re.I)  # "citada de 1950 a 1960" não é nascimento e morte
    return not SEM_NOTICIA.search(t) and bool(MORTE.search(t) or re.search(r'\d{4}\s*(?:a|até|-|\u2013)\s*\d{4}', faixas))


def parece_viva(p, docs, hoje):
    """Sem notícia de morte e nova o bastante para estar viva. Devolve o motivo, ou None."""
    return parece_viva_grupo([p], docs, hoje)


def parece_viva_grupo(membros, docs, hoje):
    """Decide vivo/morto para uma pessoa e seus ponteiros mesmo_que como um grupo único."""
    posicoes = {m['pos'] for m in membros}
    anos, nascs = [], []
    for p in membros:
        m = p.get('morte')
        if isinstance(m, (str, int)) and not isinstance(m, bool):
            m = {'texto': str(m)}
        if isinstance(m, dict) and (ano_de(m.get('ano')) or tem_morte(m.get('texto')) or (ano_de(m.get('texto')) and not SEM_NOTICIA.search(str(m['texto'])))):
            return None
        if tem_morte(p.get('anos')):
            return None
        for f in lista(p.get('fatos')):
            if isinstance(f, dict):
                if re.match(r'(?:Morre|Morreu|Falece|Faleceu)\b(?! (?:o|a) )', str(f.get('texto') or '')):
                    return None
                anos.append(ano_de(f.get('ano')))
        n = p.get('nasc') if isinstance(p.get('nasc'), dict) else {'texto': p.get('nasc')}
        nasc = nasceu_ate(hoje, n.get('ano'), n.get('texto'), p.get('anos'))
        if nasc:
            nascs.append(nasc)
    for d in docs:
        for x in lista(d.get('papeis')):
            if isinstance(x, dict) and x.get('pos') in posicoes:
                if re.search('óbito', str(d.get('tipo'))) and re.match(r'(?:[oa] )?falecid', str(x.get('papel') or ''), re.I) or re.search(r'já falecid', str(x.get('papel') or ''), re.I):
                    return None
                anos.append(ano_de(d.get('ano')))
    if nascs:
        nasc = max(nascs)
        return f'nascimento em {nasc} e nenhuma notícia da morte' if nasc > hoje - IDADE else None
    anos = [a for a in anos if a]
    if anos:
        return f'primeira notícia em {min(anos)} e nenhuma da morte' if min(anos) > hoje - IDADE else None
    return 'nenhuma data, e é de uma geração recente' if min(ger(pos) for pos in posicoes) <= 3 else None


def parente(x, geracao, hoje, tratados):
    """Irmão, tio, sobrinho ou outro par. Se está vivo, ou pode estar, ficam só o nome, o sexo e o lugar na família."""
    x = dict(x)
    t = f'{x.get("anos") or ""} {x.get("nota") or ""}'
    vivo = x.get('vivo') is True
    if not vivo and not tem_morte(t):
        a = nasceu_ate(hoje, None, x.get('anos'), t)
        vivo = a > hoje - IDADE if a else geracao <= 3
        if vivo:
            tratados.append(str(x['nome']))
    for k, g in (('filhos', geracao - 1), ('irmaos', geracao)):
        if x.get(k):
            x[k] = [parente(y, g, hoje, tratados) for y in lista(x[k]) if isinstance(y, dict) and y.get('nome')]
    if x.get('outro_lado'):  # o outro pai ou a outra mãe de um meio-irmão, e quem vem acima: cada um com a posição na árvore do irmão
        x['outro_lado'] = [parente(y, geracao + ger(y['pos']) - 1, hoje, tratados) for y in lista(x['outro_lado']) if isinstance(y, dict) and y.get('nome') and isinstance(y.get('pos'), int) and y['pos'] > 1]
    if vivo:
        x = {k: x[k] for k in ('nome', 'sexo', 'rel', 'relacao', 'lado', 'par', 'nivel', 'filhos', 'irmaos', 'pos', 'outro_lado') if x.get(k)}
    x['vivo'] = vivo
    return x


# ---------- tirar os nomes dos vivos de todos os textos ----------

class Esconde:
    """Troca o nome de quem está vivo por "Pessoa viva" em qualquer texto.

    Vale o nome inteiro, com ou sem acento, em letra grande ou pequena, e também o primeiro nome sozinho
    quando nenhum falecido tem o mesmo. O nome de um falecido nunca é cortado no meio."""

    ANTES, DEPOIS = r'(?<![^\W\d_])', r'(?![^\W\d_])'
    SANTO = ''.join(f'(?<!{x} )' for x in ('Sao', 'Santa', 'Santo', 'S.', 'Sta.', 'Senhora', 'SAO', 'SANTA', 'SANTO', 'SENHORA')).replace('.', r'\.')  # "Santa Clara" não é a Clara da família
    ARTIGO = {'': '', 'a': '', 'o': '', 'da': 'de ', 'do': 'de ', 'na': 'em ', 'no': 'em ', 'pela': 'por ', 'pelo': 'por ', 'ao': 'a ', 'à': 'a '}

    def __init__(self, vivos, mortos, lugares=()):
        self.vivos = {v: s for v, s in vivos.items() if v and v != ESCONDIDO}  # nome: sexo
        self.mortos = {m for m in mortos if m}
        self.trocas = 0
        partes = lambda n: [w for w in re.split(r'[\s.]+', dobra(n)) if w]
        fortes = lambda n: [w for w in partes(n)[1:] if w.lower() not in LIGACAO and len(w) > 1]
        primeiros = {partes(m)[0].lower() for m in self.mortos if partes(m)}
        primeiros |= {dobra(n).lower() for n in lugares if ' ' not in n}  # uma cidade pode ter nome de gente
        todos = sorted({re.escape(w) for v in self.vivos for w in fortes(v)}, key=len, reverse=True)
        self.regras, self.sos, self.ambiguos = [], set(), set()
        for v in sorted(self.vivos, key=len, reverse=True):
            p = partes(v)
            if not p:
                continue
            self.regras.append((re.compile(self.ANTES + r'[\W_]+'.join(map(re.escape, p)) + self.DEPOIS, re.I), self.vivos[v]))
            so = p[0].lower() not in primeiros
            resto = todos if so else [re.escape(w) for w in fortes(v)]
            (self.sos if so else self.ambiguos).add(p[0])
            nome = f'(?:{re.escape(p[0])}|{re.escape(p[0].upper())})'
            liga = r'(?:\s+(?:(?:d[aeo]s?|e)\s+)?(?i:' + '|'.join(resto) + '))' if resto else ''
            if so or liga:
                self.regras.append((re.compile(self.ANTES + self.SANTO + nome + (liga + ('*' if so else '+') if liga else '') + self.DEPOIS), self.vivos[v]))
        fixos = {m for n in self.mortos for m in (n, ' '.join(n.split()[:2]))} | {n for n in lugares if ' ' in n}
        fixos = sorted((r'\s+'.join(map(re.escape, dobra(m).split())) for m in fixos), key=len, reverse=True)
        self.fixos = re.compile(self.ANTES + '(?:' + '|'.join(fixos) + ')' + self.DEPOIS, re.I) if fixos else None

    def texto(self, s):
        for r, sexo in self.regras:
            d, sai, fim = dobra(s), [], 0
            fixos = [m.span() for m in self.fixos.finditer(d)] if self.fixos else []
            for m in r.finditer(d):
                a, b = m.span()
                if any(x <= a and y >= b and y - x > b - a for x, y in fixos):
                    continue
                art = re.search(r'(?<![^\W_])([oa]|[dn][oa]|pel[oa]|ao|à) $', s[:a], re.I)
                i = art.start(1) if art else a
                comeco = not s[:i].strip() or re.search(r'[.!?:"\u201c]\s*$', s[:i])
                t = art[1].lower() if art else ''
                t = ('a ' if t == 'a' and sexo == 'M' else self.ARTIGO[t]) + 'uma pessoa viva'  # "deu a Paulo" não é artigo
                if comeco:
                    t = ESCONDIDO if not art else t[0].upper() + t[1:]
                sai += [s[fim:i], t]
                fim = b
                self.trocas += 1
            s = ''.join(sai) + s[fim:]
        return s

    def tudo(self, v, menos=()):
        if isinstance(v, str):
            return self.texto(v)
        if isinstance(v, list):
            return [self.tudo(x, menos) for x in v]
        if isinstance(v, dict):
            return {k: x if k in menos else self.tudo(x, menos) for k, x in v.items()}
        return v

    def restos(self, texto, tambem_primeiro):
        """Nomes de vivos que ainda aparecem no texto."""
        d, iguais = dobra(texto), {dobra(m).lower() for m in self.mortos}
        r = [v for v in self.vivos if ' ' in v and dobra(v).lower() not in iguais and any(not self.dentro(d, m.span()) for m in re.finditer(self.ANTES + r'\s+'.join(map(re.escape, dobra(v).split())) + self.DEPOIS, d, re.I))]
        if tambem_primeiro:
            r += [n for n in self.sos if any(not self.dentro(d, m.span()) for m in re.finditer(self.ANTES + self.SANTO + f'(?:{re.escape(n)}|{re.escape(n.upper())})' + self.DEPOIS, d))]
        return r

    def dentro(self, d, span):  # faz parte do nome de um falecido?
        a, b = span
        return bool(self.fixos) and any(m.start() <= a - max(0, a - 80) and m.end() >= b - max(0, a - 80) and m.end() - m.start() > b - a for m in self.fixos.finditer(d[max(0, a - 80):b + 80]))


# ---------- a montagem ----------

def monta(dados, fotos, sem_vivos=False, hoje=None):
    """Lê a pasta dos dados e devolve (html, avisos, conta)."""
    dados, fotos = pathlib.Path(dados), pathlib.Path(fotos)
    hoje = hoje or datetime.date.today().year
    avisos = []
    bp = le(dados, 'pessoas.json', 'pessoas', avisos, obrigatorio=True)
    bd, bl = le(dados, 'documentos.json', 'documentos', avisos), le(dados, 'lugares.json', 'lugares', avisos)
    bh, bf = le(dados, 'historias.json', 'historias', avisos), le(dados, 'familia.json', None, avisos)

    # familia.json: tudo nele é opcional
    fora = set()
    for q in lista(bf.get('fora')):
        if isinstance(q, int) and q > 1:
            fora.add(q)
        else:
            avisos.append(f'familia.json: posição de "fora" não vale: {q}')

    def e_fora(pos):  # a posição fora e quem viria acima dela
        while pos > 1:
            if pos in fora:
                return True
            pos >>= 1
        return False

    # pessoas: primeiro resolve grupos de implexo (mesmo_que) e decide vivo/morto por grupo
    # ANTES de aplicar 'fora', para que uma canônica viva em 'fora' continue protegendo seus ponteiros.
    brutos_p = fichas(bp, 'pessoas', 'pessoas.json', avisos)
    brutos = fichas(bd, 'documentos', 'documentos.json', avisos)

    todas_validas = []
    por_pos_todos = {}
    for raw in brutos_p:
        pos = raw.get('pos')
        if not isinstance(pos, int) or isinstance(pos, bool) or pos < 1 or not raw.get('nome') or pos in por_pos_todos:
            avisos.append(f'pessoa pulada (sem posição, sem nome ou repetida): {pos} {raw.get("nome")}')
            continue
        p = dict(raw)
        p['nome'] = ' '.join(str(p['nome']).split())
        por_pos_todos[pos] = p
        todas_validas.append(p)

    # Resolve mesmo_que em cada ficha (sem ciclos nem alvos inexistentes) considerando também quem está em 'fora'
    raiz_grupo = {}
    for p in todas_validas:
        pos = p['pos']
        mq = p.get('mesmo_que')
        if mq is None:
            raiz_grupo[pos] = pos
            continue
        if not isinstance(mq, int) or isinstance(mq, bool) or mq < 1 or mq == pos:
            if not e_fora(pos):
                avisos.append(f'{pos} {p["nome"]}: mesmo_que inválido ({mq}), ignorado')
            p.pop('mesmo_que', None)
            raiz_grupo[pos] = pos
        elif mq not in por_pos_todos:
            if not e_fora(pos):
                avisos.append(f'{pos} {p["nome"]}: mesmo_que aponta para posição que não existe ({mq}), ignorado')
            p.pop('mesmo_que', None)
            raiz_grupo[pos] = pos
        else:
            vistos_mq, atual = {pos}, mq
            while atual in por_pos_todos and por_pos_todos[atual].get('mesmo_que') is not None:
                prox = por_pos_todos[atual].get('mesmo_que')
                if not isinstance(prox, int) or isinstance(prox, bool) or prox < 1 or prox in vistos_mq or prox not in por_pos_todos:
                    atual = None
                    break
                vistos_mq.add(prox)
                atual = prox
            if atual is None:
                if not e_fora(pos):
                    avisos.append(f'{pos} {p["nome"]}: ciclo em mesmo_que, ignorado')
                p.pop('mesmo_que', None)
                raiz_grupo[pos] = pos
            else:
                p['mesmo_que'] = atual
                raiz_grupo[pos] = atual

    # Agrupa canônica + ponteiros (incluindo quem está em 'fora') e decide vivo/morto antes de chamar anota()
    grupos = {}
    for p in todas_validas:
        grupos.setdefault(raiz_grupo[p['pos']], []).append(p)

    grupo_vivo = {}
    motivo_por_grupo = {}
    for raiz_g, membros in grupos.items():
        if any(m.get('vivo') is True for m in membros):
            grupo_vivo[raiz_g] = True
            continue
        m_grupo = parece_viva_grupo(membros, brutos, hoje)
        if m_grupo:
            grupo_vivo[raiz_g] = True
            motivo_por_grupo[raiz_g] = m_grupo
        else:
            grupo_vivo[raiz_g] = False

    # Agora aplica 'fora'; ponteiros cuja canônica saiu herdam dados e proteções do grupo
    validas = []
    por_pos_bruto = {}
    for p in todas_validas:
        pos = p['pos']
        if e_fora(pos):
            avisos.append(f'posição {pos} fora por escolha da família: não entrou')
            continue
        por_pos_bruto[pos] = p
        validas.append(p)

    # Se a canônica de um grupo saiu por 'fora', promove o primeiro membro visível (ou limpa mesmo_que)
    nova_canon = {}
    for p in validas:
        raiz_g = raiz_grupo[p['pos']]
        if p.get('mesmo_que') and p['mesmo_que'] not in por_pos_bruto:
            if raiz_g not in nova_canon:
                nova_canon[raiz_g] = p['pos']
                p.pop('mesmo_que', None)
            else:
                p['mesmo_que'] = nova_canon[raiz_g]

    pessoas, vistos, vivos, nomes_vivos, nomes_mortos = [], set(), set(), {}, set()

    def anota(x):
        if x.get('vivo'):
            nomes_vivos[str(x['nome'])] = x.get('sexo')
        else:
            nomes_mortos.add(str(x['nome']))
            nomes_mortos.update(str(n) for n in lista(x.get('outros_nomes')))
        for y in x.get('filhos') or []:
            anota(y)
        for y in x.get('irmaos') or []:
            anota(y)
        for y in x.get('outro_lado') or []:
            anota(y)

    def dos_lados(p, campos):
        """Irmãos, pares e outros parentes da ficha, já sem o que não se mostra de quem está vivo."""
        pos, tratados = p['pos'], []
        for k in campos:
            ok = [x for x in lista(p.get(k)) if isinstance(x, dict) and x.get('nome')]
            if len(ok) < len(lista(p.get(k))):
                avisos.append(f'{pos}: em "{k}", {len(lista(p.get(k))) - len(ok)} sem nome, pulado')
            p[k] = [parente(x, ger(pos), hoje, tratados) for x in ok]
            for x in p[k]:
                if k != 'irmaos_e_filhos' and x.get('nivel') not in NIVEIS:
                    if x.get('nivel'):
                        avisos.append(f'{pos}: nível desconhecido em "{k}": {x["nivel"]}')
                    x['nivel'] = 'familia' if x.get('nivel') or k == 'pares' else 'certo'
                anota(x)
        if tratados:
            avisos.append(f'{pos} {p["nome"]}: parentes sem notícia de morte, tratados como vivos: {", ".join(tratados)}')

    motivo_avisado = set()
    for p in validas:
        pos = p['pos']
        vistos.add(pos)
        raiz_g = raiz_grupo[pos]
        canon = por_pos_todos[raiz_g]
        if pos != raiz_g and not grupo_vivo[raiz_g]:
            for k in ('sexo', 'anos', 'nasc', 'morte', 'titulo', 'id'):
                if not p.get(k) and canon.get(k):
                    p[k] = canon[k]
            if not p.get('outros_nomes') and canon.get('outros_nomes'):
                p['outros_nomes'] = list(canon['outros_nomes'])
        motivo = motivo_por_grupo.get(raiz_g)
        if motivo and raiz_g not in motivo_avisado:
            motivo_avisado.add(raiz_g)
            avisos.append(f'{pos} {p["nome"]}: {motivo}. Foi tratada como viva. Se já morreu, preencha "morte" (sem data, escreva "Já morreu")')
        if grupo_vivo[raiz_g]:  # de quem está vivo só entram o nome, o sexo e os irmãos
            vivos.add(pos)
            nomes_grupo = []
            for m in grupos[raiz_g]:
                nomes_grupo.append(m['nome'])
                nomes_grupo.extend(map(str, lista(m.get('outros_nomes'))))
            nomes_vivos.update({n: p.get('sexo') or canon.get('sexo') for n in nomes_grupo})
            ficha_viva = {'pos': pos, 'nome': p['nome'], 'sexo': p.get('sexo') or canon.get('sexo'), 'vivo': True, 'nivel': 'certo'}
            if p.get('mesmo_que'):
                ficha_viva['mesmo_que'] = p['mesmo_que']
            elif p.get('irmaos'):
                ficha_viva['irmaos'] = p['irmaos']
                dos_lados(ficha_viva, ('irmaos',))
            descendentes = [k for k in DESCENDENTES if pos == 1 and p.get(k)]
            ficha_viva.update({k: p[k] for k in descendentes})
            dos_lados(ficha_viva, descendentes)
            pessoas.append(ficha_viva)
            continue
        p['vivo'] = False
        if p.get('nivel') not in NIVEIS:
            avisos.append(f'{pos} {p["nome"]}: nível desconhecido ({p.get("nivel")}), virou "familia"')
            p['nivel'] = 'familia'
        for k in ('nasc', 'morte'):
            v = p.get(k)
            v = {'texto': str(v)} if isinstance(v, (str, int)) and v else v if isinstance(v, dict) else None
            if v:
                v = {'texto': str(v.get('texto') or v.get('ano') or ''), 'ano': ano_de(v.get('ano')), 'lugar': v.get('lugar') or None}
            p[k] = v
        for k in ('outros_nomes', 'historia', 'duvidas'):
            p[k] = [str(x) for x in lista(p.get(k)) if x]
        fatos = []
        for f in lista(p.get('fatos')):
            if isinstance(f, dict) and f.get('texto'):
                fatos.append({**f, 'texto': str(f['texto']), 'ano': ano_de(f.get('ano')), 'docs': [str(x) for x in lista(f.get('docs'))]})
            else:
                avisos.append(f'{pos}: fato pulado, sem texto')
        p['fatos'] = fatos
        p['passo'] = p.get('passo') if isinstance(p.get('passo'), dict) else {}
        p['passo']['docs'] = [str(x) for x in lista(p['passo'].get('docs'))]
        dos_lados(p, ('irmaos', 'pares', 'irmaos_e_filhos') + tuple(k for k in DESCENDENTES if pos == 1 and p.get(k)))
        anota(p)
        pessoas.append(p)
    if 1 not in vistos:
        raise SystemExit('pessoas.json: falta a posição 1. É dela que a árvore sobe.')
    for pos in sorted(vistos):
        if pos > 1 and pos >> 1 not in vistos:
            avisos.append(f'{pos}: o filho dela ou dele ({pos >> 1}) não está na lista')

    # avisa se há antepassados pendurados acima de um ponteiro mesmo_que (eles ficam fora do desenho)
    ponteiros = {p['pos']: p['mesmo_que'] for p in pessoas if p.get('mesmo_que')}
    for pos in sorted(vistos):
        anc = pos >> 1
        while anc >= 1:
            if anc in ponteiros:
                avisos.append(f'{pos}: está acima de um ponteiro mesmo_que (posição {anc}); mova os pais para a posição canônica {ponteiros[anc]}')
                break
            anc >>= 1

    # documentos
    docs, slugs = [], set()
    for d in brutos:
        s = d.get('slug')
        if not isinstance(s, str) or not re.fullmatch(r'[\w-]+', s) or not d.get('titulo') or s in slugs:
            avisos.append(f'documento pulado (sem título, repetido ou com slug que não vale): {s}')
            continue
        slugs.add(s)
        d = {**d, 'titulo': str(d['titulo']), 'ano': ano_de(d.get('ano')), 'tipo': str(d.get('tipo') or 'papel')}
        d['papeis'] = [x for x in lista(d.get('papeis')) if isinstance(x, dict) and (x.get('pos') or x.get('nome')) and not (isinstance(x.get('pos'), int) and e_fora(x['pos']))]
        d['_vivo'] = any(x.get('pos') in vivos for x in d['papeis'])
        d['_nasc'] = any(x.get('pos') in vivos and NASCEU.match(str(x.get('papel') or '')) for x in d['papeis'])
        if d['_nasc']:
            avisos.append(f'{s}: é o registro de uma pessoa viva, o papel dela saiu. A data e o título do documento contam quando ela nasceu: veja se ele precisa estar aqui')
        elif d['_vivo']:
            avisos.append(f'{s}: cita pessoa viva, o papel dela saiu')
        if d['_vivo']:
            d['papeis'] = [x for x in d['papeis'] if x.get('pos') not in vivos]
        if d.get('link') and not re.match(r'https?://', str(d['link'])):
            avisos.append(f'{s}: o link não começa com http, saiu')
            d['link'] = None
        docs.append(d)

    # lugares
    lugares, ls = [], set()
    for l in fichas(bl, 'lugares', 'lugares.json', avisos):
        n = lambda k: isinstance(l.get(k), (int, float)) and not isinstance(l.get(k), bool)
        if l.get('slug') and l.get('nome') and n('lat') and n('lon') and abs(l['lat']) <= 85 and abs(l['lon']) <= 180 and l['slug'] not in ls:
            ls.add(l['slug'])
            lugares.append(l)
        else:
            avisos.append(f'lugar pulado (sem slug, sem nome, sem latitude e longitude, ou repetido): {l.get("slug") or l.get("nome")}')

    # histórias
    historias = []
    for h in fichas(bh, 'historias', 'historias.json', avisos):
        if not h.get('slug') or not h.get('titulo') or not isinstance(h.get('blocos'), list) or any(x['slug'] == h['slug'] for x in historias):
            avisos.append(f'história pulada (sem slug, sem título, sem blocos ou repetida): {h.get("slug")}')
            continue
        h = {'resumo': '', 'lugar': '', **h, 'anos': str(h.get('anos') or '?')}
        certos = [b for b in h['blocos'] if isinstance(b, dict) and b.get('t') in BLOCOS and (not BLOCOS[b['t']] or b.get(BLOCOS[b['t']]))]
        if len(certos) < len(h['blocos']):
            avisos.append(f'história {h["slug"]}: blocos pulados, de tipo desconhecido ou vazios: {len(h["blocos"]) - len(certos)}')
        h['blocos'] = certos
        for b in h['blocos']:
            if b['t'] == 'cap':
                b['data'], b['tit'] = str(b.get('data') or ''), str(b.get('tit') or '')
            if b['t'] in ('candidatos', 'linha'):
                b['l'] = [{**x, 'data': str(x.get('data') or '')} for x in lista(b['l']) if isinstance(x, dict)]
            if b['t'] == 'conta':
                b['l'] = [x for x in lista(b['l']) if isinstance(x, list) and len(x) == 2]
            for k in ('x', 'docs', 'l', 'f'):
                if k in b:
                    b[k] = lista(b[k])
        for k in ('firme', 'lado', 'falta', 'fontes'):
            h[k] = [str(x) for x in lista(h.get(k))]
        h['liga'] = [q for q in lista(h.get('liga')) if isinstance(q, int)]
        h['quem'] = [q for q in lista(h.get('quem')) if isinstance(q, list) and len(q) == 2]
        historias.append(h)
        citados = [k for b in h['blocos'] for k in (b.get('docs') or []) + ([b['doc']] if b.get('doc') else [])] + re.findall(r'\[\[([\w-]+)\|', json.dumps(h['blocos'], ensure_ascii=False))
        avisos += [f'história {h["slug"]}: documento citado não existe: {k}' for k in citados if k not in slugs]
        avisos += [f'história {h["slug"]}: pessoa não existe: {q}' for q in [x[0] for x in h['quem']] + h['liga'] if q not in vistos]

    # citações que não levam a lugar nenhum
    for p in pessoas:
        citados = list((p.get('passo') or {}).get('docs') or [])
        lug = [(p.get(k) or {}).get('lugar') for k in ('nasc', 'morte')]
        for f in p.get('fatos') or []:
            citados += f['docs']
            lug.append(f.get('lugar'))
        avisos += [f'{p["pos"]}: documento citado não existe: {s}' for s in citados if s not in slugs]
        avisos += [f'{p["pos"]}: lugar sem ficha: {s}' for s in lug if s and s not in ls]
    for d in docs:
        if d.get('lugar') and d['lugar'] not in ls:
            avisos.append(f'{d["slug"]}: lugar sem ficha: {d["lugar"]}')
        for x in d['papeis']:
            if x.get('pos') and x['pos'] not in vistos:
                avisos.append(f'{d["slug"]}: papel aponta para posição que não existe: {x["pos"]}')

    # nomes dos ramos: os que a família escolheu, ou os sobrenomes
    nome_de = {p['pos']: p['nome'] for p in pessoas}
    escolhidos = bf.get('ramos') if isinstance(bf.get('ramos'), dict) else {}
    ramos = {}
    for r, de in DE.items():
        e = escolhidos.get(str(r))
        e = e.get('nome') if isinstance(e, dict) else e
        ramos[r] = str(e) if e else sobrenome(nome_de.get(r)) or sobrenome(nome_de.get(2 * r)) or de[0].upper() + de[1:]
    for r in ramos:
        if not escolhidos.get(str(r)) and list(ramos.values()).count(ramos[r]) > 1:
            ramos[r] = f'{ramos[r]} ({DE[r]})'
    curtos = bf.get('nomes_curtos') if isinstance(bf.get('nomes_curtos'), dict) else {}
    familia = {'titulo': str(bf.get('titulo') or 'Nossa família'), 'ramos': {r: {'nome': n} for r, n in ramos.items()}, 'fora': sorted(fora),
               'nomes_curtos': {k: str(v) for k, v in curtos.items() if str(k).isdigit() and int(k) not in vivos},
               'outra_arvore': outra_arvore(bf.get('outra_arvore'), sem_vivos, avisos), 'sem_vivos': bool(sem_vivos), 'feita': datetime.date.today().strftime('%d/%m/%Y')}
    # o título de quando a página mostra um lado só
    lados = bf.get('lados') if isinstance(bf.get('lados'), dict) else {}
    lados = {k: str(lados[k]) for k in ('pai', 'mae') if lados.get(k)}
    if lados:
        familia['lados'] = lados
    descartados = fichas(bp, 'descartados', 'pessoas.json', avisos)

    # fotos
    arqs = {}
    for d in docs:
        if not d.get('foto'):
            d['foto'] = None
            continue
        f = fotos / pathlib.Path(str(d['foto'])).name
        if not f.is_file():
            avisos.append(f'{d["slug"]}: foto não encontrada: {d["foto"]}')
            d['foto'] = None
        elif not mime(f.read_bytes()[:16]):
            avisos.append(f'{d["slug"]}: a foto não é JPG, PNG nem WebP: {d["foto"]}')
            d['foto'] = None
        else:
            arqs[d['foto']] = f

    esc = None
    if sem_vivos:
        esc = Esconde(nomes_vivos, nomes_mortos, {str(l[k]) for l in lugares for k in ('nome', 'regiao') if l.get(k)})
        for n in sorted(set(nomes_vivos) & nomes_mortos):
            avisos.append(f'há uma pessoa viva e uma falecida com o mesmo nome ({n}): o nome da falecida ficou na ficha dela')
        pessoas, docs, historias, arqs = tira_vivos(esc, pessoas, docs, historias, arqs, avisos)
        lugares, descartados, familia = esc.tudo(lugares, ('slug', 'nome', 'regiao')), esc.tudo(descartados), esc.tudo(familia)
        novos = {d['_era']: d['slug'] for d in docs}
        for x in descartados:
            x['docs'] = [novos[k] for k in lista(x.get('docs')) if k in novos]
        for n in sorted(esc.ambiguos):
            t = json.dumps([[{k: v for k, v in p.items() if k not in ('nome', 'outros_nomes')} for p in pessoas], docs, historias, descartados], ensure_ascii=False)
            t = esc.fixos.sub(' ', dobra(t)) if esc.fixos else dobra(t)
            if re.search(Esconde.ANTES + re.escape(n) + Esconde.DEPOIS, t):
                avisos.append(f'os textos citam "{n}" sem sobrenome. Há gente viva e falecida com esse primeiro nome: confira quem é')
    for d in docs:
        d.pop('_vivo', None)
        d.pop('_nasc', None)
        d.pop('_era', None)

    css = '\n'.join(f.read_text('utf-8') for f in [AQUI / 'estilo.css', *sorted((AQUI / 'css').glob('*.css'))])
    js = '\n'.join(f.read_text('utf-8') for f in sorted((AQUI / 'js').glob('*.js')))
    modelo = (AQUI / 'modelo.html').read_text('utf-8').replace('/*TITULO*/', html.escape(familia['titulo']))
    pacote = {'familia': familia, 'pessoas': pessoas, 'documentos': docs, 'lugares': lugares, 'historias': historias, 'descartados': descartados}

    def junta(imagens):
        t = json.dumps({**pacote, 'fotos': imagens}, ensure_ascii=False, separators=(',', ':'))
        t = t.replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
        h = modelo
        for k, v in (('/*CSS*/', css), ('/*DADOS*/', t), ('/*JS*/', js)):
            a, b = h.split(k, 1)
            h = a + v + b
        return h

    pagina = junta(embute(arqs))
    if arqs and len(pagina.encode()) > TETO * .97:
        prog = redimensionador()
        if not prog:
            avisos.append('o arquivo ficou grande. Nenhum programa para encolher fotos foi encontrado (sips no macOS, ImageMagick ou ffmpeg): elas ficaram no tamanho original. Se quiser um arquivo menor, encolha as fotos antes')
        else:
            tamanho_antes = len(pagina.encode())
            reduziu = False
            for lado, q in ((2000, 72), (1700, 66), (1400, 60), (1200, 55)):
                tentativa = junta(embute(arqs, lado, q, prog))
                if len(tentativa.encode()) < tamanho_antes:
                    pagina = tentativa
                    tamanho_antes = len(pagina.encode())
                    reduziu = True
                    avisos.append(f'passou do tamanho: fotos encolhidas para {lado} pontos ({prog})')
                if len(pagina.encode()) <= TETO * .97:
                    break
            if not reduziu:
                avisos.append(f'o arquivo ficou grande e {prog} não conseguiu diminuir as fotos; encolha antes se quiser um arquivo menor')

    if esc:  # última conferência, no arquivo já pronto. Se sobrou algum nome, nada é gravado.
        sobrou = esc.restos(json.dumps(pacote, ensure_ascii=False), True) + esc.restos(junta({}), False)
        if sobrou:
            raise SystemExit(f'Não gravei: ainda há {len(set(sobrou))} nome de gente viva no arquivo. Confira nos dados: {", ".join(sorted(set(sobrou)))}')
    conta = {'pessoas': len(pessoas), 'documentos': len(docs), 'fotos': len(arqs), 'lugares': len(lugares), 'historias': len(historias), 'vivos': len(vivos)}
    return pagina, avisos, conta


def tira_vivos(esc, pessoas, docs, historias, arqs, avisos):
    """A versão que pode ser mostrada: sem os nomes, e sem as fotos de papéis que citam gente viva."""
    def parentes(l):
        r = []
        for x in l:
            y = {k: v if k in ('nome', 'outros_nomes', 'filhos', 'irmaos', 'par', 'outro_lado', 'pos') else esc.tudo(v, ('docs', 'hist')) for k, v in x.items()}
            y['nome'] = ESCONDIDO if x['vivo'] else x['nome']
            if y.get('par') in esc.vivos:
                y['par'] = ESCONDIDO
            for k in ('filhos', 'irmaos', 'outro_lado'):
                if x.get(k):
                    y[k] = parentes(x[k])
            r.append(y)
        return r

    novas = []
    for p in pessoas:
        if p['vivo']:
            q = {**p, 'nome': ESCONDIDO}
            for k in ('irmaos', *DESCENDENTES):
                if p.get(k):
                    q[k] = parentes(p[k])
            novas.append(q)
            continue
        q = {k: v if k in ('nome', 'outros_nomes', 'irmaos', 'pares', 'irmaos_e_filhos', 'id') else esc.tudo(v, ('lugar', 'docs')) for k, v in p.items()}
        for k in ('irmaos', 'pares', 'irmaos_e_filhos'):
            q[k] = parentes(p[k])
        for k in DESCENDENTES:
            if p['pos'] == 1 and p.get(k):
                q[k] = parentes(p[k])
        novas.append(q)

    ficam, troca, imagens = [], {}, {}
    for d in docs:
        if d['_nasc'] or d['_vivo'] and not d['papeis']:
            avisos.append(f'{d["slug"]}: é de gente viva, não entrou nesta versão')
            continue
        antes = esc.trocas
        n = {**esc.tudo(d, ('slug', 'foto', 'link', 'lugar')), '_era': d['slug'], 'slug': f'papel-{len(ficam) + 1}'}
        if d['_vivo'] or esc.trocas > antes:  # a foto e o original mostram o nome
            if d.get('foto'):
                avisos.append(f'{d["slug"]}: cita pessoa viva, a foto não entrou nesta versão')
            n['foto'] = n['link'] = None
        elif d.get('foto'):
            n['foto'] = f'foto-{len(ficam) + 1}'
            imagens[n['foto']] = arqs[d['foto']]
        troca[d['slug']] = n['slug']
        ficam.append(n)

    segue = lambda l: [troca[k] for k in l if k in troca]
    for p in novas:
        for x in p.get('fatos') or []:
            x['docs'] = segue(x['docs'])
        if p.get('passo'):
            p['passo']['docs'] = segue(p['passo']['docs'])
        for x in p.get('pares') or []:
            if x.get('docs'):
                x['docs'] = segue(lista(x['docs']))

    contos = []
    for i, h in enumerate(historias, 1):
        liga = lambda s: re.sub(r'\[\[([\w-]+)\|([^\]]+)\]\]', lambda m: f'[[{troca[m[1]]}|{m[2]}]]' if m[1] in troca else m[2], s)
        h = json.loads(liga(json.dumps(esc.tudo(h, ('slug', 'doc', 'docs')), ensure_ascii=False)))
        for b in h['blocos']:
            if b.get('docs'):
                b['docs'] = segue(b['docs'])
            if b.get('doc'):
                b['doc'] = troca.get(b['doc'])
        contos.append((h, i))
    renome = {h['slug']: f'historia-{i}' for h, i in contos}
    for h, i in contos:
        h['slug'] = f'historia-{i}'
    for p in novas:
        for x in p.get('pares') or []:
            if x.get('hist'):
                x['hist'] = [renome[k] for k in lista(x['hist']) if k in renome]
    return novas, ficam, [h for h, _ in contos], imagens


def mime(b):
    return 'image/png' if b[:4] == b'\x89PNG' else 'image/webp' if b[8:12] == b'WEBP' else 'image/jpeg' if b[:2] == b'\xff\xd8' else None


def redimensionador():
    """Primeiro programa disponível para reduzir fotos: sips (Mac), magick/convert (ImageMagick) ou ffmpeg."""
    # No Windows, "convert" no PATH costuma ser o utilitário de disco System32\convert.exe.
    candidatos = ('sips', 'magick', 'ffmpeg') if sys.platform == 'win32' else ('sips', 'magick', 'convert', 'ffmpeg')
    for nome in candidatos:
        if shutil.which(nome):
            return nome
    return None


def embute(arqs, lado=None, q=None, programa=None):
    """As fotos viram texto dentro da página. Com lado e q, encolhe antes."""
    out = {}
    prog = programa or (redimensionador() if lado else None)
    with tempfile.TemporaryDirectory() as t:
        for i, (nome, f) in enumerate(sorted(arqs.items())):
            b = f.read_bytes()
            if lado and prog:
                s = pathlib.Path(t) / f'{i}.jpg'
                if prog == 'sips':
                    cmd = ['sips', '-Z', str(lado), '-s', 'format', 'jpeg', '-s', 'formatOptions', str(q), str(f), '--out', str(s)]
                elif prog in ('magick', 'convert'):
                    cmd = [prog, str(f), '-resize', f'{lado}x{lado}>', '-quality', str(q), str(s)]
                else:
                    qv = str(max(2, round((100 - q) / 3)))
                    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-i', str(f), '-vf', f"scale='min({lado},iw)':'min({lado},ih)':force_original_aspect_ratio=decrease", '-q:v', qv, str(s)]
                r = subprocess.run(cmd, capture_output=True)
                if r.returncode == 0 and s.is_file() and s.stat().st_size < len(b):
                    b = s.read_bytes()
            out[nome] = f'data:{mime(b)};base64,' + base64.b64encode(b).decode()
    return out


def main(argv=None):
    a = argparse.ArgumentParser(description='Junta os dados e as fotos da família em uma página só, que abre sem internet.')
    a.add_argument('dados', nargs='?', default='dados', help='pasta com pessoas.json e os outros (padrão: ./dados)')
    a.add_argument('fotos', nargs='?', help='pasta das fotos (padrão: fotos, ao lado da pasta dos dados)')
    a.add_argument('saida', nargs='?', help='arquivo que será criado (padrão: arvore.html, ao lado da pasta dos dados)')
    a.add_argument('--sem-vivos', action='store_true', help='troca o nome de quem está vivo por "Pessoa viva" dentro do próprio arquivo')
    o = a.parse_args(argv)
    dados = pathlib.Path(o.dados).resolve()
    fotos = pathlib.Path(o.fotos) if o.fotos else dados.parent / 'fotos'
    saida = pathlib.Path(o.saida) if o.saida else dados.parent / ('arvore-sem-vivos.html' if o.sem_vivos else 'arvore.html')
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    pagina, avisos, n = monta(dados, fotos, o.sem_vivos)
    saida.write_text(pagina, 'utf-8')
    print(f'{saida}  {len(pagina.encode()) / 1048576:.1f} MB. Pessoas: {n["pessoas"]}, documentos: {n["documentos"]}, fotos: {n["fotos"]}, lugares: {n["lugares"]}, histórias: {n["historias"]}.')
    print(f' {n["vivos"]} {"pessoa viva" if n["vivos"] == 1 else "pessoas vivas"}: ' + ('os nomes não estão no arquivo.' if o.sem_vivos else 'só o nome, o sexo e os irmãos estão no arquivo. Para mostrar a outras pessoas, use --sem-vivos.'))
    for x in avisos:
        print(' aviso:', x)


if __name__ == '__main__':
    main()
