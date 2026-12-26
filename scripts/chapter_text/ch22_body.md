In the last chapter, we scored bots by how they ranked levels. We'll now look at whether a bot can play the way that people do, and score them move by move, against a person's replays. We'll start with my StarCraft bot, which learned from expert players and then competed against everyone else on a ladder. We'll then cover how studios and researchers have measured human-like play, and compare Gem Garden's bots with a playtest on the four islands and the first ten levels. We'll finish with an imitation model learned from the replays, and with what a simulator needs from a human-like bot.

⟪standin_callout⟫

My dissertation bot, EISBot, played StarCraft: Brood War. I built it over three papers, and each one was a step from predicting people toward playing like them. The first predicted which strategy an opponent was following from what the bot had seen, by mining replays of expert games.[^c22-mining] It recognized a strategy but didn't act on one. The second tracked enemy units after the fog of war hid them, and predicted where they had moved from where they were last seen. We learned its parameters from a corpus of expert replays.[^c22-particle] It was a light model that didn't need much training data, and it predicted where units would go, but not where a person would choose to send them.

The third paper combined these ideas, and it became the core of the dissertation. The bot used goal-driven autonomy, and predicted what its human opponent would have a few minutes ahead by retrieving similar cases from expert games. A second retrieval chose its own actions, based on what experts had done in similar situations. When what it saw was different from what it expected, it replanned.[^c22-lfd] We used human examples both to predict the opponent and to supply the plan.

Every model in those papers learned from professional replays and the top of the ladder, which is A-tier and up in StarCraft terms. An earlier version of the bot won 73% of its games against the game's built-in AI and outranked 48% of the human players on a competitive ladder.[^c22-gda] It learned from the best players, but played like someone in the middle of the ladder. In this chapter, we'll look at how to measure this type of gap.

## Predicting a Player Isn't Playing Like One

These three papers show three different things that you can learn from replays. Predicting a strategy tells you what a player is doing, and predicting positions tells you where a player's pieces are. Only the third one, choosing actions the way that experts did, results in a bot that can play. A model can be good at the first two and still play nothing like a person.

We ran into this in the last chapter too, where the search bot played almost perfectly and ranked levels worse than a random bot did. A bot can win, or rank levels well, while choosing moves that no person would choose. This matters any time that you use a bot to represent players for something other than a win rate. For example, you could be using it for hints and tutorials, for a level whose difficulty depends on one skill, or in a simulator that creates training data for other models.

The training data also matters. EISBot learned from experts, and experts aren't typical players. If you build a bot from the top of the skill range, then you'll get a model of the top of the skill range. This is similar to what we found when calibrating the simulator, where a setting that the data can't tell us about is still an assumption.

## How Others Measure Human-Like Play

Studios and researchers have measured human-like play in five main ways, ranging from fast and automatic to slow and judged by people.

The first is move matching, where a bot sees the position that a person saw, and we check whether it picks the same move. King's AI team trained a network on Candy Crush players' moves to predict the most human move in a position, and used it to playtest new levels.[^c22-king] The Maia chess engines took the same approach. Strong engines predicted people's moves poorly, and a model trained on human games did much better, with one version for each skill level.[^c22-maia] Maia's authors also looked at whether simple ways of weakening an engine move it closer to people or further from them.

The second approach compares decisions at several levels. Holmgård and colleagues compared agents with players' traces action by action, with an action agreement ratio. They also built "procedural personas" from designers' ideas of playing styles, and found that a few personas matched players about as well as clones learned from the traces.[^c22-personas] Ubisoft La Forge looked at the whole population. Its agents generate a range of playing styles that fits the spread of real players' summary statistics, from a small amount of player data.[^c22-ubisoft]

The third approach separates skill from style. EA scored its agents for game development on both, and defined the human-like region as the pairs of skill and style that real players reach. A strong agent can be outside of this region, with a style that no person has.[^c22-ea]

The fourth approach asks people. The BotPrize ran a Turing test for bots in Unreal Tournament 2004, where judges played against bots and people and rated how human each seemed.[^c22-botprize] In 2012 a bot from the University of Texas was judged more human than half of the people it played against.[^c22-ut2] Microsoft Research and Ninja Theory automated the judges. They trained a model to predict people's ratings of how human an agent's navigation looked, and found that high task success didn't make an agent look human.[^c22-ntt]

