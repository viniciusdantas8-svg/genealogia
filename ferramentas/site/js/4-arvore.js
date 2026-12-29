/* Árvore: um cartão para cada casal, ligado ao cartão dos pais de cada um. Dá para arrastar, aproximar, abrir gerações e começar de outra pessoa.
   Paisagem: os mais antigos ficam à direita. Retrato: ficam em cima. */
const estA = { raiz: 1, modo: innerWidth < 900 ? 'retrato' : 'paisagem', abertos: new Set(), filhos: new Set(), sel: 0 };
const temPais = n => { const p = PES.get(String(n)); return !!p && !p.mesmo_que && (PES.has(String(2 * n)) || PES.has(String(2 * n + 1))); };
const quantosAcima = n => { let q = 0, a = 2 * n, b = 2 * n + 1; while (a <= maiorPos) { for (const p of D.pessoas) if (p.pos >= a && p.pos <= b) q++; a *= 2; b = 2 * b + 1; } return q; }, maiorPos = Math.max(1, ...D.pessoas.map(p => p.pos || 0));
const MED = { paisagem: { larg: 240, fila: 58, vaoP: 54, vaoC: 18 }, retrato: { larg: 272, fila: 126, vaoP: 44, vaoC: 24 } };
let telaArvore = null; addEventListener('beforeprint', () => telaArvore?.imprime());

/* Os nós: { n: filho deste casal, d: quantas gerações acima da raiz, l: as posições do cartão, pais: [nó do 1º, nó do 2º] } */
function nosDaArvore() {
  const todos = [], cria = (n, d, l) => { const no = { n, d, l, id: l[0], pais: [] }; todos.push(no); no.pais = l.map(x => estA.abertos.has(x) && temPais(x) ? cria(x, d + 1, [2 * x, 2 * x + 1]) : null); return no; };
  const r = estA.raiz; cria(r > 1 ? r >> 1 : 0, 0, r > 1 ? [r & ~1, r | 1] : [1]); return todos;
}
/* Onde fica cada cartão. Cada geração é uma coluna; nenhum cartão encosta no outro, e o casal fica na altura do meio dos pais dele */
function arruma(nos) {
  const M = MED[estA.modo], pe = estA.modo === 'retrato', alto = no => (pe ? M.fila : M.fila * no.l.length) + 32 + (estA.filhos.has(no.id) ? Math.min(6, irmandade(no.n).length) * 38 + 8 : 0), fundo = [], tam = [];
  for (const no of nos) { no.w = pe && no.l.length < 2 ? M.larg / 2 : M.larg; no.h = alto(no); no.c = pe ? no.w : no.h; tam[no.d] = Math.max(tam[no.d] || 0, pe ? no.h : no.w); }
  const alvo = no => no.a + (pe ? no.w / 2 : M.fila * no.l.length / 2), fonte = (no, i) => pe ? M.larg / 2 * (i + .5) : M.fila * (i + .5);
  const desce = (no, v) => { no.a += v; fundo[no.d] = Math.max(fundo[no.d] || 0, no.a + no.c); no.pais.forEach(p => p && desce(p, v)); };
  const poe = no => {
    const piso = fundo[no.d] == null ? 0 : fundo[no.d] + M.vaoC, p = no.pais.map((x, i) => x && (poe(x), { x, i })).filter(Boolean);
    no.a = !p.length ? piso : p.length > 1 ? (alvo(p[0].x) + alvo(p[1].x)) / 2 - (fonte(no, 0) + fonte(no, 1)) / 2 : alvo(p[0].x) - fonte(no, p[0].i);
    if (no.a < piso) desce(no, piso - no.a); else fundo[no.d] = no.a + no.c;
  };
  poe(nos[0]); let soma = 0; const ini = tam.map(t => { const v = soma; soma += t + M.vaoP; return v; });
  for (const no of nos) { if (pe) { no.x = no.a; no.y = -(ini[no.d] + tam[no.d]); } else { no.x = ini[no.d]; no.y = no.a; } }
  nos.ini = ini; nos.tam = tam;
  const fios = []; for (const no of nos) no.pais.forEach((p, i) => { if (p) fios.push({ para: p.n, de: pe ? [no.x + fonte(no, i), no.y] : [no.x + no.w, no.y + fonte(no, i)], ate: pe ? [p.x + p.w / 2, p.y + p.h] : [p.x, p.y + M.fila * p.l.length / 2] }); });
  return fios;
}
function fio({ de: [a, b], ate: [c, d] }) { // cotovelo com o canto redondo
  const pe = estA.modo === 'retrato', [m0, m1] = pe ? [b, d] : [a, c], [t0, t1] = pe ? [a, c] : [b, d], meio = (m0 + m1) / 2, r = Math.min(10, Math.abs(t1 - t0) / 2), v = Math.sign(t1 - t0), s = Math.sign(m1 - m0), p = (m, t) => pe ? `${t} ${m}` : `${m} ${t}`;
  return `M${p(m0, t0)}L${p(meio - r * s, t0)}Q${p(meio, t0)} ${p(meio, t0 + r * v)}L${p(meio, t1 - r * v)}Q${p(meio, t1)} ${p(meio + r * s, t1)}L${p(m1, t1)}`;
}
/* Os filhos do casal: quem está na linha direta e os irmãos dele */
function irmandade(n) {
  const p = em(n); if (!n) return (raiz?.filhos || []).map(x => ({ ...x, anos: x.vivo ? '' : x.anos })); if (!p) return [];
  return [{ pos: n, p, nome: nomeDe(p), sexo: p.sexo, vivo: p.vivo, direto: true }, ...(p.irmaos || []).map(x => ({ ...x, p: x.vivo ? null : achaNome(x.nome, p) }))].sort((a, b) => ((a.p?.nasc?.ano || parseInt(a.anos, 10)) || 9999) - ((b.p?.nasc?.ano || parseInt(b.anos, 10)) || 9999));
}

