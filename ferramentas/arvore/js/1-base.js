'use strict';
/* Dados, nomes, níveis e parentesco. Tudo que aparece na tela passa por T() ou nome(). */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const guarda = {
  le(k) { try { return localStorage.getItem('nossa-familia:' + k); } catch { return null; } },
  poe(k, v) { try { localStorage.setItem('nossa-familia:' + k, v); } catch { /* sem lugar para guardar: segue sem lembrar */ } }
};
/* Recorte: a família inteira, ou só o lado do pai (2) ou da mãe (3). No recorte, o pai ou a mãe passa a ser a posição 1,
   e todos os que estão acima ganham a posição que teriam na árvore dele ou dela. Quem é do outro lado fica de fora. */
const INTEIRA = JSON.parse($('#dados').textContent);
/* Há ainda a família de um meio-irmão da posição 1: ele embaixo, o pai ou a mãe que os dois têm em comum com tudo o que está acima,
   e o outro lado dele, que vem em `outro_lado` na ficha do irmão. A escolha é "2", "3" ou "i" e o número do irmão na lista. */
const IRMAOS_R = (INTEIRA.pessoas.find(p => p.pos === 1)?.irmaos || []).map((x, i) => ({ x, i })).filter(({ x }) => (x.lado === 'pai' || x.lado === 'mae') && x.outro_lado?.length);
const RECORTES = [...[2, 3].filter(r => INTEIRA.pessoas.some(p => p.pos === r) && INTEIRA.pessoas.some(p => p.pos >> 1 === r)).map(String), ...IRMAOS_R.map(q => 'i' + q.i)];
const RECORTE = RECORTES.includes(guarda.le('recorte')) ? guarda.le('recorte') : '';
function recorta(d, r) {
  const g = q => 32 - Math.clz32(q), gr = g(r), novo = q => { const n = g(q) - gr; return n >= 0 && q >> n === r ? q - (r << n) + (1 << n) : 0; };
  const pes = d.pessoas.filter(p => novo(p.pos)).map(p => {
    const x = { ...p, pos: novo(p.pos) };
    if (x.passo) x.passo = { ...x.passo, filho_pos: novo(x.passo.filho_pos) || 1 };
    if (x.mesmo_que && !(x.mesmo_que = novo(x.mesmo_que))) delete x.mesmo_que;
    return x;
  });
  // os filhos da pessoa de baixo: quem era a posição 1 e os irmãos dela, menos os que são só do outro lado. `par` diz com quem ela teve cada um
  const raiz = pes.find(p => p.pos === 1), filho = d.pessoas.find(p => p.pos === 1), outro = r === 2 ? 'mae' : 'pai', par = d.pessoas.find(p => p.pos === (r ^ 1))?.nome;
  if (raiz && filho) {
    const so = x => { const y = { nome: x.nome, sexo: x.sexo, vivo: x.vivo, anos: x.anos, nivel: x.nivel }, c = x.lado ? x.par : par; if (c) y.par = c; return y; };
    raiz.filhos = [so(filho), ...(filho.irmaos || []).filter(x => x.lado !== outro).map(so)]; delete raiz.pares; delete raiz.passo;
  }
  // histórias: ficam as que falam de alguém deste lado. Os papéis citados nelas ficam também
  const hist = (d.historias || []).map(h => ({ ...h, liga: (h.liga || []).map(novo).filter(Boolean), quem: (h.quem || []).map(([q, t]) => [novo(q), t]).filter(x => x[0]) })).filter(h => h.liga.length || h.quem.length), texto = JSON.stringify(hist);
  const docs = d.documentos.map(x => ({ ...x, papeis: (x.papeis || []).map(y => ({ ...y, pos: novo(y.pos) })).filter(y => y.pos) })).filter(x => x.papeis.length || texto.includes(`[[${x.slug}|`) || texto.includes(`"${x.slug}"`));
  const tem = new Set(docs.map(x => x.slug)), desc = (d.descartados || []).filter(x => (x.docs || []).some(k => tem.has(k)));
  const sobre = n => String(n || '').trim().split(/\s+/).pop(), ramos = {};
  // o nome de cada ramo: o sobrenome do avô ou da avó; na avó, o do pai dela, se já se sabe quem é
  for (const q of [4, 5, 6, 7]) { const v = (r << 2) + q - 4, a = d.pessoas.find(p => p.pos === v), pai = d.pessoas.find(p => p.pos === 2 * v), n = sobre((a && (a.sexo ? a.sexo === 'F' : v % 2) && pai || a)?.nome); if (n) ramos[q] = { nome: n }; }
  const curtos = {}; for (const [k, v] of Object.entries(d.familia?.nomes_curtos || {})) if (novo(+k)) curtos[novo(+k)] = v;
  const titulo = d.familia?.lados?.[r === 2 ? 'pai' : 'mae'] || `${d.familia?.titulo || 'Nossa família'}: lado ${r === 2 ? 'do pai' : 'da mãe'}`;
  return { ...d, pessoas: pes, documentos: docs, historias: hist, descartados: desc, familia: { ...d.familia, titulo, ramos, nomes_curtos: curtos, fora: (d.familia?.fora || []).map(novo).filter(Boolean) } };
}
function doIrmao(d, i) {
  const g = q => 32 - Math.clz32(q), um = d.pessoas.find(p => p.pos === 1), x = um.irmaos[i], s = x.lado === 'mae' ? 3 : 2, o = s ^ 1, lado = q => q >> (g(q) - 2), fica = q => q > 1 && lado(q) === s;
  // quem vem pronto do monta.py tem a ficha inteira; quem vem de `outro_lado` só traz o nome, os anos e uma nota
  const ficha = (y, pos) => y.vivo ? { pos, nome: y.nome, sexo: y.sexo, vivo: true, nivel: 'certo' }
    : { pos, nome: y.nome, sexo: y.sexo, vivo: false, nivel: y.nivel || 'familia', titulo: null, outros_nomes: [], id: null, nasc: null, morte: null, anos: y.anos || null, historia: y.nota ? [y.nota] : [], fatos: [], irmaos: [], pares: [], irmaos_e_filhos: [], duvidas: [], alerta: null, ...(pos > 1 ? { passo: { filho_pos: pos >> 1, por_que: 'Está assim na memória da família.', contra: null, falta: 'Um papel que diga o parentesco.', docs: [] } } : {}) };
  const novos = x.outro_lado.filter(y => Number.isInteger(y.pos) && y.pos > 1 && lado(y.pos) === o && y.nome).map(y => ficha(y, y.pos));
  // os irmãos dele: quem era a posição 1 e os outros filhos do pai ou da mãe em comum. Com outro pai ou outra mãe, é meio-irmão
  const par = d.pessoas.find(p => p.pos === o)?.nome, so = y => ({ nome: y.nome, sexo: y.sexo, vivo: y.vivo, anos: y.anos, nivel: y.nivel || 'certo' });
  const meio = (y, c) => c === x.par ? so(y) : { ...so(y), lado: x.lado, ...(c ? { par: c } : {}) };
  const raiz = { ...ficha(x, 1), irmaos: [meio(um, par), ...um.irmaos.filter((y, j) => j !== i && (!y.lado || y.lado === x.lado)).map(y => meio(y, y.lado ? y.par : par))] };
  // no pai ou na mãe em comum, o par dele vira o casal: sai da lista de pares, e entra quem era o casal na família inteira
  const outroPar = d.pessoas.find(p => p.pos === o), casal = p => p.pos !== s || p.vivo ? p : { ...p, pares: [...(p.pares || []).filter(y => y.nome !== x.par), ...(outroPar && !(p.pares || []).some(y => y.nome === outroPar.nome) ? [{ nome: outroPar.nome, sexo: outroPar.sexo, vivo: outroPar.vivo, nivel: 'certo' }] : [])] };
  const pes = [raiz, ...d.pessoas.filter(p => fica(p.pos)).map(casal), ...novos.filter(n => !d.pessoas.some(p => fica(p.pos) && p.pos === n.pos))].sort((a, b) => a.pos - b.pos);
  const hist = (d.historias || []).map(h => ({ ...h, liga: (h.liga || []).filter(fica), quem: (h.quem || []).filter(q => fica(q[0])) })).filter(h => h.liga.length || h.quem.length), texto = JSON.stringify(hist);
  const docs = d.documentos.map(y => ({ ...y, papeis: (y.papeis || []).filter(z => fica(z.pos)) })).filter(y => y.papeis.length || texto.includes(`[[${y.slug}|`) || texto.includes(`"${y.slug}"`));
  const tem = new Set(docs.map(y => y.slug)), desc = (d.descartados || []).filter(y => (y.docs || []).some(k => tem.has(k)));
  const sobre = n => String(n || '').trim().split(/\s+/).pop(), ramos = {};
  for (const q of [4, 5, 6, 7]) { const n = q >> 1 === s ? d.familia?.ramos?.[q]?.nome : sobre((novos.find(y => y.pos === q) || novos.find(y => y.pos === o))?.nome); if (n) ramos[q] = { nome: n }; }
  const curtos = Object.fromEntries(Object.entries(d.familia?.nomes_curtos || {}).filter(([k]) => fica(+k)));
  return { ...d, pessoas: pes, documentos: docs, historias: hist, descartados: desc, familia: { ...d.familia, titulo: `Família de ${x.nome}`, ramos, nomes_curtos: curtos, fora: (d.familia?.fora || []).filter(fica) } };
}
const D = RECORTE ? (RECORTE[0] === 'i' ? doIrmao(INTEIRA, +RECORTE.slice(1)) : recorta(INTEIRA, +RECORTE)) : INTEIRA;
const PES = new Map(D.pessoas.map(p => [p.pos, p]));
const DOCS = new Map(D.documentos.map(d => [d.slug, d]));
const LUG = new Map(D.lugares.map(l => [l.slug, l]));
const FAM = { titulo: 'Nossa família', ramos: {}, fora: [], nomes_curtos: {}, ...D.familia };
const VIVOS = new Set(D.pessoas.filter(p => p.vivo).map(p => p.pos));
const FORA = new Set(FAM.fora); // posições que a família escolheu não pesquisar: ficam em branco
const ESCONDIDO = 'Pessoa viva';
const calmo = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const celular = () => innerWidth < 760;

