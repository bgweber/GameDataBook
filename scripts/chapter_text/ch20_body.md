This chapter tunes Gem Garden's difficulty with the calibrated simulator, the refine step of the analytics loop on the game's first ten levels. It starts with the question designers ask most about difficulty, what win rate keeps players playing, and answers it twice. The first answer comes from the live game's telemetry, where skill biases it, and the second from a randomized experiment on move limits. Then the chapter tunes the first ten levels to an 80% win rate, predicts the effect with the calibrated simulator, and checks the prediction against the players. It ends with a rule that adds moves for a player who is stuck, and with the parts of difficulty that data can't decide.

On *Sunset Overdrive*, the open-world Xbox One game, players fought mobs, waves of enemies that came at them in small arenas.
How hard those fights should be was a design decision, and Insomniac's
designers made it. Most of the work happened in design and in playtests.
The Microsoft Studios user research team ran the playtests and measured
how often players failed each arena encounter. I was mostly an observer on
this part of the project, and I helped compile the data we sent to
Insomniac as feedback. The designers then changed the strength and size of
the mobs to get the difficulty they were after.

That's how difficulty tuning works on a console game. The team tunes before
launch with a few hundred playtest sessions, and then the game ships. A
free-to-play game keeps tuning after launch, with telemetry from every
player and with experiments, so the levels a new player sees can change
from one month to the next. The method is the same in both kinds of game.
Measure how often players fail, compare that with the difficulty the
designer wants, and change the content. What differs is how much data
there is, and how easily that data can mislead you.

This chapter tunes with the skill bot, through the simulator calibrated to the players. The
next two chapters build better bots. They sharpen the measurement, but
tuning doesn't have to wait for them. The order matters in another way.
Tuning against a simulator that hasn't been calibrated tunes the game for
players who don't exist, so calibration comes first.

## The Lever and the Target

A match-3 designer has many levers on difficulty, from the pieces on the
board to the colors that fall in. The simplest is the move limit, and it's
the one this chapter pulls. Each level's limit is in its level file, so a
change ships as a config update and needs no new client.

To tune with move limits, the simulator needs win rates at limits other
than the designed ones. The engine's skill bot measured every level at 6
and 3 fewer moves and at 3 and 6 more, 100 games for each level and skill,
on the same game seeds as the base table. Across levels and skills, the
bot's mean win rate goes from ⟪tab_m6⟫ at 6 fewer moves to ⟪tab_z⟫ as
designed and ⟪tab_p6⟫ at 6 more. At skill 0.2, near the players' average,
it goes from ⟪tab2_m6⟫ to ⟪tab2_z⟫ to ⟪tab2_p6⟫. The simulator reads these tables through a new option, so its
output with the option off is unchanged.

The players are the calibration's "real" population, the
one whose traits stayed hidden from the fit. Here they stand in for the
live game, ⟪installs⟫ installs over 30 days. With the levels as designed,
they win ⟪live_win⟫ of their attempts in the first week. By day 30,
⟪live_frust⟫ of them have quit from frustration and ⟪live_bored⟫ from
boredom, and ⟪live_week5⟫ are still playing in their fifth week. Most of
the rest drift away for reasons that have nothing to do with the game.
The calibrated simulator plays the same levels with the settings the fit
found. A studio would have only that simulator and the telemetry.

The target is a design decision, not a statistic. *Game Balance*, Ian
Schreiber and Brenda Romero's book on the subject, treats balance as making
a game fair while keeping it challenging. Its chapters on progression
describe a difficulty curve as something a designer shapes for the
experience they want.[^c20-balance] Oscar Clark's *Playing with Balance*
makes the same case for free-to-play. It frames progression and difficulty
as a balance of curiosity, challenge, frustration, and satisfaction across
weeks of play.[^c20-clark] The data's job is to say where the game
is on that curve, what moving it will do, and what it costs.

## The Sweet Spot in Telemetry

My Madden NFL 11 work asked what
win rate was best for retention, and found that players with win rates
between 40% and 60% played the most games.[^c20-madden] We presented that
as a correlation, and it's the kind of answer telemetry gives. A studio can
compute the same curve for Gem Garden from its own events. Take each
player's win rate in their first week, group the players, and see how many
are still playing in their fifth week.

