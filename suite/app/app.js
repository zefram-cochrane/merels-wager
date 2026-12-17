// The web page. It holds no rules of its own: every change goes through the engine,
// and every button the engine would refuse is disabled with the rule as its tooltip.
import {
  apply, check, undo, ROWS, ROW_PROMPTS, METRICS, FIB, TIERS, THEME_KINDS, PATTERNS, STORY_STAGES,
  openEpics, epicFeatures, epicThemes, featureScenarios, scenarioStories, featureStories, roi, priorityOrder,
  analysis, measures, MAX_RELEASE_FEATURE,
} from '../src/engine.js';
import { serialize, parse, Library } from '../src/store.js';
import { nextSteps } from '../src/guide.js';

// Storage can be missing or refused (private windows, sandboxed frames): fall back to memory.
function storage() {
  try {
    const ls = window.localStorage;
    ls.setItem('xscale-pm:probe', '1');
    ls.removeItem('xscale-pm:probe');
    return ls;
  } catch {
    const m = new Map();
    return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)) };
  }
}
const lib = new Library(storage());
let state = null;
let productId = null;
let tab = 'canvas';
let selectedFeature = null;
const pending = {}; // half-entered Bingo estimates, kept out of the state until both numbers exist

const TABS = [
  ['canvas', '1 Pirate Canvas'],
  ['map', '2 Behavior Map'],
  ['bingo', '3 Business Bingo'],
  ['release', '4 Release Refactoring'],
  ['kanban', '5 3D Kanban'],
  ['learning', '6 Science & Learning'],
];

// ------------------------------------------------------------------ DOM helpers (no innerHTML)

function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props ?? {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2).toLowerCase(), v);
    else if (k === 'class') el.className = v;
    else if (k === 'value') el.value = v;
    else if (v === true) el.setAttribute(k, '');
    else el.setAttribute(k, v);
  }
  for (const c of children.flat(Infinity)) {
    if (c == null || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}
const $ = (id) => document.getElementById(id);

function toast(message, kind = 'error') {
  const t = $('toast');
  t.textContent = message;
  t.className = `toast ${kind}`;
  t.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => (t.hidden = true), 6000);
}

function explain(err) {
  return `Rule ${err.rule}: ${err.detail}`;
}

/** In-page replacement for the browser's prompt dialog, which sandboxed pages refuse. */
function ask(question, then) {
  const input = h('textarea', { rows: 3, 'aria-label': question });
  const close = () => overlay.remove();
  const overlay = h('div', { class: 'overlay', onclick: (ev) => ev.target === overlay && close() },
    h('form', { class: 'card dialog', onsubmit: (ev) => { ev.preventDefault(); close(); then(input.value); } },
      h('h3', {}, question), input,
      h('div', { class: 'actions' }, h('button', { type: 'submit', class: 'primary' }, 'OK'), h('button', { type: 'button', onclick: close }, 'Cancel'))));
  document.body.append(overlay);
  input.focus();
}

// ------------------------------------------------------------------ actions

function act(action, quiet = false) {
  const a = { at: Date.now(), ...action };
  try {
    state = apply(state, a);
  } catch (err) {
    if (err.name === 'RuleError') {
      if (!quiet) toast(explain(err));
      return false;
    }
    throw err;
  }
  lib.save(productId, state);
  render();
  return true;
}

/** A button wired to one action, disabled with the rule's explanation if the engine would refuse it. */
function actionButton(label, action, props = {}) {
  const err = state ? check(state, { at: Date.now(), ...action }) : null;
  return h('button', {
    ...props,
    disabled: !!err,
    title: err ? explain(err) : props.title,
    onclick: () => act(typeof action === 'function' ? action() : action),
  }, label);
}

function eliminateButton(kind, id, label = 'Eliminate') {
  return h('button', {
    class: 'eliminate',
    title: 'Reductive: eliminate with a reason. The reason is logged as a learning.',
    onclick: () => {
      ask(`Why eliminate ${kind} ${id}? The reason is logged as a learning.`, (reason) => act({ type: 'eliminate', kind, id, reason }));
    },
  }, label);
}

function textForm(placeholder, onSubmit, { value = '', button = 'Add', disabledReason = null, wide = false } = {}) {
  const input = h('input', { type: 'text', placeholder, value, disabled: !!disabledReason, title: disabledReason, class: wide ? 'wide' : null });
  return h('form', {
    class: 'inline',
    onsubmit: (ev) => {
      ev.preventDefault();
      if (onSubmit(input.value)) input.value = '';
    },
  }, input, h('button', { type: 'submit', disabled: !!disabledReason, title: disabledReason }, button));
}

// ------------------------------------------------------------------ products

