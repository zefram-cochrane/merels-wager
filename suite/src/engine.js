// XSCALE product management rules engine.
//
// A product is its action log. `apply` takes a state and one action and returns a new
// state, or throws a RuleError naming the rule in RULES.md that the action breaks.
// Nothing here touches the DOM, storage or the clock, so the same engine runs in the
// browser, in tests and under an agent.

export const METRICS = ['Acquisition', 'Activation', 'Retention', 'Referral', 'Return'];
export const ROWS = ['why', 'who', 'how', 'what'];
export const ROW_PROMPTS = {
  why: 'Why does this metric suck, for the ecosystem as a whole?',
  who: 'Whose behaviour would have to change to fix it?',
  how: 'How would their behaviour have to change? By what analytics?',
  what: 'What do we have to build to cause that change?',
};
export const THEME_KINDS = ['persona', 'component', 'quality', 'rule'];
export const FIB = [1, 2, 3, 5, 8, 13, 21, 34, 55, 89];
export const MAX_RELEASE_FEATURE = 21;
export const TIERS = ['bronze', 'silver', 'gold'];
export const PATTERNS = {
  CAESAR: ['Create', 'Abort', 'Edit', 'Save', 'Accept', 'Request help with'],
  CRUDITE: ['Create', 'Read', 'Update', 'Delete', 'Import', 'Transform', 'Export'],
};
export const EPIC_STAGES = ['canvas', 'analyze', 'estimate', 'deliver', 'sit', 'science'];
export const FEATURE_STAGES = ['estimate', 'iteration', 'fit', 'released', 'done'];
export const STORY_STAGES = ['design', 'test', 'build', 'ci', 'done'];
const KINDS = { epic: 'epics', theme: 'themes', feature: 'features', scenario: 'scenarios', story: 'stories' };

export class RuleError extends Error {
  constructor(rule, detail) {
    super(`${rule}: ${detail}`);
    this.name = 'RuleError';
    this.rule = rule;
    this.detail = detail;
  }
}

const fail = (rule, detail) => {
  throw new RuleError(rule, detail);
};
const need = (cond, rule, detail) => {
  if (!cond) fail(rule, detail);
};
const text = (v) => (typeof v === 'string' && v.trim() ? v.trim() : null);
const num = (id) => Number(String(id).slice(1));
const byId = (a, b) => num(a.id) - num(b.id);
const isOpen = (item) => item && item.status === 'open';

// ---------------------------------------------------------------- queries

export function openEpics(s) {
  return Object.values(s.epics).filter(isOpen);
}
export function epicFeatures(s, epicId) {
  return Object.values(s.features).filter((f) => isOpen(f) && f.epicId === epicId).sort(byId);
}
export function epicThemes(s, epicId) {
  return Object.values(s.themes).filter((t) => isOpen(t) && t.epicId === epicId).sort(byId);
}
export function featureScenarios(s, featureId) {
  return Object.values(s.scenarios).filter((x) => isOpen(x) && x.featureId === featureId).sort(byId);
}
export function scenarioStories(s, scenarioId) {
  return Object.values(s.stories).filter((x) => isOpen(x) && x.scenarioId === scenarioId).sort(byId);
}
export function featureStories(s, featureId) {
  return Object.values(s.stories).filter((x) => isOpen(x) && x.featureId === featureId).sort(byId);
}

export function canvasComplete(s) {
  return openEpics(s).every((e) => ROWS.every((r) => text(e.cells[r])));
}

/** The first row that some open epic has not filled, or null when the canvas is complete. */
export function nextRow(s) {
  return ROWS.find((r) => openEpics(s).some((e) => !text(e.cells[r]))) ?? null;
}

export function roi(f) {
  if (f.budget == null || f.value == null) return null;
  return 1 + (f.value * f.value - f.budget) / (f.budget * f.budget);
}

/** Feature ids of an epic, highest priority first: cost-of-delay, then ROI, then age. */
export function priorityOrder(s, epicId) {
  return epicFeatures(s, epicId)
    .sort((a, b) => {
      if (!!a.cod !== !!b.cod) return a.cod ? -1 : 1;
      const ra = roi(a) ?? -Infinity;
      const rb = roi(b) ?? -Infinity;
      if (ra !== rb) return rb - ra;
      return num(a.id) - num(b.id);
    })
    .map((f) => f.id);
}