const estado = {
  aba: 'arvore',
  modo: ['leque', 'arvore', 'datas', 'mapa'].includes(guarda.le('modo')) ? guarda.le('modo') : 'arvore',
  pistas: true, esconder: !!FAM.sem_vivos, geracoes: 10, sel: null, fechados: new Set(),
  irmaos: guarda.le('irmaos') !== 'nao', irmX: new Set(), irm: null // irmX: as pessoas que fogem da regra geral
};

const maiuscula = s => s.charAt(0).toUpperCase() + s.slice(1);
const ger = pos => 32 - Math.clz32(pos);
const ePonteiro = pos => { const p = PES.get(pos); return !!(p && p.mesmo_que && PES.has(p.mesmo_que)); };
const acimaDePonteiro = pos => { for (let q = pos >> 1; q >= 1; q >>= 1) if (ePonteiro(q)) return true; return false; };
const MAXG = Math.max(1, ...[...PES.keys()].filter(q => !FORA.has(q) && !acimaDePonteiro(q)).map(ger));
const ramo = pos => ger(pos) < 3 ? 0 : pos >> (ger(pos) - 3);
const eMulher = pos => { const p = PES.get(pos); return p && p.sexo ? p.sexo === 'F' : pos % 2 === 1; };
/* Um ramo por avô ou avó. O nome vem do familia.json ou dos sobrenomes. */
const RAMOS = Object.fromEntries([[4, 'avô, pai do pai'], [5, 'avó, mãe do pai'], [6, 'avô, pai da mãe'], [7, 'avó, mãe da mãe']].map(([r, de]) => [r, { nome: FAM.ramos[r]?.nome || maiuscula(de), de }]));
const RAMOS_SIM = [4, 5, 6, 7].filter(r => D.pessoas.some(p => !acimaDePonteiro(p.pos) && ramo(p.pos) === r)); // só os que têm gente
const NIVEIS = {
  provado: { rot: 'Provado', diz: 'Um registro de época, que nós lemos, diz o parentesco ou não deixa outra saída.' },
  certo: { rot: 'Certeza da família', diz: 'É pai, mãe ou avô de alguém vivo, ou está numa certidão de casa. A família conhece, mesmo sem a foto do papel aqui.' },
  provavel: { rot: 'Provável', diz: 'Encaixa e nada desmente, mas nenhum registro diz com todas as letras.' },
  familia: { rot: 'Memória da família', diz: 'A família conta ou já estava numa árvore, e ainda não achamos registro.' },
  pista: { rot: 'Possível, é pista', diz: 'Só uma possibilidade. Não conta como antepassado enquanto não houver prova.' },
  falta: { rot: 'Falta descobrir', diz: 'Ninguém sabe ainda.' }
};
const FORCA = { provado: 4, certo: 4, provavel: 3, familia: 2, pista: 1 };
const nivel = pos => { const p = PES.get(pos); return p && NIVEIS[p.nivel] ? p.nivel : 'familia'; };
const firme = pos => FORCA[nivel(pos)] === 4;
const ePista = pos => !!PES.get(pos) && nivel(pos) === 'pista';

