If a bot can tell us how hard a level is, then we can find problems before any player sees them. This chapter looks at when we can trust a bot to do this. We'll start with why a bot needs the game's own rules, and then build a series of bots, each with one more capability than the last, and score how well each one works as a playtester. We'll take a closer look at island levels, where the bots disagree, and teach our bot one more human skill, which is setting up a power-up a move ahead. We'll finish with a search bot that plays close to perfectly, and with bots written by AI.

In @sec-determinism-headless-play-and-replays, I mentioned that I asked ChatGPT to find move limits for Gem Garden's first ten levels. It read the repository, found the engine's bot experiments, and summarized the table of win rates that they had written. Its table matched the file, and its review of the design was fair. It liked that the engine serves people through the browser and agents through `legal_moves`, `clone`, and `step`, with exact replays. However, it read the bot's win rates as players' win rates, with no check of how well the bot plays like a person, and this is the most important step. We've fit the simulator's players to telemetry and used them to tune the first ten levels, but we haven't looked at the bot itself. In this chapter and the next one, we'll treat a bot's results as a measurement that we need to calibrate before using it.

## A Bot Is Only as Good as Its Engine

The parity problem with the Crazy Cake Swap simulator had a direct effect on our bots. When a bot's results looked wrong, the cause usually wasn't how the bot played. The copy of the rules was different from the Unity game, so a bot could reach states where the copy's rules broke, but where the real rules would have held for a human player. A bot plays far more games than any playtest, so it will find the rare combinations of mechanics where two copies of the rules disagree.

Gem Garden avoids this problem by having one engine. The browser, the simulator, and every bot in this chapter call the same Rust code, and golden replays check that it doesn't drift. This means that when two bots disagree about a level, we know that it's because of how they play.

King uses bots for this purpose in production. Before a Candy Crush Saga level is released, bots play it, and the team learns how difficult it was and whether the board needed shuffles. Designers then decide whether this is the experience that they intended, and refine the level if it isn't.[^c21-king] For this to work, the designers need to be able to trust the bot's results.

## A Ladder of Bots

The engine's bot has one setting, which is skill. With probability equal to its skill, it tries every legal move on a copy of the game and plays the one that does the most for the level's goals. Otherwise it plays at random. It scores only a move's first cascade, which is the part that a player can see, because a copy of the game carries its random number generator and would otherwise see the gems that will fall in.

The engine is written in Rust, and so are its bots. A move's score is a weighted count of what its first cascade did, from `bot_score()` in `engine/core/src/bot.rs`. Catching a bird or collecting an acorn finishes part of a goal outright and counts the most, while a cleared tile counts a tenth of a point:

```rust
pub fn bot_score(events: &[Event]) -> f64 {
    let mut s = 0.0;
    for e in events {
        s += match e {
            Event::CascadeEnd { .. } => break,
            Event::BlockerHit { .. } => 3.0,
            Event::JellyHit { .. } => 2.0,
            Event::VinesBroken { .. } => 2.0,
            Event::AcornCollected { .. } => 6.0,
            Event::BirdCaught { .. } => 6.0,
            Event::SeedPodBurst { .. } => 2.0,
            Event::SpecialCreated { .. } => 2.5,
            Event::SpecialActivated { .. } => 0.5,
            Event::Cleared { tiles, .. } => 0.1 * tiles.len() as f64,
            _ => 0.0,
        };
    }
    s
}
```

The greedy bot uses this score in a loop. It plays each legal move on a copy of the game and keeps the first of the best:

```rust
for m in &moves {
    let mut h = g.clone();
    if let Ok(ev) = h.step(m) {
        let s = bot_score(&ev);
        if best.map_or(true, |(b, _)| s > b + 1e-9) {
            best = Some((s, *m));
        }
    }
}
```

We'll build on this bot, adding one capability at a time:

- **Random** plays any legal move (skill 0).
- **Greedy** always looks one move ahead for the goals (skill 1).
- **Greedy + combos** also brings power-ups together and combines them. This is the planner that we built for players who learned combos, used here on every move.
- **Greedy + planner** also builds power-ups where they'll reach what's left of the goals, and sets one up a move ahead when none can be made now. This one is new in this chapter.
- **Greedy + combos + planner** has both.
- **Search** tries every move with short rollouts, and plays close to perfectly. We'll return to it at the end of the chapter.

