// What the method asks for next. Advice only: the engine is what enforces the rules.
import {
  ROWS, openEpics, canvasComplete, nextRow, analysis, epicFeatures, featureScenarios,
  scenarioStories, featureStories, priorityOrder,
} from './engine.js';

const names = (es) => es.map((e) => e.metric).join(', ');

export function nextSteps(s) {
  const steps = [];
  const add = (tab, text) => steps.push({ tab, text });
  const epics = openEpics(s);
  const rep = analysis(s).epics;

  if (!canvasComplete(s)) {
    const row = nextRow(s);
    const behind = epics.filter((e) => !e.cells[row]);
    add('canvas', `Breadth-first: answer ${row.toUpperCase()} for ${names(behind)} before any ${ROWS[ROWS.indexOf(row) + 1]?.toUpperCase() ?? 'analysis'}. Eliminate a metric if it doesn't suck.`);
    return steps;
  }
  if (!s.constraint) add('canvas', 'Choose the constraint: the one pirate metric whose suckage is the bottleneck now. Work on any other is premature.');

  const onCanvas = epics.filter((e) => e.stage === 'canvas');
  if (onCanvas.length) add('canvas', `Move ${names(onCanvas)} into Analyze.`);

  const analysing = epics.filter((e) => e.stage === 'analyze');
  for (const e of analysing) {
    const r = rep[e.id];
    if (!e.release.goal) add('map', `${e.metric}: set the release goal.`);
    else if (!r.features || !r.themes) add('map', `${e.metric}: add features (try CAESAR or CRUDITE) and themes (personas, components, qualities, rules).`);
    else if (r.untickedFeatures.length) add('map', `${e.metric}: ${r.untickedFeatures.length} feature(s) have no ticks. Tick them or eliminate them.`);
    else if (r.untickedThemes.length) add('map', `${e.metric}: ${r.untickedThemes.length} theme(s) have no ticks. Tick or eliminate them.`);
  }
  if (analysing.length && !onCanvas.length && analysing.every((e) => rep[e.id].matrixClosed)) {
    add('map', `Every matrix is closed: move ${names(analysing)} to Estimate.`);
  }
  if (steps.length > 1 || analysing.length || onCanvas.length) return steps;

  const estimating = epics.filter((e) => e.stage === 'estimate');
  const unestimated = estimating.flatMap((e) => epicFeatures(s, e.id).filter((f) => f.stage === 'estimate' && f.budget == null));
  if (unestimated.length) {
    add('bingo', `Business Bingo: estimate budget and value for ${unestimated.length} feature(s), across every epic.`);
    return steps;
  }
  const c = s.constraint && s.epics[s.constraint];
  if (!c) return steps;
  if (c.stage === 'estimate') {
    const fs = epicFeatures(s, c.id).filter((f) => f.stage === 'estimate');
    const big = fs.filter((f) => f.budget > 21);
    const losers = fs.filter((f) => f.value < f.budget && !f.cod);
    if (big.length) add('bingo', `${c.metric}: split ${big.length} feature(s) over 21 points by theme.`);
    if (losers.length) add('bingo', `${c.metric}: ${losers.length} feature(s) cost more than they return. Eliminate them, or flag cost of delay.`);
    if (fs.some((f) => !f.tier)) add('release', `${c.metric}: Release Refactoring. Top-down, ask "could we hit the goal without this?"`);
    if (c.release.budget == null) add('release', `${c.metric}: set the release budget in feature points.`);
    if (!steps.length) add('release', `${c.metric}: commit the release.`);
  } else if (c.stage === 'deliver') {
    const inRel = c.release.features.map((id) => s.features[id]).filter((f) => f.status === 'open');
    for (const f of inRel.filter((x) => x.stage === 'iteration')) {
      const scs = featureScenarios(s, f.id);
      const bare = f.ticks.filter((t) => !scs.some((x) => x.themeId === t));
      if (bare.length) add('kanban', `${f.name}: write a Given/When/Then scenario for each tick (${bare.length} left).`);
      else if (scs.some((x) => !scenarioStories(s, x.id).length)) add('kanban', `${f.name}: add a story to every scenario.`);
      else if (featureStories(s, f.id).some((x) => x.stage !== 'done')) add('kanban', `${f.name}: move stories test-first through Test, Build and CI.`);
      else add('kanban', `${f.name}: send it to FIT.`);
    }
    for (const f of inRel.filter((x) => x.stage === 'fit')) add('kanban', `${f.name}: run its scenarios in FIT, then release it or reject it.`);
    if (!steps.length) {
      const order = priorityOrder(s, c.id);
      const bronzeLeft = inRel.some((f) => f.tier === 'bronze' && f.stage !== 'released');
      const next = inRel
        .filter((f) => f.stage === 'estimate' && (f.tier === 'bronze' || !bronzeLeft))
        .sort((a, b) => order.indexOf(a.id) - order.indexOf(b.id))[0];
      if (next) add('kanban', `Pull ${next.name} into the iteration.`);
      else add('kanban', `${c.metric}: Bronze is released. Move the epic to SIT.`);
    }
  } else if (c.stage === 'sit') {
    add('kanban', `${c.metric}: pass system integration to reach Science.`);
  } else if (c.stage === 'science') {
    add('learning', `${c.metric}: record what Science measured and learned. That closes the loop.`);
  }
  return steps;
}
