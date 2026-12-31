// Bulletproofing: thousands of random actions, legal or not, must never leave the
// product in a state the method forbids, and every state must replay from its log.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { apply, replay, check, ROWS, FIB, TIERS, THEME_KINDS, MAX_RELEASE_FEATURE } from '../src/engine.js';
import { build, created, mapped, committed, specified, storiesDone } from './helpers.js';

function rng(seed) {
  let x = seed >>> 0 || 1;
  return () => {
    x ^= x << 13; x >>>= 0; x ^= x >>> 17; x ^= x << 5; x >>>= 0;
    return x / 2 ** 32;
  };
}

function randomAction(s, r) {
  const pick = (xs) => xs[Math.floor(r() * xs.length)];
  const ids = (m) => Object.keys(m);
  const e = pick(ids(s.epics));
  const f = pick(ids(s.features)) ?? 'F1';
  const t = pick(ids(s.themes)) ?? 'T1';
  const sc = pick(ids(s.scenarios)) ?? 'S1';
  const st = pick(ids(s.stories)) ?? 'Y1';
  const fib = () => pick([...FIB, 4, 0]);
  const choices = [
    () => ({ type: 'fillCell', epicId: e, row: pick(ROWS), text: pick(['x', 'y', '']) }),
    () => ({ type: 'setConstraint', epicId: e }),
    () => ({ type: 'advanceEpic', epicId: e }),
    () => ({ type: 'advanceEpic', epicId: e }),
    () => ({ type: 'setReleaseGoal', epicId: e, goal: 'g' }),
    () => ({ type: 'setReleaseBudget', epicId: e, budget: pick([5, 8, 13, 21, 34, 0]) }),
    () => ({ type: 'addFeature', epicId: e, name: 'f' }),
    () => ({ type: 'seedFeatures', epicId: e, pattern: pick(['CAESAR', 'CRUDITE']), object: 'o' }),
    () => ({ type: 'addTheme', epicId: e, name: 't', kind: pick(THEME_KINDS) }),
    () => ({ type: 'tick', featureId: f, themeId: t, on: r() < 0.85 }),
    () => ({ type: 'tick', featureId: f, themeId: t, on: true }),
    () => ({ type: 'estimate', featureId: f, budget: fib(), value: fib() }),
    () => ({ type: 'setCod', featureId: f, reason: pick(['dep', null]) }),
    () => ({ type: 'tierFeature', featureId: f, tier: pick([...TIERS, 'bronze', 'bronze']) }),
    () => ({ type: 'commitRelease', epicId: e }),
    () => ({ type: 'pullFeature', featureId: f }),
    () => ({ type: 'addScenario', featureId: f, themeId: t, given: 'g', when: 'w', then: 't' }),
    () => ({ type: 'addStory', scenarioId: sc, actor: 'a', behavior: 'b', want: 'c' }),
    () => ({ type: 'advanceStory', storyId: st }),
    () => ({ type: 'toFit', featureId: f }),
    () => ({ type: 'passScenario', scenarioId: sc }),
    () => ({ type: 'releaseFeature', featureId: f }),
    () => ({ type: 'rejectFeature', featureId: f, reason: 'r' }),
    () => ({ type: 'recordScience', epicId: e, metric: 'm', before: 1, after: 2, learning: 'l' }),
    () => ({ type: 'eliminate', kind: pick(['epic', 'feature', 'theme', 'scenario', 'story']), id: pick([e, f, t, sc, st]), reason: 'r' }),
    () => ({ type: 'closeIteration' }),
  ];
  return pick(choices)();
}

function invariants(s) {
  const open = (x) => x.status === 'open';
  const epics = Object.values(s.epics);
  assert.ok(epics.some(open), 'X3: an open epic remains');
  if (s.constraint) assert.ok(open(s.epics[s.constraint]), 'constraint is an open epic');
  for (const e of epics.filter(open)) {
    if (['deliver', 'sit', 'science'].includes(e.stage)) {
      assert.equal(s.constraint, e.id, 'R6: only the constraint is in delivery');
      assert.ok(e.release.committed);
    }
    for (const id of e.release.features) {
      const f = s.features[id];
      assert.notEqual(f.tier, 'gold', 'R6: Gold is never committed');
      assert.ok(f.budget <= MAX_RELEASE_FEATURE, 'E4');
      assert.ok(open(f));
    }
  }
  for (const f of Object.values(s.features).filter(open)) {
    const e = s.epics[f.epicId];
    assert.ok(open(e), 'X2: open features belong to open epics');
    if (['iteration', 'fit'].includes(f.stage)) {
      assert.equal(e.stage, 'deliver', 'D1: only a delivering epic has features in flight');
      assert.ok(e.release.features.includes(f.id), 'D1: only committed features fly');
    }
    for (const t of f.ticks) assert.ok(open(s.themes[t]) && s.themes[t].epicId === f.epicId, 'A5/X2: ticks point at open themes of the epic');
  }
  const wip = {};
  for (const f of Object.values(s.features).filter((x) => open(x) && x.stage === 'iteration')) wip[f.epicId] = (wip[f.epicId] ?? 0) + 1;
  for (const n of Object.values(wip)) assert.ok(n <= s.settings.featureWip, 'D4');
  for (const sc of Object.values(s.scenarios).filter(open)) {
    const f = s.features[sc.featureId];
    assert.ok(open(f), 'X2: open scenarios belong to open features');
    assert.ok(f.ticks.includes(sc.themeId), 'D5: a scenario expands a tick');
  }
  for (const st of Object.values(s.stories).filter(open)) assert.ok(open(s.scenarios[st.scenarioId]), 'X2');
}

test('random action storms never break the method, and every state replays', () => {
  let applied = 0;
  const types = new Set();
  for (let seed = 1; seed <= 60; seed++) {
    const r = rng(seed * 7919);
    // Start some storms from scratch and some deep in the method, so every stage is hit.
    const starts = [
      created, mapped, committed, specified, storiesDone,
      () => committed().slice(0, -1), // ready to commit
      () => [...storiesDone(), { type: 'toFit', featureId: 'F1' }, { type: 'passScenario', scenarioId: 'S1' }, { type: 'passScenario', scenarioId: 'S2' }],
    ];
    let s = build(starts[seed % starts.length]());
    for (let i = 1; i <= 1500; i++) {
      const a = { at: 1e6 + i, ...randomAction(s, r) };
      if (check(s, a)) continue;
      s = apply(s, a);
      applied++;
      invariants(s);
      types.add(a.type);
    }
    assert.deepEqual(replay(s.log), s, `seed ${seed} replays`);
  }
  assert.ok(applied > 5000, `enough legal actions were exercised (${applied})`);
  const missed = ['fillCell', 'setConstraint', 'advanceEpic', 'addFeature', 'tick', 'estimate', 'tierFeature', 'commitRelease', 'pullFeature', 'addScenario', 'addStory', 'advanceStory', 'toFit', 'passScenario', 'releaseFeature', 'rejectFeature', 'recordScience', 'eliminate'].filter((t) => !types.has(t));
  assert.deepEqual(missed, [], 'every kind of action was exercised legally');
});
