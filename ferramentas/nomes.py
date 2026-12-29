#!/usr/bin/env python3
"""Localiza pessoas da família em documentos, inclusive com grafias antigas.

O comando montar cria ou completa minha-familia/nomes.csv a partir dos
dados da árvore. Use anotar para acrescentar uma pessoa ou uma grafia.
A lista abre no Excel e exclui quem pode estar vivo.

O comando texto procura a lista inteira em um arquivo ou pasta. Use quem
para identificar candidatos e formas para consultar variantes, abreviações
e curingas. Confirme cada ocorrência na imagem do documento.

Uso:
    python3 nomes.py montar minha-familia/arvore/dados
    python3 nomes.py anotar "Olívia Imbuia" --forma "Olívia Embuia"
    python3 nomes.py texto papel.txt --procurava "Gaspar Jatobá"
    python3 nomes.py quem "Ant.º Embuia" --ano 1890
    python3 nomes.py formas "Firmina Bem-te-vi"
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import unicodedata
from collections import OrderedDict
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tabela_csv
from buscar_texto import paginas
from grafias import VOGAIS, curingas, expressao, pedacos, variantes

LISTA = Path(__file__).resolve().parent.parent / "minha-familia" / "nomes.csv"
COLUNAS = [
    "nome",
    "outras_formas",
    "sexo",
    "nasceu",
    "morreu",
    "lugares",
    "pais",
    "conjuge",
    "ramo",
    "quem_e",
    "tipo",
    "onde",
]
TIPOS = ("família", "ligado", "não é")
HOJE = dt.date.today().year
VIVO = 110  # sem óbito e com menos que isto, conta como vivo

# O mesmo nome de batismo: grafias, abreviações do escrivão e a forma de
# quem imigrou.
PRENOMES = [
    g.split()
    for g in """
