import { test } from 'node:test';
import assert from 'node:assert/strict';
import { build, act, refused, estimated, committed, specified, storiesDone, f1Released } from './helpers.js';

test('D1 only committed release features of the constraint are pulled', () => {
  refused(build(estimated()), { type: 'pullFeature', featureId: 'F1' }, 'D1');
  refused(build(committed()), { type: 'pullFeature', featureId: 'F3' }, 'D1');
  const s = act(build(committed()), { type: 'pullFeature', featureId: 'F1' });
  assert.equal(s.features.F1.stage, 'iteration');
  refused(s, { type: 'pullFeature', featureId: 'F1' }, 'D1'); // already pulled
});

test('D2 no Silver until every Bronze is released', () => {
  const s = build(committed());
  refused(s, { type: 'pullFeature', featureId: 'F2' }, 'D2');
  const after = act(build(f1Released()), { type: 'pullFeature', featureId: 'F2' });
  assert.equal(after.features.F2.stage, 'iteration');
});

test('D3 features are pulled in priority order within a tier', () => {
  let s = build(estimated());
  s = act(s, { type: 'setConstraint', epicId: 'E1' });
  s = act(s, { type: 'tierFeature', featureId: 'F1', tier: 'bronze' });
  s = act(s, { type: 'tierFeature', featureId: 'F2', tier: 'bronze' });
  s = act(s, { type: 'setReleaseBudget', epicId: 'E1', budget: 8 });
  s = act(s, { type: 'commitRelease', epicId: 'E1' });
  refused(s, { type: 'pullFeature', featureId: 'F2' }, 'D3');
});

test('D4 work in progress is limited per epic', () => {
  let s = build(estimated());
  s = act(s, { type: 'setConstraint', epicId: 'E1' });
  s = act(s, { type: 'tierFeature', featureId: 'F1', tier: 'bronze' });
  s = act(s, { type: 'tierFeature', featureId: 'F2', tier: 'bronze' });
  s = act(s, { type: 'setReleaseBudget', epicId: 'E1', budget: 8 });
  s = act(s, { type: 'commitRelease', epicId: 'E1' });
  s = act(s, { type: 'pullFeature', featureId: 'F1' });
  refused(s, { type: 'pullFeature', featureId: 'F2' }, 'D4');

  let wide = build([{ type: 'create', suckage: 'x', metrics: ['A'], settings: { featureWip: 2 } }]);
  assert.equal(wide.settings.featureWip, 2);
  assert.throws(() => build([{ type: 'create', suckage: 'x', settings: { featureWip: 0 } }]), { rule: 'D4' });
});

test('D5 scenarios: only for a pulled feature, only on its ticks, all three parts', () => {
  let s = build(committed());
  const sc = { type: 'addScenario', featureId: 'F1', themeId: 'T1', given: 'g', when: 'w', then: 't' };
  refused(s, sc, 'D5');
  s = act(s, { type: 'pullFeature', featureId: 'F1' });
  refused(s, { ...sc, themeId: 'T3' }, 'D5');
  refused(s, { ...sc, then: '' }, 'D5');
  s = act(s, sc);
  assert.equal(s.scenarios.S1.featureId, 'F1');
});

test('D6 stories hang off a scenario of a feature in Iteration and need all three parts', () => {
  const s = build(specified());
  refused(s, { type: 'addStory', scenarioId: 'S1', actor: 'driver', behavior: '', want: 'x' }, 'D6');
  refused(s, { type: 'addStory', scenarioId: 'S9', actor: 'a', behavior: 'b', want: 'c' }, 'L1');
  assert.equal(s.stories.Y1.stage, 'design');
});

test('D7 stories move test-first, one column at a time, to Done', () => {
  let s = build(specified());
  const path = [];
  for (let i = 0; i < 4; i++) {
    s = act(s, { type: 'advanceStory', storyId: 'Y1' });
    path.push(s.stories.Y1.stage);
  }
  assert.deepEqual(path, ['test', 'build', 'ci', 'done']);
  refused(s, { type: 'advanceStory', storyId: 'Y1' }, 'D7');
});

