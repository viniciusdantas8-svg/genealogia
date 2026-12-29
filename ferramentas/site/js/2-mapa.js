/* Mapa: o contorno vai em canvas; lugares e caminhos, em SVG por cima, para ter teclado e leitor de tela.
   O mesmo desenho serve para a capa, para a ficha de uma pessoa e para a página do mapa. */
const RAD = Math.PI / 180, my = lat => -Math.log(Math.tan(Math.PI / 4 + lat * RAD / 2)) / RAD;
const entre = (a, b, v) => Math.max(a, Math.min(b, v));

/* ---------- Quem esteve onde ---------- */
/* Só conta fato da vida. Papel guardado num lugar não prova que a pessoa esteve lá, e aparece à parte */
const ONDE = new Map(D.lugares.map(l => [l.slug, { slug: l.slug, nome: l.nome, l, X: l.lon, Y: l.lat == null ? null : my(l.lat), pes: new Map(), papeis: [], buscas: [], ano: Infinity }]));
const VIAGENS = [];
for (const p of GENTE) {
  if (p.vivo) continue;
  const passos = eventosDe(p).filter(e => ONDE.has(e.lugar));
  passos.forEach((e, i) => {
    const o = ONDE.get(e.lugar); if (!o.pes.has(p.id)) o.pes.set(p.id, e.ano); o.ano = Math.min(o.ano, e.ano);
    if (i && passos[i - 1].lugar !== e.lugar && p.nivel !== 'pista') VIAGENS.push({ p, de: ONDE.get(passos[i - 1].lugar), para: o, ano: e.ano });
  });
  for (const x of p.lugares || []) { const o = ONDE.get(x), ano = p.nasc?.ano || p.morte?.ano || 0; if (o && !o.pes.has(p.id)) { o.pes.set(p.id, ano); o.ano = Math.min(o.ano, ano || Infinity); } }
}
for (const d of D.papeis) ONDE.get(d.lugar)?.papeis.push(d);
for (const b of D.buscas) ONDE.get(b.lugar)?.buscas.push(b);
const NOMAPA = [...ONDE.values()].filter(o => o.Y != null && (o.pes.size || o.papeis.length || o.buscas.length));
const km = (a, b) => { const f = Math.sin((b.l.lat - a.l.lat) * RAD / 2) ** 2 + Math.cos(a.l.lat * RAD) * Math.cos(b.l.lat * RAD) * Math.sin((b.l.lon - a.l.lon) * RAD / 2) ** 2; return 12742 * Math.asin(Math.sqrt(f)); };
const nosAnos = EVENTOS.filter(e => e.lugar && ONDE.get(e.lugar)?.Y != null).map(e => e.ano);

/* ---------- Contorno do mundo (../arvore/js/1a-geo.js) ---------- */
const contorno = (() => {
  const VAL = new Uint8Array(128); 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'.split('').forEach((c, i) => { VAL[c.charCodeAt(0)] = i; });
  const le = t => {
    let i = 0, x = 0, y = 0; const r = [];
    const n = () => { let u = 0, b, d = 0; do { b = VAL[t.charCodeAt(i++)]; u |= (b & 31) << d; d += 5; } while (b & 32); return u & 1 ? -((u + 1) >> 1) : u >> 1; };
    while (i < t.length) { x += n(); y += n(); r.push([x * GEO.passo, my(y * GEO.passo)]); }
    return r;
  };
  let cru; const prontos = new Map();
  const caminho = (linhas, passo, fecha) => {
    const P = new Path2D();
    for (const l of linhas) {
      let u = l[0], n = 1; P.moveTo(...u);
      for (let i = 1; i < l.length; i++) if (i === l.length - 1 || Math.abs(l[i][0] - u[0]) + Math.abs(l[i][1] - u[1]) > passo) { u = l[i]; P.lineTo(...u); n++; }
      if (fecha && n > 2) P.closePath();
    }
    return P;
  };
  return k => { // de longe, menos pontos: o que não se vê não precisa ser desenhado
    cru ||= { terra: GEO.terra.map(le), divisas: GEO.divisas.map(le), estados: GEO.estados.map(le) };
    const passo = k < 12 ? .09 : k < 40 ? .03 : k < 130 ? .01 : 0;
    if (!prontos.has(passo)) prontos.set(passo, { terra: caminho(cru.terra, passo, true), divisas: caminho(cru.divisas, passo), estados: caminho(cru.estados, passo) });
    return prontos.get(passo);
  };
})();

