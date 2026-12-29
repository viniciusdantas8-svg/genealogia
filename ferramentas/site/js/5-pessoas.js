/* Pessoas: a lista de todo mundo e a ficha de cada um. */
const copias = porChave(D.pessoas.filter(x => x.mesmo_que), x => [String(x.mesmo_que)]), iguaisA = p => copias(p.id).map(x => x.pos); // primos que casaram: a mesma pessoa em mais de um lugar da árvore
const comPai = porChave(D.pessoas.filter(x => !x.mesmo_que), x => (x.pais || []).map(y => y.id));
const porAno = (a, b) => (a.nasc?.ano || 9999) - (b.nasc?.ano || 9999);
const filhosDe = p => [...comPai(p.id).filter(x => x !== p), ...[p.pos, ...iguaisA(p)].filter(n => n > 1).map(n => em(n >> 1))].filter((x, i, l) => x && l.indexOf(x) === i).sort(porAno);
const ANO0 = Math.floor((EVENTOS[0]?.ano || 1900) / 10) * 10, ANO1 = new Date().getFullYear(), noTempo = a => entre(0, 100, (a - ANO0) / (ANO1 - ANO0) * 100);

/* Listas compridas entram aos poucos, para a página abrir na hora. quantos(x): quantas linhas há em cada item, quando ele é um grupo */
function aosPoucos(l, faz, classe, n = 150, quantos = () => 1) {
  const caixa = h('div' + classe), mais = h('p.mais-lista'); let i = 0, resta = l.reduce((t, x) => t + quantos(x), 0);
  const entra = () => {
    const de = i; for (let veio = 0; i < l.length && veio < n; i++) { veio += quantos(l[i]); resta -= quantos(l[i]); }
    caixa.append(...l.slice(de, i).map(faz)); mais.replaceChildren(...(resta ? [botao(`Mostrar mais (faltam ${resta.toLocaleString('pt-BR')})`, entra)] : []));
  };
  entra(); return [caixa, mais];
}
/* Botões de filtro. est[campo] guarda a escolha: '' é tudo */
function chips(est, campo, opcoes, muda, rotulo) {
  return h('div.chips', { role: 'group', 'aria-label': rotulo }, opcoes.map(([v, texto, t]) => {
    const b = h('button', { type: 'button', 'aria-pressed': String(est[campo] === v), class: t ? 't' + t : null, onclick: () => { est[campo] = est[campo] === v ? '' : v; $$('button', b.parentNode).forEach((x, i) => x.setAttribute('aria-pressed', String(est[campo] === opcoes[i][0]))); muda(); } }, t ? h('i.cor', { 'aria-hidden': 'true' }) : null, texto); return b;
  }));
}
const campoBusca = (est, muda, dica) => { const i = h('input', { type: 'search', placeholder: dica, 'aria-label': dica, autocomplete: 'off', spellcheck: 'false', oninput: () => { est.q = i.value; clearTimeout(i.espera); i.espera = setTimeout(muda, 90); } }); i.value = est.q; return h('label.procura', icone('buscar'), i); };
const escolhe = (est, campo, rotulo, opcoes, muda) => { const e = h('select', { onchange: () => { est[campo] = e.value; muda(); } }, opcoes.map(([v, t]) => h('option', { value: v }, t))); e.value = est[campo]; return h('label.ordem', rotulo, e); };
const ramosChips = (est, muda) => RAMOS.length > 1 && RAMOS.some(r => r.nome) ? chips(est, 'ramo', RAMOS.map(r => [r.n, r.nome || 'Sem nome', r.n]), muda, 'Ramo da família') : null;

