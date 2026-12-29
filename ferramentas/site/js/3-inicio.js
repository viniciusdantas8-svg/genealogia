/* Início: a capa com o mapa, quem já tem nome, o que fazer agora, o que chegou por último e as datas do mês. */
const PAGINAS = {};
const cap = (titulo, sub, ...dentro) => h('header.cap', h('h1', { tabindex: -1 }, titulo), sub ? h('p', sub) : null, dentro);
/* O nível vai no desenho, não só na cor. Quem está só na lista de nomes ganha uma bolinha */
const casinha = p => h(`i.casa.t${ramo(p)}.${p.pos ? 'n-' + p.nivel : p.tipo === 'ligado' ? 'n-citado' : 'n-lista'}`, { 'aria-hidden': 'true' });
const gerMax = Math.max(raiz ? 1 : 0, ...ANTEPASSADOS.map(p => ger(p.pos)));

/* Botão de tocar, linha dos anos e o ano. Serve para a capa e para a página do mapa */
function tocador(mapa) {
  if (nosAnos.length < 2 || nosAnos[0] === nosAnos[nosAnos.length - 1]) return null;
  const de = Math.min(...nosAnos), fim = Math.max(...nosAnos), ano = h('output', String(fim)), regua = h('input', { type: 'range', min: de, max: fim, value: fim, 'aria-label': 'Ano' });
  const desenho = s('path'), bt = h('button.toca', { type: 'button' }, s('svg', { viewBox: '0 0 20 20', 'aria-hidden': 'true' }, desenho));
  const estado = toca => { desenho.setAttribute('d', toca ? 'M6 4h3v12H6zM11 4h3v12h-3z' : 'M6.5 3.5 16 10l-9.5 6.5z'); bt.setAttribute('aria-label', toca ? 'Parar' : 'Ver os anos passarem'); bt.title = bt.getAttribute('aria-label'); };
  const mostra = (a, acabou) => { ano.textContent = a; regua.value = a; regua.style.setProperty('--ate', `${(a - de) / (fim - de) * 100}%`); if (acabou) estado(false); };
  const toca = () => { estado(true); mapa.toca(mostra, 7500); };
  bt.addEventListener('click', () => { if (mapa.relogio) { mapa.parar(); estado(false); } else toca(); });
  regua.addEventListener('input', () => { mapa.parar(); estado(false); const a = +regua.value; mostra(a); mapa.ate = a >= fim ? Infinity : a; mapa.juntos = null; mapa.marca(); });
  estado(false); mostra(fim);
  return Object.assign(h('div.tocador', bt, regua, ano), { toca });
}

let jaTocou = false;
function capa() {
  const caixa = h('div.capa-mapa'), comGente = NOMAPA.filter(o => o.pes.size), antigo = EVENTOS[0], larga = matchMedia('(min-width:900px)');
  const mapa = new Mapa(caixa, { noite: true, aoAbrir: l => { location.hash = l.length > 1 ? '#mapa' : '#mapa/' + l[0].slug; } });
  mapa.cabe(comGente.length ? comGente : NOMAPA, (w, a) => larga.matches ? [44, Math.max(70, w * .06), 84, Math.min(w * .5, 800)] : [a * .5, 50, 86, 50], 60, 0);
  let longe = null; for (const a of comGente) for (const b of comGente) { const d = a !== b && !a.l.aprox && !b.l.aprox ? km(a, b) : 0; if (d > (longe?.d || 150)) longe = { d, l: [a, b].sort((x, y) => x.ano - y.ano) }; }
  const tempo = tocador(mapa); if (tempo && !jaTocou) { jaTocou = true; requestAnimationFrame(() => tempo.toca()); }
  const numero = (n, um, muitos, para) => n ? h('a', { href: para }, h('b', n.toLocaleString('pt-BR')), n === 1 ? um : muitos) : null;
  return h('section.capa', caixa, h('div.centro', h('div.capa-texto',
    h('h1', { tabindex: -1 }, FAM.titulo),
    h('p', gerMax > 1 ? (antigo ? `${gerMax} gerações, desde ${antigo.cerca ? 'cerca de ' : ''}${antigo.ano}.` : `${gerMax} gerações, e a pesquisa está só começando.`) : antigo ? `A história começa ${antigo.cerca ? 'por volta de' : 'em'} ${antigo.ano}.` : 'A pesquisa está começando.', longe ? ` De ${longe.l[0].nome} a ${longe.l[1].nome}.` : ''),
    h('div.numeros', numero(GENTE.length, 'pessoa', 'pessoas', '#pessoas'), numero(D.papeis.length, 'papel', 'papéis', '#papeis'), numero([...ONDE.values()].filter(o => o.pes.size).length, 'lugar', 'lugares', '#mapa'), numero(D.buscas.length, 'busca feita', 'buscas feitas', '#pesquisa')),
    h('div.botoes', raiz ? h('a.bt.cheio', { href: '#arvore' }, icone('arvore'), h('span', 'Ver a árvore')) : h('a.bt.cheio', { href: '#pessoas' }, icone('pessoas'), h('span', 'Ver as pessoas')), NOMAPA.length ? h('a.bt', { href: '#mapa' }, icone('mapa'), h('span', 'Abrir o mapa')) : null)), tempo));
}

