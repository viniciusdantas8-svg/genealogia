/* Mapa e Tempo: onde a família esteve e o que aconteceu, ano a ano. */
const estM = { ramo: '', ver: 'lugares' };
let telaMapa = null;
PAGINAS.mapa = slug => {
  const caixa = h('div.tela'), lado = h('div.mapa-lista', { 'aria-live': 'polite' }), comGente = NOMAPA.filter(o => o.pes.size), larga = () => innerWidth >= 900, esq = () => larga() ? 400 : 0;
  const mapa = new Mapa(caixa, { move: true, rotulos: 60, aoAbrir: l => { if (l.length > 1) mapa.cabe(l, [90, 90, 120, esq() + 90], 700); else location.hash = '#mapa/' + l[0].slug; } });
  const tudo = ms => { mapa.tocado = false; mapa.cabe(comGente.length ? comGente : NOMAPA, () => [60, 80, 110, esq() + 60], 60, ms); };
  const muda = () => { mapa.ramos = estM.ramo ? new Set([estM.ramo]) : null; mapa.juntos = null; mapa.marca(); if (!telaMapa.slug) mostra(); };
  const caminho = v => { mapa.acesa = mapa.acesa === v ? null : v; mapa.juntos = null; if (mapa.acesa) { mapa.tocado = true; mapa.cabe([v.de, v.para], () => [90, 130, 130, esq() + 110], 60, 700); } else tudo(600); };
  const mostra = (s = '') => { telaMapa.slug = s; mapa.acesa = null; const o = ONDE.get(s); lado.replaceChildren(...(o ? fichaLugar(o) : listaLugares(mostra, caminho))); lado.scrollTop = 0; if (o?.Y != null) { mapa.cabe([o], () => [80, 80, 110, esq() + 80], Math.max(entre(30, 160, mapa.k), 45), 700); mapa.tocado = true; } };
  const tempo = tocador(mapa); telaMapa = { mostra, slug: '' }; tudo(0);
  mostra(slug);
  return { titulo: 'Mapa', classe: 'com-mapa', nos: [h('div.mapa-tela', caixa, h('div.zoom', h('button', { type: 'button', 'aria-label': 'Aproximar', onclick: () => mapa.perto(1.7) }, icone('mais')), h('button', { type: 'button', 'aria-label': 'Afastar', onclick: () => mapa.perto(1 / 1.7) }, s('svg', { viewBox: '0 0 20 20', class: 'ico' }, s('path', { d: 'M4 10h12' }))), h('button', { type: 'button', onclick: () => tudo(600) }, 'Tudo')), tempo),
    h('aside.mapa-lado', h('header', h('h1', { tabindex: -1 }, 'Mapa'), ramosChips(estM, muda)), lado)], atualiza: s => { mostra(s); if (!s) tudo(600); } };
};
function listaLugares(refaz, caminho) {
  const vias = VIAGENS.filter(v => v.de.Y != null && v.para.Y != null && (!estM.ramo || ramo(v.p) === estM.ramo)).sort((a, b) => a.ano - b.ano);
  const abas = VIAGENS.length ? h('div.seg.baixa', { role: 'group', 'aria-label': 'O que listar' }, [['lugares', 'Lugares'], ['mudancas', 'Quem mudou']].map(([k, t]) => h('button', { type: 'button', 'aria-pressed': String(estM.ver === k), onclick: () => { estM.ver = k; refaz(); } }, t))) : '';
  if (abas && estM.ver === 'mudancas') return [abas, vias.length ? h('ul.mudancas', vias.map(v => h('li', rosto(v.p), h('div', linkP(v.p, null, '.nome'), h('button.lk', { type: 'button', title: 'Mostrar no mapa', onclick: () => caminho(v) }, `De ${v.de.nome} para ${v.para.nome}`), h('small', `Já está lá em ${v.ano}. ${Math.round(km(v.de, v.para)).toLocaleString('pt-BR')} km em linha reta.`))))) : h('p.vazio', 'Ninguém deste ramo aparece em duas cidades.')];
  const l = [...ONDE.values()].map(o => ({ o, g: [...o.pes.keys()].map(id => PES.get(id)).filter(p => !estM.ramo || ramo(p) === estM.ramo) })).filter(q => q.g.length || (!estM.ramo && (q.o.papeis.length || q.o.buscas.length))).sort((a, b) => b.g.length - a.g.length || b.o.papeis.length - a.o.papeis.length || a.o.nome.localeCompare(b.o.nome, 'pt-BR'));
  if (!l.length) return [h('p.vazio', 'Nenhum lugar ainda. Quando um papel ou uma lembrança disser a cidade, ela aparece aqui.')];
  const max = Math.max(1, ...l.map(q => q.g.length)), semPonto = l.filter(q => q.o.Y == null).length;
  return [abas, h('ul.lugares', l.map(({ o, g }) => h('li', h('a', { href: '#mapa/' + o.slug }, h('span', h('b', o.nome), h('small', [o.l.regiao !== o.nome && o.l.regiao, o.Y == null && 'sem ponto no mapa'].filter(Boolean).join(', '))), h('span.qtd', g.length ? conta(g.length, 'pessoa', 'pessoas') : o.papeis.length ? conta(o.papeis.length, 'papel', 'papéis') : 'só buscas'),
    h('i.pilha', { 'aria-hidden': 'true', style: `width:${g.length / max * 100}%` }, [0, 4, 5, 6, 7].map(t => [t, g.filter(p => ramo(p) === t).length]).filter(q => q[1]).map(([t, n]) => h('i.t' + t, { style: `flex:${n}` })))))),
  ), h('p.obs', `Quem está vivo não aparece no mapa.${semPonto ? ` ${semPonto > 1 ? `${semPonto} lugares ficaram` : 'Um lugar ficou'} sem ponto: falta saber onde é.` : ''}`)];
}
const anosDoLugar = o => { const a = EVENTOS.filter(e => e.lugar === o.slug && e.tipo !== 'papel').map(e => e.ano), de = Math.min(...a), ate = Math.max(...a); return !a.length ? '' : de === ate ? `em ${de}` : `de ${de} a ${ate}`; };
function fichaLugar(o) {
  const gente = [...o.pes.keys()].map(id => PES.get(id)).filter(p => !estM.ramo || ramo(p) === estM.ramo).map(p => ({ p, ev: eventosDe(p).filter(e => e.lugar === o.slug) })).sort((a, b) => (a.ev[0]?.ano || 9999) - (b.ev[0]?.ano || 9999));
  return [h('p', h('a.volta', { href: '#mapa' }, icone('volta'), 'Todos os lugares')), h('h2', { tabindex: -1 }, o.nome), h('p.sub', [o.l.regiao !== o.nome && o.l.regiao, anosDoLugar(o)].filter(Boolean).join(', ')), o.l.nota ? h('p.obs', o.l.nota) : o.l.aprox ? h('p.obs', 'Ponto aproximado, no meio do estado ou do país.') : '',
    gente.length ? h('ul.aqui', gente.map(({ p, ev }) => h('li', rosto(p), h('div', linkP(p, null, '.nome'), ev.length ? ev.map(e => h('small', `${e.cerca ? 'c. ' : ''}${e.ano}: ${e.texto}`)) : h('small', 'A lista de nomes diz que passou por aqui.'))))) : h('p.obs', 'Ninguém da família foi visto aqui ainda.'),
    o.papeis.length ? [h('h3', o.papeis.length > 1 ? 'Papéis daqui' : 'Papel daqui'), h('ul.simples', o.papeis.map(d => h('li', linkPapel(d), d.ano ? h('small', ` ${d.ano}`) : null)))] : '',
    o.buscas.length ? [h('h3', 'O que já foi procurado aqui'), h('ul.buscas', o.buscas.map(filaBusca))] : ''].flat(9).filter(Boolean);
}

