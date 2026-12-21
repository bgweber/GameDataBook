This chapter measures Gem Garden's difficulty three ways, in the order a studio meets them. The first is a level's starting board, before anyone plays. The second is simulated play, and the third is the attempts real players make. Each is graded against the truth the simulator keeps. The chapter ends with the question designers care about most, whether a hard level is a bad one.

I mentioned Crazy Cake Swap in @sec-determinism-headless-play-and-replays,
where I wrote a Java copy of the game so bots could play the levels our
procedural generator made, and in @sec-simulating-players, where those
bots looked two or three moves ahead. Those bots had one job, rating how hard each level was. The generator could
make hundreds of candidate levels, and every one of them needed a
difficulty rating before a designer decided whether to keep it. Our first plan was simple. Let a bot play each level many times in the
simulator and rate it by the average number of moves it needed to win.

Rating by the average missed something about how levels are played. A level ships with a move limit, and Crazy Cake Swap
needed most levels to allow about 20 to 30 moves. Two levels that both take
30 moves on average can have very different win rates once a player gets
only 20 of them, and a level that took 10 moves on average would likely be
thrown out no matter what else it had going for it. The average left out
how widely each level's moves were spread.

We also wanted a way to rate a level without playing it at all. The idea
came from building the bot. Looking two or three moves ahead means judging
how close each future board is to the goal, which takes an evaluation
function, the objective that @sec-simulating-players called one of the
two hard parts of that project. We built one, drawing on research from King and on
what I'd learned writing a Tetris agent as an undergraduate, and it could
score a freshly generated level directly. So we had two ratings for every
level, an evaluation of its starting board and the average moves a bot
needed, and the relationship between them wasn't a straight line.

The ratings were a guideline. Designers used them to sort the candidates,
and then their existing playtesting methods assigned each level's final
difficulty. That turned out to be the right call, because some levels
fooled the evaluation function badly. The worst were islands: a block of
blockers, say two by six, surrounded by holes. No gem can sit next to an
island, so players have to make power-ups and combos to break it, and our
evaluation function wasn't strong enough to rank those levels properly.

The islands make a point that runs through this whole chapter.
Difficulty isn't a property of a level. It's a relationship between a level and the players who attempt it,
and every way of measuring it sees part of that relationship. 

## Moves Needed and the Move Limit

Gem Garden's bot can play any level with the move limit lifted, which
gives the number of moves each play needs. For this chapter, the bot plays
at a typical new player's skill, the median starting skill of 0.208, and
plays each level 100 times. Storm clouds end a level on their own clock, so
this part of the chapter sets them aside.

Fifty levels is a thin sample for studying a rating, so the pool also has
variants of them, the kind of candidates a generator makes. Each variant
changes a few things at random: stronger or weaker blockers, a few more or
fewer of them, one color more or less, and a different move limit. A third
group are islands, a block of blockers walled off by holes, made from
random levels. Holes are part of Gem Garden's layout format, and stones
break only from power-ups, so these are Crazy Cake Swap's problem levels
rebuilt. The bot rarely finished ⟪dropped⟫ of the islands even with no limit, so
they're left out, which leaves ⟪levels⟫ levels: the 50 levels,
⟪variants⟫ variants, and ⟪islands⟫ islands. They need between
⟪moves_lo⟫ and ⟪moves_hi⟫ moves on average.

A level's win rate at its limit is the share of plays that finish within
it. Ranked by average moves needed, levels line up with their win rates
fairly well, with a rank correlation of ⟪moves_win_spearman⟫. But the
average hides what the Crazy Cake Swap team worried about. Two levels in
the pool, ⟪pair_a⟫ and ⟪pair_b⟫, need almost exactly the same number of
moves on average, ⟪pair_a_mean⟫ and ⟪pair_b_mean⟫ (@fig-difficulty-spread).
With a limit of ⟪common⟫ moves, ⟪pair_a_win⟫ of plays win the first and
⟪pair_b_win⟫ win the second. The first level's moves are spread more widely,
with a standard deviation of ⟪pair_a_sd⟫ moves against ⟪pair_b_sd⟫, so more of
its plays happen to finish early. Across the ⟪spread_n⟫ levels that need between 25 and
35 moves on average, the share that finish within ⟪common⟫ ranges from
⟪spread_lo⟫ to ⟪spread_hi⟫.

