// Saving and loading products. A saved product is only its action log (rule L1):
// loading replays every action through the engine, so a file cannot smuggle in a
// state the rules forbid.
import { replay, RuleError } from './engine.js';

export const FORMAT = 'xscale-pm';
export const VERSION = 1;

export function serialize(state) {
  return JSON.stringify({ format: FORMAT, version: VERSION, suckage: state.product.suckage, log: state.log }, null, 2);
}

export function parse(textOrObject) {
  let data = textOrObject;
  if (typeof data === 'string') {
    try {
      data = JSON.parse(data);
    } catch {
      throw new RuleError('L1', 'this file is not JSON');
    }
  }
  if (!data || data.format !== FORMAT) throw new RuleError('L1', 'this is not an XSCALE product file');
  if (data.version !== VERSION) throw new RuleError('L1', `unsupported file version ${data.version}`);
  return replay(data.log);
}

/** A library of products kept in any Storage-like object (localStorage in the browser). */
export class Library {
  constructor(storage, key = 'xscale-pm') {
    this.storage = storage;
    this.key = key;
  }
  #read() {
    try {
      const raw = this.storage.getItem(this.key);
      const data = raw ? JSON.parse(raw) : null;
      return data && typeof data.products === 'object' ? data : { current: null, products: {} };
    } catch {
      return { current: null, products: {} };
    }
  }
  #write(data) {
    try {
      this.storage.setItem(this.key, JSON.stringify(data));
    } catch {
      // Storage full or refused: the product stays in memory; Export still saves it.
    }
  }
  list() {
    const d = this.#read();
    return Object.entries(d.products).map(([id, p]) => ({ id, suckage: p.suckage }));
  }
  currentId() {
    return this.#read().current;
  }
  load(id) {
    const d = this.#read();
    const p = d.products[id];
    return p ? parse(p) : null;
  }
  save(id, state) {
    const d = this.#read();
    d.products[id] = JSON.parse(serialize(state));
    d.current = id;
    this.#write(d);
  }
  select(id) {
    const d = this.#read();
    if (d.products[id]) {
      d.current = id;
      this.#write(d);
    }
  }
  remove(id) {
    const d = this.#read();
    delete d.products[id];
    if (d.current === id) d.current = Object.keys(d.products)[0] ?? null;
    this.#write(d);
  }
}