const estP = { q: '', tipo: '', ramo: '', ordem: 'nome' };
const textoDe = p => [p.nome, ...(p.outros_nomes || []), p.quem, p.nota, p.nasc?.texto, p.morte?.texto, ...[p.nasc?.lugar, p.morte?.lugar, ...(p.lugares || []), ...(p.fatos || []).map(f => f.lugar)].filter(Boolean).map(l => LUG.get(l)?.nome)].filter(Boolean).join(' ');
function barra(p) {
  const n = p.nasc?.ano, m = p.morte?.ano; if (p.vivo || (!n && !m)) return h('span.vida');
  const a = noTempo(n || m), b = noTempo(m || n);
  return h('span.vida', h(`i.t${ramo(p)}${n && m ? '' : '.so'}${eCerca(p.nasc) ? '.cerca' : ''}`, { style: `left:${a.toFixed(2)}%;width:${Math.max(0, b - a).toFixed(2)}%` }));
}
const quandoOnde = b => { const f = fato(b); return f && f.data ? [f.data.replace(/ de (\w{3})\w* de /, ' $1. '), f.lugar && h('small', f.lugar)] : ''; };
function filaPessoa(p) {
  const i = idade(p), dentro = [rosto(p), h('span.quem', h('b', nomeDe(p)), h('small', cor(ramo(p)), parentesco(p))), h('span.q', p.vivo ? '' : quandoOnde(p.nasc)), h('span.q', p.vivo ? vida(p) : quandoOnde(p.morte)), h('span.id', i ? (i.certa ? '' : '±') + i.n : ''), barra(p), h('span.anos', vida(p))];
  return p.vivo ? h('div.fp', dentro) : h('a.fp', { href: '#pessoa/' + encodeURIComponent(p.id) }, dentro);
}
PAGINAS.pessoas = pedido => {
  if (pedido) Object.assign(estP, { q: pedido, tipo: '', ramo: '' });
  const tabela = h('div.tabela', { 'aria-live': 'polite' }), n = f => GENTE.filter(f).length;
  const TIPO = { arvore: p => p.pos, parente: p => !p.pos && p.tipo === 'familia', citado: p => p.tipo === 'ligado' };
  const passos = []; for (let a = Math.ceil(ANO0 / 50) * 50; a < ANO1 - 8; a += 50) passos.push(a);
  const cabeca = () => h('div.fp.cabeca', { 'aria-hidden': 'true' }, h('span'), h('span', 'Nome'), h('span', 'Nasceu'), h('span', 'Morreu'), h('span', 'Idade'), h('span.vida', passos.map(a => h('em', { style: `left:${noTempo(a)}%` }, String(a)))));
  const muda = () => {
    const l = GENTE.filter(p => (!estP.tipo || TIPO[estP.tipo](p)) && (!estP.ramo || ramo(p) === estP.ramo) && (!estP.q.trim() || casa(estP.q, textoDe(p))));
    const nome = (a, b) => a.nome.localeCompare(b.nome, 'pt-BR'), ano = p => p.vivo ? 9998 : p.nasc?.ano || (p.morte?.ano ? p.morte.ano - .5 : 9999);
    l.sort(estP.ordem === 'nome' ? nome : estP.ordem === 'ano' ? (a, b) => ano(a) - ano(b) || nome(a, b) : (a, b) => (a.pos || 1e12) - (b.pos || 1e12) || nome(a, b));
    const grupos = new Map(), chave = p => estP.ordem === 'nome' ? dobra(p.nome)[0].toUpperCase() : estP.ordem === 'ano' ? (p.vivo ? 'Vivos' : ano(p) > 9000 ? 'Sem data' : `Década de ${Math.floor(ano(p) / 10) * 10}`) : p.pos ? (p.pos === 1 ? 'O começo da árvore' : maiuscula(grupo(ger(p.pos)))) : 'Parentes e citados';
    l.forEach(p => grupos.set(chave(p), [...(grupos.get(chave(p)) || []), p]));
    tabela.replaceChildren(...(l.length ? [h('p.so-fala', conta(l.length, 'pessoa', 'pessoas')), cabeca(), ...aosPoucos([...grupos], ([g, ps]) => h('section', h('h2', g), ps.map(filaPessoa)), '', 300, x => x[1].length)] : [h('p.vazio', estP.q ? `Ninguém com “${estP.q}”. Tente só o primeiro nome, ou só o sobrenome.` : 'Ninguém com esse filtro.')]));
  };
  muda();
  return { titulo: 'Pessoas', nos: [h('div.centro', cap('Pessoas', 'Todo mundo da pesquisa: quem está na árvore, os parentes e quem aparece nos papéis.'),
    h('div.filtros', campoBusca(estP, muda, 'Nome, lugar ou ano'), escolhe(estP, 'ordem', 'Ordem', [['nome', 'pelo nome'], ['ano', 'por nascimento'], ...(raiz ? [['ger', 'por geração']] : [])], muda),
      raiz ? chips(estP, 'tipo', [['arvore', `Na árvore ${n(TIPO.arvore)}`], ['parente', `Parentes ${n(TIPO.parente)}`], ['citado', `Citados ${n(TIPO.citado)}`]].filter(x => !/ 0$/.test(x[1])), muda, 'Quem mostrar') : null, ramosChips(estP, muda)), tabela)] };
};

