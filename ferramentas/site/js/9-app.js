/* Navegação, busca em tudo e escolha do visual. O endereço da página é o pedaço depois do #. */
const ABAS = [['inicio', 'Início'], ['arvore', 'Árvore'], ['pessoas', 'Pessoas'], ['mapa', 'Mapa'], ['tempo', 'Tempo'], ['papeis', 'Papéis'], ['pesquisa', 'Pesquisa'], ['historias', 'Histórias']].filter(([k]) => (k !== 'historias' || D.historias.length || paraContar().length) && (k !== 'arvore' || raiz));
const principal = $('#conteudo'), alturas = new Map(); let atual = null, clicou = false, papelVeio = false;
const lerEndereco = () => { const [rota, ...resto] = decodeURIComponent(location.hash.slice(1) || 'inicio').split('/'); return { rota, arg: resto.join('/') }; };

function mostra() {
  const { rota, arg } = lerEndereco(), dlg = $('#papel');
  if (rota === 'papel') {
    const d = PAPEL.get(arg); if (!atual) pinta('papeis', ''); if (d) { papelVeio ||= clicou; abrePapel(d); } clicou = false; return;
  }
  papelVeio = false; if (dlg.open) dlg.close(); $('#mais').close(); $('#busca').close();
  const chave = location.hash || '#inicio'; if (atual?.chave === chave) { clicou = false; return; } // fechou um papel: a página de baixo já está pronta
  if (atual) alturas.set(atual.chave, scrollY);
  if (atual?.rota === rota && atual.atualiza) { atual.atualiza(arg); atual.chave = chave; clicou = false; return; }
  const mesma = atual?.rota === rota && rota === 'pessoa' && atual.arg.split('/')[0] === arg.split('/')[0], y = scrollY, foco = !!atual;
  pinta(rota, arg); scrollTo(0, mesma ? Math.min(y, $('.pcapa')?.offsetHeight || 0) : clicou || !foco ? 0 : alturas.get(chave) || 0);
  if (foco && !mesma) $('h1', principal)?.focus({ preventScroll: true }); else if (mesma) $('.guias [aria-current]')?.focus({ preventScroll: true }); clicou = false;
}
function pinta(rota, arg) {
  const p = PAGINAS[rota]?.(arg) || naoAchei('Esta página não existe', '#inicio', 'Ir para o início'), aba = p.aba || rota; dica.hidden = true;
  atual = { rota, arg, chave: rota === 'papeis' && lerEndereco().rota === 'papel' ? '#papeis' : location.hash || '#inicio', atualiza: p.atualiza };
  document.body.className = p.classe || ''; document.title = p.titulo ? `${p.titulo} · ${FAM.titulo}` : FAM.titulo;
  const cheia = /com-(mapa|arvore)/.test(p.classe || ''); principal.replaceChildren(...[p.nos, cheia ? null : rodape()].flat(9).filter(Boolean));
  $$('.abas a').forEach(a => { if (a.hash === '#' + aba) { a.setAttribute('aria-current', 'page'); a.scrollIntoView?.({ block: 'nearest', inline: 'nearest' }); } else a.removeAttribute('aria-current'); });
}
document.addEventListener('click', e => { const a = e.target.closest('a[href^="#"]'); if (!a) return; if (a.classList.contains('pula')) { e.preventDefault(); principal.focus(); return; } clicou = true; }, true);
addEventListener('hashchange', mostra); history.scrollRestoration = 'manual';
$('#papel').addEventListener('close', () => { if (lerEndereco().rota !== 'papel') return; if (papelVeio && history.length > 1) history.back(); else location.replace(atual?.chave || '#papeis'); });
for (const d of $$('dialog')) d.addEventListener('click', e => { if (e.target === d) d.close(); });