function newId() {
  return `p${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
}

function createProduct({ suckage, metrics, featureWip }) {
  const a = { at: Date.now(), type: 'create', suckage, metrics, settings: { featureWip } };
  try {
    const s = apply(null, a);
    productId = newId();
    state = s;
    lib.save(productId, state);
    tab = 'canvas';
    render();
  } catch (err) {
    if (err.name !== 'RuleError') throw err;
    toast(explain(err));
  }
}

function sample() {
  // The worked example from the XBA course (slides 133-137).
  createProduct({ suckage: 'Taxis suck', metrics: METRICS, featureWip: 1 });
  const cells = {
    why: ['Undersupply', 'Waiting', 'Poor service', 'Centralization', 'On-road costs'],
    who: ['Drivers', 'Drivers', 'Passengers', 'Dispatchers', 'Industry regulators'],
    how: ['More at peak', 'Share location', 'Rate rides', 'Automation', 'No special insurance'],
    what: ['Surge pricing', 'GPS sharing', '5-star feedback', 'Locale pub/sub', 'Lobbying workflow'],
  };
  for (const row of ROWS) cells[row].forEach((text, i) => act({ type: 'fillCell', epicId: `E${i + 1}`, row, text }, true));
}

async function loadOwnPlan() {
  // The single-page build carries the file inline; the plain build fetches it.
  const inline = window.XSCALE_SAMPLES?.['suite-v2'];
  if (inline) return loadText(JSON.stringify(inline));
  try {
    const res = await fetch('dogfood/suite-v2.xscale.json');
    loadText(await res.text());
  } catch {
    toast('Could not fetch the plan file.');
  }
}

function newProductView() {
  const suckage = h('input', { type: 'text', class: 'wide', placeholder: 'What sucks? e.g. "Waiting for elective surgery sucks"', required: true });
  const metrics = h('input', { type: 'text', class: 'wide', value: METRICS.join(', ') });
  const wip = h('input', { type: 'number', min: 1, value: 1 });
  return h('section', { class: 'card start' },
    h('h2', {}, 'Start with what sucks'),
    h('p', {}, 'XSCALE product management is iterative and reductive. You start from one line of suckage, map it across the pirate metrics breadth-first, then narrow, eliminating as you learn.'),
    h('form', {
      onsubmit: (ev) => {
        ev.preventDefault();
        createProduct({ suckage: suckage.value, metrics: metrics.value.split(',').map((m) => m.trim()), featureWip: Number(wip.value) });
      },
    },
    h('label', {}, 'Suckage', suckage),
    h('label', {}, 'Pirate metrics (one epic each)', metrics),
    h('label', {}, 'Features in an iteration at once, per epic', wip),
    h('button', { type: 'submit', class: 'primary' }, 'Create product')),
    h('p', {}, 'Or ', h('button', { onclick: sample }, 'load the "Taxis suck" example'), ' from the XBA course, or ',
      h('button', { onclick: loadOwnPlan }, "open the suite's own plan for its next version"), '.'));
}

// ------------------------------------------------------------------ 1. Pirate Canvas

function canvasView() {
  const epics = Object.values(state.epics);
  const head = h('tr', {}, h('th', { class: 'suck' }, state.product.suckage), epics.map((e) =>
    h('th', { class: e.status === 'open' ? (state.constraint === e.id ? 'constraint' : '') : 'gone' },
      e.metric, state.constraint === e.id ? h('span', { class: 'badge' }, 'constraint') : null)));
  const rows = ROWS.map((row) => h('tr', {},
    h('th', { class: 'row', title: ROW_PROMPTS[row] }, row[0].toUpperCase() + row.slice(1), h('small', {}, ROW_PROMPTS[row])),
    epics.map((e) => {
      if (e.status !== 'open') return h('td', { class: 'gone' }, e.cells[row] || '');
      const probe = { at: Date.now(), type: 'fillCell', epicId: e.id, row, text: 'x' };
      const err = check(state, probe);
      const editable = !err;
      const input = h('textarea', { rows: 2, class: 'grow', disabled: !editable, title: err ? explain(err) : ROW_PROMPTS[row], placeholder: editable ? ROW_PROMPTS[row] : '' }, e.cells[row] ?? '');
      input.addEventListener('input', () => fit(input));
      input.addEventListener('change', () => {
        if (input.value.trim() && input.value.trim() !== e.cells[row]) act({ type: 'fillCell', epicId: e.id, row, text: input.value });
      });
      return h('td', { class: editable ? 'open' : 'locked' }, input);
    })));
  const foot = h('tr', {}, h('th', {}, 'Epic'), epics.map((e) => h('td', { class: 'foot' },
    e.status !== 'open' ? h('em', {}, 'eliminated') : [
      h('div', {}, `Release ${e.release.number} · ${e.stage}`),
      actionButton('Constraint', { type: 'setConstraint', epicId: e.id }),
      e.stage === 'canvas' ? actionButton('Analyze →', { type: 'advanceEpic', epicId: e.id }) : null,
      eliminateButton('epic', e.id),
    ])));
  return h('section', {},
    h('div', { class: 'card' },
      h('h2', {}, 'Pirate Canvas'),
      h('p', {}, 'Start with what sucks. Answer each row for every metric before moving down: Why, then Who, then How, then What. Each column becomes an epic.'),
      textForm('Suckage', (v) => act({ type: 'setSuckage', text: v }), { value: state.product.suckage, button: 'Rename', wide: true })),
    h('table', { class: 'canvas' }, h('thead', {}, head), h('tbody', {}, rows), h('tfoot', {}, foot)));
}

// ------------------------------------------------------------------ 2. Behavior Map

function mapView() {
  const epics = openEpics(state).filter((e) => ['analyze', 'estimate'].includes(e.stage));
  const report = analysis(state).epics;
  if (!epics.length) return h('section', { class: 'card' }, h('h2', {}, 'Behavior Mapping'), h('p', {}, 'No epic is in Analyze yet. Complete the canvas and move epics into Analyze.'));
  return h('section', {}, epics.map((e) => {
    const fs = epicFeatures(state, e.id).filter((f) => f.stage === 'estimate');
    const ts = epicThemes(state, e.id);
    const r = report[e.id];
    const objectInput = h('input', { type: 'text', placeholder: 'object, e.g. referral' });
    const patternSelect = h('select', {}, Object.keys(PATTERNS).map((p) => h('option', { value: p }, p)));
    const themeName = h('input', { type: 'text', placeholder: 'theme name' });
    const themeKind = h('select', {}, THEME_KINDS.map((k) => h('option', { value: k }, k)));
    return h('div', { class: 'card epic' },
      h('h2', {}, `${e.metric} `, h('small', {}, `${e.cells.what} · release ${e.release.number} · ${e.stage}`)),
      h('p', { class: 'trace' }, `Why: ${e.cells.why} · Who: ${e.cells.who} · How: ${e.cells.how}`),
      textForm('Release goal for this epic', (v) => act({ type: 'setReleaseGoal', epicId: e.id, goal: v }), { value: e.release.goal, button: 'Set goal', wide: true }),
      h('div', { class: 'tools' },
        h('form', { class: 'inline', onsubmit: (ev) => { ev.preventDefault(); act({ type: 'seedFeatures', epicId: e.id, pattern: patternSelect.value, object: objectInput.value }); } },
          'Starter features: ', patternSelect, objectInput, h('button', { type: 'submit' }, 'Generate')),
        textForm('New feature', (v) => act({ type: 'addFeature', epicId: e.id, name: v })),
        h('form', { class: 'inline', onsubmit: (ev) => { ev.preventDefault(); if (act({ type: 'addTheme', epicId: e.id, name: themeName.value, kind: themeKind.value })) themeName.value = ''; } },
          themeName, themeKind, h('button', { type: 'submit' }, 'Add theme'))),
      h('table', { class: 'matrix' },
        h('thead', {}, h('tr', {}, h('th', {}, 'Feature \\ Theme'), ts.map((t) => h('th', { title: t.kind }, t.name, h('small', {}, t.kind), eliminateButton('theme', t.id, '×'))))),
        h('tbody', {}, fs.map((f) => h('tr', { class: f.ticks.length ? '' : 'warn' },
          h('th', {}, f.name, f.technical ? h('span', { class: 'badge' }, 'technical') : null, eliminateButton('feature', f.id, '×')),
          ts.map((t) => {
            const on = f.ticks.includes(t.id);
            const box = h('input', { type: 'checkbox', checked: on, title: 'Tick if everyone agrees acceptance criteria exist' });
            box.addEventListener('change', () => act({ type: 'tick', featureId: f.id, themeId: t.id, on: box.checked }));
            return h('td', {}, box);
          }))))),
      h('ul', { class: 'report' },
        r.untickedFeatures.length ? h('li', { class: 'warn' }, `Features with no ticks don't contribute: tick or eliminate ${r.untickedFeatures.map((id) => state.features[id].name).join(', ')}.`) : null,
        r.untickedThemes.length ? h('li', { class: 'warn' }, `Themes with no ticks: ${r.untickedThemes.map((id) => state.themes[id].name).join(', ')}.`) : null,
        r.technicalCandidates.map((id) => h('li', {}, `${state.themes[id].name} is ticked for every feature: break out a technical feature? `,
          actionButton('Add technical feature', { type: 'addFeature', epicId: e.id, name: `${state.themes[id].name} (technical)`, technical: true }))),
        h('li', {}, 'For each feature, is a theme missing? For each theme, is a feature missing? Does each feature really contribute to the release goal?')),
      e.stage === 'analyze' ? actionButton('Estimate →', { type: 'advanceEpic', epicId: e.id }, { class: 'primary' }) : null);
  }));
}

