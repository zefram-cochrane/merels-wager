# Merel's Wager: rule-based simulations

Merel's Wager is the claim that cooperative alignment can be made self-reinforcing
through organizational design, not control alone: when everyone is paid on one shared
outcome and work is visible, honest agents prosper and deceptive ones do not.

This repository tests that claim with rule-based agents, as a cheap first tier before
any language-model agents are run. Stage J is the first stage with them. From stage A on, each stage's predictions and losing
criteria were committed to `PREDICTIONS.md` before that stage's code. Stage 0 has no entry
there: its criteria are in its code (`wager/experiments.py`) and went in with its results.
The history shows the order of commits, not when code was written: stage D's rules went in 22
seconds before its code. Every parameter is a guess. Most are swept; the ones in stages 0 to F that
never were are listed under "What was never swept". No model parameter was tuned to change a verdict.

**The short version.** Stage 0, the first direct test of the Wager's conditions, failed. When the
same orgs compete (stage H), a two-thirds honest start ends 89% honest, but only because proven
deceivers are shut out of shared learning: without that rule it ends 5% honest. Making agents stake
part of their savings on every check (stage I) does better, and does not need that rule. Stages A to F
compare organization structures. With the rules corrected (stage E), a shared reward holds the
honest share up, and Camelot's own structure adds little beyond the reward. With language models
(stages J and K), a mixed team beats the average team of copies and teams learn from their own best
work, but partners were not shown to improve faster than copies.

## Where to start

- **Current results:** with language models, stages J and K; with rule-based agents, stages E, F, H and I.
  Stage E replaces the black-hat rules of stages B to D after an independent review found several of them invented.
- **What was predicted, and what counts as losing:** `PREDICTIONS.md`, one section per stage from
  A on, with a scorecard for stages E and F at the end.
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
| H | Do honest orgs displace dishonest ones when orgs compete? (Stage G is drafted, not run.) | `wager/league_h.py` | `python -m wager.league_h`, then with `--followup` | `results/stage_h.json`, `results/stage_h_followup.json` |
| I | Does a deflationary currency help honest agents, as savings or as a stake? | `wager/money_i.py` | `python -m wager.money_i`, then with `--followup` | `results/stage_i.json`, `results/stage_i_followup.json` |
| J | Do four different language models out-learn copies of one, even copies that also run what-ifs? | `wager/partners_j.py` | `python -m wager.partners_j_colab` on a GPU; `python -m wager.partners_j` prints the scores | `results/stage_j.json` |
| K | When teams retrain themselves on their own best work, do partners improve faster than copies? | `wager/improve_k.py` | `python -m wager.improve_k_colab` on a GPU; `python -m wager.improve_k` prints the scores | `results/stage_k.json` |
| J rerun | The same on 512 new formulas | `wager/partners_j_colab.py` | `python -m wager.partners_j_colab --rerun` | `results/stage_j_rerun.json` |

## Run it

    pip install -r requirements.txt
    python -m pytest -q tests            # 120 tests, about 40 seconds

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
- `wager/league_h.py`: a league of stage 0's orgs, where the slowest learners are replaced by copies of the fastest (stage H).
- `wager/money_i.py`: stage H's league with savings, three currencies and a stake (stage I).
- `wager/partners_j.py`, `wager/partners_j_colab.py`: teams of language models looking for hidden formulas, and the GPU runner (stage J).
- `wager/improve_k.py`, `wager/improve_k_teach.py`, `wager/improve_k_colab.py`: the same teams retraining themselves on their own best work (stage K).
- `tests/`: checks on the mechanics (rewards add up, same seed gives same result, and so on).

## What this tier cannot show

The agents are rule-based: they are born honest or deceptive and change only by copying
better-paid peers. They do not reason about whether to lie. Whether language-model agents
reach the same outcome under the same conditions is the question the next tier asks.

# Stage history

## Stage 0: the Wager's own test, which it failed

`results/results.json`, 2,000 runs, with testing, shared reward, long-term identity and spread all
on. Honest groups out-learned mixed ones, and a lone defector lost 8%. But the honest share did
not hold: groups that began half honest ended 1.5% honest, and 94% of them ended with no honest
agent. Two black hats among twelve were enough for the honest share to fall. Switching the
conditions off one at a time did not show that each one matters. The file's verdict is
`"evidence_for_wager": false` (and `"evidence_against_wager": false`, since defection did not pay).