/* Texto */
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const chato = s => String(s ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
/* Esconder quem está vivo: troca o nome inteiro, e também o primeiro nome sozinho, quando nenhum falecido tem o mesmo.
   O nome de um falecido nunca é cortado no meio. */
const TROCAS = (() => {
  const L = '\\p{L}', vivos = new Map(), mortos = new Set(), rx = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), lig = /^(d[aeo]s?|e)$/;
  const lim = x => new RegExp(`(?<!${L})${x}(?!${L})`, 'gu');
  const poe = x => { if (!x?.nome) return; if (x.vivo) vivos.set(x.nome, x.sexo); else [x.nome, ...(x.outros_nomes || [])].forEach(n => mortos.add(n)); };
  // sempre a família inteira: num recorte, o nome de quem ficou de fora ainda pode aparecer em cima dos filhos, dizendo com quem a pessoa os teve
  for (const p of INTEIRA.pessoas) { poe(p); for (const x of [...(p.irmaos || []), ...(p.pares || []), ...(p.irmaos_e_filhos || []), ...(p.conjuge || []), ...(p.filhos || [])]) { poe(x); [...(x.filhos || []), ...(x.irmaos || []), ...(x.outro_lado || [])].forEach(poe); } }
  const lugares = D.lugares.flatMap(l => [l.nome, l.regiao]).filter(Boolean); // uma cidade pode ter nome de gente
  const primeiros = new Set([...[...mortos].map(n => n.split(' ')[0]), ...lugares.filter(n => !n.includes(' '))]), resto = n => n.split(' ').slice(1).filter(w => !lig.test(w)).map(rx), todos = [...new Set([...vivos.keys()].flatMap(resto))].join('|');
  const art = '(?:([OAoa]|[dn][oa]|pel[oa]|ao|à) )?', r = [];
  for (const n of [...vivos.keys()].filter(n => n !== ESCONDIDO).sort((a, b) => b.length - a.length)) {
    const [w] = n.split(' '), sexo = vivos.get(n), so = !primeiros.has(w), l = so ? todos : resto(n).join('|');
    r.push([lim(art + `(${rx(n)})`), sexo]); if (so || l) r.push([lim(art + `(?<!(?:São|Santa|Santo|S\\.|Senhora) )(${rx(w)}${l ? `(?: (?:(?:d[aeo]s?|e) )?(?:${l}))${so ? '*' : '+'}` : ''})`), sexo]);
  }
  const fixos = [...new Set([...[...mortos].flatMap(n => [n, n.split(' ').slice(0, 2).join(' ')]), ...lugares.filter(n => n.includes(' '))])].filter(Boolean).sort((a, b) => b.length - a.length).map(rx);
  return { r, fixos: fixos.length ? lim(`(?:${fixos.join('|')})`) : null };
})();
const ARTIGO = { a: '', o: '', da: 'de ', do: 'de ', na: 'em ', no: 'em ', pela: 'por ', pelo: 'por ', ao: 'a ', 'à': 'a ' };
const escondeVivos = t => TROCAS.r.reduce((a, [r, sexo]) => {
  let fixos = null;
  return a.replace(r, (tudo, art, nm, i) => {
    const de = i + tudo.length - nm.length, ate = i + tudo.length; fixos ||= TROCAS.fixos ? [...a.matchAll(TROCAS.fixos)].map(m => [m.index, m.index + m[0].length]) : [];
    if (fixos.some(([x, y]) => x <= de && y >= ate && y - x > ate - de)) return tudo;
    const comeco = i === 0 || /[.!?:“]\s*$/.test(a.slice(0, i)), g = art?.toLowerCase(), s = (!g ? '' : g === 'a' && sexo === 'M' ? 'a ' : ARTIGO[g]) + 'uma pessoa viva'; // "deu a Paulo" não é artigo
    return !comeco ? s : art ? maiuscula(s) : ESCONDIDO;
  });
}, t);
const aspas = s => s.replace(/"([^"]*)"/g, '\u201c$1\u201d');
const troca = s => { const t = aspas(String(s ?? '')); return estado.esconder ? escondeVivos(t) : t; };
const T = s => esc(troca(s));
const nomeCru = pos => { const p = PES.get(pos); return p ? [p.titulo, p.nome].filter(Boolean).join(' ') : ''; };
const nome = pos => estado.esconder && VIVOS.has(pos) ? ESCONDIDO : nomeCru(pos);
const primeiro = pos => {
  if (estado.esconder && VIVOS.has(pos)) return 'pessoa viva';
  const p = PES.get(pos); if (!p) return '';
  const n = p.nome.split(' ');
  // dois primeiros nomes quando o primeiro é comum demais
  return /^(Maria|José|João|Anna|Ana|Antonio|Antônio|Antônia|Joanna|Manoel|Francisco)$/.test(n[0]) && n[1] && !/^d[aeo]s?$/.test(n[1]) ? n[0] + ' ' + n[1] : n[0];
};
const anos = p => !p ? '' : VIVOS.has(p.pos) ? (eMulher(p.pos) ? 'viva' : 'vivo') : (p.anos || '');
const semRaiz = () => estado.esconder && VIVOS.has(1); // o nome de quem está na posição 1 não pode aparecer
const daRaiz = () => semRaiz() ? '' : ' de ' + primeiro(1);
const ateRaiz = () => semRaiz() ? 'o começo da árvore' : primeiro(1);