// ------------------------------------------------------------------ 3. Business Bingo

function fibSelect(value, onChange, label) {
  const sel = h('select', { 'aria-label': label }, h('option', { value: '' }, '–'), FIB.map((n) => h('option', { value: n, selected: n === value }, n)));
  sel.addEventListener('change', () => sel.value && onChange(Number(sel.value)));
  return sel;
}

function bingoView() {
  const epics = openEpics(state).filter((e) => e.stage === 'estimate');
  if (!epics.length) return h('section', { class: 'card' }, h('h2', {}, 'Business Bingo'), h('p', {}, 'No epic is in Estimate yet. Bingo starts once every matrix is closed.'));
  return h('section', {},
    h('div', { class: 'card' }, h('h2', {}, 'Business Bingo'),
      h('p', {}, `Budget is in feature points, an actual budget: pick three "budget bears" (a small, a mode, a big hairy one) and place every feature against them. Value the same way with three value bears. ROI = 1 + (Value² − Budget) / Budget². Anything over ${MAX_RELEASE_FEATURE} is split by theme.`)),
    epics.map((e) => {
      const order = priorityOrder(state, e.id).map((id) => state.features[id]).filter((f) => f.stage === 'estimate');
      return h('div', { class: 'card epic' },
        h('h3', {}, e.metric, state.constraint === e.id ? h('span', { class: 'badge' }, 'constraint') : null, h('small', {}, e.release.goal)),
        h('table', { class: 'bingo' },
          h('thead', {}, h('tr', {}, ['Priority', 'Feature', 'Ticks', 'Budget (FP)', 'Value', 'ROI', 'Cost of delay', ''].map((c) => h('th', {}, c)))),
          h('tbody', {}, order.map((f, i) => {
            const r = roi(f);
            const draft = { budget: f.budget, value: f.value, ...pending[f.id] };
            const est = (patch) => {
              Object.assign(draft, patch);
              if (draft.budget && draft.value) {
                if (act({ type: 'estimate', featureId: f.id, budget: draft.budget, value: draft.value })) delete pending[f.id];
              } else {
                pending[f.id] = draft;
              }
            };
            return h('tr', { class: (f.budget > MAX_RELEASE_FEATURE || (r != null && f.value < f.budget && !f.cod)) ? 'warn' : '' },
              h('td', {}, i + 1),
              h('td', {}, f.name),
              h('td', {}, f.ticks.map((t) => state.themes[t].name).join(', ')),
              h('td', {}, fibSelect(draft.budget, (budget) => est({ budget }), 'budget')),
              h('td', {}, fibSelect(draft.value, (value) => est({ value }), 'value')),
              h('td', {}, r == null ? '–' : r.toFixed(2)),
              h('td', {}, f.cod ? [h('span', { title: f.cod }, '✓ ', f.cod), ' ', actionButton('clear', { type: 'setCod', featureId: f.id, reason: null })]
                : h('button', { onclick: () => ask('Which technical dependency or business force trumps ROI?', (why) => act({ type: 'setCod', featureId: f.id, reason: why })) }, 'flag')),
              h('td', {},
                f.ticks.length > 1 ? actionButton('Split by theme', { type: 'splitFeature', featureId: f.id, parts: f.ticks.map((t) => ({ name: `${f.name}: ${state.themes[t].name}`, themeIds: [t] })) }) : null,
                eliminateButton('feature', f.id)));
          }))));
    }));
}

