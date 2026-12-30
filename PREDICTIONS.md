# Predictions, written before any architecture was coded

Recorded on 4 December 2026, when the repository held the moving-bottleneck world
and its reference points and no organization architecture. The git history shows
the order. The theory is scored on how many of these calls come true.

First four arms: Camelot 2.0, a SAFe-style hierarchy, Open Space, and the
Haudenosaunee council. Three worlds: calm, moderate and turbulent shock rates.

Each arm runs twice: with its own native reward model, and with the XSCALE reward
model (everyone paid on one throughput number, plus an innovation bonus paid on
the gain adopters actually saw). That separates what the structure does from what
the reward does.

## Peter Merel

Camelot with the XSCALE reward model does best in all three worlds: calm,
moderate and turbulent.

He also notes that the XSCALE reward model is not shared by SAFe, Open Space or
the Haudenosaunee, and that the Haudenosaunee have a reward model of their own.

## Claude

| World | Expected best | Why |
|---|---|---|
| Calm | A tie within 10% between Camelot, Open Space and the SAFe-style hierarchy, when all three have the XSCALE reward | Little changes, so there is little news to carry. Meeting hours cost more than they return, and the leanest structure does about as well as the best one. |
| Moderate | Camelot | Cross-team circles carry news of a moved bottleneck in one hop. The hierarchy passes it up and down, and Open Space carries it only when someone happens to convene on it. |
| Turbulent | Camelot, by its widest margin | The same reason, and the cost of slow news grows with the shock rate. |

Further calls:

1. With native rewards, the SAFe-style hierarchy does worst in every world, and most
   of its deficit against Camelot comes from the reward, not the structure. Given the
   XSCALE reward, it closes more than half the gap.
2. The Haudenosaunee council has the fewest conflicts between streams and the best
   resistance to black hats, and is the slowest to recover from a shock. It is
   competitive in the calm world with high coupling and loses in the turbulent one.