We'll also use two more bots to represent players. The **typical player** is the bot at skill 0.2, near the median new player. The **typical player + planner** is the same bot with the new planner.

The levels are Gem Garden's 50 shipped levels and the 40 islands that we used in @sec-measuring-difficulty, rebuilt with the same generator and seed. An island is a block of obstacles walled in by holes. No gem can sit next to it, so only power-ups can break it. Every bot plays every level ⟪games⟫ times (the search bot ⟪search_games⟫), on the same game seeds, with no move limit. This tells us how many moves the bot needed in each game, and we count it as a win at the limit if the bot needed no more than the level allows.

@fig-bots-ladder shows the first problem with using a strong bot. On the shipped levels, the greedy bot wins ⟪g_bw⟫ of its games at the limit, and the search bot wins ⟪s_bw⟫. Based on these results, every shipped level is easy, which isn't useful for a designer. The typical player wins ⟪t_bw⟫, and the random bot ⟪r_bw⟫. The islands are much harder. Random wins ⟪r_iw⟫ of them at the limit, greedy ⟪g_iw⟫, and the typical player ⟪t_iw⟫. With no limit, the typical player needs a median of ⟪t_im⟫ times the moves that an island allows.

![Win rates at the move limit for each bot on Gem Garden's 50 shipped levels and 40 islands, and the median moves each bot needed on the islands, as a multiple of the limit. Simulated data, ⟪games⟫ games a level for each bot (⟪search_games⟫ for search).](../assets/bots-ladder.png){#fig-bots-ladder fig-alt="Two horizontal bar charts with one row for each of eight bots. The left chart shows win rates at the move limit, a blue bar for shipped levels and an orange bar for islands. Random wins ⟪r_bw⟫ of shipped levels and ⟪r_iw⟫ of islands; greedy ⟪g_bw⟫ and ⟪g_iw⟫; search ⟪s_bw⟫ and ⟪s_iw⟫; the typical player ⟪t_bw⟫ and ⟪t_iw⟫; the typical player with the planner ⟪tp_bw⟫ and ⟪tp_iw⟫. The right chart shows the median moves needed on islands as a multiple of the limit, from ⟪s_im⟫ for search to ⟪r_im⟫ for random."}

## Scoring a Bot as a Playtester

The goal for a playtesting bot is to find the same levels hard that players do, in the same order, and it doesn't matter how often the bot wins. We'll score each bot by how well its ranking of the levels agrees with the players' ranking.

Gem Garden's players, in the simulator, are the skill bot, which is a limitation of this chapter. When a bot agrees with the typical player, it's agreeing with the simulator's model of players, which we fit to telemetry in @sec-calibrating-the-simulator. We'll compare bots with real people in @sec-bots-that-play-like-people.

We can't use win rates at the limit to rank levels that a bot always wins, so the ranking uses the moves that each level needed, taking the median of the bot's games. @tbl-bots-rank gives the rank correlation of each bot with the typical player, within the shipped levels and within the islands.

| Bot | Shipped levels | Islands |
|---|---|---|
| Random | ⟪r_rb⟫ | ⟪r_ri⟫ |
| Greedy | ⟪g_rb⟫ | ⟪g_ri⟫ |
| Greedy + combos | ⟪c_rb⟫ | ⟪c_ri⟫ |
| Greedy + planner | ⟪p_rb⟫ | ⟪p_ri⟫ |
| Greedy + combos + planner | ⟪b_rb⟫ | ⟪b_ri⟫ |
| Search | ⟪s_rb⟫ | ⟪s_ri⟫ |
| Typical player + planner | ⟪tp_rb⟫ | ⟪tp_ri⟫ |

: How well each bot ranks the levels the way the typical player does: the Spearman rank correlation between the median moves each level needed by the bot and by the typical player, within each kind of level. Simulated data. {#tbl-bots-rank}

In this comparison, the strongest bots are the worst playtesters. ⟪rank_sentence⟫ The random bot, which almost never wins an island at the limit, ranks the shipped levels ⟪random_vs_greedy⟫ the greedy bot does. A bot ranks levels like a player when it fails in the same places that the player does, so a bot that rarely fails can't tell us much about which levels are hard.

Two research teams found something similar with bots that were weaker than players. Kristensen, Valdivia, and Burelli trained a reinforcement learning agent on Tactile Games' *Lily's Garden* and found that the agent's best runs, about the top 5%, predicted players' completion rates better than its average run.[^c21-kristensen] Roohi and colleagues found the same at Rovio, where an agent's best-case performance correlated more strongly with players' pass rates than its average did.[^c21-roohi] The best runs worked because they brought the agents closer to the players. Gem Garden's greedy bot is stronger than its players, so its results need to be adjusted in the other direction. In both cases, you need to measure how far the bot is from players and correct for it.

## Islands: Where the Bots Disagree

On the shipped levels, every bot from greedy up wins almost every game, so they agree. On the islands, they don't. Adding combos to the greedy bot takes its island win rate from ⟪g_iw⟫ to ⟪c_iw⟫. Adding the planner instead takes it to ⟪p_iw⟫, and both together reach ⟪b_iw⟫. For the typical player, the planner moves the island win rate from ⟪t_iw⟫ to ⟪tp_iw⟫. This means that a bot's results on an island depend on whether it has a specific skill, in addition to how often it looks ahead.

@fig-bots-island is the island where the planner helps the typical player most. It's built on level ⟪s_base⟫, with a board ⟪s_rows⟫ rows tall, ⟪s_colors⟫ colors, and a limit of ⟪s_limit⟫ moves. The level asks the player to clear the moss, break every obstacle, and bring down ⟪s_acorns⟫ acorns. The island is the block of ⟪s_cells⟫ stones at the bottom, walled in by holes. A match next to a stone does nothing, so the player needs a power-up whose blast reaches into the block, such as a Sprinkler set off near its edge, or a hose that sprays along one of its rows or columns. The typical player wins this level ⟪s_typ⟫ of the time at the limit. With the planner, it wins ⟪s_typp⟫.

![The sample island, built on level ⟪s_base⟫: the starting board. Gems are drawn by color and shape. Gray plates are obstacles, with the hits each one takes; the block of stones at the bottom is walled in by holes, so only a power-up's blast can reach it. Simulated level.](../assets/bots-island.png){#fig-bots-island fig-alt="A match-3 board ⟪s_rows⟫ rows tall and ⟪s_cols⟫ wide. The upper part holds colored gems, a row of vines, moss, and a few stones. At the bottom, a block of ⟪s_cells⟫ gray stone plates sits inside a frame of empty holes, with no gems next to it."}

A player who matches whatever is in front of them makes power-ups by accident. Some of these land where they can reach the island, but most don't. A player who sees that the island needs a power-up next to it will play differently. They'll look for matches that build a power-up in the right place, and when no match can make one, they'll spend a move setting one up. We saw the same type of split in @sec-funnels-and-the-first-time-user-experience between players who learned combos and players who didn't.

## Teaching the Bot to Set Up Power-Ups

We got to a bot that can do this in three steps, and each step changed its results on the islands. The first bot only moved toward the goals. On every move it looked for the match that did the most for them right then, and it never spent a move on anything else. It made power-ups when a good match happened to make one, and it fired them wherever they landed.

The second step was the combo planner that we built for the first-time user experience. It moves power-ups toward each other so that they can be combined for a much bigger blast, even when that move does little for the goals. This was the first version of the bot that would spend a move on setup, and it's why the greedy bot with combos wins more islands than the greedy bot alone.

The third step, which is new in this chapter, is the power-up planner. On a move where it plans, the bot does three things in order:

1. It values every power-up by its reach, the goal pieces its blast would
   cover. A hose reaches its row or column, a Sprinkler the 5 x 5 square
   around it, and a Butterfly or a Rainbow a few cells wherever it goes.
2. If a swap can make a power-up now, and its reach is worth more than the
   best ordinary move, the bot makes it.
3. Otherwise it looks for a setup move, a swap after which the next move
   can make a power-up. It plays the one whose next power-up would reach
   the most, as long as that's at least two goal pieces more than the best
   ordinary move hits now, since setting up spends a move.

The planner evaluates a power-up using only its reach, which we can calculate with one function. A goal cell counts if the blast would cover it:

```rust
fn reach(special: Special, cell: (usize, usize),
         goals: &[(usize, usize)]) -> usize {
    let (r, c) = cell;
    let k = crate::game::BOMB_RADIUS;
    match special {
        Special::LineRow => goals.iter().filter(|g| g.0 == r).count(),
        Special::LineCol => goals.iter().filter(|g| g.1 == c).count(),
        Special::Bomb => goals.iter()
            .filter(|g| g.0.abs_diff(r) <= k && g.1.abs_diff(c) <= k)
            .count(),
        Special::Propeller | Special::Rainbow => 3.min(goals.len()),
        _ => 0,
    }
}
```

The setup step can't look at the real board after its move, because gems fall in from above and the game hasn't drawn them yet, and a player can't see those gems either. To handle this, the bot plays each candidate on a copy of the game whose random number generator has been reseeded from the bot's own stream. The refills that it sees are a guess, as a player's would be. We also have a test in the engine that checks that a setup move doesn't change when the real refills do.

@fig-bots-setup shows one game where the planner plays the sample island. On move ⟪s_move⟫ it can't make a useful power-up, so it plays a setup move. The next move makes a ⟪s_power⟫, and the move after fires it into the island, where it hits ⟪s_hits⟫ of the stones.

![The power-up planner on the sample island, three moves in a row. 1, the setup move, a swap (blue outlines) that makes no power-up. 2, the next swap, which the setup move made possible. 3, the power-up that swap made. 4, the board after it's fired, with the stones it hit outlined in orange. Letters mark power-ups: S is a Sprinkler, H a hose, B a Butterfly, and R a Rainbow. Simulated game.](../assets/bots-setup.png){#fig-bots-setup fig-alt="Four boards in a two by two grid, the same island level at four points in one game. Board 1 marks a swap of two gems with blue outlines. Board 2 marks a second swap next to the first. Board 3 shows a new power-up, marked with a letter, in the gems above the island. Board 4 shows the board after the power-up fired, with ⟪s_hits⟫ stones in the walled block outlined in orange and their hit counts lower."}

It took a few tries to get this right. I wrote the bots in this book with an AI coding assistant, which is also how most of the book was drafted. I described the behavior that I wanted, the assistant wrote the code against the engine, and we ran it and read the results. The first planner made power-ups whenever it could, and lost easy levels that it had won before. The second built them only when they were worth more than an ordinary move, but it didn't consider where they landed, and the island win rates didn't improve. The third version is the planner above, which values a power-up by what it reaches. Each version was a hypothesis about how players play, and we could test it in a few minutes on the same engine.

Across all the islands, the planner sets up ⟪p_isetup⟫ moves a game for the greedy bot and ⟪tp_isetup⟫ for the typical player, and plans ⟪tp_iplanned⟫ power-ups a game for the typical player. On the shipped levels it does far less, ⟪tp_bsetup⟫ setup moves a game, because most of their goals sit next to gems and an ordinary match reaches them. Even so, it moves the typical player's win rate there from ⟪t_bw⟫ to ⟪tp_bw⟫. The greedy bot barely changes on shipped levels, ⟪g_bw⟫ to ⟪p_bw⟫. The planner helps weak players the most, because a strong player finds good matches without it.

## Which Bot Is Right?

On islands, the typical player wins ⟪t_iw⟫ without the planner and ⟪tp_iw⟫ with it. Both of these results come from the same engine and the same player model, apart from one skill. This means that the simulator's difficulty for every island depends on an assumption about how many players set up power-ups, and how often.

It also makes a difference on ordinary levels. On the first ten levels, at their shipped limits, the planner moves the typical player's average win rate from ⟪ften_t⟫ to ⟪ften_tp⟫, and level ⟪ften_lv⟫ from ⟪ften_lv_t⟫ to ⟪ften_lv_tp⟫. We tuned these levels in @sec-tuning-difficulty with the bot that doesn't plan. If players do set up power-ups, then we added more moves than we needed to.

We ran into the same type of problem with boredom tolerance when we calibrated the simulator. If the data can't tell us the value of a setting, then it's a guess, and so is every prediction that depends on it. For this setting, we can use telemetry to make a better guess. A setup move is a swap that makes no match toward the goals but lets the next swap make a power-up, and the engine can find these moves in any replay. The planner's setting should match the share of players' moves that are setup moves, by level and by how long a player has played. We'll measure this using games played by people in @sec-bots-that-play-like-people.

## The Perfect Player

The search bot is the strongest one that we built. For every legal move, it plays ⟪rollouts⟫ short games of up to ⟪depth⟫ more moves on copies of the game, each reseeded so that it can't see the real refills, and it plays the move whose short games did best. It wins ⟪s_bw⟫ of the shipped levels and ⟪s_iw⟫ of the islands at the limit, and it needs a median of ⟪s_bm⟫ times the limit on shipped levels. It's also the slowest bot by far, because it plays ⟪rollouts⟫ games for every move that it considers.

The main loop is in `bot_play_search()`, also in `engine/core/src/bot.rs`. For each legal move, it adds up the results of the short games and keeps the move with the best average:

```rust
for m in &moves {
    let mut total = 0.0;
    for _ in 0..rollouts {
        let mut h = g.clone();
        h.reseed(((blind.next_u32() as u64) << 32)
            | blind.next_u32() as u64);
        if h.step(m).is_err() {
            continue;
        }
        let mut k = 0;
        while h.status == Status::InProgress && k < depth {
            let next = greedy_move(&h);
            let Some(n) = next else { break };
            if h.step(&n).is_err() {
                break;
            }
            k += 1;
        }
        total += match h.status {
            Status::Won => 1000.0 + h.moves_left as f64,
            Status::InProgress => -goal_work_left(&h),
            _ => -goal_work_left(&h) - 1000.0,
        };
    }
    let avg = total / rollouts.max(1) as f64;
    if avg > best.0 + 1e-9 {
        best = (avg, *m);
    }
}
```

The rest of each short game is played by the greedy bot. A win scores 1,000 plus the moves left over, and a game that isn't finished loses a point for each unit of goal work left, so the bot prefers a move that wins sooner, and then a move that gets closer to winning.

A bot that plays this well is a poor playtester. In *The Secret Science of Games*, John Hopson also separates being a good player from being a good playtester. The search bot's ranking of the shipped levels agrees with the typical player's at only ⟪s_rb⟫. King's early level bots used Monte Carlo tree search,[^c21-andelkovic] and later work there learned to play like players from their moves instead.[^c21-king-human]

There are still good uses for the search bot. If it can't win a level within the limit, then the level is very likely broken. It also plays well with no knowledge written in by hand, so it can show us which skills the hand-written bots are missing. On the islands, search wins ⟪s_iw⟫ at the limit and greedy + combos + planner wins ⟪b_iw⟫, so the two hand-built skills recover what search gains by looking ahead, at a small fraction of the cost.

## Frontier Methods

Most of the research on playtesting bots has focused on predicting players. Roohi and colleagues at Aalto University and Rovio combined deep reinforcement learning with Monte Carlo tree search and predicted pass and churn rates on *Angry Birds Dream Blast* levels better than either alone, and they used the agent's best runs as features.[^c21-roohi-2] King trained a network on players' moves in *Candy Crush Saga* and *Candy Crush Soda Saga* and used it to predict new levels' difficulty.[^c21-king-human-2] Both of these start from player data, which we'll do for Gem Garden in @sec-bots-that-play-like-people.

Language models can now write game-playing programs in addition to playing games. Kuang and colleagues had a model write a game-playing agent as code and improve it from execution traces. On Atari games it was competitive with deep reinforcement learning, with far less training.[^c21-kuang] The result is ordinary code that's fast and deterministic, which works well for a simulator. This is similar to how we built the bots in this chapter, except that I decided what to test. I'd recommend starting with a simple bot that has one or two hand-built skills, as long as it agrees with players, and moving to the heavier methods when a game has too many skills to write by hand.

::: {.callout-tip title="Try it on Gem Garden"}
Run the bot ladder on a smaller sample:

```
docker compose run --rm try 21
```

It plays every bot but the slow search bot on the 50 shipped levels and
the 40 islands, ⟪try_games⟫ games a level, in about ⟪try_minutes⟫ minutes.
It prints each bot's win rates and its rank agreement with the typical
player. With so few games the rank correlations are noisy, so compare bots
on the islands' win rates first. Then
change `HIT` in `engine/core/src/bot.rs`, the value the planner puts on
each goal piece a power-up reaches, rebuild the package, and see the win rates move.

:::

## Conclusion

Bots allow us to test a level before any player sees it, but the results depend on which skills the bot has, and a strong bot isn't necessarily a good playtester. On Gem Garden's shipped levels, every bot from greedy up wins nearly every game, so their win rates don't tell us anything. The bots that rank the levels most like the typical player are the ones that fail where it fails. On islands, the results depend on one skill, which is setting up power-ups where they'll reach the obstacles. Adding a planner that does this moves the typical player's island win rate from ⟪t_iw⟫ to ⟪tp_iw⟫.

To use a bot for playtesting, you need the game's real rules, which we get from having one shared engine. You also need a bot with the same skills that players have, used about as often as players use them, and the only way to find this out is to measure it. We'll do this in the next chapter.

[^c21-king]: "How King balances human and AI-powered design in Candy Crush Saga," Mobilegamer.biz, interview with Sahar Asadi (King). <!-- https://mobilegamer.biz/how-king-balances-human-and-ai-powered-design-in-candy-crush-saga/ -->
[^c21-kristensen]: Jeppe Theiss Kristensen, Arturo Valdivia, and Paolo Burelli (Tactile Games and IT University of Copenhagen), "Estimating Player Completion Rate in Mobile Puzzle Games Using Reinforcement Learning," IEEE Conference on Games, 2020. <!-- https://doi.org/10.1109/CoG47356.2020.9231581 ; https://arxiv.org/abs/2306.14626 -->
[^c21-roohi]: Shaghayegh Roohi, Christian Guckelsberger, Asko Relas, Henri Heiskanen, Jari Takatalo, and Perttu Hämäläinen (Aalto University and Rovio), "Predicting Game Difficulty and Engagement Using AI Players," CHI PLAY, 2021. <!-- https://doi.org/10.1145/3474658 ; https://arxiv.org/abs/2107.12061 -->
[^c21-andelkovic]: Alexander Andelkovic (King), "Using Artificial Intelligence to Test the Candy Crush Saga Game," STAR Canada, 2016. <!-- https://www.infoq.com/presentations/candy-crush-ai-test ; abstract: https://conferences.techwell.com/archives/starcanada-2016/speakers/alexander-andelkovic.html -->
[^c21-king-human]: Stefan Freyr Gudmundsson et al. (King), "Human-Like Playtesting with Deep Learning," IEEE Conference on Computational Intelligence and Games, 2018. <!-- https://doi.org/10.1109/CIG.2018.8490442 -->
[^c21-roohi-2]: Shaghayegh Roohi, Christian Guckelsberger, Asko Relas, Henri Heiskanen, Jari Takatalo, and Perttu Hämäläinen (Aalto University and Rovio), "Predicting Game Difficulty and Engagement Using AI Players," CHI PLAY, 2021. <!-- https://doi.org/10.1145/3474658 -->
[^c21-king-human-2]: Stefan Freyr Gudmundsson et al. (King), "Human-Like Playtesting with Deep Learning," IEEE Conference on Computational Intelligence and Games, 2018. <!-- https://doi.org/10.1109/CIG.2018.8490442 -->
[^c21-kuang]: Zhiyi Kuang, Ryan Rong, YuCheng Yuan, and Allen Nie, "Learning Game-Playing Agents with Generative Code Optimization," 2025. <!-- https://arxiv.org/abs/2508.19506 -->