// ------------------------------------------------------------------ 4. Release Refactoring

function releaseView() {
  const epics = openEpics(state).filter((e) => ['estimate', 'deliver'].includes(e.stage));
  if (!epics.length) return h('section', { class: 'card' }, h('h2', {}, 'Release Refactoring'), h('p', {}, 'No epic is in Estimate yet.'));
  return h('section', {},
    h('div', { class: 'card' }, h('h2', {}, 'Release Refactoring'),
      h('p', {}, 'Per epic, top-down in priority order, ask: "Could we achieve the release goal without this feature?" If not, it is Bronze. When you run out of Bronze, ask: "Do we have a concrete reason to care whether this lands in this release or the next?" If so, Silver; otherwise Gold.'),
      h('p', {}, 'Strict YAGNI: only the constraint commits a release. It takes all of Bronze, Silver only as a whole group that fits the budget, and never Gold.')),
    epics.map((e) => {
      const fs = priorityOrder(state, e.id).map((id) => state.features[id]).filter((f) => f.stage === 'estimate' || e.release.features.includes(f.id));
      const sum = (t) => fs.filter((f) => f.tier === t);
      const fp = (xs) => xs.reduce((n, f) => n + (f.budget ?? 0), 0);
      const roiSum = (xs) => xs.reduce((n, f) => n + (roi(f) ?? 0), 0);
      const budget = h('input', { type: 'number', min: 1, value: e.release.budget ?? '', placeholder: 'FP' });
      return h('div', { class: 'card epic' },
        h('h3', {}, e.metric, state.constraint === e.id ? h('span', { class: 'badge' }, 'constraint') : null, h('small', {}, `Release ${e.release.number}: ${e.release.goal}`)),
        e.stage === 'deliver' ? h('p', {}, `Committed: ${e.release.features.map((id) => state.features[id].name).join(', ')}`) : [
          h('table', { class: 'release' },
            h('thead', {}, h('tr', {}, ['', 'Feature', 'FP', 'ROI', 'Tier'].map((c) => h('th', {}, c)))),
            h('tbody', {}, fs.map((f, i) => {
              const sel = h('select', {}, h('option', { value: '' }, '–'), TIERS.map((t) => h('option', { value: t, selected: f.tier === t }, t)));
              sel.addEventListener('change', () => act({ type: 'tierFeature', featureId: f.id, tier: sel.value || null }));
              return h('tr', { class: f.tier ?? '' }, h('td', {}, i + 1), h('td', {}, f.name, f.cod ? h('span', { class: 'badge', title: f.cod }, 'COD') : null), h('td', {}, f.budget ?? '–'), h('td', {}, roi(f)?.toFixed(2) ?? '–'), h('td', {}, sel));
            }))),
          h('p', {}, TIERS.map((t) => h('span', { class: `pill ${t}` }, `${t}: ${sum(t).length} features, ${fp(sum(t))} FP, ROI ${roiSum(sum(t)).toFixed(1)}`))),
          h('form', { class: 'inline', onsubmit: (ev) => { ev.preventDefault(); act({ type: 'setReleaseBudget', epicId: e.id, budget: Number(budget.value) }); } },
            'Release budget ', budget, ' feature points ', h('button', { type: 'submit' }, 'Set')),
          actionButton('Commit release →', { type: 'commitRelease', epicId: e.id }, { class: 'primary' }),
        ]);
    }));
}