/* As cores do mapa: de noite na capa, claro nas páginas e, no visual de caderno, tinta azul com o mar feito de pauta */
const TOM = {
  noite: { mar: '#072f45', ondas: ['#0a3a53', '#072f45', '#0c4560', '#072f45'], terra: '#0f4a62', costa: '#2f7f95', divisa: '#2a6b80', estado: '#1d5a70', nome: '#6fa3b5' },
  claro: { mar: '#e3edf2', ondas: ['#d3e1e8', '#e3edf2', '#c9dae3', '#e3edf2'], terra: '#fbfcfc', costa: '#9db6c3', divisa: '#bccad2', estado: '#d9e2e7', nome: '#8499a4' },
  caderno: { mar: '#f0f5fc', ondas: ['#c4d4ee', '#f0f5fc', '#c4d4ee', '#f0f5fc'], terra: '#fff', costa: '#5676b8', divisa: '#a9b9d8', estado: '#c3cfe6', nome: '#8ba0cb', pauta: '#d3e0f2' }
};
const caderno = () => document.documentElement.dataset.visual === 'caderno';

/* Arrastar, aproximar com a roda ou com dois dedos e andar com as setas. Serve para o mapa e para a árvore.
   le(): { x, y, k }. poe(x, y, k): na hora. vai(x, y, k): com passagem suave. lim(): [k mínimo, k máximo] */
function arrastavel(caixa, { le, poe, vai, lim, comeca }) {
  const dedos = new Map(); let antes = null, andou = 0; caixa.tabIndex = 0; caixa.classList.add('move');
  const em = e => { const r = caixa.getBoundingClientRect(); return [e.clientX - r.x, e.clientY - r.y]; };
  const meio = () => { const l = [...dedos.values()], n = l.length; return { cx: l.reduce((t, q) => t + q[0], 0) / n, cy: l.reduce((t, q) => t + q[1], 0) / n, d: n > 1 ? Math.hypot(l[0][0] - l[1][0], l[0][1] - l[1][1]) : 0 }; };
  const aproxima = (f, px, py, com = poe) => { const { x, y, k } = le(), n = entre(...lim(), k * f), g = n / k; com(px - (px - x) * g, py - (py - y) * g, n); };
  caixa.addEventListener('pointerdown', e => { if (e.button) return; dedos.set(e.pointerId, em(e)); antes = meio(); andou = 0; comeca?.(); });
  caixa.addEventListener('pointermove', e => {
    if (!dedos.has(e.pointerId)) return; dedos.set(e.pointerId, em(e)); const m = meio(); andou += Math.hypot(m.cx - antes.cx, m.cy - antes.cy) + Math.abs(m.d - antes.d); if (andou < 5) return;
    if (!caixa.hasPointerCapture(e.pointerId)) { caixa.setPointerCapture(e.pointerId); caixa.classList.add('arrastando'); } dica.hidden = true;
    const { x, y, k } = le(), n = m.d && antes.d ? entre(...lim(), k * m.d / antes.d) : k, g = n / k; poe(m.cx - (antes.cx - x) * g, m.cy - (antes.cy - y) * g, n); antes = m;
  });
  const solta = e => { if (dedos.delete(e.pointerId)) antes = dedos.size ? meio() : null; if (!dedos.size) caixa.classList.remove('arrastando'); };
  caixa.addEventListener('pointerup', solta); caixa.addEventListener('pointercancel', solta);
  caixa.addEventListener('click', e => { if (andou >= 5) { e.stopPropagation(); e.preventDefault(); andou = 0; } }, true); // arrastou: não é clique
  caixa.addEventListener('wheel', e => { if (e.target.closest('.rola-sozinho')) return; e.preventDefault(); comeca?.(); aproxima(Math.exp(-entre(-120, 120, e.deltaY * (e.deltaMode ? 30 : 1)) / 260), ...em(e)); }, { passive: false });
  caixa.addEventListener('dblclick', e => { if (!e.target.closest('button,a,.ponto')) aproxima(2, ...em(e), vai); });
  caixa.addEventListener('keydown', e => {
    if (e.target.matches('input')) return; const p = { ArrowLeft: [90, 0], ArrowRight: [-90, 0], ArrowUp: [0, 90], ArrowDown: [0, -90] }[e.key], { x, y, k } = le();
    if (p) vai(x + p[0], y + p[1], k); else if (e.key === '+' || e.key === '=') aproxima(1.5, caixa.clientWidth / 2, caixa.clientHeight / 2, vai); else if (e.key === '-') aproxima(1 / 1.5, caixa.clientWidth / 2, caixa.clientHeight / 2, vai); else return; e.preventDefault();
  });
  return f => aproxima(f, caixa.clientWidth / 2, caixa.clientHeight / 2, vai);
}

