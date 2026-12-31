// Browser walkthrough of one full loop: canvas, map, bingo, release, kanban, science.
// Serve this folder (python3 -m http.server 8765) and run: node e2e/walkthrough.mjs
// Needs Playwright with Chromium. Fails on any page error.
import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1500, height: 950 } });
const errors = [];
p.on('pageerror', (e) => errors.push(String(e)));
p.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
p.on('dialog', async (d) => d.accept('test reason'));
await p.goto(process.env.SUITE_URL ?? 'http://localhost:8765/index.html');
const shot = (n) => p.screenshot({ path: `${process.env.SHOTS ?? '/tmp'}/${n}.png`, fullPage: true });
await shot('0-start');
await p.fill('input[placeholder^="What sucks"]', 'Waiting for elective surgery sucks');
await p.fill('.start input.wide >> nth=1', 'Acquisition, Activation');
await p.click('text=Create product');
// Breadth-first canvas
const ta = (r, c) => p.locator('table.canvas tbody tr').nth(r).locator('td').nth(c).locator('textarea');
console.log('who disabled before whys:', await ta(1, 0).isDisabled());
const vals = [['Referrals lost', 'Slow triage'], ['GPs', 'Triage nurses'], ['Refer electronically', 'Prioritise by need'], ['e-Referral', 'Triage queue']];
for (let r = 0; r < 4; r++) for (let c = 0; c < 2; c++) { await ta(r, c).fill(vals[r][c]); await ta(r, c).dispatchEvent('change'); }
await shot('1-canvas');
await p.locator('table.canvas tfoot td').nth(1).locator('text=Constraint').click();
for (const i of [0, 1]) await p.locator('table.canvas tfoot td').nth(i).locator('text=Analyze →').click();
// Behavior map
await p.click('text=2 Behavior Map');
for (const i of [0, 1]) {
  const card = p.locator('.card.epic').nth(i);
  await card.locator('input[placeholder="Release goal for this epic"]').fill(i ? 'Urgent cases seen first' : 'GPs refer online');
  await card.locator('text=Set goal').click();
  const c2 = p.locator('.card.epic').nth(i);
  await c2.locator('input[placeholder="New feature"]').fill(i ? 'Triage score' : 'Send referral');
  await c2.locator('form.inline:has(input[placeholder="New feature"]) button').click();
  const c3 = p.locator('.card.epic').nth(i);
  await c3.locator('input[placeholder="theme name"]').fill(i ? 'Nurse' : 'GP');
  await c3.locator('text=Add theme').click();
  await p.locator('.card.epic').nth(i).locator('table.matrix input[type=checkbox]').first().check();
}
// second theme on Activation to test split later
let c = p.locator('.card.epic').nth(1);
await c.locator('input[placeholder="theme name"]').fill('Clinical safety');
await c.locator('select').nth(1).selectOption('rule');
await c.locator('text=Add theme').click();
await p.locator('.card.epic').nth(1).locator('table.matrix input[type=checkbox]').nth(1).check();
await shot('2-map');
for (const i of [0, 1]) await p.locator('button:has-text("Estimate →")').first().click();
await p.click('text=3 Business Bingo');
const est = async (row, b, v) => {
  const tr = p.locator('table.bingo tbody tr').nth(row);
  await tr.locator('select').nth(0).selectOption(String(b));
  const tr2 = p.locator('table.bingo tbody tr').nth(row);
  await tr2.locator('select').nth(1).selectOption(String(v));
};
const rows = await p.locator('table.bingo tbody tr').count();
console.log('bingo rows', rows);
await est(0, 8, 13);
await est(1, 5, 21);
await shot('3-bingo');
await p.click('text=4 Release Refactoring');
const tier = p.locator('.card.epic:has-text("Activation") table.release select').first();
await tier.selectOption('bronze');
const card = p.locator('.card.epic:has-text("Activation")');
await card.locator('input[type=number]').fill('13');
await card.locator('text=Set').click();
await shot('4-release');
await p.locator('.card.epic:has-text("Activation") >> text=Commit release →').click();
await p.click('text=5 3D Kanban');
await p.locator('.board button:has-text("Pull")').first().click();
await p.locator('.chip.feature:has-text("Triage score")').first().click();
const panel = () => p.locator('.panel');
for (const k of [0, 1]) {
  const f = panel().locator('.tick').nth(k).locator('form').last();
  await f.locator('input').nth(0).fill('a referral is waiting');
  await f.locator('input').nth(1).fill('the nurse scores it');
  await f.locator('input').nth(2).fill('it is queued by urgency');
  await f.locator('button').click();
  const sf = panel().locator('.tick').nth(k).locator('.scenario form');
  await sf.locator('input').nth(0).fill('triage nurse');
  await sf.locator('input').nth(1).fill('see urgent patients first');
  await sf.locator('input').nth(2).fill(k ? 'a safety override' : 'an urgency score');
  await sf.locator('button').click();
}
await shot('5-kanban-design');
for (let i = 0; i < 8; i++) { const btn = p.locator('.chip.story button:not([disabled])').first(); if (await btn.count()) await btn.click(); }
await panel().locator('text=Send to FIT →').click();
for (const k of [0, 1]) await panel().locator('button:has-text("Mark passing")').first().click();
await panel().locator('text=Release ✓').click();
await shot('5-kanban-released');
await p.locator('.board >> text=To SIT →').click();
await p.locator('.board >> text=SIT passes →').click();
await p.click('text=6 Science & Learning');
await p.locator('form input[type=number]').nth(0).fill('42');
await p.locator('form input[type=number]').nth(1).fill('30');
await p.locator('form textarea').fill('Scoring at referral halves the urgent wait');
await p.click('text=Record and close the loop');
await p.click('text=Close iteration');
await shot('6-learning');
console.log('next:', await p.locator('#next').innerText());
// Refusal path: tampered import
await p.click('text=1 Pirate Canvas');
await shot('7-canvas-after-loop');
if (errors.length) { console.error('ERRORS', errors); process.exit(1); }
console.log('no page errors');
console.log('stage', await p.evaluate(() => { const d = JSON.parse(localStorage.getItem('xscale-pm')); const id = d.current; return d.products[id].log.length; }));
await b.close();
