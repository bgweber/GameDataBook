A match-3 game always needs more levels, and we now have the tools to generate and test them. This chapter builds a level generator for Gem Garden, and the design loop that decides which of its levels ship. We'll start with ProMP, the generator that I wrote for the Mario AI level generation competition, and a later version that adapted to the player. We'll then build Gem Garden's generator using the same approach, with one pass for each kind of piece, and put it behind the web game's "Generate level" button.

The rest of the chapter combines the generator with the tools that we've built in Part IV. The design loop searches the generator's settings, filters candidates with rules and bots, and predicts each survivor with the calibrated players, and only levels that pass the quality check from difficulty tuning ship. We'll make levels 51 to 70 both ways and compare them on the hidden players. We'll also ask a language model for levels and run them through the same loop, and finish with approaches that generate and test at the same time.

In 2010, as a PhD student at UC Santa Cruz, I entered the level generation track of the Mario AI Championship. It was the first procedural content generation competition held at an academic conference, where the goal is to have software build game content.[^c23-mario] Entrants submitted generators that built levels for a version of Super Mario Bros. Human judges played pairs of levels from two generators, in both orders, and picked the one that they enjoyed more. My generator, ProMP (for Probabilistic Multi-Pass), won by a single vote.

ProMP built a level in six passes from left to right. The first pass laid the ground, and later passes added hills, pipes, enemies, blocks, and coins, each on top of what the earlier passes had left. Every pass chose among events with weights that I set by hand, 14 kinds of event in all. I also added limits that kept the level playable, such as a cap on how much each pass could place. Nothing was trained offline. The competition gave each generator a record of how the judge had played a test level, but the version that I entered never used this record.

I worked on adapting to the player after the competition. In September 2010, I released Infinite Adaptive Mario, built on Markus Persson's Infinite Mario.[^c23-eis] It started every player at a moderate difficulty. Beating a level made the next one harder, and beating it quickly made it harder still. Dying made the game easier, by a smaller step when the player had nearly reached the goal, and three deaths in a row on one level brought a new, easier level. Harder levels had more gaps and wider ones, more changes in the ground's height, and more enemies.[^c23-marysue] I tested it with Robin Baumgarten's A* agent, the winner of the 2009 Mario AI competition. This was a form of dynamic difficulty adjustment, similar to Gem Garden's rule of three extra moves after three losses, but it generated a new level instead of changing the move limit.

Years later, I worked with the same ideas at a much larger scale. At Zynga, I built a simulator and a lookahead bot for Crazy Cake Swap, to test levels without players. I was on the team that became the Applied AI team, and that team later generated levels with neuroevolution, which evolves neural networks with a genetic algorithm.[^c23-neat] It crossbred levels to make hundreds of candidates. Basic rules, such as symmetry checks, cut those to fewer than a hundred, and only those were simulated for difficulty. We'll use the same approach in this chapter, where we generate many candidates, filter them with rules that are fast to run, and only simulate the ones that are left.

## Where Procedural Generation Is Used

Most shipped games use generation for content where a weak piece doesn't matter much. In Horizon Zero Dawn, a procedural system places all of the world's vegetation. It's deterministic and directed by artists, inside a world that designers built by hand.[^c23-horizon] Roguelikes generate whole levels. Spelunky lays each one out on a grid of tiles, with simple checks against the game's own model of the world.[^c23-spelunky]

Match-3 games are harder, because every level is a fixed step of difficulty that every player has to clear. A level designer at a puzzle studio wrote that games that tried generation got levels that were impossible, too easy, or dull, and went back to making them by hand.[^c23-room8] The studios that generate puzzle levels at scale rely on testing. King has bots play each Candy Crush Saga level thousands of times before release, and its designers decide whether the result is the experience that they intended.[^c23-king] Modl.ai's Puzzle Maker pairs a generator with a bot tester, and a designer approves each level.[^c23-modl] For this genre, I'd put more effort into testing the levels than into generating them.

## A Generator in Passes

Gem Garden's generator works the same way that ProMP did. Each pass adds one kind of piece to the board that the earlier passes left, along with its own constraints. The generator is in the shared Rust engine (`engine/core/src/generate.rs`), so the web game and the Python pipeline make the same level from the same seed. @fig-generated-level shows one of its levels, and the passes are:

