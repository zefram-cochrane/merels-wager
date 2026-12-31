// Test helpers: build products by replaying action lists, the same way the app does.
import assert from 'node:assert/strict';
import { replay, apply } from '../src/engine.js';

let clock = 0;
/** Stamp actions with increasing times so tests read like the app's log. */
export function stamp(actions) {
  return actions.map((a) => ({ at: a.at ?? ++clock, ...a }));
}

export function build(actions) {
  return replay(stamp(actions));
}

export function act(state, action) {
  return apply(state, { at: ++clock, ...action });
}

/** Assert that an action is refused under the given rule number. */
export function refused(state, action, rule) {
  assert.throws(() => act(state, action), (err) => {
    assert.equal(err.name, 'RuleError', `expected a RuleError, got ${err}`);
    assert.equal(err.rule, rule, `expected rule ${rule}, got ${err.rule}: ${err.message}`);
    return true;
  });
}

// ---- Fixtures: a two-metric product taken step by step through the method. ----

export const ROWS = ['why', 'who', 'how', 'what'];

export function created() {
  return [{ type: 'create', suckage: 'Taxis suck', metrics: ['Acquisition', 'Activation'] }];
}

export function canvasFilled() {
  const a = created();
  const text = {
    why: ['Undersupply', 'Waiting'],
    who: ['Drivers', 'Drivers'],
    how: ['More at peak', 'Share location'],
    what: ['Surge pricing', 'GPS sharing'],
  };
  for (const row of ROWS) {
    a.push({ type: 'fillCell', epicId: 'E1', row, text: text[row][0] });
    a.push({ type: 'fillCell', epicId: 'E2', row, text: text[row][1] });
  }
  return a;
}

/** Both epics in Analyze with closed matrices. E1: F1,F2 x T1,T2. E2: F3 x T3. */
export function mapped() {
  return [
    ...canvasFilled(),
    { type: 'advanceEpic', epicId: 'E1' },
    { type: 'advanceEpic', epicId: 'E2' },
    { type: 'setReleaseGoal', epicId: 'E1', goal: 'Enough drivers at peak' },
    { type: 'setReleaseGoal', epicId: 'E2', goal: 'Riders see their driver' },
    { type: 'addFeature', epicId: 'E1', name: 'Surge price' }, // F1
    { type: 'addFeature', epicId: 'E1', name: 'Driver alert' }, // F2
    { type: 'addTheme', epicId: 'E1', name: 'Driver', kind: 'persona' }, // T1
    { type: 'addTheme', epicId: 'E1', name: 'Fairness', kind: 'rule' }, // T2
    { type: 'tick', featureId: 'F1', themeId: 'T1', on: true },
    { type: 'tick', featureId: 'F1', themeId: 'T2', on: true },
    { type: 'tick', featureId: 'F2', themeId: 'T1', on: true },
    { type: 'addFeature', epicId: 'E2', name: 'Share GPS' }, // F3
    { type: 'addTheme', epicId: 'E2', name: 'Rider', kind: 'persona' }, // T3
    { type: 'tick', featureId: 'F3', themeId: 'T3', on: true },
  ];
}

/** Both epics in Estimate, all features estimated. F1 ROI > F2 ROI. */
export function estimated() {
  return [
    ...mapped(),
    { type: 'advanceEpic', epicId: 'E1' },
    { type: 'advanceEpic', epicId: 'E2' },
    { type: 'estimate', featureId: 'F1', budget: 5, value: 13 },
    { type: 'estimate', featureId: 'F2', budget: 3, value: 5 },
    { type: 'estimate', featureId: 'F3', budget: 8, value: 21 },
  ];
}

/** E1 is the constraint, tiered F1 Bronze, F2 Silver, budget 13, committed. */
export function committed() {
  return [
    ...estimated(),
    { type: 'setConstraint', epicId: 'E1' },
    { type: 'tierFeature', featureId: 'F1', tier: 'bronze' },
    { type: 'tierFeature', featureId: 'F2', tier: 'silver' },
    { type: 'setReleaseBudget', epicId: 'E1', budget: 13 },
    { type: 'commitRelease', epicId: 'E1' },
  ];
}

/** F1 pulled, specified with scenarios S1 (T1), S2 (T2) and stories Y1, Y2. */
export function specified() {
  return [
    ...committed(),
    { type: 'pullFeature', featureId: 'F1' },
    { type: 'addScenario', featureId: 'F1', themeId: 'T1', given: 'demand exceeds drivers', when: 'a driver opens the app', then: 'the surge multiplier shows' }, // S1
    { type: 'addScenario', featureId: 'F1', themeId: 'T2', given: 'a surge', when: 'a rider books', then: 'the price is capped' }, // S2
    { type: 'addStory', scenarioId: 'S1', actor: 'driver', behavior: 'earn more at peak', want: 'to see surge zones' }, // Y1
    { type: 'addStory', scenarioId: 'S2', actor: 'rider', behavior: 'trust the price', want: 'a capped surge' }, // Y2
  ];
}

export function storiesDone() {
  const a = specified();
  for (const id of ['Y1', 'Y2']) for (let i = 0; i < 4; i++) a.push({ type: 'advanceStory', storyId: id });
  return a;
}

export function f1Released() {
  return [
    ...storiesDone(),
    { type: 'toFit', featureId: 'F1' },
    { type: 'passScenario', scenarioId: 'S1' },
    { type: 'passScenario', scenarioId: 'S2' },
    { type: 'releaseFeature', featureId: 'F1' },
  ];
}
