// A página pode mostrar só o lado do pai ou só o lado da mãe. Aqui se confere o recorte dos dados.
//   node --test testes/testa_recorte.mjs      (não precisa de navegador)
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

const fonte = fs.readFileSync(new URL('../js/1-base.js', import.meta.url), 'utf8');
const { recorta, doIrmao } = new Function(fonte.slice(fonte.indexOf('function recorta'), fonte.indexOf('const D = RECORTE')) + '; return { recorta, doIrmao };')();

/* Família inventada. Rita (1) é filha de Bento Jatobá (2) e Joana Imbuia (3). */
const dados = () => ({
  familia: { titulo: 'Família Jatobá e Imbuia', ramos: { 4: { nome: 'Jatobá' } }, fora: [13, 9], nomes_curtos: { 14: 'Vô Tião', 8: 'Zeca' } },
  pessoas: [
    { pos: 1, nome: 'Rita Imbuia Jatobá', sexo: 'F', vivo: true, irmaos: [
      { nome: 'Caio Imbuia Jatobá', sexo: 'M', vivo: true },
      { nome: 'Lia Peroba Jatobá', sexo: 'F', vivo: true, lado: 'pai', par: 'Dora Peroba' },
      { nome: 'Davi Imbuia Cedro', sexo: 'M', vivo: true, lado: 'mae', par: 'Hugo Cedro', outro_lado: [
        { pos: 2, nome: 'Hugo Cedro', sexo: 'M', vivo: true }, { pos: 4, nome: 'Abel Cedro', sexo: 'M', vivo: false, anos: '1925 a 1990', nota: 'Era ferreiro.' },
        { pos: 5, nome: 'Rute Peroba', sexo: 'F', vivo: true }, { pos: 6, nome: 'Não entra: é do lado em comum', vivo: false }] }] },
    { pos: 2, nome: 'Bento Jatobá', sexo: 'M', pares: [{ nome: 'Dora Peroba', sexo: 'F' }], passo: { filho_pos: 1 } },
    { pos: 3, nome: 'Joana Imbuia', sexo: 'F', passo: { filho_pos: 1 }, pares: [{ nome: 'Hugo Cedro', sexo: 'M', vivo: true, nivel: 'certo' }] },
    { pos: 4, nome: 'Zeca Jatobá', sexo: 'M', passo: { filho_pos: 2 } },
    { pos: 6, nome: 'Raul Imbuia', sexo: 'M', passo: { filho_pos: 3 } },
    { pos: 7, nome: 'Serafina Curió Imbuia', sexo: 'F', passo: { filho_pos: 3 } },
    { pos: 14, nome: 'Sebastião Curió', sexo: 'M', passo: { filho_pos: 7 } },
    { pos: 15, nome: 'Ana Angico', sexo: 'F', passo: { filho_pos: 7 } },
    { pos: 28, nome: 'Tomé Curió', sexo: 'M', passo: { filho_pos: 14 } }],
  documentos: [
    { slug: 'casamento-bento-joana', papeis: [{ pos: 2, papel: 'noivo' }, { pos: 3, papel: 'noiva' }] },
    { slug: 'batismo-zeca', papeis: [{ pos: 4, papel: 'batizado' }] },
    { slug: 'batismo-serafina', papeis: [{ pos: 7, papel: 'batizada' }, { pos: 14, papel: 'pai' }] },
    { slug: 'jornal-oficina', papeis: [] }],
  historias: [
    { slug: 'a-oficina', liga: [14], quem: [[14, 'o dono'], [4, 'o freguês']], blocos: [{ t: 'p', x: ['Saiu no [[jornal-oficina|jornal]].'] }] },
    { slug: 'a-roca', liga: [4], quem: [[4, 'o lavrador']], blocos: [] },
    { slug: 'o-casamento', liga: [2, 3], quem: [], blocos: [] }],
  descartados: [{ nome: 'Outro Tomé Curió', docs: ['batismo-serafina'] }, { nome: 'Outro Zeca', docs: ['batismo-zeca'] }, { nome: 'Sem papel', docs: [] }],
  lugares: [], fotos: {}
});
const nomes = r => Object.fromEntries(r.pessoas.map(p => [p.pos, p.nome]));

test('lado da mãe: ela vira a posição 1 e os de cima sobem junto', () => {
  const r = recorta(dados(), 3);
  assert.deepEqual(nomes(r), { 1: 'Joana Imbuia', 2: 'Raul Imbuia', 3: 'Serafina Curió Imbuia', 6: 'Sebastião Curió', 7: 'Ana Angico', 12: 'Tomé Curió' });
  assert.deepEqual(r.pessoas.filter(p => p.pos > 1).map(p => [p.pos, p.passo.filho_pos]), [[2, 1], [3, 1], [6, 3], [7, 3], [12, 6]]);
  assert.equal(r.pessoas[0].passo, undefined);
});

test('do outro lado só sobra o nome de com quem ela teve os filhos', () => {
  const t = JSON.stringify(recorta(dados(), 3));
  for (const n of ['Zeca', 'Lia Peroba', 'Dora Peroba', 'a-roca', 'batismo-zeca']) assert.ok(!t.includes(n), n);
});