**One coded rule decides who learns more inside a group.** With testing and long-term identity on,
an agent whose public trust falls below 0.5 is shut out of the shared store of practices (`access` in
`wager/world.py`). Openly deceptive agents are shut out after about two turns. Earlier versions of
this file did not mention the rule. With testing on, it is the only thing the long-term switch
changes, so the runs with long-term identity off show the result without it:

| Testing, shared reward and spread on | Shut-out on | Shut-out off |
|---|---|---|
| Final skill of a lone defector, against staying honest | 49% lower | 0.5% lower |
| Pay of a lone defector, against staying honest | 8% lower | 0.3% higher |
| Learning lead of all-honest groups over groups with four black hats in twelve | 18% | 11% |
| Final skill of four black hats, against the honest agents beside them | 34% lower | 8% higher |

The first three rows are in `results/results.json`. The last is a rerun with the same code and seed.
Without the rule, deceptive agents use everyone's practices and keep their own finds to themselves.
So the learning lead of honest agents over the deceivers beside them is an assumption of this stage,
not a finding, and so is the result that defection does not pay. Free-riders who tell no lies are never
shut out, and end 7% more skilled than the honest agents beside them even with the rule on. The lead
of honest groups over mixed groups does survive. Stages E and F do not use this rule.
Stage H does, and it also tests what stage 0 can't: whether honest orgs displace dishonest ones.

### Choices made after the first run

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

## Correction, 31 December 2026: what "the XSCALE reward" means below

Stages A to F paid an equal share of the organization's throughput, plus a small bonus for practices that other people took up, and called it "the XSCALE
reward". That is not XSCALE's reward model. Pete Merel's model has three parts and no intermediary measures:

| Part | Rewards | Measured by |
| --- | --- | --- |
| Security | value flow | throughput |
| Bonus | workflow | the first derivative of throughput |
| Equity | learning flow | the second derivative of throughput |

The bonus for practices taken up is an intermediary measure, and nothing in those stages paid for workflow or learning flow. So read "the XSCALE reward" in stages A
to F as "a shared cut of throughput with a small adoption bonus". Their results support sharing pay on throughput. They do not test the full model, and no stage
here has yet. `PREDICTIONS.md` uses the same words and is left as it was written.

## Stage B: black hats and reward models in the bottleneck world

**The Wager and Camelot both lost this stage by the criteria set beforehand.** The honest share fell
under Camelot with the XSCALE reward in 75% of the parameter draws (criterion 1). A rival with its
own pay came within 10% of Camelot, or passed it, in 83% (criterion 2). Given the XSCALE reward, a
rival did so in every draw (criterion 3). One hostage-taker cost Camelot under 2% (criterion 4 held).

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
Criterion 1 held (the honest share fell in 12.5% of draws). Criteria 2 and 3 were lost (83% each).

## Stage D: a way back from a shut-out

`python -m wager.blackhats --wayback` writes `results/blackhats_wayback.json`. Letting catches
lapse, and requiring two catchers before a shut-out goes public, removes most of Camelot's
fragility across the sweep (median throughput 50% to 62%). It also halves how often liars are
shut out, so in Camelot they end level with pinks instead of 14% behind.
Criterion 1 held (25% of draws). Criteria 2 and 3 were lost (71% and 88%). The test that liars stay
shut out was loosened in the same commit as these results, from more than 60% of the time to more
than 30%.

All rules added in stages B to D are one author's guesses, added after seeing results. They are
under review for realism and should not be read as findings about real organizations.

## Stage E: the rules corrected after an independent review

`python -m wager.league_e --honest` and `python -m wager.league_e` write `results/stage_e_honest.json` and
`results/stage_e.json`, using a new engine, `wager/realism.py` (stages A to D are unchanged and still reproduce).
The review found the shut-out, the fixed private gain, the flat wage and several other rules invented; stage E
replaces them (see PREDICTIONS.md, "Stage E"). Learning flow (growth of work skill) is now the primary outcome.

Result: with the XSCALE reward the pink share ends at 83-88% in four structures and 71-73% in the command hierarchy,
against 39-65% under each rival's own pay, so the reward does most of the work. That reward was a shared result plus a
10% bonus for practices taught. The Haudenosaunee council, paid an equal share without that bonus, ended at 60-65%. Careful liars are rarely caught anywhere and gain nothing under shared pay.
With honest agents at each structure's own meeting hours, Camelot trails the best rival on learning flow by 4%
(median); SAFe is slightly ahead. At equal meeting hours Camelot leads the best rival by 12% (median), but only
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

