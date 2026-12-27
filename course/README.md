# Teaching a Course with This Book

This is a guide to teaching a ten-week, upper-division course in game data
science with *Making Games with Data* and this repository. It has a weekly
schedule, six assignments, a team project, and the setup an instructor
needs. Use it as is, or take the parts that fit a course you already teach.

Most courses work with public datasets, where nobody knows the right
answers. Here, students work on a game that they can play and change, with
simulated players whose skill, patience, and reasons for quitting are all
recorded. You can give each team its own data, hide a problem in it, and
grade what they find against what actually happened.

**In this guide:** [Course at a glance](#course-at-a-glance) ·
[Learning goals](#learning-goals) ·
[Weekly schedule](#weekly-schedule) ·
[Assignments](#assignments) ·
[Team project](#team-project) ·
[Instructor setup](#instructor-setup) ·
[Adapting the course](#adapting-the-course)

## Course at a glance

| | |
|---|---|
| **Level** | Upper-division undergraduate, in computer science, data science, or game design |
| **Length** | One ten-week quarter, with two lectures and one lab a week |
| **Prerequisites** | Python, SQL, and a first course in statistics. Some machine learning helps from week 6. |
| **Reading** | One or two chapters a week, about 6,000 to 12,500 words |
| **Graded work** | Six assignments, and a team project from week 7 |
| **Teams** | Three or four students, who share a dataset all quarter |
| **Software** | Docker and a browser. No cloud account, licenses, or installs of Python or Rust. |
| **Cost to students** | None. The [online edition](https://bgweber.github.io/GameDataBook/) and the EPUB are free. |

A starting point for grading is 50% for the assignments, 35% for the
project, and 15% for labs and participation.

## Learning goals

By the end of the course, students should be able to:

1. **Design telemetry** that answers a question about a game, and write it
   down as a contract that others can check.
2. **Build and defend a metric**, from raw events to a dashboard, including
   what late and duplicate data do to it.
3. **Find out why a metric moved**, by splitting it, forming hypotheses,
   and ruling them out.
4. **Model player behavior**, and explain the difference between what a
   model predicts and what is true about a player.
5. **Plan, run, and read an experiment**, including how many players it
   needs and when the result is inconclusive.
6. **Use data in design**, by setting a target for a level, testing it with
   bots, and checking it with people.

## Weekly schedule

| Week | Topic | Read | Lab | Due |
|:---:|---|---|---|---|
| 1 | **Games, data, and the free-to-play business** | Ch 1, 2 | Set up Docker, play five levels, and run `try 1` and `try 2` | |
| 2 | **Simulating a game and its players** | Ch 3, 4 | `try 4`, then follow one player from install to quitting | |
| 3 | **Telemetry design** | Ch 5 (6 optional) | `try 5 --break`, and find what the validator caught | |
| 4 | **From raw events to metrics** | Ch 8, 9 | `try 8` and `try 9`, then change a metric's definition | A1 |
| 5 | **Funnels and player research** | Ch 12, 13 | `try 12`, and a playtest with a classmate | A2 |
| 6 | **Retention, churn, and segments** | Ch 14, 15 | `try 15`, and argue for or against each segment | A3 |
| 7 | **Experiments** | Ch 17 | `try 17`, and decide which results are inconclusive | A4 |
| 8 | **Measuring and tuning difficulty** | Ch 18, 20 | Change a level and measure it with a bot | A5, project proposal |
| 9 | **Bots and game economies** | Ch 21, 24 | `try 21`, and a project check-in with each team | A6 |
| 10 | **Running a live game** | Ch 30, 31 | Project presentations | |
| Finals | | | | Project report |

`try 5` is short for `docker compose run --rm try 5`, which runs the
exercise at the end of Chapter 5. Most take a few minutes. The longest here
are `try 17`, at about nine, and `try 12`, at about six, so start those
before the discussion. The [walkthrough](../WALKTHROUGH.md) lists the
results to expect from every one.

## Assignments

Each assignment is about a week of work, handed out in the week before it's
due. The full handouts, with what students turn in and how to grade it, are
in **[assignments.md](assignments.md)**.

| | Assignment | What students do | Checked against |
|:---:|---|---|---|
| A1 | **Design an event** | Write the contract for a new feature's telemetry | The event validator, and peer review |
| A2 | **Build the metrics** | Compute DAU and retention from messy raw events | The book's own pipeline |
| A3 | **Find the problem** | Work out which players are leaving, and why | The change you planted |
| A4 | **Predict churn** | Predict who quits in their first week | When each player truly quit |
| A5 | **Run an experiment** | Decide if an easier game keeps more players | The true effect, on the same players |
| A6 | **Tune a level** | Design a level that hits a target win rate | The engine's bot, and classmates |

## Team project

Teams pick a question about the game, change something to answer it, and
make a recommendation to a studio that has to act on it. Good questions are
small enough to answer in three weeks:

- **Level design.** Design three levels in a row with a planned difficulty
  curve, and test them with bots and with classmates (Chapters 20 to 23).
- **Economy.** Change a price or a reward, and find what it does to revenue
  and to retention (Chapter 24, starting from `code/ch24/economy.py`).
- **Live ops.** Design a sale, and measure what it added after counting the
  purchases it moved from other days (Chapter 29).
- **Red alerts.** Build a detector for a bad day, and score it on incidents
  and false alarms (Chapter 30).
- **Your own game.** Add telemetry to a game from another class, and
  collect and analyze a real playtest (Chapters 5, 12, and 13).

| Milestone | Week | What it includes |
|---|:---:|---|
| Proposal | 8 | One page with the question, the change, the metric, and what result would change the team's mind |
| Check-in | 9 | First results, and what's in the way |
| Presentation | 10 | Ten minutes, ending with the recommendation |
| Report | Finals | Four to six pages, with code that someone else can run |

Grade the reasoning, not whether the change worked. A clear account of an
idea that failed is a good project.

| Part of the grade | Weight | What to look for |
|---|:---:|---|
| Question | 20% | A decision depends on the answer |
| Method | 30% | The comparison is fair, and the sample is large enough |
| Evidence | 30% | Claims match the numbers, with uncertainty and limits stated |
| Communication | 20% | A designer or producer could act on it |

## Instructor setup

### Before the quarter

1. **Clone the repository** and run `docker compose run --rm try 4`. The
   first command also builds the tools image, which takes a few minutes.
2. **Fix a version.** Choose a commit, and have every student use it. The
   package versions are pinned, so the same command and seed give everyone
   the same data.
3. **Make each team's data** and keep the answers, as below.
4. **Check the laptops.** Plan on Docker and 8 GB of memory. Students who
   can't run Docker can pair with a teammate who can, because the game
   itself runs in the browser.

### Make a dataset for each team

Give each team its own seed. The players differ from team to team, but they
follow the same rules, so the teams' findings can be compared.

```bash
docker compose run --rm sim --installs 5000 --seed 7301 --out out/course/team1
```

Each run takes two or three minutes and about 140 MB. Then **move the
`truth` folder out of the team's data** and keep it, for example as
`out/course/key/team1`. It holds every player's hidden traits, when they
quit, and why. Do this before you copy or share the data. The pipeline and
the metrics run without it.

### Keep the answers private

The repository is public, so students can read the simulator and rerun it.
That's fine for most of the course, and reading it is worth encouraging.
For graded work:

- **Don't share the seeds.** Anyone with a dataset's seed and settings can
  make its truth tables again. Pick numbers that nobody would guess.
- **Vary the details.** The instructor notes in
  [assignments.md](assignments.md) are public too, so plant a different
  problem from the one they describe, and don't publish yours.
- **Ask for reasoning.** Each assignment asks students to explain what they
  ruled out, which a lookup can't answer.

### What you can change

| To change | Use |
|---|---|
| The number of players | `--installs`. 5,000 is enough for most labs, and experiments need about 20,000 a group. |
| The population | `--seed` for new players under the same rules |
| The length of the simulation | `--days`, and `--install-days` for how long new players keep arriving |
| The difficulty of every level | `--shift`, where a positive number is harder and a negative one is easier |
| Reinstalls, second devices, and consent | `--identity` |
| Speed | `--sample 0`, which skips replaying a share of games on the engine and is several times faster |
| Who the players are, and each campaign's players | `TRAITS` and `CAMPAIGNS` in [`sim/gemsim/players.py`](../sim/gemsim/players.py) |
| The levels | The JSON files in [`engine/levels/`](../engine/levels/) |
| The events | The contracts in [`events/contracts/`](../events/contracts/) |

After a change to the levels or the rules, the
[walkthrough](../WALKTHROUGH.md) has the extra steps the simulator needs.

## Adapting the course

| For this course | Make these changes |
|---|---|
| **A 15-week semester** | Add a week each for identity and the game server (Ch 6, 7), level generation (Ch 22, 23), uplift and offers (Ch 25, 26), and lifetime value (Ch 27, 28). Give the project a fifth. |
| **Data engineering** | Replace weeks 8 and 9 with the game server, governance, and the pipeline at scale (Ch 7, 10, 11). |
| **Game design** | Replace week 4 with level generation (Ch 23), and use the book's pipeline for the metrics. Drop A2 and A4. |
| **Business or marketing** | Replace weeks 8 and 9 with lifetime value, user acquisition, and live ops (Ch 27, 28, 29). |
| **Graduate** | Add the Frontier Methods section at the end of most chapters, and ask projects to test one of its open questions. |

If you teach with the book, or find something that would make it easier to
teach, please [open an issue](https://github.com/bgweber/GameDataBook/issues).