const GRAU = [['', ''], ['pai', 'mãe'], ['avô', 'avó'], ['bisavô', 'bisavó'], ['trisavô', 'trisavó'], ['tataravô', 'tataravó'], ['pentavô', 'pentavó'], ['hexavô', 'hexavó'], ['heptavô', 'heptavó'], ['octavô', 'octavó'], ['nonavô', 'nonavó']];
const GRUPO = ['', 'pais', 'avós', 'bisavós', 'trisavós', 'tataravós', 'pentavós', 'hexavós', 'heptavós', 'octavós', 'nonavós'];
const grau = pos => pos === 1 ? '' : (GRAU[ger(pos) - 1] || ['antepassado', 'antepassada'])[eMulher(pos) ? 1 : 0];
const lado = pos => ger(pos) < 3 ? '' : (pos >> (ger(pos) - 2)) === 2 ? 'pelo lado do pai' : 'pelo lado da mãe';
function parentesco(pos) {
  if (pos === 1) return 'É daqui que a árvore sobe';
  let s = maiuscula(grau(pos)) + daRaiz();
  if (lado(pos)) s += ', ' + lado(pos);
  const n = ger(pos) - 1;
  if (n > 4) s += `. São ${n} gerações acima`;
  return s;
}

/* Caminho e elo mais fraco */
const caminho = pos => { const r = []; for (; pos > 1; pos >>= 1) r.push(pos); return r; };
function eloFraco(pos) {
  const c = caminho(pos).filter(q => !VIVOS.has(q) && !firme(q));
  if (!c.length) return null;
  const m = Math.min(...c.map(q => FORCA[nivel(q)]));
  return { pos: c.find(q => FORCA[nivel(q)] === m), todos: c };
}
const passoDe = pos => { const p = PES.get(pos); return (p && p.passo) || {}; };
const pendurados = pos => [...PES.keys()].filter(q => !ePista(q) && !acimaDePonteiro(q) && q > pos && (q >> (ger(q) - ger(pos))) === pos).length;

