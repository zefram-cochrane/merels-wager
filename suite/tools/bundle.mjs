// Builds dist/xscale-pm.html: the whole suite as one self-contained page (no server,
// no network), for hosts that take a single HTML file. Run: node tools/bundle.mjs
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';

const here = (p) => new URL(`../${p}`, import.meta.url);
const read = (p) => readFileSync(here(p), 'utf8');
const strip = (src) => src
  .replace(/^import[\s\S]*?from\s+'[^']+';\s*$/gm, '')
  .replace(/^export (?=(const|function|class|let|async) )/gm, '');

const modules = ['src/engine.js', 'src/store.js', 'src/guide.js', 'app/app.js']
  .map((p) => `// ---- ${p}\n${strip(read(p))}`).join('\n');
if (/^\s*(import|export)\s/m.test(modules)) throw new Error('an import or export survived bundling');
const names = [...modules.matchAll(/^(?:async )?(?:function|class|const|let) (\w+)/gm)].map((m) => m[1]);
const dupes = names.filter((n, i) => names.indexOf(n) !== i);
if (dupes.length) throw new Error(`top-level names clash across modules: ${dupes.join(', ')}`);
const samples = { 'suite-v2': JSON.parse(read('dogfood/suite-v2.xscale.json')) };
const json = JSON.stringify(samples).replace(/</g, '\\u003c');

let html = read('index.html')
  .replace('<link rel="stylesheet" href="app/style.css">', () => `<style>\n${read('app/style.css')}</style>`)
  .replace('<script type="module" src="app/app.js"></script>', () =>
    `<script>window.XSCALE_SAMPLES = ${json};</script>\n<script type="module">\n${modules}\n</script>`)
  .replace('<a href="RULES.md">the rules</a>', '<a href="https://github.com/zefram-cochrane/merels-wager/blob/main/suite/RULES.md">the rules</a>')
  .replace('</title>', '</title>\n  <meta name="claude:search" content="An XSCALE product management tool. Start from what sucks on a Pirate Canvas, map Why, Who, How and What for each pirate metric, then run Behavior Mapping, Business Bingo, Release Refactoring and a 3D kanban that enforces breadth-first analysis and strict YAGNI. Like a kanban or backlog board with the method built in.">');
mkdirSync(here('dist'), { recursive: true });
writeFileSync(here('dist/xscale-pm.html'), html);
console.log(`dist/xscale-pm.html: ${(html.length / 1024).toFixed(0)} KB`);