The fifth approach clones individual players and checks the outcomes. Pfau and colleagues trained models on the individual moves of 213 players in a game, then used the clones to balance it across several kinds of difficulty.[^c22-pfau]

For Gem Garden, the first two approaches are the best fit, because the game is turn based. We can check whether two moves are exactly the same, and the board gives every bot the same choices.

## A Playtest for the Bots

The playtest is ⟪games⟫ games by one person, me, and I'm "the person" in the figures below. I'm a casual but seasoned match-3 player, past level 1,500 in Royal Match, so I'm experienced but not advanced. I played the sample island from the last chapter ⟪sample_plays⟫ times, three more islands three times each, and levels 1 to 10 once each. The islands are built on levels 50, 24, 9, and 40, and each is one where the power-up planner helped the typical player. We save each game as a replay, which is the level's seed and every move. The replays are in the repository, so you can rerun every number below.

The engine can stop at any position in a replay and report what each bot would do there. `Game.move_options` lists every legal move with what the bots know about it. This includes what its first cascade does for the goals, whether it makes a power-up and how many goal cells that power-up would reach, and whether it sets up a power-up for the next move. It also gives the move that each planner would choose and the search bot's choice. It reads the game without changing it, so the replay continues exactly as played.

We use two measures from these positions. Move matching is the share of positions where a bot would have played the person's move. A bot that breaks ties at random gets partial credit when a tie includes the person's move, and bots that rank every move also get a top-three score. The second measure counts setup moves. A setup move makes no power-up and fires none, and the next move makes a power-up that reaches more goal cells than any that the position before allowed. We use the same detector to count setup moves in the bots' games, on the same levels and boards, so that everyone is measured the same way.

The detector works on two positions in a row. In this part of `setup_flags()`, `mine` is the move that was played, `nxt` is the move after it, and `before` is the best reach that was available at the first position:

```python
if mine["makes_power_up"] or mine["uses_power_up"]:
    continue
nxt = b["opts"][b["at"]]
if not nxt["makes_power_up"] or nxt["reach"] == 0:
    continue
before = max([o["reach"] for o in a["opts"]
              if o["makes_power_up"]] or [0])
if nxt["reach"] > before:
    flags[t] = True
```

The last condition is there so that we don't count a player who passed up a power-up that was already available. The next move only counts if it made a better one than the player could have made right away.

One person is a small sample, and a seasoned player isn't a typical one. My replays can show which bots play like a seasoned player, but they can't show how often typical players set up power-ups. EISBot had the same limitation, since its expert replays didn't say much about most of the players on the ladder.

We can compare win rates to see how far I am from a typical player. On the islands, I won ⟪isl_person_win_n⟫ of ⟪isl_games⟫ games, or ⟪isl_person_win⟫. On the same boards the greedy bot won ⟪isl_greedy_win⟫ and the planner ⟪isl_planner_win⟫, while the typical player won ⟪isl_typical_win⟫, or ⟪isl_tp_win⟫ with the planner. I also won ⟪ften_person_win_n⟫ of levels 1 to 10, where the typical player wins ⟪ften_typical_win⟫. ⟪win_sentence⟫

## Which Bot Plays Like a Person?

@fig-humanlike-match shows how often each bot would have played my move, over ⟪positions⟫ positions. A random bot matches ⟪r_top1⟫ of them, which is what you'd expect from about ⟪avg_moves⟫ legal moves a position. The greedy bot, which plays the move that does the most for the goals right now, matches ⟪g_top1⟫, and my move is among its top three ⟪g_top3⟫ of the time. The typical player matches only ⟪t_top1⟫, because four of its five moves are random. This gives us an answer to the question that Maia's authors had about weakening an engine. Adding random moves lowers a bot's win rate, but it doesn't make its moves any more like a person's.