/* ---------- Cabeçalho ---------- */
const celular = 4; // no celular cabem quatro abas e o botão Mais
$('.abas').append(...ABAS.map(([k, t], i) => h('a' + (i >= celular ? '.resto' : ''), { href: '#' + k }, icone(k), h('span', t))), h('button.so-celular', { type: 'button', 'aria-haspopup': 'dialog', onclick: () => $('#mais').showModal() }, icone('pontos'), h('span', 'Mais')));
const VISUAL = [['claro', 'Claro', 'Cartões e árvore de casais, no estilo do FamilySearch'], ['caderno', 'Caderno', 'Tinta azul e papel pautado, como a página da árvore']];
function trocaVisual(v) { document.documentElement.dataset.visual = v; try { localStorage.setItem('visual', v); } catch { /* sem memória, vale só agora */ } $$('[data-v]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === v))); for (const m of Mapa.todos) m.pinta(); }
const escolhas = () => h('div.visuais', { role: 'group', 'aria-label': 'Visual do site' }, VISUAL.map(([v, t, x]) => h('button', { type: 'button', 'data-v': v, onclick: () => trocaVisual(v) }, h(`i.amostra.v-${v}`, { 'aria-hidden': 'true' }), h('b', t), h('small', x))));
const menuVisual = h('div.menu', { hidden: true }, h('h2', 'Visual do site'), escolhas()), bVisual = h('button.bt.so-icone', { type: 'button', 'aria-expanded': 'false', 'aria-label': 'Mudar o visual', title: 'Mudar o visual', onclick: () => { menuVisual.hidden = !menuVisual.hidden; bVisual.setAttribute('aria-expanded', String(!menuVisual.hidden)); } }, icone('visual'));
$('.acoes').append(h('button.buscador', { type: 'button', id: 'bBuscar', onclick: () => abreBusca() }, icone('buscar'), h('span', 'Buscar'), h('kbd', 'Ctrl K')), bVisual, menuVisual);
$('#mais').append(h('h2', 'Mais'), h('ul', ABAS.slice(celular).map(([k, t]) => h('li', h('a', { href: '#' + k }, icone(k), h('span', t))))), h('h2', 'Visual do site'), escolhas(), h('p.botoes', h('button.bt', { type: 'button', onclick: () => $('#mais').close() }, h('span', 'Fechar'))));
document.addEventListener('pointerdown', e => { if (!menuVisual.hidden && !e.target.closest('.acoes')) { menuVisual.hidden = true; bVisual.setAttribute('aria-expanded', 'false'); } });
let visual = 'claro'; try { visual = localStorage.getItem('visual') || visual; } catch { /* idem */ } trocaVisual(VISUAL.some(v => v[0] === visual) ? visual : 'claro');

/* ---------- Busca em tudo ---------- */
const caixaBusca = $('#busca'), entrada = h('input', { type: 'search', placeholder: 'Pessoa, lugar, papel ou palavra', 'aria-label': 'Buscar', autocomplete: 'off', spellcheck: 'false', role: 'combobox', 'aria-expanded': 'true', 'aria-controls': 'achados' }), achados = h('div', { id: 'achados', role: 'listbox' }); let escolhido = 0;
caixaBusca.append(h('label.procura', icone('buscar'), entrada, h('button.redondo', { type: 'button', 'aria-label': 'Fechar', onclick: () => caixaBusca.close() }, icone('fechar'))), achados);
const INDICE = () => [['Pessoas', GENTE.filter(p => !p.vivo).map(p => ({ t: nomeDe(p), s: [vida(p), parentesco(p)].filter(Boolean).join(' • '), q: textoDe(p), href: '#pessoa/' + p.id, i: rosto(p), nome: nomeDe(p) }))], ['Lugares', [...ONDE.values()].map(o => ({ t: o.nome, s: [o.l.regiao, o.pes.size ? conta(o.pes.size, 'pessoa', 'pessoas') : ''].filter(Boolean).join(' • '), q: `${o.nome} ${o.l.regiao || ''}`, href: '#mapa/' + o.slug, i: icone('mapa'), nome: o.nome }))], ['Papéis', D.papeis.map(d => ({ t: d.titulo, s: [quandoPapel(d), LUG.get(d.lugar)?.nome].filter(Boolean).join(' • '), q: textoDoPapel(d), href: '#papel/' + d.slug, i: icone('papel'), nome: d.titulo, d }))], ['Histórias', D.historias.map(x => ({ t: x.titulo, s: x.resumo, q: `${x.titulo} ${x.resumo} ${JSON.stringify(x.blocos)}`, href: '#historia/' + x.slug, i: icone('historias'), nome: x.titulo }))]];
let indice = null;
function busca() {
  const q = entrada.value.trim(); indice ||= INDICE(); let n = 0; escolhido = 0;
  const grupos = indice.map(([g, l]) => [g, q ? l.filter(x => casa(q, x.q)).sort((a, b) => casa(q, b.nome) - casa(q, a.nome)).slice(0, g === 'Pessoas' ? 8 : 5) : g === 'Pessoas' ? l.slice(0, 6) : []]).filter(x => x[1].length);
  achados.replaceChildren(...(grupos.length ? grupos.flatMap(([g, l]) => [h('h3', g), ...l.map(x => { const k = n++; return h('a.achado', { href: x.href, role: 'option', id: 'op' + k, 'aria-selected': String(!k), onclick: () => caixaBusca.close() }, x.i.cloneNode(true), h('span', h('b', x.t), h('small', x.s), q && x.d && !casa(q, x.nome) ? h('small.trecho', trecho(x.d, q)) : null)); })]) : [h('p.vazio', `Nada com “${q}”. Tente só um pedaço do nome.`)]));
  entrada.setAttribute('aria-activedescendant', n ? 'op0' : '');
}
function abreBusca() { if ($('#papel').open) $('#papel').close(); entrada.value = ''; busca(); caixaBusca.showModal(); entrada.focus(); }
entrada.addEventListener('input', busca);
entrada.addEventListener('keydown', e => {
  if (e.key === 'Escape') { e.preventDefault(); caixaBusca.close(); return; } // sem isto, o primeiro Esc só limpa o campo
  const l = $$('.achado', achados); if (!l.length) return;
  if (e.key === 'Enter') { e.preventDefault(); l[escolhido].click(); return; } const v = { ArrowDown: 1, ArrowUp: -1 }[e.key]; if (!v) return; e.preventDefault();
  l[escolhido].setAttribute('aria-selected', 'false'); escolhido = (escolhido + v + l.length) % l.length; l[escolhido].setAttribute('aria-selected', 'true'); l[escolhido].scrollIntoView({ block: 'nearest' }); entrada.setAttribute('aria-activedescendant', 'op' + escolhido);
});
addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' || e.key === '/' && !e.target.closest('input,select,textarea')) { e.preventDefault(); if (!caixaBusca.open) abreBusca(); } else if (e.key === 'Escape' && !menuVisual.hidden) { menuVisual.hidden = true; bVisual.focus(); } });

mostra();
