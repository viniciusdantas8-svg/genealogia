// Abre o site num navegador de verdade e passa por todas as páginas, na tela grande e no celular.
//
//   node ferramentas/site/testes/testa_site.mjs                 monta quatro famílias de teste e confere todas
//   node ferramentas/site/testes/testa_site.mjs site.html       confere um site já montado
//   node ferramentas/site/testes/testa_site.mjs --telas PASTA   também guarda fotos das telas
//
// Precisa do Playwright (npm install playwright). Se ele estiver em outra pasta, diga onde:
//   PLAYWRIGHT_DIR=/caminho/node_modules   CHROME_PATH=/caminho/do/chrome (opcional)
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const SITE = path.dirname(path.dirname(fileURLToPath(import.meta.url))), EXEMPLO = path.join(SITE, '..', '..', 'exemplo');
const pw = process.env.PLAYWRIGHT_DIR ? createRequire(path.join(path.resolve(process.env.PLAYWRIGHT_DIR), 'x.js'))('playwright') : await import('playwright');
const { chromium } = pw.chromium ? pw : pw.default;

const args = process.argv.slice(2), it = args.indexOf('--telas'), telas = it < 0 ? null : path.resolve(args.splice(it, 2)[1]);
if (telas) fs.mkdirSync(telas, { recursive: true });
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'site-')), vivos = [], MAL = '"><img src=x onerror="window.furou=1"><script>window.furou=1</' + 'script>';
const le = f => JSON.parse(fs.readFileSync(f, 'utf8')), grava = (f, d) => fs.writeFileSync(f, JSON.stringify(d));
let paginas = args.map(a => ({ nome: path.basename(path.dirname(path.resolve(a))), arq: path.resolve(a) }));

/* ---------- As famílias de teste ---------- */
function casa(nome, muda, ...op) {
  const d = path.join(tmp, nome), arq = path.join(d, 'pagina.html'); fs.cpSync(EXEMPLO, d, { recursive: true }); muda?.(d);
  execFileSync(process.env.PYTHON || 'python3', ['-B', path.join(SITE, 'monta_site.py'), '--casa', d, '--saida', arq, ...op], { stdio: ['ignore', 'ignore', 'inherit'] });
  return { nome, arq };
}
if (!paginas.length) {
  const junta = x => { if (x.vivo) vivos.push(x.nome); for (const k of ['irmaos', 'pares', 'filhos', 'irmaos_e_filhos']) (x[k] || []).forEach(junta); };
  le(path.join(EXEMPLO, 'arvore', 'dados', 'pessoas.json')).pessoas.forEach(junta);
  paginas = [casa('exemplo'), casa('sem-vivos', null, '--sem-vivos'),
    casa('so-nomes', d => { for (const x of ['arvore', 'evidencias', 'arquivos.csv', 'buscas.csv']) fs.rmSync(path.join(d, x), { recursive: true, force: true }); }),
    casa('maldosa', d => { // código no meio dos textos tem de aparecer como texto, e link estranho não pode virar link
      const dados = path.join(d, 'arvore', 'dados'), fp = path.join(dados, 'pessoas.json'), fd = path.join(dados, 'documentos.json'), fh = path.join(dados, 'historias.json'), p = le(fp), q = le(fd), t = le(fh);
      for (const x of p.pessoas) if (!x.vivo) { x.nome += ' ' + MAL; x.nota = MAL; (x.fatos || []).forEach(f => { f.texto += MAL; }); }
      for (const x of q.documentos) { x.titulo += MAL; x.explicacao = MAL; x.transcricao = MAL; x.link = 'javascript:window.furou=1'; }
      for (const x of t.historias) { x.titulo += MAL; x.resumo = MAL; } grava(fp, p); grava(fd, q); grava(fh, t);
      fs.appendFileSync(path.join(d, 'buscas.csv'), '2026-12-28;' + MAL.replaceAll('"', "'") + ';;1800-1900;Bento Ipê;imagem;;;;não achei;javascript:window.furou=1;\n');
    })];
}