function epicReport(s, e) {
  const features = epicFeatures(s, e.id);
  const themes = epicThemes(s, e.id);
  const openThemeIds = new Set(themes.map((t) => t.id));
  const untickedFeatures = features.filter((f) => !f.ticks.some((t) => openThemeIds.has(t))).map((f) => f.id);
  const untickedThemes = themes.filter((t) => !features.some((f) => f.ticks.includes(t.id))).map((t) => t.id);
  const technicalCandidates =
    features.length < 2 ? [] : themes.filter((t) => features.every((f) => f.ticks.includes(t.id))).map((t) => t.id);
  const matrixClosed =
    !!text(e.release.goal) && features.length > 0 && themes.length > 0 && !untickedFeatures.length && !untickedThemes.length;
  return { matrixClosed, untickedFeatures, untickedThemes, technicalCandidates, features: features.length, themes: themes.length };
}

/** Everything the page needs to explain where the product stands. */
export function analysis(s) {
  const epics = {};
  for (const e of Object.values(s.epics)) epics[e.id] = epicReport(s, e);
  return { canvasComplete: canvasComplete(s), nextRow: nextRow(s), epics };
}

function inDelivery(s) {
  return (
    openEpics(s).some((e) => ['deliver', 'sit', 'science'].includes(e.stage)) ||
    Object.values(s.features).some((f) => isOpen(f) && ['iteration', 'fit'].includes(f.stage))
  );
}

/** Descriptive measures per iteration (M1). Never used to gate anything (M2). */
export function measures(s) {
  const rows = [];
  for (let i = 1; i <= s.iteration; i++) {
    const valueReleased = Object.values(s.features)
      .filter((f) => f.releasedIteration === i)
      .reduce((sum, f) => sum + (f.value ?? 0), 0);
    const ls = s.learnings.filter((l) => l.iteration === i);
    const pointsEliminated = ls.filter((l) => l.kind === 'eliminated').reduce((sum, l) => sum + l.points, 0);
    const prev = rows[i - 2];
    const workflow = prev ? valueReleased - prev.valueReleased : null;
    const learningFlow = prev && prev.workflow != null ? workflow - prev.workflow : null;
    rows.push({ iteration: i, valueReleased, workflow, learningFlow, learnings: ls.length, pointsEliminated });
  }
  return rows;
}

// ---------------------------------------------------------------- helpers for handlers

function get(s, kind, id) {
  const item = s[KINDS[kind]][id];
  need(item, 'L1', `there is no ${kind} ${id}`);
  return item;
}
function getOpen(s, kind, id, rule = 'X1') {
  const item = get(s, kind, id);
  need(isOpen(item), rule, `${kind} ${id} has been eliminated`);
  return item;
}
function nextId(s, prefix) {
  s.seq[prefix] += 1;
  return `${prefix}${s.seq[prefix]}`;
}
function learn(s, action, entry) {
  s.learnings.push({ at: action.at, iteration: s.iteration, ...entry });
}
function newRelease(number) {
  return { number, goal: '', budget: null, features: [], committed: false };
}
function makeFeature(s, epicId, name, extra = {}) {
  const id = nextId(s, 'F');
  s.features[id] = {
    id, epicId, name, ticks: [], budget: null, value: null, cod: null, tier: null,
    stage: 'estimate', status: 'open', technical: false, splitFrom: null, releasedIteration: null, ...extra,
  };
  return s.features[id];
}
function analysable(e, rule) {
  need(['analyze', 'estimate'].includes(e.stage), rule, `epic ${e.id} is in ${e.stage}; features and themes change only in Analyze or Estimate`);
}

