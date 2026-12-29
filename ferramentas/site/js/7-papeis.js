/* Papéis: a galeria, com busca dentro das transcrições, e cada papel aberto por cima da página. */
const LIDO = { foto: 'Lido na foto do original.', imagem: 'Lido na imagem do original.', jornal: 'Lido na página do jornal.', resumo: 'Só um resumo. Falta ver o original.', transcricao: 'Transcrição automática. Falta conferir na imagem.', indice: 'Só o índice. Falta ver o original.', livro: 'Lido em um livro.' };
const comoLido = d => LIDO[dobra(d.lido)] || (d.lido ? maiuscula(d.lido) + '.' : '');
const linkPapel = (d, texto, classe = '') => h('a' + classe, { href: '#papel/' + d.slug }, texto || d.titulo);
const papelLinks = l => (l || []).filter(x => PAPEL.has(x)).length ? h('p.anexos', l.filter(x => PAPEL.has(x)).map(x => h('a', { href: '#papel/' + x }, icone('papel'), PAPEL.get(x).titulo))) : null;
const quandoPapel = d => d.data && inteira(d.data) ? dataBonita(d.data) : d.ano ? String(d.ano) : 'sem data';
/* A cara do papel: a foto; sem ela, as primeiras palavras; sem nada disso, uma capa com o tipo e o ano */
const FIGURA = [[/batis|nasc/, 'nasce'], [/casam|banho/, 'casa'], [/obito|sepult|morte/, 'morre'], [/jorn|noticia|anuncio/, 'jornal'], [/carta|correio/, 'carta'], [/imigra|navio|passap|desembarque/, 'navio'], [/foto|retrato/, 'foto'], [/audio|entrevista/, 'som']];
const figura = d => FIGURA.find(([r]) => r.test(dobra(d.tipo)))?.[1] || 'papel';
function cara(d, texto) {
  const escrito = () => texto || d.transcricao ? h('span.escrito', texto || d.transcricao.slice(0, 210)) : h('span.folha', icone(figura(d)), h('b', maiuscula(d.tipo || 'papel')), d.ano ? h('span', String(d.ano)) : null);
  if (!d.imagem || texto) return h('span.cara', escrito());
  const img = h('img', { src: d.imagem, alt: '', loading: 'lazy', decoding: 'async', onerror: () => img.replaceWith(escrito()) }); return h('span.cara', img);
}
const cartaoPapel = (d, nota, texto) => h('a.cartao', { href: '#papel/' + d.slug }, cara(d, texto), h('span.cartao-c', h('b', d.titulo), h('small', [quandoPapel(d), nota].filter(Boolean).join(' • '))));
/* O pedaço da transcrição em volta da palavra procurada */
function trecho(d, q) {
  const p = som(q.trim().split(/\s+/)[0] || ''), t = (d.transcricao || '').split(/\s+/), i = p ? t.findIndex(x => som(x).replace(/[^a-z0-9]/g, '').startsWith(p)) : -1; if (i < 0) return null;
  return [i > 9 ? '… ' : '', t.slice(Math.max(0, i - 9), i).join(' '), ' ', h('mark', t[i]), ' ', t.slice(i + 1, i + 16).join(' '), t.length > i + 16 ? ' …' : ''];
}
const textoDoPapel = d => [d.titulo, d.tipo, d.ano, LUG.get(d.lugar)?.nome, d.explicacao, ...(d.papeis || []).map(x => PES.get(x.id)?.nome || x.nome), d.transcricao].filter(Boolean).join(' ');

