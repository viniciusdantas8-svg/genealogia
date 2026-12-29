/* Pesquisa: o que falta, o que já foi procurado e o que foi descartado. E as histórias. */
const ESTADO = { achou: ['Achou', 'M6 10.5l3 3 5.5-6.5'], metade: ['Falta terminar', 'M10 5.5v5l3 1.5'], zero: ['Não estava lá', 'M6.5 10h7'], tem: ['Já temos', 'M6 10.5l3 3 5.5-6.5'], indice: ['Só o índice ou o resumo', 'M10 5.5v5l3 1.5'], nunca: ['Ninguém procurou ainda', ''] };
const sinal = e => h('span.sinal.e-' + e, { title: ESTADO[e]?.[0] }, s('svg', { viewBox: '0 0 20 20', role: 'img', 'aria-label': ESTADO[e]?.[0] || e }, s('circle', { cx: 10, cy: 10, r: 8 }), s('path', { d: ESTADO[e]?.[1] || '' })));
const anosBusca = b => b.anos && !(b.onde || '').includes(b.anos.slice(0, 4)) ? `, ${b.anos.replace('-', ' a ')}` : '';
const filaBusca = b => h('li.busca', sinal(b.estado), h('div', h('p', h('b', b.onde), anosBusca(b)), h('p.obs', b.procurei ? `Procurando ${b.procurei}. ` : '', b.resultado ? maiuscula(b.resultado) + '.' : '', b.porque ? ` ${maiuscula(b.porque)}.` : '', b.dia ? ` ${dataBonita(b.dia.split('-').reverse().join('/'))}.` : ''),
  b.estado === 'metade' ? pedir(`Continue esta busca: ${b.onde}${anosBusca(b)}, procurando ${b.procurei || 'a família'}. ${maiuscula(b.porque || 'ficou pela metade')}. Anote no diário o que você leu.`) : null, b.link && /^https?:/.test(b.link) ? h('p.anexos', h('a', { href: b.link, target: '_blank', rel: 'noopener noreferrer' }, icone('fora'), 'Abrir a página')) : null));

const estB = { estado: '' };
PAGINAS.pesquisa = () => {
  const falta = D.falta.itens, tem = D.falta.papeis || {}, frase = (...l) => l.filter(Boolean).map(maiuscula).join('. ').replace(/([^.!?])$/, '$1.');
  const nao = [...D.descartados.map(x => [x.nome, frase(x.papel, x.situacao, x.motivo)]), ...D.pessoas.filter(p => p.tipo === 'nao' && !D.descartados.some(x => dobra(x.nome) === dobra(p.nome))).map(p => [p.nome, frase(p.quem)])];
  const diario = h('div'), n = e => D.buscas.filter(b => b.estado === e).length, muda = () => diario.replaceChildren(...aosPoucos(D.buscas.filter(b => !estB.estado || b.estado === estB.estado), filaBusca, '.buscas', 60)); muda();
  const quem = Object.keys(tem).map(i => PES.get(i)).filter(Boolean).sort((a, b) => a.pos - b.pos), COL = [['nascimento', 'Nascimento'], ['casamento', 'Casamento'], ['óbito', 'Óbito']], estados = ['tem', 'indice', 'metade', 'zero', 'nunca'].filter(e => Object.values(tem).some(x => Object.values(x).includes(e)));
  const cobre = l => h('div.rola', h('table.cobre', h('thead', h('tr', h('th', { scope: 'col' }, h('span.so-fala', 'Pessoa')), COL.map(c => h('th', { scope: 'col' }, c[1])))), h('tbody', l.map(p => h('tr', h('th', { scope: 'row' }, linkP(p, null, '.nome'), h('small', vida(p))), COL.map(([k]) => h('td', tem[p.id][k] ? sinal(tem[p.id][k]) : h('span.so-fala', 'não se aplica'))))))));
  const lotes = []; for (let i = 0; i < quem.length; i += 40) lotes.push(quem.slice(i, i + 40));
  const meio = l => { const m = l.length > 8 ? Math.ceil(l.length / 2) : l.length; return h('div.cobres', [l.slice(0, m), l.slice(m)].filter(x => x.length).map(cobre)); };
  return { titulo: 'Pesquisa', nos: [h('div.centro', cap('Pesquisa', 'O que falta achar, onde já foi procurado e o que não é da família. É daqui que sai o próximo passo.'),
    h('div.dupla.larga', h('div', bloco('O que falta achar', null, falta.length ? [h('p.sub', FAM.sem_vivos ? 'Do que mais ajuda para o que menos ajuda. Achou um deles em casa? Conte para quem mandou esta página.' : 'Do que mais destrava para o que menos destrava. O botão copia um pedido pronto para colar na conversa.'), aosPoucos(falta, i => tarefa(i, falta.indexOf(i) + 1), '.tarefas', 6)] : h('p.vazio', raiz ? 'Nada na fila: cada passo da árvore está firme. Hora de subir mais uma geração.' : 'A fila aparece quando a árvore for montada.')),
      nao.length ? bloco('Não são da família', null, h('p.sub', 'Nomes parecidos que já foram conferidos. Ficam aqui para ninguém cair neles de novo.'), h('dl.nao', nao.map(([a, b]) => h('div', h('dt', a), h('dd', b))))) : null),
      h('div', bloco('Onde já foi procurado', null, D.buscas.length ? [h('div.filtros', chips(estB, 'estado', ['achou', 'metade', 'zero'].filter(n).map(e => [e, `${ESTADO[e][0]} ${n(e)}`]), muda, 'Resultado')), diario] : h('p.vazio', FAM.sem_vivos ? 'O diário de buscas não entra nesta versão.' : 'O diário está vazio. Cada busca anotada aparece aqui, até a que não achou nada, para ninguém repetir o mesmo livro.')))),
    quem.length ? bloco('Quem já tem cada papel', null, h('ul.legenda', estados.map(e => h('li', sinal(e), ESTADO[e][0]))), aosPoucos(lotes, meio, '', 40, x => x.length)) : null)] };
};