![A level from the web game's "Generate level" button, as the game draws it at the start. Three open rows sit above walls of 3-hit logs with gaps, two holes cut into each side, gold moss under 17 gems between the walls, a seed pod in each bottom corner, and three hummingbirds. The level gives 25 moves.](../assets/generated-level-board.png){#fig-generated-level width="60%" fig-align="center" fig-alt="A Gem Garden board 9 columns wide and 10 rows tall. The top three rows are open gems in four colors, with two hummingbirds perched on green gems. Below them, rows 4 and 7 are full walls of logs, each drawn as three stacked logs. Between those walls, rows 5 and 6 have gems on gold moss in mirrored gaps, with a third hummingbird. Rows 8 and 9 have holes at both edges and more gems on gold moss between log columns. The bottom row is logs with a green seed pod in each corner."}

1. **Shape.** The board's height, from 8 to 11 rows, and sometimes a
   pattern of holes. Holes never touch the top two rows, so gems can
   always fall in.
2. **Obstacles.** Walls of logs, stones, and seed pods below an open band
   of two to four rows at the top. A pattern sets where walls go (bands,
   chambers, pillars, or a checkerboard), and a setting sets how full they
   are. At least 42% of the playable cells stay gems, so there is always
   something to match. Seed pods never touch, because a pod's burst sets
   off its neighbor.
3. **Moss** under some of the gems below the top band.
4. **Vines** on some of the gems that have no moss.
5. **Pieces to collect.** Acorns in the top row and hummingbirds anywhere
   there's a gem.
6. **Goals and a move limit.** A goal for everything on the board, the
   rule every shipped level follows, then the colors and the move limit.

Every pass is mirrored left to right, as the shipped levels are. A finished level must load, deal a board with a legal swap, and keep its share of gems. If a candidate fails, we draw it again from the next random stream, and the same seed always gives the same level. In @fig-generated-level, the first pass cut two notches into each side of a 10-row board, and the second laid two full walls of logs with gaps between them. The third put moss under the gems between the walls, and the fifth added three hummingbirds. We wrote the structure by hand, and the numbers inside it are drawn or searched.

The web game's "Generate level" button uses the generator with hard settings drawn at random. It then has the greedy bot from @sec-playtesting-with-bots play the level 16 times with no move limit, and keeps the level only if the bot finishes at least 15 of the 16 games. The move limit is then set so that the bot would have won about 60% of them. The function that sets the limit is in the same Rust file. `needed` has the number of moves that each finished game took, and the limit is the number that would have been enough for the target share of games:

```rust
needed.sort_unstable();
let finished = needed.len() as f64 / games.max(1) as f64;
let want = ((target * games as f64).ceil() as usize).max(1);
let limit = needed.get(want - 1).copied()
    .unwrap_or(40).clamp(15, 40);
```

This takes about a second, and the level is always playable for the bot. However, we don't know yet whether it works for a person, and we'll look at this in the rest of the chapter. @fig-generated-button shows eight of the button's levels, made for slots 51 to 58 in the experiment below.

![Eight levels from the Generate level button's method, made for levels 51 to 58, drawn as simple boards. Each label gives the move limit, the greedy bot's win rate at that limit, and the hidden players' win rate later in this chapter. Simulated data.](../assets/generated-button-grid.png){#fig-generated-button fig-pos="p" fig-alt="A full page of eight Gem Garden boards, three across, with a key in the ninth place, drawn with colored shapes for gems and brown and gray numbered plates for logs and stones. Most boards have dense walls of two-hit or three-hit logs below a few open rows. Under each board, a label gives the level, its move limit, the bot's win rate of 69% to 75%, and the players' win rate, between 9% and 27%."}

## The Design Loop

The button tests a level with one bot and sets its limit for that bot. We've built everything that we need for a better test in Part IV. The evaluation function predicts a level's difficulty from its layout, in milliseconds. The bots play it. The calibrated players tell us how real players would do, and we can use this to pick a move limit and run a quality check. The design loop runs these in order, starting with the fastest, as shown in @fig-design-loop-funnel. It has four steps:

![How many candidate levels each stage of the design loop let through, summed over levels 51 to 70. Simulated data, one search for each level.](../assets/design-loop-funnel.png){#fig-design-loop-funnel fig-alt="A horizontal bar chart on a log scale with six stages from top to bottom. ⟪funnel_alt⟫"}

1. **Search.** An evolutionary search over the generator's settings, which are the sizes and shares that each pass reads. A generation holds ⟪pop⟫ settings. Each makes a level, and the evaluation function scores it against the moves that a level with this target should need. The best settings survive, and the rest are bred from them, with each setting taken from one parent or the other and some nudged at random. After ⟪gens⟫ generations, a search has made 240 candidates. We crossbreed settings instead of boards, so that every child is a level that the passes could have made.
2. **Rules.** A candidate must be mirrored, keep at least half its cells
   playable, and ask for at most three goals. It must also differ from
   every shipped level in at least a quarter of its cells. ⟪rules_sentence⟫
3. **Bots.** The ⟪shortlist⟫ best candidates that pass the rules go to the greedy bot, with no move limit. We drop a level if the bot doesn't finish it in 15 of 16 games. ⟪bots_sentence⟫
4. **Simulator.** Each survivor is played at every skill on the bot's skill grid, ⟪curve_games⟫ games a skill. The calibrated players then predict its win rate at every move limit from 20 to 30, the shipped levels' range, using the same method that we used to tune levels 1 to 10. The quality check keeps a level only if some limit brings the prediction within 3 points of the target. The closest survivor ships at that limit. If none passes, the search starts again from new random settings, at most three times in all.

The stages are a loop in `search_level()`, in `code/ch23/design_loop.py`. The rules take almost no time to run, so we use them on every candidate that the search makes:

```python
def rules(L, shipped):
    """The basic rules, before anything plays the level. Returns the first
    rule it breaks, or None."""
    lay = L["layout"]
    cells = L["rows"] * L["cols"]
    if not mirrored(L):
        return "not mirrored"
    if sum(ch in ".JKVAH" for r in lay for ch in r) < 0.5 * cells:
        return "under half playable"
    if len(L["goals"]) > 3:
        return "more than three goals"
    for S in shipped.values():
        if S["rows"] == L["rows"]:
            same = sum(a == b for ra, rb in zip(lay, S["layout"])
                       for a, b in zip(ra, rb))
            if 1 - same / cells < NOVEL:
                return "too close to a shipped level"
    return None
```

The bots and the simulator play every candidate that they see many times, so we only send them the shortlist, and a level has to pass the bots before the simulator plays it:

```python
for f, L, lm, params, seed in short:
    funnel["to_bots"] += 1
    free = json.dumps(dict(L, moves=E.NO_LIMIT))
    done = sum(json.loads(match3.bot_play_json(
                   free, 50_000 + k, 1.0, 60_000 + k, 0.0, 0.0)
               )["status"] == "won" for k in range(BOT_GAMES))
    if done < BOT_GAMES - 1:
        funnel["bots_failed"] += 1
        continue
    funnel["to_simulator"] += 1
    cv = curve(L, skills, CURVE_GAMES,
               100_000 * level + 10 * funnel["to_simulator"])
    pred = predict_at_limits(cv, skills, att)
    lim = min(LIMITS, key=lambda m: abs(pred[m] - target))
    err = pred[lim] - target
```

The search depends on the evaluation function, which is only a rough measure. It predicts the moves that a bot needs, and doesn't predict a player's win rate. On the shipped levels, its moves over the limit correlate with the calibrated players' win rates at only ⟪link_r⟫, so we can't use it to set a move limit. ⟪surr_sentence⟫

⟪quality_sentence⟫ ⟪floor_sentence⟫

## A Target for Levels 51 to 70

Gem Garden ships 50 levels, and in the simulator a player past level 50 replays later levels from the start of the hardest stretch. About ⟪reach_pct⟫ of the hidden players reach level 51 within 70 days, so there are enough players to benefit from new levels. Each new level needs a target win rate. To set these, I fit the calibrated players' win rates on levels 1 to 50 with a line in the level number and a step for super-hard levels, and extended it to 70, with every fifth new level super hard.

⟪target_sentence⟫ The line is flat because of a selection effect. Later levels are harder for a player of fixed skill. ⟪fixed_skill⟫ Only stronger and more practiced players reach the later levels, so the win rate for the players there stays about the same. It's useful to set the target this way, using win rates for the players who reach each level, because a designer can check it in telemetry. This is also why the targets come from the calibrated players and not from the bot.

Every prediction in this chapter depends on the calibrated players. The calibration did a good job of recovering their skill and patience, but it was uncertain about their tolerance for easy wins. When we tuned the first ten levels, we found that this setting matters when levels get easier. The loop's levels are close to the old curve, so it shouldn't make much difference here, and we'll check this below.

## Levels 51 to 70 on the Hidden Players

We'll test the two sets of levels by adding them after level 50 in two runs of the same 100,000 hidden players, on the same seeds. Levels 1 to 50 play the same way in both runs, so the same ⟪reach_n⟫ players reach level 51 in each, and every difference after that comes from the new levels. We first measure both sets with the bot, 100 games a skill at their own limits, as we did for the shipped levels.

![Win rates of the hidden players on levels 51 to 70, for the design loop's levels and the "Generate level" button's, against the target curve. Simulated data, 100,000 installs over 70 days.](../assets/design-loop-levels.png){#fig-design-loop-levels fig-alt="A line chart of win rate from 0% to 100% against level, from 51 to 70. ⟪levels_alt⟫"}

@fig-design-loop-levels shows the result. ⟪button_sentence⟫ The greedy bot plays far better than most players, so a limit that's set for it is much too hard for them. ⟪loop_sentence⟫ @fig-generated-loop shows eight of them, including the two super-hard levels and one of the levels that never passed the quality check.

![Eight of the design loop's levels 51 to 70, drawn as simple boards. Each label gives the move limit, the target win rate, and the hidden players' win rate. Simulated data, 100,000 installs over 70 days.](../assets/generated-loop-grid.png){#fig-generated-loop fig-pos="p" fig-alt="A grid of eight Gem Garden boards, four across and two down. The boards mix logs, stones, seed pods, moss, vines, acorns, hummingbirds, and holes, with lighter walls than the button's levels. Under each board, a label gives the level, its move limit, the target, and the players' win rate, mostly within a few points of the target. Level 59 is marked as having failed the check."}

⟪predict_sentence⟫ ⟪boredom_sentence⟫

We can also look at what the players did next. @tbl-design-loop-players compares what the same players did after reaching level 51, in the two runs.

| After reaching level 51 | Button | Design loop |
|---|---|---|
| Win rate on levels 51 to 70 | ⟪b_win⟫ | ⟪l_win⟫ |
| Cleared level 70 | ⟪b_clear⟫ | ⟪l_clear⟫ |
| Days played after reaching 51 | ⟪b_days⟫ | ⟪l_days⟫ |
| Still playing in the last week | ⟪b_last⟫ | ⟪l_last⟫ |
| Quit from frustration | ⟪b_frus⟫ | ⟪l_frus⟫ |
| Quit from boredom | ⟪b_bore⟫ | ⟪l_bore⟫ |
| Revenue a player after reaching 51 | ⟪b_rev⟫ | ⟪l_rev⟫ |

: What the ⟪reach_n⟫ hidden players who reached level 51 did next, with each set of new levels. Simulated data, 100,000 installs over 70 days. {#tbl-design-loop-players}

⟪players_sentence⟫ ⟪revenue_sentence⟫ We also ran this comparison with the calibrated simulator before any hidden player saw a level. ⟪predicted_sentence⟫

## Levels from a Language Model

A language model can write a level as text, in the same way that it writes code. Todd and colleagues trained language models on Sokoban levels and found that they could produce playable new ones, with quality rising steeply as the training set grew.[^c23-todd] Word2World asked models with no extra training to write a story and then a level for it, and about 90% of its levels were playable.[^c23-w2w] Nasir and Togelius trained on a small set and added the good levels that a model made back into its training data.[^c23-practical] MarioGPT, a small model tuned on Mario levels, writes a level from a prompt such as "many pipes, few enemies".[^c23-mariogpt] These projects focused on whether a level is playable. We also need levels that are the right difficulty for our players, which none of these models would know about.

I tried this approach for Gem Garden. The prompt (`code/ch23/llm/prompt.md`) gives the level format, the rules that every level follows, three shipped levels as examples, and a request, such as "Level 51, a regular level for players who have finished level 50. They should win about 70% of their attempts." Eight requests asked for levels 51 to 58, each with the design loop's target. Claude, the model that helped draft this book, wrote one level for each request in its working session. We saved them as written, without testing or revising them, and then ran them through the design loop's checks (`code/ch23/llm_levels.py`). Another model, or the same one on another day, would write different levels, so you should treat this as an example and not a benchmark. @fig-generated-llm shows all eight.

![The eight levels a language model wrote for levels 51 to 58, one reply a request, drawn as simple boards. Each label gives the level's own move limit, the target win rate, and the calibrated players' predicted win rate at that limit, or the check it failed. Simulated data.](../assets/generated-llm-grid.png){#fig-generated-llm fig-pos="p" fig-alt="A full page of eight Gem Garden boards, three across, with a key in the ninth place, with tidy symmetric patterns of logs, stones, seed pods, moss, vines, flowers, a planter box, and weeds. Most have only a few obstacles below wide open rows. One super-hard level is covered in two-layer moss under walls of logs. Labels give each level's move limit, a target of 71% or 51%, and a predicted win rate, near 100% for the regular levels and 4% for the super-hard one. Level 54 is marked too close to shipped level 48."}

⟪llm_sentence⟫

The model got the format right, followed the rules, and made playable levels, which is consistent with the research. However, it couldn't hit a target difficulty for our players, because the layout is only part of what makes a level hard. It also depends on the move limit, and on the skill of the players who reach the level, and a model that only sees the prompt has no way to measure this. One way to improve the results would be to give the model feedback from the loop, such as "the calibrated players would win 99% at 20 moves," and have it try again.

## Generating and Testing Together

So far, we've built a whole level and then tested it. The generator makes all six passes, and the bots and the simulator only look at the result. If a level fails, then we throw all of it away, and most candidates fail (@fig-design-loop-funnel). Another option is to test the level while we're building it, so that each step can use how the level plays so far.

Some generators already work this way. Kartal and colleagues built Sokoban puzzles by playing them as they were made, so every puzzle that the search finished was solvable.[^c23-kartal] PCGRL rewards a level-designing agent after each edit, instead of at the end.[^c23-pcgrl-2] Tanagra, a design tool built at UC Santa Cruz, generated platformer levels around a designer's changes as they made them, and kept every level playable.[^c23-tanagra] ProMP did a small part of this, with caps that each pass checked before placing anything.

For Gem Garden, this would mean playing a level between passes. The bots would play the board after the obstacle pass, and the calibrated players would estimate how hard it already is. The moss and vine passes would then add only as much as we have room for before reaching the target. If the walls alone made the level too hard, the generator would thin them before continuing, instead of finishing a level that the quality check will reject. Each test sees a partial level, so it's faster but noisier, and a pass can change how the earlier ones play. A designer could also work with the generator this way, with the kind of control over each pass that Tanagra provides.

## Levels Made by Players

You can also have players make the levels. Super Mario Maker lets players build Mario levels and share them, and its sequel's players uploaded more than 26 million.[^c23-smm2] Nintendo requires one test, which is that a creator has to beat a level before uploading it.[^c23-smmmanual] This is similar to our bot check, and it only shows that someone could finish the level. A group of players set out to clear every uploaded level before the first game's servers closed, and the last holdout's creator admitted that it had been cleared with a tool-assisted run instead of by hand.[^c23-team0]

This check doesn't tell you how hard a level is for everyone else. Mocci and Furia studied this after the fact, from the metadata of more than 26 million levels.[^c23-smmhard] If we built a level editor for Gem Garden, we could use the same design loop. The creator's clear would replace the bot check, and the calibrated players would predict the level's difficulty before anyone else plays it.

## What the Loop Doesn't Check

The loop checks that a level is playable, novel by a simple measure, and close to a target difficulty, but it doesn't check that a level is fun. People judged ProMP's competition by playing levels side by side, because there was no measure of fun to use, and there still isn't one. A studio that generates levels will still want designers to look at them. The loop can save the designers time by only showing them levels that have passed these checks.

A small change can also make a level unplayable. The islands that we used in earlier chapters were ordinary levels with a few blockers walled off, and those few cells made them nearly unwinnable for most players. The loop is able to catch this because its bots play every candidate on the shortlist, while an evaluation function alone would miss it. If a generated level ships, I'd also recommend adding it to the engine's golden replays. A later rule change that alters how the level plays will then show up in a test, before you see it in telemetry.

## Frontier Methods

Gem Garden's generator is constructive, and its loop is search-based generation, using the terms from a survey by Togelius and colleagues. The survey sorts generators by what they make, how they represent it, and how they judge it.[^c23-sbpcg] The methods below are more advanced, and you'd still want to test their levels with something like this chapter's design loop:

- **Learning from existing levels.** Procedural content generation via machine learning trains a model on a game's own levels and samples new ones in the same style.[^c23-pcgml] Match-3 boards are hard for these models, because their patterns span the whole board. Researchers at modl.ai and King found that GANs struggled on Candy Crush Saga levels, and a Markov random field that also looked at mirrored positions did better.[^c23-volz20] If you have a large set of hand-made levels, this approach will keep your studio's style. Gem Garden's 50 levels are too few to train on.
- **Search in a learned space.** A GAN trained on Super Mario Bros levels
  can be searched with an evolution strategy for levels that meet a
  goal.[^c23-volz18] This chapter's search does the same in the
  generator's settings, a space written by hand rather than learned.
- **Conditioning on difficulty.** EA's SEED trained a conditional variational autoencoder on match-3 layouts. It asked the model for a difficulty and other statistics measured from play, and checked what it made with automated validation.[^c23-avalon] Its levels missed the requested difficulty by about 10 moves on average. With this approach, the target is an input to the generator, while our design loop applies it afterward.
- **Generators that learn by playing.** PCGRL treats designing a level as
  a game an agent plays, one edit at a time, rewarded by the quality of
  the finished level.[^c23-pcgrl] Once trained, it generates quickly
  without a search.
- **Evolving content as people play.** In Galactic Arms Race, cgNEAT evolved new weapons from the ones that players used most, while the game was running.[^c23-gar] This is similar to Infinite Adaptive Mario, but it uses the players' choices as the fitness function.

If your generator already makes playable levels, then a search over its settings, with a bot and a calibrated simulator to test the results, is enough. I'd consider the learned methods when you have a large set of levels to learn from, or when you need content that nobody has written rules for.

::: {.callout-tip title="Try it on Gem Garden"}
Generate a few new levels both ways and play them with hidden players:

```
docker compose run --rm try 23
```

It runs the design loop on levels 51 to 53 with a smaller search, makes
the same levels with the button's method, and plays both with 20,000
hidden installs. It prints the funnel, then each level's target, its win
rate with each set, and the average miss. Change the range with
`--levels 51-55`. To change the loop, edit the constants at the top of
`code/ch23/design_loop.py`. A tighter quality check (`TOL`) fails more
levels, and a smaller search (`POP`, `GENS`) makes the evaluation function
do more of the work.

:::

## Conclusion

How well a level generator works depends on how you test its levels. Gem Garden's generator builds a level in passes, as ProMP did, and the button's test makes every level playable for a bot. On the hidden players, the button's levels missed the target curve by ⟪b_mae⟫ on average, and the design loop's levels by ⟪l_mae⟫. The loop uses the pieces that we built in Part IV, starting with the fastest. The evaluation function filters candidates, the bots check that they're playable, and the calibrated players set the move limit and run the quality check. The predictions were accurate because the calibrated players matched the hidden ones on the traits that mattered here. A language model also wrote levels that loaded, followed the rules, and played, but it couldn't match the difficulty to our players.

We can now make, test, and tune levels for Gem Garden without a person playing them first. In the next chapter, which is the last in Part IV, we'll look at the economy around those levels.

[^c23-mario]: Noor Shaker, Julian Togelius, Georgios N. Yannakakis, Ben Weber, et al., "The 2010 Mario AI Championship: Level Generation Track," IEEE Transactions on Computational Intelligence and AI in Games, 2011. <!-- https://core.ac.uk/download/157728126.pdf ; doi 10.1109/TCIAIG.2011.2166267 -->
[^c23-eis]: Ben Weber (UC Santa Cruz), "Infinite Adaptive Mario," Expressive Intelligence Studio blog, 2010. <!-- https://eis-blog.soe.ucsc.edu/2010/09/mario/ -->
[^c23-marysue]: Robert Quigley, "The Mario Game that Gets Harder the Better You Are," The Mary Sue, 2010. <!-- https://www.themarysue.com/infinite-adaptive-mario/ -->
[^c23-neat]: Kenneth O. Stanley and Risto Miikkulainen (University of Texas at Austin), "Evolving Neural Networks through Augmenting Topologies," Evolutionary Computation, 2002. <!-- https://nn.cs.utexas.edu/downloads/papers/stanley.ec02.pdf -->
[^c23-sbpcg]: Julian Togelius, Georgios N. Yannakakis, Kenneth O. Stanley, and Cameron Browne, "Search-Based Procedural Content Generation: A Taxonomy and Survey," IEEE Transactions on Computational Intelligence and AI in Games, 2011. <!-- https://doi.org/10.1109/TCIAIG.2011.2148116 -->
[^c23-pcgml]: Adam Summerville, Sam Snodgrass, Matthew Guzdial, et al., "Procedural Content Generation via Machine Learning (PCGML)," IEEE Transactions on Games, 2018. <!-- https://arxiv.org/abs/1702.00539 -->
[^c23-volz20]: Vanessa Volz, Niels Justesen, Sam Snodgrass, Sahar Asadi, et al. (modl.ai and King), "Capturing Local and Global Patterns in Procedural Content Generation via Machine Learning," IEEE Conference on Games, 2020. <!-- https://arxiv.org/abs/2005.12579 -->
[^c23-volz18]: Vanessa Volz, Jacob Schrum, Jialin Liu, Simon M. Lucas, Adam Smith, and Sebastian Risi, "Evolving Mario Levels in the Latent Space of a Deep Convolutional Generative Adversarial Network," GECCO, 2018. <!-- https://arxiv.org/abs/1805.00728 -->
[^c23-avalon]: Monica Villanueva Aylagas, Joakim Bergdahl, Jonas Gillberg, Alessandro Sestini, Theodor Tolstoy, and Linus Gisslén (Electronic Arts), "Improving Conditional Level Generation using Automated Validation in Match-3 Games," IEEE Transactions on Games, 2024. <!-- https://arxiv.org/abs/2409.06349 -->
[^c23-pcgrl]: Ahmed Khalifa, Philip Bontrager, Sam Earle, and Julian Togelius (New York University), "PCGRL: Procedural Content Generation via Reinforcement Learning," AIIDE, 2020. <!-- https://arxiv.org/abs/2001.09212 -->
[^c23-mariogpt]: Shyam Sudhakaran, Miguel González-Duque, Claire Glanois, Matthias Freiberger, Elias Najarro, and Sebastian Risi (IT University of Copenhagen), "MarioGPT: Open-Ended Text2Level Generation through Large Language Models," NeurIPS, 2023. <!-- https://arxiv.org/abs/2302.05981 -->
[^c23-gar]: Erin J. Hastings, Ratan K. Guha, and Kenneth O. Stanley (University of Central Florida), "Automatic Content Generation in the Galactic Arms Race Video Game," IEEE Transactions on Computational Intelligence and AI in Games, 2009. <!-- https://course.khoury.northeastern.edu/cs5150f13/readings/hastings_gar.pdf -->
[^c23-todd]: Graham Todd, Sam Earle, Muhammad Umair Nasir, Michael Cerny Green, and Julian Togelius (New York University and University of the Witwatersrand), "Level Generation Through Large Language Models," Foundations of Digital Games, 2023. <!-- https://arxiv.org/abs/2302.05817 -->
[^c23-w2w]: Muhammad U. Nasir, Steven James, and Julian Togelius (University of the Witwatersrand and New York University), "Word2World: Generating Stories and Worlds through Large Language Models," 2024. <!-- https://arxiv.org/abs/2405.06686 -->
[^c23-practical]: Muhammad U. Nasir and Julian Togelius (University of the Witwatersrand and New York University), "Practical PCG Through Large Language Models," IEEE Conference on Games, 2023. <!-- https://arxiv.org/abs/2305.18243 -->
[^c23-kartal]: Bilal Kartal, Nick Sohre, and Stephen J. Guy (University of Minnesota), "Data-Driven Sokoban Puzzle Generation with Monte Carlo Tree Search," AIIDE, 2016. <!-- https://doi.org/10.1609/aiide.v12i1.12859 -->
[^c23-tanagra]: Gillian Smith, Jim Whitehead, and Michael Mateas (UC Santa Cruz), "Tanagra: An Intelligent Level Design Assistant for 2D Platformers," AIIDE, 2010. <!-- https://doi.org/10.1609/aiide.v6i1.12379 -->
[^c23-pcgrl-2]: Ahmed Khalifa, Philip Bontrager, Sam Earle, and Julian Togelius (New York University), "PCGRL: Procedural Content Generation via Reinforcement Learning," AIIDE, 2020. <!-- https://arxiv.org/abs/2001.09212 -->
[^c23-horizon]: Jaap van Muijden (Guerrilla Games), "GPU-Based Procedural Placement in Horizon Zero Dawn," GDC, 2017. <!-- https://www.guerrilla-games.com/media/News/Files/GDC2017_VanMuijden_GPUBasedProceduralPlacementInHorizonZeroDawn.pdf -->
[^c23-spelunky]: Darius Kazemi, "How to Effectively Use Procedural Generation in Games," Game Developer, 2019. <!-- https://gamedeveloper.com/design/how-to-effectively-use-procedural-generation-in-games -->
[^c23-room8]: Darina Emelyantseva (Room 8 Studio), "Smart & Casual: The State of Tile Puzzle Games Level Design. Part 1," Game Developer, 2019. <!-- https://gamedeveloper.com/design/smart-casual-the-state-of-tile-puzzle-games-level-design-part-1 ; the author's studio sells level design services -->
[^c23-king]: Neil Long, "How King Balances Human and AI-Powered Design in Candy Crush Saga," Mobilegamer.biz, 2024. <!-- https://mobilegamer.biz/how-king-balances-human-and-ai-powered-design-in-candy-crush-saga/ -->
[^c23-modl]: European Gaming, "modl.ai Unveils Puzzle Maker, an AI-Based Development Tool Uniquely Designed to Support the Demand for Match-3 Puzzle Levels," 2021. <!-- https://europeangaming.eu/portal/latest-news/2021/06/09/93978/modl-ai-unveils-puzzle-maker-an-ai-based-development-tool-uniquely-designed-to-support-the-demand-for-match-3-puzzle-levels/ -->
[^c23-smm2]: Liam Doolan, "Super Mario Maker 2 Players Have Now Uploaded More Than 26 Million Courses," Nintendo Life, 2021. <!-- https://www.nintendolife.com/news/2021/05/super_mario_maker_2_players_have_now_uploaded_more_than_26_million_courses -->
[^c23-smmmanual]: Nintendo, Super Mario Maker electronic manual, "Upload." <!-- https://microsite.nintendo-europe.com/super-mario-maker-manual/enGB/page_05.html -->
[^c23-team0]: Verity Townsend, "Super Mario Maker 100% Clear Challenge Completed, Thanks to a Last-Minute Confession," Automaton, 2024. <!-- https://automaton-media.com/en/?p=28816 -->
[^c23-smmhard]: Andrea Mocci and Carlo A. Furia (USI Università della Svizzera italiana), "What Makes a Level Hard in Super Mario Maker 2?," 2025. <!-- https://arxiv.org/abs/2507.21078 -->