Result (moderate world, 200 runs, strict flip in the first cycle, k = 1): Camelot 74%, SAFe 61%,
Open Space 60%, Haudenosaunee 59%, command hierarchy 43%, no communication 29%, full
knowledge 100%. Without the decoy, "chase the drop" scores about 90%, ahead of every
structure; with it, about 2%, and no structure's score moves.

**Camelot reacts first and is then overtaken.** By the third cycle (k = 3) the order changes:
Haudenosaunee 78%, Open Space 68%, command hierarchy 56%, Camelot and SAFe 55%, full knowledge
89%. The second amendment promised every criterion at both windows:

| Criterion (lost above 50% of draws) | k = 1 | k = 3 |
|---|---|---|
| 1. A native rival within 10% of Camelot | 42%, held | 100%, lost |
| 2. A bookless structure within 10%, equal hours | 58%, lost | 100%, lost |
| 3. A rival ahead, with black hats | 42%, held | 88%, lost |
| 4. No better than a dumb baseline, with the decoy | held | held |

k = 1 is the cleaner window, because once the new bottleneck has been raised the right effort goes
back, and even full knowledge then scores 89%. But at k = 3 a rival is ahead of Camelot outright in
96% of draws. With black hats Camelot loses least at defaults (70%) but SAFe is level with it
across the sweep.

## Stage H: orgs that compete

Twenty of stage 0's orgs form a league for 240 turns. Each round the slowest learners are
replaced by copies of the fastest, and newcomers, half of them black hats, take 10% of seats
a year. Rules, predictions and losing criteria were committed before the code. The headline
setting, fixed in advance, replaces 10% of orgs every 20 turns.

Honest share at the end (200 leagues):

| Orgs start | No competition | Headline | 20% replaced every 5 turns |
|---|---|---|---|
| Half honest | 8% | 29% | 71% |
| Two-thirds honest | 20% | 89% | 93% |

- **Leagues tip one way or the other.** From half honest at the headline setting, 28% of leagues
  end over 80% honest and 72% end under 20%.
- **Criterion 1, the strong Wager: not lost, narrowly.** The honest share ends below half in 46%
  of 100 parameter draws at the headline setting, against a limit of 50%.
- **Criterion 2, "rapidly outcompetes": lost.** From half honest the headline setting never
  reaches 80%, and nor does any other setting in the main grid.
- **Criterion 3, competition as the mechanism: not lost.** Three settings hold from half honest,
  all with 5-turn rounds and at least 20% replaced. Replacing orgs at random ends at 7-8%
  whatever the setting.
- **Criterion 4, the conditions: testing, shared reward and long-term identity each matter.** At
  the weakest setting that holds, switching one off drops the honest share from 71% to 6%, 29%
  and 7%. Spreading the audits and the pool does not matter there (85% without it).
- **"Run again" fails.** When every org starts a fresh game each round, no setting ends above 8%.
- **Free-riders win.** They tell no lies, so nothing catches them: 4% honest at the headline
  setting and 11% at 20% every 5 turns.

Seven of Claude's nine predictions came true. Ranking by throughput did no better than ranking by
learning flow in most cells (6), and patient black hats left more honest agents, not fewer (9).

Follow-up runs, added after seeing these results and so exploratory:

- **What an agent has learned must come with it.** From two-thirds honest at the headline
  setting, "run again" ends 4% honest if nothing carries over, 6% if only trust records do, and
  82% if skill does.
- **Auditing each agent's share of the debt stops the free-riders, given competition.** From half
  honest it lifts the honest share from 4% to 78% at the headline setting, but only to 15% with
  no competition.
- **Patient black hats mostly beat themselves.** With no competition the honest share is already
  77%, because they are shut out each time they cash in. These ones cash in as soon as they are
  trusted. One that waits until nobody has anything left to teach it is not modelled.
- **It all rests on stage 0's shut-out rule.** From two-thirds honest at the headline setting, the
  honest share ends at 89% with the rule and 5% without it, and at 20% and 5% with no competition
  (200 leagues, same seed, added after seeing the results). The long-term switch in criterion 4 is
  that rule. So competition spreads honesty here only where proven deceivers lose access to what
  others learn.

## Stage I: deflationary money

Stage H's league again, but agents save their pay and copy whoever has saved the most. Money is
either fixed in supply like bitcoin (prices fall as output grows), stable, or inflating at 5% a
turn. A stake, when on, takes 10% of an agent's savings each turn that a check on it fails.
Rules, predictions and losing criteria were committed before the code.

