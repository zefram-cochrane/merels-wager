import { test } from 'node:test';
import assert from 'node:assert/strict';
import { analysis } from '../src/engine.js';
import { build, act, refused, created, canvasFilled, mapped } from './helpers.js';

test('K1 the constraint is chosen only on a complete canvas', () => {
  refused(build(created()), { type: 'setConstraint', epicId: 'E1' }, 'K1');
  const s = act(build(canvasFilled()), { type: 'setConstraint', epicId: 'E2' });
  assert.equal(s.constraint, 'E2');
});

test('A1 an epic leaves the canvas only when the canvas is complete', () => {
  let s = build(created());
  refused(s, { type: 'advanceEpic', epicId: 'E1' }, 'A1');
  s = act(build(canvasFilled()), { type: 'advanceEpic', epicId: 'E2' });
  assert.equal(s.epics.E2.stage, 'analyze');
});

test('A2 features and themes only while the epic is in Analyze or Estimate', () => {
  const s = build(canvasFilled());
  refused(s, { type: 'addFeature', epicId: 'E1', name: 'x' }, 'A2');
  refused(s, { type: 'addTheme', epicId: 'E1', name: 'x', kind: 'persona' }, 'A2');
});

test('A3 CAESAR and CRUDITE seed starter features', () => {
  let s = build([...canvasFilled(), { type: 'advanceEpic', epicId: 'E1' }]);
  s = act(s, { type: 'seedFeatures', epicId: 'E1', pattern: 'CAESAR', object: 'booking' });
  const names = Object.values(s.features).map((f) => f.name);
  assert.deepEqual(names, ['Create booking', 'Abort booking', 'Edit booking', 'Save booking', 'Accept booking', 'Request help with booking']);
  s = act(s, { type: 'seedFeatures', epicId: 'E1', pattern: 'CRUDITE', object: 'driver' });
  assert.equal(Object.keys(s.features).length, 13);
  refused(s, { type: 'seedFeatures', epicId: 'E1', pattern: 'SAFE', object: 'x' }, 'A3');
  refused(s, { type: 'seedFeatures', epicId: 'E1', pattern: 'CAESAR', object: ' ' }, 'A3');
});

test('A4 themes are persona, component, quality or rule', () => {
  const s = build([...canvasFilled(), { type: 'advanceEpic', epicId: 'E1' }]);
  refused(s, { type: 'addTheme', epicId: 'E1', name: 'Speed', kind: 'vibe' }, 'A4');
});

test('A5 ticks join a feature to a theme of the same epic', () => {
  const s = build(mapped());
  assert.deepEqual(s.features.F1.ticks, ['T1', 'T2']);
  refused(s, { type: 'tick', featureId: 'F1', themeId: 'T3', on: true }, 'A5');
  const off = act(s, { type: 'tick', featureId: 'F1', themeId: 'T2', on: false });
  assert.deepEqual(off.features.F1.ticks, ['T1']);
});

test('A6/A7 an epic leaves Analyze only with a goal and a closed matrix', () => {
  let s = build([...canvasFilled(), { type: 'advanceEpic', epicId: 'E1' }, { type: 'advanceEpic', epicId: 'E2' }]);
  refused(s, { type: 'advanceEpic', epicId: 'E1' }, 'A6');
  s = act(s, { type: 'setReleaseGoal', epicId: 'E1', goal: 'g' });
  refused(s, { type: 'advanceEpic', epicId: 'E1' }, 'A7');
  s = act(s, { type: 'addFeature', epicId: 'E1', name: 'f' });
  s = act(s, { type: 'addTheme', epicId: 'E1', name: 't', kind: 'persona' });
  refused(s, { type: 'advanceEpic', epicId: 'E1' }, 'A7'); // untick'd feature
  const report = analysis(s).epics.E1;
  assert.deepEqual(report.untickedFeatures, ['F1']);
  assert.deepEqual(report.untickedThemes, ['T1']);
});

test('A8 an all-tick theme is a technical-feature candidate', () => {
  const s = build(mapped());
  assert.deepEqual(analysis(s).epics.E1.technicalCandidates, ['T1']);
  assert.deepEqual(analysis(s).epics.E2.technicalCandidates, []); // one feature only: no signal
});

test('A9 breadth-first: no epic is estimated until every open epic is mapped', () => {
  let s = build(mapped());
  s = act(s, { type: 'addFeature', epicId: 'E2', name: 'unticked' }); // F4 breaks E2's matrix
  refused(s, { type: 'advanceEpic', epicId: 'E1' }, 'A9');
  s = act(s, { type: 'eliminate', kind: 'feature', id: 'F4', reason: 'no criteria, no contribution' });
  s = act(s, { type: 'advanceEpic', epicId: 'E1' });
  assert.equal(s.epics.E1.stage, 'estimate');
});

test('A9 an epic still on the canvas holds analysis back', () => {
  let s = build([...canvasFilled(), { type: 'advanceEpic', epicId: 'E1' },
    { type: 'setReleaseGoal', epicId: 'E1', goal: 'g' },
    { type: 'addFeature', epicId: 'E1', name: 'f' },
    { type: 'addTheme', epicId: 'E1', name: 't', kind: 'persona' },
    { type: 'tick', featureId: 'F1', themeId: 'T1', on: true }]);
  refused(s, { type: 'advanceEpic', epicId: 'E1' }, 'A9');
});