/* ---------- Histórias ---------- */
const paragrafos = l => (l || []).map(t => h('p', rico(t)));
const BLOCO = {
  cap: b => h('h2', h('small', [b.data, b.sub].filter(Boolean).join(', ')), b.tit), p: b => paragrafos(b.x),
  cita: b => h('figure', h('blockquote.escrito', (b.x || []).map(t => h('p', t))), h('figcaption', b.de, PAPEL.has(b.doc) ? ['. ', linkPapel(PAPEL.get(b.doc), 'Ver o papel')] : '')),
  saiba: b => h('aside.saiba', h('h3', b.tit), paragrafos(b.x)), papel: b => h('div.galeria', (b.docs || []).filter(d => PAPEL.has(d)).map(d => cartaoPapel(PAPEL.get(d)))),
  candidatos: b => h('div.homens', b.l.map(x => h('section', h('h3', x.n), h('p', h('b', x.f)), h('p', x.x), h('p.obs', x.v)))),
  linha: b => h('ol.tempo', b.l.map(x => h('li.ev', h('b.ano', x.data), h('span.bola', icone('vida')), h('div.ev-c', h('div', x.h && b.nomes?.[x.h - 1] ? h('p.tit', b.nomes[x.h - 1] + (x.duv ? '?' : '')) : null, h('p', rico(x.x)), x.como ? h('p.obs', rico(x.como)) : null))))),
  conta: b => [h('table.conta', h('caption', b.tit || 'Conta'), h('tbody', b.l.map(([a, n]) => h('tr', h('th', { scope: 'row' }, a), h('td', String(n)))))), paragrafos(b.f)]
};
const histsEmOrdem = () => [...D.historias].sort((a, b) => parseInt(a.anos, 10) - parseInt(b.anos, 10));
const quemDa = x => (x.quem || []).map(([q]) => PES.get(String(q))).filter(p => p && !p.vivo);
/* Quem já tem bastante data e papel, e ainda não tem história escrita */
const paraContar = () => { const feitas = new Set(D.historias.flatMap(quemDa)); return FAM.sem_vivos ? [] : GENTE.filter(p => !p.vivo && !feitas.has(p) && p.nivel !== 'pista').map(p => ({ p, d: eventosDe(p).length })).filter(x => x.d > 2).map(x => ({ ...x, n: papeisDe(x.p).length })).filter(x => x.n).sort((a, b) => b.d + b.n - a.d - a.n).slice(0, 6); };
PAGINAS.historias = () => {
  const ideias = paraContar();
  return { titulo: 'Histórias', nos: [h('div.centro', cap('Histórias', 'O que os papéis contam quando a gente lê até o fim.'),
    D.historias.length ? h('div.contos', histsEmOrdem().map(x => h('a.conto-c', { href: '#historia/' + x.slug }, h('span.conto-capa', quemDa(x).slice(0, 4).map(p => rosto(p, '.g'))), h('span.conto-t', h('small', [x.anos, x.lugar].filter(Boolean).join(' • ')), h('h2', x.titulo), h('span', x.resumo))))) : null,
    ideias.length ? bloco('Já dá para contar', null, h('p.sub', 'Estas pessoas têm datas e papéis para uma história curta e verdadeira. Copie o pedido e cole na conversa.'), h('ul.ideias', ideias.map(({ p, d, n }) => h('li', rosto(p), h('div', linkP(p, null, '.nome'), h('small', `${conta(d, 'acontecimento', 'acontecimentos')} e ${conta(n, 'papel', 'papéis')}`)), pedir(`Conte a história de ${nomeDe(p)}, curta e verdadeira, com a fonte de cada coisa. Depois ponha no site.`))))) : !D.historias.length ? bloco(null, null, h('p.vazio', 'Nenhuma história escrita ainda.')) : null)] };
};
PAGINAS.historia = slug => {
  const x = D.historias.find(q => q.slug === slug); if (!x) return naoAchei('Não achei essa história', '#historias', 'Ver as histórias');
  const fim = [['O que está firme', x.firme], ['O que é versão ou lembrança', x.lado], ['O que falta achar', x.falta]].filter(q => q[1]?.length);
  return { titulo: x.titulo, aba: 'historias', classe: 'ficha', nos: [h('section.pcapa', h('div.centro.leitura', h('div', h('h1', { tabindex: -1 }, x.titulo), h('p.datas-p', [x.lugar, x.anos].filter(Boolean).join(', ')), h('ul.parentes.deitados', (x.quem || []).map(([q, t]) => PES.get(String(q)) && umParente(PES.get(String(q)), t)))))), h('div.centro.leitura',
    h('article.conto.bloco', (x.blocos || []).map(b => BLOCO[b.t]?.(b))), fim.length ? h('div.homens', fim.map(([t, l]) => h('section', h('h3', t), l.map(q => h('p', rico(q)))))) : null, x.fontes?.length ? h('p.obs', `De onde veio: ${x.fontes.join(' ')}`) : null,
    h('p.botoes', botao('Imprimir', () => print(), '.bt', 'imprimir'), D.historias.length > 1 ? h('a.bt', { href: '#historias' }, h('span', 'Outras histórias')) : null))] };
};
