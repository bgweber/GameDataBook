This book began with an AI that played a game. EISBot learned StarCraft strategies from thousands of expert replays and combined them with tactics I wrote by hand. The book ends with AI that builds a game, or at least part of one. This epilogue puts every part of the book to work one last time, to make ⟪passed⟫ new levels for Gem Garden. Then it looks at what that loop can and can't do, where the field is heading, and what to do with the repository next.

## Fifteen New Levels

The request was simple to state. Gem Garden needed ⟪medium_n⟫ Medium levels and ⟪hard_n⟫ Hard ones, numbered ⟪first⟫ to ⟪last⟫, after the four playtest islands from @sec-bots-that-play-like-people. A player like me should win about ⟪medium_target⟫ of attempts on a Medium level and ⟪hard_target⟫ on a Hard one. Each level should feel different from the others, not like another random board.

Every step came from a chapter of this book:

1. **A brief for each level.** Each level started as one design idea, such as a ring of moss, a cabin built of logs, or hummingbirds caged by vines and planter boxes. Distinct ideas are what make levels feel different, more than random layouts do.
2. **A language model wrote the levels.** Claude, the model that helped draft this book, wrote each level from its brief, in the format and with the rules from @sec-generating-levels. None came from ProMP or the engine's generator.
3. **The design loop's checks.** Each level had to load in the engine, be mirrored, and keep half its cells playable. It needed a goal for every piece on the board, and it had to differ by at least a quarter of its cells from every shipped level, island, and other new level (@sec-generating-levels). No two levels in a tier could share the same mix of mechanics and goals. And the greedy bot from @sec-playtesting-with-bots had to finish it with no move limit.
4. **A playtesting bot set to my level of play.** I won ⟪author_won⟫ of my ⟪author_games⟫ playtest games in @sec-bots-that-play-like-people. The planner bot from @sec-playtesting-with-bots, set to skill ⟪skill⟫, wins ⟪bot_cal⟫ of the same levels on the same seeds. That one number is all the bot takes from my play. It doesn't try to predict my moves.
5. **Tuning the move limit.** The playtesting bot played each level ⟪games⟫ times with no limit. It doesn't look at the moves left, so those games give its win rate at every limit, the method from @sec-tuning-difficulty. The limit closest to the tier's target shipped, if it came within 3 points.

All ⟪passed⟫ levels passed every check. The tables below list them.

*Simulated data: ⟪games⟫ playtesting-bot games a level, and 64 typical-bot games at each limit.*

| Medium | Name | Moves | Playtesting bot | Typical player |
|---|---|---|---|---|
⟪medium_rows⟫

| Hard | Name | Moves | Playtesting bot | Typical player |
|---|---|---|---|---|
⟪hard_rows⟫


Most levels needed several rounds. The model's first drafts were far too easy, and the bot won most of them in 15 moves or fewer. Each failed check went back to the model with the numbers, and it revised the level: thicker moss, more obstacles, a fifth gem color, or a few more vines. Short levels caused a second problem. When a level takes only 15 moves, one more move can raise the win rate by 9 points, and the target falls between two limits. The fix was to make those levels longer, so each move counts for less. In all, the ⟪passed⟫ levels took ⟪revisions⟫ revisions, and every version and the reason for each change are in the repository.

```{=latex}
\par\noindent\begin{minipage}{\linewidth}
```

![](../assets/epilogue-levels.png){width="100%" fig-alt="⟪alt_levels⟫"}

*Six of the new levels, three Medium and three Hard, on their starting boards. Brown plates are logs and gray plates are stone, with the hits left. Gold and rust cells are one or two layers of moss, X marks vines, a dark flag is a hummingbird, a brown dot is an acorn, and a gray ring is a storm cloud.*

```{=latex}
\end{minipage}\par\medskip
```