// ------------------------------------------------------------------ 5. 3D Kanban

const COLUMNS = ['Canvas', 'Analyze', 'Estimate', 'Design', 'Test', 'Build', 'CI', 'FIT', 'SIT', 'Science'];
const col = (name) => COLUMNS.indexOf(name) + 2; // grid column (1 is the lane label)

function chip(kind, label, props = {}) {
  return h('div', { class: `chip ${kind}`, ...props }, label);
}

function kanbanView() {
  const cells = [];
  // One cell per grid position, so cards that share a column stack instead of overlapping.
  const slots = new Map();
  const place = (row, column, span, ...content) => {
    const key = `${row}:${column}`;
    if (!slots.has(key)) {
      const cell = h('div', { class: 'cell', style: `grid-row:${row};grid-column:${column} / span ${span}` });
      slots.set(key, cell);
      cells.push(cell);
    }
    slots.get(key).append(...content.flat(Infinity).filter(Boolean));
  };
  COLUMNS.forEach((c, i) => cells.push(h('div', { class: 'colhead', style: `grid-row:1;grid-column:${i + 2}` }, c)));
  cells.push(h('div', { class: 'band product', style: 'grid-row:2;grid-column:2 / span 10' }, 'Product in Portfolio: ', state.product.suckage));
  let row = 3;
  for (const e of openEpics(state)) {
    const lane = row;
    const fs = epicFeatures(state, e.id);
    const flying = fs.filter((f) => f.stage === 'iteration');
    const height = Math.max(1, flying.length);
    cells.push(h('div', { class: `lane ${state.constraint === e.id ? 'constraint' : ''}`, style: `grid-row:${lane} / span ${height + 1};grid-column:1` }, e.metric, h('small', {}, `release ${e.release.number}`)));
    const epicCard = chip('epic', e.cells.what || e.metric, { title: e.release.goal || '' });
    const stageCol = { canvas: 'Canvas', analyze: 'Analyze', estimate: 'Estimate', deliver: 'Estimate', sit: 'SIT', science: 'Science' }[e.stage];
    if (e.stage === 'sit') place(lane, col('SIT'), 1, epicCard, actionButton('SIT passes →', { type: 'advanceEpic', epicId: e.id }));
    else if (e.stage === 'science') place(lane, col('Science'), 1, epicCard, h('button', { onclick: () => { tab = 'learning'; render(); } }, 'Record →'));
    else if (e.stage !== 'deliver') place(lane, col(stageCol), 1, epicCard);
    else place(lane, col('Analyze'), 1, epicCard, h('div', { class: 'note' }, 'Epic in Stream: delivering'), actionButton('To SIT →', { type: 'advanceEpic', epicId: e.id }));

    // Features waiting in Estimate: the committed release in priority order, plus the rest.
    const waiting = priorityOrder(state, e.id).map((id) => state.features[id]).filter((f) => f.stage === 'estimate');
    if (waiting.length) place(lane, col('Estimate'), 1, waiting.map((f) => {
      const inRel = e.release.features.includes(f.id);
      return h('div', { class: `chip feature ${inRel ? '' : 'idle'} ${f.tier ?? ''}`, title: inRel ? 'committed' : 'not in a committed release (YAGNI)' },
        f.name, f.tier ? h('small', {}, f.tier) : null, inRel ? actionButton('Pull', { type: 'pullFeature', featureId: f.id }) : null);
    }));
    // Features in FIT, released ones as small ticks.
    const fit = fs.filter((f) => f.stage === 'fit');
    if (fit.length) place(lane, col('FIT'), 1, fit.map((f) => h('div', { class: 'chip feature', onclick: () => { selectedFeature = f.id; render(); } },
      f.name, featureScenarios(state, f.id).map((sc) => chip(`scenario ${sc.passing ? 'pass' : ''}`, sc.passing ? '✓' : '?', { title: `${sc.given} / ${sc.when} / ${sc.then}` })))));
    const done = fs.filter((f) => ['released', 'done'].includes(f.stage));
    if (done.length) place(lane, col('SIT'), 1, done.map((f) => chip('feature released', `✓ ${f.name}`)));
    // Story in Iteration: one sub-row per feature in flight.
    flying.forEach((f, i) => {
      const r = lane + 1 + i;
      const stories = featureStories(state, f.id);
      cells.push(h('div', { class: 'band iteration', style: `grid-row:${r};grid-column:${col('Design')} / span 4` }));
      place(r, col('Design'), 1, h('div', { class: `chip feature ${selectedFeature === f.id ? 'selected' : ''}`, onclick: () => { selectedFeature = f.id; render(); } }, f.name,
        h('small', {}, `${featureScenarios(state, f.id).length} scenarios`)));
      for (const stage of STORY_STAGES) {
        const here = stories.filter((st) => st.stage === stage);
        if (!here.length) continue;
        const column = stage === 'done' ? col('CI') : col(stage === 'ci' ? 'CI' : stage[0].toUpperCase() + stage.slice(1));
        place(r, column, 1, here.map((st) => h('div', { class: `chip story ${stage}`, title: `As a ${st.actor}, in order to ${st.behavior}, I want ${st.want}` },
          stage === 'done' ? '✓ ' : '', st.want, stage !== 'done' ? actionButton('→', { type: 'advanceStory', storyId: st.id }, { class: 'tiny' }) : null)));
      }
    });
    row += height + 1;
  }
  return h('section', {},
    h('div', { class: 'card' }, h('h2', {}, '3D Kanban'),
      h('p', {}, 'Product in Portfolio, Epic in Stream, Feature in Release, Story in Iteration. Only the constraint delivers; only committed Bronze (then Silver) is pulled, in priority order; stories go test-first. Click a feature to write its scenarios and stories.')),
    h('div', { class: 'board', style: `grid-template-rows: auto auto repeat(${Math.max(row - 3, 1)}, minmax(3rem, auto))` }, cells),
    selectedFeature && state.features[selectedFeature]?.status === 'open' ? featurePanel(state.features[selectedFeature]) : null);
}