/* Documentos de uma pessoa: os que a citam e os que os fatos dela citam */
function docsDe(pos) {
  const p = PES.get(pos); if (!p || VIVOS.has(pos)) return [];
  const s = new Set();
  for (const d of DOCS.values()) if ((d.papeis || []).some(x => x.pos === pos)) s.add(d.slug);
  for (const k of passoDe(pos).docs || []) if (DOCS.has(k)) s.add(k);
  for (const f of p.fatos || []) for (const k of f.docs || []) if (DOCS.has(k)) s.add(k);
  return [...s].map(k => DOCS.get(k)).sort((a, b) => (a.ano || 9999) - (b.ano || 9999));
}
const ramosDoDoc = d => [...new Set((d.papeis || []).map(x => ramo(x.pos)).filter(Boolean))];
const foto = d => d && d.foto && D.fotos[d.foto] || null;
const lugarNome = s => LUG.has(s) ? LUG.get(s).nome : '';
const MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];
function dataBonita(s) {
  if (!s) return '';
  let m = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(s);
  if (m) return `${+m[1] === 1 ? '1º' : +m[1]} de ${MESES[m[2] - 1] || m[2]} de ${m[3]}`;
  m = /^(\d{1,2})\/(\d{4})$/.exec(s);
  if (m && MESES[m[1] - 1]) return `${MESES[m[1] - 1]} de ${m[2]}`;
  return s;
}
function diaMes(s) {
  const m = /^(\d{1,2})\/(\d{1,2})\/\d{4}$/.exec(s || '');
  if (m) return `${+m[1] === 1 ? '1º' : +m[1]} de ${MESES[m[2] - 1] || m[2]}`;
  const n = /^(\d{1,2})\/\d{4}$/.exec(s || '');
  if (n && MESES[n[1] - 1]) return MESES[n[1] - 1];
  return '';
}

