# Merel's Wager: rule-based simulations

Merel's Wager is the claim that cooperative alignment can be made self-reinforcing
through organizational design, not control alone: when everyone is paid on one shared
outcome and work is visible, honest agents prosper and deceptive ones do not.

This repository tests that claim with rule-based agents, as a cheap first tier before
any language-model agents are run. From stage A on, each stage's predictions and losing
criteria were committed to `PREDICTIONS.md` before that stage's code. Stage 0's code,
criteria and results arrived in one commit, so the history can't show their order. Every parameter is a guess and is swept; nothing was tuned to change a verdict.

## Where to start

- **Current results:** stage E, below. It replaces the black-hat rules of stages B to D
  after an independent review found several of them invented.
- **What was predicted, and what counts as losing:** `PREDICTIONS.md`, one section per stage.
- **Raw output:** `results/`, one JSON file and one log per run.

| Stage | Question | Module | Command | Output |
|---|---|---|---|---|
| 0 | Does the Wager hold in the Tragedy of the PMO world? | `wager/world.py`, `wager/experiments.py` | `python run.py --runs 2000` | `results/results.json` |
| A | Which organization structure carries news of a moved bottleneck best, with honest agents? | `wager/architectures.py` | `python -m wager.compare_arms` | `results/architectures.json` |
| B | Black hats and reward models across structures | `wager/blackhats.py` | `python -m wager.blackhats` | `results/blackhats.json` |
| C | Testing of claims | `wager/blackhats.py` | `python -m wager.blackhats --testing` | `results/blackhats_testing.json` |
| D | A way back from a shut-out | `wager/blackhats.py` | `python -m wager.blackhats --wayback` | `results/blackhats_wayback.json` |
| E | All of the above with the rules corrected after review | `wager/realism.py`, `wager/league_e.py` | `python -m wager.league_e --honest` and `python -m wager.league_e` | `results/stage_e_honest.json`, `results/stage_e.json` |
| F | Flip-pair tests: does a structure's effort follow a one-number change that flips the right move, and not a decoy? | `wager/flip_pairs.py` (probe hook in `wager/realism.py`) | `python -m wager.flip_pairs` | `results/stage_f.json` |

## Run it

    pip install -r requirements.txt
    python -m pytest -q tests            # 75 tests, about 35 seconds

Then run any stage with the command in the table. Stage 0 takes about 2 minutes; the
full stage E league took about 29 minutes, and its honest-agent run about 5.

## What is in it

- `wager/world.py`: the Tragedy of the PMO world, the two kinds of agent, and the four condition
  switches. Every parameter is in the `World` dataclass, and every one is a guess unless marked `[design]`.
- `wager/experiments.py`: the Wager measures (learning-flow gap, defection premium, drift,
  invasion threshold, deceit caught) and the pre-registered verdict.
- `wager/sensitivity.py`: how far the stage 0 results depend on the guessed parameters
  (`python -c "from wager.sensitivity import *; print(one_at_a_time())"`).