function featurePanel(f) {
  const e = state.epics[f.epicId];
  const scs = featureScenarios(state, f.id);
  return h('div', { class: 'card panel' },
    h('h3', {}, f.name, h('small', {}, `${e.metric} · ${f.tier ?? 'untiered'} · ${f.stage}`)),
    f.ticks.map((t) => {
      const theme = state.themes[t];
      const mine = scs.filter((sc) => sc.themeId === t);
      const given = h('input', { type: 'text', placeholder: 'Given…' });
      const when = h('input', { type: 'text', placeholder: 'When…' });
      const then = h('input', { type: 'text', placeholder: 'Then…' });
      return h('div', { class: 'tick' },
        h('h4', {}, `${theme.name} `, h('small', {}, theme.kind), mine.length ? null : h('span', { class: 'badge warn' }, 'needs a scenario')),
        mine.map((sc) => {
          const stories = scenarioStories(state, sc.id);
          const actor = h('input', { type: 'text', placeholder: 'As a…' });
          const behavior = h('input', { type: 'text', placeholder: 'In order to…' });
          const want = h('input', { type: 'text', placeholder: 'I want…' });
          return h('div', { class: 'scenario' },
            h('pre', {}, `Scenario ${sc.id}${sc.passing ? '  ✓ passing' : ''}\n  Given ${sc.given}\n  When ${sc.when}\n  Then ${sc.then}`),
            f.stage === 'fit' ? actionButton(sc.passing ? 'Passing' : 'Mark passing', { type: 'passScenario', scenarioId: sc.id }) : null,
            eliminateButton('scenario', sc.id),
            h('ul', {}, stories.map((st) => h('li', {}, `As a ${st.actor}, in order to ${st.behavior}, I want ${st.want} `, h('span', { class: 'badge' }, st.stage), eliminateButton('story', st.id, '×')))),
            f.stage === 'iteration' ? h('form', { class: 'inline', onsubmit: (ev) => { ev.preventDefault(); act({ type: 'addStory', scenarioId: sc.id, actor: actor.value, behavior: behavior.value, want: want.value }); } },
              actor, behavior, want, h('button', { type: 'submit' }, 'Add story')) : null);
        }),
        f.stage === 'iteration' ? h('form', { class: 'inline', onsubmit: (ev) => { ev.preventDefault(); act({ type: 'addScenario', featureId: f.id, themeId: t, given: given.value, when: when.value, then: then.value }); } },
          given, when, then, h('button', { type: 'submit' }, 'Add scenario')) : null);
    }),
    h('div', { class: 'actions' },
      actionButton('Send to FIT →', { type: 'toFit', featureId: f.id }),
      actionButton('Release ✓', { type: 'releaseFeature', featureId: f.id }, { class: 'primary' }),
      f.stage === 'fit' ? h('button', { onclick: () => ask('What failed in FIT? It is logged as a learning.', (why) => act({ type: 'rejectFeature', featureId: f.id, reason: why })) }, 'Reject') : null,
      eliminateButton('feature', f.id)));
}