/* Implexo: outras posições da árvore que são a mesma pessoa */
const canonDe = pos => { const p = PES.get(pos); return p && p.mesmo_que && PES.has(p.mesmo_que) ? p.mesmo_que : pos; };
function outrosLugares(pos) {
  const c = canonDe(pos);
  return [...PES.keys()].filter(q => q !== pos && !FORA.has(q) && !acimaDePonteiro(q) && canonDe(q) === c).sort((a, b) => a - b);
}

/* Quem aparece: pessoa, pista, casa vazia ou "?" */
function casas(maxG, pistas) {
  const m = new Map();
  const anda = pos => {
    const g = ger(pos);
    if (g > maxG) return;
    if (FORA.has(pos)) { m.set(pos, { pos, tipo: 'vazia' }); return; }
    const p = PES.get(pos), ok = p && (pistas || !ePista(pos));
    if (!ok) { m.set(pos, { pos, tipo: 'falta', nivel: 'falta' }); return; }
    m.set(pos, { pos, tipo: 'pessoa', nivel: pos === 1 ? 'raiz' : nivel(pos) });
    if (p.mesmo_que && PES.has(p.mesmo_que)) return; // a ascendência já está na posição canônica
    if (nivel(pos) === 'pista' && !PES.has(2 * pos) && !PES.has(2 * pos + 1)) return; // não se procura além de uma pista
    anda(2 * pos); anda(2 * pos + 1);
  };
  anda(1);
  return m;
}

/* SVG */
const NS = 'http://www.w3.org/2000/svg';
function S(tag, at = {}, ...f) {
  const e = document.createElementNS(NS, tag);
  for (const k in at) if (at[k] != null) e.setAttribute(k, at[k]);
  for (const x of f) if (x != null) e.append(x);
  return e;
}
const n1 = x => Math.round(x * 10) / 10, n2 = x => Math.round(x * 100) / 100;