/* ---------- Quem já tem nome: uma fila por geração, dos pais para cima ---------- */
const foraDaPesquisa = n => (FAM.fora || []).some(f => { while (n > f) n >>= 1; return n === f; });
function geracoes() {
  if (!raiz || gerMax < 2) return null;
  const topo = Math.min(gerMax, 7);
  const casaDe = n => {
    const p = PES.get(String(n)), filho = em(n >> 1);
    if (!p) {
      if (foraDaPesquisa(n)) return comDica(h('i.cel.n-fora'), () => [h('b', 'Fora da pesquisa'), h('span', 'A família preferiu não procurar este lado.')]);
      if (!filho || PES.get(String(n >> 1))?.mesmo_que) return h('i.cel');
      const texto = `Falta descobrir: ${n % 2 ? 'mãe' : 'pai'} de ${nomeDe(filho)}`;
      return comDica(filho.vivo ? h('i.cel.n-falta') : h('a.cel.n-falta', { href: `#pessoa/${filho.id}/pesquisa`, 'aria-label': texto }), () => [h('b', texto)]);
    }
    const q = em(n), rot = [h('span.todo', p.nome || q.nome), h('span.curto', FAM.nomes_curtos?.[n] || primeiro(q))], at = `cel.casa.t${ramo(p)}.n-${p.nivel}`;
    return comDica(q.vivo ? h('span.' + at, rot) : h('a.' + at, { href: '#pessoa/' + q.id, 'aria-label': `${nomeDe(q)}, ${grau(p)}` }, rot), () => [h('b', nomeDe(q)), h('span', [maiuscula(grau(p)), vida(q)].filter(Boolean).join(', ')), h('span', NIVEIS[p.nivel]?.rot || '')]);
  };
  const filas = []; for (let g = topo; g >= 2; g--) {
    const ini = 2 ** (g - 1), todos = Array.from({ length: ini }, (_, i) => ini + i), tem = todos.filter(n => PES.has(String(n))).length;
    filas.push(h('div.fila', h('div.rot', h('b', maiuscula(grupo(g))), h('small', `${tem} de ${ini}`)), h('div.celas', { style: `--n:${ini}` }, todos.map(casaDe))));
  }
  const acima = ANTEPASSADOS.filter(p => ger(p.pos) > topo).length, usados = new Set(D.pessoas.filter(p => p.pos).map(p => p.nivel));
  return bloco('Quem já tem nome', h('a.vai', { href: '#arvore' }, 'Abrir a árvore'), h('p.sub', 'Cada casa é uma pessoa. Embaixo ficam os pais, e cada fila acima é uma geração mais antiga.'), h('div.filas', filas), acima ? h('p.obs', `E mais ${conta(acima, 'pessoa', 'pessoas')} em gerações acima destas.`) : null,
    h('div.legendas', RAMOS.some(r => r.nome) ? h('ul.legenda', RAMOS.filter(r => r.nome).map(r => h('li', cor(r.n), r.nome))) : null, h('ul.legenda', Object.keys(NIVEIS).filter(n => n === 'falta' || usados.has(n)).map(n => h('li', { title: NIVEIS[n].diz }, h(`i.casa.t0.n-${n}`, { 'aria-hidden': 'true' }), NIVEIS[n].rot)))));
}

