import { test } from 'node:test';
import assert from 'node:assert/strict';
import { build, act, refused, estimated, committed } from './helpers.js';

const ready = () => [...estimated(), { type: 'setConstraint', epicId: 'E1' }];

test('R1 tiers are bronze, silver or gold, set in Estimate', () => {
  const s = build(ready());
  refused(s, { type: 'tierFeature', featureId: 'F1', tier: 'platinum' }, 'R1');
  refused(build(committed()), { type: 'tierFeature', featureId: 'F2', tier: 'gold' }, 'R1');
});

test('R1 every open feature must be tiered before commit', () => {
  let s = build(ready());
  s = act(s, { type: 'tierFeature', featureId: 'F1', tier: 'bronze' });
  s = act(s, { type: 'setReleaseBudget', epicId: 'E1', budget: 13 });
  refused(s, { type: 'commitRelease', epicId: 'E1' }, 'R1');
});

test('R2 Bronze is a prefix of the priority order', () => {
  let s = build(ready());
  s = act(s, { type: 'tierFeature', featureId: 'F1', tier: 'silver' });
  s = act(s, { type: 'tierFeature', featureId: 'F2', tier: 'bronze' });
  s = act(s, { type: 'setReleaseBudget', epicId: 'E1', budget: 13 });
  refused(s, { type: 'commitRelease', epicId: 'E1' }, 'R2');
});

test('R3 Silver needs Bronze, Gold needs Silver', () => {
  let s = build(ready());
  s = act(s, { type: 'tierFeature', featureId: 'F1', tier: 'silver' });
  s = act(s, { type: 'tierFeature', featureId: 'F2', tier: 'silver' });
  s = act(s, { type: 'setReleaseBudget', epicId: 'E1', budget: 13 });
  refused(s, { type: 'commitRelease', epicId: 'E1' }, 'R3');
  s = act(s, { type: 'tierFeature', featureId: 'F1', tier: 'bronze' });
  s = act(s, { type: 'tierFeature', featureId: 'F2', tier: 'gold' });
  refused(s, { type: 'commitRelease', epicId: 'E1' }, 'R3');
});

test('R4 a release needs a budget that Bronze fits', () => {
  let s = build(ready());
  s = act(s, { type: 'tierFeature', featureId: 'F1', tier: 'bronze' });
  s = act(s, { type: 'tierFeature', featureId: 'F2', tier: 'silver' });
  refused(s, { type: 'commitRelease', epicId: 'E1' }, 'R4');
  refused(s, { type: 'setReleaseBudget', epicId: 'E1', budget: 0 }, 'R4');
  refused(s, { type: 'setReleaseBudget', epicId: 'E1', budget: 2.5 }, 'R4');
  s = act(s, { type: 'setReleaseBudget', epicId: 'E1', budget: 4 });
  refused(s, { type: 'commitRelease', epicId: 'E1' }, 'R4');
});

test('R5 breadth-first: every feature on the board is estimated before any commit', () => {
  let s = build(ready());
  s = act(s, { type: 'addFeature', epicId: 'E2', name: 'Unestimated' }); // F4
  s = act(s, { type: 'tick', featureId: 'F4', themeId: 'T3', on: true });
  s = act(s, { type: 'tierFeature', featureId: 'F1', tier: 'bronze' });
  s = act(s, { type: 'tierFeature', featureId: 'F2', tier: 'silver' });
  s = act(s, { type: 'setReleaseBudget', epicId: 'E1', budget: 13 });
  refused(s, { type: 'commitRelease', epicId: 'E1' }, 'R5');
});

test('R6 only the constraint commits; Silver rides only as a whole group; Gold never', () => {
  let s = build(estimated());
  s = act(s, { type: 'tierFeature', featureId: 'F3', tier: 'bronze' });
  s = act(s, { type: 'setReleaseBudget', epicId: 'E2', budget: 8 });
  refused(s, { type: 'commitRelease', epicId: 'E2' }, 'R6'); // no constraint yet
  s = act(s, { type: 'setConstraint', epicId: 'E1' });
  refused(s, { type: 'commitRelease', epicId: 'E2' }, 'R6');

  const full = build(committed());
  assert.deepEqual(full.epics.E1.release.features, ['F1', 'F2']);

  let tight = build(ready());
  tight = act(tight, { type: 'tierFeature', featureId: 'F1', tier: 'bronze' });
  tight = act(tight, { type: 'tierFeature', featureId: 'F2', tier: 'silver' });
  tight = act(tight, { type: 'setReleaseBudget', epicId: 'E1', budget: 5 });
  tight = act(tight, { type: 'commitRelease', epicId: 'E1' });
  assert.deepEqual(tight.epics.E1.release.features, ['F1']);

  let gold = build(ready());
  gold = act(gold, { type: 'addFeature', epicId: 'E1', name: 'Bell and whistle' }); // F4
  gold = act(gold, { type: 'tick', featureId: 'F4', themeId: 'T1', on: true });
  gold = act(gold, { type: 'estimate', featureId: 'F4', budget: 1, value: 2 });
  gold = act(gold, { type: 'tierFeature', featureId: 'F1', tier: 'bronze' });
  gold = act(gold, { type: 'tierFeature', featureId: 'F2', tier: 'silver' });
  gold = act(gold, { type: 'tierFeature', featureId: 'F4', tier: 'gold' });
  gold = act(gold, { type: 'setReleaseBudget', epicId: 'E1', budget: 89 });
  gold = act(gold, { type: 'commitRelease', epicId: 'E1' });
  assert.deepEqual(gold.epics.E1.release.features, ['F1', 'F2'], 'Gold stays out even with budget to spare');
});

test('R7 committing moves the epic to Deliver', () => {
  assert.equal(build(committed()).epics.E1.stage, 'deliver');
});

test('K2 the constraint cannot move while work is in delivery', () => {
  refused(build(committed()), { type: 'setConstraint', epicId: 'E2' }, 'K2');
});
