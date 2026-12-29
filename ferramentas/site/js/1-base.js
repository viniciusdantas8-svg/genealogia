'use strict';
/* Dados, parentesco, datas e as peças que todas as páginas usam. Texto da família entra sempre como texto, nunca como HTML. */
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const D = JSON.parse($('#dados').textContent), FAM = D.familia;
const PES = new Map(D.pessoas.map(p => [p.id, p])), PAPEL = new Map(D.papeis.map(d => [d.slug, d])), LUG = new Map(D.lugares.map(l => [l.slug, l]));
const calmo = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const maiuscula = s => s.charAt(0).toUpperCase() + s.slice(1), minuscula = s => s.charAt(0).toLowerCase() + s.slice(1);
const conta = (n, um, muitos) => `${n.toLocaleString('pt-BR')} ${n === 1 ? um : muitos}`;
const lista = l => l.length < 2 ? l.join('') : `${l.slice(0, -1).join(', ')} e ${l[l.length - 1]}`;
/* porChave(lista, x => chaves) devolve uma função que acha na hora quem tem aquela chave. Família grande não pode percorrer tudo a cada pergunta */
const porChave = (l, chaves) => { const m = new Map(); for (const x of l) for (const k of new Set(chaves(x))) if (m.has(k)) m.get(k).push(x); else m.set(k, [x]); return k => m.get(k) || []; };

/* h('a.nome', { href }, filhos...) monta um pedaço da página */
function h(oque, at, ...filhos) {
  const [tag, ...classes] = oque.split('.'), e = document.createElement(tag || 'div');
  if (classes.length) e.className = classes.join(' ');
  if (at != null && (typeof at !== 'object' || at instanceof Node || Array.isArray(at))) { filhos.unshift(at); at = null; }
  poe(e, at); e.append(...filhos.flat(9).filter(x => x != null && x !== false && x !== ''));
  return e;
}
function s(tag, at, ...filhos) { const e = document.createElementNS('http://www.w3.org/2000/svg', tag); poe(e, at); e.append(...filhos.flat().filter(x => x != null)); return e; }
function poe(e, at) {
  for (const [k, v] of Object.entries(at || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? '' : v);
  }
}

/* ---------- Quem é quem ---------- */
const ger = pos => 32 - Math.clz32(pos);
const em = pos => { const p = PES.get(String(pos)); return p?.mesmo_que ? PES.get(String(p.mesmo_que)) || p : p; };
const naArvore = p => !!p.pos, mulher = p => p.sexo ? p.sexo === 'F' : !!p.pos && p.pos % 2 === 1;
const ramo = p => !p.pos ? p.ramo || 0 : ger(p.pos) < 3 ? 0 : p.pos >> (ger(p.pos) - 3);
const RAMOS = [4, 5, 6, 7].filter(r => D.pessoas.some(p => p.pos && ramo(p) === r)).map(r => ({ n: r, nome: FAM.ramos?.[r]?.nome || '' }));
const nomeDe = p => [p.titulo, p.nome].filter(Boolean).join(' ');
const primeiro = p => p.nome.split(' ')[0];
const raiz = PES.get('1');
const NIVEIS = {
  provado: { rot: 'Provado', diz: 'Um registro de época, que alguém leu, diz o parentesco.' },
  certo: { rot: 'Certeza da família', diz: 'É pai, mãe ou avô de alguém vivo, ou está numa certidão de casa.' },
  provavel: { rot: 'Provável', diz: 'Encaixa e nada desmente, mas nenhum registro diz com todas as letras.' },
  familia: { rot: 'Memória da família', diz: 'A família conta, e ainda falta achar o papel.' },
  pista: { rot: 'Possível, é pista', diz: 'É só uma possibilidade. Não conta como antepassado.' },
  falta: { rot: 'Falta descobrir', diz: 'Ninguém sabe ainda.' }
};
const GRAU = [['', ''], ['pai', 'mãe'], ['avô', 'avó'], ['bisavô', 'bisavó'], ['trisavô', 'trisavó'], ['tataravô', 'tataravó'], ['pentavô', 'pentavó'], ['hexavô', 'hexavó'], ['heptavô', 'heptavó'], ['octavô', 'octavó'], ['nonavô', 'nonavó']];
const GRUPO = ['', 'pais', 'avós', 'bisavós', 'trisavós', 'tataravós', 'pentavós', 'hexavós', 'heptavós', 'octavós', 'nonavós'];
const grupo = g => GRUPO[g - 1] || `${g - 1} gerações acima`;
const grau = p => (GRAU[ger(p.pos) - 1] || ['antepassado', 'antepassada'])[mulher(p) ? 1 : 0];
const daRaiz = () => raiz && !FAM.sem_vivos ? ` de ${primeiro(raiz)}` : '';
function parentesco(p) {
  if (!p.pos) return p.quem ? maiuscula(p.quem) : p.tipo === 'ligado' ? 'Citado nos papéis' : 'Na lista da família';
  if (p.pos === 1) return 'É daqui que a árvore sobe';
  const lado = ger(p.pos) < 3 ? '' : `, pelo lado ${p.pos >> (ger(p.pos) - 2) === 2 ? 'do pai' : 'da mãe'}`;
  return maiuscula(grau(p)) + daRaiz() + lado;
}
const dePai = (p, n) => p.pos ? em(2 * p.pos + n) : null;
const comNome = (() => { let acha; return nome => (acha ||= porChave(D.pessoas.filter(p => !p.mesmo_que && p.tipo !== 'nao'), p => [dobra(p.nome)]))(dobra(nome)); })();
const achaNome = (nome, perto) => { const l = comNome(nome); return l.length === 1 ? l[0] : l.find(p => perto && dobra(p.quem || '').includes(dobra(perto.nome))) || null; };