// Elimination with cascade. Returns feature points not spent (work not done).
function drop(s, kind, item) {
  item.status = 'eliminated';
  let points = 0;
  if (kind === 'epic') {
    for (const t of epicThemes(s, item.id)) drop(s, 'theme', t);
    for (const f of epicFeatures(s, item.id)) points += drop(s, 'feature', f);
    if (s.constraint === item.id) s.constraint = null;
  } else if (kind === 'feature') {
    for (const sc of featureScenarios(s, item.id)) drop(s, 'scenario', sc);
    const rel = s.epics[item.epicId].release;
    rel.features = rel.features.filter((id) => id !== item.id);
    if (!['released', 'done'].includes(item.stage)) points += item.budget ?? 0;
  } else if (kind === 'theme') {
    for (const f of Object.values(s.features)) f.ticks = f.ticks.filter((t) => t !== item.id);
    for (const sc of Object.values(s.scenarios)) if (isOpen(sc) && sc.themeId === item.id) drop(s, 'scenario', sc);
  } else if (kind === 'scenario') {
    for (const st of scenarioStories(s, item.id)) drop(s, 'story', st);
  }
  return points;
}

// ---------------------------------------------------------------- action handlers

const handlers = {
  create(s, a) {
    const suckage = text(a.suckage);
    need(suckage, 'C1', 'a product starts with what sucks, in one line');
    const metrics = a.metrics ?? METRICS;
    need(Array.isArray(metrics) && metrics.length > 0, 'C2', 'the canvas needs at least one pirate metric');
    const names = metrics.map(text);
    need(names.every(Boolean), 'C2', 'every pirate metric needs a name');
    const featureWip = a.settings?.featureWip ?? 1;
    need(Number.isInteger(featureWip) && featureWip >= 1, 'D4', 'the work-in-progress limit must be a whole number of at least 1');
    Object.assign(s, {
      product: { suckage, created: a.at },
      settings: { featureWip },
      epics: {}, themes: {}, features: {}, scenarios: {}, stories: {},
      constraint: null, iteration: 1, learnings: [],
      seq: { E: 0, T: 0, F: 0, S: 0, Y: 0 },
      log: [],
    });
    for (const metric of names) {
      const id = nextId(s, 'E');
      s.epics[id] = { id, metric, cells: { why: '', who: '', how: '', what: '' }, stage: 'canvas', status: 'open', release: newRelease(1) };
    }
  },

  setSuckage(s, a) {
    const t = text(a.text);
    need(t, 'C1', 'the suckage cannot be blank');
    s.product.suckage = t;
  },

  fillCell(s, a) {
    const e = getOpen(s, 'epic', a.epicId, 'C5');
    const r = ROWS.indexOf(a.row);
    need(r >= 0, 'C3', `rows are ${ROWS.join(', ')}`);
    const t = text(a.text);
    need(t, 'C5', 'a canvas cell cannot be blank');
    need(e.stage === 'canvas', 'C5', `epic ${e.id} has left the canvas; its cells come back after Science`);
    if (r > 0) {
      const prev = ROWS[r - 1];
      const behind = openEpics(s).filter((x) => !text(x.cells[prev]));
      need(!behind.length, 'C4', `breadth-first: fill ${prev} for ${behind.map((x) => x.metric).join(', ')} before any ${a.row}`);
    }
    e.cells[a.row] = t;
  },

  setConstraint(s, a) {
    const e = getOpen(s, 'epic', a.epicId);
    need(canvasComplete(s), 'K1', 'the constraint is chosen on a complete canvas');
    if (s.constraint === e.id) return;
    need(!inDelivery(s), 'K2', 'finish or eliminate the work in delivery before moving the constraint');
    s.constraint = e.id;
  },

  setReleaseGoal(s, a) {
    const e = getOpen(s, 'epic', a.epicId);
    need(['canvas', 'analyze', 'estimate'].includes(e.stage), 'A6', 'the release goal is set before the release is committed');
    const t = text(a.goal);
    need(t, 'A6', 'the release goal cannot be blank');
    e.release.goal = t;
  },

  setReleaseBudget(s, a) {
    const e = getOpen(s, 'epic', a.epicId);
    need(Number.isInteger(a.budget) && a.budget >= 1, 'R4', 'the release budget is a whole number of feature points');
    need(['analyze', 'estimate'].includes(e.stage), 'R4', 'the release budget is set in Analyze or Estimate');
    e.release.budget = a.budget;
  },

  advanceEpic(s, a) {
    const e = getOpen(s, 'epic', a.epicId);
    switch (e.stage) {
      case 'canvas':
        need(canvasComplete(s), 'A1', 'breadth-first: complete the whole canvas before analysing any epic');
        e.stage = 'analyze';
        return;
      case 'analyze': {
        need(text(e.release.goal), 'A6', `epic ${e.id} needs a release goal`);
        const rep = epicReport(s, e);
        need(rep.features > 0 && rep.themes > 0, 'A7', `epic ${e.id} needs at least one feature and one theme`);
        need(!rep.untickedFeatures.length, 'A7', `features ${rep.untickedFeatures.join(', ')} have no ticks: tick or eliminate them`);
        need(!rep.untickedThemes.length, 'A7', `themes ${rep.untickedThemes.join(', ')} have no ticks: tick or eliminate them`);
        const behind = openEpics(s).filter((x) => x.stage === 'canvas' || (x.stage === 'analyze' && !epicReport(s, x).matrixClosed));
        need(!behind.length, 'A9', `breadth-first: map ${behind.map((x) => x.metric).join(', ')} before estimating any epic`);
        e.stage = 'estimate';
        return;
      }
      case 'estimate':
        fail('R7', 'an epic leaves Estimate by committing its release');
        return;
      case 'deliver': {
        const fs = epicFeatures(s, e.id);
        const bronzeLeft = fs.filter((f) => e.release.features.includes(f.id) && f.tier === 'bronze' && f.stage !== 'released');
        need(!bronzeLeft.length, 'D11', `Bronze features ${bronzeLeft.map((f) => f.id).join(', ')} are not released`);
        const flying = fs.filter((f) => ['iteration', 'fit'].includes(f.stage));
        need(!flying.length, 'D11', `features ${flying.map((f) => f.id).join(', ')} are still in flight`);
        e.stage = 'sit';
        return;
      }
      case 'sit':
        e.stage = 'science';
        return;
      default:
        fail('S1', 'record what Science measured to close the loop');
    }
  },

  addFeature(s, a) {
    const e = getOpen(s, 'epic', a.epicId);
    analysable(e, 'A2');
    const name = text(a.name);
    need(name, 'A2', 'a feature needs a name');
    makeFeature(s, e.id, name, { technical: !!a.technical });
  },

  seedFeatures(s, a) {
    const e = getOpen(s, 'epic', a.epicId);
    analysable(e, 'A2');
    const verbs = PATTERNS[a.pattern];
    need(verbs, 'A3', `patterns are ${Object.keys(PATTERNS).join(' and ')}`);
    const object = text(a.object);
    need(object, 'A3', 'name the object the pattern acts on');
    for (const v of verbs) makeFeature(s, e.id, `${v} ${object}`);
  },

  addTheme(s, a) {
    const e = getOpen(s, 'epic', a.epicId);
    analysable(e, 'A2');
    need(THEME_KINDS.includes(a.kind), 'A4', `theme kinds are ${THEME_KINDS.join(', ')}`);
    const name = text(a.name);
    need(name, 'A4', 'a theme needs a name');
    const id = nextId(s, 'T');
    s.themes[id] = { id, epicId: e.id, name, kind: a.kind, status: 'open' };
  },

  tick(s, a) {
    const f = getOpen(s, 'feature', a.featureId);
    const t = getOpen(s, 'theme', a.themeId);
    need(f.epicId === t.epicId, 'A5', 'a feature is ticked only against themes of its own epic');
    analysable(s.epics[f.epicId], 'A2');
    const ticks = new Set(f.ticks);
    if (a.on) ticks.add(t.id);
    else ticks.delete(t.id);
    f.ticks = [...ticks].sort((x, y) => num(x) - num(y));
  },

  estimate(s, a) {
    const f = getOpen(s, 'feature', a.featureId);
    need(s.epics[f.epicId].stage === 'estimate' && f.stage === 'estimate', 'E2', 'features are estimated while their epic is in Estimate');
    need(FIB.includes(a.budget) && FIB.includes(a.value), 'E1', `budget and value are Fibonacci numbers: ${FIB.join(', ')}`);
    f.budget = a.budget;
    f.value = a.value;
  },

  setCod(s, a) {
    const f = getOpen(s, 'feature', a.featureId);
    need(s.epics[f.epicId].stage === 'estimate', 'E5', 'cost of delay is set in Estimate');
    if (a.reason === null) {
      f.cod = null;
      return;
    }
    const why = text(a.reason);
    need(why, 'E5', 'say which technical dependency or business force trumps ROI');
    f.cod = why;
  },

  splitFeature(s, a) {
    const f = getOpen(s, 'feature', a.featureId);
    need(s.epics[f.epicId].stage === 'estimate' && f.stage === 'estimate', 'E2', 'features are split in Estimate');
    need(Array.isArray(a.parts) && a.parts.length >= 2, 'E4', 'a split makes at least two features');
    const seen = [];
    for (const p of a.parts) {
      need(text(p.name), 'E4', 'every part needs a name');
      need(Array.isArray(p.themeIds) && p.themeIds.length > 0, 'E4', 'every part takes at least one tick');
      seen.push(...p.themeIds);
    }
    const unique = new Set(seen);
    need(unique.size === seen.length, 'E4', 'each tick goes to exactly one part');
    need(unique.size === f.ticks.length && f.ticks.every((t) => unique.has(t)), 'E4', `the parts must divide the ticks ${f.ticks.join(', ')} between them`);
    const ids = a.parts.map((p) => makeFeature(s, f.epicId, text(p.name), { ticks: [...p.themeIds].sort((x, y) => num(x) - num(y)), splitFrom: f.id }).id);
    drop(s, 'feature', f);
    learn(s, a, { kind: 'split', ref: { kind: 'feature', id: f.id }, text: `Split into ${ids.join(', ')}`, points: 0 });
  },

  tierFeature(s, a) {
    const f = getOpen(s, 'feature', a.featureId);
    need(a.tier === null || TIERS.includes(a.tier), 'R1', 'tiers are bronze, silver and gold');
    need(s.epics[f.epicId].stage === 'estimate' && f.stage === 'estimate', 'R1', 'features are tiered in Estimate, before the release is committed');
    if (a.tier) {
      need(f.budget != null, 'R5', 'play Business Bingo on this feature before tiering it');
      need(f.budget <= MAX_RELEASE_FEATURE, 'E4', `${f.budget} points is over ${MAX_RELEASE_FEATURE}: split it by theme`);
    }
    f.tier = a.tier;
  },

  commitRelease(s, a) {
    const e = getOpen(s, 'epic', a.epicId);
    need(e.stage === 'estimate', 'R7', 'only an epic in Estimate commits a release');
    need(s.constraint === e.id, 'R6', 'strict YAGNI: only the constraint commits a release');
    const unestimated = Object.values(s.features).filter(
      (f) => isOpen(f) && f.stage === 'estimate' && !['canvas', 'analyze'].includes(s.epics[f.epicId].stage) && (f.budget == null || f.value == null),
    );
    need(!unestimated.length, 'R5', `breadth-first: estimate ${unestimated.map((f) => f.id).join(', ')} first`);
    const fs = epicFeatures(s, e.id).filter((f) => f.stage === 'estimate');
    const untiered = fs.filter((f) => !f.tier);
    need(!untiered.length, 'R1', `tier ${untiered.map((f) => f.id).join(', ')} first`);
    const big = fs.filter((f) => f.tier !== 'gold' && f.budget > MAX_RELEASE_FEATURE);
    need(!big.length, 'E4', `split ${big.map((f) => f.id).join(', ')} by theme`);
    const losers = fs.filter((f) => f.value < f.budget && !f.cod);
    need(!losers.length, 'E6', `${losers.map((f) => f.id).join(', ')} cost more than they return: eliminate them or flag cost of delay`);
    const order = priorityOrder(s, e.id).map((id) => s.features[id]).filter((f) => f.stage === 'estimate');
    const firstOther = order.findIndex((f) => f.tier !== 'bronze');
    need(firstOther < 0 || order.slice(firstOther).every((f) => f.tier !== 'bronze'), 'R2', 'Bronze must sit above everything else in priority order');
    const tier = (t) => order.filter((f) => f.tier === t);
    const [bronze, silver, gold] = TIERS.map(tier);
    need(bronze.length > 0, 'R3', 'a release needs Bronze: what can the goal not be met without?');
    need(!gold.length || silver.length, 'R3', 'Gold needs Silver');
    const points = (xs) => xs.reduce((sum, f) => sum + f.budget, 0);
    need(e.release.budget != null, 'R4', 'set the release budget in feature points');
    need(points(bronze) <= e.release.budget, 'R4', `Bronze needs ${points(bronze)} points but the budget is ${e.release.budget}: split the goal or eliminate features`);
    const take = points(bronze) + points(silver) <= e.release.budget ? [...bronze, ...silver] : bronze;
    e.release.features = take.map((f) => f.id);
    e.release.committed = true;
    e.stage = 'deliver';
  },

  pullFeature(s, a) {
    const f = getOpen(s, 'feature', a.featureId);
    const e = s.epics[f.epicId];
    need(s.constraint === e.id && e.stage === 'deliver' && e.release.features.includes(f.id) && f.stage === 'estimate', 'D1', 'only an unpulled feature of the constraint\'s committed release can be pulled');
    const inRelease = e.release.features.map((id) => s.features[id]);
    if (f.tier === 'silver') {
      const left = inRelease.filter((x) => x.tier === 'bronze' && x.stage !== 'released');
      need(!left.length, 'D2', `release Bronze first: ${left.map((x) => x.id).join(', ')}`);
    }
    const order = priorityOrder(s, e.id);
    const ahead = inRelease.filter((x) => x.tier === f.tier && x.stage === 'estimate' && order.indexOf(x.id) < order.indexOf(f.id));
    need(!ahead.length, 'D3', `depth-first in priority order: pull ${ahead.map((x) => x.id).join(', ')} first`);
    const wip = epicFeatures(s, e.id).filter((x) => x.stage === 'iteration').length;
    need(wip < s.settings.featureWip, 'D4', `work in progress is limited to ${s.settings.featureWip} feature(s) per epic`);
    f.stage = 'iteration';
  },

  addScenario(s, a) {
    const f = getOpen(s, 'feature', a.featureId);
    need(f.stage === 'iteration', 'D5', 'scenarios are written just in time, for a feature in Iteration');
    need(f.ticks.includes(a.themeId) && isOpen(s.themes[a.themeId]), 'D5', 'a scenario expands one of the feature\'s ticks');
    const [given, when, then] = [text(a.given), text(a.when), text(a.then)];
    need(given && when && then, 'D5', 'a scenario needs Given, When and Then');
    const id = nextId(s, 'S');
    s.scenarios[id] = { id, featureId: f.id, themeId: a.themeId, given, when, then, passing: false, status: 'open' };
  },

  addStory(s, a) {
    const sc = getOpen(s, 'scenario', a.scenarioId);
    const f = s.features[sc.featureId];
    need(f.stage === 'iteration', 'D6', 'stories are added to a feature in Iteration');
    const [actor, behavior, want] = [text(a.actor), text(a.behavior), text(a.want)];
    need(actor && behavior && want, 'D6', 'a story needs As a, In order to, and I want');
    const id = nextId(s, 'Y');
    s.stories[id] = { id, scenarioId: sc.id, featureId: f.id, actor, behavior, want, stage: 'design', status: 'open' };
  },

  advanceStory(s, a) {
    const st = getOpen(s, 'story', a.storyId);
    need(s.features[st.featureId].stage === 'iteration', 'D7', 'stories move while their feature is in Iteration');
    const i = STORY_STAGES.indexOf(st.stage);
    need(i < STORY_STAGES.length - 1, 'D7', 'this story is done');
    st.stage = STORY_STAGES[i + 1];
  },

  toFit(s, a) {
    const f = getOpen(s, 'feature', a.featureId);
    need(f.stage === 'iteration', 'D8', 'only a feature in Iteration goes to FIT');
    const scs = featureScenarios(s, f.id);
    const bare = f.ticks.filter((t) => !scs.some((sc) => sc.themeId === t));
    need(!bare.length, 'D8', `ticks ${bare.join(', ')} have no scenario`);
    const storyless = scs.filter((sc) => !scenarioStories(s, sc.id).length);
    need(!storyless.length, 'D8', `scenarios ${storyless.map((x) => x.id).join(', ')} have no story`);
    const open = featureStories(s, f.id).filter((st) => st.stage !== 'done');
    need(!open.length, 'D8', `stories ${open.map((x) => x.id).join(', ')} are not done`);
    f.stage = 'fit';
  },

  passScenario(s, a) {
    const sc = getOpen(s, 'scenario', a.scenarioId);
    need(s.features[sc.featureId].stage === 'fit', 'D9', 'scenarios pass in FIT');
    sc.passing = true;
  },

  releaseFeature(s, a) {
    const f = getOpen(s, 'feature', a.featureId);
    need(f.stage === 'fit', 'D9', 'only a feature in FIT is released');
    const failing = featureScenarios(s, f.id).filter((sc) => !sc.passing);
    need(!failing.length, 'D9', `zero defect tolerance: ${failing.map((x) => x.id).join(', ')} not passing`);
    f.stage = 'released';
    f.releasedIteration = s.iteration;
  },

  rejectFeature(s, a) {
    const f = getOpen(s, 'feature', a.featureId);
    need(f.stage === 'fit', 'D10', 'only a feature in FIT is rejected');
    const why = text(a.reason);
    need(why, 'D10', 'say what failed');
    f.stage = 'iteration';
    for (const sc of featureScenarios(s, f.id)) sc.passing = false;
    learn(s, a, { kind: 'rejected', ref: { kind: 'feature', id: f.id }, text: why, points: 0 });
  },

  recordScience(s, a) {
    const e = getOpen(s, 'epic', a.epicId, 'S1');
    need(e.stage === 'science', 'S1', 'Science follows SIT');
    const metric = text(a.metric);
    const learning = text(a.learning);
    need(metric && learning, 'S1', 'record the metric and what was learned');
    need(Number.isFinite(a.before) && Number.isFinite(a.after), 'S1', 'record the metric before and after as numbers');
    learn(s, a, { kind: 'science', ref: { kind: 'epic', id: e.id }, metric, before: a.before, after: a.after, text: learning, release: e.release.number, points: 0 });
    for (const f of epicFeatures(s, e.id)) {
      if (f.stage === 'released') f.stage = 'done';
      else f.tier = null;
    }
    e.release = newRelease(e.release.number + 1);
    e.stage = 'canvas';
    if (s.constraint === e.id) s.constraint = null;
  },

  eliminate(s, a) {
    need(KINDS[a.kind], 'X1', `items are ${Object.keys(KINDS).join(', ')}`);
    const why = text(a.reason);
    need(why, 'X1', 'say why: the reason is the learning');
    const item = getOpen(s, a.kind, a.id);
    if (a.kind === 'epic') need(openEpics(s).length > 1, 'X3', 'the last open epic cannot be eliminated');
    const points = drop(s, a.kind, item);
    learn(s, a, { kind: 'eliminated', ref: { kind: a.kind, id: a.id }, text: why, points });
  },

  closeIteration(s) {
    s.iteration += 1;
  },
};