class Mapa {
  /* move: arrasta e aproxima. aoAbrir(lugares): o que fazer ao clicar num ponto. noite: o mapa escuro da capa */
  constructor(caixa, { move = false, aoAbrir, noite = false, rotulos = 40 } = {}) {
    Object.assign(this, { caixa, move, aoAbrir, noite, rotulos, k: 8, x: 0, y: 0, ate: Infinity, so: null, ramos: null }); Mapa.todos.add(this); if (noite) caixa.classList.add('noite');
    this.tela = h('canvas', { 'aria-hidden': 'true' });
    this.arcos = s('g'); this.pontos = s('g');
    this.svg = s('svg', { role: 'group', 'aria-label': 'Mapa dos lugares da família' }, this.arcos, this.pontos);
    caixa.classList.add('mapa'); caixa.append(this.tela, this.svg);
    this.olho = new ResizeObserver(() => this.mede()); this.olho.observe(caixa);
    if (move) this.liga();
  }
  mede() {
    if (!this.caixa.isConnected) { this.olho.disconnect(); Mapa.todos.delete(this); return; }
    const w = this.caixa.clientWidth, a = this.caixa.clientHeight; if (!w || !a || (w === this.w && a === this.a)) return;
    const cx = this.w ? (this.w / 2 - this.x) / this.k : null, cy = this.w ? (this.a / 2 - this.y) / this.k : null, d = Math.min(2, devicePixelRatio || 1);
    this.w = w; this.a = a; this.tela.width = w * d; this.tela.height = a * d; this.svg.setAttribute('viewBox', `0 0 ${w} ${a}`);
    if (this.quadro && (!this.tocado || cx == null)) this.cabe(...this.quadro, 0); else if (cx != null) { this.x = w / 2 - cx * this.k; this.y = a / 2 - cy * this.k; this.pinta(); }
  }
  /* Enquadra os lugares. folga: [cima, direita, baixo, esquerda] em pontos da tela, ou uma conta que devolve isso */
  cabe(lugares, folga = [40, 40, 40, 40], kMax = 60, ms = 600) {
    this.quadro = [lugares, folga, kMax]; if (!this.w) return; if (typeof folga === 'function') folga = folga(this.w, this.a);
    const l = lugares.filter(o => o.Y != null), X = l.length ? l.map(o => o.X) : [-74, -34], Y = l.length ? l.map(o => o.Y) : [my(6), my(-34)];
    const [x0, x1, y0, y1] = [Math.min(...X), Math.max(...X), Math.min(...Y), Math.max(...Y)], [c, d, b, e] = folga, w = Math.max(80, this.w - e - d), a = Math.max(80, this.a - c - b);
    const k = Math.min(kMax, w / Math.max(.02, x1 - x0), a / Math.max(.02, y1 - y0));
    this.vai(e + w / 2 - (x0 + x1) / 2 * k, c + a / 2 - (y0 + y1) / 2 * k, k, ms);
  }
  vai(x, y, k, ms = 500) {
    cancelAnimationFrame(this.voo); if (!ms || calmo()) { Object.assign(this, { x, y, k }); this.pinta(); return; }
    const A = { cx: (this.w / 2 - this.x) / this.k, cy: (this.a / 2 - this.y) / this.k, k: this.k }, B = { cx: (this.w / 2 - x) / k, cy: (this.a / 2 - y) / k }, t0 = performance.now();
    const passo = t => {
      const e = entre(0, 1, (t - t0) / ms), u = e < .5 ? 4 * e ** 3 : 1 - (2 - 2 * e) ** 3 / 2, z = A.k * (k / A.k) ** u, f = Math.abs(k - A.k) < 1e-6 ? u : (1 / A.k - 1 / z) / (1 / A.k - 1 / k);
      this.k = z; this.x = this.w / 2 - (A.cx + (B.cx - A.cx) * f) * z; this.y = this.a / 2 - (A.cy + (B.cy - A.cy) * f) * z;
      this.pinta(e < 1); if (e < 1) this.voo = requestAnimationFrame(passo);
    };
    this.voo = requestAnimationFrame(passo);
  }
  perto(f, px = this.w / 2, py = this.a / 2, ms = 260) { const k = entre(this.w / 360, 900, this.k * f), g = k / this.k; this.tocado = true; this.vai(px - (px - this.x) * g, py - (py - this.y) * g, k, ms); }

