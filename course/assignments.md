# Assignments

Six assignments for the [ten-week course](README.md). Each has a handout
for students, then notes for the instructor, which open with a click. Every
command runs from the top folder of the repository.

> **Instructors:** this page is public, and the notes give away answers. Copy
> the handouts into your own course site, and change the details, such as
> which campaign has the problem.

| | Assignment | Due | Chapters |
|:---:|---|:---:|---|
| [A1](#a1-design-an-event) | Design an event | Week 4 | 5 |
| [A2](#a2-build-the-metrics) | Build the metrics | Week 5 | 8, 9 |
| [A3](#a3-find-the-problem) | Find the problem | Week 6 | 12, 13 |
| [A4](#a4-predict-churn) | Predict churn | Week 7 | 4, 14 |
| [A5](#a5-run-an-experiment) | Run an experiment | Week 8 | 17 |
| [A6](#a6-tune-a-level) | Tune a level | Week 9 | 18, 20 |

**Grading.** The same four questions work for all six, at 25% each. Is the
answer correct? Is the method sound? Does the write-up say what the result
can't show? Could someone else run it?

---

## A1. Design an event

*Individual. Checked by the event validator and a classmate.*

Gem Garden's designers want to add a hint button that highlights a good
move. They'll ask you whether hints help players or spoil the game. Design
the telemetry that will let you answer.

**Do this**

1. Write down three questions the designers will ask after launch.
2. Write a contract for each event you need, in `events/contracts/`. Use
   `level_start.yaml` as a model, and set `feature: planned`.
3. Check that your contracts load alongside the others:

   ```bash
   docker compose run --rm python events/validate.py lake
   ```

4. For each question, write the SQL you would run once the events arrive.

**Turn in** the contracts, the questions with their SQL, and a paragraph on
something you decided not to log, and why.

<details>
<summary><b>Instructor notes</b></summary>

- The validator needs a lake from the week 2 lab (`try 4`). It checks that
  the contracts load and that the lake's events match theirs. It can't
  judge a design, so have students swap contracts and try to answer each
  other's questions.
- Look for an ID that joins a hint to its attempt, a way to tell a hint
  that was shown from one that was followed, and what happens when a player
  ignores it. Common problems are free-text fields, and events that repeat
  what `level_end` already says.

</details>

---

## A2. Build the metrics

*Team. Checked against the book's pipeline.*

You have the raw events from your team's game. Some phones were offline, so
their events arrived days late, and some events were sent twice.

**Do this**

1. From the `bronze` folder, compute these with your own SQL: installs a
   day, DAU, day 1 and day 7 retention, and the win rate of each level.
2. Compute DAU twice, once by the day the event happened (`client_ts`) and
   once by the day it arrived (`server_ts`). Explain the difference.
3. Run the book's pipeline on the same data and compare its results with
   yours:

   ```bash
   docker compose run --rm python code/ch08/pipeline.py out/course/team1_messy
   docker compose run --rm python code/ch09/metrics.py out/course/team1_messy
   ```

4. Explain every number that doesn't match. A difference in definitions
   isn't an error, as long as you can say what it is.

**Turn in** the SQL, a one-page dashboard, and a table of your numbers
beside the pipeline's with the reason for each gap.

<details>
<summary><b>Instructor notes</b></summary>

- Make the messy copy after you move `truth` out of the team's data. The
  script links to the truth tables if it finds them, which would hand the
  answers to the team:

  ```bash
  docker compose run --rm python code/ch08/mess.py out/course/team1 out/course/team1_messy
  ```

- Share only the messy copy's `bronze` folder.
- About 1.6% of client events land after their day. Closing each day at
  midnight makes DAU about 0.8% too low on average.
- The usual mistakes are counting events that were sent twice, and counting
  players in day 7 retention who installed fewer than seven days ago.
- `metrics.py` reports the truth's revenue as $0.00, because the truth
  tables aren't there.

</details>

---

## A3. Find the problem

*Team. Checked against the change the instructor planted.*

Retention at your studio is down from last month, and the producer wants to
know why by Friday. You have last month's data and this month's.

**Do this**

1. Confirm that the drop is real, and say how large it is.
2. List at least four possible causes before you look any further. Include
   one that has nothing to do with the game.
3. Split the metric to test each cause. Use platform, country, install
   source, level, and day.
4. Name the group that changed, and say what you would do next.

**Turn in** a two-page memo to the producer. Include one chart that makes
the case, the causes you ruled out with the evidence for each, and what the
data can't tell you.

<details>
<summary><b>Instructor notes</b></summary>

- For last month, use the simulator as it is. For this month, plant a
  change, run it again with the same seed, then undo the change. One that
  works well is a campaign that starts bringing in less committed players.
  In `CAMPAIGNS`, in `sim/gemsim/players.py`, change the last number for
  `net_b_android_t1` from -0.20 to -0.60.
- With 5,000 installs and seed 101, that cuts the campaign's day 7
  retention from 19.5% to 10.1% and leaves the other sources as they were.
  Overall day 7 retention only falls from 19.5% to 18.5%, so the total
  hides it.
- Move `truth` out of both datasets. The install source is in the
  `attribution` events.
- Give teams different campaigns. For a problem that isn't about marketing,
  raise `first_quit_shift` in `TRAITS`, in the same file, from 0.0 to 0.1,
  so that more of every source's players leave after their first session.
- Strong memos separate "these players were less committed when they
  arrived" from "the game got worse for them", and use how the other
  sources behaved as evidence.

</details>

---

## A4. Predict churn

*Individual or pairs. Checked against when players truly quit.*

The live ops team can reach out to new players, but only on their second
day. Predict who is about to leave.

**Do this**

1. Build features from each player's first 24 hours only.
2. Choose a label. Nobody tells you when a player has quit, so you'll have
   to define it from what you can see.
3. Train a simple model and a more complex one. Split by install date, with
   the later installs as the test set.
4. Score the test set, and save a CSV with two columns, `install_id` and
   `p_quit`.

**Turn in** the CSV, your code, and one page on your label, how it could be
wrong, and what the live ops team should do with the predictions.

<details>
<summary><b>Instructor notes</b></summary>

- Grade the predictions against the truth you kept:

  ```bash
  docker compose run --rm python course/grade_churn.py predictions.csv out/course/key/team1/players.parquet
  ```

- On 5,000 installs, expect an AUC of about 0.67 to 0.69 from a logistic
  regression. A model that can see the hidden traits only reaches about
  0.70, so a score near 0.68 is close to the ceiling. A score far above
  that usually means a feature looks past the first day.
- "Didn't play on day 7" is a common label, and it calls about 82% of
  players gone when about 65% have truly quit. The rest are taking a break.
  That gap is the point of the assignment.
- Boosted trees often lose to logistic regression at this size.
- Chapter 4 has a version of this model in `code/ch04/churn.py`, so weigh
  the label and the write-up more than the score.

</details>

---

## A5. Run an experiment

*Team. Checked against the true effect.*

A designer thinks Gem Garden is too hard, and that an easier game would keep
more players. You ran a pilot with 5,000 new players in each group. One
group got the game as it is, and the other got an easier version.

**Do this**

1. Before you open the data, write down your metric, your hypothesis, and
   the smallest change that would matter to the studio.
2. Analyze the pilot. Report the effect on day 7 retention with a 95%
   confidence interval.
3. Work out how many players you need to detect a change of one percentage
   point, then ask your instructor for the full experiment.
4. Analyze it, and make a recommendation.

**Turn in** the plan from step 1, both analyses, and a one-page decision
memo to the designer.

<details>
<summary><b>Instructor notes</b></summary>

- Each group is its own run with its own seed, which gives two random
  samples from the same population. `--shift -0.1` makes the game easier:

  ```bash
  docker compose run --rm sim --installs 20000 --sample 0 --seed 303 --out out/course/control
  docker compose run --rm sim --installs 20000 --sample 0 --seed 404 --shift -0.1 --out out/course/easier
  ```

  Make the pilot the same way, with 5,000 installs and two other seeds.
- For the true effect, run the control's seed again with `--shift -0.1`.
  Those are the same players in the easier game, which no real studio can
  see.
- **The designer is wrong.** In our runs, the easier game raised the win
  rate from 64% to 76%, and day 7 retention fell. Fewer players quit from
  frustration, but more quit from boredom.

  | | Control | Easier | Difference |
  |---|:---:|:---:|:---:|
  | Pilot, 5,000 a group | 19.5% | 18.9% | -0.6 points, give or take 1.5 |
  | Full, 20,000 a group | 19.6% | 18.8% | -0.9 points, give or take 0.8 |
  | Truth, the same players twice | 19.6% | 18.5% | -1.1 points |

- The usual rule (80% power, 5% significance) asks for about 25,000 players
  a group to detect one point. The full experiment has 20,000, so with your
  own seeds, some teams may get an inconclusive result. Run it before class,
  and treat that as something to discuss.
- Watch for teams that read the pilot as proof that nothing changed.

</details>

---

## A6. Tune a level

*Individual or pairs. Checked with a bot and with classmates.*

Design a level that a typical new player wins 65% to 75% of the time, and
that's still fun to play.

**Do this**

1. Copy a level from `engine/levels/` as a backup, then change it. Try the
   layout and the goals, not only the move limit.
2. Measure it. A skill of 0.2 is close to a typical new player:

   ```bash
   docker compose run --rm python course/level_win_rate.py engine/levels/level_005.json
   ```

3. Rebuild the game with `docker compose up --build`, open
   <http://localhost:8080/?level=5>, and watch three classmates play it.
4. Change it again, using both the bot and what you saw.

**Turn in** the level file, a table of each version with its win rate, and
one page on where the bot and your classmates disagreed.

<details>
<summary><b>Instructor notes</b></summary>

- Run the same command on each level that students turn in. It always gives
  the same result for the same file.
- As shipped, level 5 is won 54.7% of the time at skill 0.2, so it starts
  below the target. With 300 games, a win rate is good to about five
  points, so accept a level that lands just outside the range.
- Moves are the easy way to hit the target. On level 5, going from 18 to 30
  moves takes the win rate from 31% to 92%. Ask for at least one version
  that changes the layout.
- The bot never gets bored or misses what a goal means, and the notes from
  watching people should show both.
- This assignment uses the bot directly, so students don't need to update
  the simulator after changing a level.

</details>
