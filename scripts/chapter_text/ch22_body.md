This chapter asks whether a bot can play the way people do, and how to measure it. The bot ladder was scored by how it ranked levels. This chapter scores them move by move, against a person's replays. It starts with my StarCraft bot, which learned from expert players and then met everyone else on a ladder. Then it surveys how studios and researchers have measured human-like play, and runs Gem Garden's bots against a playtest on the four islands and the first ten levels. It ends with an imitation model learned from the replays and with what a simulator needs from a human-like bot.

⟪standin_callout⟫

My dissertation bot, EISBot, played StarCraft: Brood War. I built it over
three papers, and each one moved a step from predicting people toward
playing like them. The first predicted which strategy an opponent was
following from what the bot had seen, by mining replays of expert
games.[^c22-mining] It recognized a strategy but didn't act on one. The
second tracked enemy units after the fog of war hid them, and predicted
where they had moved from where they were last seen. Its parameters were
learned from a corpus of expert replays.[^c22-particle] It was a light
model with little training data. It predicted where units would go, which
isn't the same as where a person would send them.

The third paper tied the threads together, and it became the core of the
dissertation. The bot used goal-driven autonomy. It predicted what its
human opponent would have a few minutes ahead, by retrieving similar cases
from expert games. A second retrieval chose its own actions from what
experts had done in similar situations. When what it saw departed from
what it expected, it replanned.[^c22-lfd] Human examples did both jobs,
predicting the opponent and supplying the plan.

Every model in those papers learned from professional replays and the top
of the ladder. In StarCraft terms, that's A-tier and up. An earlier
version of the bot won 73% of its games against the game's built-in AI and
outranked 48% of the human players on a competitive ladder.[^c22-gda]
It learned from the best players and played in the middle of the pack.
That is the gap this chapter measures.

## Predicting a Player Isn't Playing Like One

EISBot's three papers are three different jobs. Predicting a strategy
says what a player is doing. Predicting positions says where a player's
pieces are. Choosing actions the way experts did is the only one that
plays. A model can be good at the first two and still play nothing like a
person, because predicting someone and being them are different tests.

Playtesting with bots ran into the same gap from the other side. Its
search bot played almost perfectly and ranked levels worse than a random
bot did. A bot can win, or rank levels well, while choosing moves no
person would choose. Those moves matter whenever a bot stands in for
players beyond a win rate. Examples are hints and tutorials, a level whose
difficulty rests on one skill, and a simulator whose players later models
learn from.

The training data matters as well. EISBot learned from experts, and
experts aren't typical players. A bot built from the top of the skill
range is a model of the top of the range. Calibration made the same point about the simulator's players. A setting that the
data can't pin down stays an assumption.

## How Others Measure Human-Like Play

Studios and researchers have measured human-like play in five main ways.
They run from fast and automatic to slow and judged by people.

The first is move matching. A bot sees the position a person saw, and the
question is whether it picks the same move. King's AI team trained a
network on Candy Crush players' moves to predict the most human move in a
position, and used it to playtest new levels.[^c22-king] The Maia chess
engines took the same approach and showed why it matters. Strong engines
predicted people's moves poorly, and a model trained on human games did
much better, with one version for each skill level.[^c22-maia] Maia's
authors also asked whether simple ways of weakening an engine move it
closer to people or further from them.

The second compares decisions at several levels. Holmgård and colleagues
compared agents with players' traces action by action, with an action
agreement ratio. They also built "procedural personas" from designers'
ideas of playing styles, and found that a few personas matched players
about as well as clones learned from the traces.[^c22-personas] Ubisoft
La Forge took a population view. Its agents generate a range of playing
styles that fits the spread of real players' summary statistics, from a
small amount of player data.[^c22-ubisoft]

The third separates skill from style. EA's agents for game development
were scored on both, with the human-like region as the pairs of skill and
style that real players reach. A strong agent can land outside it, with a
style no person has.[^c22-ea]

The fourth asks people. The BotPrize ran a Turing test for bots in
Unreal Tournament 2004, where judges played against bots and people and
rated how human each seemed.[^c22-botprize] In 2012 a bot from the
University of Texas was judged more human than half of the people it
played against.[^c22-ut2] Microsoft Research and Ninja Theory automated
the judges. They trained a model to predict people's ratings of how human
an agent's navigation looked, and found that high task success didn't make
an agent look human.[^c22-ntt]

The fifth clones individual players and checks the outcomes. Pfau and
colleagues trained models on the individual moves of 213 players in a
game, then used the clones to balance it across several kinds of
difficulty.[^c22-pfau]

