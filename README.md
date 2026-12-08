# Playable Data

*Data Science for Games, from Simulated Players to Live Ops* (working title)

Source for a free, open-source book on data science for games, and its
companion code: a match-3 game you can play in a browser, a game server that
collects its telemetry, and a simulator of devices that install, play, pay
and churn. The simulator knows the truth behind every player and every
level, so every dashboard, model and experiment in the book can be checked
against it.

**Status:** early draft. The chapters are outlines with the sources each one
will draw on. See [OUTLINE.md](OUTLINE.md) for the plan.

## Building the book

The book is written in [Quarto](https://quarto.org) and builds three
editions from the same source:

- the free web edition (`quarto render --to html`), published to GitHub Pages
  on every push to `main`
- a 7" x 10" print PDF (`quarto render --to pdf`)
- a free EPUB (`quarto render --to epub`)

The PDF needs XeLaTeX and two system fonts, TeX Gyre Heros and DejaVu Sans
Mono. The body font, Crimson Text, ships in `fonts/`. The PDF and EPUB are
built by GitHub Actions on version tags and manual runs, and attached to the
release.

## Contents

### Part I: The Game and Its Players

1. **Data Science for Games.** What do data teams in games actually do, and how does the free-to-play business shape that work?
2. **A Match-3 Game from Scratch.** What is the smallest match-3 game that still produces realistic data and interesting design problems?
3. **Determinism, Headless Play and Replays.** How do you make sure the game in the browser and the game in the simulator behave exactly the same?
4. **Simulating Players.** How do you simulate a population of devices that install, play, pay and churn like real players, and what do you get from knowing the truth?

### Part II: Instrumentation and the Analytics Pipeline

5. **Telemetry Design.** Which events should a game send, and how should they be structured so they are still useful years later?
6. **Identity.** Who is a player, when most players never log in and devices, reinstalls and browsers keep splitting them into new IDs?
7. **The Game Server.** What does a game backend need to provide for analytics, experiments and live ops?
8. **The Lake.** How do raw events become tables that analysts and models can trust?
9. **Core Metrics and the Dashboard.** How do you define a game's core metrics once, so every report, notebook and alert agrees?
10. **Governance: Lineage, Quality and Privacy.** How do you know where a number came from, whether it's right, and whether you're allowed to keep the data behind it?
11. **The Same Pipeline at Scale.** What changes when the same pipeline has to handle billions of events a day?

### Part III: Understanding Players, Quantitative and Qualitative

12. **Funnels and the First-Time User Experience.** Where do new players drop off, and how do you find out?
13. **Mixed Methods.** What can't telemetry tell you, and how do qualitative research and data work together?
14. **Retention and Churn.** Why do players leave, and which parts of the game keep them?
15. **Segmentation and Anomaly Detection.** Who are your players, and which of them aren't playing fair?
16. **Player Features at Portfolio Scale.** How do you build models for many games without hand-engineering features for each one?

### Part IV: Designing the Game with Data

17. **Measuring Difficulty.** How hard is each level, for which players, and how do you tell difficulty from fun?
18. **Tuning Difficulty.** What win rate keeps players playing, and how do you find out without fooling yourself?
19. **Playtesting Bots I.** Can a bot tell you how hard a level is before any player sees it?
20. **Playtesting Bots II.** How do you make bots that play like people?
21. **Generating Levels.** Can you generate levels that hit a target difficulty curve, and check them without human playtesters?
22. **Calibrating the Simulator.** How do you fit a player model to real behavior, and how do you know when it's good enough?
23. **Economy Design.** How do coins, lives and boosters flow through the game, and what breaks when they don't balance?

### Part V: Monetization and Growth

24. **Experiments.** How do you run A/B tests on a game when revenue is driven by a handful of players?
25. **Propensity and Uplift.** Should you target the players most likely to buy, or the players most likely to be persuaded?
26. **Recommendations and Personalized Offers.** Which offer should each player see in the store?
27. **Predicting LTV.** How much is a new player worth, and how early can you tell?
28. **User Acquisition and Attribution.** Which channels bring players worth more than they cost?

### Part VI: Running a Live Game

29. **Live Ops.** How do you run events, sales and content updates, and know what they did?
30. **Red Alerts.** DAU just dropped. Is it real, where is it, and what caused it?
31. **Running the Analytics Function.** How do analytics teams turn findings into changes in the game?

**Appendices:** Glossary, Further Reading.

## License

The text and figures are licensed under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The
code is licensed under the [MIT License](LICENSE-CODE).