const etiqueta = p => ({ provavel: 'provável', familia: 'memória', pista: 'pista' })[p.nivel];
function filaA(n) {
  const cru = PES.get(String(n)), p = em(n), filho = em(n >> 1), quem = n % 2 ? 'a mãe' : 'o pai', acima = temPais(n), aberto = estA.abertos.has(n);
  if (!p) return h('div.pa.s-' + (n % 2 ? 'F' : 'M'), foraDaPesquisa(n) ? h('span.pa-b.fora', { title: 'A família preferiu não procurar este lado.' }, h('span', h('b', 'Fora da pesquisa'))) : h('button.pa-b.vazia', { type: 'button', 'data-n': n, onclick: () => telaArvore.abre(n) }, h('span.rosto.mais', icone('mais')), h('span', h('b', `Descobrir ${quem}`), h('small', filho && !filho.vivo ? `de ${nomeDe(filho)}` : ''))));
  const tag = etiqueta(cru), a = p.anos || vida(p);
  return h(`div.pa.s-${p.sexo || (n > 1 ? n % 2 ? 'F' : 'M' : 'N')}.n-${cru.nivel}`,
    h('button.pa-b', { type: 'button', 'data-n': n, 'aria-pressed': String(estA.sel === n), onclick: () => telaArvore.abre(n) }, rosto(p), h('span', h('b', nomeDe(p)), h('small', [a.replace(' a ', '–').replace(/cerca de /g, 'c. '), tag].filter(Boolean).join(' • ')))),
    acima ? h('button.vira' + (aberto ? '.aberto' : ''), { type: 'button', 'aria-expanded': String(aberto), 'aria-label': aberto ? `Fechar os pais de ${nomeDe(p)}` : `Abrir os pais de ${nomeDe(p)}`, title: aberto ? 'Fechar' : `Abrir: ${conta(quantosAcima(n), 'pessoa', 'pessoas')} acima`, onclick: () => telaArvore.vira(n) }, icone('seta'))
      : cru.mesmo_que ? h('button.vira.outra', { type: 'button', title: 'Primos que casaram: a linha desta pessoa continua em outro lugar da árvore', 'aria-label': 'Ir para o outro lugar desta pessoa na árvore', onclick: () => telaArvore.abre(+cru.mesmo_que, true) }, icone('volta')) : null);
}
function cartaoCasal(no) {
  const l = irmandade(no.n), aberto = estA.filhos.has(no.id), sel = estA.sel;
  return [h('div.par', no.l.map(filaA)),
    l.length ? h('button.filhos', { type: 'button', 'aria-expanded': String(aberto), onclick: () => { aberto ? estA.filhos.delete(no.id) : estA.filhos.add(no.id); telaArvore.refaz(no.id); } }, icone('seta'), h('span', conta(l.length, 'filho', 'filhos'))) : null,
    aberto ? h('ul.irmaos.rola-sozinho', l.map(x => { const dentro = [rosto({ ...x, id: x.p?.id }), h('span', h('b', x.nome), h('small', x.vivo ? 'viva ou vivo'.split(' ou ')[x.sexo === 'F' ? 0 : 1] : x.anos || (x.p && vida(x.p)) || ''))]; return h('li' + (x.direto ? '.direto' : ''), x.direto || x.p ? h('button', { type: 'button', 'aria-pressed': String(!!x.direto && sel === x.pos), onclick: () => x.direto ? telaArvore.abre(x.pos) : telaArvore.ficha(x.p) }, dentro) : h('span', dentro)); })) : null];
}