![The share of plays won within each move limit for two levels in the pool, ⟪pair_a⟫ and ⟪pair_b⟫, played by the bot at a typical new player's skill with no limit, 100 plays each. The dashed line is a limit of ⟪common⟫ moves.](../assets/difficulty-spread.png){#fig-difficulty-spread fig-alt="Two rising curves of the share of plays won by each move limit, from 0 to 80 moves. Both levels average about ⟪pair_a_mean_r⟫ moves, but at a limit of ⟪common⟫ moves one curve is at ⟪pair_hi_win⟫ and the other at ⟪pair_lo_win⟫."}

Each curve is a survival curve turned upside down, the same tool
@sec-retention-and-churn used for players, with a play's moves in place of
a player's days. Tactile Games modeled the moves players use on 4,000
levels of *Lily's Garden* this way, fitting a negative binomial
distribution to each level, and found it described most of them well.[^c18-lilys]
Once the shape is known, a designer can ask what a level's win rate would
be at any limit without another round of playtests.

## Rating a Level Before Anyone Plays It

A rating from simulation still costs 100 plays a level. A generator that
makes thousands of candidates needs something cheaper first, and that's
what an evaluation function is for.

I learned what an evaluation function does by writing a Tetris agent in
the AI course at Cal Poly. Tetris is a good game for it. For each piece, the
agent tries every place the piece could go and keeps the one that leaves
the best board, and the evaluation function decides what best means. Mine
was a weighted sum of a few penalties, for things like holes, height, and
an uneven surface, and the weights were learned by a metaheuristic search
that played many games with each setting. That training took enough games
that I wrote a distributed version and ran it across the 20 machines in
the lab, which took a lot of effort. Years later, I reran the same agent on
Google Cloud Dataflow, which ran a game for each seed and scaled to as many
workers as the work needed.[^c18-dataflow]

The weighted-sum design has a long history. Tsitsiklis and Van Roy used two features
in 1996, the number of holes and the height of the highest column, and
Bertsekas and Tsitsiklis added each column's height and the differences
between neighbors. Pierre Dellacherie, a self-described average player,
tuned six features by hand, and his agent was the strongest for years.
Böhm, Kókai, and Mandl evolved their weights with a genetic algorithm, the
paper I pointed readers to when I wrote about my agent.[^c18-tetris]

Tetris also shows that the best evaluation depends on the goal. My agent
was built to clear as many lines as possible before it lost. People playing
the original NES Tetris, especially in competition, play for points, and the
game pays far more for clearing four rows at once, a Tetris, than for four
single lines. At high speeds, pieces fall too fast to place carefully, so
the best players build their boards around Tetrises. Summoning Salt's
history of Tetris world records follows how that strategy took over.[^c18-salt]
An agent that clears the most lines and a player chasing the highest score
want different boards. A bot's goal isn't a player's goal, which matters
again in @sec-playtesting-bots-i.

For rating difficulty, the goal is to predict how many moves typical
players need. Gem Garden's evaluation function is a weighted sum of
features read from a level's layout and its starting board, and we add the
features one step at a time:

1. **Goal work**, the hits the goals ask for: every hit a blocker takes,
   every layer of jelly, and so on.
2. **Colors and playable cells.** More colors mean fewer matches, and a
   smaller board means fewer chances to make them.
3. **Valid swaps** on the starting board, averaged over five boards.
4. **Power-up-only work**, the hits that ordinary matches can't deliver:
   stones, and any blocker with no gem cell beside it, which is what makes
   an island.
5. **The bot's best one-move score** on the starting board, a one-move look
   ahead.

The first version is the kind a designer writes by hand, the way
Dellacherie tuned his Tetris features: fixed penalties, set before looking
at any play. Each hit the goals need counts 1, a hit only a power-up can
deliver counts 2 more, each color beyond four counts ⟪h_color⟫, and each valid
swap on the starting board counts -1. Nothing in it was fit to moves, so the
shape of @fig-difficulty-eval-hand comes from the game.

![A hand-weighted evaluation of each level's starting board, with nothing fit to moves, against the average moves the level needs. Orange points are islands. The black line is the average for the other levels in bands of the score. Simulated data, ⟪levels⟫ levels, 100 bot plays each.](../assets/difficulty-eval-hand.png){#fig-difficulty-eval-hand fig-alt="A scatter plot of moves needed against a hand-weighted score. Moves climb slowly with the score, then jump to about ⟪h_b80⟫ moves at the higher scores, where the points spread widely. Orange island points sit above the other levels at the same score."}

The relationship between the score and the moves needed isn't a straight line. For ordinary levels, the average moves needed
climb slowly, from ⟪h_b0⟫ for the lowest scores to ⟪h_b60⟫ for scores of 60
to 80, then jump to about ⟪h_b80⟫, and the higher the score, the wider the
spread. The islands sit above the rest. At the same score, they need
⟪h_island⟫ times the moves of ordinary levels. Ranked against moves needed,
the hand-weighted score gets a correlation of ⟪h_spearman⟫. That's the
picture we had on Crazy Cake Swap, two ratings of every level that are
clearly related, just not by a straight line.

As with my Tetris agent, the next step is to learn the weights. At each
step, a ridge regression fits the features to the log of the average moves needed, and
every level is scored by weights fit without it or any variant of the same
level. @tbl-eval-steps shows how each step ranks the levels.

| Features | Rank correlation with moves needed | Islands need this many times the predicted moves |
|:--|--:|--:|
⟪table⟫

: How the evaluation function ranks ⟪levels⟫ Gem Garden levels and variants by the average moves they need, as features are added. Each level is scored by weights fit without it or its variants. Simulated data, 100 bot plays a level at a typical new player's skill. {#tbl-eval-steps}

The first step is the surprise. The obvious feature, how much there is to do,
ranks the levels almost at random, with a correlation of ⟪s1⟫. Within one
color count it does matter, with correlations near ⟪within_colors⟫, but the
levels with five colors ask for fewer hits, ⟪hits5⟫ on average against
⟪hits4⟫ for four colors, and still take more moves. The number of colors
swamps the goal. Adding colors and playable cells lifts the correlation to
⟪s2⟫.

Valid swaps add nothing on top of that. On their own they rank the levels
well, with a correlation of ⟪swaps_alone⟫ in the direction you'd expect,
fewer swaps and more moves needed, but the number of swaps mostly follows
from the number of colors, which the function already knows. The bot's
best one-move score doesn't help either, which fits how match-3 games
play. The first move of a level matters little next to the 20 or 30 that
follow it.

Power-up-only work is the step that counts, and it's the one aimed at the
islands. It lifts the correlation to ⟪s4⟫, and it moves the islands toward the line, though not onto it (@fig-difficulty-eval). After every
step, the islands still need ⟪island_ratio⟫ times the moves the function
predicts, against an error of about ⟪other_error⟫ for the other levels, in
either direction. That's the same failure we saw on Crazy Cake Swap. A
feature can count the hits only power-ups deliver, but how fast a player
gets those power-ups depends on cascades and on how the board refills,
and a reading of the starting board can't see either.

![The evaluation function's predicted moves against the average moves each level needs, before and after the power-up-only feature. Orange points are islands. The dashed line is a perfect prediction. Simulated data, ⟪levels⟫ levels, 100 bot plays each.](../assets/difficulty-eval.png){#fig-difficulty-eval fig-alt="Two log-scale scatter plots of predicted moves against moves needed. Most levels sit along the dashed diagonal. The orange island points sit above it in both panels, needing more moves than predicted, a little closer to the line in the second panel."}

The evaluation function has a second limit. Across the whole pool, the function ranks levels
well, because the pool is varied on purpose. On the 50 levels Gem Garden
ships, which a designer already made similar to each other, it ranks their
win rates with a correlation of only ⟪base_spearman⟫. An evaluation function
is good at throwing out the candidates that are clearly too easy or too
hard. It's poor at ordering the ones that survive. That's why the Crazy
Cake Swap team treated its ratings as a guideline and left the final call
to playtesting, and it's why the rest of this chapter measures difficulty
from play.

## What Raw Win Rates Hide

The simplest measure of a level's difficulty from player data is its win
rate, the share of attempts that win. Gem Garden's telemetry has every
attempt from @sec-simulating-players's 100,000 reference installs, with
⟪d_attempts⟫ attempts on levels 1 to 50.

The simulator also knows each level's true difficulty. We define it as
the chance that a typical new player, at the median starting skill of
0.208, wins the level on an attempt. That's the number a designer means by
"how hard is this level," and the bot's win rate at that skill gives it
exactly.

Raw win rates tell a different story (@fig-difficulty-gap). They overstate
a new player's chance by ⟪gap_early⟫ points on levels 1 to 10 and by
⟪gap_late⟫ points on levels 31 to 50, and the gap grows as players go
further.

![Each level's win rate over the attempts players made, against a typical new player's true chance of winning it. Simulated data, 100,000 installs.](../assets/difficulty-gap.png){#fig-difficulty-gap fig-alt="A line chart over levels 1 to 50. The orange line, the win rate over the attempts players made, sits above the blue line, a typical new player's true chance, on almost every level, and the gap widens on later levels."}

There are two usual suspects. The first is selection. Only the players who
got through level 30 attempt level 31, and they might be better than
average. In Gem Garden, that effect is small. ⟪reach50⟫ of installs reach
level 50, and the players who attempt it have a starting skill of ⟪skill50⟫
against ⟪skill_all⟫ for all installs. Players in this simulator don't quit
because they're bad at the game. They quit because they're frustrated or
bored, and both happen at every skill.

The second is practice, and it's the big one here. Players get better as
they play. By level 10, the average player attempting it has made
⟪practice10⟫ attempts, and by level 50, ⟪practice50⟫. Raw win rates measure
how hard a level was for the players who reached it, with all that
practice behind them. When we compute each attempt's true chance at the
player's skill at the time, the raw win rate matches it within
⟪exp_gap⟫ points on every level. Raw win rates aren't wrong, then, but they answer a different question from the one the designer asked.

## Levels and Players on One Scale

To ask how hard a level is for a new player, we need to separate the level
from the players who attempted it. Item response theory does this. It
comes from educational testing, where the same problem shows up with
questions and students, and its simplest form is the Rasch model. Each
player has a skill and each level a difficulty, on one scale, and the
chance of a win depends only on the gap between them:

$$P(\text{win}) = \frac{1}{1 + e^{-(\theta_{\text{player}} - b_{\text{level}})}}$$

A level attempted mostly by strong players then gets credit for that,
because their skills are in the model too. Practice fits in the same way,
as one more term, a weight on the log of each player's attempts so far.
Fitting all of it takes alternating Newton steps over the
⟪d_attempts⟫ attempts, one for the players, one for the levels, and one for
practice.

| Measure | Rank correlation with the truth | Mean error (logits) |
|:--|--:|--:|
| Raw win rate | ⟪g_raw_s⟫ | ⟪g_raw_e⟫ |
| Rasch model | ⟪g_irt_s⟫ | ⟪g_irt_e⟫ |
| Rasch model with practice | ⟪g_irtl_s⟫ | ⟪g_irtl_e⟫ |

: How three measures of each level's difficulty compare with a typical new player's true chance, on levels 1 to 50. Simulated data, 100,000 installs. {#tbl-difficulty-grades}

Each step helps (@tbl-difficulty-grades). The Rasch model with practice
ranks the levels best, with a correlation of ⟪g_irtl_s⟫, and it learns
that practice matters, with a weight of ⟪learn_coef⟫ on the log of attempts
so far. The gains look small because the 50 levels differ a lot, so even
raw win rates put them in roughly the right order. They matter on the
levels that are close, which are the ones designers argue about.

King does something similar at a much larger scale. It profiles players by
their wins, losses, and attempts, and its data scientists have said a
player's skill can be captured within weeks or months, in the same GDC talk
the next section draws on. Skill
estimates like these are also how @sec-calibrating-the-simulator will fit
the simulator's players to real ones.

The same model checks the labels in the level files. Gem Garden's level 12,
the level @sec-data-science-for-games used to introduce the analytics loop
and @sec-experiments tested with three more moves, is tagged "hard." For a
new player, it's the ⟪l12_rank⟫th easiest of 50, with a true chance of
⟪l12_true⟫ a try. The levels tagged hard have an average true chance of
⟪tier_hard⟫, and those tagged super hard ⟪tier_super⟫. A tier is a
designer's intent. Only measurement says whether the level delivers it.

## Is Hard Bad?

Hard levels cost players, and the obvious reading of a difficulty chart is
that the hardest levels should be fixed first. Candy Crush Saga's level 65
is the famous case. It was meant to be the game's final level and was made
especially hard, and at King's 2024 GDC talk, Xavier Guardiola said it
became the level that made the most revenue ever, and also the one that
caused the most churn.[^c18-king65] It was one of the first levels King A/B
tested after launch. Making it harder raised conversions in the short term,
and making it easier kept players longer. King's level designers later
tuned it with data until players enjoyed it.[^c18-kang]

Gem Garden shows the same tradeoff (@fig-difficulty-hard-bad). The
hardest quarter of its levels loses ⟪quit_hard⟫ of the players who reach
them, against ⟪quit_easy⟫ for the easiest quarter, and brings in
⟪rev_share⟫ of the revenue from ⟪level_share⟫ of the levels. Some of that
revenue comes from an assumption, since the simulator's players buy mostly
when they run out of lives, but the shape matches what King found.

![By quarter of true difficulty, the share of players who reach a level and quit there, and the revenue spent there for each player who reaches it. Simulated data, 100,000 installs.](../assets/difficulty-hard-bad.png){#fig-difficulty-hard-bad fig-alt="Two bar charts by quarter of level difficulty. On the left, the share of players who quit there is a little higher for the hardest quarter than the easiest. On the right, revenue per player is far higher for the hardest quarter than for the rest."}

Hard isn't the same as bad, and easy isn't the same as good. Of the
players who quit on the hardest levels, ⟪frust⟫ left out of frustration.
On the easiest levels, ⟪bored⟫ of quits came from boredom, which a
difficulty chart doesn't show at all. Jan Wedekind, who leads central
insights at King, has said difficulty and fun are entangled, which is why
King measures fun separately, combining how long players take to pass a
level with how long they take to give up on it. King uses those measures
to find its 100 least fun levels and fix them, a process it repeats across
its games. Wedekind's summary was blunt: "retention always wins."

That's a question for an experiment, not a chart. @sec-experiments showed
how to test a change like level 12's, and @sec-tuning-difficulty uses
these measures to look for the difficulty that keeps players playing.

## Frontier Methods

The evaluation function in this chapter reads a level once. The frontier
is bots that play like people and predict human pass rates directly.
Pointers to the state of the art:

- **Search-based bots for pass rates.** Erik Poromaa's thesis with King
  used Monte Carlo tree search to play Candy Crush levels and predict their
  average human success rate.[^c18-poromaa]
- **Personas as evolved evaluations.** Mugrai, Silva, Holmgård, and
  Togelius evolved the evaluation function of a tree search agent to
  imitate different playstyles in a match-3 game.[^c18-mugrai]
- **Learning curves in the measure.** Isaksen and Nealen showed with survival
  analysis on millions of plays that players learn, so a measure of
  difficulty that ignores practice misreads it, the same lesson as the
  Rasch model with practice here.[^c18-isaksen]

@sec-playtesting-bots-i and @sec-playtesting-bots-ii build bots like these
for Gem Garden.

## First-Time Pitfalls

**Raw win rates as difficulty.** They measure how hard a level was for the
players who reached it, with their practice behind them. Use a model that
puts levels and players on one scale.

**Averages without the spread.** Two levels with the same average moves
needed can have very different win rates at the same limit. Look at the
whole distribution.

**A static rating as the final word.** An evaluation function is a cheap
screen for generated levels. It misses what depends on play, like islands
that only power-ups can break, so playtest the levels that pass it.

**Tiers nobody checks.** A label in a level file is a designer's intent.
Gem Garden's level 12 is tagged hard and plays easy.

**Reading every hard level as a problem.** Hard levels can bring in most of
the revenue and lose few players. Measure quits, their reasons, and fun
before fixing them, and test the fix.

::: {.callout-tip title="Try it on Gem Garden"}
Measure every level's difficulty three ways and grade each against the
truth:

```
docker compose run --rm try 18
```

It simulates 20,000 installs and fits the Rasch models (under a minute),
then plays about 175 levels and variants 40 times each with no move limit and
grades the evaluation function step by step (about two minutes). Try
adding a feature of your own to `features()` in `code/ch18/evaluation.py`.
Can you find one that brings the islands to the line?

*Status: runs today with Docker, in about ⟪try_minutes⟫ minutes in the
cloud. Tested with numpy 2.4.6, pandas 3.1.2, and scipy 1.17.0.*
:::

## Conclusion

Difficulty is a relationship between a level and its players, and every
way of measuring it sees part of that relationship. A rating from the
starting board is nearly free. Gem Garden's evaluation function ranked
⟪levels⟫ levels and variants by the moves they need with a correlation of
⟪s4⟫, but islands needed ⟪island_ratio⟫ times the moves it predicted, and it
ordered the shipped levels poorly. It's a screen for a generator's candidates, the way
Crazy Cake Swap used its ratings.

Simulated play gives the full spread of moves, and the move limit turns
that spread into a win rate. Player data gives the truth about players,
once levels and players are measured together. Raw win rates overstated a
new player's chance by up to ⟪gap_late⟫ points, and a Rasch model with
practice ranked the levels best.

Hard levels weren't the problem they look like. Gem Garden's hardest
quarter cost a few more players and brought in about half the revenue,
and King's level 65 tells the same story at scale.

Next, we use these measurements to make the simulator's players behave
more like real ones.

[^c18-lilys]: Jeppe Theiss Kristensen, Arturo Valdivia, and Paolo Burelli (Tactile Games), "Statistical Modelling of Level Difficulty in Puzzle Games," 2021. <!-- https://arxiv.org/abs/2107.03305 -->

[^c18-dataflow]: Ben Weber, "Scaling Game Simulations with DataFlow," Towards Data Science, August 4, 2018. <!-- https://medium.com/data-science/scaling-game-simulations-with-dataflow-172926612d50 -->

[^c18-tetris]: Niko Böhm, Gabriella Kókai, and Stefan Mandl, "An Evolutionary Approach to Tetris," MIC 2005. For the whole history, see Simón Algorta and Özgür Şimşek, "The Game of Tetris in Machine Learning," 2019. <!-- https://arxiv.org/abs/1905.01652 -->

[^c18-salt]: Summoning Salt, "The History of Tetris World Records," YouTube, May 14, 2024. <!-- https://www.youtube.com/watch?v=iYJC4QYmdog -->

[^c18-king65]: "How King defines a 'good' Candy Crush Saga level, and constantly prunes the bad ones," Mobilegamer.biz, on Jan Wedekind and Xavier Guardiola's GDC 2024 talk "Sugary Statistics." <!-- https://mobilegamer.biz/how-king-defines-a-good-candy-crush-saga-level-and-why-it-constantly-prunes-the-bad-ones/ -->

[^c18-kang]: "How King uses magic and data to find the fun in Candy Crush," PocketGamer.biz, on Jeremy Kang's GDC Europe 2016 talk. <!-- https://www.pocketgamer.biz/king-on-finding-the-fun-in-candy-crush -->

[^c18-poromaa]: Erik Ragnar Poromaa, "Crushing Candy Crush: Predicting Human Success Rate in a Mobile Game using Monte-Carlo Tree Search," master's thesis, KTH, 2017. <!-- http://urn.kb.se/resolve?urn=urn:nbn:se:kth:diva-206595 -->

[^c18-mugrai]: Luvneesh Mugrai, Fernando de Mesentier Silva, Christoffer Holmgård, and Julian Togelius, "Automated Playtesting of Matching Tile Games," IEEE Conference on Games, 2019. <!-- https://arxiv.org/abs/1907.06570 -->

[^c18-isaksen]: Aaron Isaksen and Andy Nealen, "Comparing Player Skill, Game Variants, and Learning Rates Using Survival Analysis," AIIDE 2015. <!-- https://ojs.aaai.org/index.php/AIIDE/article/view/12846 -->
