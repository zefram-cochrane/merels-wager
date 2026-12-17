# XSCALE product management suite

An open source tool for XSCALE product management, end to end, in the order the method
gives it:

1. **Pirate Canvas.** Start with one line of suckage. Answer Why, Who, How and What for
   every pirate metric (Acquisition, Activation, Retention, Referral, Return), a whole
   row at a time. Each column becomes an epic.
2. **Behavior Mapping.** For each epic and its release goal, generate starter features
   (CAESAR or CRUDITE), pick themes (personas, components, qualities, business rules) and
   tick the Feature x Theme matrix until it is closed.
3. **Business Bingo.** Fibonacci budget and value per feature, ROI = 1 + (V² − B) / B²,
   cost-of-delay overrides, splitting anything over 21 points by theme.
4. **Release Refactoring.** Bronze, Silver and Gold per epic, fitted to a release budget.
5. **3D Kanban.** Product in Portfolio, Epic in Stream, Feature in Release, Story in
   Iteration, across Canvas, Analyze, Estimate, Design, Test, Build, CI, FIT, SIT and
   Science. Gherkin scenarios expand each tick; stories move test-first.
6. **Science and learning.** Each release ends by measuring its pirate metric and
   recording what was learned; the epic returns to the canvas and the constraint is
   chosen again.

## Breadth-first, reductive, strict YAGNI

The tool is not a generic backlog. It refuses work out of order:

- Analysis is **breadth-first**: no Who before every Why, no estimating until every
  epic's matrix is closed, no release until every feature on the board is estimated.
- Delivery is **depth-first on the constraint only**: one epic commits a release; Bronze
  is pulled before Silver, in priority order, within a work-in-progress limit; Gold is
  never built until a later Release Refactoring promotes it.
- Everything is **reductive**: any item can be eliminated with a reason, the reason is a
  learning, and features that won't pay for themselves must go before a release.

Every rule, with its source in the XBA course, is in [RULES.md](RULES.md). Each one has a
test named after it.

## Use it

Open `index.html` from any static web server:

    cd suite
    python3 -m http.server 8765
    # then browse to http://localhost:8765

Products are kept in the browser's local storage. **Export** saves a product as a JSON
file of its actions; **Import** replays that file through every rule and refuses it whole
if any action breaks one, so a file can't carry a state the method forbids.

## Test it

    cd suite
    npm test                       # rule tests, store tests, random-action storm
    npm run build                  # dist/xscale-pm.html: the whole suite as one self-contained page
    node e2e/walkthrough.mjs       # browser walkthrough; needs Playwright + Chromium

The storm test plays 90,000 random actions, legal or not, from several starting points
and checks after every accepted one that the product is still in a state the method
allows and still replays exactly from its log.

## How it is built

- `src/engine.js`: the rules. Pure functions, no DOM, no clock: a product is a list of
  actions and the engine folds them into a state, refusing any action that breaks a rule.
  The same engine can sit behind a server or an AI agent.
- `src/store.js`: saving and loading as action logs.
- `src/guide.js`: what the method asks for next (advice only).
- `app/`: the page. It holds no rules; every button the engine would refuse is disabled,
  with the rule as its tooltip.

No build step and no dependencies.

## Licence

AGPL-3.0-or-later. The XSCALE method is © Peter Merel and the XSCALE Alliance.
