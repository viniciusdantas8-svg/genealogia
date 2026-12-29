#!/usr/bin/env python3
"""Confere datas, idades, implexos e passos fracos nos dados da árvore.

Lê pessoas.json, documentos.json, lugares.json e familia.json e procura:
  - contas impossíveis (pai mais novo que o filho, mãe morta antes do parto,
    morte antes do nascimento, fato antes de nascer);
  - alertas que pedem conferência (mãe com mais de 55 anos, irmãos nascidos
    com menos de 8 meses de diferença, data na ficha que diverge mais de 5 anos
    da data no documento);
  - problemas de implexo (mesmo_que apontando para posição inválida ou ciclo);
  - passos fracos ordenados por quantos antepassados dependem deles.

Uso:
  python3 ferramentas/auditar.py minha-familia/arvore/dados
  python3 ferramentas/auditar.py exemplo/arvore/dados --json
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "arvore"))
import monta
import nomes

# Documento que o passo cita e que foi lido só em resumo ou índice (campo
# "lido" da ficha do documento).
LIDO_FRACO = {"resumo", "índice", "indice", "não lido", "nao lido"}
POS_MORTE_OK = re.compile(
    (
        r"(morr|falec|óbito|obito|enterr|sepult|invent[áa]ri|testament|"
        r"heran[çc]a|vi[úu]v|missa|exequi|já falec)"
    ),
    re.IGNORECASE,
)
TITULAR_NASC = re.compile(
    r"^(?:[oa]\s+)?(?:registrad|batizad|nascid|rec[ée]m|beb[êe]|crian[çc]a)",
    re.IGNORECASE,
)
TITULAR_OBITO = re.compile(
    r"^(?:[oa]\s+)?(?:falecid|defunt|mort|enterrad|sepultad)", re.IGNORECASE
)
APROX = re.compile(
    r"(cerca|por volta|aprox|prov[áa]vel|antes de|depois de|entre|\?)",
    re.IGNORECASE,
)


class PassoFraco(TypedDict):
    """Identifica a posição e o impacto de um vínculo em revisão."""

    pos: int
    nome: str
    nivel: str
    pendurados: int


class Relatorio(TypedDict):
    """Reúne as verificações e a lista de vínculos a consultar."""

    erros: list[str]
    avisos: list[str]
    passos_fracos: list[PassoFraco]


def data_exata(texto: str | int | None) -> dt.date | None:
    """Lê DD/MM/AAAA dentro de um texto. Devolve datetime.date ou None."""
    m = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", str(texto or ""))
    if not m:
        return None
    try:
        return dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    except ValueError:
        return None


def _ano_e_aprox(
    bloco: object, texto_anos: object = "", tipo: str = "nasc"
) -> tuple[int | None, bool, dt.date | None]:
    ano, aprox, dt = None, False, None
    if isinstance(bloco, dict):
        ano = monta.ano_de(bloco.get("ano")) or monta.ano_de(
            bloco.get("texto")
        )
        txt = str(bloco.get("texto") or "")
        aprox = bool(APROX.search(txt))
        dt = data_exata(txt)
    elif isinstance(bloco, (str, int)) and not isinstance(bloco, bool):
        ano = monta.ano_de(bloco)
        aprox = bool(APROX.search(str(bloco)))
        dt = data_exata(bloco)
    if ano is not None:
        return ano, aprox, dt
    t = str(texto_anos or "")
    ano = nomes.anos_do_resumo(t)[tipo == "morte"]
    return (
        (ano, bool(APROX.search(t)), None)
        if ano is not None
        else (None, False, None)
    )


def auditar(pasta_dados: str | Path, hoje: int | None = None) -> Relatorio:
    """Localiza inconsistências e vínculos que merecem revisão.

    Args:
        pasta_dados: Diretório da árvore com pessoas.json.
        hoje: Ano de referência. Por padrão, usa o ano atual.

    Returns:
        Dicionário com erros, avisos e passos_fracos. Cada passo fraco
        indica quantos antepassados dependem daquele vínculo.
    """
    pasta = Path(pasta_dados)
    hoje = hoje or dt.date.today().year
    avisos_leitura = []
    bp = monta.le(
        pasta, "pessoas.json", "pessoas", avisos_leitura, obrigatorio=True
    )
    bd = monta.le(pasta, "documentos.json", "documentos", avisos_leitura)
    bf = monta.le(pasta, "familia.json", None, avisos_leitura)

    fora = {
        q for q in monta.lista(bf.get("fora")) if isinstance(q, int) and q > 1
    }

    def e_fora(pos: int) -> bool:
        while pos > 1:
            if pos in fora:
                return True
            pos >>= 1
        return False

    pessoas: dict[int, dict[str, object]] = {}
    for p in monta.fichas(bp, "pessoas", "pessoas.json", avisos_leitura):
        pos = p.get("pos")
        if (
            isinstance(pos, int)
            and not isinstance(pos, bool)
            and pos >= 1
            and not e_fora(pos)
        ):
            pessoas[pos] = p
    docs = {
        slug: d
        for d in monta.fichas(
            bd, "documentos", "documentos.json", avisos_leitura
        )
        if isinstance(slug := d.get("slug"), str) and slug
    }

    erros: list[str] = []
    avisos: list[str] = []

    # 1. Valida implexo (mesmo_que)
    def resolve(pos: int) -> dict[str, object] | None:
        vistos = {pos}
        atual = pos
        while atual in pessoas and pessoas[atual].get("mesmo_que") is not None:
            alvo = pessoas[atual]["mesmo_que"]
            if (
                not isinstance(alvo, int)
                or isinstance(alvo, bool)
                or alvo not in pessoas
            ):
                return None
            if alvo in vistos:
                return None
            vistos.add(alvo)
            atual = alvo
        return pessoas.get(atual)

    for pos, p in sorted(pessoas.items()):
        mq = p.get("mesmo_que")
        if mq is None:
            continue
        if (
            not isinstance(mq, int)
            or isinstance(mq, bool)
            or mq < 1
            or mq == pos
            or mq not in pessoas
        ):
            erros.append(
                f"pos {pos} ({p.get('nome', '?')}): mesmo_que inválido ({mq})"
            )
            continue
        alvo = resolve(pos)
        if alvo is None:
            erros.append(
                f"pos {pos} ({p.get('nome', '?')}): ciclo em mesmo_que"
            )
            continue
        if p.get("sexo") and alvo.get("sexo") and p["sexo"] != alvo["sexo"]:
            erros.append(
                f"pos {pos} ({p.get('nome', '?')}): sexo diferente "
                f"da posição canônica {mq}"
            )

    ponteiros = {
        pos: p["mesmo_que"]
        for pos, p in pessoas.items()
        if isinstance(p.get("mesmo_que"), int)
        and not isinstance(p.get("mesmo_que"), bool)
        and p["mesmo_que"] in pessoas
        and resolve(pos) is not None
    }
    for pos in sorted(pessoas):
        anc = pos >> 1
        while anc >= 1:
            if anc in ponteiros:
                erros.append(
                    f"pos {pos} ({pessoas[pos].get('nome', '?')}): "
                    "está acima de um ponteiro mesmo_que (posição "
                    f"{anc}); mova os pais para a posição canônica "
                    f"{ponteiros[anc]}"
                )
                break
            anc >>= 1

    # 2. Vida de cada pessoa
    info = {}
    for pos, p in sorted(pessoas.items()):
        canon = resolve(pos) or p
        if canon.get("vivo") is True:
            info[pos] = (None, False, None, None, False, None)
            continue
        na, na_ap, nd = _ano_e_aprox(
            canon.get("nasc"), canon.get("anos"), "nasc"
        )
        ma, ma_ap, md = _ano_e_aprox(
            canon.get("morte"), canon.get("anos"), "morte"
        )
        info[pos] = (na, na_ap, nd, ma, ma_ap, md)
        if p.get("mesmo_que") is not None:
            continue
        nome = p.get("nome", f"pos {pos}")
        if na is not None and ma is not None:
            if ma < na or (nd and md and md < nd):
                erros.append(
                    f"pos {pos} ({nome}): morte ({ma}) antes do "
                    f"nascimento ({na})"
                )
            elif ma - na > 110:
                avisos.append(
                    f"pos {pos} ({nome}): idade muito alta "
                    f"({ma - na} anos, {na} a {ma}); confira se não "
                    "misturou dois homônimos"
                )
        if na is not None and na > hoje:
            erros.append(f"pos {pos} ({nome}): nascimento no futuro ({na})")
        if ma is not None and ma > hoje:
            erros.append(f"pos {pos} ({nome}): morte no futuro ({ma})")

        # Fatos da pessoa
        for f in monta.lista(p.get("fatos")):
            if not isinstance(f, dict):
                continue
            fa = monta.ano_de(f.get("ano"))
            ft = str(f.get("texto") or "")
            if fa is None:
                continue
            margem_n = 5 if na_ap else 0
            margem_m = 5 if ma_ap else 0
            if na is not None and fa < na - margem_n:
                erros.append(
                    f"pos {pos} ({nome}): fato em {fa} antes do "
                    f"nascimento ({na}): {ft[:60]}"
                )
            if (
                ma is not None
                and fa > ma + margem_m
                and not POS_MORTE_OK.search(ft)
            ):
                avisos.append(
                    f"pos {pos} ({nome}): fato em {fa} depois da "
                    f"morte ({ma}): {ft[:60]}"
                )

        # Irmãos nascidos perto demais (quando há datas completas)
        datas_irmaos = []
        if nd:
            datas_irmaos.append((nd, nome))
        for irm in monta.lista(p.get("irmaos")):
            if (
                not isinstance(irm, dict)
                or irm.get("lado")
                or irm.get("par")
                or irm.get("vivo")
            ):
                continue
            d_irm = data_exata(irm.get("anos")) or data_exata(irm.get("nota"))
            if d_irm:
                datas_irmaos.append((d_irm, irm.get("nome", "irmão")))
        datas_irmaos.sort()
        for i in range(len(datas_irmaos) - 1):
            d1, n1 = datas_irmaos[i]
            d2, n2 = datas_irmaos[i + 1]
            diff = (d2 - d1).days
            if 2 <= diff < 240:
                avisos.append(
                    f"pos {pos}: irmãos {n1} ("
                    f"{d1.strftime('%d/%m/%Y')}) e {n2} "
                    f"({d2.strftime('%d/%m/%Y')}) com apenas {diff} "
                    "dias de diferença"
                )

    # 3. Relações filho -> pai / mãe
    for pos, p in sorted(pessoas.items()):
        if p.get("mesmo_que") is not None:
            continue
        f_na, f_na_ap, f_nd, _, _, _ = info.get(
            pos, (None, False, None, None, False, None)
        )
        if f_na is None:
            continue
        fnome = p.get("nome", f"pos {pos}")
        for gpos, papel in ((2 * pos, "pai"), (2 * pos + 1, "mãe")):
            if gpos not in pessoas:
                continue
            gp = resolve(gpos) or pessoas[gpos]
            if gp.get("vivo") is True:
                continue
            g_na, g_na_ap, _, g_ma, g_ma_ap, g_md = info.get(
                gpos, (None, False, None, None, False, None)
            )
            gnome = gp.get("nome", f"pos {gpos}")
            if g_na is not None:
                idade = f_na - g_na
                folga = 5 if (f_na_ap or g_na_ap) else 0
                if idade + folga <= 0:
                    erros.append(
                        f"pos {gpos} ({gnome}, {papel} de {fnome}): "
                        f"nasceu em {g_na}, depois ou no mesmo ano "
                        f"do filho ({f_na})"
                    )
                elif idade + folga < 13:
                    erros.append(
                        f"pos {gpos} ({gnome}, {papel} de {fnome}): "
                        f"teria apenas {idade} anos no nascimento "
                        f"do filho ({g_na} -> {f_na})"
                    )
                elif papel == "pai" and idade + folga < 15:
                    avisos.append(
                        f"pos {gpos} ({gnome}, pai de {fnome}): "
                        f"teria {idade} anos no nascimento do filho "
                        f"({g_na} -> {f_na})"
                    )
                elif papel == "mãe" and idade - folga > 55:
                    avisos.append(
                        f"pos {gpos} ({gnome}, mãe de {fnome}): "
                        f"teria {idade} anos no nascimento do filho "
                        f"({g_na} -> {f_na})"
                    )
            if g_ma is not None:
                folga_m = 5 if (f_na_ap or g_ma_ap) else 0
                if papel == "mãe":
                    if (
                        g_md
                        and f_nd
                        and not (f_na_ap or g_ma_ap)
                        and g_md < f_nd
                    ):
                        erros.append(
                            f"pos {gpos} ({gnome}, mãe de {fnome}): "
                            f"morreu em {g_md.strftime('%d/%m/%Y')},"
                            " antes do nascimento do filho "
                            f"({f_nd.strftime('%d/%m/%Y')})"
                        )
                    elif g_ma < f_na - folga_m:
                        erros.append(
                            f"pos {gpos} ({gnome}, mãe de {fnome}): "
                            f"morreu em {g_ma}, antes do nascimento "
                            f"do filho ({f_na})"
                        )
                else:
                    if (
                        g_md
                        and f_nd
                        and not (f_na_ap or g_ma_ap)
                        and (f_nd - g_md).days > 310
                    ):
                        erros.append(
                            f"pos {gpos} ({gnome}, pai de {fnome}): "
                            f"morreu em {g_md.strftime('%d/%m/%Y')},"
                            " mais de 10 meses antes do filho "
                            f"({f_nd.strftime('%d/%m/%Y')})"
                        )
                    elif g_ma + 1 < f_na - folga_m:
                        erros.append(
                            f"pos {gpos} ({gnome}, pai de {fnome}): "
                            f"morreu em {g_ma}, mais de um ano "
                            f"antes do filho ({f_na})"
                        )

    # 4. Divergência de anos entre ficha e documento (régua de 5 anos de
    # metodos/02-prova.md)
    for slug, d in sorted(docs.items()):
        da = monta.ano_de(d.get("ano"))
        if da is None:
            continue
        tipo = str(d.get("tipo") or "").lower()
        for item in monta.lista(d.get("papeis")):
            if not isinstance(item, dict) or not item.get("pos"):
                continue
            pos = item["pos"]
            if pos not in pessoas:
                continue
            p = resolve(pos) or pessoas[pos]
            if p.get("vivo") is True:
                continue
            na, na_ap, _, ma, ma_ap, _ = info.get(
                pos, (None, False, None, None, False, None)
            )
            papel = str(item.get("papel") or "")
            nome = p.get("nome", f"pos {pos}")
            if (
                tipo in ("nascimento", "batismo", "certidão")
                and TITULAR_NASC.match(papel)
                and na is not None
                and abs(da - na) > 5
            ):
                avisos.append(
                    f"pos {pos} ({nome}): nascimento na ficha "
                    f"({na}) difere {abs(da - na)} anos de {slug} "
                    f"({da}); confira se não é registro tardio ou "
                    "outra pessoa"
                )
            if (
                tipo in ("óbito", "obito")
                and TITULAR_OBITO.match(papel)
                and ma is not None
                and abs(da - ma) > 5
            ):
                avisos.append(
                    f"pos {pos} ({nome}): morte na ficha ({ma}) "
                    f"difere {abs(da - ma)} anos de {slug} ({da})"
                )
            folga_n = 5 if na_ap else 1
            folga_m = 5 if ma_ap else 1
            if na is not None and da < na - folga_n:
                erros.append(
                    f"pos {pos} ({nome}): citado em {slug} ({da}) "
                    f"antes de nascer ({na})"
                )
            if (
                ma is not None
                and da > ma + folga_m
                and tipo
                not in (
                    "óbito",
                    "obito",
                    "inventário",
                    "inventario",
                    "testamento",
                )
                and not POS_MORTE_OK.search(papel)
            ):
                avisos.append(
                    f"pos {pos} ({nome}): citado em {slug} ({da}) "
                    f"como '{papel}' depois da morte ({ma})"
                )

    # 4b. Passo marcado provado ou certo, mas apoiado só em documento lido
    # de resumo ou índice
    for pos, p in sorted(pessoas.items()):
        if p.get("vivo") is True or p.get("nivel") not in ("provado", "certo"):
            continue
        passo = p.get("passo")
        if not isinstance(passo, dict):
            continue
        citados = [
            s
            for s in passo.get("docs", [])
            if isinstance(s, str) and s in docs
        ]
        if citados and all(
            str(docs[s].get("lido") or "").lower() in LIDO_FRACO
            for s in citados
        ):
            avisos.append(
                f"pos {pos} ({p.get('nome', '?')}): nível "
                f"{p['nivel']}, mas o passo se apoia só em "
                "documento lido de resumo ou índice "
                f"({', '.join(citados)}); leia "
                "na imagem ou rebaixe para provável"
            )

    # 5. Passos fracos ordenados por quantos antepassados dependem deles
    # Cada posição contribui uma vez para cada passo abaixo dela,
    # mesmo quando falta uma ficha intermediária ou ela é só uma pista.
    pendurados: Counter[int] = Counter()
    for pos, p in pessoas.items():
        if p.get("nivel") != "pista":
            alvo = pos >> 1
            while alvo > 1:
                pendurados[alvo] += 1
                alvo >>= 1

    passos_fracos: list[PassoFraco] = []
    for pos in sorted(pessoas, key=lambda n: (-pendurados[n], n)):
        p = pessoas[pos]
        if pos == 1 or p.get("vivo") is True:
            continue
        nv = str(p.get("nivel") or "familia")
        if nv in ("provavel", "familia", "pista"):
            passos_fracos.append(
                {
                    "pos": pos,
                    "nome": str(p.get("nome", "")),
                    "nivel": nv,
                    "pendurados": pendurados[pos],
                }
            )

    return {"erros": erros, "avisos": avisos, "passos_fracos": passos_fracos}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("dados", help="pasta com pessoas.json")
    ap.add_argument(
        "--json", action="store_true", help="imprime o resultado em JSON"
    )
    ap.add_argument(
        "--estrito",
        action="store_true",
        help="sai com erro também se houver avisos",
    )
    args = ap.parse_args(argv)
    r = auditar(args.dados)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        if r["erros"]:
            print(f"ERROS ({len(r['erros'])}):")
            for x in r["erros"]:
                print(f"  - {x}")
        if r["avisos"]:
            print(f"\nAVISOS ({len(r['avisos'])}):")
            for x in r["avisos"]:
                print(f"  - {x}")
        if r["passos_fracos"]:
            print(f"\nPASSOS FRACOS PRIORITÁRIOS ({len(r['passos_fracos'])}):")
            for x in r["passos_fracos"][:10]:
                dep = (
                    f", segura {x['pendurados']} acima"
                    if x["pendurados"]
                    else ""
                )
                print(f"  - pos {x['pos']} {x['nome']} [{x['nivel']}{dep}]")
        if not r["erros"] and not r["avisos"]:
            print("Nenhuma contradição cronológica encontrada.")
    falha = bool(r["erros"]) or (args.estrito and bool(r["avisos"]))
    sys.exit(1 if falha else 0)


if __name__ == "__main__":
    from saida import acentos

    acentos()
    main()