/* ---------- Tempo ---------- */
const estT = { tipo: '', ramo: '' };
PAGINAS.tempo = () => {
  const todos = ACONTECIMENTOS; if (!todos.length) return { titulo: 'Linha do tempo', nos: [h('div.centro', cap('Linha do tempo'), bloco(null, null, h('p.vazio', 'Nenhuma data ainda. A primeira certidão já enche esta página.')))] };
  const grafico = h('div'), feed = h('div.feed');
  const muda = () => {
    const l = todos.filter(e => (!estT.tipo || e.tipo === estT.tipo) && (!estT.ramo || e.ramo === estT.ramo)), dec = new Map(); l.forEach(e => { const d = Math.floor(e.ano / 10) * 10; dec.set(d, [...(dec.get(d) || []), e]); });
    grafico.replaceChildren(barras(l, d => { let alvo; while (!(alvo = $(`[data-dec="${d}"]`, feed))) { const b = $('.mais-lista button', feed); if (!b) return; b.click(); } alvo.scrollIntoView({ behavior: calmo() ? 'auto' : 'smooth', block: 'start' }); }));
    feed.replaceChildren(...(l.length ? aosPoucos([...dec], ([d, es]) => h('section.decada', { 'data-dec': d }, h('h2', h('small', 'Década de'), String(d), h('small', conta(es.length, 'acontecimento', 'acontecimentos'))), h('ol.tempo.bloco', es.map((e, i) => itemTempo(e, null, e.ano !== es[i - 1]?.ano)))), '', 200, x => x[1].length) : [h('p.vazio', 'Nada com esse filtro.')]));
  };
  muda(); const usados = new Set(todos.map(e => e.tipo));
  return { titulo: 'Linha do tempo', aba: 'tempo', nos: [h('div.centro', cap('Linha do tempo', `${conta(todos.length, 'acontecimento', 'acontecimentos')} com data, de ${todos[0].ano} a ${todos[todos.length - 1].ano}.`), h('div.filtros', chips(estT, 'tipo', Object.entries(TIPOS).filter(([k]) => usados.has(k)), muda, 'O que mostrar'), ramosChips(estT, muda)), bloco('Quantos acontecimentos por década', null, grafico), feed)] };
};
/* Clicar numa década leva até ela na lista */
function barras(l, vai) {
  const d0 = Math.floor(EVENTOS[0].ano / 10) * 10, d1 = Math.floor(EVENTOS[EVENTOS.length - 1].ano / 10) * 10, n = (d1 - d0) / 10 + 1, q = Array(n).fill(0); l.forEach(e => q[(Math.floor(e.ano / 10) * 10 - d0) / 10]++);
  const max = Math.max(1, ...q), pula = Math.ceil(n / 11);
  return h('div.barras', { role: 'group', 'aria-label': 'Acontecimentos por década', style: `--n:${n}` }, q.map((v, i) => { const d = d0 + i * 10, b = h('button', { type: 'button', 'aria-label': `Década de ${d}: ${v}`, disabled: !v, onclick: () => vai(d) }, v === max && q.indexOf(max) === i ? h('b', String(v)) : null, h('i', { style: `--v:${(v / max).toFixed(3)}` }), h('em' + (i % pula ? '.salta' : ''), String(d))); return v ? comDica(b, () => [h('b', `Década de ${d}`), h('span', conta(v, 'acontecimento', 'acontecimentos'))]) : b; }));
}