const estD = { q: '', tipo: '' };
PAGINAS.papeis = () => {
  if (!D.papeis.length) return { titulo: 'Papéis', nos: [h('div.centro', cap('Papéis'), bloco(null, null, h('p.vazio', 'Nenhum papel guardado ainda. Mande ao Claude a foto de uma certidão, de um convite ou de um santinho: ele lê, guarda e o papel aparece aqui.')))] };
  const mural = h('div', { 'aria-live': 'polite' }), tipos = new Map(); D.papeis.forEach(d => { if (d.tipo) tipos.set(dobra(d.tipo), { t: d.tipo, n: (tipos.get(dobra(d.tipo))?.n || 0) + 1 }); });
  const muda = () => {
    const l = D.papeis.filter(d => (!estD.tipo || dobra(d.tipo || '') === estD.tipo) && (!estD.q.trim() || casa(estD.q, textoDoPapel(d)))).sort((a, b) => (a.ano || 9999) - (b.ano || 9999));
    mural.replaceChildren(...(l.length ? aosPoucos(l, d => cartaoPapel(d, LUG.get(d.lugar)?.nome, estD.q.trim() ? trecho(d, estD.q) : null), '.galeria.solta', 48) : [h('p.vazio', estD.q ? `Nenhum papel com “${estD.q}”.` : 'Nenhum papel com esse filtro.')]));
  };
  muda(); const lidos = D.papeis.filter(d => d.transcricao).length;
  return { titulo: 'Papéis', nos: [h('div.centro', cap('Papéis', `${conta(D.papeis.length, 'papel', 'papéis')} da família, do mais antigo para o mais novo.${lidos ? ' A busca olha dentro do texto copiado e perdoa a grafia antiga.' : ''}`),
    h('div.filtros', campoBusca(estD, muda, 'Palavra, nome ou lugar'), tipos.size > 1 ? chips(estD, 'tipo', [...tipos].sort((a, b) => b[1].n - a[1].n).slice(0, 9).map(([k, x]) => [k, `${maiuscula(x.t)} ${x.n}`]), muda, 'Tipo de papel') : null), mural)] };
};

function abrePapel(d) {
  const dlg = $('#papel'), l = [...D.papeis].sort((a, b) => (a.ano || 9999) - (b.ano || 9999)), i = l.indexOf(d), vai = (x, t, ic) => h('button.redondo', { type: 'button', disabled: !x, 'aria-label': t, title: t, onclick: () => { location.replace('#papel/' + x.slug); } }, icone(ic));
  const foto = d.imagem ? h('div.pfoto', h('button', { type: 'button', 'aria-label': 'Ver maior ou menor', onclick: e => e.currentTarget.parentNode.classList.toggle('grande') }, h('img', { src: d.imagem, alt: `Imagem do papel: ${d.titulo}` }))) : null;
  const gente = (d.papeis || []).map(x => umParente(PES.get(x.id) || { nome: x.nome || '' }, x.papel));
  dlg.className = foto ? '' : 'sem-foto';
  dlg.replaceChildren(h('header', h('div', h('h2', { id: 'papelTitulo', tabindex: -1 }, d.titulo), h('p', [quandoPapel(d), LUG.get(d.lugar)?.nome, maiuscula(d.tipo || '')].filter(Boolean).join(' • '))), h('div.pbts', l.length > 1 ? [vai(l[i - 1], 'Papel anterior', 'volta'), vai(l[i + 1], 'Próximo papel', 'seta')] : null, h('button.redondo', { type: 'button', 'aria-label': 'Fechar', title: 'Fechar', onclick: () => dlg.close() }, icone('fechar')))),
    h('div.pcorpo', foto, h('div.ptexto', { tabindex: 0 },
      d.explicacao ? h('section', h('h3', 'O que ele conta'), h('p', rico(d.explicacao))) : null,
      gente.length ? h('section', h('h3', 'Quem aparece'), h('ul.parentes', gente)) : null,
      d.transcricao ? h('section', h('h3', 'O que está escrito'), h('div.escrito', d.transcricao.split('\n').map(t => h('p', t)))) : null,
      d.som ? h('audio', { controls: true, src: d.abre }) : null,
      h('p.obs', comoLido(d), d.guardado ? ` Guardado em ${dataBonita(d.guardado.split('-').reverse().join('/'))}.` : ''),
      h('p.botoes', d.link && /^https?:/.test(d.link) ? h('a.bt', { href: d.link, target: '_blank', rel: 'noopener noreferrer' }, h('span', 'Ver o original na internet')) : null, d.abre && !d.som ? h('a.bt', { href: d.abre, target: '_blank', rel: 'noopener' }, h('span', 'Abrir o arquivo')) : null, d.transcricao ? botao('Copiar o texto', () => copia(d.transcricao, 'Texto copiado.'), '.bt', 'copiar') : null))));
  if (!dlg.open) dlg.showModal(); $('#papelTitulo').focus({ preventScroll: true });
}
