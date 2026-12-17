import { test } from 'node:test';
import assert from 'node:assert/strict';
import { measures, replay, undo, apply } from '../src/engine.js';
import { build, act, refused, stamp, created, canvasFilled, mapped, committed, specified, f1Released } from './helpers.js';

const inScience = () => [...f1Released(), { type: 'advanceEpic', epicId: 'E1' }, { type: 'advanceEpic', epicId: 'E1' }];
const science = { type: 'recordScience', epicId: 'E1', metric: 'Drivers online at peak', before: 120, after: 180, learning: 'Surge pricing pulls drivers out at peak' };

test('S1 Science records the metric before and after and what was learned', () => {
  const s = build(inScience());
  refused(build(committed()), science, 'S1');
  refused(s, { ...science, learning: '' }, 'S1');
  refused(s, { ...science, before: 'lots' }, 'S1');
  refused(s, { ...science, metric: '' }, 'S1');
  const after = act(s, science);
  const l = after.learnings.at(-1);
  assert.equal(l.kind, 'science');
  assert.equal(l.before, 120);
  assert.equal(l.after, 180);
});

test('S2 Science loops the epic back to the canvas for its next release', () => {
  const s = act(build(inScience()), science);
  const e = s.epics.E1;
  assert.equal(e.stage, 'canvas');
  assert.equal(e.release.number, 2);
  assert.deepEqual(e.release.features, []);
  assert.equal(e.cells.why, 'Undersupply');
  assert.equal(s.features.F1.stage, 'done');
  assert.equal(s.features.F2.tier, null, 'deferred Silver is re-tiered next time');
  assert.equal(s.features.F2.stage, 'estimate');
  assert.equal(s.constraint, null, 'K3: the constraint is chosen again');
  const rewritten = act(s, { type: 'fillCell', epicId: 'E1', row: 'how', text: 'Guaranteed hourly minimum' });
  assert.equal(rewritten.epics.E1.cells.how, 'Guaranteed hourly minimum');
});

test('X1 elimination needs a reason and an open item', () => {
  const s = build(mapped());
  refused(s, { type: 'eliminate', kind: 'feature', id: 'F1', reason: '' }, 'X1');
  refused(s, { type: 'eliminate', kind: 'widget', id: 'F1', reason: 'r' }, 'X1');
  const gone = act(s, { type: 'eliminate', kind: 'feature', id: 'F2', reason: 'r' });
  refused(gone, { type: 'eliminate', kind: 'feature', id: 'F2', reason: 'again' }, 'X1');
});

test('X2 elimination cascades to children', () => {
  let s = build(specified());
  s = act(s, { type: 'eliminate', kind: 'feature', id: 'F1', reason: 'drivers hate surge' });
  for (const id of ['S1', 'S2']) assert.equal(s.scenarios[id].status, 'eliminated');
  for (const id of ['Y1', 'Y2']) assert.equal(s.stories[id].status, 'eliminated');
  s = act(build(mapped()), { type: 'eliminate', kind: 'epic', id: 'E1', reason: 'acquisition is fine' });
  for (const id of ['F1', 'F2']) assert.equal(s.features[id].status, 'eliminated');
  for (const id of ['T1', 'T2']) assert.equal(s.themes[id].status, 'eliminated');
});

test('X2 eliminating a theme removes its ticks and its scenarios', () => {
  let s = build(specified());
  s = act(s, { type: 'eliminate', kind: 'theme', id: 'T2', reason: 'fairness is a policy, not a feature' });
  assert.deepEqual(s.features.F1.ticks, ['T1']);
  assert.equal(s.scenarios.S2.status, 'eliminated');
  assert.equal(s.stories.Y2.status, 'eliminated');
});

test('X3 the last open epic cannot be eliminated', () => {
  let s = build(created());
  s = act(s, { type: 'eliminate', kind: 'epic', id: 'E1', reason: 'fine' });
  refused(s, { type: 'eliminate', kind: 'epic', id: 'E2', reason: 'fine' }, 'X3');
});