  pinta(andando = false) {
    const { tela, w, a, x, y, k } = this; if (!w) return;
    const c = tela.getContext('2d'), d = tela.width / w, g = contorno(andando ? k / 4 : k), T = this.tom = TOM[caderno() ? 'caderno' : this.noite ? 'noite' : 'claro'];
    c.setTransform(d, 0, 0, d, 0, 0); c.fillStyle = T.mar; c.fillRect(0, 0, w, a);
    if (T.pauta) { c.strokeStyle = T.pauta; c.lineWidth = 1; c.beginPath(); for (let v = 31.5; v < a; v += 32) { c.moveTo(0, v); c.lineTo(w, v); } c.stroke(); }
    c.save(); c.translate(x, y); c.scale(k, k); c.lineJoin = c.lineCap = 'round';
    const passa = (cor, l) => { c.strokeStyle = cor; c.lineWidth = l / k; c.stroke(g.terra); };
    if (!andando) [17, 15, 9, 7].forEach((l, i) => passa(T.ondas[i], l)); // ondas na costa, como em mapa gravado
    c.fillStyle = T.terra; c.fill(g.terra, 'evenodd'); c.lineWidth = 1 / k;
    c.setLineDash([5 / k, 3.5 / k]); c.strokeStyle = T.divisa; c.stroke(g.divisas);
    if (k > 7) { c.setLineDash([2.5 / k, 3 / k]); c.strokeStyle = T.estado; c.stroke(g.estados); }
    c.setLineDash([]); passa(T.costa, 1.1); c.restore();
    if (!andando) this.nomesDoMundo(c);
    this.marca(andando);
  }
  nomesDoMundo(c) {
    const { x, y, k, w, a } = this; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = this.tom.nome;
    const usados = NOMAPA.map(o => [o.X * k + x, o.Y * k + y]);
    for (const [nome, lon, lat, peso] of [...GEO.nomes].sort((p, q) => p[3] - q[3])) {
      if (peso ? k < [0, 5, 12, 26][peso] || (nome === 'Brasil' && k > 16) : k < 22) continue;
      const X = lon * k + x, Y = my(lat) * k + y, l = nome.length * 4; if (X < l || X > w - l || Y < 14 || Y > a - 14) continue;
      if (usados.some(([u, v]) => Math.abs(u - X) < l + 46 && Math.abs(v - Y) < 22)) continue;
      usados.push([X, Y]); c.font = `${caderno() ? 'italic ' : ''}${peso ? 13.5 : 12.5}px ${getComputedStyle(document.body).fontFamily}`; c.fillText(nome, X, Y);
    }
  }