- `wager/rewards.py`: Great Game of Business reward models (one throughput number, team stakes,
  mini-games, Jack Stack's quarterly bonus schedule) compared for alignment and throughput.
- `wager/adversaries.py`: smarter black hats (patient, cartel, honest free-rider) against the Wager.
- `wager/innovations.py`: an innovation bonus on top of one throughput number, for workflow and
  learning-flow innovations.
- `wager/bottleneck.py`: the moving-bottleneck world used from stage A on.
- `wager/architectures.py`, `wager/compare_arms.py`: five organization structures (Camelot 2.0, a
  command hierarchy, SAFe as published, Open Space and the Haudenosaunee council) and their comparison.
- `wager/blackhats.py`: leagues of orgs with black hats, reward models, testing and a way back (stages B to D).
- `wager/realism.py`, `wager/league_e.py`: the corrected rules engine and its leagues (stage E).
- `tests/`: checks on the mechanics (rewards add up, same seed gives same result, and so on).

## What this tier cannot show

The agents are rule-based: they are born honest or deceptive and change only by copying
better-paid peers. They do not reason about whether to lie. Whether language-model agents
reach the same outcome under the same conditions is the question the next tier asks.

# Stage history

## Stage 0: result

By its own criteria, stage 0 gave no evidence for the Wager. With all four conditions on,
all-honest orgs out-learned orgs with four black hats in twelve by 18%, and a lone defector
earned 8% less than its honest twin. But orgs that started half honest ended 1.5% honest on
average, and 94% went entirely black. Stage 0 runs each org alone, so it does not test
whether honest orgs displace dishonest ones.

## Stage 0: choices made after the first run

Two things were changed after seeing output, and both are reported here so nobody has to trust us:

1. Learning flow is estimated as the fitted compounding rate of throughput. The raw second
   difference scored a collapsing all-black org highest, because a collapse that is slowing
   down has a positive second derivative. The raw number is still reported beside it.
2. Strategy switching copies a peer only if that peer was paid more. The first version (a
   Fermi rule) copied worse-paid peers about 30% of the time. Both rules are still in the code
   and both are reported.

No parameter was tuned to change a verdict.

## Stage A: architecture comparison (honest agents)

`wager/architectures.py` puts five architectures into the moving-bottleneck world:
Camelot 2.0, a command hierarchy, SAFe as published, Open Space and the Haudenosaunee
council. `python -m wager.compare_arms` writes `results/architectures.json`.
`PREDICTIONS.md` was committed first and says what counts as Camelot losing.

Result: by those criteria Camelot loses this stage. Camelot, the Haudenosaunee council
and the command hierarchy finish within about 3% of each other in every world and at
every parameter draw; no arm leads by the 10% set as the smallest difference that matters.
This stage has honest agents only, so it does not test the reward model, the veto or
Leadership as a Service.

## Stage B: black hats and reward models in the bottleneck world

`python -m wager.blackhats` writes `results/blackhats.json`. The XSCALE reward beats every
native reward in every structure, by 13% to 32% of throughput. Any structure given the XSCALE
reward ends within 10% of Camelot, so the advantage is the reward's and not the structure's.
Liars still prosper under the XSCALE reward, because nothing in this world checks a claim yet.

## Stage C: testing of claims

`python -m wager.blackhats --testing` writes `results/blackhats_testing.json`. With testing and
the XSCALE reward, liars lose in the structures with an open book (Camelot, and SAFe's team
boards) and the pink share rises from 68% to 88%. With testing and a flat wage it still falls.
At the default settings Camelot with the XSCALE reward leads every rival's native setup by 22%
or more; across the parameter sweep it does not, because public shut-outs amplify false alarms.

## Stage D: a way back from a shut-out

`python -m wager.blackhats --wayback` writes `results/blackhats_wayback.json`. Letting catches
lapse, and requiring two catchers before a shut-out goes public, removes most of Camelot's
fragility across the sweep (median throughput 50% to 62%). It also halves how often liars are
shut out, so in Camelot they end level with pinks instead of 14% behind.

All rules added in stages B to D are one author's guesses, added after seeing results. They are
under review for realism and should not be read as findings about real organizations.

## Stage E: the rules corrected after an independent review

`python -m wager.league_e --honest` and `python -m wager.league_e` write `results/stage_e_honest.json` and
`results/stage_e.json`, using a new engine, `wager/realism.py` (stages A to D are unchanged and still reproduce).
The review found the shut-out, the fixed private gain, the flat wage and several other rules invented; stage E
replaces them (see PREDICTIONS.md, "Stage E"). Learning flow (growth of work skill) is now the primary outcome.

Result: with the XSCALE reward the pink share ends at 83-88% in four structures and 71-73% in the command
hierarchy, so the reward matters more than the structure. Careful liars are rarely caught anywhere and gain nothing under shared pay.
With honest agents at equal meeting hours, Camelot leads the best rival on learning flow by 12% (median), but only
when conversations across teams produce new practices at a meaningful rate; with that rate low, its lead is under 5%.
By the pre-registered criteria the Wager holds (pink share fell in 25% of draws), criterion 2 is level (a native rival
within 10% in exactly half of the draws), criterion 3 is lost (SAFe given the XSCALE reward matches Camelot), and
criterion 4 holds.

## Stage F: flip-pair tests

Each run is played twice from one seed. At a probe cycle, one stream's runner-up
constraint is set just below the bottleneck (flip: effort should move to it) or just
above (hold: effort should stay). A strict flip is getting both halves right. A
two-step decoy (a windfall then a hard fall on a constraint that never becomes the
bottleneck) and two dumb baselines ("stay", "chase the drop") check for shortcuts.
Rules, predictions and two amendments made before the full run are in `PREDICTIONS.md`.

Two engine changes apply only when a probe is set: catch lapses and newcomer draws use a
fixed number of random draws, so a probe in one run cannot shift another run's random
numbers. Stage E results are unaffected.

Result (moderate world, 200 runs, strict flip in the first cycle): Camelot 74%, SAFe 61%,
Open Space 60%, Haudenosaunee 59%, command hierarchy 43%, no communication 29%, full
knowledge 100%. Without the decoy, "chase the drop" scores about 90%, ahead of every
structure; with it, about 2%, and no structure's score moves. Verdict in the
first cycle: criteria 1, 3 and 4 held; criterion 2 lost (at equal meeting hours the command hierarchy reaches 64% and a
bookless structure is within 10% of Camelot in 58% of draws). With black hats Camelot
loses least at defaults (70%) but SAFe is level with it across the sweep.

`PREDICTIONS.md` promised every criterion at both windows, and this section first reported only
one. Criterion 1 held at k = 1 but was lost at k = 3, where a native rival was ahead of Camelot
in 96% of draws. Criterion 3 went the same way: with black hats, a rival was ahead in 42% of
draws at k = 1 and 88% at k = 3. Criterion 2 is lost at both and criterion 4 holds at both.
