Part IV covers the refine step of the analytics loop, and we'll start with the difficulty of a level, since this is what most refinements change. In this chapter, we'll measure Gem Garden's difficulty in three ways, in the order that a studio would run into them. The first uses a level's starting board, before anyone plays. The second uses simulated play, and the third uses the attempts that real players make. We'll compare each one with the simulator's truth, and end with whether a hard level is necessarily a bad one.

In @sec-determinism-headless-play-and-replays, I described the simulator that I wrote for Crazy Cake Swap, where bots played the levels that our procedural generator made. We used these bots, which looked two or three moves ahead, to rate how hard each level was. The generator could make hundreds of candidate levels, and every one of them needed a difficulty rating before a designer decided whether to keep it. Our first plan was to let a bot play each level many times in the simulator, and rate it by the average number of moves that it needed to win.

We found that the average wasn't enough. A level ships with a move limit, and Crazy Cake Swap needed most levels to allow about 20 to 30 moves. Two levels that both take 30 moves on average can have very different win rates once a player gets only 20 of them, because the average doesn't show how widely each level's moves are spread. A level that took 10 moves on average would likely be thrown out, no matter what else it had going for it.

We also wanted a way to rate a level without playing it at all. This idea came from building the bot. To look two or three moves ahead, the bot needs to judge how close each future board is to the goal, which takes an evaluation function, and this was one of the two hard parts of the project. We built one, using research from King and what I had learned writing a Tetris agent as an undergraduate, and it could score a freshly generated level directly. This gave us two ratings for every level, an evaluation of its starting board and the average moves that a bot needed, and the relationship between them wasn't a straight line.

We used the ratings as a guideline. Designers used them to sort the candidates, and then used their existing playtesting methods to assign each level's final difficulty. This turned out to be the right call, because the evaluation function did poorly on some types of levels. The worst were islands, where a block of blockers, say two by six, is surrounded by holes. No gem can sit next to an island, so players have to make power-ups and combos to break it, and our evaluation function wasn't strong enough to rank these levels properly.

What I learned from this project is that difficulty depends on both the level and the players who attempt it. Each of the three methods in this chapter measures part of this, and it's useful to know which part.

## Moves Needed and the Move Limit

Gem Garden's bot can play any level with the move limit lifted, which tells us how many moves each play needs. For this chapter, the bot plays at a typical new player's skill, the median starting skill of 0.208, and plays each level 100 times. Storm clouds end a level on their own clock, so we'll leave them out for this part of the chapter.

Fifty levels is a small sample for studying a rating, so we also made variants of them, similar to the candidates that a generator makes. Each variant changes a few things at random: stronger or weaker blockers, a few more or fewer of them, one color more or less, and a different move limit. We also made a third group of islands, a block of blockers walled off by holes, from random levels. Holes are part of Gem Garden's layout format, and stones break only from power-ups, so we were able to recreate the levels that caused problems on Crazy Cake Swap. The bot rarely finished ⟪dropped⟫ of the islands even with no limit, so we left them out. The final pool has ⟪levels⟫ levels: the 50 levels, ⟪variants⟫ variants, and ⟪islands⟫ islands. They need between ⟪moves_lo⟫ and ⟪moves_hi⟫ moves on average.

A level's win rate at its limit is the share of plays that finish within it. When we rank levels by average moves needed, the order matches their win rates fairly well, with a rank correlation of ⟪moves_win_spearman⟫. However, we also see the problem that we ran into on Crazy Cake Swap. Two levels in the pool, ⟪pair_a⟫ and ⟪pair_b⟫, need almost exactly the same number of moves on average, ⟪pair_a_mean⟫ and ⟪pair_b_mean⟫ (@fig-difficulty-spread). With a limit of ⟪common⟫ moves, ⟪pair_a_win⟫ of plays win the first and ⟪pair_b_win⟫ win the second. The first level's moves are spread more widely, with a standard deviation of ⟪pair_a_sd⟫ moves against ⟪pair_b_sd⟫, so more of its plays happen to finish early. Across the ⟪spread_n⟫ levels that need between 25 and 35 moves on average, the share that finish within ⟪common⟫ ranges from ⟪spread_lo⟫ to ⟪spread_hi⟫.