// ------------------------------------------------------------------ 6. Science & Learning

function learningView() {
  const sci = openEpics(state).filter((e) => e.stage === 'science');
  const m = measures(state);
  const fmt = (v) => (v == null ? '–' : v > 0 ? `+${v}` : String(v));
  return h('section', {},
    sci.map((e) => {
      const metric = h('input', { type: 'text', value: e.metric, required: true });
      const before = h('input', { type: 'number', step: 'any', required: true });
      const after = h('input', { type: 'number', step: 'any', required: true });
      const learning = h('textarea', { rows: 2, placeholder: 'What did this release teach us?', required: true });
      return h('div', { class: 'card epic' }, h('h2', {}, `Science: ${e.metric}, release ${e.release.number}`),
        h('p', {}, `Goal: ${e.release.goal}. Measure the pirate metric before and after, and say what was learned. The epic then returns to the canvas for its next release and the constraint is chosen again.`),
        h('form', { onsubmit: (ev) => { ev.preventDefault(); act({ type: 'recordScience', epicId: e.id, metric: metric.value, before: Number(before.value), after: Number(after.value), learning: learning.value }); } },
          h('label', {}, 'Metric', metric), h('label', {}, 'Before', before), h('label', {}, 'After', after), h('label', {}, 'Learning', learning),
          h('button', { type: 'submit', class: 'primary' }, 'Record and close the loop')));
    }),
    h('div', { class: 'card' }, h('h2', {}, 'Measures'),
      h('p', {}, 'Descriptive, not targets: nothing here gates the work. Value released is value flow (throughput); workflow is its change from the last iteration; learning flow is the change of that change.'),
      h('table', {}, h('thead', {}, h('tr', {}, ['Iteration', 'Value released', 'Workflow', 'Learning flow', 'Learnings', 'Points not spent'].map((c) => h('th', {}, c)))),
        h('tbody', {}, m.map((r) => h('tr', { class: r.iteration === state.iteration ? 'current' : '' }, h('td', {}, r.iteration, r.iteration === state.iteration ? ' (open)' : ''), h('td', {}, r.valueReleased), h('td', {}, fmt(r.workflow)), h('td', {}, fmt(r.learningFlow)), h('td', {}, r.learnings), h('td', {}, r.pointsEliminated))))),
      actionButton('Close iteration', { type: 'closeIteration' })),
    h('div', { class: 'card' }, h('h2', {}, 'Learnings'),
      state.learnings.length ? h('ol', { reversed: true, class: 'learnings' }, [...state.learnings].reverse().map((l) => h('li', {},
        h('span', { class: `badge ${l.kind}` }, l.kind), ` iteration ${l.iteration} · ${l.ref.kind} ${l.ref.id}: ${l.text}`,
        l.kind === 'science' ? ` (${l.metric}: ${l.before} → ${l.after})` : '',
        l.points ? ` · ${l.points} FP not spent` : ''))) : h('p', {}, 'Nothing learned yet. Every elimination, rejection and Science record lands here.')));
}