agostinho augostinho agost.o ag.o agostino
alexandre alex.e alessandro
ana anna an.a
andre andrea andreas
antonia ant.a antonietta
antonio ant.o anton
baptista batista bap.ta bapt.a battista
barbara barbora barb.a
bartolomeu bartholomeu barth.eu bartolomeo
benedita benedicta bened.a
benedito benedicto bened.o bened.to
bento b.to benedetto
bernarda
bernardino bern.no bernard.no
bernardo bern.do bernard.o
brigida brizida brisida
caetano caet.o gaetano
candida
candido
carlos carlo karl
catarina catharina cath.a caterina katharina
claudia
claudio
clara
clemente clem.te
cristina christina
cristovao christovao christovam xp.vam
damiao
domingas
domingos dom.os doming.os domenico
eduardo
elisa eliza elisia
emilia em.a
escolastica escholastica scholastica
estacio
estevao estevam est.vam stefano
eugenia
eugenio
eulalia
ezequiel ezechiel
felicia felicidade
felipe filipe philippe phelippe felippe filippo
fernando fern.do ferdinando
florencia
florencio
florinda
francisca fran.ca fr.ca franc.a francesca
francisco fran.co fr.co franc.o francesco franz
gabriel gab.el
gertrudes
goncalo gonsalo g.lo gon.lo
gregorio greg.o
guilherme guilh.e guglielmo wilhelm
helena elena
henrique henr.e enrico heinrich
hermenegildo ermenegildo hermenigildo
ildefonso idelfonso
inacia ignacia ign.a ign.ca
inacio ignacio ign.o ign.co ignazio
ines ignez ignes inez agnes agnese
isabel izabel ysabel iz.el izab.el isab.el isabella elisabetta
jacinta jacintha hyacintha
jacinto jacintho hyacintho
jeronima hyeronima geronima
jeronimo hieronimo hyeronimo geronimo jer.mo jeron.o girolamo
joana joanna joann.a giovanna johanna
joao joam joo j.o joan giovanni johann johannes
joaquim joaq.m joaqm joaq.im gioacchino
joaquina joaq.na joaq.a
jorge giorgio georg
jose joze joseph josef j.e jozeph giuseppe
josefa josepha jozefa jozepha jos.fa giuseppa
jesuina
juliana
juliao juliam
justina
justino
justiniano
leocadia
leonardo
leonor lianor leon.or
lourenco l.co lour.co lorenzo
lucas luca lukas
lucia luzia
luis luiz l.z luigi ludwig
luisa luiza l.za luigia
libania
luciana
luciano
madalena magdalena magd.a maddalena
manoel manuel m.el man.el mel manel
manoela manuela m.la man.la
margarida marg.da margherita margarete
maria m.a mar.a
mariana marianna mar.na marian.a
martinho mart.o martino martin
mateus matheus math.s matteo
micaela michaela
miguel mig.el michele michael
narcisa
narciso
nicolau nic.o nicolao nicola
pascoal paschoal pasquale
paulina
paulino
paulo paolo paul
pedro p.o ped.o pietro peter
petronilha petronila petronilla
quiteria quit.a
rafael raphael raffaele
raimunda raymunda
raimundo raymundo
raquel rachel rachele
rita
rosa roza rosina
salvador salv.or salvatore
sebastiana seb.a bast.a
sebastiao sebastiam seb.am bast.am sebast.am seb.ao
serafim seraphim
silveria sylveria
silverio sylverio
silvestre sylvestre
simao simam
teodora theodora
teodoro theodoro
teresa thereza theresa tereza ther.a th.a teres.a
tomas thomas thomaz tomaz th.az tommaso
teotonio theotonio
tome thome
umbelina
ursula
vicente vic.te vinc.te vincenzo
vitoria victoria
vitorino victorino
""".strip().split("\n")
]
GRUPO: dict[str, int] = {
    forma: i for i, g in enumerate(PRENOMES) for forma in g
}

# Sobrenome ou devoção que meio Brasil tem: sozinho não aponta para ninguém.
COMUNS = {
    "silva",
    "santos",
    "souza",
    "sousa",
    "oliveira",
    "pereira",
    "costa",
    "ferreira",
    "rodrigues",
    "almeida",
    "lima",
    "alves",
    "gomes",
    "ribeiro",
    "carvalho",
    "martins",
    "araujo",
    "barbosa",
    "barros",
    "rocha",
    "dias",
    "nascimento",
    "moreira",
    "nunes",
    "marques",
    "machado",
    "mendes",
    "freitas",
    "cardoso",
    "ramos",
    "goncalves",
    "teixeira",
    "vieira",
    "lopes",
    "fernandes",
    "correia",
    "correa",
    "cunha",
    "melo",
    "mello",
    "azevedo",
    "campos",
    "pinto",
    "borges",
    "reis",
    "castro",
    "monteiro",
    "moura",
    "cruz",
    "batista",
    "baptista",
    "andrade",
    "miranda",
    "coelho",
    "pires",
    "neves",
    "fonseca",
    "farias",
    "xavier",
    "bastos",
    "guimaraes",
    "jesus",
    "conceicao",
    "conceico",
    "assuncao",
    "espirito",
    "santo",
    "santa",
    "sant",
    "santana",
    "anjos",
    "paixao",
    "rosario",
    "amor",
    "divino",
    "gloria",
    "graca",
    "gracas",
    "martires",
    "encarnacao",
    "ressurreicao",
    "trindade",
    "luz",
    "purificacao",
    "natividade",
    "piedade",
    "dores",
    "penha",
    "carmo",
    "rosa",
    "maria",
    "jose",
    "joao",
    "francisco",
    "francisca",
    "antonio",
    "antonia",
    "ana",
    "filho",
    "neto",
    "junior",
    "sobrinho",
}
# Nome de batismo que toda página tem: sozinho, perto de um parente, ainda
# diz pouco.
MUITO_COMUNS = {
    GRUPO[x]
    for x in [
        "maria",
        "ana",
        "antonio",
        "antonia",
        "manoel",
        "jose",
        "joao",
        "francisco",
        "francisca",
        "joaquim",
        "joaquina",
        "pedro",
        "luis",
    ]
}
PARTICULAS = {
    "de",
    "da",
    "do",
    "dos",
    "das",
    "d",
    "di",
    "del",
    "della",
    "von",
    "van",
    "y",
}
PARA = {
    "e",
    "com",
    "filho",
    "filha",
    "filhos",
    "natural",
    "naturais",
    "morador",
    "moradora",
    "moradores",
    "casado",
    "casada",
    "casados",
    "viuvo",
    "viuva",
    "solteiro",
    "solteira",
    "nascido",
    "nascida",
    "baptizado",
    "baptizada",
    "batizado",
    "batizada",
    "por",
    "em",
    "que",
    "foi",
    "foram",
    "sua",
    "seu",
    "mulher",
    "marido",
    "irmao",
    "irma",
    "neto",
    "neta",
    "pai",
    "mae",
    "para",
    "se",
    "ao",
    "aos",
    "na",
    "no",
    "nas",
    "nos",
    "sendo",
    "sao",
    "testemunhas",
    "padrinhos",
    "legitimo",
    "legitima",
}
TITULOS = {
    "d",
    "dona",
    "dom",
    "sr",
    "sra",
    "senhor",
    "senhora",
    "dr",
    "doutor",
    "padre",
    "p.e",
    "frei",
    "soror",
    "capitao",
    "cap.am",
    "cap.m",
    "cap.tm",
    "alferes",
    "tenente",
    "ten.te",
    "major",
    "coronel",
    "cel",
    "sargento",
    "cabo",
    "barao",
    "baronesa",
    "visconde",
    "viscondessa",
    "conde",
    "condessa",
    "professor",
    "professora",
    "comendador",
    "conego",
    "vigario",
}


# ---------- texto ----------


Linha = dict[str, str]
# As fichas JSON de entrada variam entre pessoas, documentos e lugares.
Ficha = dict[str, object]
Sobrenomes = dict[str, dict[str, list[tuple[int, str, str]]]]


class Ocorrencia(TypedDict):
    pagina: int
    forca: int
    grau: int
    inteiro: int
    ini: int
    fim: int
    folha: Pagina
    invertido: bool
    escrito: str
    por: str


def sem_acento(texto: str) -> str:
    """Remove acentos e une palavras, preservando caixa e pontuação."""
    texto = re.sub(
        r"(\w)-\s*\n\s*(\w)", r"\1\2", texto
    )  # palavra partida no fim da linha
    texto = re.sub(
        r"(?<!\w)(?:\w ){3,}\w(?!\w)",
        lambda m: m.group().replace(" ", ""),
        texto,
    )  # M A R I A
    texto = (
        texto.replace("º", "o")
        .replace("ª", "a")
        .replace("°", "o")
        .replace("\u2019", "'")
        .replace("\u02bc", "'")
    )
    texto = "".join(
        c
        for c in unicodedata.normalize("NFD", texto)
        if not unicodedata.combining(c)
    )
    texto = re.sub(r"\b([dD])'(?=\w)", r"\1 ", texto)  # d'Almeida
    texto = re.sub(
        r"\b([Ss])ant[ao]?[ ']+[Aa]nn?a\b", r"\1antana", texto
    )  # Sant'Anna, Santa Anna
    texto = re.sub(r"(?<=\w)['-](?=\w)", "", texto)  # Bem-te-vi vira Bemtevi
    return re.sub(r"\s+", " ", texto)


def limpo(texto: str) -> str:
    return sem_acento(texto or "").lower().strip()


# "M.el", "Fran.co" e "Ant.o" são uma palavra só; o resto da pontuação
# separa nomes.
PEDACO = re.compile(
    r"[A-Za-z]{1,8}\.[a-z]{1,3}(?![A-Za-z])|[A-Za-z0-9]+|[,;:.()\[\]|/\"]"
)


def palavras(nome: str) -> list[str]:
    """Separa o nome e descarta títulos, partículas e comentários."""
    nome = re.sub(r"\(.*?\)|,.*", "", sem_acento(nome or ""))
    p: list[str] = [x for x in PEDACO.findall(nome) if re.match(r"\w", x)]
    if any(x[0].isupper() for x in p):
        p = [x for x in p if x[0].isupper()]
    p = [x.lower() for x in p if x.lower() not in PARTICULAS]
    while len(p) > 1 and p[0] in TITULOS:
        p.pop(0)
    return p


def cortes(palavra: str) -> set[str]:
    """Gera a palavra original e versões com uma letra removida."""
    return {palavra} | {
        palavra[:i] + palavra[i + 1 :] for i in range(len(palavra))
    }


# "Nogr.a", "Med.os" e "Guim.es": letras do começo do sobrenome, ponto e o
# final.
ABREVIADO = re.compile(r"([a-z]{3,})\.([a-z]{1,3})")


def abrevia(escrito: str, sobrenome: str) -> bool:
    """Confere a ordem e o final das letras de uma abreviação."""
    m = ABREVIADO.fullmatch(escrito)
    if (
        not m
        or escrito[0] != sobrenome[0]
        or not sobrenome.endswith(m.group(2))
    ):
        return False
    comeco = iter(sobrenome[: -len(m.group(2))])
    return all(letra in comeco for letra in m.group(1))


def iniciais(palavra: str) -> set[str]:
    """Iniciais admitidas por grafias.expressao, inclusive com H opcional."""
    partes = pedacos(palavra)
    letras: set[str] = {"h"} if partes and partes[0][0] in VOGAIS else set()
    for atual, trocas in partes:
        letras.add(atual[0])
        letras.update(t[0] for t in trocas if t)
        if "" not in trocas:
            break
    return letras


class Leitor:
    """Diz que palavras do texto podem ser cada palavra da lista."""

    def __init__(self, vocabulario: set[str]) -> None:
        self.vocabulario = vocabulario
        self.abreviadas = [v for v in vocabulario if ABREVIADO.fullmatch(v)]
        self.memoria: dict[tuple[str, bool], dict[str, int]] = {}
        self.por_inicial: dict[str, list[str]] = {}
        self.por_corte = {}
        for v in vocabulario:
            self.por_inicial.setdefault(v[:1], []).append(v)
            if len(v) >= 7 and v.isalpha():
                for c in cortes(v):
                    self.por_corte.setdefault(c, []).append(v)

    def formas(self, palavra: str, prenome: bool = False) -> dict[str, int]:
        """Classifica as palavras encontradas pelo tipo de correspondência.

        O valor 0 indica igualdade, 1 indica variante ou abreviação e 2
        indica a troca de uma letra.
        """
        chave = (palavra, prenome)
        if chave not in self.memoria:
            achadas = {}
            if len(palavra) >= 7:
                for c in cortes(palavra):
                    for v in self.por_corte.get(c, ()):
                        achadas[v] = 2
            if len(palavra) > 3 and palavra.isalpha():
                rx = re.compile(expressao(palavra))
                # Em textos curtos é mais barato testar as palavras
                # diretamente.
                if len(self.vocabulario) <= 256:
                    candidatas = self.vocabulario
                else:
                    candidatas = (
                        v
                        for letra in iniciais(palavra)
                        for v in self.por_inicial.get(letra, ())
                    )
                achadas.update((v, 1) for v in candidatas if rx.fullmatch(v))
            if not prenome and len(palavra) > 3:
                for v in self.abreviadas:
                    if abrevia(v, palavra):
                        # "Ferr.a" é Ferreira antes de ser Ferrara: o
                        # sobrenome raro fica em dúvida
                        comum = palavra not in COMUNS and any(
                            abrevia(v, c) for c in COMUNS
                        )
                        achadas[v] = 2 if comum else 1
            if prenome and palavra in GRUPO:
                achadas.update(
                    (v, 1)
                    for v in PRENOMES[GRUPO[palavra]]
                    if v in self.vocabulario
                )
                # João e Joana, Francisco e Francisca: outro grupo é outra
                # pessoa
                achadas = {
                    v: n
                    for v, n in achadas.items()
                    if GRUPO.get(v, GRUPO[palavra]) == GRUPO[palavra]
                }
            if palavra in self.vocabulario:
                achadas[palavra] = 0
            self.memoria[chave] = achadas
        return self.memoria[chave]


# ---------- lista ----------


def partes(campo: str) -> list[str]:
    return [x.strip() for x in (campo or "").split("|") if x.strip()]


def ano_de(valor: object) -> int | None:
    m = re.search(r"\b(1[4-9]\d\d|20\d\d)\b", str(valor or ""))
    return int(m.group()) if m else None


def ler(caminho: str | Path = LISTA) -> list[Linha]:
    return tabela_csv.ler(caminho, COLUNAS, ("nome",), "nome")


def gravar(linhas: list[Linha], caminho: str | Path = LISTA) -> None:
    tabela_csv.gravar(caminho, linhas, COLUNAS)


def pode_estar_viva(nasceu: object, morreu: object) -> bool:
    ano = ano_de(nasceu)
    return (
        ano_de(morreu) in (None, 0) and ano is not None and ano > HOJE - VIVO
    )


def mesma(a: Linha, b: Linha) -> bool:
    """É a mesma linha da lista? Pai e filho com o mesmo nome são duas."""
    if limpo(a["nome"]) != limpo(b["nome"]):
        return False
    if "posição" in a["onde"] and "posição" in b["onde"]:
        return a["onde"] == b["onde"]
    for c in ("nasceu", "pais"):
        if a[c] and b[c] and limpo(a[c]) != limpo(b[c]):
            return False
    return (a["tipo"] == "não é") == (b["tipo"] == "não é")


def completar(velha: Linha, nova: Linha) -> bool:
    """Só preenche o que está vazio e soma formas. Não troca nem apaga."""
    mudou = False
    for c in ("outras_formas", "lugares"):
        tem = {limpo(x) for x in partes(velha[c])} | {limpo(velha["nome"])}
        mais = [x for x in partes(nova[c]) if limpo(x) not in tem]
        if mais:
            velha[c] = "|".join(partes(velha[c]) + mais)
            mudou = True
    for c in COLUNAS:
        if not velha[c] and nova[c]:
            velha[c], mudou = nova[c], True
    return mudou


def linha(nome: str, **campos: object) -> Linha:
    x = dict.fromkeys(COLUNAS, "")
    x.update({k: str(v) for k, v in campos.items() if v})
    x["nome"], x["tipo"] = nome.strip(), x["tipo"] or "família"
    return x


def uma_pessoa(nome: str) -> bool:
    """Verifica se o nome identifica uma só pessoa."""
    return (
        nome.count(",") < 2
        and not re.search(r"\se\s+[A-ZÀ-Ý]", nome)
        and bool(palavras(nome))
    )


def anos_do_resumo(texto: str) -> tuple[int | None, int | None]:
    """Extrai os anos de nascimento e óbito do resumo da pessoa.

    Um casamento posterior ao nascimento não indica óbito. Um intervalo
    que registra apenas quando a pessoa foi citada não define sua vida.
    """
    t = str(texto or "")
    ano = r"\b(?:1[4-9]\d\d|20\d\d)\b"
    todos = [int(a) for a in re.findall(ano, t)]
    if not todos:
        return None, None
    fim = re.search(r"\b(?:morr|falec)\w*[^,;.]*", t, re.IGNORECASE)
    outro = re.match(
        r"\W*(?:(?:já )?(?:morr|falec)|citad|casad|casou|viveu|vivia)",
        t,
        re.IGNORECASE,
    )
    faixa = re.search(
        (
            rf"({ano})\??\s*(?:a|até|-|\u2013)\s*(?:(?:por volta|cerca|"
            rf"antes|depois) de |após |c\. ?)?({ano})"
        ),
        t,
    )
    no_fim = [int(a) for a in re.findall(ano, fim.group())] if fim else []
    if no_fim:
        morreu = no_fim[-1]
    elif fim and re.search(r"beb[êe]", fim.group(), re.IGNORECASE):
        morreu = todos[-1]
    else:
        morreu = (
            int(faixa.group(2))
            if faixa
            and not outro
            and not re.search(
                r"\bentre\s*$", t[: faixa.start()], re.IGNORECASE
            )
            else None
        )
    return None if outro else todos[0], morreu


def _ficha(valor: object, campo: str) -> Ficha:
    """Valida um objeto JSON sem expor o conteúdo nos erros."""
    if not isinstance(valor, dict):
        raise ValueError(f"Esperado um objeto em {campo}.")
    return {k: v for k, v in valor.items() if isinstance(k, str)}


def _fichas(dados: Ficha, campo: str) -> Iterator[Ficha]:
    """Percorre uma lista opcional de fichas sem descartar dados inválidos."""
    itens = dados.get(campo)
    if itens is None:
        return
    if not isinstance(itens, list):
        raise ValueError(f"Esperada uma lista em {campo}.")
    for item in itens:
        yield _ficha(item, campo)


def _texto(dados: Ficha, campo: str) -> str:
    """Obtém um campo textual obrigatório da árvore."""
    valor = dados.get(campo)
    if not isinstance(valor, str):
        raise ValueError(f"Esperado um texto em {campo}.")
    return valor


def da_arvore(pasta: str | Path) -> tuple[list[Linha], int, list[str]]:
    """Lê as fichas da árvore para montar a lista de nomes.

    Args:
        pasta: Diretório com pessoas, documentos, lugares e família em JSON.

    Returns:
        Uma tupla com linhas individuais, pessoas possivelmente vivas e
        nomes coletivos que ainda precisam ser separados.

    Raises:
        ValueError: Se os arquivos contiverem dados malformados.
    """

    def abre(nome: str) -> Ficha:
        p = Path(pasta) / nome
        return (
            _ficha(json.loads(p.read_text("utf-8")), nome)
            if p.exists()
            else {}
        )

    arvore_dir = str(Path(__file__).resolve().parent / "arvore")
    if arvore_dir not in sys.path:
        sys.path.insert(0, arvore_dir)
    import monta as _monta

    dados = abre("pessoas.json")
    docs = list(_fichas(abre("documentos.json"), "documentos"))
    lugares = {
        _texto(x, "slug"): _texto(x, "nome")
        for x in _fichas(abre("lugares.json"), "lugares")
    }
    familia = abre("familia.json")
    ramos = {
        int(k): str(_ficha(v, "ramos").get("nome") or "")
        for k, v in _ficha(familia.get("ramos") or {}, "ramos").items()
    }
    omitidos = familia.get("fora") or []
    if not isinstance(omitidos, list):
        raise ValueError("Esperada uma lista de posições em fora.")
    fora = {q for q in omitidos if isinstance(q, int) and q > 1}
    gente: dict[int, Ficha] = {}
    for pessoa in _fichas(dados, "pessoas"):
        posicao = pessoa.get("pos")
        if (
            not isinstance(posicao, int)
            or isinstance(posicao, bool)
            or posicao < 1
        ):
            raise ValueError("Posição inválida em pessoas.json.")
        gente[posicao] = pessoa
    linhas: list[Linha] = []
    vivos = 0

    def e_fora(pos: int) -> bool:
        while pos > 1:
            if pos in fora:
                return True
            pos >>= 1
        return False

    # Resolve grupos de implexo (mesmo_que) antes de aplicar 'fora',
    # quebrando ciclos
    # para que ninguém vivo entre na lista nem ciclos apaguem pessoas
    # falecidas.
    raiz_por_pos = {}
    for pos, p in gente.items():
        mq = p.get("mesmo_que")
        if (
            not isinstance(mq, int)
            or isinstance(mq, bool)
            or mq == pos
            or mq not in gente
        ):
            raiz_por_pos[pos] = pos
            continue
        vistos, atual = {pos}, mq
        while atual in gente:
            prox = gente[atual].get("mesmo_que")
            if (
                not isinstance(prox, int)
                or isinstance(prox, bool)
                or prox not in gente
            ):
                break
            if prox in vistos:
                atual = pos
                break
            vistos.add(prox)
            atual = prox
        raiz_por_pos[pos] = atual

    grupos_mq = {}
    for pos, p in gente.items():
        grupos_mq.setdefault(raiz_por_pos[pos], []).append(p)

    # Duas fichas que apontam uma para a outra não têm raiz comum, mas são a
    # mesma pessoa: se uma está viva, as duas estão.
    ligadas = {pos: {pos} for pos in gente}
    for pos, p in gente.items():
        mq = p.get("mesmo_que")
        if (
            isinstance(mq, int)
            and not isinstance(mq, bool)
            and mq in gente
            and ligadas[mq] is not ligadas[pos]
        ):
            ligadas[pos] |= ligadas[mq]
            for q in ligadas[mq]:
                ligadas[q] = ligadas[pos]

    grupo_vivo = {}
    for raiz_g in grupos_mq:
        membros = [gente[q] for q in sorted(ligadas[raiz_g])]
        if any(m.get("vivo") is True for m in membros):
            grupo_vivo[raiz_g] = True
        else:
            grupo_vivo[raiz_g] = (
                _monta.parece_viva_grupo(membros, docs, HOJE) is not None
            )

    def viva(
        x: Ficha, nasceu: int | None, morreu: int | str | None, geracao: int
    ) -> bool:
        if x.get("vivo") is not None:
            return bool(x["vivo"])
        # "entre 1900 e 1950" vale 1950; "depois de 1900" vale como sem data
        if nasceu is not None and nasceu != 0:
            nasceu = _monta.nasceu_ate(
                HOJE,
                nasceu,
                _ficha(x.get("nasc") or {}, "nasc").get("texto"),
                x.get("anos"),
            )
        return morreu in (None, "", 0) and (
            nasceu > HOJE - VIVO
            if nasceu is not None and nasceu != 0
            else geracao <= 3
        )

    def anos(x: Ficha) -> tuple[int | None, int | str | None]:
        n = _ficha(x.get("nasc") or {}, "nasc")
        m = _ficha(x.get("morte") or {}, "morte")
        nasceu, morreu = (
            _monta.ano_de(n.get("ano")),
            _monta.ano_de(m.get("ano")) or ("sim" if m.get("texto") else None),
        )
        texto = str(x.get("anos") or "")
        n_resumo, m_resumo = anos_do_resumo(texto)
        return nasceu or n_resumo, morreu or m_resumo or (
            "sim" if _monta.tem_morte(texto) else None
        )

    def nome_de(pos: int) -> str:
        p = gente.get(pos)
        if (
            p is None
            or e_fora(pos)
            or grupo_vivo.get(raiz_por_pos.get(pos, pos), False)
        ):
            return ""
        return _texto(p, "nome")

    def ramo_de(pos: int) -> str:
        while pos > 7:
            pos //= 2
        if pos < 4:
            return ""
        return ramos.get(pos) or (
            str(gente[pos]["nome"]).split()[-1] if pos in gente else ""
        )

    grupos_ja_lancados = set()
    for pos, p in sorted(gente.items()):
        if e_fora(pos):
            continue
        raiz_g = raiz_por_pos[pos]
        if pos != raiz_g and not e_fora(raiz_g):
            continue
        if raiz_g in grupos_ja_lancados:
            continue
        grupos_ja_lancados.add(raiz_g)
        nasceu, morreu = anos(p)
        pais = "|".join(
            x for x in (nome_de(pos * 2), nome_de(pos * 2 + 1)) if x
        )
        pares = [
            _texto(x, "nome")
            for x in _fichas(p, "pares")
            if not viva(x, *anos(x), pos.bit_length())
        ]
        p_vivo = grupo_vivo[raiz_g]
        if p_vivo:
            vivos += 1
        else:
            eventos = [
                _ficha(p.get("nasc") or {}, "nasc"),
                _ficha(p.get("morte") or {}, "morte"),
                *_fichas(p, "fatos"),
            ]
            onde = {
                lugares.get(str(f.get("lugar") or ""), "") for f in eventos
            }
            variantes_nome = p.get("outros_nomes") or []
            if not isinstance(variantes_nome, list):
                raise ValueError("Esperada uma lista em outros_nomes.")
            mulher = p.get("sexo") == "F" if p.get("sexo") else pos % 2
            geracao = {
                3: ("avô", "avó"),
                4: ("bisavô", "bisavó"),
                5: ("trisavô", "trisavó"),
            }.get(pos.bit_length(), ("antepassado", "antepassada"))[
                bool(mulher)
            ]
            linhas.append(
                linha(
                    _texto(p, "nome"),
                    outras_formas="|".join(variantes_nome),
                    sexo=p.get("sexo"),
                    nasceu=nasceu,
                    morreu=morreu if morreu != "sim" else "",
                    lugares="|".join(sorted(x for x in onde if x)),
                    pais=pais,
                    conjuge="|".join(
                        x
                        for x in [nome_de(pos ^ 1) if pos > 1 else "", *pares]
                        if x
                    ),
                    ramo=ramo_de(pos),
                    quem_e=geracao,
                    onde=f"árvore, posição {pos}",
                )
            )

        def desce_filhos(
            genitor: Ficha,
            filhos: object,
            geracao_pai: int,
            pos: int = pos,
        ) -> None:
            nonlocal vivos
            if not isinstance(filhos, list):
                return
            for filho in filhos:
                if not isinstance(filho, dict) or not filho.get("nome"):
                    continue
                fn, fm = anos(filho)
                ger_filho = max(1, geracao_pai - 1)
                if viva(filho, fn, fm, ger_filho):
                    vivos += 1
                    continue
                pai_nome = (
                    "" if genitor.get("vivo") else _texto(genitor, "nome")
                )
                rot_filho = (
                    "filha de" if filho.get("sexo") == "F" else "filho de"
                )
                quem_f = f"{rot_filho} {pai_nome}" if pai_nome else "parente"
                linhas.append(
                    linha(
                        _texto(filho, "nome"),
                        sexo=filho.get("sexo"),
                        nasceu=fn,
                        morreu=fm if fm != "sim" else "",
                        pais=pai_nome,
                        ramo=ramo_de(pos),
                        quem_e=quem_f,
                    )
                )
                desce_filhos(filho, filho.get("filhos"), ger_filho)

        grupos = [
            ("irmaos", pais, "", "irmão de"),
            (
                "pares",
                "",
                "" if p_vivo else _texto(p, "nome"),
                "teve filhos com",
            ),
            ("irmaos_e_filhos", "", "", None),
        ]
        for campo, dos_pais, par, rotulo in grupos:
            for x in _fichas(p, campo):
                n, m = anos(x)
                eh_vivo = viva(x, n, m, pos.bit_length())
                if eh_vivo:
                    vivos += 1
                else:
                    filiacao = dos_pais
                    if x.get("lado") or x.get(
                        "par"
                    ):  # meio-irmão: só o pai ou a mãe que é o mesmo
                        filiacao = (
                            nome_de(pos * 2 + (x.get("lado") == "mae"))
                            if x.get("lado")
                            else ""
                        )
                    diz = (
                        "irmã de"
                        if campo == "irmaos" and x.get("sexo") == "F"
                        else rotulo
                    )
                    quem = (
                        f"{diz} {p['nome']}"
                        if diz is not None
                        else f"{x.get('relacao') or 'parente'} ({p['nome']})"
                    )
                    if (
                        p_vivo
                    ):  # o nome de quem está vivo não entra nem de lado
                        quem = "parente"
                    linhas.append(
                        linha(
                            _texto(x, "nome"),
                            sexo=x.get("sexo"),
                            nasceu=n,
                            morreu=m if m != "sim" else "",
                            pais=filiacao,
                            conjuge=par,
                            ramo=ramo_de(pos),
                            quem_e=quem,
                        )
                    )
                desce_filhos(
                    {**x, "vivo": eh_vivo}, x.get("filhos"), pos.bit_length()
                )
    linhas.extend(
        linha(
            _texto(x, "nome"),
            tipo="não é",
            quem_e=x.get("motivo") or x.get("situacao") or "descartado",
        )
        for x in _fichas(dados, "descartados")
    )
    for d in docs:
        for x in _fichas(d, "papeis"):
            if x.get("nome") and not x.get("pos"):
                # adulto num papel de menos de 95 anos ainda pode estar vivo
                ano_doc = d.get("ano")
                if (
                    not isinstance(ano_doc, int)
                    or isinstance(ano_doc, bool)
                    or not ano_doc
                    or ano_doc > HOJE - VIVO + 15
                ):
                    vivos += 1
                else:
                    linhas.append(
                        linha(
                            _texto(x, "nome"),
                            tipo="ligado",
                            lugares=lugares.get(str(d.get("lugar") or ""), ""),
                            quem_e=(
                                f"{x.get('papel') or 'citado'}, {d['titulo']}"
                            ),
                        )
                    )
    return (
        [x for x in linhas if uma_pessoa(x["nome"])],
        vivos,
        [x["nome"] for x in linhas if not uma_pessoa(x["nome"])],
    )


# ---------- procurar ----------


class Pessoa:
    def __init__(self, dados: Linha) -> None:
        self.dados = dados
        self.nome, self.tipo = dados["nome"], dados["tipo"]
        self.nasceu, self.morreu = (
            ano_de(dados["nasceu"]),
            ano_de(dados["morreu"]),
        )
        self.formas = [
            palavras(n) for n in [self.nome, *partes(dados["outras_formas"])]
        ]
        self.formas = [f for f in self.formas if f]
        if dados["sexo"] != "M":  # mulher aparece com o sobrenome do marido
            sufixos = {
                "filho",
                "neto",
                "junior",
                "sobrinho",
                "segundo",
                "terceiro",
            }
            for c in partes(dados["conjuge"]):
                pc = palavras(c)
                while len(pc) > 1 and pc[-1] in sufixos:
                    pc.pop()
                if len(pc) > 1 and self.formas:
                    self.formas.append([self.formas[0][0], pc[-1]])
        self.perto = {
            limpo(x) for c in ("pais", "conjuge") for x in partes(dados[c])
        }

    def rotulo(self) -> str:
        d = self.dados
        vida = (
            f"{d['nasceu'] or '?'} a {d['morreu'] or '?'}"
            if d["nasceu"] or d["morreu"]
            else ""
        )
        return ", ".join(
            x
            for x in (
                self.nome,
                vida,
                d["quem_e"],
                f"ramo {d['ramo']}" if d["ramo"] else "",
            )
            if x
        )

    def no_ano(self, ano: int | None) -> tuple[bool, str]:
        """O que o ano do papel diz: (pode ser?, aviso)."""
        if ano is None or ano == 0:
            return True, ""
        if (
            self.nasceu is not None
            and self.nasceu != 0
            and ano < self.nasceu - 2
        ):
            return (
                False,
                (
                    f"o papel é de {ano} e a pessoa nasceu em "
                    f"{self.nasceu}: deve ser outra"
                ),
            )
        if (
            self.morreu is not None
            and self.morreu != 0
            and ano > self.morreu + 1
        ):
            return (
                True,
                (
                    f"já tinha morrido em {ano}: pode estar citada como "
                    "falecida, ou ser outra"
                ),
            )
        if (
            self.nasceu is not None
            and self.nasceu != 0
            and ano < self.nasceu + 14
        ):
            return (
                True,
                (
                    f"era criança em {ano} (nasceu em {self.nasceu}): "
                    "não pode ser noivo, padrinho nem testemunha"
                ),
            )
        return True, ""


class Pagina:
    def __init__(self, texto: str) -> None:
        self.texto = sem_acento(texto)
        self.itens = [
            (m.group(), m.start(), m.end())
            for m in PEDACO.finditer(self.texto)
        ]
        self.baixo = [x[0].lower() for x in self.itens]
        self.anos = [
            (k, int(x))
            for k, x in enumerate(self.baixo)
            if re.fullmatch(r"1[5-9]\d\d|20[0-4]\d", x)
        ]

    def trecho(self, i: int, j: int, antes: int = 70, depois: int = 90) -> str:
        a, b = self.itens[i][1], self.itens[j][2]
        return self.texto[max(0, a - antes) : b + depois].strip()

    def ano_perto(self, i: int) -> int | None:
        """O ano mais novo escrito ali perto ou, se não há, na página."""
        perto = [a for k, a in self.anos if abs(k - i) <= 40]
        return max(perto or [a for _, a in self.anos], default=None)

    def sobrenome(self, i: int) -> str:
        """Distingue sobrenomes de "mor.es" e "nat.al"."""
        return (
            ""
            if "." in self.baixo[i] and self.itens[i][0][0].islower()
            else self.baixo[i]
        )

    def nome_a_partir(self, i: int, maximo: int = 5) -> list[int]:
        """Localiza as palavras do nome até a pontuação ou "filho de"."""
        saida, j = [i], i + 1
        while j < len(self.itens) and len(saida) <= maximo:
            w = self.baixo[j]
            if w in PARTICULAS:
                j += 1
                continue
            if (
                w == "."
                and len(self.baixo[j - 1]) <= 4
                and self.baixo[j - 1] not in PARTICULAS
            ):  # "Ant. Jatobá"
                j += 1
                continue
            if not re.match(r"[a-z]", w) or w in PARA:
                break
            saida.append(j)
            j += 1
        return saida


def procurar(
    paginas_do_texto: Iterable[tuple[int, str]],
    pessoas: list[Pessoa],
    ano: int | None = None,
) -> tuple[dict[int, list[Ocorrencia]], Sobrenomes]:
    """Procura pessoas e sobrenomes nas páginas de um documento.

    Args:
        paginas_do_texto: Pares de número da página e texto.
        pessoas: Lista de pessoas a procurar, com grafias e parentes.
        ano: Ano do documento. Se omitido, usa os anos da página para
            excluir pessoas que ainda não tinham nascido.

    Returns:
        Uma tupla com as ocorrências por pessoa e os sobrenomes isolados.
    """
    folhas = [(n, Pagina(t)) for n, t in paginas_do_texto]
    leitor = Leitor(
        {w for _, f in folhas for w in f.baixo if re.match(r"[a-z]", w)}
    )
    achados: OrderedDict[int, list[Ocorrencia]] = OrderedDict(
        (id(p), []) for p in pessoas
    )
    soltos = {}
    por_nome = {}
    for p in pessoas:
        por_nome.setdefault(limpo(p.nome), []).append(p)
    # Cônjuge, pais e filhos de cada um, nos dois sentidos
    parentes = {
        id(p): [q for n in p.perto for q in por_nome.get(n, ())]
        for p in pessoas
    }
    for p in pessoas:
        for n in p.perto:
            for q in por_nome.get(n, ()):
                if p not in parentes[id(q)]:
                    parentes[id(q)].append(p)
    primeiros = {
        id(p): {
            w
            for forma in p.formas
            for w, g in leitor.formas(forma[0], prenome=True).items()
            if g < 2
        }
        for p in pessoas
    }

    # Que pessoas começam com cada palavra do texto, e que sobrenomes raros
    # existem na lista
    inicio, raros = {}, {}
    sobrenomes = {
        forma[-1] for p in pessoas for forma in p.formas if len(forma) > 1
    }
    for p in pessoas:
        for forma in p.formas:
            for w, grau in leitor.formas(forma[0], prenome=True).items():
                if grau < 2:
                    inicio.setdefault(w, []).append((p, forma, grau))
            if p.tipo == "família":
                for s in forma[1:]:
                    if (
                        s in sobrenomes
                        and s not in COMUNS
                        and s not in GRUPO
                        and len(s) > 2
                    ):
                        for w, grau in leitor.formas(s).items():
                            if grau < 2:
                                raros.setdefault(w, set()).add(s)

    for numero, f in folhas:
        usados, da_pagina = set(), {}
        for i, w in enumerate(f.baixo):
            if w not in inicio:
                continue
            seguinte = f.nome_a_partir(i)[1:]
            for p, forma, grau_nome in inicio[w]:
                resto = forma[1:]
                if not resto:
                    continue
                achadas = {}
                for s in resto:
                    formas = leitor.formas(s)
                    for j in seguinte:
                        if f.sobrenome(j) in formas and j not in achadas:
                            achadas[j] = (s, formas[f.baixo[j]])
                            break
                invertido = False
                if (
                    not achadas
                    and i >= 2
                    and f.baixo[i - 1] == ","
                    and f.sobrenome(i - 2) in leitor.formas(resto[-1])
                ):
                    achadas[i - 2] = (
                        resto[-1],
                        leitor.formas(resto[-1])[f.baixo[i - 2]],
                    )  # "Jatobá, Bento"
                    invertido = True
                ditas = {s for s, _ in achadas.values()}
                raras = {
                    s
                    for s in ditas
                    if s in sobrenomes and s not in COMUNS and s not in GRUPO
                }
                if not ditas or not (resto[-1] in ditas or raras):
                    continue
                pior = max([grau_nome] + [g for _, g in achadas.values()])
                # nome raro, ou o nome inteiro batendo; senão é um entre
                # milhares
                forca = 3 if raras or len(ditas) >= 2 else 1
                if pior == 2:
                    forca -= 1
                sobra = f.baixo[seguinte[-1]] if seguinte else ""
                if (
                    not invertido
                    and seguinte[-1:]
                    and seguinte[-1] not in achadas
                    and sobra not in COMUNS
                    and sobra not in GRUPO
                    and "." not in sobra
                ):
                    forca -= 1  # termina em outro sobrenome
                if forca < 1 or (
                    ano in (None, 0) and not p.no_ano(f.ano_perto(i))[0]
                ):
                    continue
                fim = max([i, *achadas])
                ini = min([i, *achadas])
                antigo = da_pagina.get(id(p), {}).get(i)
                inteiro = len(ditas) / len(resto)
                if antigo and (
                    antigo["forca"],
                    antigo["inteiro"],
                    -antigo["grau"],
                ) >= (
                    forca,
                    inteiro,
                    -pior,
                ):
                    continue
                da_pagina.setdefault(id(p), {})[i] = {
                    "pagina": numero,
                    "forca": forca,
                    "grau": pior,
                    "inteiro": inteiro,
                    "ini": ini,
                    "fim": fim,
                    "folha": f,
                    "invertido": invertido,
                    "escrito": f.texto[f.itens[ini][1] : f.itens[fim][2]],
                    "por": "",
                }
                usados.update(achadas)

        # Casal, pais e filhos: o primeiro nome perto do parente vale mais
        # que sozinho
        for p in pessoas if da_pagina else ():
            vizinhos = [q for q in parentes[id(p)] if id(q) in da_pagina]
            certos = [
                a
                for q in vizinhos
                for a in da_pagina.get(id(q), {}).values()
                if a["forca"] >= 3
            ]
            quem = {
                id(a): q.nome
                for q in vizinhos
                for a in da_pagina.get(id(q), {}).values()
            }
            if not certos:
                continue
            for i, a in da_pagina.get(id(p), {}).items():
                perto = [
                    c
                    for c in certos
                    if abs(c["ini"] - i) <= 40 and c["ini"] != a["ini"]
                ]
                if perto:
                    a["forca"], a["por"] = 4, f"perto de {quem[id(perto[0])]}"
            if p.formas and not da_pagina.get(id(p)):
                prenomes = primeiros[id(p)]
                conhecidas = {
                    w
                    for forma in p.formas
                    for s in forma
                    for w in leitor.formas(s)
                }
                comum = any(GRUPO.get(w) in MUITO_COMUNS for w in prenomes)
                for c in certos:
                    if c["por"].startswith("só") or (
                        ano in (None, 0)
                        and not p.no_ano(f.ano_perto(c["ini"]))[0]
                    ):
                        continue
                    volta = 8 if comum else 25
                    faixa = [
                        j
                        for j in range(
                            max(0, c["ini"] - volta),
                            min(len(f.itens), c["fim"] + volta + 1),
                        )
                        if f.baixo[j] in prenomes
                        and not c["ini"] <= j <= c["fim"]
                    ]
                    # com outro sobrenome depois, é outra pessoa
                    faixa = [
                        j
                        for j in faixa
                        if f.itens[j][0][0].isupper()
                        and all(
                            f.baixo[k] in conhecidas
                            or f.baixo[k] in COMUNS
                            or f.baixo[k] in GRUPO
                            or f.baixo[k] == "tal"
                            for k in f.nome_a_partir(j)[1:]
                        )
                    ]
                    if faixa:
                        j = min(faixa, key=lambda j: abs(j - c["ini"]))
                        nome = f.nome_a_partir(j)
                        da_pagina.setdefault(id(p), {})[j] = {
                            "pagina": numero,
                            "forca": 2,
                            "grau": 1,
                            "inteiro": 0,
                            "ini": j,
                            "fim": nome[-1],
                            "folha": f,
                            "invertido": False,
                            "escrito": f.texto[
                                f.itens[j][1] : f.itens[nome[-1]][2]
                            ],
                            "por": (
                                f"só o primeiro nome, perto de {quem[id(c)]}"
                            ),
                        }
                        break
        for chave, casos in da_pagina.items():
            achados[chave] += casos.values()

        # Sobrenome raro da família com um primeiro nome que não está na lista
        for i, w in enumerate(f.baixo):
            if w not in raros or i in usados or not f.itens[i][0][0].isupper():
                continue
            j, nome = i - 1, [i]
            while (
                j >= 0
                and len(nome) < 5
                and (
                    f.baixo[j] in PARTICULAS
                    or (
                        f.itens[j][0][0].isupper()
                        and f.baixo[j] not in PARA
                        and f.baixo[j] not in TITULOS
                    )
                )
            ):
                if f.baixo[j] not in PARTICULAS:
                    nome.append(j)
                j -= 1
            if (
                len(nome) == 1
                and i + 2 < len(f.itens)
                and f.baixo[i + 1] == ","
                and f.itens[i + 2][0][0].isupper()
            ):
                nome = [i + 2, i]  # "Jatobá, Tomé"
            if len(nome) == 1:
                continue
            a, b = min(nome), max(nome)
            escrito = f.texto[f.itens[a][1] : f.itens[b][2]]
            soltos.setdefault(min(raros[w]), OrderedDict()).setdefault(
                escrito.lower(), []
            ).append((numero, escrito, f.trecho(a, b)))
    return achados, soltos


# ---------- comandos ----------


def abrir_lista(args: argparse.Namespace) -> list[Linha]:
    if not Path(args.lista).exists():
        sys.exit(
            f"Ainda não há lista em {args.lista}. Copie "
            "modelos/nomes.csv para lá, ou use: nomes.py montar "
            "PASTA-DOS-DADOS"
        )
    return ler(args.lista)


def achar(linhas: list[Linha], nome: str) -> list[Linha]:
    return [
        x
        for x in linhas
        if limpo(nome)
        in {limpo(n) for n in [x["nome"], *partes(x["outras_formas"])]}
    ]


def cmd_montar(args: argparse.Namespace) -> None:
    if not (Path(args.dados) / "pessoas.json").exists():
        sys.exit(f"Não achei pessoas.json em {args.dados}")
    try:
        novas, vivos, juntos = da_arvore(args.dados)
    except ValueError as erro:
        sys.exit(f"Não foi possível ler a árvore. {erro}")
    with tabela_csv.trava(args.lista):
        lista = ler(args.lista) if Path(args.lista).exists() else []
        entrou = mudou = 0
        for nova in novas:
            igual = next((x for x in lista if mesma(x, nova)), None)
            if igual is None:
                lista.append(nova)
                entrou += 1
            else:
                mudou += completar(igual, nova)
        Path(args.lista).parent.mkdir(parents=True, exist_ok=True)
        gravar(lista, args.lista)
    print(
        f"{args.lista}: {len(lista)} pessoas. Entraram {entrou}, "
        f"completei {mudou}, nada foi apagado."
    )
    if vivos:
        print(f"{vivos} ficaram de fora: estão vivas, ou podem estar.")
    if juntos:
        print(
            "Mais de uma pessoa na mesma linha. Ponha uma por vez, com anotar:"
        )
        for x in juntos:
            print(f"  {x}")


def cmd_anotar(args: argparse.Namespace) -> None:
    nova = linha(
        args.nome,
        outras_formas="|".join(args.forma),
        sexo=args.sexo,
        nasceu=args.nasceu,
        morreu=args.morreu,
        lugares="|".join(args.lugar),
        pais="|".join(args.pai_ou_mae),
        conjuge="|".join(args.conjuge),
        ramo=args.ramo,
        quem_e=args.quem,
        onde=args.onde,
    )
    nova["tipo"] = args.tipo or ""
    with tabela_csv.trava(args.lista):
        lista = ler(args.lista) if Path(args.lista).exists() else []
        iguais = [] if args.novo else achar(lista, args.nome)
        if len(iguais) > 1:
            for x in iguais:
                print("  " + Pessoa(x).rotulo())
            sys.exit(
                "Há mais de uma pessoa com esse nome. Mude no "
                "arquivo, ou use --novo se for outra."
            )
        if pode_estar_viva(args.nasceu, args.morreu):
            obito = ano_de(iguais[0]["morreu"]) if iguais else None
            nascimento = ano_de(args.nasceu)
            if (
                obito is None
                or obito == 0
                or nascimento is None
                or obito < nascimento
            ):
                sys.exit(
                    f"{args.nome} nasceu há menos de {VIVO} anos e "
                    "não tem óbito compatível. Pode estar viva: "
                    "não entra na lista."
                )
        if iguais:
            nova["nome"] = iguais[0]["nome"]
            divergencias = []
            for campo, nome in (("nasceu", "Nascimento"), ("morreu", "Óbito")):
                antes, agora = iguais[0][campo], nova[campo]
                if antes and agora and antes != agora:
                    divergencias.append(
                        f"{nome}: mantive {antes}, recebi {agora}."
                    )
            if completar(iguais[0], nova):
                diz = "Completei"
            else:
                diz = "Confira as datas de" if divergencias else "Nada novo em"
            mudou_tipo = args.tipo and iguais[0]["tipo"] != args.tipo
            if mudou_tipo:
                print(f'Era "{iguais[0]["tipo"]}", agora é "{args.tipo}".')
                iguais[0]["tipo"] = args.tipo
            print(f"{diz}: {Pessoa(iguais[0]).rotulo()}")
            if divergencias:
                print(*divergencias, sep="\n")
                print(
                    "Confira a fonte antes de corrigir a lista em "
                    f"{args.lista}."
                )
        else:
            nova["tipo"] = args.tipo or "família"
            lista.append(nova)
            print(f"Entrou: {Pessoa(nova).rotulo()}")
        Path(args.lista).parent.mkdir(parents=True, exist_ok=True)
        gravar(lista, args.lista)


def arquivos_de_texto(caminhos: Iterable[str | Path]) -> Iterator[Path]:
    for c in map(Path, caminhos):
        if c.is_dir():
            yield from sorted(
                p
                for p in c.rglob("*")
                if p.suffix.lower() in (".txt", ".md") and p.is_file()
            )
        elif c.exists():
            yield c
        else:
            print(f"Não achei {c}", file=sys.stderr)


GRAU = {
    0: "",
    1: "grafia diferente da lista",
    2: "uma letra trocada, pode ser outra palavra",
}


def mostrar(
    p: Pessoa,
    casos: list[Ocorrencia],
    ano: int | None,
    maximo: int,
    sinal: str = "p.",
) -> None:
    casos = sorted(
        casos,
        key=lambda a: (-a["forca"], -a["inteiro"], a["grau"], a["pagina"]),
    )
    _, aviso = p.no_ano(ano)
    folhas = sorted({a["pagina"] for a in casos})
    lugar = (
        f"{sinal} {', '.join(map(str, folhas[:12]))}"
        f"{' ...' if len(folhas) > 12 else ''}"
    )
    print(f"  {p.rotulo()}\n      {len(casos)} vez(es), {lugar}")
    if aviso:
        print(f"      atenção: {aviso}")
    for a in casos[:maximo]:
        por = "; ".join(
            x
            for x in (
                a["por"],
                GRAU[a["grau"]] if not a["por"].startswith("só") else "",
            )
            if x
        )
        print(
            (
                f"      {sinal} {a['pagina']}: ..."
                f"{a['folha'].trecho(a['ini'], a['fim'])}..."
            )
            + (f"  [{por}]" if por else "")
        )
    if len(casos) > maximo:
        print(f"      e mais {len(casos) - maximo} (use --max)")


def cmd_texto(args: argparse.Namespace) -> None:
    lista = abrir_lista(args)
    pessoas = [Pessoa(x) for x in lista]
    alvo = {
        id(p)
        for n in args.procurava
        for p in pessoas
        if p.dados in achar(lista, n)
    }
    for n in args.procurava:
        if not achar(lista, n):
            print(
                f"Aviso: {n} não está na lista. Ponha com: nomes.py "
                f'anotar "{n}"'
            )
    if args.so:
        so = {limpo(n) for n in args.so}
        pessoas = [
            p
            for p in pessoas
            if so
            & {limpo(n) for n in [p.nome, *partes(p.dados["outras_formas"])]}
        ]
        if not pessoas:
            sys.exit("Ninguém da lista com esse nome.")
    vistos = 0
    for arquivo in arquivos_de_texto(args.arquivos):
        texto = arquivo.read_text("utf-8", errors="replace")
        tabela = arquivo.suffix.lower() in (
            ".tsv",
            ".csv",
        )  # cada linha é um registro, cada coluna um nome
        folhas = (
            [
                (n, re.sub(r"[\t;]", " | ", x))
                for n, x in enumerate(texto.split("\n"), 1)
                if x.strip()
            ]
            if tabela
            else paginas(texto)
        )
        sinal = "linha" if tabela else "p."
        letras = len(re.sub(r"\s", "", texto))
        m = re.match(r"c?(1[4-9]\d\d|20\d\d)_", arquivo.name)
        ano = args.ano or (int(m.group(1)) if m else None)
        achados, soltos = procurar(folhas, pessoas, ano)
        grupos = {
            "alvo": [],
            "outros": [],
            "comuns": [],
            "impossiveis": [],
            "descartados": [],
        }
        for p in pessoas:
            casos = achados[id(p)]
            if (
                len(casos) > 25
                # nome que se repete no livro inteiro: fica só com o nome
                # completo
            ):
                casos = [
                    a for a in casos if a["inteiro"] == 1 or a["forca"] == 4
                ]
            if not casos:
                continue
            if p.tipo == "não é":
                onde = "descartados"
            elif not p.no_ano(ano)[0]:
                onde = "impossiveis"
            elif max(a["forca"] for a in casos) == 1 or len(casos) > 60:
                onde = "comuns"
            else:
                onde = "alvo" if id(p) in alvo else "outros"
            grupos[onde].append((p, casos))
        pasta = len(args.arquivos) > 1 or Path(args.arquivos[0]).is_dir()
        if pasta and not any(grupos.values()) and not (soltos and not args.so):
            continue
        vistos += 1
        print(
            (
                f"\n=== {arquivo}: {len(folhas)} "
                f"{'linha' if tabela else 'página'}(s), {letras} letras"
            )
            + (f", ano {ano}" if ano is not None and ano != 0 else "")
        )
        if len(folhas) > 1 and not tabela and letras < 50 * len(folhas):
            print(
                "  AVISO: quase sem texto. É foto? Rode pdf_texto."
                "py com --ocr. Zero aqui não diz nada."
            )
        if args.procurava:
            print("\nQUEM VOCÊ PROCURAVA")
            if not grupos["alvo"]:
                print("  Não apareceu com nome e sobrenome.")
        for p, casos in grupos["alvo"]:
            mostrar(p, casos, ano, args.max, sinal)
        if grupos["outros"]:
            print(
                "\nAPARECEU SEM VOCÊ PROCURAR"
                if args.procurava
                else "\nQUEM DA LISTA APARECE"
            )
            for p, casos in sorted(
                grupos["outros"],
                key=lambda x: max((a["forca"], a["inteiro"]) for a in x[1]),
                reverse=True,
            ):
                mostrar(p, casos, ano, args.max, sinal)
        if soltos and not args.so:
            print(
                "\nSOBRENOME DA FAMÍLIA, PRIMEIRO NOME FORA DA "
                "LISTA (pode ser irmão, tio, primo)"
            )
            for s, nomes in sorted(
                soltos.items(), key=lambda x: sum(map(len, x[1].values()))
            ):
                print(f"  {s.capitalize()}: {sum(map(len, nomes.values()))}")
                for casos in list(nomes.values())[: args.max * 3]:
                    print(
                        f"      {sinal} {casos[0][0]}: {casos[0][1]}"
                        + (
                            f" ({len(casos)} vezes)"
                            if len(casos) > 1
                            else f"  ...{casos[0][2]}..."
                        )
                    )
                if len(nomes) > args.max * 3:
                    print(
                        f"      e mais {len(nomes) - args.max * 3} "
                        "nomes (use --max)"
                    )
        if grupos["comuns"]:
            print("\nNOME COMUM, SÓ VALE COM OUTRO DADO")
            for p, casos in grupos["comuns"]:
                numeros = sorted({a["pagina"] for a in casos})[:10]
                referencias = ", ".join(map(str, numeros))
                print(
                    f"  {p.rotulo()}: {len(casos)} vez(es), "
                    f"{sinal} {referencias}"
                )
        if grupos["impossiveis"]:
            print("\nO ANO NÃO DEIXA")
            for p, _ in grupos["impossiveis"]:
                print(f"  {p.nome}: {p.no_ano(ano)[1]}")
        if grupos["descartados"]:
            print("\nJÁ VISTO, NÃO É DA FAMÍLIA")
            for p, casos in grupos["descartados"]:
                print(
                    f"  {p.nome}, {sinal} {casos[0]['pagina']}: "
                    f"{p.dados['quem_e']}"
                )
        if not any(grupos.values()) and not soltos:
            print("  Ninguém da lista.")
    if not vistos:
        print("Ninguém da lista nesses arquivos.")
    print(
        "\nIsto é pista. Abra a imagem antes de usar, e anote quem "
        "apareceu em ACHADOS-DE-PASSAGEM.md."
    )


def cmd_quem(args: argparse.Namespace) -> None:
    pessoas = [Pessoa(x) for x in abrir_lista(args)]
    p = palavras(args.nome)
    if "," in args.nome:  # índice: "Jatobá, Bento"
        p = palavras(" ".join(reversed(args.nome.split(",", 1))))
    if not p:
        sys.exit("Diga um nome.")
    achados, _ = procurar([(1, args.nome)], pessoas)
    leitor = Leitor(set(p))
    grupos = OrderedDict(
        [
            ("Pode ser", []),
            ("Mesmo primeiro nome e um sobrenome comum", []),
            ("Mesmo sobrenome, outro primeiro nome", []),
            ("Mesmo primeiro nome", []),
            ("O ano não deixa", []),
            ("Já visto, não é da família", []),
        ]
    )
    for x in pessoas:
        casos = achados[id(x)]
        mesmo_nome = any(
            p[0] in leitor.formas(f[0], prenome=True) for f in x.formas
        )
        mesmo_sobrenome = any(
            w in leitor.formas(s)
            for f in x.formas
            for s in f[1:]
            if s not in COMUNS and s not in GRUPO
            for w in p[1:] or p
        )
        if not (casos or mesmo_sobrenome or (mesmo_nome and len(p) == 1)):
            continue
        if x.tipo == "não é":
            onde = "Já visto, não é da família"
        elif not x.no_ano(args.ano)[0]:
            onde = "O ano não deixa"
        elif casos:
            onde = (
                "Pode ser"
                if max(a["forca"] for a in casos) > 1
                else "Mesmo primeiro nome e um sobrenome comum"
            )
        else:
            onde = (
                "Mesmo sobrenome, outro primeiro nome"
                if mesmo_sobrenome
                else "Mesmo primeiro nome"
            )
        grupos[onde].append(x)
    for titulo, gente in grupos.items():
        if gente:
            print(titulo + ":")
            for x in gente[:15]:
                aviso = x.no_ano(args.ano)[1]
                print(
                    f"  {x.rotulo()}"
                    + (f"\n      atenção: {aviso}" if aviso else "")
                )
            if len(gente) > 15:
                print(f"  e mais {len(gente) - 15}")
    if not any(grupos.values()):
        print(
            "Ninguém parecido na lista. É padrinho, vizinho ou "
            "testemunha? Anote como ligado: pode ser parente por "
            "casamento."
        )


def abreviacoes(prenome: str) -> list[str]:
    return (
        [x for x in PRENOMES[GRUPO[prenome]] if x != prenome]
        if prenome in GRUPO
        else []
    )


def cmd_formas(args: argparse.Namespace) -> None:
    lista = abrir_lista(args)
    if args.nome:
        gente = [x for n in args.nome for x in achar(lista, n)] or [
            linha(n) for n in args.nome
        ]
    else:
        gente = [x for x in lista if x["tipo"] == "família"]
    for x in gente:
        p = palavras(x["nome"])
        print(f"\n{Pessoa(x).rotulo()}")
        if x["outras_formas"]:
            print(
                "  Já visto como:       "
                + ", ".join(partes(x["outras_formas"]))
            )
        nomes = [n.capitalize() for n in [p[0], *abreviacoes(p[0])]]
        print("  Primeiro nome:       " + ", ".join(nomes[:10]))
        for s in dict.fromkeys(p[1:]):
            if s in GRUPO:
                print(
                    f"  {s.capitalize() + ':':<20} "
                    + ", ".join(n.capitalize() for n in abreviacoes(s)[:6])
                )
            elif s in COMUNS:
                print(
                    f"  {s.capitalize() + ':':<20} comum demais: "
                    "junte lugar, cônjuge ou pais"
                )
            else:
                print(
                    f"  {s.capitalize() + ':':<20} "
                    + ", ".join(v.capitalize() for v in variantes(s)[:8])
                    + "   curinga: "
                    + ", ".join(v.capitalize() for v in curingas(s)[:3])
                )
        if x["sexo"] != "M":
            for c in partes(x["conjuge"]):
                if len(palavras(c)) > 1:
                    print(
                        "  Como casada:         "
                        f"{x['nome'].split()[0]} {c.split()[-1]}"
                    )
        for rotulo, campo in (
            ("Pelos pais", "pais"),
            ("Pelo cônjuge", "conjuge"),
        ):
            if x[campo]:
                print(
                    f"  {rotulo + ':':<20} "
                    + " e ".join(partes(x[campo]))
                    + ", com o nome da pessoa em branco"
                )
        if len(p) > 2:
            print(
                f"  Mais curto:          {p[0].capitalize()} "
                f"{p[-1].capitalize()}, {p[0].capitalize()} "
                f"{p[1].capitalize()}"
            )


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument(
        "--lista",
        default=str(LISTA),
        help="a lista (padrão: minha-familia/nomes.csv)",
    )
    sub = ap.add_subparsers(dest="comando", required=True)

    s = sub.add_parser(
        "montar",
        parents=[comum],
        help="cria ou completa a lista com os dados da árvore",
    )
    s.add_argument("dados", help="pasta com pessoas.json")
    s.set_defaults(func=cmd_montar)

    s = sub.add_parser(
        "anotar",
        parents=[comum],
        help="põe uma pessoa ou uma forma nova na lista",
    )
    s.add_argument("nome")
    s.add_argument(
        "--forma",
        action="append",
        default=[],
        help="outro jeito como o nome apareceu em um papel",
    )
    s.add_argument("--sexo", choices=["F", "M"])
    s.add_argument("--nasceu")
    s.add_argument("--morreu")
    s.add_argument("--lugar", action="append", default=[])
    s.add_argument("--pai-ou-mae", action="append", default=[])
    s.add_argument("--conjuge", action="append", default=[])
    s.add_argument("--ramo")
    s.add_argument("--quem", help='quem é: "madrinha de Gaspar, 1870"')
    s.add_argument(
        "--tipo",
        choices=TIPOS,
        help=(
            "família, ligado (padrinho, vizinho, testemunha) ou não é "
            "(homônimo)"
        ),
    )
    s.add_argument("--onde", help="onde está a ficha ou a prova")
    s.add_argument(
        "--novo", action="store_true", help="é outra pessoa com o mesmo nome"
    )
    s.set_defaults(func=cmd_anotar)

    s = sub.add_parser(
        "texto",
        parents=[comum],
        help="quem da lista aparece neste texto, livro ou pasta",
    )
    s.add_argument(
        "arquivos",
        nargs="+",
        help="arquivos .txt, .md, .tsv ou .csv, ou uma pasta",
    )
    s.add_argument(
        "--procurava",
        action="append",
        default=[],
        help="quem você foi procurar; os outros saem separados",
    )
    s.add_argument(
        "--so",
        action="append",
        default=[],
        help="passa só este nome (nome novo nas notas antigas)",
    )
    s.add_argument(
        "--ano",
        type=int,
        help="ano do documento; sem isto, usa o do nome do arquivo",
    )
    s.add_argument(
        "--max", type=int, default=3, help="trechos por pessoa (padrão: 3)"
    )
    s.set_defaults(func=cmd_texto)

    s = sub.add_parser("quem", parents=[comum], help="quem pode ser este nome")
    s.add_argument("nome")
    s.add_argument("--ano", type=int)
    s.set_defaults(func=cmd_quem)

    s = sub.add_parser(
        "formas", parents=[comum], help="como procurar cada pessoa"
    )
    s.add_argument("nome", nargs="*", help="vazio = toda a família")
    s.set_defaults(func=cmd_formas)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    from saida import acentos

    acentos()
    main()
