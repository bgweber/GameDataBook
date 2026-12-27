I started this book with EISBot, an AI that learned StarCraft strategies from thousands of expert replays and combined them with tactics that I wrote by hand. I'll end it with AI that builds part of a game.  In this epilogue, we'll use the tools from the book to make ⟪passed⟫ new levels for Gem Garden. We'll then look at what this process can and can't do, where the field is heading, and what you can do with the repository next.

## Fifteen New Levels

For this project, I wanted to add ⟪medium_n⟫ Medium levels and ⟪hard_n⟫ Hard ones to Gem Garden, numbered ⟪first⟫ to ⟪last⟫, after the four playtest islands from @sec-bots-that-play-like-people. A player like me should win about ⟪medium_target⟫ of attempts on a Medium level and ⟪hard_target⟫ on a Hard one. Each level should also feel different from the others.

We've covered all of the steps in earlier chapters:

1. **A brief for each level.** Each level started as one design idea, such as a ring of moss, a cabin built of logs, or hummingbirds caged by vines and planter boxes. This does more to make the levels feel different than using random layouts.
2. **A language model wrote the levels.** Claude, the model that helped draft this book, wrote each level from its brief, in the format and with the rules from @sec-generating-levels. None came from ProMP or the engine's generator.
3. **The design loop's checks.** Each level had to load in the engine, be mirrored, and keep half its cells playable. It needed a goal for every piece on the board, and it had to differ by at least a quarter of its cells from every shipped level, island, and other new level (@sec-generating-levels). No two levels in a tier could share the same mix of mechanics and goals. The greedy bot from @sec-playtesting-with-bots also had to finish it with no move limit.
4. **A playtesting bot set to my level of play.** I won ⟪author_won⟫ of my ⟪author_games⟫ playtest games in @sec-bots-that-play-like-people. The planner bot from @sec-playtesting-with-bots, set to skill ⟪skill⟫, wins ⟪bot_cal⟫ of the same levels on the same seeds. This is the only thing that the bot uses from my play, and it doesn't try to predict my moves.
5. **Tuning the move limit.** The playtesting bot played each level ⟪games⟫ times with no limit. It doesn't look at the moves left, so we can use those games to get its win rate at every limit, which is the method from @sec-tuning-difficulty. We shipped the limit closest to the tier's target, if it came within 3 points.

All ⟪passed⟫ levels passed every check. The tables below list them.

*Simulated data: ⟪games⟫ playtesting-bot games a level, and 64 typical-bot games at each limit.*

| Medium | Name | Moves | Playtesting bot | Typical player |
|---|---|---|---|---|
⟪medium_rows⟫

| Hard | Name | Moves | Playtesting bot | Typical player |
|---|---|---|---|---|
⟪hard_rows⟫


You can play all of these levels in the game, after the islands. The figure below shows six of them, and I kept all ⟪passed⟫.

```{=latex}
\par\noindent\begin{minipage}{\linewidth}
```

![](../assets/epilogue-levels.png){width="100%" fig-alt="⟪alt_levels⟫"}

*Six of the new levels, three Medium and three Hard, on their starting boards. Brown plates are logs and gray plates are stone, with the hits left. Gold and rust cells are one or two layers of moss, X marks vines, a dark flag is a hummingbird, a brown dot is an acorn, and a gray ring is a storm cloud.*

```{=latex}
\end{minipage}\par\medskip
```

Most levels needed several rounds. The model's first drafts were far too easy, and the bot won most of them in 15 moves or fewer. When a level failed a check, we sent it back to the model with the numbers, and it revised the level with thicker moss, more obstacles, a fifth gem color, or a few more vines.

We also ran into a problem with short levels. When a level takes only 15 moves, one more move can raise the win rate by 9 points, and the target falls between two limits. To fix this, we made those levels longer, so that each move makes less of a difference. In all, the ⟪passed⟫ levels took ⟪revisions⟫ revisions, and every version and the reason for each change are in the repository.

The last column in the tables shows that these levels are hard for a casual player, because we tuned them for one player. ⟪typical_sentence⟫ A studio would tune its levels for its own population instead, using the calibrated players from @sec-calibrating-the-simulator and the approach from @sec-tuning-difficulty. I only tuned for one person here because the levels are a showcase.

## What the Loop Can and Can't Do

In the preface, I mentioned three ideas that come back in almost every chapter, and we used all of them here. The first is to keep one copy of every definition. Each level is one JSON file that the engine, the browser, the simulator, and the bots all read. The second is to expect to depend on systems that you don't own. The language model is one of these, so nothing that it wrote shipped without passing the same checks as any other level. The third is to check every result against the truth. In this case, the truth is how people play, and a bot set to my win rate is only an estimate of this.

There are also limits to what we can learn from a simulator. It can tell us whether a level is solvable, how many moves it takes, and how often a bot like me wins. It can't tell us whether a level is fun, or whether a mechanic feels the way that the designer meant. Ian Schreiber and Brenda Romero's *Game Balance* treats those as design questions, and we saw Halo 3's designers answer one using playtests in @sec-mixed-methods. We also can't use the simulator to learn about social features, such as guilds, leaderboards, and chat, or about how tastes change once real players arrive. The next step for these levels is to have people play them. 

The tools for this work have changed a lot over my career, but I've run into the same questions many times, no matter where I worked. We had to decide whether to build or buy with Sonamine at Sony Online Entertainment and with AlgoLift at Zynga. We had to find out whether a change worked with the holdout at SOE, with champion and challenger tests at Chartboost, and with the geo test in @sec-user-acquisition-and-attribution. We also had to decide who owned the work at EA and at Twitch. 

## Where Game Data Is Heading

There are three directions that came up many times in the frontier sections of this book, and I'd recommend keeping an eye on them:

- **Players as sequences.** Models that read a player's history as a sequence are replacing hand-built counts for churn, recommendations, and lifetime value. They range from player2vec to the two-tower models in @sec-recommendations-and-personalized-offers.
- **Agents across the stack.** Language models already write code and triage incidents (@sec-red-alerts), and in this epilogue we used one to design levels. An agent can do more of this work safely on a stack like Gem Garden's, with contracts, lineage, and checks that it can run.
- **Measurement with less identity.** App Tracking Transparency changed attribution (@sec-user-acquisition-and-attribution), and rules on virtual currencies and personalized pricing, such as the European Union's proposed Digital Fairness Act, keep tightening (@sec-economy-design). I'd recommend investing in methods that work with less data about each player.

I think that these directions will allow smaller teams to do more, especially when a team owns the whole process, as we covered in @sec-building-a-great-data-team.

## Make It Yours

Gem Garden is a sandbox, where you can break a pipeline, run an experiment, or try a model without affecting real players or real revenue. You can add a new obstacle to the engine and see which chapters' numbers change, or add a live ops event and measure it using the methods in @sec-live-ops. You can write a level of your own, add a brief and a draft in `code/epilogue/llm/`, and run it through the checks in `code/epilogue/levels.py`. 

If you find a bug or have a better way to do something, open an issue or a pull request, and I'd encourage you to share what you learn.

::: {.callout-tip title="Try it on Gem Garden"}
Play the new levels in the browser:

```bash
docker compose up --build
```

Then open `http://localhost:8080/?level=⟪first⟫`, or pick any of levels ⟪first⟫ to ⟪last⟫ from the list. To check and tune them again, which takes about ⟪try_minutes⟫ minutes:

```bash
docker compose run --rm try epilogue
```

:::
