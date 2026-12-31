# Dogfood: planning the suite with the suite

The next version of this suite is planned in the suite itself, so the method's trail is
in the repository.

- `build-v2-canvas.mjs` writes the Pirate Canvas through the engine, a whole row at a
  time, exactly as the app would. `node dogfood/build-v2-canvas.mjs` regenerates it.
- `suite-v2.xscale.json` is the product file. Open the app, press **Import**, and pick
  it: every action is replayed through the rules.

## Where it stands

**Suckage:** Running XSCALE product management in generic backlog tools sucks.

| | Acquisition | Activation | Retention | Referral | Return |
|---|---|---|---|---|---|
| **Why** | Nobody can try the suite without cloning a repo and running a server | A blank canvas and strict gates stall a first-time squad | A product lives in one browser, so a squad cannot share one board | What a squad learned and eliminated stays inside the tool | AI agents cannot use the method, so it cannot run agentic or mixed organisations |
| **Who** | Teams evaluating XSCALE, such as a health modernisation program office | First-time product squads | Squads of up to ten: coach, leader and team | Sponsors and stakeholders | AI agents and the people who build them |
| **How** | Open a link and fill the first canvas cell within a minute | Finish a whole Why row in the first session | Everyone works the same product live; the leader decides only when the team is not unanimous | Read and pass on a showcase of releases, learnings and eliminations | Agents propose and apply actions under the same rules as people |
| **What** | Hosted public site with sample products | Guided walkthrough of the Taxis example and a blank-domain template | Shared action-log sync with Leadership-as-a-Service roles | Read-only showcase page and PDF export | Agent API: an MCP server and CLI over the engine |

The canvas is a draft for the squad (Pete) to agree. Next: agree what sucks, choose the
constraint, then Behavior Mapping for every epic, breadth-first.

## Learnings from using it

- Canvas cells showed only two lines, so long answers were cut off. Fixed: cells now grow (first by text length, which still failed in narrow columns; now by measured height, also while typing and on resize)
  to fit their text.
- Sandboxed hosts (such as a claude.ai artifact) refuse the browser's prompt dialog and
  downloads, so eliminating, flagging and exporting did nothing there. Fixed: reasons are
  asked in the page, and Export shows the product file with Copy, Download and Load.
- The single-page build failed on a name used twice across modules. Fixed, and the
  bundler now refuses to build when top-level names clash.