/* ---------- A ficha ---------- */
const VIVOS = D.pessoas.filter(p => p.vivo).concat(D.pessoas.flatMap(p => ['irmaos', 'pares', 'irmaos_e_filhos', 'conjuge', 'filhos'].flatMap(c => (p[c] || []).flatMap(x => [x, ...(x.filhos || [])]))).filter(x => x.vivo && x.nome)).flatMap(p => [p.nome, p.nome.split(' ')[0]]).map(dobra);
const falaDeVivo = t => { const x = ` ${dobra(t).replace(/[^a-z0-9]+/g, ' ')} `; return VIVOS.some(n => x.includes(` ${n.replace(/[^a-z0-9]+/g, ' ')} `)); };
const paisDe = p => p.pos ? [dePai(p, 0), dePai(p, 1)] : (p.pais || []).map(x => PES.get(x.id) || x);
const naData = f => /^cerca/.test(f.data) ? f.data.replace('cerca', 'por volta') : /^(antes|depois)/.test(f.data) ? f.data : `em ${f.data}`;
/* Um parágrafo com a vida da pessoa, feito só do que está nos dados */
function resumoDaVida(p) {
  const a = fato(p.nasc), b = fato(p.morte), i = idade(p), o = mulher(p) ? 'a' : 'o', onde = f => f.lugar ? `, em ${f.lugar}` : '', r = [], n0 = p.nasc?.ano;
  if (a?.data) r.push(/^batismo/.test(a.data) ? `${nomeDe(p)} foi batizad${o} em ${a.data.slice(11)}${onde(a)}.` : `${nomeDe(p)} nasceu ${naData(a)}${onde(a)}.`);
  const pais = paisDe(p).filter(x => x && !x.vivo && x.nome), comIdade = pais.filter(x => n0 && x.nasc?.ano && n0 - x.nasc.ano > 12 && n0 - x.nasc.ano < 80);
  if (comIdade.length) r.push(`${maiuscula(lista(comIdade.map(x => `${mulher(x) ? 'a mãe' : 'o pai'}, ${primeiro(x)}, tinha ${eCerca(x.nasc) || eCerca(p.nasc) ? 'uns ' : ''}${n0 - x.nasc.ano} anos`)))}.`); else if (pais.length) r.push(`Era filh${o} de ${lista(pais.map(nomeDe))}.`);
  for (const e of eventosDe(p).filter(e => e.tipo === 'casa')) {
    const par = PES.get(e.pes.find(x => x !== p.id)), com = par && !par.vivo ? `com ${nomeDe(par)}` : (/^Casa(?:-se)? (com [^.,]+)/.exec(e.texto) || [])[1]; if (!com || falaDeVivo(com)) continue;
    const x = inteira(e.data); r.push(`Casou ${com} em ${x ? `${diaMes(x)} de ${x.a}` : e.ano}${LUG.has(e.lugar) ? `, em ${LUG.get(e.lugar).nome}` : ''}${n0 ? `, ${eCerca(p.nasc) ? 'com uns' : 'aos'} ${idadeEm(p, e)} anos` : ''}.`);
  }
  const f = filhosDe(p).filter(x => !x.vivo); if (f.length) r.push(f.length > 1 ? `Teve pelo menos ${f.length} filhos: ${lista(f.slice(0, 8).map(primeiro))}.` : `Teve ${f[0].sexo === 'F' ? 'uma filha' : 'um filho'} que conhecemos: ${primeiro(f[0])}.`);
  if (b?.data) r.push(`Morreu ${naData(b)}${onde(b)}${i ? `, ${i.certa ? `aos ${i.n} anos` : `com ${anosDe(i)}`}` : ''}.`);
  return r.join(' ');
}
const idadeEm = (p, e) => { const a = inteira(p.nasc?.texto), b = inteira(e.data); return Math.max(0, e.ano - (p.nasc?.ano || e.ano) - (a && b && !batismo(p.nasc.texto) && (b.m < a.m || b.m === a.m && b.d < a.d) ? 1 : 0)); };

