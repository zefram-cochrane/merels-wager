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