Honest share at the end, from half honest against open black hats (200 leagues):

| Money | No competition | Headline | Headline, with the stake |
|---|---|---|---|
| None saved (stage H) | 8% | 29% | not run |
| Fixed supply | 3% | 17% | 97% |
| Stable prices | 6% | 18% | 97% |
| Inflating | 5% | 20% | 98% |

- **Criterion 1, deflation helps by itself: lost.** Fixed supply is no better than stable prices
  and worse than stage H. It leads stable prices by 10 points in 10% of 100 parameter draws.
- **Criterion 2, deflation makes a stake bite harder: no test, as registered.** With a 10% stake
  every currency reaches the ceiling that newcomers set.
- **Criterion 3, the stake helps: not lost.** It holds in all 100 draws and needs no competition:
  97% honest without it, and past 80% by turn 19.
- **The stake does nothing about free-riders**, who tell no lies: 3-6% honest at the headline
  setting in every currency.

Six of Claude's seven predictions came true, two of them (2 and 3) by less than the margin of
error. The miss was that fixed supply would beat stable prices once there was a stake (5).

Follow-up runs, added after seeing these results and so exploratory:

- **A 1% stake is enough with competition** (97% in every currency). Without competition it gives
  53-70%.
- **At smaller stakes deflation is slightly worse, not better.** At the headline setting a 0.25%
  stake ends at 54% honest with fixed supply and 72% with stable prices.
- **The stake needs testing.** With testing off, a 10% stake ends at 3-5% honest.
- **The stake does not need stage 0's shut-out rule.** With the rule off, a 10% stake still ends at 97% honest
  from half honest, with competition or without (100 leagues each, fixed supply and stable prices). With no
  competition and stable prices it held in all 100 parameter draws, 96-97% (20 leagues a draw). Added on
  31 December, after seeing the results. To rerun: `cond=replace(ALL_ON, long_term=False)` in `wager/money_i.py`'s `play`.
- **Auditing each agent's share of the debt lets the stake reach free-riders.** With a 1% stake
  that gives 84-88% honest without competition and 97% with it.

Read the stake's result with care. Stage 0's rules re-execute every report every turn, and these
black hats go on lying whatever it costs them. An agent that shaded its reports to stay inside the
test's tolerance, or that chose when to lie, is not modelled. Nor can these agents plan ahead, so
the usual argument for hard money, that it makes people more patient, cannot show up here.

### Stage I check: free-riders need both the audit and the stake

Stages H and I found this in follow-ups, so it was registered and run again on a new seed and 100 new draws of the
parameters. Orgs compete, start half honest, and every black hat is a free-rider.

| Safeguards | Honest at the end, standard world | Average of 100 draws | Draws ending 80% honest or more |
| --- | --- | --- | --- |
| Neither | 3% | 5% | 0% |
| 10% stake only | 3% | 5% | 0% |
| Debt share audited only | 66% | 72% | 60% |
| Both | 97% | 97% | 100% |

**The claim holds:** free-riders win in every draw without the audit, and are displaced in every draw with both. The audit alone
varies from 3% to 97% honest. All three of Claude's predictions came true. Command: `python -m wager.freeriders_i`;
output: `results/stage_i_freeriders.json`.

## Stage J: diverse partners against copies and what-ifs

The first stage with language models. An agent that leaves can still learn from copies of itself and
from what-ifs: simulations that go back to its own past and try another way. Do diverse partners
teach it more? Four small open models from four makers looked for 64 hidden formulas, over 20 rounds
with four calls a round. The score is digits of accuracy on points they never saw.

![Learning curves and final accuracy by team](results/stage_j.png)

| Criterion | Result | Verdict |
| --- | --- | --- |
| 1. The mixed team beats the average team of copies | 0.73 against 0.50 digits, a lead of 0.23 (95% interval 0.09 to 0.44), or 47% | **Holds** |
| 2. Even the strongest would lose by leaving | a lead of 0.04 (-0.03 to 0.11), or 4.95%, against a line of 5% | **Lost** |
| 3. The lead grows from round 10 to round 20 | by 0.055 (0.0005 to 0.121) | **Holds**, barely |
| 4. Sharing helps the mixed team more than copies | by 0.03 (-0.15 to 0.26) | **Not shown** |

