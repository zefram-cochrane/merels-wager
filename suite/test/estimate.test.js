import { test } from 'node:test';
import assert from 'node:assert/strict';
import { roi, priorityOrder, FIB } from '../src/engine.js';
import { build, act, refused, mapped, estimated, committed } from './helpers.js';

test('E1 budget and value are Fibonacci numbers', () => {
  assert.deepEqual(FIB, [1, 2, 3, 5, 8, 13, 21, 34, 55, 89]);
  const s = build(estimated());
  refused(s, { type: 'estimate', featureId: 'F1', budget: 4, value: 13 }, 'E1');
  refused(s, { type: 'estimate', featureId: 'F1', budget: 5, value: 100 }, 'E1');
  refused(s, { type: 'estimate', featureId: 'F1', budget: '5', value: 13 }, 'E1');
});

test('E2 features are estimated only while the epic is in Estimate', () => {
  refused(build(mapped()), { type: 'estimate', featureId: 'F1', budget: 5, value: 5 }, 'E2');
});

test('E3 ROI = 1 + (V² - B) / B²', () => {
  assert.equal(roi({ budget: 5, value: 13 }), 1 + (169 - 5) / 25);
  assert.equal(roi({ budget: 55, value: 1 }), 1 + (1 - 55) / 3025);
  assert.ok(roi({ budget: 55, value: 1 }) > 0, '+1 keeps ROI positive when B >> V');
  assert.equal(roi({ budget: null, value: 3 }), null);
});

test('E4 a feature over 21 points cannot be tiered until split by theme', () => {
  let s = build(estimated());
  s = act(s, { type: 'estimate', featureId: 'F1', budget: 34, value: 89 });
  s = act(s, { type: 'setConstraint', epicId: 'E1' });
  refused(s, { type: 'tierFeature', featureId: 'F1', tier: 'bronze' }, 'E4');
  refused(s, { type: 'splitFeature', featureId: 'F1', parts: [{ name: 'a', themeIds: ['T1'] }] }, 'E4'); // T2 dropped
  refused(s, { type: 'splitFeature', featureId: 'F1', parts: [{ name: 'a', themeIds: ['T1', 'T2'] }, { name: 'b', themeIds: ['T2'] }] }, 'E4'); // T2 twice
  refused(s, { type: 'splitFeature', featureId: 'F1', parts: [{ name: 'a', themeIds: ['T1', 'T2'] }] }, 'E4'); // one part is no split
  s = act(s, { type: 'splitFeature', featureId: 'F1', parts: [{ name: 'Surge for drivers', themeIds: ['T1'] }, { name: 'Surge cap', themeIds: ['T2'] }] });
  assert.equal(s.features.F1.status, 'eliminated');
  assert.equal(s.features.F4.name, 'Surge for drivers');
  assert.deepEqual(s.features.F5.ticks, ['T2']);
  assert.equal(s.features.F4.budget, null);
  assert.equal(s.features.F4.splitFrom, 'F1');
});

test('E5 priority: cost-of-delay first, then descending ROI', () => {
  let s = build(estimated());
  assert.deepEqual(priorityOrder(s, 'E1'), ['F1', 'F2']);
  refused(s, { type: 'setCod', featureId: 'F2', reason: '' }, 'E5');
  s = act(s, { type: 'setCod', featureId: 'F2', reason: 'F1 depends on it' });
  assert.deepEqual(priorityOrder(s, 'E1'), ['F2', 'F1']);
  s = act(s, { type: 'setCod', featureId: 'F2', reason: null });
  assert.deepEqual(priorityOrder(s, 'E1'), ['F1', 'F2']);
});

test('E6 a feature that will not pay for itself blocks the commit until eliminated', () => {
  let s = build([...committed().slice(0, -1)]);
  s = act(s, { type: 'estimate', featureId: 'F2', budget: 8, value: 2 });
  s = act(s, { type: 'tierFeature', featureId: 'F2', tier: 'silver' });
  refused(s, { type: 'commitRelease', epicId: 'E1' }, 'E6');
  const flagged = act(s, { type: 'setCod', featureId: 'F2', reason: 'regulator requires it' });
  // With the flag F2 jumps ahead of Bronze F1, so it must be re-tiered: R2 now bites.
  refused(flagged, { type: 'commitRelease', epicId: 'E1' }, 'R2');
  s = act(s, { type: 'eliminate', kind: 'feature', id: 'F2', reason: 'costs more than it returns' });
  s = act(s, { type: 'commitRelease', epicId: 'E1' });
  assert.equal(s.epics.E1.stage, 'deliver');
});
