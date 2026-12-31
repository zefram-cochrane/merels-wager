import { test } from 'node:test';
import assert from 'node:assert/strict';
import { nextSteps } from '../src/guide.js';
import { build, created, canvasFilled, mapped, estimated, committed, specified, storiesDone, f1Released } from './helpers.js';

const first = (actions) => nextSteps(build(actions))[0];

test('the guide walks the method in order', () => {
  assert.match(first(created()).text, /^Breadth-first: answer WHY for Acquisition, Activation/);
  assert.match(first(canvasFilled()).text, /Choose the constraint/);
  assert.equal(first(mapped()).tab, 'canvas'); // constraint still not chosen
  assert.match(nextSteps(build(mapped())).at(-1).text, /move Acquisition, Activation to Estimate/);
  assert.equal(nextSteps(build(estimated().slice(0, -1))).at(-1).tab, 'bingo');
  assert.match(first([...estimated(), { type: 'setConstraint', epicId: 'E1' }]).text, /Release Refactoring/);
  assert.match(first([...committed()]).text, /Pull Surge price/);
  assert.match(first([...committed(), { type: 'pullFeature', featureId: 'F1' }]).text, /scenario for each tick/);
  assert.match(first(specified()).text, /test-first/);
  assert.match(first(storiesDone()).text, /send it to FIT/);
  assert.match(first(f1Released()).text, /Pull Driver alert/);
});