export const ACTIONS = Object.keys(handlers);

// ---------------------------------------------------------------- the record

export function apply(state, action) {
  need(action && typeof action === 'object', 'L1', 'an action is an object');
  need(Number.isFinite(action.at), 'L3', 'every action carries its time');
  const handler = Object.hasOwn(handlers, action.type) ? handlers[action.type] : null;
  need(handler, 'L1', `unknown action ${action.type}`);
  if (action.type === 'create') need(state == null, 'L1', 'a product is created once');
  else need(state != null, 'L1', 'create a product first');
  const s = state == null ? {} : structuredClone(state);
  handler(s, action);
  s.log.push(structuredClone(action));
  return s;
}

/** The rule an action would break, or null if it would be applied. */
export function check(state, action) {
  try {
    apply(state, action);
    return null;
  } catch (err) {
    if (err instanceof RuleError) return err;
    throw err;
  }
}

export function replay(log) {
  need(Array.isArray(log) && log.length > 0, 'L1', 'a product log is a non-empty list of actions');
  let s = null;
  log.forEach((action, i) => {
    try {
      s = apply(s, action);
    } catch (err) {
      if (err instanceof RuleError) throw new RuleError(err.rule, `action ${i + 1} (${action?.type}): ${err.detail}`);
      throw err;
    }
  });
  return s;
}

export function undo(state) {
  return state.log.length > 1 ? replay(state.log.slice(0, -1)) : state;
}