The tables' last column is the one to notice. These levels are tuned for one player, and for a casual player they're hard. ⟪typical_sentence⟫ A studio would tune its levels for its own population instead, with the calibrated players from @sec-calibrating-the-simulator, as @sec-tuning-difficulty did. Tuning for one person is the right choice here only because the levels are a showcase.

The levels are in the game, after the islands, in every build. The figure shows six of them. I kept all ⟪passed⟫.

## What the Loop Can and Can't Do

The three ideas that the preface said would come back in almost every chapter all showed up in this one. The first was to keep one copy of every definition. Each level is one JSON file that the engine, the browser, the simulator, and the bots all read. The second was to expect to depend on systems you don't own. The language model is one of those, so nothing it wrote shipped without passing the same checks as any other level. The third was to check every result against the truth. Here, the truth is how people play, and a bot set to my win rate is still only a bot.

That's where the simulator ends. It can say whether a level is solvable, how many moves it takes, and how often a bot like me wins. It can't say whether a level is fun, or whether a mechanic feels the way the designer meant. Ian Schreiber and Brenda Romero's *Game Balance* treats those as design questions, and @sec-mixed-methods showed Halo 3's designers answering one in playtests. The simulator also can't teach anything social, such as guilds, leaderboards, and chat. Nor can it say how tastes change once real players arrive. The next step for these levels is people playing them.

The questions don't change much over a career, even as the tools do. Whether to build or buy came up with Sonamine at Sony Online Entertainment and with AlgoLift at Zynga. Whether a change worked came up with the holdout at SOE, with champion and challenger tests at Chartboost, and with the geo test in @sec-user-acquisition-and-attribution. Who owns the work came up at EA and at Twitch. The answers in this book use the tools available now, but the questions are the ones to keep.

## Where Game Data Is Heading

Three directions run through the frontier sections of this book. Read them as directions to watch, not as predictions.

- **Players as sequences.** Models that read a player's history as a sequence are replacing hand-built counts for churn, recommendations, and lifetime value. They range from player2vec to the two-tower models in @sec-recommendations-and-personalized-offers.
- **Agents across the stack.** Language models already write code and triage incidents (@sec-red-alerts). As this epilogue showed, they can design levels too. An agent can do more of that work safely on a stack like Gem Garden's, with contracts, lineage, and checks it can run.
- **Measurement with less identity.** App Tracking Transparency changed attribution (@sec-user-acquisition-and-attribution), and rules on virtual currencies and personalized pricing, such as the European Union's proposed Digital Fairness Act, keep tightening (@sec-economy-design). The methods that last are the ones that work with less data about each player.

Together, these point to smaller teams doing more. A handful of people with a shared platform and good tools can run a stack that once took dozens, which is the case @sec-building-a-great-data-team made for teams that own the whole path.

## Make It Yours

Gem Garden isn't a finished game. It's a sandbox, a safe place to break a pipeline, run an experiment, or try a model before real players or real revenue are at stake. Add a new obstacle to the engine and see which chapters' numbers move. Add a live ops event and measure it the way @sec-live-ops did. Write a level of your own, add a brief and a draft in `code/epilogue/llm/`, and run it through the checks in `code/epilogue/levels.py`. Or take the patterns to your own studio's stack, where the questions will be the same.

If you find a bug or have a better way to do something, open an issue or a pull request. And share what you learn. Much of what this book knows came from people who gave talks and wrote posts in the years when game analytics shared openly. The field gets better when that happens again.

::: {.callout-tip title="Try it on Gem Garden"}
Play the new levels in the browser:

```bash
docker compose up --build
```

Then open `http://localhost:8080/?level=⟪first⟫`, or pick any of levels ⟪first⟫ to ⟪last⟫ from the list. To check and tune them again from the drafts, which takes about ⟪try_minutes⟫ minutes:

```bash
docker compose run --rm try epilogue
```

*Status: runs today on the engine's bots. Tested with the tools image (Python 3.11).*

:::