/* Uma pessoa em linha, com o rosto. x pode ser alguém dos dados ou só um nome */
const umParente = (x, nota) => { const conhecida = x.id && PES.has(x.id) && !x.vivo, dentro = [rosto(x), h('span', h('b', x.nome ? nomeDe(x) : ''), h('small', [x.vivo ? (x.sexo === 'F' ? 'viva' : 'vivo') : conhecida ? vida(x) : x.anos, nota].filter(Boolean).join(' • ')))]; return h('li', conhecida ? h('a.gente', { href: '#pessoa/' + x.id }, dentro) : h('span.gente', dentro)); };
function familiaDe(p) {
  const pais = paisDe(p), r = [], lst = (rot, l) => l.length && r.push(h('h3', rot), h('ul.parentes', l)), nivel = x => ({ provavel: 'provável', familia: 'memória', pista: 'pista' })[x.nivel];
  const casou = [...(p.pos > 1 && em(p.pos ^ 1) ? [em(p.pos ^ 1)] : []), ...(p.pares || []).map(x => ({ ...x, ...(achaNome(x.nome, p) || {}), vivo: x.vivo, nivel: x.nivel })), ...(p.conjuge || []).filter(x => x.nome && !x.vivo).map(x => PES.get(x.id) || x)];
  lst(casou.length > 1 ? 'Casou ou teve filhos com' : 'Casou com', casou.map(x => umParente(x, nivel(x))));
  const filhos = filhosDe(p); lst(filhos.length > 1 ? 'Filhos' : filhos[0]?.sexo === 'F' ? 'Filha' : 'Filho', filhos.map(x => umParente(x)));
  const falta = p.pos && p.nivel ? [0, 1].filter(i => !pais[i] && !foraDaPesquisa(2 * p.pos + i)).map(i => h('li', h('span.gente.vazia', h('span.rosto.mais', icone('mais')), h('span', h('b', i ? 'Falta descobrir a mãe' : 'Falta descobrir o pai'))))) : [];
  lst('Pais', [...pais.filter(Boolean).map(x => umParente(x, nivel(x))), ...falta]);
  const irmaos = p.pos ? (p.irmaos || []).map(x => ({ ...x, ...(achaNome(x.nome, p) || {}), vivo: x.vivo, meio: x.lado })) : D.pessoas.filter(x => x !== p && x.tipo !== 'nao' && !x.mesmo_que && (p.pais || []).some(y => y.id && ((x.pais || []).some(z => z.id === y.id) || x.pos > 1 && [em(2 * x.pos), em(2 * x.pos + 1)].some(z => z?.id === y.id)))).sort(porAno);
  lst('Irmãos', irmaos.map(x => umParente(x, x.meio ? `só por parte ${x.meio === 'pai' ? 'do pai' : 'da mãe'}` : '')));
  const outros = (p.irmaos_e_filhos || []).filter(x => x.nome); lst('Outros parentes', outros.map(x => umParente({ ...x, ...(achaNome(x.nome, p) || {}), vivo: x.vivo }, x.relacao)));
  return r.length ? r : h('p.obs', 'Ninguém ligado ainda.');
}
const NOME_EV = e => e.tipo === 'nasce' ? (batismo(e.texto) ? 'Batismo' : 'Nascimento') : e.tipo === 'casa' ? 'Casamento' : e.tipo === 'morre' ? 'Morte' : '';
/* Um acontecimento na linha do tempo. dono: a pessoa da ficha, para dizer a idade; sem dono, diz de quem é */
function itemTempo(e, dono, comAno = true) {
  const l = e.pes.map(i => PES.get(i)).filter(Boolean), x = inteira(e.data), doc = PAPEL.get(e.docs[0]), par = dono && e.tipo === 'casa' && l.find(p => p !== dono), i = dono?.nasc?.ano && e.tipo !== 'nasce' ? `${eCerca(dono.nasc) ? 'uns ' : ''}${conta(idadeEm(dono, e), 'ano', 'anos')}` : '';
  const texto = e.tipo === 'papel' ? linkPapel(doc, null, '.nome') : dono ? (NOME_EV(e) ? null : e.texto) : e.tipo === 'casa' && l.length > 1 ? [linkP(l[0], null, '.nome'), ' casa com ', linkP(l[1], null, '.nome'), '.'] : [l.length ? [linkP(l[0], null, '.nome'), ' '] : '', l.length ? minuscula(e.texto) : e.texto];
  return h(`li.ev.k-${e.tipo}`, h('b.ano', comAno ? String(e.ano) : ''), h('span.bola', icone(e.tipo)), h('div.ev-c', h('div',
    dono ? h('p.tit', NOME_EV(e) || e.texto, i ? h('small', ` • ${i}`) : null) : h('p', texto), par ? h('p', 'com ', linkP(par)) : null,
    h('p.obs', [x ? `${diaMes(x)} de ${x.a}` : e.quando || (e.cerca ? `por volta de ${e.ano}` : dono ? String(e.ano) : ''), LUG.has(e.lugar) ? h('a', { href: '#mapa/' + e.lugar }, LUG.get(e.lugar).nome) : ''].filter(Boolean).flatMap((q, k) => k ? [', ', q] : [q])),
    e.tipo === 'papel' ? null : papelLinks(e.docs), !dono && e.com?.length ? h('p.obs', 'No mesmo papel: ', e.com.map(i => PES.get(i)).filter(Boolean).flatMap((p, k) => [k ? ', ' : '', linkP(p)])) : null), doc?.imagem ? h('a.mini', { href: '#papel/' + doc.slug, 'aria-label': doc.titulo }, cara(doc)) : null));
}
const buscasDe = p => D.buscas.filter(b => casa(p.nome, b.procurei || ''));
function paraWhatsApp(p) {
  const l = [`*${nomeDe(p)}*${vida(p) ? ` (${vida(p)})` : ''}`, p.pos ? maiuscula(grau(p)) + '.' : '', resumoDaVida(p), ...(p.historia || []), ...eventosDe(p).filter(e => e.pes[0] === p.id && e.tipo === 'vida').map(e => `• ${e.ano}: ${e.texto}`)];
  return l.filter(t => t && !falaDeVivo(t)).join('\n');
}
const GUIAS = { '': ['Sobre', 'pessoas'], detalhes: ['Detalhes', 'detalhes'], papeis: ['Papéis', 'papeis'], pesquisa: ['Pesquisa', 'pesquisa'] };
PAGINAS.pessoa = arg => {
  const [id, guia = ''] = arg.split('/'); let p = PES.get(id); if (p?.mesmo_que) p = PES.get(String(p.mesmo_que));
  if (!p || p.vivo) return naoAchei(p ? 'Quem está vivo não tem ficha aqui' : 'Não achei essa pessoa', '#pessoas', 'Ver todas as pessoas');
  const docs = papeisDe(p), falta = D.falta.itens.filter(i => i.id === p.id), procurado = buscasDe(p), n = { papeis: docs.length, pesquisa: falta.length + procurado.length }, a = fato(p.nasc), b = fato(p.morte);
  const datas = [a?.data, b?.data].some(Boolean) ? `${a?.data || '?'} – ${b?.data || '?'}` : 'Ainda sem datas';
  return { titulo: nomeDe(p), aba: 'pessoas', classe: 'ficha', nos: [
    h('section.pcapa', h('div.centro', rosto(p, '.gg'), h('div', h('h1', { tabindex: -1 }, nomeDe(p)), h('p.datas-p', datas), h('p.pilulas', h('span', cor(ramo(p)), parentesco(p)), p.nivel ? h('span', { title: NIVEIS[p.nivel]?.diz }, NIVEIS[p.nivel]?.rot) : null, p.codigo && /^[A-Z0-9-]{6,9}$/.test(p.codigo) ? h('a', { href: 'https://www.familysearch.org/pt/tree/person/details/' + p.codigo, target: '_blank', rel: 'noopener noreferrer', title: 'Abrir no FamilySearch' }, p.codigo, icone('fora')) : null),
      h('p.acoes-p', p.pos ? h('a', { href: '#arvore/' + p.pos }, icone('arvore'), 'Ver na árvore') : null, botao('Copiar para o WhatsApp', () => copia(paraWhatsApp(p), 'Copiado, sem nome de gente viva. Cole na conversa da família.'), '.lk', 'conversa'), botao('Imprimir', () => print(), '.lk', 'imprimir'))))),
    h('nav.guias', { 'aria-label': 'Partes da ficha' }, h('div.centro', Object.entries(GUIAS).map(([g, [t, ic]]) => h('a', { href: `#pessoa/${p.id}${g ? '/' + g : ''}`, 'aria-current': guia === g ? 'page' : null }, icone(ic), h('span', t, n[g] ? ` (${n[g]})` : ''))))),
    h('div.centro.corpo-ficha', (FICHA[guia] || FICHA[''])(p, docs, falta, procurado), vizinhos(p))] };
};
const FICHA = {
  ''(p) {
    const fatos = eventosDe(p), lugares = NOMAPA.filter(o => o.pes.has(p.id)), docs = papeisDe(p); let caixa = null;
    if (lugares.length) { caixa = h('div.mapinha'); const m = new Mapa(caixa, { aoAbrir: l => { location.hash = '#mapa/' + l[0].slug; } }); m.so = new Set([p.id]); m.cabe(lugares, [40, 70, 40, 70], 22, 0); }
    return h('div.tres-col', h('div', bloco('Resumo da vida', null, h('p', resumoDaVida(p) || `Ainda não há data nem lugar. ${p.quem ? maiuscula(p.quem) + '.' : ''}`), p.nota ? h('p', p.nota) : null, (p.historia || []).map(t => h('p', rico(t))), p.alerta ? h('p.alerta', p.alerta) : null, p.onde ? h('p.obs', `De onde veio o nome: ${p.onde}.`) : null),
      docs.length ? bloco('Papéis', docs.length > 4 ? h('a.vai', { href: `#pessoa/${p.id}/papeis` }, `Ver os ${docs.length}`) : null, h('div.miudos', docs.slice(0, 4).map(d => h('a', { href: '#papel/' + d.slug, title: d.titulo }, cara(d), h('small', `${maiuscula(d.tipo || 'papel')}${d.ano ? `, ${d.ano}` : ''}`))))) : null),
      h('div', bloco('Família', null, familiaDe(p))), h('div', fatos.length ? bloco('Linha do tempo', null, h('ol.tempo.curto', fatos.map((e, i) => itemTempo(e, p, e.ano !== fatos[i - 1]?.ano)))) : null, caixa ? bloco('Onde viveu', null, caixa) : null));
  },
  detalhes(p, docs) {
    const ps = p.passo, docsDe = t => [...new Set(eventosDe(p).filter(e => e.tipo === t).flatMap(e => e.docs))], campo = (rot, v, extra, l) => h('div', h('dt', rot, l?.length ? h('small', ` • ${conta(l.length, 'papel', 'papéis')}`) : null), h('dd', v || h('span.obs', 'Ainda não sabemos'), extra ? h('small', extra) : null, l?.length ? papelLinks(l) : null));
    const b = x => { const f = fato(x); return f?.data ? [f.data, f.lugar] : ['', '']; }, casam = eventosDe(p).filter(e => e.tipo === 'casa'), filho = p.pos > 1 ? em(p.pos >> 1) : null;
    return h('div.duas-col', h('div', bloco('Informações essenciais', null, h('dl.vitais.grade', campo('Nome', nomeDe(p), p.outros_nomes?.length ? `Também escrito ${lista(p.outros_nomes)}` : ''), campo('Sexo', p.sexo ? (p.sexo === 'F' ? 'Feminino' : 'Masculino') : ''), campo(batismo(p.nasc?.texto) ? 'Batismo' : 'Nascimento', ...b(p.nasc), docsDe('nasce')), campo('Morte', ...b(p.morte), docsDe('morre')),
      casam.map(e => { const x = inteira(e.data), par = PES.get(e.pes.find(q => q !== p.id)); return campo('Casamento', x ? `${diaMes(x)} de ${x.a}` : String(e.ano), [par && !par.vivo ? `com ${nomeDe(par)}` : '', LUG.get(e.lugar)?.nome].filter(Boolean).join(', em '), e.docs); }))),
      p.duvidas?.length ? bloco('Dúvidas', null, h('ul.pontos', p.duvidas.map(t => h('li', rico(t))))) : null),
      h('div', p.nivel ? bloco(filho && !filho.vivo ? `Como sabemos que é ${mulher(p) ? 'mãe' : 'pai'} de ${primeiro(filho)}` : 'Como sabemos', null, h('p', selo(p.nivel)), h('p.obs', NIVEIS[p.nivel]?.diz), ps?.por_que ? h('p', rico(ps.por_que)) : null, papelLinks(ps?.docs || []), ps?.contra ? [h('h3', 'O que pesa contra'), h('p', rico(ps.contra))] : null, ps?.falta ? [h('h3', 'O que ainda falta'), h('p', rico(ps.falta))] : null) : bloco('De onde veio o nome', null, h('p', p.onde ? maiuscula(p.onde) + '.' : 'Está na lista de nomes da família.'))));
  },
  papeis: (p, docs) => docs.length ? h('div.galeria.solta', docs.map(d => cartaoPapel(d, (d.papeis || []).find(x => x.id === p.id)?.papel))) : bloco(null, null, h('p.vazio', `Nenhum papel de ${primeiro(p)} ainda. Tem uma foto, um convite, um santinho? Mande ao Claude que ele lê e guarda.`)),
  pesquisa: (p, docs, falta, procurado) => h('div.duas-col', h('div', bloco('O que falta achar', null, falta.length ? h('ol.tarefas', falta.map(i => tarefa(i, 0, false))) : p.passo?.falta ? h('ol.tarefas', tarefa({ titulo: 'Próximo papel', frase: p.passo.falta, id: p.id }, 0, false)) : h('p.vazio', 'Nada na fila para esta pessoa.'))),
    h('div', bloco('Onde já foi procurado', null, procurado.length ? h('ul.buscas', procurado.map(filaBusca)) : h('p.vazio', 'Nenhuma busca anotada com este nome.'))))
};
function vizinhos(p) { // a pessoa de antes e a de depois, na ordem da árvore
  const l = GENTE.filter(x => !x.vivo).sort((a, b) => (a.pos || 1e12) - (b.pos || 1e12) || a.nome.localeCompare(b.nome, 'pt-BR')), i = l.indexOf(p);
  return h('nav.folheia', { 'aria-label': 'Outras pessoas' }, l[i - 1] ? h('a', { href: '#pessoa/' + l[i - 1].id }, icone('volta'), l[i - 1].nome) : h('span'), l[i + 1] ? h('a', { href: '#pessoa/' + l[i + 1].id }, l[i + 1].nome, icone('seta')) : null);
}
const naoAchei = (texto, para, rotulo) => ({ titulo: 'Não achei', nos: [h('div.centro', cap(texto), h('p', h('a.bt', { href: para }, h('span', rotulo))))] });
