# Merel's Wager, rule-based tier (stage 0)

A rule-based simulation of the Tragedy of the PMO, built to test Merel's Wager
before any money is spent on language-model agents. It follows the "Camelot 2.0
simulation design (v0.4)" and applies the evidence criteria fixed in its section 7.

## Run it

    pip install numpy pytest
    python -m pytest -q tests            # 42 tests
    python run.py --runs 2000            # all 16 condition combinations, about 2 minutes
    python -c "from wager.sensitivity import *; print(one_at_a_time())"

Results are written to `results/results.json` and `results/sensitivity.json`.

## What is in it

- `wager/world.py`: the world, the two kinds of agent, and the four condition switches.
  Every parameter is in the `World` dataclass, and every one is a guess unless marked `[design]`.
- `wager/experiments.py`: the Wager measures (learning-flow gap, defection premium, drift,
  invasion threshold, deceit caught) and the pre-registered verdict.
- `wager/sensitivity.py`: how far the results depend on the guessed parameters.
- `wager/rewards.py`: Great Game of Business reward models (one throughput number, team stakes,
  mini-games, Jack Stack's quarterly bonus schedule) compared for alignment and throughput.
- `wager/adversaries.py`: smarter black hats (patient, cartel, honest free-rider) against the Wager.
- `wager/innovations.py`: an innovation bonus on top of one throughput number, for workflow and
  learning-flow innovations.
- `tests/`: checks on the mechanics (rewards add up, same seed gives same result, and so on).

## Choices made after the first run

Two things were changed after seeing output, and both are reported here so nobody has to trust us:

1. Learning flow is estimated as the fitted compounding rate of throughput. The raw second
   difference scored a collapsing all-black org highest, because a collapse that is slowing
   down has a positive second derivative. The raw number is still reported beside it.
2. Strategy switching copies a peer only if that peer was paid more. The first version (a
   Fermi rule) copied worse-paid peers about 30% of the time. Both rules are still in the code
   and both are reported.

No parameter was tuned to change a verdict.

## Architecture comparison (first run, honest agents)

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

Result: with the XSCALE reward the pink share ends at 84-88% in every structure, so the reward, not the structure
or the open book, decides who prospers. Careful liars are rarely caught anywhere and gain nothing under shared pay.
With honest agents at equal meeting hours, Camelot leads the best rival on learning flow by 12% (median), but only
when conversations across teams produce new practices at a meaningful rate; with that rate low, its lead is under 5%.
By the pre-registered criteria the Wager holds (pink share fell in 25% of draws), criterion 2 is level (a native rival
within 10% in exactly half of the draws), criterion 3 is lost (SAFe given the XSCALE reward matches Camelot), and
criterion 4 holds.