PAGINAS.arvore = arg => {
  if (!raiz) return { titulo: 'Árvore', nos: [h('div.centro', cap('Árvore', 'A árvore aparece quando já se sabe quem é filho de quem.'), pedir('Monte a árvore da família com os nomes que já temos na lista e me diga o que falta para ligar cada um.'))] };
  const fios = s('g'), svg = s('svg', { class: 'fios', 'aria-hidden': 'true' }, fios), mundo = h('div.mundo', svg), geracoes = h('div', { 'aria-hidden': 'true' }), caixa = h('div.arv', { role: 'group', 'aria-label': 'Árvore. Setas para andar, mais e menos para aproximar.' }, mundo), gaveta = h('aside.gaveta', { hidden: true, 'aria-label': 'Resumo da pessoa' }), marca = h('div.raiz-de'), V = { x: 0, y: 0, k: 1 }, cartoes = new Map();
  mundo.append(geracoes); let nos = [], linhas = [];
  const poe = (x, y, k, suave) => { Object.assign(V, { x, y, k }); mundo.classList.toggle('suave', !!suave && !calmo()); mundo.style.transform = `translate(${x}px,${y}px) scale(${k})`; };
  const vai = (x, y, k) => poe(x, y, k, true), zoom = arrastavel(caixa, { le: () => V, poe, vai, lim: () => [.22, 1.7] });
  const noDe = n => nos.find(q => q.l.includes(n));
  const acende = () => { const rota = new Set(); for (let n = estA.sel; n >= 1; n >>= 1) rota.add(n); fios.replaceChildren(...linhas.map(f => [rota.has(f.para) && [...rota].some(n => n >> 1 === f.para), f]).sort((a, b) => a[0] - b[0]).map(([aceso, f]) => s('path', { d: fio(f), class: aceso ? 'aceso' : null }))); $$('[data-n]', mundo).forEach(b => b.hasAttribute('aria-pressed') && b.setAttribute('aria-pressed', String(+b.dataset.n === estA.sel))); };
  /* fica(id): o cartão que não pode sair do lugar na tela quando a árvore se rearruma */
  const refaz = fica => {
    const antes = fica && nos.find(q => q.id === fica), ax = antes?.x, ay = antes?.y; nos = nosDaArvore(); linhas = arruma(nos); const vivos = new Set(nos.map(q => q.id));
    for (const [id, e] of cartoes) if (!vivos.has(id)) { e.remove(); cartoes.delete(id); }
    for (const no of nos) { let e = cartoes.get(no.id); if (!e) { e = h('div.cc.novo'); cartoes.set(no.id, e); mundo.append(e); } e.replaceChildren(...cartaoCasal(no).filter(Boolean)); e.style.cssText = `width:${no.w}px;transform:translate(${no.x}px,${no.y}px)`; }
    if (antes) { const agora = nos.find(q => q.id === fica); if (agora) poe(V.x + (ax - agora.x) * V.k, V.y + (ay - agora.y) * V.k, V.k); }
    geracoes.replaceChildren(...nos.tam.map((t, d) => { // o nome de cada geração, em cima da coluna ou do lado da fila
      const l = nos.filter(q => q.d === d), x = Math.min(...l.map(q => q.x)), pe = estA.modo === 'retrato', y = pe ? l[0].y + l[0].h / 2 : Math.min(...l.map(q => q.y)); return d ? h('span.geracao' + (pe ? '.lado' : ''), { style: `translate:${x}px ${y}px` }, h('span', maiuscula(GRUPO[d] || `${d} gerações acima`))) : '';
    })); caixa.classList.toggle('retrato', estA.modo === 'retrato'); acende(); marca.replaceChildren(...(estA.raiz > 1 ? [h('span', `Começa em ${nomeDe(em(estA.raiz))}`), botao('Voltar ao começo', () => { estA.raiz = 1; abreGeracoes(); refaz(); cabe(true); }, '.lk')] : []));
  };
  const livre = () => ({ w: caixa.clientWidth - (gaveta.hidden || innerWidth < 900 ? 0 : gaveta.offsetWidth), h: caixa.clientHeight - (gaveta.hidden || innerWidth >= 900 ? 0 : gaveta.offsetHeight) });
  const limites = () => [Math.min(...nos.map(q => q.x)), Math.max(...nos.map(q => q.x + q.w)) + 14, Math.min(...nos.map(q => q.y)) - (estA.modo === 'retrato' ? 0 : 26), Math.max(...nos.map(q => q.y + q.h))];
  const cabe = suave => {
    const { w, h: a } = livre(); if (!w) return; const [x0, x1, y0, y1] = limites(), topo = innerWidth < 900 ? 62 : 70;
    const inteira = Math.min((w - 56) / (x1 - x0), (a - topo - 30) / (y1 - y0)), k = entre(innerWidth < 900 ? .7 : .66, 1, inteira), r = nos[0], cabeX = (x1 - x0) * k < w - 50, cabeY = (y1 - y0) * k < a - topo - 20;
    const x = cabeX ? (w - (x1 - x0) * k) / 2 - x0 * k : estA.modo === 'retrato' ? w / 2 - (r.x + r.w / 2) * k : 26 - x0 * k, y = cabeY ? topo + (a - topo - (y1 - y0) * k) / 2 - y0 * k : estA.modo === 'retrato' ? a - (innerWidth < 900 ? 72 : 34) - y1 * k : topo / 2 + a / 2 - (r.y + r.h / 2) * k;
    poe(x, y, k, suave);
  };
  /* No papel, o que está aberto cabe inteiro em uma folha A4, deitada ou em pé conforme o desenho. Depois tudo volta ao lugar */
  const imprime = () => {
    if (!caixa.isConnected) return; const [x0, x1, y0, y1] = limites(), lado = estA.modo === 'retrato' ? 130 : 0, w = x1 - x0 + lado, a = y1 - y0, [fw, fa] = w > a ? [1020, 690] : [690, 1020], k = Math.min(1, fw / w, fa / a), { x, y, k: z } = V, folha = h('style', `@page{size:A4 ${w > a ? 'landscape' : 'portrait'}}`);
    document.head.append(folha); caixa.style.cssText = `width:${fw}px;height:${fa}px`; poe((fw - w * k) / 2 + (lado - x0) * k, (fa - a * k) / 2 - y0 * k, k);
    addEventListener('afterprint', () => { folha.remove(); caixa.style.cssText = ''; poe(x, y, z); }, { once: true });
  };
  const foca = (n, k = Math.max(V.k, .8)) => { const no = noDe(n); if (!no) return; const { w, h: a } = livre(); poe(w / 2 - (no.x + no.w / 2) * k, a / 2 - (no.y + no.h / 2) * k + 20, k, true); };
  const aVista = n => { const no = noDe(n), { w, h: a } = livre(), x = V.x + no.x * V.k, y = V.y + no.y * V.k; return x > 0 && x + no.w * V.k < w && y > 56 && y + no.h * V.k < a; };
  const mostra = n => { for (let a = n >> 1; a >= estA.raiz && a >= 1; a >>= 1) estA.abertos.add(a); };
  const abreGeracoes = (tudo = false) => { estA.abertos.clear(); const pos = D.pessoas.filter(p => p.pos).map(p => p.pos), total = pos.filter(temPais).length; pos.filter(n => tudo || total < 26 || ger(n) - ger(estA.raiz) < 4).forEach(n => estA.abertos.add(n)); };
  const abreGaveta = (...dentro) => { gaveta.replaceChildren(h('button.fecha', { type: 'button', 'aria-label': 'Fechar', onclick: fecha }, icone('fechar')), ...dentro.flat(9).filter(Boolean)); gaveta.hidden = false; gaveta.scrollTop = 0; };
  const fecha = () => { gaveta.hidden = true; estA.sel = 0; acende(); };
  const comeca = n => { estA.raiz = n; abreGeracoes(); mostra(n); refaz(); estA.sel = 0; fecha(); cabe(true); };
  telaArvore = {
    refaz, imprime, ficha: p => abreGaveta(resumo(p, 0, comeca)),
    vira: n => { const id = noDe(n)?.id; estA.abertos.has(n) ? estA.abertos.delete(n) : estA.abertos.add(n); refaz(id); },
    abre: (n, centro) => { const veio = !noDe(n); if (ger(n) < ger(estA.raiz) || n >> (ger(n) - ger(estA.raiz)) >> 1 !== estA.raiz >> 1) { estA.raiz = 1; abreGeracoes(); } mostra(n); if (veio) refaz(); estA.sel = n; acende(); abreGaveta(resumo(em(n), n, comeca)); if (centro || veio) foca(n); else if (!aVista(n)) foca(n, V.k); }
  };
  const modos = h('div.seg', { role: 'group', 'aria-label': 'Jeito de ver a árvore' }, [['paisagem', 'Paisagem'], ['retrato', 'Retrato']].map(([m, t]) => h('button', { type: 'button', 'aria-pressed': String(estA.modo === m), onclick: e => { estA.modo = m; $$('button', modos).forEach(b => b.setAttribute('aria-pressed', String(b === e.currentTarget))); refaz(); cabe(); } }, t)), FAM.arvore ? h('a', { href: FAM.arvore, title: 'A outra página da árvore, com leque, datas e imagem para imprimir' }, 'Leque') : null);
  if (!estA.abertos.size) abreGeracoes(); if (arg && PES.has(arg)) { mostra(+arg); estA.sel = +arg; } refaz();
  let visto = false; const olho = new ResizeObserver(() => { if (!caixa.isConnected) { olho.disconnect(); return; } if (visto || !caixa.clientWidth) return; visto = true; if (arg && PES.has(arg)) { telaArvore.abre(+arg); cabe(); foca(+arg, .9); } else cabe(); }); olho.observe(caixa);
  return { titulo: 'Árvore', classe: 'com-arvore', nos: [h('h1.so-fala', { tabindex: -1 }, 'Árvore'), caixa, h('div.arv-topo', modos, h('button.bt.pq', { type: 'button', onclick: e => { const tudo = e.currentTarget.dataset.tudo !== '1'; e.currentTarget.dataset.tudo = tudo ? '1' : ''; e.currentTarget.textContent = tudo ? 'Fechar gerações' : 'Abrir tudo'; abreGeracoes(tudo); if (!tudo) estA.abertos = new Set([...estA.abertos].filter(n => ger(n) - ger(estA.raiz) < 2)); refaz(); cabe(true); } }, 'Abrir tudo'), marca),
    h('div.zoom', h('button', { type: 'button', 'aria-label': 'Aproximar', onclick: () => zoom(1.35) }, icone('mais')), h('button', { type: 'button', 'aria-label': 'Afastar', onclick: () => zoom(1 / 1.35) }, s('svg', { viewBox: '0 0 20 20', class: 'ico' }, s('path', { d: 'M4 10h12' }))), h('button', { type: 'button', onclick: () => cabe(true) }, 'Centralizar'), h('button.so-icone', { type: 'button', 'aria-label': 'Imprimir', title: 'Imprimir em uma folha', onclick: () => print() }, icone('imprimir'))), gaveta], atualiza: n => n && PES.has(n) ? telaArvore.abre(+n, true) : cabe(true) };
};