![How often each bot would have played the person's move, at every position of the playtest's replays. Dark bars count the bot's first choice; light bars count the person's move among the bot's top three, for bots that rank every move. ⟪standin_caption⟫](../assets/humanlike-match.png){#fig-humanlike-match fig-alt="Horizontal bar chart with a bar for each of eight bots: random ⟪r_top1⟫, the typical player ⟪t_top1⟫, greedy ⟪g_top1⟫ (⟪g_top3⟫ in its top three), greedy with combos ⟪c_top1⟫, greedy with the planner ⟪p_top1⟫, greedy with combos and the planner ⟪b_top1⟫, search ⟪s_top1⟫ (⟪s_top3⟫ in its top three), and the imitation model ⟪i_top1⟫ (⟪i_top3⟫ in its top three)."}

Adding a planner ⟪planner_effect⟫ the greedy bot's match rate. With the power-up planner it matches ⟪p_top1⟫, and with the combo planner ⟪c_top1⟫. A planner helps only at the positions where I also planned, and loses matches where I took the plain move instead. The search bot, which was the strongest player in the last chapter, matches ⟪s_top1⟫. ⟪search_sentence⟫

## Where the Person and the Bot Disagree

Move matching tells us how often a bot agrees with me, but it doesn't tell us what I did instead. At ⟪dis_n⟫ of the ⟪positions⟫ positions, ⟪dis_pct⟫, my move wasn't one of the greedy bot's best moves. @tbl-humanlike-disagree sorts these positions by what my move did, and counts where greedy's best move would have fired a power-up.

The largest difference is in how we use power-ups. Greedy's best move fired or combined power-ups at ⟪dis_g_fire⟫ of these positions, because firing a power-up right away usually does the most for the goals in the first cascade. At ⟪dis_kept⟫ of them, I made a plain match or another power-up instead, and left the power-ups on the board. At ⟪dis_ff⟫ more, I fired a different power-up from greedy's. Keeping a power-up for later can be part of a plan, and the greedy bot doesn't plan. ⟪rainbow_sentence⟫ I also set up a power-up at ⟪dis_setup⟫ of these positions, which greedy only does by accident.

⟪dis_table⟫

@fig-humanlike-disagree shows one of these setup moves, from my ⟪ex_game⟫ game on ⟪ex_level⟫. Greedy's best move there was ⟪ex_greedy⟫. I swapped two gems that made no power-up, and the next swap made a power-up that reached ⟪ex_reach⟫ goal cells.

![One position where the person and the greedy bot split, from the playtest's replays. (1) The person's move is outlined in blue and greedy's best in orange. (2) The board after greedy's move. (3) The board after the person's setup move, with the next swap in blue. (4) The power-up that swap made, outlined in dashed orange. Power-ups are dark tiles with a letter: H, Garden Hose; S, Sprinkler; B, Butterfly; R, Rainbow. ⟪standin_caption⟫](../assets/humanlike-disagree.png){#fig-humanlike-disagree fig-pos="p" fig-alt="Four game boards in a two by two grid. The first marks two different moves on the same board, the person's in blue and the greedy bot's in orange. The second shows the board after the greedy bot's move. The third shows the board after the person's move, with the next swap marked. The fourth shows the power-up that swap made."}

## Setup Moves

@fig-humanlike-setup counts setup moves a game. On the islands, I made ⟪isl_person⟫ a game. The greedy bot makes ⟪isl_greedy⟫, all of them by luck, since it never plans one. With the planner it makes ⟪isl_planner⟫. On levels 1 to 10 everyone makes fewer, ⟪ften_person⟫ a game for me and ⟪ften_planner⟫ for the planner, because most of the goals sit next to gems.

![Setup moves a game on the playtest islands and on levels 1 to 10, counted by one detector for the person and for each bot on the same levels and boards. The greedy bot's setup moves are accidents; the planner's are deliberate. ⟪standin_caption⟫](../assets/humanlike-setup.png){#fig-humanlike-setup fig-alt="Grouped bar chart of setup moves a game. On the playtest islands the person makes ⟪isl_person⟫, greedy ⟪isl_greedy⟫, greedy with the planner ⟪isl_planner⟫, the typical player ⟪isl_typical⟫, and the typical player with the planner ⟪isl_tplanner⟫. On levels 1 to 10 the person makes ⟪ften_person⟫, greedy ⟪ften_greedy⟫, and greedy with the planner ⟪ften_planner⟫."}

In the last chapter, we had one setting that we couldn't determine, which was how often players set up power-ups. We found that it moves the typical player's island win rate from 8% to 15%. We can now make a first estimate. My setup moves on the islands are ⟪implied_pct⟫ of what the typical player makes with the planner on every move, so a planner setting near ⟪implied⟫ would match how I play. Over the eight plays of the sample island, I made ⟪learn_first⟫ setup moves a game in the first four and ⟪learn_second⟫ in the last four. ⟪learning_sentence⟫

The sample island's board also limited what I could do. With five gem colors and walls around the goals, there was often only one useful move, near the top of the board, and it didn't do much for the goals. ⟪island_moves_sentence⟫

This estimate comes from one seasoned player, who may set up more power-ups than most, so it's probably too high for the population. To get a better estimate, you'd want to use telemetry. We can find setup moves in any replay, so the share of setup moves by level and by how long a player has played is a statistic that we could add to the fit in @sec-calibrating-the-simulator, alongside the other twelve. Until then, every prediction about islands depends on this setting.

## Learning from Replays

The hand-written bots have a fixed definition of a good move, while an imitation model learns one from the replays. We'll use a conditional logit for Gem Garden, which is a softmax over the legal moves at each position. Each move has the same ⟪n_features⟫ features that the engine reports. These are how far its score falls below the best move's, its goal hits, whether it makes a power-up and what that reaches, its setup reach, whether it fires or combines power-ups, and whether it's a tap. The model learns one weight per feature, using the weights that make the person's moves most likely. This is a much smaller version of what we did with EISBot, which also chose moves based on what people did in similar situations.

The whole model is a dozen lines of NumPy in `code/ch22/humanlike.py`. Each position is a matrix with a row per legal move and a column per feature, and `k` marks the move that the person played:

```python
def fit_logit(X: list[np.ndarray], y: list[int], l2: float = 0.1,
              steps: int = 400) -> np.ndarray:
    """A conditional logit: one weight per feature, softmax over each
    position's legal moves, fit by gradient descent."""
    w = np.zeros(X[0].shape[1])
    lr = 0.5
    for _ in range(steps):
        grad = l2 * w
        for x, k in zip(X, y):
            u = x @ w
            p = np.exp(u - u.max())
            p /= p.sum()
            grad -= (x[k] - p @ x) / len(X)
        w -= lr * grad
    return w
```

For each position, the gradient is the features of the move that the person chose, minus the features that the model expected them to choose. This means that each step moves the weights toward what the person did. To score the model, we hold out one game at a time, fit on the rest, and check whether the held-out game's moves rank first, or in the top three:

```python
for i in range(len(data)):
    train = [d for j, g in enumerate(data) if j != i for d in g]
    if not train or not data[i]:
        continue
    w = fit_logit([d[0] for d in train], [d[1] for d in train])
    for x, k in data[i]:
        u = x @ w
        order = np.argsort(-u, kind="stable")
        hit1 += order[0] == k
        hit3 += k in order[:3]
        n += 1
```

It's important to hold out whole games instead of positions. Positions from the same game share a board and a plan, so a model would look better than it is if we scored it on positions from games that it trained on.

When we leave out one game at a time, the model matches ⟪i_top1⟫ of my moves, and ⟪i_top3⟫ are in its top three. ⟪imitation_sentence⟫ We can look at the weights to see what it learned. ⟪top_weight_sentence⟫ The weight on setup reach is ⟪w_setup⟫ against ⟪w_reach⟫ on the reach of a power-up made now.

This model is limited by its data. It learned one player's habits from ⟪games⟫ games, and it can only use the features that we gave it. If a player aims power-ups at the bottom rows, or saves them for the last few moves, then the model needs a feature for this. A studio would want to train on many players' replays, with a larger set of features. King's network learned from board images instead of hand-made features, from far more players.

## What a Simulator Needs from a Human-Like Bot

A simulator needs a population of bots that plays like its players, in the right proportions, and one bot that plays like one person isn't enough. Maia's authors handled this with one model per skill level. Gem Garden's simulator already varies skill. The playtest gives us a second setting to vary, which is how often a player sets up a power-up, and a way to measure it from replays.

I'd recommend splitting this work into two parts. The replays of a few people, like this playtest, can show you which kinds of moves the bots get wrong and which settings matter. You can then use telemetry from many players to set those values for the population. If you only do the first part, then you may end up with a bot that's a good model of one expert, and not of your players.

::: {.callout-note title="Move matching at scale"}
You can use this chapter's method with many more than one person and 27 games. Comparing a bot with a player at the same board is the most direct measure of player behavior in this book, because it looks at each decision instead of a win rate summed over many. If you're running playtests for a match-3 game in development, you could collect replays from dozens of players on the same levels, and use them to fit the setup setting, or an imitation model, for each kind of player. You could do the same at scale in a soft launch. A replay is only the level's seed and the moves, a few kilobytes as text, so the game could save one for a sample of attempts from thousands of players. The bots' settings would then come from how players move, in addition to how often they win.

There are two things to remember from earlier chapters. Gem Garden keeps moves out of analytics events, so you'd want to keep sampled replays in a separate store instead of sending them with every attempt. A replay also plays back only on the rules that recorded it, so you'll need to save the rules version and the engine that recorded it. Like any telemetry about how a person plays, the replays fall under the consent and retention rules in @sec-governance-lineage-quality-and-privacy.
:::

Replays can also record timing. Gem Garden's replays now include how long the player took over each move, counted from the moment that the board settled, though I played this playtest's games before we added this. A long pause usually means that the player had to think about the position. This would give us another signal of difficulty in addition to win rates, and another way to compare bots with people, at the positions where people slow down.

## Frontier Methods

Reinforcement learning trains a bot by reward, usually for winning, and the result plays well without playing like anyone. Researchers have handled this by also rewarding human-likeness, or by starting from imitation and then fine-tuning. AlphaStar learned first from human replays and then by self-play. Maia's later version models every skill level in one network, and how a player improves.[^c22-maia2] For match-3 games, language models have been tried as playtesters, which we covered in @sec-simulating-players. They play from a description of the board, and you can score their moves the same way as any bot's.

There's also newer work on automated judges of human-likeness. The Navigation Turing Test learned to predict people's ratings, and its data and code are open.[^c22-ntt-2] For a game like Gem Garden, a simple imitation model with a few good features, scored by move matching, is enough. I'd consider the heavier methods when moves are continuous, like movement in a 3D game, or when there are too many features to write down.

::: {.callout-tip title="Try it on Gem Garden"}
Compare the bots with a playtest:

```
docker compose run --rm try 22
```

It reads the replays in `playtest/ch22/`, or uses stand-in replays if
there are none. It prints each bot's move matching, the imitation model's,
and setup moves a game, in about ⟪try_minutes⟫ minutes. To compare the
bots with yourself, play the playtest islands, levels 51 to 54 in the
level menu, online at <https://bgweber.github.io/GameDataBook/play/?dev> or
locally with `docker compose up --build`, and save each game with the
"Download replay" button on its results card. Put the
files in `playtest/ch22/` and run it again.

:::

## Conclusion

A bot that wins, or ranks levels well, can still play nothing like a person, and we can measure this by matching moves on replays. On Gem Garden's playtest, the best hand-written bot matches ⟪best_top1⟫ of my moves. The typical player, which adds random moves, matches only ⟪t_top1⟫, and an imitation model learned from the replays matches ⟪i_top1⟫. We also used the replays to estimate how often a player sets up a power-up, though an estimate from one experienced player is likely an upper bound for the population.

EISBot learned from the best players and then had to compete against everyone else on the ladder. We now have a way to measure this type of gap for Gem Garden's bots. Next, we'll use the bots as playtesters for generated levels.

[^c22-mining]: Ben G. Weber and Michael Mateas (UC Santa Cruz), "A Data Mining Approach to Strategy Prediction," IEEE Symposium on Computational Intelligence and Games, 2009. <!-- https://expressiveintelligence.github.io/papers/cig_2009.pdf ; doi 10.1109/CIG.2009.5286483 -->
[^c22-particle]: Ben G. Weber, Michael Mateas, and Arnav Jhala (UC Santa Cruz), "A Particle Model for State Estimation in Real-Time Strategy Games," AIIDE, 2011. <!-- https://doi.org/10.1609/aiide.v7i1.12424 -->
[^c22-lfd]: Ben G. Weber, Michael Mateas, and Arnav Jhala (UC Santa Cruz), "Learning from Demonstration for Goal-Driven Autonomy," AAAI, 2012. <!-- https://doi.org/10.1609/aaai.v26i1.8311 -->
[^c22-gda]: Ben G. Weber, Michael Mateas, and Arnav Jhala (UC Santa Cruz), "Applying Goal-Driven Autonomy to StarCraft," AIIDE, 2010. <!-- https://doi.org/10.1609/aiide.v6i1.12401 -->
[^c22-king]: Stefan Freyr Gudmundsson et al. (King), "Human-Like Playtesting with Deep Learning," IEEE Conference on Computational Intelligence and Games, 2018. <!-- https://doi.org/10.1109/CIG.2018.8490442 -->
[^c22-maia]: Reid McIlroy-Young, Siddhartha Sen, Jon Kleinberg, and Ashton Anderson (University of Toronto, Microsoft Research, and Cornell), "Aligning Superhuman AI with Human Behavior: Chess as a Model System," KDD, 2020. <!-- https://arxiv.org/abs/2006.01855 -->
[^c22-personas]: Christoffer Holmgård, Antonios Liapis, Julian Togelius, and Georgios N. Yannakakis (IT University of Copenhagen), "Evolving Models of Player Decision Making: Personas versus Clones," Entertainment Computing, 2016. <!-- https://antoniosliapis.com/papers/evolving_models_of_player_decision_making.pdf -->
[^c22-ubisoft]: Pierre Le Pelletier de Woillemont, Rémi Labory, and Vincent Corruble (Ubisoft La Forge and Sorbonne Université), "Automated Play-Testing through RL Based Human-Like Play-Styles Generation," AIIDE, 2022. <!-- https://arxiv.org/abs/2211.17188 -->
[^c22-ea]: Yunqi Zhao, Igor Borovikov, Fernando de Mesentier Silva, Ahmad Beirami, et al. (Electronic Arts), "Winning Is Not Everything: Enhancing Game Development with Intelligent Agents," IEEE Transactions on Games, 2020. <!-- https://arxiv.org/abs/1903.10545 -->
[^c22-botprize]: Philip Hingston (Edith Cowan University), "A Turing Test for Computer Game Bots," IEEE Transactions on Computational Intelligence and AI in Games, 2009. <!-- https://ieeexplore.ieee.org/document/5247069 -->
[^c22-ut2]: University of Texas at Austin, "Artificially Intelligent Game Bots Pass the Turing Test on Turing's Centenary," 2012. <!-- https://news.utexas.edu/2012/09/26/artificially-intelligent-game-bots-pass-the-turing-test-on-turings-centenary/ -->
[^c22-ntt]: Sam Devlin, Raluca Georgescu, Ida Momennejad, et al. (Microsoft Research and Ninja Theory), "Navigation Turing Test (NTT): Learning to Evaluate Human-Like Navigation," ICML, 2021. <!-- https://arxiv.org/abs/2105.09637 -->
[^c22-pfau]: Johannes Pfau, Antonios Liapis, Georgios N. Yannakakis, and Rainer Malaka, "Dungeons & Replicants II: Automated Game Balancing Across Multiple Difficulty Dimensions via Deep Player Behavior Modeling," IEEE Transactions on Games, 2023. <!-- https://doi.org/10.1109/TG.2022.3167728 -->
[^c22-maia2]: Zhenwei Tang, Difan Jiao, Reid McIlroy-Young, et al. (University of Toronto and Harvard), "Maia-2: A Unified Model for Human-AI Alignment in Chess," 2024. <!-- https://arxiv.org/abs/2409.20553 -->
[^c22-ntt-2]: Sam Devlin, Raluca Georgescu, Ida Momennejad, et al. (Microsoft Research and Ninja Theory), "Navigation Turing Test (NTT): Learning to Evaluate Human-Like Navigation," ICML, 2021. <!-- https://github.com/microsoft/NTT -->