Gem Garden is turn based, so the first two fit it best. A move can be
matched exactly, and the board gives every bot the same choices.

## A Playtest for the Bots

The playtest is ⟪games⟫ games by one person, me. I'm a casual but seasoned
match-3 player, past level 1,500 in Royal Match, experienced but not
advanced. The sample island from the bot ladder is played ⟪sample_plays⟫ times, three more islands three times each, and
levels 1 to 10 once each. The islands are built on levels 50, 24, 9, and
40, and each is one where the power-up planner helped the typical player.
Each game is saved as a replay, the level's seed and every move. The
replays are in the repository, so every number below can be rerun.

The engine can stop at any position in a replay and say what each bot
would do there. `Game.move_options` lists every legal move with what the
bots know about it. That covers what its first cascade does for the goals,
whether it makes a power-up and how many goal cells that power-up would
reach, and whether it sets up a power-up for the next move. It also gives
the move each planner would choose and the search bot's choice. It reads
the game without changing it, so the replay goes on exactly as played.

Two measures come from those positions. Move matching is the share of
positions where a bot would have played the person's move. A bot that
breaks ties at random gets partial credit when a tie includes the
person's move. Bots that rank every move also get a top-three score. The
second measure counts setup moves. A setup move makes no power-up and
fires none, and the next move makes a power-up that reaches more goal
cells than any the position before allowed. The same detector counts
setup moves in the bots' games, on the same levels and boards, so
everyone is measured the same way.

One person is a small sample, and a seasoned player isn't a typical one.
The replays are mine, so they can show which bots play like a seasoned
player. They can't show how often typical players set up
power-ups, just as EISBot's expert replays said little about
most ladder players.

Win rates show how far from typical. On the islands the person won
⟪isl_person_win_n⟫ of ⟪isl_games⟫ games, or ⟪isl_person_win⟫. On the same boards the greedy
bot won ⟪isl_greedy_win⟫ and the planner ⟪isl_planner_win⟫, while the typical player won
⟪isl_typical_win⟫, or ⟪isl_tp_win⟫ with the planner. The person also won ⟪ften_person_win_n⟫ of
levels 1 to 10, where the typical player wins ⟪ften_typical_win⟫. ⟪win_sentence⟫

## Which Bot Plays Like a Person?

@fig-humanlike-match shows how often each bot would have played the
person's move, over ⟪positions⟫ positions. A random bot matches ⟪r_top1⟫
of them, the share you'd expect from about ⟪avg_moves⟫ legal moves a
position. The greedy bot, which plays the move that does the most for the
goals right now, matches ⟪g_top1⟫, and the person's move is among its top
three ⟪g_top3⟫ of the time. The typical player matches only
⟪t_top1⟫, because four of its five moves are random. That's Maia's
question answered on Gem Garden. Weakening a bot with random moves lowers its win rate, but it
doesn't make its moves any more like a person's.

