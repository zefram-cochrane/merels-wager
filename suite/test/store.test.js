import { test } from 'node:test';
import assert from 'node:assert/strict';
import { serialize, parse, Library } from '../src/store.js';
import { build, stamp, committed } from './helpers.js';

class MemoryStorage {
  #m = new Map();
  getItem(k) { return this.#m.has(k) ? this.#m.get(k) : null; }
  setItem(k, v) { this.#m.set(k, String(v)); }
}

test('L1 a saved product round-trips through its log', () => {
  const s = build(committed());
  assert.deepEqual(parse(serialize(s)), s);
});

test('L1 files that are not products, or that break a rule, are refused whole', () => {
  assert.throws(() => parse('{nope'), { rule: 'L1' });
  assert.throws(() => parse('{"format":"other"}'), { rule: 'L1' });
  assert.throws(() => parse({ format: 'xscale-pm', version: 99, log: [] }), { rule: 'L1' });
  const log = stamp(committed());
  // Tamper: pretend a Gold feature was pulled.
  const tampered = [...log, { at: 1e9, type: 'pullFeature', featureId: 'F3' }];
  assert.throws(() => parse({ format: 'xscale-pm', version: 1, log: tampered }), { rule: 'D1' });
  // Tamper: an action that skips the breadth-first canvas.
  const skip = [log[0], { at: 2, type: 'fillCell', epicId: 'E1', row: 'what', text: 'Surge pricing' }];
  assert.throws(() => parse({ format: 'xscale-pm', version: 1, log: skip }), { rule: 'C4' });
});

test('the library keeps several products and survives corrupt storage', () => {
  const mem = new MemoryStorage();
  const lib = new Library(mem);
  assert.deepEqual(lib.list(), []);
  const s = build(committed());
  lib.save('p1', s);
  lib.save('p2', build([{ type: 'create', suckage: 'Hospital waits suck' }]));
  assert.deepEqual(lib.list().map((p) => p.suckage), ['Taxis suck', 'Hospital waits suck']);
  assert.equal(lib.currentId(), 'p2');
  assert.deepEqual(lib.load('p1'), s);
  lib.remove('p2');
  assert.equal(lib.currentId(), 'p1');
  mem.setItem('xscale-pm', 'garbage{');
  assert.deepEqual(lib.list(), []);
});