test('X4 eliminating the constraint clears it', () => {
  let s = act(build(canvasFilled()), { type: 'setConstraint', epicId: 'E1' });
  s = act(s, { type: 'eliminate', kind: 'epic', id: 'E1', reason: 'solved elsewhere' });
  assert.equal(s.constraint, null);
});

test('X5 eliminations are learnings with the points they saved', () => {
  let s = build(committed());
  s = act(s, { type: 'eliminate', kind: 'feature', id: 'F2', reason: 'drivers already get alerts' });
  const l = s.learnings.at(-1);
  assert.equal(l.kind, 'eliminated');
  assert.equal(l.points, 3);
  assert.deepEqual(s.epics.E1.release.features, ['F1']);
});

test('M1 measures per iteration: value released, its change, and the change of that change', () => {
  let s = build(f1Released()); // iteration 1: F1 (value 13) released
  s = act(s, { type: 'closeIteration' });
  s = act(s, { type: 'eliminate', kind: 'feature', id: 'F3', reason: 'GPS sharing exists already' });
  s = act(s, { type: 'closeIteration' }); // iteration 2: nothing released, 8 points not done
  s = act(s, { type: 'closeIteration' }); // iteration 3: empty
  const m = measures(s);
  assert.deepEqual(m.map((r) => r.iteration), [1, 2, 3, 4]);
  assert.deepEqual(m.map((r) => r.valueReleased), [13, 0, 0, 0]);
  assert.deepEqual(m.map((r) => r.workflow), [null, -13, 0, 0]);
  assert.deepEqual(m.map((r) => r.learningFlow), [null, null, 13, 0]);
  assert.equal(m[1].pointsEliminated, 8);
  assert.ok(m[1].learnings >= 1);
});

test('L1 a log replays; a log with a refused action is rejected whole', () => {
  const log = stamp(committed());
  const s = replay(log);
  assert.equal(s.log.length, log.length);
  assert.deepEqual(replay(s.log), s);
  const bad = [...log, { at: 9e9, type: 'pullFeature', featureId: 'F2' }];
  assert.throws(() => replay(bad), (e) => e.rule === 'D2' && /action 3\d/.test(e.message));
});

test('L2 undo removes the last action', () => {
  const s = build(mapped());
  const u = undo(s);
  assert.equal(u.log.length, s.log.length - 1);
  assert.deepEqual(u.features.F3.ticks, []);
});

test('L3 actions need a time and states are never mutated', () => {
  const s = build(created());
  const frozen = JSON.stringify(s);
  assert.throws(() => apply(s, { type: 'setSuckage', text: 'x' }), { rule: 'L3' });
  apply(s, { at: 1, type: 'setSuckage', text: 'Buses suck' });
  assert.equal(JSON.stringify(s), frozen);
});

test('S2 the next release goes round the whole method again', () => {
  let s = act(build(inScience()), science);
  s = act(s, { type: 'advanceEpic', epicId: 'E1' }); // canvas is still complete
  refused(s, { type: 'advanceEpic', epicId: 'E1' }, 'A6'); // release 2 needs its own goal
  s = act(s, { type: 'setReleaseGoal', epicId: 'E1', goal: 'Drivers stay online' });
  s = act(s, { type: 'advanceEpic', epicId: 'E1' });
  refused(s, { type: 'commitRelease', epicId: 'E1' }, 'R6'); // constraint must be chosen again
  s = act(s, { type: 'setConstraint', epicId: 'E1' });
  s = act(s, { type: 'tierFeature', featureId: 'F2', tier: 'bronze' });
  s = act(s, { type: 'setReleaseBudget', epicId: 'E1', budget: 3 });
  s = act(s, { type: 'commitRelease', epicId: 'E1' });
  assert.deepEqual(s.epics.E1.release.features, ['F2']);
  assert.equal(s.epics.E1.release.number, 2);
  refused(s, { type: 'tierFeature', featureId: 'F1', tier: 'bronze' }, 'R1'); // done features stay done
});