![How often each bot would have played the person's move, at every position of the playtest's replays. Dark bars count the bot's first choice; light bars count the person's move among the bot's top three, for bots that rank every move. ⟪standin_caption⟫](../assets/humanlike-match.png){#fig-humanlike-match fig-alt="Horizontal bar chart with a bar for each of eight bots: random ⟪r_top1⟫, the typical player ⟪t_top1⟫, greedy ⟪g_top1⟫ (⟪g_top3⟫ in its top three), greedy with combos ⟪c_top1⟫, greedy with the planner ⟪p_top1⟫, greedy with combos and the planner ⟪b_top1⟫, search ⟪s_top1⟫ (⟪s_top3⟫ in its top three), and the imitation model ⟪i_top1⟫ (⟪i_top3⟫ in its top three)."}

The planners move the greedy bot ⟪planner_effect⟫. With the power-up
planner it matches ⟪p_top1⟫, and with the combo planner ⟪c_top1⟫. A planner
helps only at the positions where the person also planned, and costs
matches where the person took the plain move instead. The search bot, the strongest player on the ladder, matches ⟪s_top1⟫. ⟪search_sentence⟫

## Where the Person and the Bot Disagree

Move matching says how often a bot agrees with the person, but not what
the person did instead. At ⟪dis_n⟫ of the ⟪positions⟫ positions, ⟪dis_pct⟫, the
person's move wasn't one of the greedy bot's best moves.
@tbl-humanlike-disagree sorts those positions by what the person's move
did, and counts where greedy's best move would have fired a power-up.
The largest difference is in power-ups. Greedy's best move fired or
combined power-ups at ⟪dis_g_fire⟫ of these positions, because a power-up fired
now usually does the most for the goals in the first cascade. At ⟪dis_kept⟫ of
them the person made a plain match or another power-up instead, leaving
the power-ups on the board, and at ⟪dis_ff⟫ more fired a different power-up from
greedy's. Keeping a power-up for later can be a plan, like a setup move,
and the greedy bot doesn't plan. ⟪rainbow_sentence⟫ The person also set up
a power-up at ⟪dis_setup⟫ of these positions, which greedy does only by
accident.

⟪dis_table⟫

@fig-humanlike-disagree shows one of the setup moves, from the person's
⟪ex_game⟫ game on ⟪ex_level⟫. Greedy's best move there was ⟪ex_greedy⟫. The person
swapped two gems that made no power-up, and the next swap made a power-up
that reached ⟪ex_reach⟫ goal cells.

![One position where the person and the greedy bot split, from the playtest's replays. (1) The person's move is outlined in blue and greedy's best in orange. (2) The board after greedy's move. (3) The board after the person's setup move, with the next swap in blue. (4) The power-up that swap made, outlined in dashed orange. Power-ups are dark tiles with a letter: H, Garden Hose; S, Sprinkler; B, Butterfly; R, Rainbow. ⟪standin_caption⟫](../assets/humanlike-disagree.png){#fig-humanlike-disagree fig-pos="p" fig-alt="Four game boards in a two by two grid. The first marks two different moves on the same board, the person's in blue and the greedy bot's in orange. The second shows the board after the greedy bot's move. The third shows the board after the person's move, with the next swap marked. The fourth shows the power-up that swap made."}

## Setup Moves

@fig-humanlike-setup counts setup moves a game. On the islands, the person
makes ⟪isl_person⟫ a game. The greedy bot makes ⟪isl_greedy⟫, all of them
by luck, since it never plans one. With the planner it makes
⟪isl_planner⟫. On levels 1 to 10 everyone makes fewer, ⟪ften_person⟫ a
game for the person and ⟪ften_planner⟫ for the planner, because most of
their goals sit next to gems.

![Setup moves a game on the playtest islands and on levels 1 to 10, counted by one detector for the person and for each bot on the same levels and boards. The greedy bot's setup moves are accidents; the planner's are deliberate. ⟪standin_caption⟫](../assets/humanlike-setup.png){#fig-humanlike-setup fig-alt="Grouped bar chart of setup moves a game. On the playtest islands the person makes ⟪isl_person⟫, greedy ⟪isl_greedy⟫, greedy with the planner ⟪isl_planner⟫, the typical player ⟪isl_typical⟫, and the typical player with the planner ⟪isl_tplanner⟫. On levels 1 to 10 the person makes ⟪ften_person⟫, greedy ⟪ften_greedy⟫, and greedy with the planner ⟪ften_planner⟫."}

The bot ladder left one setting open, how often players set up power-ups,
and showed that it moves the typical player's island win rate from 8% to
15%. The playtest gives a first reading. The person's setup moves on the
islands are ⟪implied_pct⟫ of what the typical player makes with the
planner on every move, so a planner setting near ⟪implied⟫ would match
this player. Over the eight plays of the sample island, the person made
⟪learn_first⟫ setup moves a game in the first four and ⟪learn_second⟫ in
the last four. ⟪learning_sentence⟫

The sample island's board also limited what I could do. With five gem
colors and walls around the goals, it often left me one useful move, near
the top of the board, where it did little for the goals. ⟪island_moves_sentence⟫

That reading comes from one seasoned player, who may set up more than
most, so it's a high estimate of the setting rather than the population's. The way to pin it down for a
population is telemetry. A setup move can be found in any replay, so the
share of setup moves by level and by how long a player has played is a
statistic @sec-calibrating-the-simulator could fit, like the other twelve.
Until then, every prediction about islands rests on this setting.

## Learning from Replays

The hand-written bots have one fixed idea of a good move. An imitation
model learns one from the replays. Gem Garden's is a conditional logit, a
softmax over the legal moves at each position. Each move has the same
⟪n_features⟫ features the engine reports. They are how far its score falls
below the best move's, its goal hits, whether it makes a power-up and what
that reaches, its setup reach, whether it fires or combines power-ups, and
whether it's a tap. The model learns one weight per feature, the weights
that make the person's moves most likely. It's EISBot's idea in a small
form, choosing moves from what a person did in similar situations.

The whole model is a dozen lines of NumPy in `code/ch22/humanlike.py`.
Each position is a matrix with a row per legal move and a column per
feature, and `k` marks the move the person played:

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

The gradient has a plain reading. For each position, it's the features of
the move the person chose minus the features the model expected them to
choose, so each step moves the weights toward what the person actually
did. The scoring holds out one game at a time, fits on the rest, and
checks whether the held-out game's moves rank first, or in the top three:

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

Holding out whole games, not positions, matters. Positions from the same
game share a board and a plan, so a model scored on positions from games
it trained on would look better than it is.

Scored by leaving out one game at a time, the model matches ⟪i_top1⟫ of
the person's moves, and ⟪i_top3⟫ are in its top three. ⟪imitation_sentence⟫
Its weights say what it learned. ⟪top_weight_sentence⟫ The
weight on setup reach is ⟪w_setup⟫ against ⟪w_reach⟫ on the reach of a
power-up made now.

The model has the limits of its data. It learned one player's habits from
⟪games⟫ games, and it can only weigh the features it was given. A player
who aims power-ups at the bottom rows, or saves them for the last few
moves, needs a feature that says so. A model learned from many players'
replays, with features that can say more, is the version a studio would
build. King's network learned from board images instead of hand-made
features, from far more players.

## What a Simulator Needs from a Human-Like Bot

A simulator doesn't need a bot that plays like one person. It needs a
population of bots that plays like its players, in the proportions they
play. Maia's answer was one model per skill level. Gem Garden's simulator
already varies skill. What the playtest adds is a second setting that
varies, how often a player sets up a power-up, and a way to measure it
from replays.

So the work splits in two. The replays of a few people, like this
playtest, show which kinds of moves the bots get wrong and which settings
matter. Telemetry from many players fixes those settings for the
population. Neither replaces the other. A bot that matches one
expert well is a model of an expert, not of the player base.

::: {.callout-note title="Move matching at scale"}
Nothing in this chapter's method depends on one person and 27 games.
Comparing a bot with a player at the same board is the most direct
measure of player behavior the book has, because it judges each decision
rather than a win rate summed over many. A match-3 game in development
that runs real playtests could collect replays from dozens of players on
the same levels. From those it could fit the setup setting, or an
imitation model, for each kind of player. A soft launch could do the same
at scale. A replay is only the level's seed and the moves, a few kilobytes
as text, so the game could save one for a sample of attempts from
thousands of players. The bots' settings would then come from how
players move, not only from how often they win.

Two things from earlier chapters carry over. Gem Garden keeps moves out of analytics events, so sampled replays are a store of their
own, sized and sampled on purpose rather than sent with every attempt. A
replay also plays back only on the rules that recorded it, so the replays
need the rules version and the engine that recorded them. Like any telemetry
about how a person plays, the replays fall under the consent and
retention rules of @sec-governance-lineage-quality-and-privacy.
:::

Replays can carry more than moves. This playtest's replays record each
move but not when it was made. Gem Garden's replays also record how long
the player took over each move, counted from the moment the board settled,
though this playtest's games were saved before that was added. A long pause
marks a position the player had to think about. Pauses give a second
signal of difficulty beside win rates, and a second way to compare bots
with people, at the positions where people slow down.

## Frontier Methods

Reinforcement learning trains a bot by reward, usually for winning, and
the result plays well without playing like anyone. The fix in research is
to reward human-likeness as well, or to start from imitation and fine-tune.
AlphaStar learned first from human replays and then by self-play. Maia's later version models every
skill level in one network and how a player improves.[^c22-maia2] For
match-3 games, language models have been tried as playtesters, as
@sec-simulating-players describes. They play from a description of the
board, and their moves can be scored the same way as any bot's.

Automated judges of human-likeness are the newest direction. The
Navigation Turing Test learned to predict people's ratings, and its data
and code are open.[^c22-ntt-2] A simple imitation model on a few good
features, scored by move matching, is enough for a game like Gem Garden.
The heavier methods earn their cost when moves are continuous, like
movement in a 3D game, or when there are too many features to write down.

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

A bot that wins, or ranks levels well, can still play nothing like a
person, and move matching on replays measures the difference. On Gem
Garden's playtest, the best hand-written bot matches ⟪best_top1⟫ of the
person's moves. A random weakening, the typical player's, matches only
⟪t_top1⟫. An imitation model learned from the replays matches ⟪i_top1⟫.
The setting the bot ladder left open, how often a player sets up a power-up,
can now be read from replays, though one expert gives an upper bound and
not a population's rate.

EISBot learned from the best players and met everyone else on the ladder.
Gem Garden's bots now have a measure for that gap. The next chapter puts
them to work as playtesters for generated levels.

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