// ------------------------------------------------------------------ frame

const VIEWS = { canvas: canvasView, map: mapView, bingo: bingoView, release: releaseView, kanban: kanbanView, learning: learningView };

/** Grow a textarea to show all of its text, whatever the column width. */
function fit(t) {
  t.style.height = 'auto';
  t.style.height = `${t.scrollHeight + 2}px`;
}
const fitAll = () => document.querySelectorAll('textarea.grow').forEach(fit);
window.addEventListener('resize', fitAll);

function render() {
  const list = lib.list();
  $('switcher').replaceChildren(...list.map((p) => h('option', { value: p.id, selected: p.id === productId }, p.suckage)));
  $('switcher').hidden = !list.length;
  $('undo').disabled = !state || state.log.length < 2;
  $('export').disabled = !state;
  if (!state) {
    $('product').textContent = '';
    $('tabs').replaceChildren();
    $('next').replaceChildren();
    $('view').replaceChildren(newProductView());
    return;
  }
  $('product').textContent = state.product.suckage;
  $('tabs').replaceChildren(...TABS.map(([id, label]) => h('button', { class: id === tab ? 'active' : '', onclick: () => { tab = id; render(); } }, label)));
  const steps = nextSteps(state);
  $('next').replaceChildren(h('strong', {}, 'Next: '), ...steps.slice(0, 3).map((st) => h('a', { href: '#', onclick: (ev) => { ev.preventDefault(); tab = st.tab; render(); } }, st.text)));
  $('view').replaceChildren(VIEWS[tab]());
  fitAll();
}

$('new').addEventListener('click', () => { state = null; productId = null; render(); });
$('undo').addEventListener('click', () => { state = undo(state); lib.save(productId, state); render(); });
$('switcher').addEventListener('change', (ev) => { productId = ev.target.value; lib.select(productId); state = lib.load(productId); render(); });
$('export').addEventListener('click', () => {
  const box = h('textarea', { rows: 14, class: 'json', 'aria-label': 'Product file' }, serialize(state));
  const close = () => overlay.remove();
  const overlay = h('div', { class: 'overlay', onclick: (ev) => ev.target === overlay && close() },
    h('div', { class: 'card dialog' },
      h('h3', {}, 'Product file'),
      h('p', {}, 'This is the whole product: its list of actions. Copy or download it. To load one, paste a product file here and load it; it is replayed through the rules.'),
      box,
      h('div', { class: 'actions' },
        h('button', { onclick: async () => { try { await navigator.clipboard.writeText(box.value); toast('Copied.', 'ok'); } catch { box.select(); toast('Selected: copy it with your keyboard.', 'ok'); } } }, 'Copy'),
        h('button', { onclick: () => {
          const a = h('a', { href: URL.createObjectURL(new Blob([box.value], { type: 'application/json' })), download: `${state.product.suckage.replace(/[^\w]+/g, '-').toLowerCase()}.xscale.json` });
          a.click();
          setTimeout(() => URL.revokeObjectURL(a.href), 1000);
        } }, 'Download'),
        h('button', { onclick: () => { if (loadText(box.value)) close(); } }, 'Load this text as a new product'),
        h('button', { onclick: close }, 'Close'))));
  document.body.append(overlay);
});
function loadText(text) {
  try {
    state = parse(text);
    productId = newId();
    lib.save(productId, state);
    toast(`Loaded ${state.product.suckage}: ${state.log.length} actions replayed through the rules.`, 'ok');
    tab = 'canvas';
    render();
    return true;
  } catch (err) {
    if (err.name !== 'RuleError') throw err;
    toast(`Refused: ${explain(err)}`);
    return false;
  }
}
$('import').addEventListener('change', async (ev) => {
  const file = ev.target.files[0];
  ev.target.value = '';
  if (!file) return;
  loadText(await file.text());
});

productId = lib.currentId();
try {
  state = productId ? lib.load(productId) : null;
} catch (err) {
  toast(`Saved product could not be replayed: ${explain(err)}`);
  state = null;
}
render();