/* ---------- O que fazer agora ---------- */
function pedidoDe(i) {
  const fim = 'Anote no diário o que você leu, mesmo se não achar.';
  if (!i.quando && !i.onde) return `Vamos ${minuscula(i.titulo)}.${i.frase ? ` O que falta: ${minuscula(i.frase)}` : ''} ${fim}`;
  const onde = i.lugar ? (/^talvez/.test(i.lugar) ? ` O lugar é um palpite: ${i.lugar.replace(/^talvez em /, '')}.` : ` Lugar: ${i.lugar}.`) : '';
  return `Procure este papel da família: ${minuscula(i.titulo)}${i.quando ? `, ${i.quando}` : ''}.${onde} ${maiuscula(i.frase || '')}. ${fim}`.replace(/\.\s*\./g, '.');
}
const tarefa = (i, n, comNome = true) => h('li.tarefa', n ? h('b.num', String(n)) : null, h('div',
  h('h3', comNome && i.id && PES.has(i.id) ? h('a', { href: `#pessoa/${i.id}` }, i.titulo) : i.titulo),
  i.quando || i.lugar ? h('p', maiuscula([i.quando, i.lugar && (/^talvez/.test(i.lugar) ? i.lugar : `em ${i.lugar}`)].filter(Boolean).join(', ')) + '.') : null,
  i.frase ? h('p.obs', maiuscula(i.frase).replace(/([^.!?])$/, '$1.')) : null,
  i.porque?.length ? h('p.obs', maiuscula(i.porque.join(', e ')) + '.') : null,
  pedir(pedidoDe(i))));
function agora() {
  const itens = D.falta.itens.filter(i => !i.antes);
  if (!itens.length && !raiz) return bloco('O que fazer agora', null, h('p', 'A lista de nomes já existe. O próximo passo é ligar quem é filho de quem.'), pedir('Monte a árvore da família com os nomes que já temos na lista e me diga o que falta para ligar cada um.'));
  if (!itens.length && !FAM.sem_vivos && !ANTEPASSADOS.some(p => !p.vivo)) return bloco('O que fazer agora', null, h('p', 'Comece pelos avós: o nome, a cidade e mais ou menos quando nasceram. Uma certidão guardada em casa já traz o nome dos pais deles.'), pedir('Vamos começar pelos meus avós. Me pergunte o que você precisa saber e que papéis eu posso procurar em casa.'));
  if (!itens.length) return null;
  return bloco(FAM.sem_vivos ? 'Você tem algum destes papéis?' : 'O que fazer agora', itens.length > 3 ? h('a.vai', { href: '#pesquisa' }, `Ver tudo (${D.falta.itens.length})`) : null, h('p.sub', FAM.sem_vivos ? 'Às vezes está numa gaveta da sua casa. Conte para quem mandou esta página.' : 'O que mais destrava a pesquisa. Copie o pedido e cole na conversa com o Claude.'), h('ol.tarefas', itens.slice(0, 3).map((i, n) => tarefa(i, n + 1))));
}

function chegou() {
  const guardados = D.papeis.filter(d => d.guardado).sort((a, b) => b.guardado.localeCompare(a.guardado)), novos = guardados.length > 2, l = [...guardados, ...D.papeis.filter(d => !d.guardado)].slice(0, 5); if (!l.length) return null;
  return bloco(novos ? 'Papéis que chegaram por último' : 'Papéis da família', D.papeis.length > l.length ? h('a.vai', { href: '#papeis' }, `Ver os ${D.papeis.length}`) : null, h('div.galeria.recentes', l.map(d => cartaoPapel(d, novos && d.guardado ? `guardado em ${doIso(d.guardado)}` : ''))));
}

/* ---------- Datas do mês ---------- */
const diz = e => { const l = e.pes.map(i => PES.get(i)).filter(Boolean); return l.length ? [linkP(l[0], null, '.nome'), ' ', minuscula(e.texto).replace(/\.$/, '')] : e.texto.replace(/\.$/, ''); };
function nesteMes(hoje = new Date()) {
  const datas = ACONTECIMENTOS.map(e => ({ e, x: inteira(e.data) })).filter(q => q.x && q.e.tipo !== 'papel'); if (!datas.length) return null;
  const m = hoje.getMonth() + 1, item = q => h('li', h('time', h('b', String(q.x.d)), MESES[q.x.m - 1].slice(0, 3)), h('p', diz(q.e), `, em ${q.x.a}. `, h('span.obs', `Faz ${conta(hoje.getFullYear() - q.x.a, 'ano', 'anos')}.`)));
  const no = datas.filter(q => q.x.m === m).sort((a, b) => a.x.d - b.x.d || a.x.a - b.x.a), prox = datas.map(q => ({ ...q, em: (q.x.m - m + 12) % 12 })).sort((a, b) => a.em - b.em || a.x.d - b.x.d)[0];
  return bloco(no.length ? `${maiuscula(MESES[m - 1])} na família` : 'A próxima data da família', null, h('ul.datas', (no.length ? no.slice(0, 6) : [prox]).map(item)));
}