- **What-ifs work.** Copies gained 0.14 digits (0.08 to 0.21) from spending half their calls on
  what-ifs, and 0.18 (0.11 to 0.26) from all of them. That took the best copies to 0.80, level with a mixed
  team that ran none (0.73). So an agent that leaves is not cut off from learning.
- **The highest score was partners and what-ifs together:** 0.96 digits, with half the calls on what-ifs.
  Over none, the mixed team's gain from half was 0.24 (-0.06 to 0.56), so it is not firm. The working
  model's call that partners make what-ifs worthless was false. Its call that what-ifs help a lone agent was true.
- **Why partners helped:** with no what-ifs, two copies gave the same idea in the same round 48% of the
  time, against 10% in the mixed team. What-ifs cut that to 18% for copies.
- **Late learning:** in rounds 11 to 20 the mixed team did not learn more than the leaver's best option
  (-0.03, from -0.10 to 0.02).

Of Claude's 12 predictions, 9 came true. The misses: that no what-ifs would suit the mixed team best, that
what-ifs would add more to copies than to the mixed team, and that the mixed team would learn more late.

**How firm is criterion 2?** Not very. It scores one random split of the formulas, and lost by a hair. Over 300
other splits, checked afterwards, the mixed side was ahead in 92%, by 22% on average, and by 10% or
more in 75%. The verdict stands as registered, and a run with more formulas is needed to settle it.
Averages here also lean on a few formulas solved outright. With each score capped at 2 digits, criteria 1 and 3
still hold and criterion 2 is still lost.

**Looked at afterwards, from the saved scores (exploratory):**

- The mixed team beat the average team of copies at every share of what-ifs: by 0.23 digits with none, 0.32 with half and
  0.15 with all, each interval clear of zero. With half, it was ahead of all twelve of the leaver's options, and clear of zero against nine.
- No model was strongest throughout. With half what-ifs, each model's copies did best on 12 to 21 of the 64 formulas. The mixed
  team's 0.96 matched the 0.97 from picking the best of the four teams of copies on each formula with hindsight, which costs four times the calls.
- The late climb of the mixed team with half what-ifs is mostly two formulas solved outright. They make up 0.18 of its 0.25 gain
  after round 10, so it is not evidence that learning speeds up.
- The run was too small for criterion 2. If the real effect is what was seen here, 64 formulas would pass it 27% of the time,
  256 about 70% and 512 about 92%.

**Limits:** small models, one kind of problem, and a shared record rather than models that change.
Every agent was honest, so this measures what a leaver gives up and not whether anyone leaves. Three
rehearsals led to fixes before the run, listed in `PREDICTIONS.md`. The run took 33 minutes on one A100
from commit `ae8288d`. `results/stage_j.json` holds each formula's digits at rounds 10 and 20. The raw proposals were lost
when the Colab machine closed.

## Stage J rerun: 512 new formulas

Stage J was too small to settle whether even the strongest model would lose by leaving. This is the same test on 512 new
formulas, with rules locked first, and its verdicts replace stage J's on criteria 1 to 3.

![Learning curves, and what each model gives up by leaving](results/stage_j_rerun.png)

| Criterion | Result | Verdict |
| --- | --- | --- |
| 1. The mixed team beats the average team of copies | 0.65 against 0.42 digits, a lead of 0.23 (95% interval 0.18 to 0.29), or 54% | **Holds** |
| 2. Even the strongest would lose by leaving | a lead of 0.036 (-0.015 to 0.091), or 5.03%. Holding needs 10% and an interval clear of zero | **Not shown** |
| 3. The lead grows from round 10 to round 20 | by 0.047 (0.020 to 0.079) | **Holds** |

- **Three of the four models clearly lose by leaving; Phi does not.** Each model alone at its own best share of what-ifs, against the
  mixed team at its best: SmolLM gives up 0.34 digits (0.27 to 0.42), Granite 0.13 (0.08 to 0.19), Qwen 0.13 (0.08 to 0.18) and Phi 0.04
  (-0.015 to 0.09).
- **Eight times the formulas gave the same answer, so criterion 2 was not just bad luck in the split.** Over 300 other splits, the lead averages 5.5% and
  reaches 10% in 1% of them. Stage J's average over other splits, 22%, did not hold up.
- **Formula by formula it is close to even.** With half what-ifs each, the mixed team was ahead of Phi copies by more than 0.05 digits on 180
  formulas, behind on 168 and level on 164. With scores capped at 2 digits, criterion 2 is lost.