![Week-5 retention by first-week win rate in the live game. Left, all players with at least 10 attempts in their first week, with the mean true skill of each group above it. Right, the same curve within thirds of true skill; points with fewer than 100 players are left out. Simulated data.](../assets/tuning-observed.png){#fig-tuning-observed fig-alt="Two line charts of the share still playing in week 5 against first-week win rate in bins from under 50% to the 90s. On the left, the curve rises from ⟪obs_low⟫ for players under 50% to a peak of ⟪obs_peak⟫ at ⟪obs_peak_bin⟫, then falls to ⟪obs_high⟫ in the 90s; mean skill rises from ⟪obs_low_skill⟫ to ⟪obs_high_skill⟫ across the bins. On the right, three curves for the lowest, middle, and highest thirds of skill, covering different ranges of win rate."}

The curve in @fig-tuning-observed has the shape designers expect. Retention
rises from ⟪obs_low⟫ for players who win less than half their attempts to
⟪obs_peak⟫ for those who win ⟪obs_peak_bin⟫, then falls to ⟪obs_high⟫ for
players who win almost everything. Read as a recipe, it says to tune the
game so players win about ⟪obs_peak_bin⟫ of their attempts.

The recipe doesn't follow from the curve. Every player in the live game played the same levels, so differences in win rate come from skill and luck, not from the levels. Across these ⟪obs_players⟫ players, the correlation
between true skill and first-week win rate is ⟪obs_corr⟫, and the numbers
above the left panel show mean skill climbing from ⟪obs_low_skill⟫ to
⟪obs_high_skill⟫. The curve mixes what difficulty does to a player with
who the players are. The right panel splits players into thirds by true
skill, which a studio can't see. Each third covers a different range of win
rates, and each has its own peak, at ⟪within_low_peak⟫ for the lowest
third, ⟪within_mid_peak⟫ for the middle, and ⟪within_high_peak⟫ for the
highest. None of them answers the designer's question either, because
within a third, a higher win rate still means a more skilled or luckier
player.

## The Sweet Spot from an Experiment

To learn what difficulty does, change the difficulty and nothing else. The
experiment splits new installs at random into five groups of ⟪arm_n⟫. One
group plays the designed levels, and the others play every level with 6
fewer, 3 fewer, 3 more, or 6 more moves. Level 12's three extra moves were a one-level version of this test.

: Five groups of new players, each playing every level with a different move limit, over each player's first 30 days. Week-5 retention has a standard error of about ⟪z_week5_se⟫ points in each group. Simulated data. {#tbl-tuning-experiment}

| Moves added | First-week win rate | Still playing in week 5 | Days played | Revenue | Quit from frustration | Quit from boredom |
|---|---|---|---|---|---|---|
| -6 | ⟪m6_win⟫ | ⟪m6_week5⟫ | ⟪m6_days⟫ | ⟪m6_rev⟫ | ⟪m6_frust⟫ | ⟪m6_bored⟫ |
| -3 | ⟪m3_win⟫ | ⟪m3_week5⟫ | ⟪m3_days⟫ | ⟪m3_rev⟫ | ⟪m3_frust⟫ | ⟪m3_bored⟫ |
| 0 | ⟪z_win⟫ | ⟪z_week5⟫ | ⟪z_days⟫ | ⟪z_rev⟫ | ⟪z_frust⟫ | ⟪z_bored⟫ |
| +3 | ⟪p3_win⟫ | ⟪p3_week5⟫ | ⟪p3_days⟫ | ⟪p3_rev⟫ | ⟪p3_frust⟫ | ⟪p3_bored⟫ |
| +6 | ⟪p6_win⟫ | ⟪p6_week5⟫ | ⟪p6_days⟫ | ⟪p6_rev⟫ | ⟪p6_frust⟫ | ⟪p6_bored⟫ |

@tbl-tuning-experiment and @fig-tuning-experiment tell a different story
from the telemetry. Removing moves hurts quickly. At 6 fewer moves, players
win ⟪m6_win⟫ of their first-week attempts, and week-5 retention falls from
⟪z_week5⟫ to ⟪m6_week5⟫. Adding moves helps far less than the observed
curve promised. Retention is highest with ⟪best_week5_arm⟫, at
⟪best_week5⟫, only ⟪best_gain⟫ points above the designed limits, and
days played peak there too. In the live game, retention more than doubled
between the lowest win rates and the best ones. In the experiment, the
groups from 3 fewer to 6 more moves span win rates from ⟪m3_win⟫ to
⟪p6_win⟫, and their retention stays between ⟪m3_week5⟫ and ⟪p3_week5⟫.
The players at the top of the observed curve were skilled, not lucky with
their levels. The observed curve also counts only players with at least 10 attempts in their first week. That puts it higher than the experiment's curve, which counts every install, so compare the shapes.

![The randomized difficulty experiment. Left, week-5 retention against first-week win rate for the five groups, labeled by moves added, beside the observed curve from the live game. Right, the share of each group who quit by day 30 from frustration and from boredom. Simulated data.](../assets/tuning-experiment.png){#fig-tuning-experiment fig-alt="On the left, the experiment's five points form a low, flat arch from ⟪m6_week5⟫ at 6 fewer moves to about ⟪z_week5⟫ near the designed limits, well below the dashed observed curve, which peaks near ⟪obs_peak⟫. On the right, frustration quits fall from ⟪m6_frust⟫ at 6 fewer moves to ⟪p6_frust⟫ at 6 more, and boredom quits rise from ⟪m6_bored⟫ to ⟪p6_bored⟫, crossing between the designed limits and 3 more moves."}

The right panel shows why the curve is flat near the top. Every move added
trades one kind of quitting for another. Frustration quits fall from
⟪m6_frust⟫ to ⟪p6_frust⟫ across the groups, and boredom quits rise from
⟪m6_bored⟫ to ⟪p6_bored⟫. That's the trade-off behind the simulator's sweet spot, and the experiment found it without knowing how the simulator works. In a real game the same trade happens, but nobody
labels a quit with its reason.

Revenue moves the other way. Players in the hardest group run out of lives
more often and are more frustrated when they do. In the simulator, that's
when players buy coins for a refill, so this group spends ⟪rev_up⟫ times as
much as the control group in their first 30 days. The easiest group spends
⟪rev_down⟫ less. The direction matches the genre, but the mechanism is only
part of it. Games like Royal Match earn most of their money from players
who are about to fail, on the "out of moves" screen that offers a few more
moves for coins.[^c20-naavik] Gem Garden's simulator models only the refill
side. Its players never see an offer of extra moves, so it can't say how
much of a near miss turns into revenue. @sec-economy-design adds that
offer.

That's a trade-off every free-to-play studio has to weigh, and the
experiment puts a number on each side of it. A field experiment by Ascarza,
Netzer, and Runge found that easing difficulty can raise revenue too.
Easier rounds for players at risk of quitting brought more play and more
revenue, because players who stayed later paid for content.[^c20-ascarza]
Gem Garden's simulated players don't pay to unlock content, so that path
isn't in the simulator either. Both gaps show the limits of the simulator. It shows whether a method finds an effect,
not how large the effect will be in a real game.

## Tuning the First Ten Levels

An onboarding goal could be that new players rarely fail while they learn
the game. Take a target of an 80% win rate on each of the first ten
levels. The designed
levels miss it badly for these players, who win between ⟪b4⟫ and ⟪b9⟫ of
their attempts on them, ⟪before_mean⟫ on average.

To tune each level, the calibrated simulator replays its own players'
attempts on that level through each move table, with each attempt at the
skill the player had when they made it. That predicts the level's win rate
for players like these at every limit from 6 fewer to 6 more. Interpolating
between the measured limits and rounding to a whole move gives the limit
whose predicted win rate is closest to 80%. The tool then measures the new limits exactly with the bot, so the simulator never relies on the interpolated rates.

The prediction and the choice are two functions in `code/ch20/tuning.py`.
The first recomputes each attempt's skill the way the simulator sets it,
the player's skill plus what they've learned from their attempts so far,
and averages the measured win rates at that skill:

```python
a = r["a"].sort_values(["k", "start"])
a["total"] = a.groupby("k").cumcount() + 1
p = r["players"]
skill = np.array([p[k].skill for k in a.k.values])
learn = np.array([p[k].learning for k in a.k.values])
a["skill"] = np.clip(
    np.minimum(1.0, skill + learn * np.log1p(a.total.values)), 0, 1)
out = {}
for l in levels:
    s = a.skill[a["level"] == l].values
    b = lv.base(l)
    out[l] = {d: float(np.interp(s, lv.skills, tab[d][0][b]).mean())
              for d in sorted(tab)}
```

The second fills in the offsets between the measured ones and takes the
one closest to the target:

```python
for l, rates in pred.items():
    ds = np.array(sorted(rates))
    ws = np.array([rates[d] for d in ds])
    grid = np.arange(ds.min(), ds.max() + 1)
    wi = np.interp(grid, ds, ws)
    out[l] = int(grid[np.argmin(np.abs(wi - target))])
```

⟪chg_sentence⟫ @fig-tuning-first-ten shows each level
before and after. The calibrated simulator predicted an average win rate of
⟪after_cal_mean⟫ on the tuned levels, and the real players won
⟪after_real_mean⟫. Level 10 still falls short, at ⟪a10⟫, even with 6 extra moves, the edge of the measured range. A level that can't reach its target within a sensible move limit fails a quality check, and it goes back to be changed or discarded. @sec-generating-levels adds that check to the level generator.

![Levels 1 to 10 before and after tuning to an 80% win rate. Gray, the real players' win rate as designed; aqua, the calibrated simulator's prediction after tuning; blue, the real players after tuning. Numbers above the bars are the moves added. Simulated data.](../assets/tuning-first-ten.png){#fig-tuning-first-ten fig-alt="Grouped bars for levels 1 to 10. The gray bars, before tuning, sit between ⟪b4⟫ and ⟪b9⟫. After tuning, the aqua and blue bars are close to each other and near the dashed 80% target on most levels. The moves added, from ⟪extra_min⟫ to ⟪extra_max⟫, are printed above each level."}

```{=latex}
\needspace{18\baselineskip}
```

: The first ten levels' move limits as designed and as tuned to an 80% win rate, with each level's win rate over players' first 30 days. Simulated data, ⟪installs⟫ players. {#tbl-tuning-limits}

| Level | Designed moves | Tuned moves | Win rate before | Predicted after | Real after |
|---|---|---|---|---|---|
| 1 | ⟪m1⟫ | ⟪t1⟫ | ⟪b1⟫ | ⟪p1⟫ | ⟪a1⟫ |
| 2 | ⟪m2⟫ | ⟪t2⟫ | ⟪b2⟫ | ⟪p2⟫ | ⟪a2⟫ |
| 3 | ⟪m3⟫ | ⟪t3⟫ | ⟪b3⟫ | ⟪p3⟫ | ⟪a3⟫ |
| 4 | ⟪m4⟫ | ⟪t4⟫ | ⟪b4⟫ | ⟪p4⟫ | ⟪a4⟫ |
| 5 | ⟪m5⟫ | ⟪t5⟫ | ⟪b5⟫ | ⟪p5⟫ | ⟪a5⟫ |
| 6 | ⟪m6⟫ | ⟪t6⟫ | ⟪b6⟫ | ⟪p6⟫ | ⟪a6⟫ |
| 7 | ⟪m7⟫ | ⟪t7⟫ | ⟪b7⟫ | ⟪p7⟫ | ⟪a7⟫ |
| 8 | ⟪m8⟫ | ⟪t8⟫ | ⟪b8⟫ | ⟪p8⟫ | ⟪a8⟫ |
| 9 | ⟪m9⟫ | ⟪t9⟫ | ⟪b9⟫ | ⟪p9⟫ | ⟪a9⟫ |
| 10 | ⟪m10⟫ | ⟪t10⟫ | ⟪b10⟫ | ⟪p10⟫ | ⟪a10⟫ |

@tbl-tuning-limits lists the limits themselves, the change a designer would
make in each level file. Nothing in this chapter writes them back. The
tuning is a forecast, and the studio's next step would be to ship the new
limits to a share of players as an experiment, as the first experiment did for level 12.

Getting each level's win rate right is the easy part. What a studio wants
to know is what the change does to players, and the calibrated simulator
can predict that too, by playing its players through the game twice, with
and without the change, with the same luck. @tbl-tuning-first-ten puts that
prediction beside what happened to the real players.

```{=latex}
\needspace{14\baselineskip}
```

: The effect of tuning levels 1 to 10 to an 80% win rate over each player's first 30 days, predicted by the calibrated simulator, predicted again with boredom tolerance at its real value, and measured on the real players. Changes in shares are in percentage points, with standard errors in parentheses. Simulated data, ⟪installs⟫ players in each pair of runs. {#tbl-tuning-first-ten}

| Change | Calibrated simulator | Calibrated, real boredom | Real players |
|---|---|---|---|
| First-week win rate | ⟪pr_win⟫ | ⟪rb_win⟫ | ⟪rl_win⟫ |
| Days played | ⟪pr_days⟫ (±⟪pr_days_se⟫) | ⟪rb_days⟫ (±⟪rb_days_se⟫) | ⟪rl_days⟫ (±⟪rl_days_se⟫) |
| Still playing in week 5 | ⟪pr_week5⟫ | ⟪rb_week5⟫ | ⟪rl_week5⟫ |
| Revenue | ⟪pr_rev⟫ (±⟪pr_rev_se⟫) | ⟪rb_rev⟫ (±⟪rb_rev_se⟫) | ⟪rl_rev⟫ (±⟪rl_rev_se⟫) |
| Quit from frustration | ⟪pr_frust⟫ | ⟪rb_frust⟫ | ⟪rl_frust⟫ |
| Quit from boredom | ⟪pr_bored⟫ | ⟪rb_bored⟫ | ⟪rl_bored⟫ |

The simulator predicted the change in win rate, frustration, and revenue
well. It predicted ⟪pr_days⟫ days played, and the real players played
⟪rl_days⟫, so it overestimated the gain by about ⟪overshoot⟫. It also predicted boredom quits would rise by ⟪pr_bored_abs⟫ points, and they rose by ⟪rl_bored_abs⟫. The gap comes from boredom. The calibration couldn't separate boredom tolerance from skill and early quitting, and
it settled on a value higher than the real one, so its players tolerate
easy wins better than the real players do. Easier levels are exactly where
that matters. With boredom tolerance set to its real value, the same
simulator predicts ⟪rb_days⟫ days, close to the truth. A studio doesn't
get that last column. What it can do is know which predictions rest on a
setting the fit couldn't pin down, and test those changes before shipping
them to everyone.

## Dynamic Difficulty

A fixed limit sets one difficulty for every player. Dynamic difficulty
adjustment changes the game for each player as they play. Robin Hunicke's
Hamlet, built on the Half-Life engine, used methods from inventory theory to track a player's progress and adjusted the supply of items in the game to keep them playing.[^c20-hunicke] EA's system
for a mobile match-3 game changed something players couldn't see at all,
the random seed that deals each round's board, choosing seeds by their win rates to keep players in the game.[^c20-xue]

Gem Garden's rule is simple. After three losses in a row on a level, the
next attempts on it get 3 more moves. The rule touched ⟪dda_attempts⟫ of
attempts in the first 30 days, for ⟪dda_players⟫ of players, and the
players won ⟪dda_win⟫ of those attempts. Compared with the same players and
the same luck without the rule, it changed days played by ⟪dda_days⟫
(±⟪dda_days_se⟫) and week-5 retention by ⟪dda_week5⟫ points. Frustration
quits changed by ⟪dda_frust⟫ points, and boredom quits by ⟪dda_bored⟫,
because the rule helps only players who are losing. Revenue changed by
⟪dda_rev⟫ a player (±⟪dda_rev_se⟫), about ⟪dda_rev_pct⟫ of the game's
revenue, because the stuck players it helps are the ones who would have run out of lives and bought refills.

Those numbers come from a comparison a studio can't make, the same players
with and without the rule. A studio would test the rule like any other
change, with an experiment, and @sec-experiments says how many players that
takes. The rule should also be logged. An attempt with extra moves is a
different level from the designed one, and an analyst who measures level
difficulty from telemetry needs to know which attempts were adjusted.

A hidden rule also raises a question of honesty. Players who learn that a
game eases up after losses may feel the game was rigged, or may lose on
purpose to get the easier board. Magy Seif El-Nasr and Erica Kleinman
argue that data-driven design needs to consider how its models treat
players, including groups that the data describes poorly.[^c20-ethics]
A rule that gives stuck players more moves is a mild case. A rule that
makes the game harder for players who are likely to pay is not, and it's
the kind of personalization that @sec-recommendations-and-personalized-offers treats as
a regulatory and ethical risk.

## Pacing Is Not Difficulty

A game's difficulty is more than its average. Michael Booth's AIIDE 2009
talk on Left 4 Dead described the game's AI Director, which tracked an
estimate of each survivor's emotional intensity. It sent waves of enemies
while intensity built, then pulled them back to give the team time to
recover. Booth's slides say the algorithm "adjusts pacing, not
difficulty."[^c20-booth] The peaks stayed as hard as the designers made
them, and the Director decided when they came.

Level-based games pace with the order of levels. A run of easier levels before a hard one can give players momentum and make the hard one feel like an event. That's why tuning every level to one win rate would be a mistake. A flat curve also removes the hard levels where players spend.
The 80% target here applies to the first ten levels, where the goal is
teaching. Past them, the designer's curve has peaks on purpose. Polymorph,
a platformer from the Expressive Intelligence Studio at UC Santa Cruz,
took this a step further. It learned how hard each short level segment
was from play traces, and it built the level ahead of each player from
segments that matched their performance.[^c20-polymorph] @sec-generating-levels
comes back to generating levels to a target.

## Where Tuning Stops

Data can say how hard a level is, what changing it would do, and who would
pay for the change. It can't say what the level is for. That's the
designer's question, and it's where *Game Balance* starts: a difficulty
curve is something a designer shapes for the experience they want, and
data measures how far the game is from it. No metric chooses the
experience, and no test of retention can improve on a goal nobody has set.
The meaning comes from the design.

Gem Garden's tuning shows the same division of labor. EISBot combined strategies learned
from replays with tactics I wrote by hand. Tuning works the same way, with
a designer's curve and settings learned from players. The designer decides
what the game should feel like, and the data says how far the game is from
that and what moving it costs.

## Frontier Methods

Dynamic difficulty has moved from hand-written rules toward models that
choose difficulty to maximize engagement. EA's match-3 system modeled a
player's path through levels and retries as a graph, estimated churn after
each win and loss, and chose seeds to maximize expected rounds played. In
an A/B test it raised rounds played and play time by up to about 9%, with
no significant change in revenue.[^c20-xue-2] Ascarza, Netzer, and Runge
eased the game only for players a model flagged as likely to quit, in a
field experiment with more than 300,000 players.[^c20-ascarza-2] At Playtika, a deep learning system set difficulty for many players at once, under constraints on completion rates. In a test with 200,000 players, it beat the rules its designers had written.[^c20-playtika] Zook and Riedl's
temporal player model predicts how a player's skill will change, so a game
can set the next challenge before the player struggles.[^c20-zook]

A simple rule, tested in an experiment, is the baseline to beat. The models
above need a progression graph, churn estimates by level and retry, or an
uplift model from a randomized pilot, and earlier chapters in this book
build each of those. They beat a rule when players differ in ways a losing
streak doesn't capture, and only an experiment can show that they do.

::: {.callout-tip title="Try it on Gem Garden"}
Tune the first ten levels to a target of your own and see what it does:

```
docker compose run --rm try 20 --target 0.7
```

It runs the observational curve, the five-group experiment, the tuning, and
the dynamic difficulty rule on 10,000 installs, in about ⟪try_minutes⟫
minutes. It tunes with Chapter 19's calibrated simulator, so if you haven't
run `try 19`, it runs that first. Without `--target` it tunes to 80%. Try a high target such as 0.9
and watch boredom quits, or change `DDA` in `code/ch20/tuning.py` to help
players after two losses instead of three.

:::

## Conclusion

The win rate that keeps players can't be read from telemetry, because a
player's win rate mostly measures their skill. Gem Garden's live game
showed a sweet spot near ⟪obs_peak_bin⟫, and a randomized experiment on
move limits showed a much flatter curve. Fewer moves cost players quickly,
more moves traded frustration for boredom, and revenue fell as the game got
easier.

Tuning the first ten levels to an 80% win rate with the calibrated
simulator got the win rates close. The simulator predicted the effect on
frustration and revenue, and it overestimated the gain in days played
because of the one setting its fit couldn't pin down. A rule that adds
moves after three losses helped stuck players at a cost in revenue. In both cases the data measured the trade-offs, and the designer chose among them. The two kinds of finding here travel differently. That live win rates mislead holds in any game whose players differ in skill. The size of the revenue trade depends on how the simulated players buy, so a studio should take the method and measure the trade itself.

So far, the bot that measures every level is the simple skill bot. Next, we ask what makes a bot a good playtester.

[^c20-balance]: Ian Schreiber and Brenda Romero, *Game Balance*, CRC Press, 2021. <!-- https://www.routledge.com/Game-Balance/Schreiber-Romero/p/book/9781498799577 -->

[^c20-clark]: Oscar Clark, *Playing with Balance: Game Economy Design*, CRC Press, 2026. <!-- https://libcat.library.tamu.edu/Record/in00005779052 -->

[^c20-madden]: Ben G. Weber, Michael John, Michael Mateas, and Arnav Jhala, "Modeling Player Retention in Madden NFL 11," IAAI, 2011. <!-- https://ojs.aaai.org/index.php/AAAI/article/view/18864 -->

[^c20-ascarza]: Eva Ascarza, Oded Netzer, and Julian Runge, "Personalized Game Design for Improved User Retention and Monetization in Freemium Games," *International Journal of Research in Marketing*, 2025. <!-- https://doi.org/10.1016/j.ijresmar.2025.01.006 ; summary: https://business.columbia.edu/research-brief/digital-future/easier-games-more-revenue -->

[^c20-naavik]: Harshal Karvande, "Puzzle Games Go Super," Naavik, March 10, 2024. <!-- https://naavik.co/digest/puzzle-games-go-super/ -->

[^c20-hunicke]: Robin Hunicke, "The Case for Dynamic Difficulty Adjustment in Games," ACE, 2005; and Robin Hunicke and Vernell Chapman (Northwestern University), "AI for Dynamic Difficulty Adjustment in Games," AAAI Workshop on Challenges in Game Artificial Intelligence, 2004. <!-- https://users.cs.northwestern.edu/~hunicke/pubs/Hamlet.pdf -->

[^c20-xue]: Su Xue, Meng Wu, John Kolen, Navid Aghdaie, and Kazi A. Zaman (Electronic Arts), "Dynamic Difficulty Adjustment for Maximized Engagement in Digital Games," WWW Companion, 2017. <!-- https://doi.org/10.1145/3041021.3054170 -->

[^c20-ethics]: Magy Seif El-Nasr and Erica Kleinman (Northeastern University), "Data-Driven Game Development: Ethical Considerations," FDG, 2020. <!-- https://arxiv.org/abs/2006.10808 -->

[^c20-booth]: Michael Booth (Valve), "The AI Systems of Left 4 Dead," invited talk, AIIDE, 2009. <!-- https://cdn.fastly.steamstatic.com/apps/valve/2009/ai_systems_of_l4d_mike_booth.pdf -->

[^c20-polymorph]: Martin Jennings-Teats, Gillian Smith, and Noah Wardrip-Fruin (UC Santa Cruz), "Polymorph: A Model for Dynamic Level Generation," AIIDE, 2010. <!-- https://ojs.aaai.org/index.php/AIIDE/article/view/12417 -->


[^c20-xue-2]: Su Xue, Meng Wu, John Kolen, Navid Aghdaie, and Kazi A. Zaman (Electronic Arts), "Dynamic Difficulty Adjustment for Maximized Engagement in Digital Games," WWW Companion, 2017. <!-- https://doi.org/10.1145/3041021.3054170 -->

[^c20-ascarza-2]: Eva Ascarza, Oded Netzer, and Julian Runge, "Personalized Game Design for Improved User Retention and Monetization in Freemium Games," *International Journal of Research in Marketing*, 2025. <!-- https://doi.org/10.1016/j.ijresmar.2025.01.006 -->

[^c20-playtika]: Dvir Ben Or, Michael Kolomenkin, and Gil Shabat (Playtika), "DL-DDA: Deep Learning Based Dynamic Difficulty Adjustment with UX and Gameplay Constraints," IEEE Conference on Games, 2021. <!-- https://arxiv.org/abs/2106.03075 -->

[^c20-zook]: Alexander Zook and Mark O. Riedl, "A Temporal Data-Driven Player Model for Dynamic Difficulty Adjustment," AIIDE, 2012. <!-- https://ojs.aaai.org/index.php/AIIDE/article/view/12504 -->