![The share of plays won within each move limit for two levels in the pool, ⟪pair_a⟫ and ⟪pair_b⟫, played by the bot at a typical new player's skill with no limit, 100 plays each. The dashed line is a limit of ⟪common⟫ moves.](../assets/difficulty-spread.png){#fig-difficulty-spread fig-alt="Two rising curves of the share of plays won by each move limit, from 0 to 80 moves. Both levels average about ⟪pair_a_mean_r⟫ moves, but at a limit of ⟪common⟫ moves one curve is at ⟪pair_hi_win⟫ and the other at ⟪pair_lo_win⟫."}

Each curve is a survival curve turned upside down, similar to the ones that we used for retention in @sec-retention-and-churn, but with a play's moves in place of a player's days. Tactile Games modeled the moves that players use on 4,000 levels of *Lily's Garden* this way, fitting a negative binomial distribution to each level, and found that it described most of them well.[^c18-lilys] Once you have this curve, you can estimate a level's win rate at any limit without another round of playtests.

## Rating a Level Before Anyone Plays It

Rating a level with simulation still takes 100 plays. If a generator makes thousands of candidates, then you need something faster for the first pass, and this is where an evaluation function is useful.

I learned about evaluation functions by writing a Tetris agent in the AI course at Cal Poly. For each piece, the agent tries every place that the piece could go and keeps the one that leaves the best board, and the evaluation function decides what best means. Mine was a weighted sum of a few penalties, for things like holes, height, and an uneven surface, and I used a metaheuristic search to learn the weights, which played many games with each setting. The training took enough games that I wrote a distributed version and ran it across the 20 machines in the lab, which took a lot of effort. Years later, I reran the same agent on Google Cloud Dataflow, which ran a game for each seed and scaled to as many workers as it needed.[^c18-dataflow]

There's a long history of using weighted sums for Tetris. Tsitsiklis and Van Roy used two features in 1996, the number of holes and the height of the highest column, and Bertsekas and Tsitsiklis added each column's height and the differences between neighbors. Pierre Dellacherie, a self-described average player, tuned six features by hand, and his agent was the strongest for years. Böhm, Kókai, and Mandl evolved their weights with a genetic algorithm, which is the paper that I pointed readers to when I wrote about my agent.[^c18-tetris]

The best evaluation function also depends on the goal. My agent was built to clear as many lines as possible before it lost. People playing the original NES Tetris, especially in competition, play for points, and the game pays far more for clearing four rows at once, a Tetris, than for four single lines. At high speeds, pieces fall too fast to place carefully, so the best players build their boards around Tetrises. Summoning Salt's history of Tetris world records follows how this strategy took over.[^c18-salt] An agent that's trying to clear the most lines wants a different board than a player who's trying to get the highest score. We'll run into this difference between a bot's goal and a player's goal again in @sec-playtesting-with-bots.

For rating difficulty, the goal is to predict how many moves a typical player needs. Gem Garden's evaluation function is a weighted sum of features from a level's layout and its starting board, and we'll add the features one step at a time:

1. **Goal work**, the hits the goals ask for: every hit a blocker takes,
   every layer of moss, and so on.
2. **Colors and playable cells.** More colors mean fewer matches, and a
   smaller board means fewer chances to make them.
3. **Valid swaps** on the starting board, averaged over five boards.
4. **Power-up-only work**, the hits that ordinary matches can't deliver:
   stones, and any blocker with no gem cell beside it, which is what makes
   an island.
5. **The bot's best one-move score** on the starting board, a one-move look
   ahead.

The first version is one that a designer could write by hand, similar to how Dellacherie tuned his Tetris features, with fixed penalties that we set before looking at any play. Each hit that the goals need counts 1, a hit that only a power-up can deliver counts 2 more, each color beyond four counts ⟪h_color⟫, and each valid swap on the starting board counts -1. We didn't fit any of these to the moves data, so the shape in @fig-difficulty-eval-hand comes from the game.

![A hand-weighted evaluation of each level's starting board, with nothing fit to moves, against the average moves the level needs. Orange points are islands. The black line is the average for the other levels in bands of the score. Simulated data, ⟪levels⟫ levels, 100 bot plays each.](../assets/difficulty-eval-hand.png){#fig-difficulty-eval-hand fig-alt="A scatter plot of moves needed against a hand-weighted score. Moves climb slowly with the score, then jump to about ⟪h_b80⟫ moves at the higher scores, where the points spread widely. Orange island points sit above the other levels at the same score."}

The relationship between the score and the moves needed isn't a straight line. For ordinary levels, the average moves needed climb slowly, from ⟪h_b0⟫ for the lowest scores to ⟪h_b60⟫ for scores of 60 to 80, then jump to about ⟪h_b80⟫, and the spread gets wider as the score increases. The islands are above the rest, and need ⟪h_island⟫ times the moves of ordinary levels at the same score. Ranked against moves needed, the hand-weighted score gets a correlation of ⟪h_spearman⟫. This is very similar to what we saw on Crazy Cake Swap, where the two ratings were clearly related, but not by a straight line.

The next step is to learn the weights, as I did for my Tetris agent. At each step, we use a ridge regression to fit the features to the log of the average moves needed, and score every level with weights that were fit without it or any variant of the same level. @tbl-eval-steps shows how well each step ranks the levels.

| Features | Rank correlation with moves needed | Islands need this many times the predicted moves |
|:--|--:|--:|
⟪table⟫

: How the evaluation function ranks ⟪levels⟫ Gem Garden levels and variants by the average moves they need, as features are added. Each level is scored by weights fit without it or its variants. Simulated data, 100 bot plays a level at a typical new player's skill. {#tbl-eval-steps}

I was surprised by the first step. The most obvious feature, how much there is to do, ranks the levels almost at random, with a correlation of ⟪s1⟫. It does matter within one color count, with correlations near ⟪within_colors⟫, but the levels with five colors ask for fewer hits, ⟪hits5⟫ on average against ⟪hits4⟫ for four colors, and still take more moves. The number of colors has a much bigger effect than the goals. Adding colors and playable cells lifts the correlation to ⟪s2⟫.

Valid swaps don't add anything after this. On their own they rank the levels well, with a correlation of ⟪swaps_alone⟫ in the direction that you'd expect, fewer swaps and more moves needed. However, the number of swaps mostly depends on the number of colors, which the function already knows. The bot's best one-move score doesn't help either, because the first move of a level matters little next to the 20 or 30 that follow it.

Power-up-only work, which we added for the islands, makes the biggest difference. It lifts the correlation to ⟪s4⟫, and it moves the islands closer to the line, but they don't reach it (@fig-difficulty-eval). After every step, the islands still need ⟪island_ratio⟫ times the moves that the function predicts, against an error of about ⟪other_error⟫ for the other levels, in either direction. We ran into the same problem on Crazy Cake Swap. A feature can count the hits that only power-ups deliver, but how fast a player gets those power-ups depends on cascades and on how the board refills, and we can't see either of these from the starting board.

![The evaluation function's predicted moves against the average moves each level needs, before and after the power-up-only feature. Orange points are islands. The dashed line is a perfect prediction. Simulated data, ⟪levels⟫ levels, 100 bot plays each.](../assets/difficulty-eval.png){#fig-difficulty-eval fig-alt="Two log-scale scatter plots of predicted moves against moves needed. Most levels sit along the dashed diagonal. The orange island points sit above it in both panels, needing more moves than predicted, a little closer to the line in the second panel."}

There's another limit to the evaluation function. It ranks levels well across the whole pool, but this is because the pool is varied on purpose. On the 50 levels that Gem Garden ships, which a designer already made similar to each other, it ranks their win rates with a correlation of only ⟪base_spearman⟫. This means that an evaluation function is useful for throwing out the candidates that are clearly too easy or too hard, but it can't put the remaining ones in order. This is why we treated the ratings as a guideline on Crazy Cake Swap and left the final decision to playtesting. For the rest of this chapter, we'll measure difficulty from play.

## What Raw Win Rates Hide

The simplest measure of a level's difficulty from player data is its win rate, which is the share of attempts that win. Gem Garden's telemetry has every attempt from the simulator's 100,000 reference installs, with ⟪d_attempts⟫ attempts on levels 1 to 50.

The simulator also knows each level's true difficulty. We'll define this as the chance that a typical new player, at the median starting skill of 0.208, wins the level on an attempt. This is usually what a designer means when they ask how hard a level is, and the bot's win rate at that skill gives us the exact number.

The raw win rates don't match this (@fig-difficulty-gap). They overstate a new player's chance by ⟪gap_early⟫ points on levels 1 to 10 and by ⟪gap_late⟫ points on levels 31 to 50, and the gap grows as players go further.

![Each level's win rate over the attempts players made, against a typical new player's true chance of winning it. Simulated data, 100,000 installs.](../assets/difficulty-gap.png){#fig-difficulty-gap fig-alt="A line chart over levels 1 to 50. The orange line, the win rate over the attempts players made, sits above the blue line, a typical new player's true chance, on almost every level, and the gap widens on later levels."}

There are two possible explanations for this gap. The first is selection. Only the players who got through level 30 attempt level 31, and they might be better than average. In Gem Garden, this effect is small. ⟪reach50⟫ of installs reach level 50, and the players who attempt it have a starting skill of ⟪skill50⟫ against ⟪skill_all⟫ for all installs. The reason is that players in this simulator quit because they're frustrated or bored, and both of these happen at every skill.

The second is practice, which has a much larger effect here. Players get better as they play. By level 10, the average player attempting it has made ⟪practice10⟫ attempts, and by level 50, ⟪practice50⟫. Raw win rates measure how hard a level was for the players who reached it, after all of this practice. When we compute each attempt's true chance using the player's skill at the time, the raw win rate matches it within ⟪exp_gap⟫ points on every level. The raw win rates are accurate, but they don't answer the designer's question about a new player.

## Levels and Players on One Scale

To find out how hard a level is for a new player, we need to separate the level from the players who attempted it. We can do this with item response theory. It comes from educational testing, which has the same problem with questions and students, and its simplest form is the Rasch model. Each player has a skill and each level a difficulty, on one scale, and the chance of a win depends only on the gap between them:

$$P(\text{win}) = \frac{1}{1 + e^{-(\theta_{\text{player}} - b_{\text{level}})}}$$

If a level is mostly attempted by strong players, the model can account for this, because their skills are in the model too. We can add practice as one more term, which is a weight on the log of each player's attempts so far. To fit all of this, we alternate Newton steps over the ⟪d_attempts⟫ attempts, one for the players, one for the levels, and one for practice.

Each Newton step is two `np.bincount` calls. One sums each player's (or level's) surprises, `won - p`, and the other sums how informative their attempts were, `p * (1 - p)`. The listing below is from `rasch()` in `code/ch18/difficulty.py`:

```python
for _ in range(ITERS):
    eta = theta[k] - b[lvl] + (g * x if x is not None else 0.0)
    p = 1 / (1 + np.exp(-eta))
    w = p * (1 - p)
    r = won - p
    theta += ((np.bincount(k, r, nk) - RIDGE * theta)
              / (np.bincount(k, w, nk) + RIDGE))
    ...
    b -= ((np.bincount(lvl, r, nl) - RIDGE * b)
          / (np.bincount(lvl, w, nl) + RIDGE))
    b -= b.mean()
```

`RIDGE` adds a small amount of shrinkage toward 0. Without it, a player who won their only attempt would have a skill of infinity, and a level that every player beat would have a difficulty of minus infinity. We also center the difficulties to fix the scale, since adding the same amount to every skill and every difficulty would leave every prediction the same.

| Measure | Rank correlation with the truth | Mean error (logits) |
|:--|--:|--:|
| Raw win rate | ⟪g_raw_s⟫ | ⟪g_raw_e⟫ |
| Rasch model | ⟪g_irt_s⟫ | ⟪g_irt_e⟫ |
| Rasch model with practice | ⟪g_irtl_s⟫ | ⟪g_irtl_e⟫ |

: How three measures of each level's difficulty compare with a typical new player's true chance, on levels 1 to 50. Simulated data, 100,000 installs. {#tbl-difficulty-grades}

Each step improves the results (@tbl-difficulty-grades). The Rasch model with practice ranks the levels best, with a correlation of ⟪g_irtl_s⟫, and it learns that practice matters, with a weight of ⟪learn_coef⟫ on the log of attempts so far. The gains look small because the 50 levels are very different from each other, so even raw win rates put them in roughly the right order. The model is most useful for levels that are close in difficulty, and these are usually the ones that designers disagree about.

King does something similar at a much larger scale. It profiles players by their wins, losses, and attempts, and its data scientists have said that a player's skill can be captured within weeks or months, in the same GDC talk that we'll look at in the next section. We'll also use skill estimates in @sec-calibrating-the-simulator, to fit the simulator's players to real ones.

We can also use this model to check the labels in the level files. For example, Gem Garden's level 12, which we tested with three more moves in @sec-experiments, is tagged "hard." For a new player, it's the ⟪l12_rank⟫th easiest of 50, with a true chance of ⟪l12_true⟫ a try. The levels tagged hard have an average true chance of ⟪tier_hard⟫, and those tagged super hard ⟪tier_super⟫. These tags record what the designer intended, and we need to measure the level to find out whether it plays that way.

## Is Hard Bad?

Hard levels cost players, so the obvious response to a difficulty chart is to fix the hardest levels first. Candy Crush Saga's level 65 is a well-known example. It was meant to be the game's final level and was made especially hard. At King's 2024 GDC talk, Xavier Guardiola said that it became the level that made the most revenue ever, and also the one that caused the most churn.[^c18-king65] It was one of the first levels that King A/B tested after launch. Making it harder raised conversions in the short term, and making it easier kept players longer. King's level designers later tuned it with data until players enjoyed it.[^c18-kang]

We see the same tradeoff in Gem Garden (@fig-difficulty-hard-bad). The hardest quarter of its levels loses ⟪quit_hard⟫ of the players who reach them, against ⟪quit_easy⟫ for the easiest quarter, and brings in ⟪rev_share⟫ of the revenue from ⟪level_share⟫ of the levels. Some of this revenue comes from an assumption, since the simulator's players buy mostly when they run out of lives, but it's consistent with what King found.

![By quarter of true difficulty, the share of players who reach a level and quit there, and the revenue spent there for each player who reaches it. Simulated data, 100,000 installs.](../assets/difficulty-hard-bad.png){#fig-difficulty-hard-bad fig-alt="Two bar charts by quarter of level difficulty. On the left, the share of players who quit there is a little higher for the hardest quarter than the easiest. On the right, revenue per player is far higher for the hardest quarter than for the rest."}

There are also problems with easy levels. Of the players who quit on the hardest levels, ⟪frust⟫ left out of frustration. On the easiest levels, ⟪bored⟫ of quits came from boredom, which doesn't show up on a difficulty chart at all. Jan Wedekind, who leads central insights at King, has said that difficulty and fun are entangled. Because of this, King measures fun separately, by combining how long players take to pass a level with how long they take to give up on it. King uses these measures to find its 100 least fun levels and fix them, a process that it repeats across its games. Wedekind summed up the priority as "retention always wins."

To find out whether a hard level is worth changing, you need to run an experiment. We covered how to test a change like level 12's in @sec-experiments, and in @sec-tuning-difficulty we'll use the measures from this chapter to look for the difficulty that keeps players playing.

## Frontier Methods

The evaluation function in this chapter looks at a level once. Newer approaches use bots that play like people and predict human pass rates directly. Here are some pointers to the state of the art:

- **Search-based bots for pass rates.** Erik Poromaa's thesis with King
  used Monte Carlo tree search to play Candy Crush levels and predict their
  average human success rate.[^c18-poromaa]
- **Personas as evolved evaluations.** Mugrai, Silva, Holmgård, and
  Togelius evolved the evaluation function of a tree search agent to
  imitate different playstyles in a match-3 game.[^c18-mugrai]
- **Learning curves in the measure.** Isaksen and Nealen showed with survival analysis on millions of plays that players learn, so a measure of difficulty that ignores practice will get it wrong. This is the same thing that we found when we added practice to the Rasch model.[^c18-isaksen]

We'll build bots like these for Gem Garden in @sec-playtesting-with-bots and @sec-bots-that-play-like-people. The first chapter builds a search-based planner, and the second fits bots to my own playtest games.

::: {.callout-tip title="Try it on Gem Garden"}
Measure every level's difficulty three ways and grade each against the
truth:

```
docker compose run --rm try 18
```

It simulates 20,000 installs and fits the Rasch models (a minute or two), then plays about 175 levels and variants 40 times each with no move limit and grades the evaluation function step by step (about four minutes). Try
adding a feature of your own to `features()` in `code/ch18/evaluation.py`.
Can you find one that brings the islands to the line?

:::

## Conclusion

We looked at three ways to measure difficulty in this chapter, and each one is useful at a different point. A rating from the starting board costs almost nothing. Gem Garden's evaluation function ranked ⟪levels⟫ levels and variants by the moves that they need with a correlation of ⟪s4⟫, but islands needed ⟪island_ratio⟫ times the moves that it predicted, and it ordered the shipped levels poorly. I'd use it to filter a generator's candidates, which is how we used our ratings on Crazy Cake Swap.

Simulated play gives the full spread of moves, and we can use this to estimate the win rate at any move limit. Player data tells us how real players do, once we measure levels and players together. Raw win rates overstated a new player's chance by up to ⟪gap_late⟫ points, and a Rasch model with practice ranked the levels best.

We also found that hard levels aren't necessarily a problem. Gem Garden's hardest quarter cost a few more players and brought in about half the revenue, which is similar to what King saw with level 65. In the next chapter, we'll use these measurements to make the simulator's players behave more like real ones.

[^c18-lilys]: Jeppe Theiss Kristensen, Arturo Valdivia, and Paolo Burelli (Tactile Games), "Statistical Modelling of Level Difficulty in Puzzle Games," 2021. <!-- https://arxiv.org/abs/2107.03305 -->

[^c18-dataflow]: Ben Weber, "Scaling Game Simulations with DataFlow," Towards Data Science, August 4, 2018. <!-- https://medium.com/data-science/scaling-game-simulations-with-dataflow-172926612d50 -->

[^c18-tetris]: Niko Böhm, Gabriella Kókai, and Stefan Mandl, "An Evolutionary Approach to Tetris," MIC 2005. For the whole history, see Simón Algorta and Özgür Şimşek, "The Game of Tetris in Machine Learning," 2019. <!-- https://arxiv.org/abs/1905.01652 -->

[^c18-salt]: Summoning Salt, "The History of Tetris World Records," YouTube, May 14, 2024. <!-- https://www.youtube.com/watch?v=iYJC4QYmdog -->

[^c18-king65]: "How King defines a 'good' Candy Crush Saga level, and constantly prunes the bad ones," Mobilegamer.biz, on Jan Wedekind and Xavier Guardiola's GDC 2024 talk "Sugary Statistics." <!-- https://mobilegamer.biz/how-king-defines-a-good-candy-crush-saga-level-and-why-it-constantly-prunes-the-bad-ones/ -->

[^c18-kang]: "How King uses magic and data to find the fun in Candy Crush," PocketGamer.biz, on Jeremy Kang's GDC Europe 2016 talk. <!-- https://www.pocketgamer.biz/king-on-finding-the-fun-in-candy-crush -->

[^c18-poromaa]: Erik Ragnar Poromaa, "Crushing Candy Crush: Predicting Human Success Rate in a Mobile Game using Monte-Carlo Tree Search," master's thesis, KTH, 2017. <!-- http://urn.kb.se/resolve?urn=urn:nbn:se:kth:diva-206595 -->

[^c18-mugrai]: Luvneesh Mugrai, Fernando de Mesentier Silva, Christoffer Holmgård, and Julian Togelius, "Automated Playtesting of Matching Tile Games," IEEE Conference on Games, 2019. <!-- https://arxiv.org/abs/1907.06570 -->

[^c18-isaksen]: Aaron Isaksen and Andy Nealen, "Comparing Player Skill, Game Variants, and Learning Rates Using Survival Analysis," AIIDE 2015. <!-- https://ojs.aaai.org/index.php/AIIDE/article/view/12846 -->