const TELAS = [['mesa', 1440, 860], ['celular', 390, 844]];
let feitas = 0; const falhas = [];

async function testa(b, { nome, arq }, [tela, width, height], visual) {
  const onde = `${nome}, ${tela}, ${visual}`, cel = tela === 'celular';
  const c = await b.newContext({ viewport: { width, height }, isMobile: cel, hasTouch: cel, reducedMotion: 'reduce', offline: true }), p = await c.newPage(), erros = [];
  p.on('pageerror', e => erros.push(e.message)); p.on('console', m => m.type() === 'error' && !/ERR_FILE_NOT_FOUND/.test(m.text()) && erros.push(m.text()));
  const ok = (cond, oque) => { feitas++; if (!cond) falhas.push(`${onde}: ${oque}`); }, foto = async n => { if (telas) await p.screenshot({ path: path.join(telas, `${nome}-${tela}-${visual}-${n}.png`) }); };
  p.setDefaultTimeout(8000); await p.addInitScript(v => { try { localStorage.setItem('visual', v); } catch { /* sem memória */ } }, visual);
  await p.goto(pathToFileURL(arq).href); await p.waitForTimeout(300); await foto('inicio');
  ok(await p.evaluate(v => document.documentElement.dataset.visual === v, visual), 'o visual escolhido não ficou guardado');

  /* todas as páginas: abrem, têm título, cabem na tela e não mostram quem está vivo onde não devem */
  const r = await p.evaluate(async ([nomes, mal]) => {
    const vai = q => new Promise(f => { if (location.hash === '#' + q) { f(); return; } addEventListener('hashchange', () => setTimeout(f, 0), { once: true }); location.hash = q; });
    const ruins = [], vazou = new Set(), diz = t => { if (ruins.length < 12) ruins.push(t); }, rotas = ABAS.map(a => a[0]); let n = 0;
    for (const x of GENTE) if (!x.vivo) for (const g of ['', '/detalhes', '/papeis', '/pesquisa']) rotas.push(`pessoa/${x.id}${g}`);
    rotas.push(...[...ONDE.keys()].map(s => 'mapa/' + s), ...D.papeis.map(d => 'papel/' + d.slug), ...D.historias.map(x => 'historia/' + x.slug), ...D.pessoas.filter(x => x.pos && !x.mesmo_que).map(x => 'arvore/' + x.pos), 'pessoas/zzz', 'nao-existe', 'pessoa/ninguem');
    const passo = Math.ceil(rotas.length / 500); // família muito grande: uma amostra de cada tipo de página
    for (const q of rotas.filter((_, i) => i < 8 || i % passo === 0)) {
      await vai(q); n++; const papel = $('#papel'), alvo = papel.open ? papel : principal, texto = alvo.innerText;
      if (texto.trim().length < 12) diz(`${q}: página vazia`);
      if (!$('h1,h2', alvo)) diz(`${q}: sem título`);
      if (document.documentElement.scrollWidth > innerWidth + 1) diz(`${q}: passa da largura da tela em ${document.documentElement.scrollWidth - innerWidth}`);
      if (/undefined|NaN|\[object|null\b/.test(texto)) diz(`${q}: sobrou ${/undefined|NaN|\[object|null\b/.exec(texto)[0]} no texto`);
      if (q.startsWith('pessoa/') && PES.has(q.split('/')[1]) && !$('h1').textContent.includes(PES.get(q.split('/')[1]).nome)) diz(`${q}: nome errado`);
      if (q.startsWith('papel/') && !papel.open) diz(`${q}: o papel não abriu`);
      for (const v of nomes) if (texto.includes(v)) vazou.add(`${q}: ${v}`);
      if (alvo.querySelector('a[href^="javascript"],img[src="x"]')) diz(`${q}: o texto virou código`);
    }
    await vai('inicio'); return { ruins, vazou: [...vazou], n, mal: window.furou, tem: { arvore: !!raiz, viagens: VIAGENS.length, sem: FAM.sem_vivos } };
  }, [nome === 'sem-vivos' ? vivos : [], MAL]);
  feitas += r.n; r.ruins.forEach(x => falhas.push(`${onde}: ${x}`)); ok(!r.vazou.length, `nome de gente viva à mostra: ${r.vazou.slice(0, 4).join('; ')}`); ok(!r.mal, 'um texto da família rodou como código');

  /* árvore: os dois jeitos, sem cartão em cima de cartão, abrir e fechar, começar de outra pessoa */
  if (r.tem.arvore) {
    await p.evaluate(() => { location.hash = 'arvore'; }); await p.waitForTimeout(150);
    for (const jeito of ['Paisagem', 'Retrato']) {
      await p.click(`.seg button:has-text("${jeito}")`); await p.click('.arv-topo .bt'); await p.waitForTimeout(120); await foto('arvore-' + jeito.toLowerCase());
      const bate = await p.evaluate(() => { const l = $$('.cc').map(e => e.getBoundingClientRect()); return l.some((a, i) => l.some((b, j) => j > i && a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1)); }); ok(!bate, `${jeito}: um cartão ficou em cima do outro`);
      ok(await p.evaluate(() => $$('.cc').length === new Set(D.pessoas.filter(x => x.pos && !x.mesmo_que).map(x => x.pos >> 1).concat(D.pessoas.filter(x => temPais(x.pos)).map(x => x.pos))).size), `${jeito}: faltou um casal com tudo aberto`); await p.click('.arv-topo .bt');
    }
    const casal = await p.evaluate(() => { telaArvore.vira(1); const a = $$('.cc').length; telaArvore.vira(1); return [a, $$('.cc').length, temPais(1)]; }); ok(casal[0] === 1 && casal[1] > 1 || !casal[2], 'fechar e abrir os pais não funcionou');
    /* no papel: a árvore inteira dentro da folha, sem os botões, e depois tudo volta ao lugar */
    const antes = await p.evaluate(() => $('.mundo').style.transform); await p.emulateMedia({ media: 'print' }); await p.evaluate(() => dispatchEvent(new Event('beforeprint')));
    ok(await p.evaluate(() => { const f = $('.arv').getBoundingClientRect(); return $$('.cc').every(e => { const r = e.getBoundingClientRect(); return r.left > f.left - 1 && r.right < f.right + 1 && r.top > f.top - 1 && r.bottom < f.bottom + 1; }); }), 'a árvore não coube na folha');
    ok(!await p.isVisible('.zoom') && !await p.isVisible('.topo'), 'os botões saíram na folha'); await p.emulateMedia({ media: null }); await p.evaluate(() => dispatchEvent(new Event('afterprint')));
    ok(await p.evaluate(t => $('.mundo').style.transform === t, antes), 'depois de imprimir, a árvore não voltou ao lugar');
    await p.evaluate(() => telaArvore.abre(2, true)); ok(await p.isVisible('.gaveta h2'), 'o resumo não abriu'); await p.click('.gaveta .fecha'); ok(!await p.isVisible('.gaveta'), 'o resumo não fechou');
  }

  /* busca: a grafia antiga acha, e o teclado basta */
  await p.evaluate(() => { location.hash = 'inicio'; }); await p.waitForTimeout(80);
  if (nome !== 'maldosa' && nome !== 'so-nomes' && !args.length) {
    await p.keyboard.press('Control+k'); await p.keyboard.type('Joaquim Jequitiba'); await p.keyboard.press('Enter'); await p.waitForTimeout(120);
    ok(await p.evaluate(() => location.hash.startsWith('#pessoa/') && $('h1').textContent.includes('Joaquim')), 'a busca pelo teclado não abriu a pessoa');
    await p.keyboard.press('Control+k'); await p.keyboard.type('Ophelia'); ok(await p.evaluate(() => /Ofélia/.test(achados.innerText)), 'Ophelia não achou Ofélia'); await p.keyboard.press('Escape'); ok(!await p.evaluate(() => caixaBusca.open), 'Esc não fechou a busca');
  }

  /* voltar fecha o papel e deixa a página de baixo como estava */
  if (await p.evaluate(() => D.papeis.length)) {
    await p.evaluate(() => { location.hash = 'papeis'; }); await p.waitForTimeout(80); await p.click('.cartao >> nth=0'); await p.waitForTimeout(80); ok(await p.evaluate(() => $('#papel').open), 'o cartão não abriu o papel'); await foto('papel');
    await p.goBack(); await p.waitForTimeout(80); ok(await p.evaluate(() => !$('#papel').open && location.hash === '#papeis'), 'voltar não fechou o papel');
  }

  /* mapa: lista e desenho dizem a mesma coisa, e os anos passam */
  await p.evaluate(() => { location.hash = 'mapa'; }); await p.waitForTimeout(150); await foto('mapa');
  ok(await p.evaluate(() => { const t = $('.tela canvas').getContext('2d'), a = t.getImageData(0, 0, t.canvas.width, t.canvas.height).data, cores = new Set(); for (let i = 0; i < a.length; i += 4003 * 4) cores.add(a[i] + ',' + a[i + 1]); return cores.size > 2; }), 'o mapa está vazio');
  if (await p.isVisible('.tocador input')) {
    const [cedo, tarde] = await p.evaluate(() => ['min', 'max'].map(q => { const e = $('.tocador input'); e.value = e[q]; e.dispatchEvent(new Event('input')); return [...Mapa.todos].filter(m => m.move && m.caixa.isConnected)[0].juntos.reduce((n, j) => n + j.g.length, 0); }));
    ok(cedo < tarde, `a linha dos anos não mudou o mapa: ${cedo} e ${tarde} pessoas`);
  }

  /* trocar o visual funciona e nada passa da tela em outros tamanhos */
  await p.evaluate(v => trocaVisual(v === 'claro' ? 'caderno' : 'claro'), visual); await p.evaluate(v => trocaVisual(v), visual);
  for (const [w, h] of [[1100, 700], [768, 1024], [360, 640], [844, 390]]) {
    await p.setViewportSize({ width: w, height: h });
    const passa = await p.evaluate(async () => { const r = [], alvo = GENTE.find(x => !x.vivo), l = [...ABAS.map(a => a[0]), ...(alvo ? ['pessoa/' + alvo.id] : [])]; for (const q of l) { await new Promise(f => { addEventListener('hashchange', () => setTimeout(f, 0), { once: true }); location.hash = q; }); if (document.documentElement.scrollWidth > innerWidth + 1) r.push(q); } return r; });
    ok(!passa.length, `${w}x${h}: passa da largura em ${passa}`);
  }
  ok(!erros.length, `erros no console: ${[...new Set(erros)].slice(0, 4).join(' | ')}`); await c.close();
}

const b = await chromium.launch({ headless: true, ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
const casos = paginas.flatMap(x => TELAS.flatMap(t => (x.nome === 'exemplo' || args.length ? ['claro', 'caderno'] : ['claro']).map(v => [x, t, v])));
try { // quatro de cada vez, para não pesar no computador
  await Promise.all([0, 1, 2, 3].map(async () => { for (let k; (k = casos.shift());) await testa(b, ...k).catch(e => falhas.push(`${k[0].nome}, ${k[1][0]}, ${k[2]}: parou: ${e.message.split('\n')[0]}`)); }));
} finally { await b.close(); fs.rmSync(tmp, { recursive: true, force: true }); }
console.log(`${feitas} conferências em ${paginas.length} site(s), na tela grande e no celular. Falhas: ${falhas.length}.`);
falhas.forEach(f => console.log(' falhou:', f));
process.exit(falhas.length ? 1 : 0);