/* ---------- Você sabia? Só o que os dados dizem ---------- */
function curiosidades() {
  const r = [], certos = GENTE.filter(p => p.nivel !== 'pista' && !p.vivo), conto = (n, u, ...t) => r.push(h('li', h('b', n), h('span', u), h('p', t)));
  const v = certos.map(p => ({ p, i: idade(p) })).filter(q => q.i && q.i.n < 116).sort((a, b) => b.i.n - a.i.n)[0];
  if (v) conto(v.i.n, 'anos', 'Quem viveu mais foi ', linkP(v.p, null, '.nome'), `, ${vida(v.p)}.`);
  const via = VIAGENS.map(q => ({ ...q, km: km(q.de, q.para) })).sort((a, b) => b.km - a.km)[0], redondo = x => { const d = x > 1000 ? 100 : 10; return Math.round(x / d) * d; };
  if (via?.km > 100) conto(redondo(via.km).toLocaleString('pt-BR'), 'km em linha reta', 'A maior mudança: ', linkP(via.p, null, '.nome'), ` saiu de ${via.de.nome} e em ${via.ano} já estava em ${via.para.nome}.`);
  const velho = D.papeis.filter(d => d.ano).sort((a, b) => a.ano - b.ano)[0]; if (velho) conto(velho.ano, 'papel mais antigo', linkPapel(velho), LUG.has(velho.lugar) ? `, em ${LUG.get(velho.lugar).nome}.` : '.');
  const mae = certos.map(p => ({ p, n: filhosDe(p).length })).sort((a, b) => b.n - a.n || (a.p.sexo === 'F' ? -1 : 1))[0]; if (mae?.n > 2) conto(mae.n, 'filhos', 'É o maior número de filhos conhecidos: ', linkP(mae.p, null, '.nome'), '.');
  const nomes = new Map(); for (const p of certos) { const k = som(primeiro(p)); nomes.set(k, [...(nomes.get(k) || []), p]); }
  const rep = [...nomes.values()].sort((a, b) => b.length - a.length)[0]; if (rep?.length > 1) conto(primeiro(rep[0]), `${rep.length} vezes`, 'O nome que mais se repete: ', rep.slice(0, 3).flatMap((p, i) => [i ? ', ' : '', linkP(p, null, '.nome')]), rep.length > 3 ? ' e outros.' : '.');
  return r.length ? bloco('Você sabia?', null, h('ul.curio', r.slice(0, 4))) : null;
}

/* Os sobrenomes, do mais comum para o menos. Grafias que soam igual contam juntas */
function sobrenomes() {
  const m = new Map(); for (const p of GENTE) { if (p.vivo && FAM.sem_vivos) continue; const l = p.nome.split(' ').filter(x => !/^(filho|j[uú]nior|neto|sobrinho|de|da|do|das|dos|e)$/i.test(x)), u = l.length > 1 && l[l.length - 1]; if (u) m.set(som(u), [...(m.get(som(u)) || []), u]); }
  const comum = l => [...l].sort((a, b) => l.filter(x => x === b).length - l.filter(x => x === a).length)[0], l = [...m.values()].sort((a, b) => b.length - a.length || a[0].localeCompare(b[0], 'pt-BR')); if (l.length < 3) return null;
  return bloco('Sobrenomes', null, h('p.sobrenomes', l.slice(0, 14).map(x => h('a', { href: '#pessoas/' + encodeURIComponent(comum(x)) }, comum(x), h('small', String(x.length))))));
}

const rodape = () => h('footer.pe', h('div.centro', h('p', `Feito em ${dataBonita(FAM.feita.split('-').reverse().join('/'))}, com o que está na pasta da família. ${FAM.sem_vivos ? 'Esta versão não traz o nome de quem está vivo.' : 'Esta página é só para este computador: pode ter nome de gente viva.'}`),
  pedir('Monte a versão do site sem o nome de quem está vivo, para eu mandar aos parentes.', 'Copiar pedido da versão para os parentes')));

PAGINAS.inicio = () => ({ classe: 'com-capa', nos: [capa(), h('div.centro.painel', geracoes(), h('div.dupla', h('div', agora()), h('div', nesteMes(), curiosidades())), chegou(), sobrenomes())] });