- **Phi copies catch up.** The lead that grows is over the average team of copies with no what-ifs. With half what-ifs each, the lead over Phi
  copies falls from 0.18 digits in round 1 (0.12 to 0.25) to 0.04 in round 20 (-0.01 to 0.09).
- **A stage J finding did not repeat.** There the mixed team matched the best team of copies picked for each formula with hindsight. Here it
  trails, 0.77 against 0.89.
- **What-ifs help everyone.** Half what-ifs added 0.17 digits to copies (0.14 to 0.21) and 0.12 to the mixed team (0.07 to 0.19). Partners with
  half, at 0.77, scored highest, level with all at 0.76.
- **Late learning:** no difference between the mixed team and the leaver's best option in rounds 11 to 20 (-0.005, from -0.060 to 0.052).

Three of Claude's five predictions came true. The misses: that criterion 2 would hold (60%), and that the mixed team would learn more late (50%).
Command: `python -m wager.partners_j_colab --rerun`, run from `9400a26` in 4 hours on one A100. Output: `results/stage_j_rerun.json`, and every
proposal in `results/stage_j_rerun_proposals/`.

## Stage K: teams that retrain themselves

The first stage with recursive self-improvement. Teams hunt for formulas, retrain their own models on the proposals that helped them most, and hunt again
with the improved models. Three lessons, an exam before the first and after each, and three repeats. Every team has a twin retrained on its own
proposals picked at random, so only what a team gains beyond its twin counts as learning from success. Rules were locked first in `PREDICTIONS.md`.

![Scores by exam, and four differences with their intervals](results/stage_k.png)

| Criterion | Result | Verdict |
| --- | --- | --- |
| 0. Teams learn from success | they end 0.147 digits above their twins (95% interval 0.112 to 0.183), and above in every repeat | **Holds** |
| 1. Partners improve faster than copies | by 0.018 (-0.095 to 0.144). Partners gained 0.16 digits and copies 0.14 | **Not shown** |
| 2. Even the best copies fall behind | partners ahead by 0.064 (-0.029 to 0.177), or 8.9%, but behind in one repeat of three | **Not shown** |
| 3. Variety survives sharing | the mixed team's lead in variety was 0.17 before the lessons and 0.18 after them. Holding needed it to keep half | **Holds** |
| 4. Learning flow accelerates | the last lesson added 0.027 more than the first (-0.070 to 0.143) | **Not shown** |

- **The loop works.** Retraining on their own best finds raised the average team from 0.52 to 0.66 digits. Retraining on random proposals did not help.
- **Partners stayed ahead of the average team of copies** at every exam, by 0.13 digits at the start and 0.15 at the end (0.06 to 0.26). Both improved
  at much the same rate, so this run shows a head start and not a virtuous cycle.
- **The weakest model learned the most.** SmolLM copies went from 0.28 to 0.64 digits. Phi copies ended no better than their twin.
- **Sharing lessons added nothing measurable to sharing finds.** The private team, whose models each retrain only on their own finds, ended level with the
  pooled one: 0.79 against 0.78, a difference of 0.012 (-0.070 to 0.116). It kept slightly more variety, by 0.018 (0.006 to 0.029).
- **The repeats disagree on the partners' edge.** Against the best copies it was +0.19, -0.06 and +0.07. With 48 exam formulas a repeat, the test
  can miss an edge of this size.

The second and third points are exploratory. All seven of Claude's predictions went the predicted way, but only three are clear of chance: that teams learn from success,
that variety survives, and that the private team keeps more of it. The one on acceleration was given 15% and is well inside the noise.

Limits: small models, one kind of problem, three lessons, and every agent honest. Part of the learning is getting to know the generator that makes the formulas.

Command: `python -m wager.improve_k_colab --repeats 0,1,2`, run from `4bbc416` in 4.3 hours on one A100. Output: `results/stage_k.json`, and every
proposal and lesson in `results/stage_k_proposals/`. The retrained models are 1.5 GB and are not in the repository.

## What was never swept

- **Learning and testing:** the base rate of finding practices, the most an org can find in a
  season, the hours an audit costs, the limit of the free check, and the three warnings before
  impeachment.
- **People:** a free-rider's half hours, and black hats split evenly between kinds.
- **The world:** hours in a cycle, starting capacity, what an hour of work yields, how deep shocks
  and windfalls go, and how often and how long leaks run. Sweeps use the moderate shock rate only.
- **Size and length:** 18 people in three teams of six, five constraints, 60 cycles, ten seasons.