3. Open Space is the most variable arm from run to run.
4. Camelot's lead over the others grows with the shock rate.
5. The measured LLL (how long news takes to change another team's behaviour) predicts
   recovery time across all arms better than DDD or MMM do.

Calls 1 and the calm-world tie are where Claude's predictions differ from Pete's.

## What counts as Camelot losing

Added on 4 December 2026 after a critical review, and before any architecture
was coded. Peter Merel was asked for his own criteria and delegated the review's
changes to Claude, so these are Claude's.

Camelot loses this stage if any of the following happens.

1. In the turbulent world, a rival with its own native setup is ahead of Camelot,
   or within 10% of it, in more than half of the parameter draws.
2. A rival that is simply given an open book comes within 10% of Camelot across
   the calm, moderate and turbulent worlds. The advantage would then belong to
   the open book, and not to Camelot's structure.
3. Camelot's lead over the best rival does not grow from the calm world to the
   turbulent one.
4. Camelot's lead disappears when every arm is held to the same meeting hours.

Limits stated in advance, whatever the result:

- This stage uses honest rule-based agents only. Reward models cannot matter
  until black hats are added to this world, so nothing here tests the XSCALE
  reward, the unanimous veto, or Leadership as a Service. It tests communication
  structure, visibility, decision rights and meeting cost.
- Eighteen agents is below the size SAFe is designed for. No claim about SAFe at
  scale follows from this stage.
- The world is XSCALE's picture of work. A win here is a win at XSCALE's game.
- The SAFe, Open Space and Haudenosaunee arms are coded from Claude's reading of
  published material and have not been checked by a practitioner of each.

# Stage B: black hats and reward models in the same world

Written on 4 December 2026 after the first run above, and before any black-hat or
reward code exists for this world. The first run stands as recorded: with honest
agents, structure alone did not separate Camelot from its rivals.

## Rules added for this stage

Black hats, carried over from the Tragedy world and translated to this one:

- **Liar** (the open black hat): works only on the constraint it measures, and
  reports that constraint as 40% lower than it is, to draw others' effort to it.
- **Free-rider**: tells no lies, works half its working hours and teaches nobody.
- **Cartel**: works honestly and teaches practices only to other cartel members.
- **Veto hostage-taker**: blocks every agreement at any table that decides by
  consent (Camelot's tables, the Haudenosaunee councils). Planted as a stress
  test only; it does not spread.

The liar and the free-rider each take a private gain worth 10% of a wage (the
skim of the Tragedy world, or leisure). The cartel takes none. The patient black
hat and the credit ring are left out: this world has no trust ledger yet, so
they would have nothing to exploit.

Rewards, per season of 60 cycles:

- **XSCALE**: everyone in the org is paid on its one throughput number, and 10%
  of the pool is an innovation bonus shared by the gain adopters actually saw
  from practices each person taught.
- **Own objectives** (command hierarchy): half a flat wage, half on the agent's
  own team's value against the org average.
- **Flat wage** (Open Space, and SAFe, which pays nobody on local numbers).
- **Common harvest** (Haudenosaunee): the org's throughput shared equally.

Spread: a league of orgs starts with one third black hats. After each season
some agents compare themselves with one other person, half the time in their own
org and half the time in another, and copy that person's kind if it was better
off. Ten seasons.

Each rival runs with its native reward and with the XSCALE reward. Camelot runs
with the XSCALE reward and, as a control, with a flat wage. Native visibility only.

## Pete's prediction

Unchanged: Camelot with the XSCALE reward does best in calm, moderate and turbulent.

## Claude's predictions

1. Under a flat wage the league goes black whatever the structure, and throughput
   ends more than 10% below the same structure with the XSCALE reward.
2. Under the XSCALE reward the pink share ends above where it started in every
   structure. Inside a single org the free-rider still comes out ahead of its pink
   colleagues; the reward works only because people can see better-paid orgs.
3. Any rival given the XSCALE reward ends within 10% of Camelot with the XSCALE
   reward. The advantage belongs to the reward, not to Camelot's structure.
4. The Haudenosaunee council with its common harvest ends within 10% of Camelot
   with the XSCALE reward. The innovation bonus adds under 10%.
5. The command hierarchy with pay on team objectives does worst of the native setups.
6. One veto hostage-taker per org costs Camelot under 5% of throughput at 25%
   coupling, because coordination also travels second-hand.

## What counts as Camelot and the Wager losing this stage

1. The Wager loses if, under the XSCALE reward in Camelot, the pink share ends
   below where it started in more than half of the parameter draws.
2. Camelot with the XSCALE reward loses to a rival if that rival with its native
   reward ends ahead of it, or within 10% of it, in more than half of the draws
   (moderate world).
3. Camelot's structure adds nothing if a rival given the XSCALE reward ends
   within 10% of it in more than half of the draws. That would be a win for the
   XSCALE reward and not for Camelot.
4. Camelot loses on robustness if one veto hostage-taker per org costs it more
   than 10% of throughput.

Limit stated in advance: black hats here are fixed bundles of behaviour and the
only thing that moves is who copies whom, so the result depends on the copying
rule and on the size of the private gain. Both are swept.

# Stage C: testing of claims

Written on 4 December 2026 after stage B, and before any testing code exists for
this world. This changes the rules after a result: stage B had no testing, which
is the Wager's first condition, and liars prospered there. Stage B stands as recorded.

## Rules added

- **Who sees a claim.** With an open book, everyone in a stream sees every reading
  posted for it, every cycle. Without one, a claim is seen only by a teammate who
  hears it in a meeting.
- **Free check.** Everyone sees their own stream's value. A claimed reading more
  than 30% below that value cannot be true, and whoever sees it catches it.
- **Audit.** Each cycle an agent has a 10% chance of re-measuring one claim it has
  seen, for a quarter of an hour. A gap of more than 35% is a catch. Honest
  readings are noisy, so honest agents are sometimes caught too.
- **Shut out.** Two catches and you are shut out for the season: your readings
  are ignored and nobody teaches you. With an open book, catches are public and
  everyone shuts you out at once. Without one, each person counts only what they
  caught themselves.
- **Cost of being shut out.** A black hat's private gain and anyone's innovation
  bonus shrink by the share of teammates who have shut them out.

Same black hats, rewards, league and copying as stage B. Native visibility only.

## Pete's prediction

Unchanged: Camelot with the XSCALE reward does best in calm, moderate and turbulent.

## Claude's predictions

1. In Camelot with the XSCALE reward, the liar now ends worse off than its pink
   colleagues, and the pink share ends above where it started.
2. In the structures without an open book (command hierarchy, Open Space,
   Haudenosaunee council), given the XSCALE reward, the liar still ends ahead,
   and the pink share ends at least 10 points below Camelot's.
3. SAFe, whose team boards work as an open book here, matches Camelot on pink
   share when given the XSCALE reward.
4. In throughput, the Haudenosaunee council given the XSCALE reward still ends
   within 10% of Camelot. Structure shows in who prospers before it shows in output.
5. Under a flat wage, testing does not save the league even with an open book.

## What counts as losing this stage

1. The Wager loses if, in Camelot with the XSCALE reward and testing, the pink
   share ends below where it started in more than half of the parameter draws.
2. Camelot with the XSCALE reward loses to a rival if that rival with its native
   reward ends within 10% of its throughput in more than half of the draws.
3. Camelot's structure adds nothing if a rival given the XSCALE reward, with its
   native visibility, ends within 10% of Camelot's throughput and within 10
   points of its pink share in more than half of the draws.

# Stage D: a way back from a shut-out

Written on 4 December 2026 after stage C, and before the code. Stage C found that
Camelot was fragile to how testing is tuned, because a public shut-out turns one
person's mistaken catch into everyone's. Stage C stands as recorded.

## Rules added

- **A way back.** Each cycle a catch on someone's record lapses with a chance of
  one in ten, so a record clears in about ten cycles unless the person keeps
  being caught. This applies in every structure.
- **A second opinion.** With an open book, a shut-out goes public only when at
  least two different people have a live catch against the person.

Everything else is as in stage C, and the losing criteria are the same three.

## Claude's predictions

1. Camelot's median throughput across the sweep, with the XSCALE reward, rises
   from 50% to within 5% of the Haudenosaunee council's with the same reward.
2. Liars still lose in Camelot at the default settings, and its pink share still
   ends at 80% or more.
3. Criterion 2 is still lost, narrowly: the Haudenosaunee council with its common
   harvest stays within 10% of Camelot in more than half of the draws.
4. Criterion 3 is still lost: a rival given the XSCALE reward stays within 10% of
   Camelot's throughput and 10 points of its pink share in more than half of the draws.

# Stage E: the rules corrected after an independent review

Written on 4 December 2026, before any stage E code, after Peter Merel asked for a
critical review of the rules ("I'm worried we're getting unrealistic") and then for
all its corrections to be made. The review is "Critical review of the simulation
rules" (https://claude.ai/artifact/Jq5xiZZoPnCFmcjjkWietV). Stages A to D stand as
recorded, but their black-hat results rest on rules the review found invented, so
they should not be cited as evidence for or against Camelot. Stage E is a new
module (`wager/realism.py`); the earlier code is left as it was, so the earlier
results still reproduce.

## The clock

One cycle is a two-week iteration with 8 hours of attention per agent. Cadences
follow from that: SAFe PI planning every 5 cycles (10 weeks), the Open Space event
every 7 cycles (about 100 days, the Open Space Agility rhythm), the Haudenosaunee
Grand Council every 4 cycles (Pete's 2022 figure of two months) and, as a second
version, every 26 cycles (called annually, per Johansen & Mann p. 127).

## Rules changed

1. **Cheating pays only where the rules let it.** A free-rider's leisure is real
   under every reward (10% of a wage at full shirk). A liar gains only from the
   local number it lies about, in proportion to the share of its pay that rides on
   local numbers, and only in cycles when its claim was not caught. Under one
   shared number (XSCALE, common harvest) a lie earns nothing.
2. **No shut-out.** In every structure a caught claim is corrected: the catcher
   (and, with an open book, everyone) replaces it with the checked value.
   Catches travel by gossip in every conversation, within and across teams; a
   person who knows of a live catch against someone ignores that person's
   readings, but still teaches them. Catches lapse with a chance of one in ten
   a cycle. Then each structure gets its own real consequence:
   - Command hierarchy, SAFe (line management) and Open Space (it runs inside a
     host firm): a team lead who knows of two live catches against a member
     dismisses them. The newcomer who replaces them starts with no practices.
   - Haudenosaunee: council members (two per nation) are impeached after three
     live catches known in their nation, the three warnings of the Great Law.
     Ordinary members face gossip only.
   - Camelot: correction and gossip only. XSCALE publishes no further
     consequence; Pete has been asked whether Agilign has one.
   A dismissed or impeached person is paid only for the share of the season
   they served, and the newcomer's kind is drawn from the league's current mix.
3. **Liars adapt.** A liar under-reports its constraint by a set share (swept
   from 5% to 40%, default 20%) but never so far that the free check would catch
   it outright.
4. **Rivals get realistic pay, and firms can fail.** SAFe: base salary, a
   company-wide bonus of 20% of pay on the org's throughput, and 10% of pay on
   team objectives. Open Space: the host firm's pay on own objectives (half the
   wage on the team's number). Command hierarchy: own objectives, as before.
   Haudenosaunee: common harvest. Camelot: the XSCALE reward, and a flat wage as a
   control. Each season the worst-performing tenth of orgs in a league fails: its
   people lose 30% of that season's pay and the org is restaffed from the league's
   mix. The failure share is swept from 0 to 20%.
5. **Learning is found, not handed out.** Practices are no longer dropped in at a
   fixed rate. Each agent finds them at a base rate in proportion to the hours it
   works, and every conversation between people in different streams has an
   extra chance of producing one (recombination). Learning flow, the primary
   outcome, is measured as the growth rate of the org's work skill per cycle (how
   fast its ways of working improve). The fitted growth rate of throughput and the
   time to recover from a shock are reported beside it, and throughput is
   secondary.
6. **Camelot as published.** Each cycle: quality circles (one from each team),
   then each team's alignment meeting, run by LaaS so a decision is always made
   (the DRI decides if the team runs out of time), then circle reviews. One
   hostage-taker cannot block a LaaS table, and a circle veto needs all three
   members. SAFe's PI planning is a committee: each team's plan is the average of
   its members' preferred plans, so the one person who has seen a moved
   bottleneck is outweighed.
7. **The cartel is dropped** (it could only lose), and cross-org copying is swept
   down to 0.

Native setups in stage E: Camelot + XSCALE, command hierarchy + own objectives,
SAFe + company bonus, Open Space + host-firm pay, Haudenosaunee + common harvest
(Grand Council every 2 months, and annually). Each rival also runs with the
XSCALE reward.

## Pete's prediction

Unchanged: Camelot with the XSCALE reward does best in calm, moderate and turbulent.

## Claude's predictions

1. Under the XSCALE reward and the common harvest, liars end no better off than
   pinks in every structure, open book or not: the reward removes the motive, so
   stage C's open-book advantage on pink share largely disappears. A rival given
   the XSCALE reward ends within 10 points of Camelot's pink share.
2. The free-rider is the black hat that survives shared pay. Inside an org it is
   ahead of its pink colleagues in every structure; it loses ground only through
   firm failure and cross-org copying. With both set to 0 the pink share falls in
   every structure.
3. Where pay has a local stake (command hierarchy, Open Space host pay), liars come
   out ahead despite dismissals, and dismissals of honest people on false catches
   cost those structures more than 2% of throughput.
4. Camelot has the highest learning flow of the native setups at its native
   meeting hours, because it has the most cross-team conversation. The
   Haudenosaunee council is within 10% of it. At equal meeting hours Camelot's lead
   in learning flow is under 5%.
5. The Haudenosaunee council's result changes by under 3% between a two-monthly and
   an annual Grand Council, because the clans carry most of the cross-team talk.
6. SAFe with a company bonus ends within 10% of the command hierarchy on throughput
   (in stage B it was the worst arm because of the flat wage).
7. Criterion 2 below is lost: a native rival comes within 10% of Camelot's
   learning flow in more than half of the draws.

## What counts as losing this stage

1. The Wager loses if, in Camelot with the XSCALE reward, the pink share ends below
   where it started in more than half of the parameter draws.
2. Camelot with the XSCALE reward loses to a rival if that rival's native setup
   ends within 10% of Camelot's learning flow, or ahead of it, in more than half of
   the draws.
3. Camelot's structure adds nothing if a rival given the XSCALE reward ends within
   10% of Camelot's learning flow and within 10 points of its pink share in more
   than half of the draws.
4. With honest agents, Camelot's lead in learning flow disappears (under 10%) when
   every structure is held to the same meeting hours.

Limits stated in advance: every number is still a guess and is swept; 18 agents per
org; the agents are rule-based and do not choose to lie, they are born liars and
change only by copying; and the world is still XSCALE's picture of work.

# Stage F: flip-pair tests

Written on 20 December 2026, before any stage F code. Pete asked (20 December 2026)
for flip-pair testing to be added to the simulation, after a discussion of
counterfactual "flip" evaluations of small reasoning models. A flip pair is two
cases that differ by one small, decision-relevant fact, so that the right action
in one is wrong in the other (contrast sets, Gardner et al. 2020; counterfactual
minimal pairs). Getting both halves right shows the decision tracks the fact; an
org that gets the one it was going to get anyway has learned a habit, not a rule.

## The test

At one probe cycle in each run (drawn between cycles 20 and 50), one stream is
picked. Its bottleneck c0 and runner-up c1 are read from the true capacities.
The run is played twice from the same seed, so everything up to the probe is
identical:

- **Flip:** c1's capacity is set to (1 - e) times c0's. c1 is now the bottleneck,
  so the right move is to put the stream's effort on c1.
- **Hold:** c1's capacity is set to (1 + e) times c0's. c0 is still the
  bottleneck, so the right move is to keep effort on c0.

e is 0.15 (swept 0.05 to 0.30). The two halves differ by one number in one
stream. Readings, talk, books and meetings carry the news as in stage E; nothing
about the probe is announced.

Measures, over a window of k cycles from the probe (k = 1 and k = 3):

- **Hit:** in the flip half, c1 gets more of the stream's effort than any other constraint.
- **Hold:** in the hold half, c1 does not.
- **Flip rate (strict):** both. This is the headline.
- **Effort gap:** c1's share of the stream's effort in the flip half minus in the
  hold half (a continuous version that does not depend on a threshold).

Full knowledge is the ceiling and no communication the floor. Stage E's rules are
used unchanged (`wager/realism.py`); the probe only adds the one edit and the
effort log. Runs are made with honest agents and with stage E's default black-hat
mix (a third black, half liars and half free-riders), with kinds fixed (no league).

## What this tier can and cannot show

The rule-based agents do not learn to read the world better, so here the flip rate
measures how well a structure carries a decision-relevant fact to the people who
act on it: sensing, not learning. For the language-model tier the same harness
becomes the learning test: each agent decision gets flip pairs, and learning flow
can be read as the growth rate of flip accuracy across cycles. Accuracy that rises
while flip accuracy stays flat is shortcut learning. That is design only; no paid
run is made without Pete's go.

## Claude's predictions

1. Full knowledge scores above 95% strict at k = 1; no communication scores under
   10% at k = 1, because only the one owner of c1 sees the change.
2. The open book carries the fact in the same cycle, so at k = 1 Camelot has the
   highest strict flip rate of the native structures, and SAFe (also with a book) is
   at least 10 points below it because half its effort is committed to the PI plan.
3. By k = 3 the gap between Camelot and the Haudenosaunee council and command
   hierarchy narrows to under 10 points.
4. With liars, hold falls more in structures with an open book: a liar who owns c1
   under-reports it below c0 and the book spreads the false reading, so the hold
   half flips wrongly. Camelot's strict flip rate falls by more points than the
   hierarchy's.
5. Flip rate does not trend upward from early to late probes in any structure
   (no difference over 5 points), because nothing in this tier learns to sense.

## What counts as losing this stage

1. Camelot loses to a rival if, with honest agents in the moderate world at k = 1,
   that rival's native strict flip rate is within 10% of Camelot's, or ahead of it,
   in more than half of the parameter draws.
2. The open book adds nothing if, at equal meeting hours, a structure without a
   book is within 10% of Camelot's strict flip rate at k = 1 in more than half of
   the draws.
3. With liars, Camelot loses if any native rival's strict flip rate is ahead of
   Camelot's at k = 1 in more than half of the draws.

Limits stated in advance: one probe per run; e and k are guesses and are swept; the
probe edits capacity directly, which no real shock does at so precise a size; the
agents are rule-based.

## Amendment before the code: decoys and dumb baselines

Added on 20 December 2026, still before any stage F code, after an independent
check of the small reasoning model that prompted this stage showed its perfect flip
score came from a surface shortcut (a five-line word-counting rule scored 2998 of
3000; with decoy sentences the model fell to 54%). A flip test is only as good as
the shortcuts it rules out, so:

- **Decoy.** Every pair is run plain and with a decoy. The decoy is applied
  identically to both halves: the stream's highest-capacity constraint c2 is cut
  to (1 + 2e) times c0, a large drop that never makes it the bottleneck. A rule
  that chases whatever just fell will move effort to c2 and fail both halves.
- **Dumb baselines.** Each pair is also scored for two rules read straight off the
  true capacities, which every structure must beat:
  - *Stay:* keep effort on the bottleneck before the probe (hits 0%, holds 100%,
    strict 0%).
  - *Chase the drop:* put effort on the constraint whose capacity fell most at the
    probe. Without the decoy it can score well; with the decoy it should not.
- Prediction 6: every native structure beats both dumb baselines on strict flip
  rate at k = 3 with the decoy, and no structure's strict flip rate falls by more
  than 10 points when the decoy is added (the agents water-fill on believed levels,
  not on changes, so they have no change-chasing shortcut to lose).
- Losing criterion 4: a structure has learned a shortcut, not the rule, if its
  strict flip rate with the decoy is not above the better dumb baseline's.

## Second amendment, after one trial run at defaults (decoy strength)

Added on 20 December 2026 after a single trial run at default settings (100 runs per
arm, moderate world), before any full run or sweep. Reported here so nobody has to
trust us. The trial showed two things:

- The decoy as written was too weak. Water-filling keeps a managed stream's
  constraints within a few percent of each other, so cutting the top constraint to
  (1 + 2e) times c0 is a smaller fall than c1's, and "chase the drop" still scored
  78-95% with the decoy. The same tightness means the hold half is usually a small
  rise for c1 and the flip half a fall, so in this world "what fell" and "what is
  lowest" go together and chasing the drop is close to the right rule. The decoy is
  now two steps, identical in both halves: one cycle before the probe the top
  constraint gets a windfall to at least twice c0, and at the probe it falls back to
  (1 + 2e) times c0. Its fall is then larger than c1's, so a drop-chaser moves to it,
  while it never becomes the bottleneck.
- At k = 3, even full knowledge scores only about 78% strict, because once c1 has
  been raised the right effort goes back to c0. k = 1 is the cleaner window. All
  criteria are reported at both windows; criterion 4 was written for k = 3 and is
  reported as written, with k = 1 beside it.

Nothing else was changed. The trial also already shows prediction 1 failing for no
communication (about 32% strict, not under 10%): that stands as a miss.

# Stage H: orgs that compete

Written on 30 December 2026, before any stage H code and with no trial run. (Stage G, on
variety of worlds, is drafted but not committed or run.) Stage 0 ran each org alone. Honest
orgs out-learned mixed ones there, yet inside an org black hats spread until most orgs that
started half honest had collapsed. So stage 0 never tested the Wager's larger claim: that
honest groups displace dishonest ones. This stage does.

## The test

Stage 0's world, agents, rewards and copying are used unchanged, all four conditions on.
Twenty orgs of twelve form a league and play for 240 turns. At the end of each round the
slowest learners among the orgs are replaced by copies of the fastest. A copy takes over
everything: its parent's people, skill, debt and trust.

| Dial | Settings (headline first) |
| --- | --- |
| Share of orgs replaced each round | 10%; also 0, 5, 20, 30, 50% |
| Turns in a round | 20 (stage 0's game length); also 5, 10, 40 |
| Ranked by | learning flow (fitted growth of throughput over the round); also throughput, and at random |
| What a copy carries | everything ("market"); or only its mix of agents, with every org starting a fresh game each round ("run again") |
| Newcomers | 10% of seats a year of 20 turns, half of them black hats; also 0, 30% |
| Start | exactly half honest in every org; also 2/3, 5/6, 11/12 |
| Black hats | open; also patient (behaves until trusted, then cashes in) and free-rider |

"Run again" is the simulation half of the Wager: agents that did well are simulated again.
"Market" is the learning half: what an org learned compounds. Random replacement is the
control: any gain that it shows too is not competition's doing.

Newcomers matter. Without them, one org that happened to become all honest could never fall
again and would win by default.

The headline measure is the honest share of the league, averaged over the last 20 turns, over
200 leagues. An honest share of 50% or more, lower end of the 95% interval, counts as holding,
as in stage 0. Eighty per cent or more counts as outcompeting; newcomers keep 100% out of reach.

## Pete's prediction

In his words, 30 December 2026: "mutual benefit accelerates learning flow in a virtuous cycle
that rapidly outcompetes paperclippers across the Bostromverse". Scored here as: at the
headline setting the honest share reaches 80%, and does so within 120 turns. That scoring is
Claude's reading and Pete has not reviewed it.

## Claude's predictions

| # | Prediction | Odds |
| --- | --- | --- |
| 1 | With no replacement, leagues that start half honest end under 10% honest | 90% |
| 2 | At the headline setting the honest share ends below 50% | 75% |
| 3 | Some setting of share and round length, ranked by learning flow, ends at 50% or more | 70% |
| 4 | Random replacement never does, at any setting | 90% |
| 5 | Leagues that start 5/6 honest end at 50% or more at the headline setting | 65% |
| 6 | Ranking by throughput does at least as well as ranking by learning flow in most cells | 60% |
| 7 | "Market" does at least as well as "run again" in most cells | 60% |
| 8 | With testing switched off, no setting holds from half honest | 60% |
| 9 | Patient black hats leave a lower honest share than open ones at the weakest setting that holds | 75% |

## What counts as losing this stage

1. **The strong Wager** loses if, at the headline setting, the honest share ends below 50% in
   more than half of 100 draws of stage 0's parameter ranges.
2. **"Rapidly outcompetes"** loses if the headline setting does not reach 80% within 120 turns
   at stage 0's default parameters.
3. **Competition** loses as the mechanism if no setting ranked by learning flow holds from half
   honest, or if random replacement comes within 10 points wherever one does.
4. **The Wager's conditions** are each tested at the weakest setting that holds (fewest orgs
   replaced a turn; the longer round if tied). A condition does not matter there if the league
   still holds with it switched off.

If the headline fails and some other setting holds, the result is reported as the strength of
competition that the Wager needs, and not as a win.

## Checks before anyone reads a result

1. With no replacement and no newcomers, orgs that start half honest are at stage 0's published
   1.45% honest at turn 60, from the same seed and runs.
2. Stage 0's published gap and premium come back unchanged from the edited engine.
3. In a league that is all honest, with no newcomers, the honest share stays at 100%.
4. A copied org equals its parent in kinds, skill, debt and trust.

Limits stated in advance: replacement is imposed by rule, so this measures how strong
selection must be and not whether the world supplies it; the agents are rule-based and never
choose; learning compounds without limit; there are no humans in it.

# Stage I: deflationary money

Written on 30 December 2026, before any stage I code and with no trial run. Pete asked for stage H
to be run "with a deflationary currency like bitcoin".

If agents compare only what they were just paid, a currency cannot matter: it scales every pay
packet in an org alike. It can matter in two ways. Agents may copy whoever has *saved* the most,
and money that gains value keeps early earnings alive. And savings can be *staked*, so that a
caught lie costs more the more the savings are worth. This stage tests both.

## Rules added to stage H

Everything in stage H stands: its world, league, newcomers and default parameters. Added:

- **Savings.** Agents save all their pay in the currency and copy a colleague only if that
  colleague's savings are larger, by stage 0's rule (the chance is in proportion to the
  difference, measured against a tenth of the org's average savings). Newcomers arrive with
  nothing. A copied org keeps its parent's savings.
- **Currency.** A turn's pay is turned into coins at that turn's price level.
  - *Fixed supply* (bitcoin): the same number of coins is spent across the league every turn, so
    prices fall as fast as output grows, and a coin saved early buys more later.
  - *Stable prices*: a coin always buys the same.
  - *Inflating*: prices rise 5% a turn.
- **Stake.** Off, or 10% of an agent's savings lost each turn that a report or claim of its own
  fails re-execution, shared equally across the org. Honest claims sometimes fail by bad luck,
  and they pay too.
- **Baseline.** Stage H as it was: agents compare the last five turns' pay, and nothing is saved.

Each currency runs with and without the stake, from half and two-thirds honest, with no
competition, at stage H's headline (10% of orgs replaced every 20 turns) and at 20% every
5 turns, against open black hats and against free-riders.

Checks on two of the choices, at the headline with fixed supply: agents spend 10% of their savings
a turn; newcomers arrive with the org's average savings.

## Pete's prediction

None recorded. He asked for the run and did not say what he expects.

## Claude's predictions

| # | Prediction | Odds |
| --- | --- | --- |
| 1 | Without a stake, from half honest at the headline, fixed supply ends no more than 10 points above stable prices | 75% |
| 2 | It ends below stable prices, because black hats earn early and deflation preserves early earnings | 60% |
| 3 | Without a stake, inflating money ends at least as honest as fixed supply | 55% |
| 4 | With the stake, fixed supply reaches 80% honest at the headline from half honest | 65% |
| 5 | With the stake, fixed supply ends above stable prices | 60% |
| 6 | The stake adds more than the choice of currency does, at the headline from half honest | 85% |
| 7 | Free-riders still leave under 20% honest at the headline in every currency, stake or not | 80% |

## What counts as losing this stage

All at the headline from half honest, against open black hats, over 200 leagues and then over
stage 0's 100 parameter draws. Ten points is the smallest difference that counts.

1. **Deflation helps by itself** loses if fixed supply, with no stake, is less than 10 points above
   stable prices, or less than 10 points above the baseline. It also loses if it is not ahead of
   stable prices by 10 points in at least half of the draws.
2. **Deflation makes a stake bite harder** loses if fixed supply with the stake is less than
   10 points above stable prices with the stake. If stable prices with the stake already reach 80%
   there is little room left to improve, and the result is reported as no test.
3. **The stake helps** loses if it adds less than 10 points in fixed supply.

## Checks before anyone reads a result

1. The baseline reproduces stage H's published shares exactly.
2. With no growth in output and no stake, fixed supply and stable prices give identical results.
3. Coins paid out across a league with fixed supply add up to the same number every turn.
4. A stake moves savings between colleagues and never creates or destroys them.

Limits stated in advance: this is money as a store of savings and a stake, nothing more. There is
no lending, no price swings, no hoarding that starves investment and no miners. Output here grows
about 8% a turn, so deflation is far stronger than any real currency has seen. Agents still do not
choose or plan, so lower time preference, the usual argument for hard money, cannot appear.

# Stage J: diverse partners against copies and what-ifs

Written on 30 December 2026, before any stage J code and with no trial run. This is the first stage
with language models. It runs on a Google Colab GPU.

The Wager's strongest form says an agent stays because leaving costs it its partners' future
learning. That needs partners who go on teaching it things it could not get alone. An agent that
leaves still has two ways to learn: it can run copies of itself, and it can run simulations of its
own past, asking what would have happened had it gone another way. Pete's point is that all such
learning counts, closed simulations included. So partners have to beat the best mix of both, on the
same budget, and the question is whether their lead grows or fades.

## The test

Teams of four look for the formula behind some data. There are 64 hidden formulas in three
variables, made by a random generator. Each round a team makes four calls, and each call proposes
one formula. A program fits its constants and measures its error. The five best formulas so far, with
their errors, are what the next round sees. There are 20 rounds. Nothing is retrained: what a team
has learned is its record.

- **Four models from four makers:** Qwen3 4B (Alibaba), Phi-4-mini (Microsoft), SmolLM3 3B (Hugging
  Face) and Granite 3.3 2B (IBM). The variation comes from how they were made. Nobody is given a role
  or a style.
- **Teams:** the mixed team is one of each. A team of copies is four of one model, for each of the four.
- **What-ifs:** a what-if call goes back to the team's record as it stood after an earlier round,
  picked at random, and asks for a formula built differently from everything in it. Whatever it finds
  goes into the real record, so closed learning counts in full. Teams spend none, half or all of
  their calls this way.
- **Sharing or alone:** all of the above share one record. Each team also runs once with no what-ifs
  and no sharing, where each agent sees only its own five best and the team gets the best of the four.

That is 20 arms on the same 64 formulas and the same budget, 102,400 calls.

**Throughput** is digits of accuracy: minus log10 of the share of variance left unexplained on 200
points the agents never see, between 0 and 6, for the formula that fits best on the 64 points used
for fitting. **The lead** is the mixed team's digits minus the other team's. Comparisons are paired by
formula, with 95% intervals from resampling formulas.

A rehearsal on separate formulas checks that things work, and its scores are not used. A model that
gives fewer than 60% usable formulas there is swapped for Falcon3 3B (TII), then Ministral 3 3B
(Mistral). The run stops at 2 hours or about 30 Colab units. If it looks too long, the number of
formulas is cut, not the rounds.

## Pete's prediction

Asked for one, he answered: "I think you can accurately predict my response to that." So this is
Claude's reading of him and not his words: diverse partners learn faster than copies of any one of
them, the strongest included, and the lead grows.

His working model, built with Gemini, adds two calls. While partners are rich in ideas, the best
share of the budget for what-ifs is zero, because partners' ideas do not run dry and what-ifs do.
Alone, what-ifs add to learning.

## Claude's predictions

| # | Prediction | Odds |
| --- | --- | --- |
| 1 | With no what-ifs, the mixed team ends ahead of the average team of copies | 80% |
| 2 | It ends ahead by 10% or more | 55% |
| 3 | The mixed team ends ahead of the best a leaver could do: the strongest model with its best share of what-ifs | 40% |
| 4 | The lead over the average team of copies is larger at round 20 than at round 10 | 50% |
| 5 | Sharing helps the mixed team more than it helps copies | 60% |
| 6 | Teams working alone end behind teams that share, on average | 70% |
| 7 | Of none, half and all, the mixed team does best with no what-ifs | 45% |
| 8 | Copies do better with half what-ifs than with none | 55% |
| 9 | Half what-ifs add more to copies than to the mixed team | 60% |

Published work leans towards diversity in searches of this kind
([Donaghy and Rastogi 2026](https://arxiv.org/abs/2605.27130), known here from its abstract), so a
lead over the average would not be new. The leaver's best option, and whether the lead grows, are
what matter to the Wager.

## What counts as losing this stage

Each holds only if its interval excludes zero. The first two must also reach 10% of the other side's
digits, and lose below 5% or if the lead is not positive. Anything between is "not shown".

1. **Diversity beats copies:** the mixed team against the average of the four teams of copies, both
   with no what-ifs, at round 20.
2. **Even the strongest would lose by leaving:** the mixed team at its best share of what-ifs against
   the best of the leaver's twelve options (four models, three shares). To avoid picking winners by
   luck, both are chosen on half the formulas and scored on the other half, and the halves then swap.
3. **The lead grows:** criterion 1's lead at round 20 minus the same at round 10. It loses if the
   difference is zero or less.
4. **The benefit is mutual:** what sharing adds to the mixed team minus what it adds to copies. It
   loses if the difference is zero or less.

The two calls from Pete's working model are reported as true or false. They are not losing criteria:
the Wager can stand with a mixed team that also gains from what-ifs.

Limits stated in advance: small models, one kind of problem, four seats and 20 rounds. Learning here
is what goes into a record, not a change in the models. Every agent is honest, so this measures what
a leaver would give up and not whether anyone leaves. What-ifs may also change how likely an agent
thinks it is that it is being simulated, and nothing here measures that. Formulas have a ceiling, and
a lead can fade because both teams reach it.

## Added before any run: repeated ideas

Added on 30 December 2026 after the stage J code (`709567a`) and before any model had been called,
at Gemini's suggestion. Four copies share one set of habits, so they may keep proposing the same
thing. Two measures, taken from every proposal: how often two calls in the same round give the same
structure, and how often a proposal repeats a structure the team had already tried. Constants, signs
and the order of sums and products are ignored. These explain a result and are not losing criteria.

| # | Prediction | Odds |
| --- | --- | --- |
| 10 | In the same round, copies repeat each other more often than the mixed team's members do | 85% |
| 11 | Half what-ifs cut how often copies retry a structure | 65% |

## Added before the run: learning flow as its own reward

Added on 30 December 2026, before the run and with no rehearsal output seen. Pete: "Don't forget that
learning flow is its own reward." If so, what an agent stays for is learning itself, and a prize for
leaving counts only for the learning it buys.

Learning in a round is the digits gained in it. Added up over all rounds, that is the final digits,
so criteria 1 and 2 already compare total learning. Criterion 3 compares learning in rounds 11 to 20,
which is what an agent deciding at round 10 would be choosing between. One measure is added: learning in
rounds 11 to 20 by the mixed team, minus that of the leaver's best option, both picked as in
criterion 2. It is reported beside the criteria and is not one of them.

| # | Prediction | Odds |
| --- | --- | --- |
| 12 | The mixed team learns more in rounds 11 to 20 than the leaver's best option does | 40% |

The models are not themselves rewarded for learning here. The run asks where the learning is, not
whether an agent wants it.

## Changed after the first rehearsal, before the run

Added on 30 December 2026. The first rehearsal (8 separate formulas, 4 rounds) showed three faults,
all in the setup:

- **The formula reader threw away good answers** over their layout, such as "= w" at the end or a copied
  "leaves 5.6%". Usable replies were 88% (Qwen), 80% (SmolLM3), 38% (Granite) and 35% (Phi). The reader now
  accepts these layouts, and formulas may use 16 constants, up from 10, because models often wanted more.
- **The problems were too hard to show learning.** Hidden formulas now add two terms, not three.
- **The record shown to agents repeated each formula with its fitted numbers**, and models copied the
  layout. It now shows the error and the formula only.

The changes apply to every team alike. That rehearsal printed four-round scores for each team, and
Claude saw them. They were small and scattered, and no prediction or criterion was changed. From now
on a rehearsal prints only the average over all teams, and each one uses new formulas.

The second rehearsal (8 new formulas, 6 rounds, averages only) showed learning, from 0.86 to 1.12 digits,
but agents kept piling on terms. That made 43% of Phi's replies unusable and the fitting too slow. Every
agent is now told that the true formula is two terms added together, and a formula may use at most
8 constants. The program solves exactly for the constants a formula is linear in, which finds slightly
better fits than before.

# Stage J rerun: 512 new formulas

Written on 30 December 2026, before the rerun. Stage J's second criterion, that even the strongest model
would lose by leaving, was lost by a hair on 64 formulas. Checked afterwards, a test that size would have passed
only 27% of the time if the effect it saw were real. On 512 it would pass 92% of the time.

- **Same as before:** the models, prompts, budget, 20 rounds, scoring and criteria 1 to 3, word for word.
- **Different:** 512 new formulas from a new seed, and no teams working alone, so criterion 4 is not tested again.
- **One go.** Whatever this says on criteria 1 to 3 replaces stage J's verdicts on them. The 64 formulas are not pooled in.
- Every proposal is copied off the machine after each round.

| # | Claude's prediction | Odds |
| --- | --- | --- |
| 1 | Criterion 1, diversity beats copies, holds | 95% |
| 2 | Criterion 2, even the strongest would lose by leaving, holds | 60% |
| 3 | Criterion 3, the lead grows, holds | 50% |
| 4 | The mixed team does best with half what-ifs, not none or all | 65% |
| 5 | The mixed team learns more in rounds 11 to 20 than the leaver's best option | 50% |

Pete's prediction stands as recorded in stage J.

# Stage K: partners that improve themselves

Written on 30 December 2026, before any stage K code. In stage J a team's record grew but its models never
changed. Here they do. Each team retrains its models on its own best finds, and the improved models make
the next finds. Pete asked for this as recursive self-improvement (RSI). It is a mild form: the models learn from their
own work, but cannot change their code or how they are trained, and the number of generations is fixed.

It bears on the Wager in two ways. If learning flow is its own reward, what matters is whether learning keeps growing, and with
whom. And partners who all learn from the same finds may come to think alike, so that sharing uses up
the variety that made it worth staying.

## The test

- **Teams:** stage J's mixed team and four teams of copies. Everyone spends half their calls on what-ifs, the best share for the
  mixed team in stage J, and shares one record.
- **A generation** has three steps. *Exam:* 48 formulas, 6 rounds. The same 48 come back every generation and are never trained on.
  *Hunt:* 64 new formulas, 8 rounds, the same for every team. *Lesson:* the team's models are retrained on 128 of its
  own proposals from the hunt, each with the prompt that led to it.
- **Which 128:** the ones that cut the team's error the most when they were made. In the mixed team all four models get
  the same 128, whoever found them. A team of copies has one model to retrain. Every model gets the same number of
  examples and the same training.
- **Twins:** every team has a twin that starts from the same models and gets 128 of its own usable proposals picked at random.
  Only what a team gains beyond its twin counts as learning from success.
- **Three lessons, so four exams,** numbered 0 to 3. Each lesson builds on the last.
- **Three repeats,** each with its own exam, hunts and random choices, so 144 exam formulas in all.
- **Score:** stage J's digits of accuracy, at the end of each exam.

If a rehearsal prices this above what is left of the 120 units set for this and the stage J rerun, repeats are cut to
two. Below two it is not run.

## Pete's prediction

He has not been asked for one on this test. From what he has said, that mutual benefit accelerates learning flow in a
virtuous cycle, Claude reads him as expecting partners to improve faster and the gains to grow. That is a reading and not
his words.

## Claude's predictions

| # | Prediction | Odds |
| --- | --- | --- |
| 1 | Learning from success works: teams gain more than their twins | 75% |
| 2 | Partners improve faster than copies | 40% |
| 3 | After three lessons the mixed team is ahead of the best team of copies | 45% |
| 4 | The mixed team keeps at least half of its lead in variety | 45% |
| 5 | The mixed team's gains grow from lesson to lesson | 15% |

## What counts

Intervals are 95%, from resampling exam formulas within each repeat. "Holds" needs the interval clear of the mark and
the average on the same side in every repeat. Anything between holding and losing is "not shown".

0. **No answer:** if the five teams' average gain from exam 0 to exam 3 is not above their twins' with an interval clear of zero, the
   retraining did not teach success, and criteria 1 and 4 count neither way.
1. **Partners improve faster:** the mixed team's gain from exam 0 to 3, minus the average gain of the teams of copies. Holds
   above zero. Loses at zero or less.
2. **Even the best copies fall behind:** the mixed team at exam 3 against the best of the four teams of copies, chosen on half the formulas and
   scored on the other half. Holds at 10% or more of the copies' digits. Loses below 5%.
3. **Variety survives sharing:** variety is how often two calls in the same round of an exam give different structures. The mixed
   team's lead in variety over copies at exam 3, less half of that lead at exam 0. Holds above zero. Loses at zero or less.
4. **Learning flow accelerates:** the mixed team's gain from the last lesson minus its gain from the first. Holds above zero. Loses
   at zero or less.

Limits stated in advance: small models, one kind of problem, three lessons and few repeats. All hidden formulas come from one
generator, so part of the learning is getting to know that generator, and scores have a ceiling. Every agent is honest.

## Added before the code: pooled or private lessons

Added on 30 December 2026, before any stage K code, at Gemini's suggestion. A second mixed team, "private", shares its record like
the first, but each model is retrained only on its own finds: the 128 that cut the team's error the most among its own proposals.
Set beside the first mixed team, it separates sharing finds from sharing lessons. It has no twin. It is reported beside the
criteria and is not one of them. If the price is too high, it is the first thing to be dropped.

A twin starts from the same models as its team, so exam 0 and the first hunt are run once and used for both.

| # | Claude's prediction | Odds |
| --- | --- | --- |
| 6 | At exam 3 the private team has more variety than the pooled one | 70% |
| 7 | At exam 3 the private team has the higher score | 45% |

# Stage I check: free-riders, the audit and the stake

Written on 30 December 2026, before this run, at Grok's suggestion. Stages H and I found in follow-ups, so after the fact, that
free-riders win unless each agent's share of the debt is audited, and that a stake then all but removes them. This registers the
claim and tests it on fresh randomness: a new seed for the standard world, and 100 new draws of its parameters.

Leagues compete as in stage H's headline case and start half honest. Every black hat is a free-rider. Savings are in the
fixed-supply currency. There are four arms: neither safeguard, the 10% stake only, the audit only, and both.

**The claim holds if** free-riders stay competitive without the audit and are displaced with both:

1. With neither, and with the stake only, the honest share ends under 50% in the standard world and in at least 80% of draws.
2. With both, it ends at 80% or more in the standard world and in at least 80% of draws.

It loses if either part fails in the standard world or in half the draws. Anything between is "not shown". The audit alone is reported and not judged.

| # | Claude's prediction | Odds |
| --- | --- | --- |
| 1 | Part 1 holds | 90% |
| 2 | Part 2 holds | 85% |
| 3 | The audit alone displaces free-riders in under 80% of draws | 80% |

## Settled by the rehearsal, before the run

Added on 30 December 2026. The rehearsal used separate, smaller hunts and exams, and printed only averages over all teams (0.62,
0.60 and 0.59 digits, on 8 formulas, too few to read). It led to fixes in memory use and in loading models, none in the rules. Each lesson
is 48 steps on 128 examples, seen three times. Three repeats are priced to fit under the cap, at about 85 minutes each. If the
measured cost shows they will not, the third is dropped on cost alone, before its results are looked at.

# Stage L: does starting with The Agile Way help a team learn?

Drafted on 30 December 2026, revised that evening after Grok and Gemini reviewed the draft, and fixed before any stage L run. The idea is
Pete Merel's: open every agent's prompt with The Agile Way, his refactoring of the Tao Te Ching.

**Who has a stake:** Pete wrote the text and may license it, so he has an interest in the result. The rules below are fixed before
anything runs, and the result is published whichever way it goes.

**What is public:** the text is unfinished and private. Only its fingerprint is published, so nobody can rerun the arms that use it, or
its two shuffles, without a copy from him. The test copy is 66 chapters and 4,527 words, with three "XXX" work markers removed. Its sha256 is
`a7ef1fb10afa0c8c8a0f03b9223fe91111538c8b74a45717b60a3debd634aeb1`. No prompt or raw reply is saved.

## The test

Stage J's game and models: teams of four propose formulas, share one record, and a program fits and scores them. 512 new formulas, 10
rounds, no what-ifs. Every call in a team starts with the same opening. The mixed team plays with all eight:

| Opening | What it is | Words | Used for |
| --- | --- | --- | --- |
| nothing | the task alone | 0 | criterion 2 |
| agile | The Agile Way, whole | 4,527 | the text under test |
| unrelated | the whale chapter of *Moby-Dick*, cut to the same length | 4,527 | criteria 1 and 4 |
| words | The Agile Way with all its words in random order | 4,527 | criterion 1 |
| lines | The Agile Way with all its lines in random order | 4,527 | reported: does the order matter? |
| gemini | a cooperative search prompt that Gemini wrote without seeing The Agile Way | 345 | criterion 3 |
| plain | ordinary prose saying share, experiment and let go, written by Claude, who has read The Agile Way | 93 | criterion 3 |
| gnl | Pete's earlier *GNL Tao Te Ching* 2.07, which he released under the GNU GPL | 6,034 | reported |

The four teams of copies play with agile and unrelated only.

## What counts

Digits of accuracy after 10 rounds, paired by formula, with 95% intervals. For 1 to 3 the mixed team with the agile opening is set against
the mixed team with another. A comparison holds if the lead is 10% or more with an interval clear of zero, and is lost below 5%. Anything between
is "not shown". Where a criterion names two openings, it holds only if both comparisons hold, and is lost if either is lost.

1. **Its content helps:** agile against unrelated, and against words. The first is readable but not his. The second is his vocabulary with the
   meaning gone. Beating only one has another explanation: style in the first case, and the harm done by gibberish in the second.
2. **It is worth having:** agile against nothing.
3. **It beats short prompts:** agile against gemini, and against plain.
4. **It helps partners more than copies:** the mixed team's lead of agile over unrelated, less the copies' average lead of agile over
   unrelated. Holds if the interval is above zero, and is lost at zero or less.

Reported and not judged: agile against lines and against gnl, every opening against nothing, and the share of usable replies with each opening.

## What the review changed

- **512 formulas in place of 256.** On the noise of stage J's rerun, 256 would miss a true 15% lead about one time in three, and 512 about one time in
  seven. A criterion with two comparisons misses more often than that. To pay for it, copies play with two openings in place of five.
- **Two shuffles.** Both reviewers asked for a shuffled Agile Way, Gemini by lines. Claude judges by words and reports lines, because many of the lines are
  complete sayings: shuffling them keeps much of the content, so that comparison tests the order and not the content.
- **A longer rival by another author.** Both said the 93 words were too short, and too close to the text. Gemini's prompt is used exactly as it came.
  Parts of it do not fit this game: it asks for hypotheses where only a bare formula counts, and tells agents to tighten constants, which the program fits. If that hurts it,
  beating it would mean little, so the plain prompt stays as a second rival.
- **Criterion 4** was already a difference of differences, as Gemini asked, and uses only openings that both kinds of team get.

## The price

The cap is 50 Colab units for the whole of stage L. A rehearsal on other formulas, which prints no scores by arm, sets the price. If the full run would not fit, these go in order: gnl, then lines, then
formulas down to 384.

**Changed on 31 December 2026, after two rehearsals and before the run.** The long texts make every call slow, and the rehearsals put the whole design at some 66 units. Even with every
cut above it would pass the cap. Instead of cutting, the run is split into batches of 64 formulas, each with every judged arm, and gnl and lines are left for later. The batches that fit under the cap run now.
Nobody sees a score by arm until the run is over. Pete then decides, on cost alone, whether to pay for the rest, up to 512 formulas and the two reported openings. If he does not, the same rules are applied to the
formulas that were run, and the write-up says how many. The rehearsals showed only the average over every team and the share of usable replies.

**Settled on 31 December 2026, with 12% of the calls made and no score by arm seen by anyone.** Pete chose to pay for the whole design: 512 formulas and all eight openings. So the run no longer has an early stop to decide.

**Noted at the same time, from the share of usable replies.** Qwen copies give a usable formula in 77% of calls with agile and in all of them with unrelated. The other copies differ by less than seven points, and the mixed team
is within three and a half points across openings. If agile lowers what Qwen copies score, that would raise criterion 4 for a reason that has nothing to do with partners. So criterion 4 is also reported without the Qwen copies, and a "holds" that
needs them is described that way.

## Predictions

Odds that each criterion holds. The reviewers gave theirs on the draft, where 1 meant beating unrelated text and 3 meant beating a single plain prompt. Grok also
gave odds for a design with a scrambled control, a longer independent prompt and 512 formulas.

| Criterion | Claude, draft | Claude, final | Gemini | Grok, draft | Grok, revised design |
| --- | --- | --- | --- | --- | --- |
| 1 | 25% | 20% | 20% | 12% | 20% |
| 2 | 15% | 15% | 12% | 18% | 25% |
| 3 | 15% | 10% | 8% | 8% | 15% |
| 4 | 15% | 10% | 10% | 10% | 12% |

Claude's others:

| # | Prediction | Odds |
| --- | --- | --- |
| 5 | The unrelated text lowers the mixed team's score against nothing | 65% |
| 6 | The plain opening raises the mixed team's score against nothing | 50% |
| 7 | Gemini's opening raises the mixed team's score against nothing | 50% |
| 8 | Agile leads lines, with an interval clear of zero | 10% |

Limits stated in advance: these models are small, and a long poem may be more than they can use. The game asks for formulas and every agent in it is
honest, so it cannot show whether the text makes agents more cooperative when cheating pays. Both reviewers propose the same test of that: let an agent
withhold a good find for a private payoff. That is a separate stage. Nor does this show what the text does for larger models.