/* ---------- Datas ---------- */
const MESES = 'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split(' ');
const inteira = t => { const m = /(\d{1,2})\/(\d{1,2})\/(\d{4})/.exec(t || ''); return m && MESES[m[2] - 1] ? { d: +m[1], m: +m[2], a: +m[3] } : null; };
const diaMes = x => `${x.d === 1 ? '1º' : x.d} de ${MESES[x.m - 1]}`;
const dataBonita = t => { const x = inteira(t); return x ? `${diaMes(x)} de ${x.a}` : t || ''; };
const doIso = t => { const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(t || ''); return m ? diaMes({ d: +m[3], m: +m[2] }) : ''; };
const batismo = t => /batizad/i.test(t || '');
const eCerca = b => /cerca|volta|antes|depois|talvez|\?/i.test(b?.texto || '');
/* "12/11/1899, em Juiz de Fora" vira { data: '12 de novembro de 1899', lugar: 'Juiz de Fora' } */
function fato(b) {
  if (!b) return null;
  const x = inteira(b.texto), lug = LUG.get(b.lugar), resto = (b.texto || '').replace(/^\s*\d[\d/]*\s*,?\s*/, '');
  const data = x ? `${batismo(b.texto) ? 'batismo em ' : ''}${diaMes(x)} de ${x.a}` : b.ano ? (eCerca(b) ? (/antes|depois/i.test(b.texto) ? b.texto.split(',')[0] : `cerca de ${b.ano}`) : String(b.ano)) : b.texto || '';
  return { data, ano: b.ano, dia: x, lugar: lug ? lug.nome : (/^(?:em|no|na) (\p{Lu}[^,.]+)/u.exec(resto) || [])[1] || '', slug: lug?.slug };
}
function idade(p) {
  const a = p.nasc, b = p.morte; if (!a?.ano || !b?.ano) return null;
  const x = inteira(a.texto), y = inteira(b.texto), certa = x && y && !batismo(a.texto);
  return { n: Math.max(0, b.ano - a.ano - (certa && (y.m < x.m || y.m === x.m && y.d < x.d) ? 1 : 0)), certa: !!certa };
}
const anosDe = i => i ? `${i.certa ? '' : 'uns '}${conta(i.n, 'ano', 'anos')}` : '';
function vida(p) { // "1899 a 1968"
  if (p.vivo) return mulher(p) ? 'viva' : 'vivo';
  if (p.anos) return p.anos;
  const n = p.nasc?.ano, m = p.morte?.ano, a = n && (eCerca(p.nasc) ? `cerca de ${n}` : n), b = m && (eCerca(p.morte) ? `cerca de ${m}` : m);
  return a && b ? `${a} a ${b}` : a ? `nasceu em ${a}` : b ? `morreu em ${b}` : '';
}