  /* ---------- Lugares, nomes e caminhos ---------- */
  gente(o) { return [...o.pes].filter(([id, ano]) => ano <= this.ate && this.vale(PES.get(id))).map(([id]) => PES.get(id)); }
  vale(p) { return (!this.so || this.so.has(p.id)) && (!this.ramos || this.ramos.has(ramo(p))); }
  marca(andando) {
    const { x, y, k, w, a } = this, em = o => [o.X * k + x, o.Y * k + y];
    if (!andando || !this.juntos) { // perto demais um do outro na tela? Viram um ponto só
      const vivos = NOMAPA.map(o => ({ o, g: this.gente(o) })).filter(q => q.g.length || (this.ate === Infinity && !this.so && !this.ramos)).sort((p, q) => q.g.length - p.g.length || q.o.papeis.length - p.o.papeis.length);
      this.juntos = []; const casa = new Map();
      for (const { o, g } of vivos) {
        const [X, Y] = em(o), perto = this.juntos.find(j => { const [u, v] = em(j.o); return Math.hypot(u - X, v - Y) < (j.g.length ? 17 : 11) + (g.length ? 5 : 1); });
        if (perto) { perto.l.push(o); g.forEach(p => perto.g.includes(p) || perto.g.push(p)); casa.set(o, perto); } else { const j = { o, l: [o], g: [...g] }; this.juntos.push(j); casa.set(o, j); }
      }
      this.desenha(casa);
    }
    for (const j of this.juntos) { const [X, Y] = em(j.o); j.el.setAttribute('transform', `translate(${X.toFixed(1)} ${Y.toFixed(1)})`); j.at = [X, Y]; }
    if (!andando) this.rotula(w, a);
    for (const v of this.vias) {
      const [x0, y0] = v.de.at, [x1, y1] = v.para.at, dx = x1 - x0, dy = y1 - y0, L = Math.hypot(dx, dy) || 1, f = (.16 + .07 * v.n) * (dx < 0 || (!dx && dy < 0) ? 1 : -1);
      v.el.setAttribute('d', `M${x0.toFixed(1)} ${y0.toFixed(1)}Q${((x0 + x1) / 2 + dy * -f).toFixed(1)} ${((y0 + y1) / 2 + dx * f).toFixed(1)} ${x1.toFixed(1)} ${y1.toFixed(1)}`);
      for (const [n, val] of [['x1', x0], ['y1', y0], ['x2', x1], ['y2', y1]]) v.tom.setAttribute(n, val.toFixed(1)); v.el.style.display = L < 26 ? 'none' : '';
    }
  }
  desenha(casa) {
    const novos = new Set(this.juntos.map(j => j.l.map(o => o.slug).join())), antes = this.vistos || new Set(); this.vistos = novos;
    this.pontos.replaceChildren(...this.juntos.map(j => {
      const n = j.g.length, r = j.r = n ? Math.min(20, 5 + 2.6 * Math.sqrt(n)) : 4.5, partes = [0, 4, 5, 6, 7].map(t => [t, j.g.filter(p => ramo(p) === t).length]).filter(q => q[1]);
      const nome = j.l[0].nome + (j.l.length > 1 ? ` e mais ${j.l.length - 1}` : ''), aprox = j.l.every(o => o.l.aprox); let soma = 0;
      const bolo = partes.length > 1 ? partes.map(([t, q]) => { const A = soma / n * 2 * Math.PI, B = (soma += q) / n * 2 * Math.PI, P = u => `${(Math.sin(u) * r).toFixed(2)} ${(-Math.cos(u) * r).toFixed(2)}`; return s('path', { class: 't' + t, d: `M0 0L${P(A)}A${r} ${r} 0 ${B - A > Math.PI ? 1 : 0} 1 ${P(B)}Z` }); }) : [s('circle', { r, class: n ? 't' + partes[0][0] : 'so-papel' })];
      const g = s('g', { class: `ponto${aprox ? ' aprox' : ''}${antes.has(j.l.map(o => o.slug).join()) ? '' : ' nasce'}` }, s('circle', { r: Math.max(14, r + 5), class: 'alvo' }), s('circle', { r: r + 2, class: 'borda' }), s('g', { class: 'bolo' }, ...bolo), n > 2 && r > 10 ? s('text', { class: 'n', 'text-anchor': 'middle', y: 4.2 }, String(n)) : null, s('text', { class: 'nome' }, nome));
      if (this.aoAbrir) { g.setAttribute('tabindex', '0'); g.setAttribute('role', 'button'); g.setAttribute('aria-label', `${nome}: ${n ? conta(n, 'pessoa', 'pessoas') : 'só papéis ou buscas'}`); const abre = () => { dica.hidden = true; this.aoAbrir(j.l, this); }; g.addEventListener('click', abre); g.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); abre(); } }); }
      j.nome = nome; j.el = comDica(g, () => dicaLugar(j)); return g;
    }));
    const quantos = new Map(); this.vias = [];
    const tons = s('defs');
    for (const v of VIAGENS) {
      const de = casa.get(v.de), para = casa.get(v.para); if (!de || !para || de === para || v.ano > this.ate || !this.vale(v.p)) continue;
      const chave = [de.o.slug, para.o.slug].join('>'), n = quantos.get(chave) || 0, id = `via${this.n ||= Mapa.n++}-${this.vias.length}`; quantos.set(chave, n + 1); if (n > 5) continue;
      const tom = s('linearGradient', { id, gradientUnits: 'userSpaceOnUse', class: 't' + ramo(v.p) }, s('stop', { offset: 0, class: 'ini' }), s('stop', { offset: 1, class: 'fim' }));
      const ch = v.p.id + chave, el = s('path', { class: `via${this.jaVias?.has(ch) ? '' : ' corre'}${this.acesa === v ? ' acesa' : ''}`, pathLength: 1, stroke: `url(#${id})` });
      tons.append(tom); this.vias.push({ de, para, n, el: comDica(el, () => [h('b', nomeDe(v.p)), h('span', `De ${v.de.nome} para ${v.para.nome}`), h('span', `Já está lá em ${v.ano}`)]), tom, ch });
    }
    this.jaVias = new Set(this.vias.map(v => v.ch)); this.arcos.replaceChildren(tons, ...this.vias.map(v => v.el));
  }
  /* Nome só onde cabe, em volta do ponto. O resto aparece ao passar o mouse e na lista */
  rotula(w, a) {
    const cheio = this.juntos.map(j => [j.at[0] - j.r - 2, j.at[1] - j.r - 2, j.at[0] + j.r + 2, j.at[1] + j.r + 2]); let n = 0;
    for (const j of this.juntos) {
      const t = j.el.lastChild, l = t.textContent.length * 7.6 + 4, [X, Y] = j.at, r = j.r + 6;
      const lado = n < this.rotulos && [[r, 5, 'start'], [-r, 5, 'end'], [0, -r - 1, 'middle'], [0, r + 12, 'middle'], [r - 3, 4 - r, 'start'], [3 - r, 4 - r, 'end'], [r - 3, r + 7, 'start'], [3 - r, r + 7, 'end']].find(([dx, dy, an]) => {
        const e = X + dx - (an === 'end' ? l : an === 'middle' ? l / 2 : 0), b = [e, Y + dy - 13, e + l, Y + dy + 4];
        return e > 4 && e + l < w - 4 && b[1] > 2 && b[3] < a - 2 && !cheio.some(c => c[0] < b[2] && c[2] > b[0] && c[1] < b[3] && c[3] > b[1]) && cheio.push(b);
      });
      t.style.display = lado ? '' : 'none'; if (lado) { t.setAttribute('x', lado[0]); t.setAttribute('y', lado[1]); t.setAttribute('text-anchor', lado[2]); n++; }
    }
  }

  /* ---------- Mouse, toque e teclado ---------- */
  liga() {
    this.caixa.setAttribute('aria-label', 'Mapa. Setas para andar, mais e menos para aproximar.');
    arrastavel(this.caixa, { le: () => ({ x: this.x, y: this.y, k: this.k }), lim: () => [this.w / 360, 900], comeca: () => cancelAnimationFrame(this.voo), poe: (x, y, k) => { Object.assign(this, { x, y, k, tocado: true }); this.anda(); }, vai: (x, y, k) => { this.tocado = true; this.vai(x, y, k, 200); } });
  }
  anda() { if (!this.pedido) this.pedido = requestAnimationFrame(() => { this.pedido = 0; this.pinta(true); }); clearTimeout(this.para); this.para = setTimeout(() => this.pinta(), 130); }

  /* Os anos passam: cada lugar aparece quando a família chega nele. aoAndar(ano) avisa quem quiser mostrar o ano */
  toca(aoAndar, ms = 7000, de = Math.min(...nosAnos)) {
    clearInterval(this.relogio); const fim = Math.max(...nosAnos), anos = [...new Set([de, ...nosAnos.filter(n => n >= de)])].sort((p, q) => p - q);
    const chega = ano => { this.ate = ano >= fim ? Infinity : ano; this.juntos = null; this.marca(); aoAndar?.(ano, ano >= fim); };
    if (!nosAnos.length || calmo()) { chega(fim); return; }
    const t0 = performance.now(); let ultimo = -1; chega(de);
    this.relogio = setInterval(() => {
      const ano = Math.min(fim, Math.round(de + (fim - de) * (performance.now() - t0) / ms)), i = anos.findLastIndex(n => n <= ano);
      if (!this.caixa.isConnected) { clearInterval(this.relogio); return; }
      if (i !== ultimo) { ultimo = i; chega(ano); } else aoAndar?.(ano, false);
      if (ano >= fim) { clearInterval(this.relogio); this.relogio = 0; if (this.ate !== Infinity) chega(fim); }
    }, 60);
  }
  parar() { clearInterval(this.relogio); this.relogio = 0; }
}
Mapa.n = 1; Mapa.todos = new Set();
function dicaLugar(j) {
  if (j.l.length > 1) return [h('b', j.nome), h('span', lista(j.l.slice(0, 5).map(o => o.nome)) + (j.l.length > 5 ? '…' : '')), h('span', conta(j.g.length, 'pessoa', 'pessoas'))];
  const o = j.o, p = o.papeis.length, b = o.buscas.length;
  return [h('b', [o.nome, o.l.regiao !== o.nome && o.l.regiao].filter(Boolean).join(', ')), h('span', j.g.length ? `${lista(j.g.slice(0, 4).map(nomeDe))}${j.g.length > 4 ? ` e mais ${j.g.length - 4}` : ''}` : 'Ninguém da família ainda, só papel ou busca'), (p || b) && h('span', lista([p && conta(p, 'papel', 'papéis'), b && conta(b, 'busca', 'buscas')].filter(Boolean))), o.l.aprox && h('span', 'Ponto aproximado')].filter(Boolean);
}
