import { test } from 'node:test';
import assert from 'node:assert/strict';
import { analysis } from '../src/engine.js';
import { build, act, refused, created, canvasFilled } from './helpers.js';

test('C1 a product needs its suckage', () => {
  assert.throws(() => build([{ type: 'create', suckage: '  ' }]), { rule: 'C1' });
  const s = build(created());
  assert.equal(s.product.suckage, 'Taxis suck');
  refused(s, { type: 'setSuckage', text: '' }, 'C1');
});

test('C2 default columns are the five pirate metrics, one epic each', () => {
  const s = build([{ type: 'create', suckage: 'Taxis suck' }]);
  assert.deepEqual(
    Object.values(s.epics).map((e) => e.metric),
    ['Acquisition', 'Activation', 'Retention', 'Referral', 'Return'],
  );
  assert.throws(() => build([{ type: 'create', suckage: 'x', metrics: [] }]), { rule: 'C2' });
  assert.throws(() => build([{ type: 'create', suckage: 'x', metrics: ['A', ' '] }]), { rule: 'C2' });
});

test('C3 rows are why, who, how, what only', () => {
  refused(build(created()), { type: 'fillCell', epicId: 'E1', row: 'when', text: 'x' }, 'C3');
});

test('C4 breadth-first: no Who until every open epic has its Why', () => {
  let s = build(created());
  s = act(s, { type: 'fillCell', epicId: 'E1', row: 'why', text: 'Undersupply' });
  refused(s, { type: 'fillCell', epicId: 'E1', row: 'who', text: 'Drivers' }, 'C4');
  s = act(s, { type: 'fillCell', epicId: 'E2', row: 'why', text: 'Waiting' });
  s = act(s, { type: 'fillCell', epicId: 'E1', row: 'who', text: 'Drivers' });
  refused(s, { type: 'fillCell', epicId: 'E1', row: 'how', text: 'x' }, 'C4');
  refused(s, { type: 'fillCell', epicId: 'E1', row: 'what', text: 'x' }, 'C4');
});

test('C4 an eliminated epic does not hold the row back', () => {
  let s = build(created());
  s = act(s, { type: 'fillCell', epicId: 'E1', row: 'why', text: 'Undersupply' });
  s = act(s, { type: 'eliminate', kind: 'epic', id: 'E2', reason: 'Activation does not suck' });
  s = act(s, { type: 'fillCell', epicId: 'E1', row: 'who', text: 'Drivers' });
  assert.equal(s.epics.E1.cells.who, 'Drivers');
});

test('C5 cells cannot be blank and are frozen once the epic leaves the canvas', () => {
  let s = build(created());
  refused(s, { type: 'fillCell', epicId: 'E1', row: 'why', text: ' ' }, 'C5');
  s = build([...canvasFilled(), { type: 'advanceEpic', epicId: 'E1' }]);
  refused(s, { type: 'fillCell', epicId: 'E1', row: 'why', text: 'new' }, 'C5');
  s = act(s, { type: 'fillCell', epicId: 'E2', row: 'why', text: 'Long waits' });
  assert.equal(s.epics.E2.cells.why, 'Long waits');
});

test('C6 canvas completeness is reported', () => {
  assert.equal(analysis(build(created())).canvasComplete, false);
  assert.equal(analysis(build(canvasFilled())).canvasComplete, true);
});

test('unknown epics and actions are refused', () => {
  const s = build(created());
  refused(s, { type: 'fillCell', epicId: 'E9', row: 'why', text: 'x' }, 'L1');
  refused(s, { type: 'teleport' }, 'L1');
  assert.throws(() => build([{ type: 'fillCell', epicId: 'E1', row: 'why', text: 'x' }]), { rule: 'L1' });
});
