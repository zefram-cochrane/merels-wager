// Builds the Pirate Canvas for the suite's own next version, through the same engine,
// row by row (breadth-first), and saves it as an importable product file.
// Run: node dogfood/build-v2-canvas.mjs
import { writeFileSync } from 'node:fs';
import { apply } from '../src/engine.js';
import { serialize } from '../src/store.js';

const at = Date.parse('2026-12-17T02:30:00Z');
let t = 0;
let s = apply(null, { at: at + t++, type: 'create', suckage: 'Running XSCALE product management in generic backlog tools sucks' });
const canvas = {
  why: [
    'Nobody can try the suite without cloning a repo and running a server',
    'A blank canvas and strict gates stall a first-time squad',
    'A product lives in one browser, so a squad cannot share one board',
    'What a squad learned and eliminated stays inside the tool',
    'AI agents cannot use the method, so it cannot run agentic or mixed organisations',
  ],
  who: [
    'Teams evaluating XSCALE, such as a health modernisation program office',
    'First-time product squads',
    'Squads of up to ten: coach, leader and team',
    'Sponsors and stakeholders',
    'AI agents and the people who build them',
  ],
  how: [
    'Open a link and fill the first canvas cell within a minute (time from link to first cell)',
    'Finish a whole Why row in the first session (share of new products with a full Why row)',
    'Everyone works the same product live; the leader decides only when the team is not unanimous (squads with 2+ active members)',
    'Read and pass on a showcase of releases, learnings and eliminations (showcases opened by people outside the squad)',
    'Agents propose and apply actions under the same rules as people (share of agent actions accepted)',
  ],
  what: [
    'Hosted public site with sample products',
    'Guided walkthrough of the Taxis example and a blank-domain template',
    'Shared action-log sync with Leadership-as-a-Service roles',
    'Read-only showcase page and PDF export',
    'Agent API: an MCP server and CLI over the engine',
  ],
};
for (const row of ['why', 'who', 'how', 'what']) {
  canvas[row].forEach((text, i) => {
    s = apply(s, { at: at + t++, type: 'fillCell', epicId: `E${i + 1}`, row, text });
  });
}
writeFileSync(new URL('./suite-v2.xscale.json', import.meta.url), serialize(s) + '\n');
console.log(`saved ${s.log.length} actions; canvas complete: ${Object.values(s.epics).every((e) => Object.values(e.cells).every(Boolean))}`);