test('D8 a feature goes to FIT only when every tick has a scenario, every scenario a story, every story Done', () => {
  let s = build(specified());
  refused(s, { type: 'toFit', featureId: 'F1' }, 'D8');
  s = build(storiesDone());
  s = act(s, { type: 'toFit', featureId: 'F1' });
  assert.equal(s.features.F1.stage, 'fit');

  let missing = build([...committed(), { type: 'pullFeature', featureId: 'F1' },
    { type: 'addScenario', featureId: 'F1', themeId: 'T1', given: 'g', when: 'w', then: 't' },
    { type: 'addStory', scenarioId: 'S1', actor: 'a', behavior: 'b', want: 'c' }]);
  for (let i = 0; i < 4; i++) missing = act(missing, { type: 'advanceStory', storyId: 'Y1' });
  refused(missing, { type: 'toFit', featureId: 'F1' }, 'D8'); // T2 tick has no scenario
  missing = act(missing, { type: 'addScenario', featureId: 'F1', themeId: 'T2', given: 'g', when: 'w', then: 't' });
  refused(missing, { type: 'toFit', featureId: 'F1' }, 'D8'); // S2 has no story
});

test('D9 a feature is released only when every scenario passes in FIT', () => {
  let s = build(storiesDone());
  refused(s, { type: 'passScenario', scenarioId: 'S1' }, 'D9'); // not in FIT yet
  s = act(s, { type: 'toFit', featureId: 'F1' });
  s = act(s, { type: 'passScenario', scenarioId: 'S1' });
  refused(s, { type: 'releaseFeature', featureId: 'F1' }, 'D9');
  s = act(s, { type: 'passScenario', scenarioId: 'S2' });
  s = act(s, { type: 'releaseFeature', featureId: 'F1' });
  assert.equal(s.features.F1.stage, 'released');
});

test('D10 rejection in FIT sends the feature back and logs a learning', () => {
  let s = build([...storiesDone(), { type: 'toFit', featureId: 'F1' }, { type: 'passScenario', scenarioId: 'S1' }]);
  refused(s, { type: 'rejectFeature', featureId: 'F1', reason: ' ' }, 'D10');
  s = act(s, { type: 'rejectFeature', featureId: 'F1', reason: 'cap ignored at midnight' });
  assert.equal(s.features.F1.stage, 'iteration');
  assert.equal(s.scenarios.S1.passing, false);
  assert.equal(s.learnings.at(-1).kind, 'rejected');
  assert.equal(s.learnings.at(-1).text, 'cap ignored at midnight');
  // A story can be added to fix it, and the feature must go round again.
  s = act(s, { type: 'addStory', scenarioId: 'S2', actor: 'rider', behavior: 'trust the price', want: 'cap at midnight' });
  refused(s, { type: 'toFit', featureId: 'F1' }, 'D8');
});

test('D11 the epic goes to SIT only when Bronze is released and nothing is in flight', () => {
  let s = build(committed());
  refused(s, { type: 'advanceEpic', epicId: 'E1' }, 'D11');
  s = build(f1Released());
  s = act(s, { type: 'pullFeature', featureId: 'F2' });
  refused(s, { type: 'advanceEpic', epicId: 'E1' }, 'D11'); // F2 in flight
  s = build(f1Released());
  s = act(s, { type: 'advanceEpic', epicId: 'E1' }); // F2 (Silver) deferred
  assert.equal(s.epics.E1.stage, 'sit');
});

test('D12 SIT passes into Science', () => {
  let s = act(build(f1Released()), { type: 'advanceEpic', epicId: 'E1' });
  s = act(s, { type: 'advanceEpic', epicId: 'E1' });
  assert.equal(s.epics.E1.stage, 'science');
});