/* ---------- Busca que perdoa a grafia: Thereza acha Teresa, Jequitiba acha Jequitibá ---------- */
const dobra = t => String(t ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const SOM = [[/ph/g, 'f'], [/th/g, 't'], [/ch/g, 'x'], [/qu(?=[eiy])/g, 'k'], [/c(?=[eiy])|ss|z/g, 's'], [/g(?=[eiy])/g, 'j'], [/[cq]/g, 'k'], [/h/g, ''], [/y/g, 'i'], [/w/g, 'v'], [/(.)\1+/g, '$1']];
const som = t => SOM.reduce((a, [r, por]) => a.replace(r, por), dobra(String(t ?? '').replace(/ç/gi, 's')));
/* todas as palavras do pedido começam alguma palavra do texto */
const casa = (pedido, texto) => { const t = ' ' + som(texto).replace(/[^a-z0-9]+/g, ' '); return som(pedido).split(/[^a-z0-9]+/).filter(Boolean).every(w => t.includes(' ' + w)); };

/* ---------- O que aconteceu: uma linha do tempo só, com pessoas e papéis ---------- */
const TIPOS = { nasce: 'Nascimentos e batismos', casa: 'Casamentos', morre: 'Mortes', vida: 'Outros fatos', papel: 'Papéis' };
const EVENTOS = (() => {
  const r = [], casais = new Map(), usados = new Set(), registroDe = porChave(D.papeis, d => [d.papeis?.[0]?.id]);
  const tipoDe = t => /^(Nasce|Já nasce|É batizad)/.test(t) ? 'nasce' : /^Morre\b/.test(t) ? 'morre' : /^Casa(-se)? (com|de novo|pela)\b/.test(t) ? 'casa' : 'vida';
  for (const p of D.pessoas) {
    if (p.vivo || p.mesmo_que || p.tipo === 'nao') continue;
    const tem = {}, novo = (tipo, x) => { const e = { tipo, pes: [p.id], ramo: ramo(p), docs: [], ...x }; if (!e.ano) return; tem[tipo] = [...(tem[tipo] || []), e]; r.push(e); return e; };
    for (const f of p.fatos || []) {
      const tipo = tipoDe(f.texto), par = p.pos ? `${f.ano}|${Math.min(p.pos, p.pos ^ 1)}` : '';
      (f.docs || []).forEach(d => usados.add(d));
      if (tipo === 'casa' && par && casais.has(par)) { const e = casais.get(par); e.pes.push(p.id); e.docs = [...new Set([...e.docs, ...(f.docs || [])])]; continue; }
      const e = novo(tipo, { ano: f.ano, data: f.data, lugar: f.lugar, texto: f.texto, docs: (f.docs || []).filter(d => PAPEL.has(d)), cerca: /cerca|volta|talvez/i.test(f.data || '') });
      if (tipo === 'casa' && par && e) casais.set(par, e);
    }
    for (const [campo, tipo, verbo] of [['nasc', 'nasce', 'Nasce'], ['morte', 'morre', 'Morre']]) {
      const b = p[campo], f = fato(b), outro = e => f.dia && batismo(e.texto) && !batismo(b.texto); // nasceu num dia e foi batizado em outro
      if (!b?.ano || (tem[tipo] || []).some(e => Math.abs(e.ano - b.ano) < 2 && !outro(e))) continue;
      const docs = registroDe(p.id).filter(d => Math.abs(d.ano - b.ano) < 2 && (tipo === 'nasce' ? /nasc|batis/ : /obito|sepult/).test(dobra(d.tipo))).map(d => d.slug); docs.forEach(d => usados.add(d));
      novo(tipo, { ano: b.ano, data: f.dia ? `${f.dia.d}/${f.dia.m}/${f.dia.a}` : '', quando: eCerca(b) ? f.data : '', lugar: b.lugar, docs, cerca: eCerca(b), texto: `${verbo}${f.lugar ? ` em ${f.lugar}` : ''}.` });
    }
  }
  for (const d of D.papeis) if (d.ano && !usados.has(d.slug)) r.push({ tipo: 'papel', ano: d.ano, data: d.data, lugar: d.lugar, texto: d.titulo, pes: [...new Set((d.papeis || []).map(x => x.id).filter(i => PES.has(i) && !PES.get(i).vivo))], ramo: ramoDoPapel(d), docs: [d.slug] });
  const chave = e => { const x = inteira(e.data); return e.ano * 1e4 + (x ? x.m * 100 + x.d : 0); };
  return r.sort((a, b) => chave(a) - chave(b));
})();
/* Os fatos da vida de uma pessoa, sem os papéis soltos */
const eventosDe = (() => { const acha = porChave(EVENTOS.filter(e => e.tipo !== 'papel'), e => e.pes); return p => acha(p.id); })();
/* O batismo do filho está na ficha dele, na do pai e na da mãe, com o mesmo papel. Na linha do tempo da família é um acontecimento só */
const ACONTECIMENTOS = (() => {
  const donos = new Map(), chaves = e => e.docs.map(d => `${d}|${e.data || e.ano}`), forte = e => e.tipo !== 'vida' && e.tipo !== 'papel';
  for (const e of [...EVENTOS.filter(forte), ...EVENTOS.filter(e => e.tipo === 'vida')]) for (const k of chaves(e)) if (!donos.has(k)) donos.set(k, e);
  return EVENTOS.filter(e => { const d = e.tipo === 'vida' && chaves(e).map(k => donos.get(k)).find(x => x !== e); if (d) d.com = [...new Set([...(d.com || []), ...e.pes])].filter(i => !d.pes.includes(i)); return !d; });
})();
function ramoDoPapel(d) { const l = [...new Set((d.papeis || []).map(x => PES.get(x.id)).filter(Boolean).map(ramo).filter(Boolean))]; return l.length === 1 ? l[0] : 0; }
const papeisDe = (() => {
  const acha = porChave(D.papeis, d => (d.papeis || []).map(x => x.id)), ordem = new Map(D.papeis.map((d, i) => [d, i]));
  return p => [...new Set([...acha(p.id), ...[...(p.passo?.docs || []), ...(p.fatos || []).flatMap(f => f.docs || [])].map(d => PAPEL.get(d)).filter(Boolean)])].sort((a, b) => (a.ano || 9999) - (b.ano || 9999) || ordem.get(a) - ordem.get(b));
})();
const GENTE = D.pessoas.filter(p => !p.mesmo_que && p.tipo !== 'nao');
const ANTEPASSADOS = GENTE.filter(p => p.pos > 1 && p.nivel !== 'pista');

/* Irmão, tio e segundo casamento: o que a árvore conta deles entra na ficha de quem está na lista */
for (const p of D.pessoas) for (const c of ['irmaos', 'pares', 'irmaos_e_filhos']) for (const x of p[c] || []) for (const y of [x, ...(x.filhos || [])]) {
  const q = !y.vivo && achaNome(y.nome, p); if (!q || q.pos) continue;
  q.nivel ||= y.nivel; q.nota ||= y.nota || (y === x && x.relacao ? `${maiuscula(x.relacao)} de ${p.nome}.` : '');
  if (y.por_que || y.falta || y.contra) q.passo ||= { por_que: y.por_que, contra: y.contra, falta: y.falta, docs: y.docs || [] };
}

const linkP = (p, texto, classe = '') => p.vivo ? h('span' + classe, texto || nomeDe(p)) : h('a' + classe, { href: '#pessoa/' + encodeURIComponent(p.id) }, texto || nomeDe(p));

/* ---------- Peças ---------- */
const ICONES = {
  inicio: 'M3 9.5 10 3.5l7 6M5 8v8.5h10V8', arvore: 'M2.5 8h5v4h-5zM12.5 3h5v4h-5zM12.5 13h5v4h-5zM7.5 10H10M10 5v10M10 5h2.5M10 15h2.5', leque: 'M2 15a8 8 0 0 1 16 0zM6.5 15a3.5 3.5 0 0 1 7 0M10 7v4.5M4.7 9.2l2.7 3.4M15.3 9.2l-2.7 3.4',
  pessoas: 'M10 7a2.7 2.7 0 1 1-5.4 0A2.7 2.7 0 0 1 10 7M2.5 16c0-3 2-4.8 4.8-4.8S12 13 12 16M12.5 4.7a2.5 2.5 0 0 1 0 4.7M14 11.5c2.2.4 3.5 2 3.5 4.5', mapa: 'M10 17.5s5.5-5 5.5-9.3a5.5 5.5 0 0 0-11 0c0 4.3 5.5 9.3 5.5 9.3zM12 8.2a2 2 0 1 1-4 0 2 2 0 0 1 4 0',
  tempo: 'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0M10 6v4.2l3 1.8', papeis: 'M5 2.5h7l3.5 3.5v11.5H5zM12 2.5V6h3.5M7.5 10h5M7.5 13h5', pesquisa: 'M4 4.5h12M4 9h6M4 13.5h4M16.3 12.6a2.9 2.9 0 1 1-5.8 0 2.9 2.9 0 0 1 5.8 0M15.5 14.7l2.3 2.3',
  historias: 'M10 5.5C8 4 5.5 3.7 2.5 4v11.5c3-.3 5.5 0 7.5 1.5 2-1.5 4.5-1.8 7.5-1.5V4c-3-.3-5.5 0-7.5 1.5zM10 5.5V17', buscar: 'M14 8.5a5.5 5.5 0 1 1-11 0 5.5 5.5 0 0 1 11 0M12.7 12.7l4.8 4.8', visual: 'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0M10 3v14M10 6.5h6M10 10h7M10 13.5h6', pontos: 'M4.5 10h.01M10 10h.01M15.5 10h.01',
  nasce: 'M10 17v-7M10 10.5c0-3-2-5-5.5-5 0 3 2 5 5.5 5zM10 8.5C10 5.9 11.8 4 15 4c0 2.8-1.8 4.5-5 4.5z', casa: 'M11.5 11.5a4 4 0 1 1-8 0 4 4 0 0 1 8 0M16.5 11.5a4 4 0 1 1-8 0 4 4 0 0 1 8 0', morre: 'M8 9h4v8H8zM10 2.5c1.6 1.7 1.6 2.9 0 4.2-1.6-1.3-1.6-2.5 0-4.2', vida: 'M10 3.5l2 4.2 4.6.6-3.4 3.2.9 4.6-4.1-2.3-4.1 2.3.9-4.6-3.4-3.2 4.6-.6z', papel: 'M5 2.5h7l3.5 3.5v11.5H5zM12 2.5V6h3.5M7.5 10h5M7.5 13h5',
  copiar: 'M7.5 7.5h9v9h-9zM12.5 7.5v-4h-9v9h4', imprimir: 'M6 7V3h8v4M6 14H3V7h14v7h-3M6 11.5h8V17H6z', conversa: 'M10 3.5c4.2 0 7.5 2.7 7.5 6.2s-3.3 6.2-7.5 6.2c-1 0-2-.2-2.9-.5L3.5 17l1-3A5.7 5.7 0 0 1 2.5 9.7c0-3.5 3.3-6.2 7.5-6.2z', seta: 'M8 5l5 5-5 5', volta: 'M12 5l-5 5 5 5', fechar: 'M5 5l10 10M15 5 5 15', mais: 'M10 4v12M4 10h12', certo: 'M4 10.5l4 4 8-9', detalhes: 'M3 4.5h14v11H3zM8.7 8.6a1.6 1.6 0 1 1-3.2 0 1.6 1.6 0 0 1 3.2 0M4.8 13c.3-1.2 1.1-1.8 2.3-1.8s2 .6 2.3 1.8M11.8 8.4h2.8M11.8 11.6h2.8',
  jornal: 'M3 4h11v12.5H4.6A1.6 1.6 0 0 1 3 14.9zM14 7.5h3v7.4a1.5 1.5 0 0 1-3 0M5.6 7h5.8M5.6 10h5.8M5.6 13h3.6', carta: 'M3 5h14v10.5H3zM3.4 5.6 10 11l6.6-5.4', navio: 'M3 12h14l-2 4.5H5zM6 12V8.5h8V12M9 8.5V5h3v3.5', foto: 'M3 6h3l1.3-2h5.4L14 6h3v10H3zM13 11a3 3 0 1 1-6 0 3 3 0 0 1 6 0', som: 'M4 8.5v3M7 6v8M10 3.5v13M13 6v8M16 8.5v3', fora: 'M8 4H4v12h12v-4M11 3.5h5.5V9M16.5 3.5 9 11'
};
const icone = n => s('svg', { viewBox: '0 0 20 20', class: 'ico', 'aria-hidden': 'true' }, s('path', { d: ICONES[n] || '' }));
const retratos = new Map(D.pessoas.filter(p => p.retrato).map(p => [p.id, p.retrato]));
/* Rosto: a foto da pessoa ou um desenho simples */
function rosto(p, classe = '') {
  const sx = p.sexo || (p.pos > 1 ? (p.pos % 2 ? 'F' : 'M') : ''), e = h(`span.rosto.s-${sx || 'N'}${classe}`, { 'aria-hidden': 'true' }), foto = !p.vivo && retratos.get(p.id);
  const desenho = () => s('svg', { viewBox: '0 0 40 40' }, sx === 'F' ? s('path', { class: 'cabelo', d: 'M11 26c-2-10 .5-18 9-18s11 8 9 18c-4 2.6-14 2.6-18 0z' }) : null, s('circle', { cx: 20, cy: 16.5, r: 6.6 }), s('path', { d: 'M6 40c0-9 6.3-13.5 14-13.5S34 31 34 40z' }));
  if (foto) { const i = h('img', { src: foto, alt: '', loading: 'lazy', onerror: () => i.replaceWith(desenho()) }); e.append(i); } else e.append(desenho());
  return e;
}
const cor = r => h(`i.cor.t${r || 0}`, { 'aria-hidden': 'true' });
const selo = n => h(`span.selo.n-${n}`, { title: NIVEIS[n]?.diz }, NIVEIS[n]?.rot || '');
/* Um cartão da página, com título e, se houver, uma ação à direita */
const bloco = (titulo, acao, ...dentro) => h('section.bloco', titulo ? h('header', h('h2', titulo), acao) : null, dentro);
const linha = (margem, ...dentro) => h('div.linha', h('div.marg', margem), h('div.corpo', dentro));
const botao = (texto, clique, classe = '.bt', ico) => h('button' + classe, { type: 'button', onclick: clique }, ico ? icone(ico) : null, h('span', texto));
/* "um texto com um [[papel-1868|link para um papel]]" */
const rico = t => String(t ?? '').split(/\[\[([\w-]+)\|([^\]]+)\]\]/).map((x, i, l) => i % 3 === 0 ? x : i % 3 === 1 ? (PAPEL.has(x) ? h('a', { href: '#papel/' + x }, l[i + 1]) : l[i + 1]) : null);
let sumico;
function recado(texto) { const r = $('#recado'); r.textContent = texto; r.classList.add('vem'); clearTimeout(sumico); sumico = setTimeout(() => r.classList.remove('vem'), 3200); }
async function copia(texto, aviso) {
  try { await navigator.clipboard.writeText(texto); } catch { // página aberta do computador: em alguns navegadores só assim
    const t = h('textarea', { readonly: true, class: 'so-fala' }); t.value = texto; document.body.append(t); t.select(); document.execCommand('copy'); t.remove();
  }
  recado(aviso);
}
/* Um pedido pronto para colar na conversa. A versão sem os vivos vai para parentes, que não têm essa conversa */
const pedir = (texto, rotulo = 'Copiar pedido') => FAM.sem_vivos ? null : botao(rotulo, () => copia(texto, 'Copiado. Cole na conversa com o Claude.'), '.pedir', 'copiar');
/* Dica que segue o ponteiro. Tudo o que ela diz também está na ficha ou na lista */
const dica = $('#dica');
function mostraDica(x, y, ...dentro) {
  dica.replaceChildren(...dentro); dica.hidden = false; const w = dica.offsetWidth, a = dica.offsetHeight;
  dica.style.left = Math.max(8, Math.min(innerWidth - w - 8, x - w / 2)) + 'px'; dica.style.top = (y - a - 14 < 8 ? y + 20 : y - a - 14) + 'px';
}
const comDica = (e, dentro) => {
  const vem = ev => { const r = e.getBoundingClientRect(); mostraDica(ev.clientX || r.x + r.width / 2, ev.clientY || r.y, ...dentro()); }, vai = () => { dica.hidden = true; };
  e.addEventListener('pointermove', vem); e.addEventListener('focus', () => vem({})); e.addEventListener('pointerleave', vai); e.addEventListener('blur', vai); e.addEventListener('click', vai);
  return e;
};
