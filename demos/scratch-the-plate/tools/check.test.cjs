const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const file = name => fs.readFileSync(path.join(__dirname, '..', name), 'utf8');
const html = file('index.html');
const json = file('plates.json');
const [reference, ...plates] = JSON.parse(json);
const N = 64, S = 192, size = S * S;
const start = html.indexOf('function read(');
const end = html.indexOf('function decode(');
assert.ok(start >= 0 && start < end);

test('hosted and single-file builds have identical code and plate data', () => {
  const loader = "fetch('plates.json').then(r=>r.json())";
  assert.equal(html.split(loader).length, 2);
  const inline = 'Promise.resolve(' + json.replaceAll('</', '<\\/') + ')';
  assert.equal(file('standalone.html'), html.replace(loader, () => inline));
  new vm.Script(html.split('<script>')[1].split('</script>')[0]);
});

test('every tile ignores destroyed cells and goes silent if wholly erased', () => {
  assert.equal(plates.length, 3);
  assert.equal(reference.v.length, 9);
  for (const plate of plates) {
    const bytes = Buffer.from(plate.f, 'base64');
    assert.equal(bytes.length, size * 2);
    assert.equal(plate.pos.length, 9);
    const F = Float32Array.from({length: size}, (_, i) => bytes.readInt16LE(2 * i) / 32767);
    const M = new Uint8Array(size).fill(1);
    const read = new Function('N', 'S', 'F', 'M', html.slice(start, end) + '\nreturn read;')(N, S, F, M);
    const readAll = () => plate.pos.map(([row, column]) => Array.from(read(row, column)));
    const scores = readAll().map((wave, i) =>
      Math.abs(wave.reduce((sum, x, j) => sum + x * reference.v[i][j], 0)));
    assert.equal(+(scores.reduce((a, b) => a + b, 0) / 9).toFixed(4), plate.mean_match[0]);
    for (let i = 0; i < size; i++) M[i] = (i * 37 % 101) < 10 ? 1 : 0;
    const before = readAll();
    assert.ok(before.flat().every(Number.isFinite));
    for (let i = 0; i < size; i++) if (!M[i]) F[i] = NaN;
    assert.deepEqual(readAll(), before);
    M.fill(0);
    assert.ok(readAll().flat().every(x => x === 0));
  }
});
