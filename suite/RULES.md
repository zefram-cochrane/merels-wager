# XSCALE product management: the rules this suite enforces

The suite is a rules engine with a web page on top. Every change to a product is an
**action**; the engine either applies it or refuses it with the number of the rule it
breaks. Nothing reaches the page that the engine would refuse, and a saved product is
only its list of actions, so loading a file replays every action through the same rules.

Sources are Peter Merel's XBA course slides (`xba-latest2.pdf`, page numbers below) and
the XSCALE Guide. Where the sources leave a choice open, the rule says **(choice)** and
why the stricter reading was taken. Each rule has at least one test in `test/` named
after its number.

The method has two halves, and the engine treats them differently:

- **Analysis is breadth-first** (p. 141, "Continuous Breadth-first Analysis"). No epic
  goes a level deeper until every open epic has been taken to the current level.
- **Delivery is depth-first, on the constraint only** (p. 141, "Continuous Depth-first
  Delivery: Features, not Components"; p. 140, "At any time there's one constraint. Work
  on other bottlenecks is premature").

And one thread runs through both: **reduction**. Any item can be eliminated at any time,
with a reason, and the reason is logged as a learning (pp. 108-113, spikes "build, measure and
learn by a process of elimination"; *The Agile Way* §5, "Experimentation makes work
easier by increasing the work not done").

## Items

| Item | Belongs to | Kanban span (p. 267) |
|---|---|---|
| Product (the suckage) | | Canvas to Science |
| Epic (one Pirate Canvas column) | product | Canvas, Analyze, Estimate, Deliver, SIT, Science |
| Theme (acceptance-criteria category) | epic | |
| Feature | epic | Estimate, Iteration, FIT, Released |
| Scenario (Gherkin, one per ticked Feature x Theme or more) | feature | |
| Story | scenario | Design, Test, Build, CI, Done |

## C. Pirate Canvas (pp. 131-139)

- **C1** A product starts with its suckage: one line saying what sucks ("Taxis suck").
  It cannot be blank.
- **C2** The canvas has one column per pirate metric: Acquisition, Activation, Retention,
  Referral, Return. Each column is an epic. A product may rename the metrics but needs at
  least one.
- **C3** The rows are Why, Who, How and What, in that order (p. 139: why this metric sucks
  for the ecosystem; whose behaviour would have to change; how it would have to change, by
  what analytics; what we have to build to cause that change).
- **C4** Breadth-first: no cell in a row may be filled until that row's previous row is
  filled in every open epic. All Whys before any Who, all Whos before any How, and so on.
- **C5** A cell cannot be blank. A cell can be rewritten only while its epic is on the
  canvas.
- **C6** The canvas is complete when every open epic has all four rows.

## K. The constraint (p. 140, The Agile Way §46)

- **K1** One epic at a time is the constraint. It can be chosen only once the canvas is
  complete.
- **K2** The constraint cannot change while any feature is in delivery (Iteration or FIT)
  or any epic is in Deliver or SIT: finish or eliminate that work first.
- **K3** After an epic's Science step the constraint is cleared, because "every solution
  reveals new constraints"; the next one must be chosen again.

## A. Analysis: Behavior Mapping (pp. 355-356)

- **A1** An epic moves from Canvas to Analyze only when the canvas is complete (C6).
  Every open epic may be analysed; analysis is breadth-first, not limited to the
  constraint.
- **A2** Features and themes can be added only while their epic is in Analyze or
  Estimate. **(choice)** Adding work during delivery would bypass Release Refactoring,
  which the Guide says is replayed whenever features are added.
- **A3** Starter features may be generated from the CAESAR pattern (Create, Abort, Edit,
  Save, Accept, Request-Help) or the CRUDITE pattern (Create, Read, Update, Delete,
  Import, Transform, Export) for a named object.
- **A4** Themes are of four kinds: persona, component, quality (non-functional) and rule
  (business rule).
- **A5** A tick on a Feature x Theme cell means everyone agrees acceptance criteria exist
  for it. Details are not recorded at this stage.
- **A6** Each epic needs a release goal before it leaves Analyze ("for each Pirate
  Canvas Epic x Release Goal").
- **A7** The matrix is closed when the epic has a release goal, at least one open feature
  and one open theme, every open feature has a tick and every open theme has a tick. A
  feature without ticks does not contribute and must be eliminated (reductive); a theme
  without ticks must be eliminated or given one.
- **A8** A theme ticked for every open feature is reported as a candidate technical
  feature (p. 356: "If a Theme is all ticks, break out a Technical Feature").
- **A9** Breadth-first: an epic moves from Analyze to Estimate only when every open epic
  is in Analyze or later and every open epic's matrix is closed.

## E. Estimation: Business Bingo (pp. 359-360)

- **E1** Budget and value are Fibonacci numbers: 1, 2, 3, 5, 8, 13, 21, 34, 55, 89.
  Budget is in feature points, an actual budget, not a relative size.
- **E2** Features can be estimated only while their epic is in Estimate.
- **E3** ROI = 1 + (Value² − Budget) / Budget².
- **E4** A feature over 21 points must be split by theme before it can go in a release.
  Splitting replaces it with new, unestimated features whose ticks divide the original's
  ticks; every tick goes to exactly one part.
- **E5** Priority is by descending ROI. A feature flagged cost-of-delay (technical
  dependency or business force trumps ROI) goes ahead of those without the flag; the
  flag needs a reason.
- **E6** Reductive: a feature that won't pay for itself (Value < Budget, so ROI < 1) and
  has no cost-of-delay flag must be eliminated before its epic's release is committed
  (p. 281, Tragedy of the PMO: "eliminates features that won't yield net profit").

## R. Release Refactoring (p. 361)

- **R1** Each feature of an epic in Estimate is tiered: Bronze if the release goal
  cannot be met without it, Silver if there is a concrete reason to care whether it lands
  in this release or the next, Gold otherwise.
- **R2** Bronze is a prefix of the priority order: no non-Bronze feature may sit above a
  Bronze one (the Guide: features above the first one stakeholders agree isn't critical
  are Bronze).
- **R3** Silver requires Bronze, Gold requires Silver, as groups.
- **R4** An epic's release needs a budget in feature points. Its Bronze group must fit
  the budget; if not, the release goal must be split or features eliminated.
- **R5** Breadth-first: a release can be committed only when every open feature of every
  open epic in Estimate or later is estimated (Bingo is played across the board).
- **R6** Strict YAGNI: only the constraint epic commits a release. The release takes all
  of Bronze, and Silver as a whole group if Bronze + Silver fits the budget. Gold is never
  committed; it waits for the next Release Refactoring after Science.
- **R7** Committing moves the epic to Deliver.

## D. Delivery: the 3D kanban (pp. 141, 267, 367-375)

- **D1** A feature is pulled from Estimate into Iteration only if its epic is the
  constraint and in Deliver and the feature is in the committed release.
- **D2** Bronze is pulled before Silver: no Silver feature is pulled until every Bronze
  feature of the release is Released.
- **D3** Depth-first, in priority order: a feature cannot be pulled while a
  higher-priority feature of the same tier in the release has not been pulled.
- **D4** Work-in-progress: at most `featureWip` features of an epic in Iteration at once
  (default 1).
- **D5** Scenarios are written only for a feature in Iteration, and only against a theme
  ticked for that feature. Every tick becomes at least one scenario ("acceptance
  criteria expand those ticks"). Given, When and Then are all required.
- **D6** Stories are added only to a scenario of a feature in Iteration. A story has an
  actor ("As a"), a behaviour ("In order to") and a system behaviour ("I want").
- **D7** Test first: a story moves Design → Test → Build → CI → Done, one column at a
  time, never back except by Rejection (D10).
- **D8** A feature moves from Iteration to FIT only when every ticked theme has a
  scenario, every scenario has a story, and every open story is Done.
- **D9** A feature in FIT is Released only when every one of its scenarios has been
  marked passing in FIT. Zero defect tolerance.
- **D10** A feature in FIT can be rejected with a reason: it returns to Iteration, its
  scenarios are no longer passing, and the reason is logged as a learning.
- **D11** An epic moves from Deliver to SIT only when every Bronze feature of the
  release is Released and no feature is in Iteration or FIT. Silver features not yet
  pulled are deferred to the next release.
- **D12** An epic moves from SIT to Science when system integration passes.

## S. Science: closing the loop (p. 267; The Agile Way §46)

- **S1** An epic in Science must record what was measured: the pirate metric before and
  after the release, and what was learned. That record is the learning.
- **S2** Recording Science returns the epic to the Canvas for its next release (the
  method is iterative): its canvas cells are kept but may be rewritten, Released features
  are done, unreleased features lose their tier for the next Release Refactoring, and the
  constraint is cleared (K3).

## X. Reduction

- **X1** Any open epic, theme, feature, scenario or story can be eliminated with a
  reason. The reason cannot be blank.
- **X2** Elimination cascades to the item's children.
- **X3** The last open epic cannot be eliminated; a product with nothing left to fix is
  archived, not emptied.
- **X4** Eliminating the constraint epic clears the constraint.
- **X5** Every elimination is logged as a learning with the feature points it saved
  ("work not done").

## M. Measures (descriptive, not targets)

- **M1** Iterations are closed by an explicit action. For each iteration the suite
  reports: value released (the sum of Value of features Released, Pete's *throughput* or
  value flow), its change from the previous iteration (*workflow*), the change of that
  change (*learning flow*), learnings logged, and feature points eliminated.
- **M2** Measures are shown, never used to gate anything.

## L. The record

- **L1** A product is its action log. Loading replays the log through these rules; a log
  with any refused action is rejected whole.
- **L2** Undo removes the last action and replays.
- **L3** Every action carries its time; identifiers are assigned in order so replay is
  deterministic.