/* O resumo que abre do lado. n: a posição na árvore, ou 0 para quem está só na lista */
function resumo(p, n, comeca) {
  if (!p) { // ninguém nesta casa ainda
    const filho = em(n >> 1), quem = n % 2 ? 'a mãe' : 'o pai', itens = filho ? D.falta.itens.filter(i => i.id === filho.id && (i.quando || i.onde)) : []; if (!filho || filho.vivo) return [h('h2', `Descobrir ${quem}`), h('p', 'Pergunte à família: este nome costuma estar na memória de alguém.')];
    return [h('p.antetitulo', 'Falta descobrir'), h('h2', `${maiuscula(quem)} de ${nomeDe(filho)}`), itens.length ? [h('p', 'Estes papéis podem dizer o nome:'), h('ol.tarefas', itens.slice(0, 3).map((i, k) => tarefa(i, k + 1, false)))] : [h('p', filho.passo?.falta || `Um papel de ${primeiro(filho)} pode dizer o nome: batismo, casamento ou óbito.`), pedir(`Vamos descobrir quem foi ${quem} de ${nomeDe(filho)}. Veja o que já temos e procure o papel que pode dizer o nome.`)], h('p.botoes', h('a.bt', { href: '#pessoa/' + filho.id }, h('span', `Ver ${primeiro(filho)}`)))];
  }
  if (p.vivo) return [h('div.rcab', rosto(p, '.g'), h('div', h('h2', nomeDe(p)), h('p.sub', n > 1 ? maiuscula(grau(PES.get(String(n)))) : 'É daqui que a árvore sobe'))), h('p.obs', 'Quem está vivo aparece só com o nome.')];
  const linhaV = (rot, b) => { const f = fato(b); return f ? h('div', h('dt', rot), h('dd', f.data || 'sem data', f.lugar ? h('small', f.lugar) : null)) : null; }, i = idade(p), docs = papeisDe(p), falta = D.falta.itens.filter(x => x.id === p.id);
  const ir = x => x.pos && !x.vivo ? h('button.lk', { type: 'button', onclick: () => telaArvore.abre(x.pos, true) }, nomeDe(x)) : linkP(x), casou = n > 1 ? em(n ^ 1) : null, filhos = filhosDe(p);
  return [h('div.rcab', rosto(p, '.g'), h('div', h('h2', nomeDe(p)), h('p.sub', parentesco(n > 1 ? { ...p, pos: n } : p)), p.nivel ? selo(p.nivel) : null)),
    h('dl.vitais', linhaV('Nasceu', p.nasc), linhaV('Morreu', p.morte), i ? h('div', h('dt', 'Viveu'), h('dd', anosDe(i))) : null, casou ? h('div', h('dt', 'Com'), h('dd', ir(casou))) : null, filhos.length ? h('div', h('dt', filhos.length > 1 ? 'Filhos' : filhos[0].sexo === 'F' ? 'Filha' : 'Filho'), h('dd', filhos.slice(0, 6).flatMap((x, k) => [k ? ', ' : '', ir(x)]), filhos.length > 6 ? ` e mais ${filhos.length - 6}` : '')) : null),
    p.historia?.length ? h('p', rico(p.historia[0])) : null,
    h('p.obs', lista([docs.length ? conta(docs.length, 'papel', 'papéis') : 'Nenhum papel ainda', falta.length ? `${conta(falta.length, 'coisa', 'coisas')} para procurar` : ''].filter(Boolean)) + '.'),
    h('p.botoes', h('a.bt.cheio', { href: '#pessoa/' + p.id }, h('span', 'Abrir a ficha')), n > 1 && temPais(n) && n !== estA.raiz ? botao('Começar daqui', () => comeca(n), '.bt', 'arvore') : null)];
}