/* Medir e quebrar nomes */
const medidor = document.createElement('canvas').getContext('2d');
const memo = new Map();
function largura(s, negrito) {
  const k = (negrito ? 'b' : 'n') + s;
  if (!memo.has(k)) { medidor.font = `${negrito ? 700 : 400} 100px Charter, "Bitstream Charter", Georgia, serif`; memo.set(k, medidor.measureText(s).width / 100); }
  return memo.get(k);
}
function pedacos(s) {
  const r = [];
  for (const w of s.split(/\s+/)) {
    if (r.length && /^(d[aeo]s?|de|e)$/i.test(r[r.length - 1].split(' ').pop())) r[r.length - 1] += ' ' + w; else r.push(w);
  }
  return r;
}
const memoQ = new Map();
/* Melhor jeito de partir o nome em n linhas (a linha mais larga fica a menor possível) */
function quebra(s, n) {
  const k = n + '|' + s; if (memoQ.has(k)) return memoQ.get(k);
  const p = pedacos(s); let melhor = null;
  if (p.length >= n) {
    const tenta = (i, falta, linhas) => {
      if (falta === 1) {
        const l = [...linhas, p.slice(i).join(' ')], w = Math.max(...l.map(x => largura(x, true)));
        if (!melhor || w < melhor.w - 1e-6) melhor = { l, w };
        return;
      }
      for (let j = i + 1; j <= p.length - falta + 1; j++) tenta(j, falta - 1, [...linhas, p.slice(i, j).join(' ')]);
    };
    tenta(0, n, []);
  }
  memoQ.set(k, melhor); return melhor;
}

/* Desenho dos padrões listrados, um por ramo */
function defsPadroes(pre) {
  const d = S('defs');
  for (const r of [0, 4, 5, 6, 7]) {
    const p = S('pattern', { id: `${pre}h${r}`, width: 7, height: 7, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' },
      S('rect', { width: 7, height: 7, fill: '#fff' }), S('rect', { width: 2.6, height: 7, class: `t${r} lista` }));
    d.append(p);
  }
  return d;
}
let nAm = 0;
const amostra = (n, r = 0) => { const id = 'am' + (++nAm); return `<svg class="amostra t${r}" viewBox="0 0 30 18" aria-hidden="true">${n === 'pista' ? `<defs><pattern id="${id}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#fff"/><rect width="2.4" height="6" class="t${r} lista"/></pattern></defs>` : ''}<rect x="1.5" y="1.5" width="27" height="15" class="casa n-${n}"${n === 'pista' ? ` style="fill:url(#${id})"` : ''}/>${n === 'falta' ? '<text x="15" y="13" text-anchor="middle">?</text>' : ''}</svg>`; };

/* Dica que segue o mouse */
const dica = $('#dica');
function mostraDica(html, x, y) {
  dica.innerHTML = html; dica.hidden = false;
  const w = dica.offsetWidth, h = dica.offsetHeight;
  dica.style.left = Math.max(8, Math.min(innerWidth - w - 8, x - w / 2)) + 'px';
  dica.style.top = (y - h - 16 < 8 ? y + 22 : y - h - 16) + 'px';
}
const escondeDica = () => { dica.hidden = true; };
function htmlDica(c) {
  if (c.tipo === 'falta') { const f = c.pos >> 1; return `<b>Falta descobrir</b><span>${c.dois ? 'os pais' : c.pos % 2 ? 'a mãe' : 'o pai'} de ${esc(nome(f))}</span>`; }
  const p = PES.get(c.pos);
  return `<b>${esc(nome(c.pos))}</b><span>${[c.pos === 1 ? '' : maiuscula(grau(c.pos)), anos(p)].filter(Boolean).map(esc).join(', ')}</span>${c.pos > 1 && !VIVOS.has(c.pos) ? `<span class="dn">${amostra(nivel(c.pos), ramo(c.pos))}${esc(NIVEIS[nivel(c.pos)].rot)}</span>` : ''}`;
}