test('os filhos: os dela, com quem teve cada um', () => {
  const f = recorta(dados(), 3).pessoas[0].filhos;
  assert.deepEqual(f.map(x => [x.nome, x.par]), [['Rita Imbuia Jatobá', 'Bento Jatobá'], ['Caio Imbuia Jatobá', 'Bento Jatobá'], ['Davi Imbuia Cedro', 'Hugo Cedro']]);
  const p = recorta(dados(), 2).pessoas[0];
  assert.deepEqual(p.filhos.map(x => [x.nome, x.par]), [['Rita Imbuia Jatobá', 'Joana Imbuia'], ['Caio Imbuia Jatobá', 'Joana Imbuia'], ['Lia Peroba Jatobá', 'Dora Peroba']]);
  assert.equal(p.pares, undefined);
});

test('papéis: só os do lado, com as posições novas, mais os que as histórias citam', () => {
  const r = recorta(dados(), 3);
  assert.deepEqual(r.documentos.map(d => d.slug), ['casamento-bento-joana', 'batismo-serafina', 'jornal-oficina']);
  assert.deepEqual(r.documentos[0].papeis, [{ pos: 1, papel: 'noiva' }]);
  assert.deepEqual(r.documentos[1].papeis, [{ pos: 3, papel: 'batizada' }, { pos: 6, papel: 'pai' }]);
  assert.deepEqual(r.descartados.map(x => x.nome), ['Outro Tomé Curió']);
});

test('histórias: ficam as que têm alguém do lado', () => {
  const r = recorta(dados(), 3);
  assert.deepEqual(r.historias.map(h => h.slug), ['a-oficina', 'o-casamento']);
  assert.deepEqual(r.historias[0].liga, [6]);
  assert.deepEqual(r.historias[0].quem, [[6, 'o dono']]);
  assert.deepEqual(r.historias[1].liga, [1]);
  assert.deepEqual(recorta(dados(), 2).historias.map(h => h.slug), ['a-oficina', 'a-roca', 'o-casamento']);
});

test('título, ramos, nomes curtos e posições de fora', () => {
  const r = recorta(dados(), 3).familia;
  assert.equal(r.titulo, 'Família Jatobá e Imbuia: lado da mãe');
  assert.deepEqual(r.ramos, { 6: { nome: 'Curió' }, 7: { nome: 'Angico' } });
  assert.deepEqual(r.nomes_curtos, { 6: 'Vô Tião' });
  assert.deepEqual(r.fora, [5]);
  const d = dados(); d.familia.lados = { pai: 'Família Jatobá', mae: 'Família Imbuia' };
  assert.equal(recorta(d, 3).familia.titulo, 'Família Imbuia');
  assert.equal(recorta(d, 2).familia.titulo, 'Família Jatobá');
  assert.deepEqual(recorta(d, 2).familia.ramos, {}); // os bisavós do lado do pai ainda não são conhecidos
});

test('os dados inteiros não são mexidos', () => {
  const d = dados(), antes = JSON.stringify(d); recorta(d, 3); recorta(d, 2);
  assert.equal(JSON.stringify(d), antes);
});

test('família de um meio-irmão: ele embaixo, o lado em comum como estava e o outro lado dele', () => {
  const r = doIrmao(dados(), 2);
  assert.deepEqual(nomes(r), { 1: 'Davi Imbuia Cedro', 2: 'Hugo Cedro', 3: 'Joana Imbuia', 4: 'Abel Cedro', 5: 'Rute Peroba', 6: 'Raul Imbuia', 7: 'Serafina Curió Imbuia', 14: 'Sebastião Curió', 15: 'Ana Angico', 28: 'Tomé Curió' });
  const abel = r.pessoas.find(p => p.pos === 4);
  assert.equal(abel.passo.filho_pos, 2); assert.equal(abel.nivel, 'familia'); assert.deepEqual(abel.historia, ['Era ferreiro.']);
  assert.deepEqual(r.pessoas.find(p => p.pos === 5), { pos: 5, nome: 'Rute Peroba', sexo: 'F', vivo: true, nivel: 'certo' });
  assert.equal(r.familia.titulo, 'Família de Davi Imbuia Cedro');
  assert.deepEqual(r.familia.ramos, { 4: { nome: 'Cedro' }, 5: { nome: 'Peroba' } });
  assert.deepEqual(r.familia.fora, [13]); assert.deepEqual(r.familia.nomes_curtos, { 14: 'Vô Tião' });
});

test('família de um meio-irmão: os irmãos dele, e nada do lado que não é dele', () => {
  const r = doIrmao(dados(), 2);
  assert.deepEqual(r.pessoas[0].irmaos.map(x => [x.nome, x.lado, x.par]), [['Rita Imbuia Jatobá', 'mae', 'Bento Jatobá'], ['Caio Imbuia Jatobá', 'mae', 'Bento Jatobá']]);
  assert.deepEqual(r.documentos.map(d => [d.slug, d.papeis.map(x => x.pos)]), [['casamento-bento-joana', [3]], ['batismo-serafina', [7, 14]], ['jornal-oficina', []]]);
  assert.deepEqual(r.historias.map(h => h.slug), ['a-oficina', 'o-casamento']);
  const t = JSON.stringify(r); for (const n of ['Zeca', 'Lia Peroba', 'Dora Peroba', 'a-roca', 'batismo-zeca', 'Não entra']) assert.ok(!t.includes(n), n);
});

test('família de um meio-irmão: o pai dele não aparece duas vezes, e o outro casamento da mãe vira par', () => {
  const r = doIrmao(dados(), 2);
  assert.deepEqual(r.pessoas.find(p => p.pos === 3).pares.map(x => x.nome), ['Bento Jatobá']);
});
