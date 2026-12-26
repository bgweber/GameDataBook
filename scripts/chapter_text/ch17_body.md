In 2009, Mark Pincus, Zynga's founder and CEO, described to a Stanford audience how the company built games. When a team had an idea for a feature that might drive virality, retention, or revenue, it built the smallest version that it could, in about a week. The team then ran an A/B test, first on 1% of players, and then on 10%. He said that Zynga was running several hundred tests at any given time for every one of its games, and that no player was in more than one at once.[^c17-pincus] By the time that I joined Zynga, this process had become a platform. EOS, its experimentation and remote config service, let product managers define treatment groups and roll out winners themselves, and we evaluated the results using the game's golden metric.

Testing also became common outside of Zynga. In 2012, GSN Games told GDC audiences that most social game developers already claimed to A/B test, and that it worked only when testing was part of the culture.[^c17-gsn] A year later, Emily Greer of Kongregate said that data analysis, A/B testing, and predictive modeling had gone from an afterthought to a given in the game industry in five years.[^c17-greer] Microsoft's paper on CUPED, a method that we'll use later in this chapter, opened by listing Zynga among the companies whose decisions ran on controlled experiments.[^c17-cuped]

However, running experiments in games is still difficult. In 2015, Vince Darley, who ran data analytics at King, listed several of the reasons. In free-to-play games most metrics have long tails, so a few players can swing a result. Players expect the same game on every device that they own. Some effects are so small that a test has to run for a long time, and what a test teaches about one game rarely carries over to the next.[^c17-darley] The same year, at the Gaming Analytics Summit, a user researcher found that the talks focused on A/B testing for the best conversion rate. He asked the Candy Crush presenter why an audience member had picked one prize over another. When he was told that King learns about players from their data, he replied, "Wouldn't it be easier just to ask?"[^c17-knopf] A test can tell you which version won, but it doesn't tell you why, and this is one of the reasons to combine experiments with the research methods from @sec-mixed-methods.

In this chapter, we'll run Gem Garden's first experiments and compare each one with the simulator's truth. We'll start with the experiment that the game server already serves, three more moves on level 12, and the mistakes that can break an experiment before anyone analyzes it. We'll then test a change that's too big for a feature flag, a new client build shipped through a staged rollout, which is how we tested new app versions at Twitch and how Zynga tested a new game engine. We'll also look at revenue's long tails, how many players a test needs, and how we tested models against each other at Chartboost.


## Assignment and Exposure

An experiment needs to record three things when they happen: who was assigned to which group, who was exposed to the change, and what they did afterward. Gem Garden's server already handles the first two. Its version 2 config adds an experiment on level 12, the level that we looked at in the first pass through the analytics loop, because it might be too hard. The experiment gives a tenth of installs three more moves on level 12, with another tenth as the control group. The server assigns groups with `events/assign.py`, a hash of the install ID and the experiment's salt, so the simulator and the analysis can compute the same group for any player. It also sends an `experiment_exposure` event the first time that an assigned player starts level 12, which is when the variant first changes something that they see.

We need to track both assignment and exposure because most assigned players never see the change. Of the 100,000 simulated installs, ⟪level12.assigned.treatment|int⟫ were assigned to treatment and ⟪level12.assigned.control|int⟫ to control. However, the experiment launches with the config on January 19, day ⟪level12.launch_day|f0⟫ of the simulation, and only ⟪level12.reached_level12_share|pct0⟫ of players start level 12 after that. The rest either never get that far or had already cleared it. One option is to compare everyone who was assigned, called an intent-to-treat analysis, but this mixes these players into both groups and dilutes the effect of the change. The other option is to compare only the players who were exposed. This is still a fair comparison, because both groups define exposure the same way, as starting level 12, before the extra moves can matter.

You also need to choose a unit of assignment. Gem Garden assigns by install ID, which every install has from its first launch, signed in or not. This makes groups stable for anonymous players, but a player who reinstalls gets a new install ID and can land in the other group. We ran into a problem with this at Twitch on the mobile website. In 2017, I supported the mobile web client, which had no chat, and the team added chat to it. The chat was read-only, since posting in Twitch chat requires signing in, and a much larger share of mobile web sessions were logged out than on the desktop site. We tested whether it moved the golden metric, which was watching for more than five minutes. Twitch had chosen this metric partly because it counts logged-out viewers too.

The first analysis said that chat made no difference, but we found that we couldn't trust it. Because so many users were logged out, the test bucketed them with a different approach from our standard one, and the split computed by the backend didn't match the split that the analysis computed. Some users counted in one group had seen the other version. To fix this, we logged the group that each user was put into at the point where it happened, and analyzed those logs instead of recomputing the groups. We built the same approach into Gem Garden's server.

With the logged groups, the rerun found no significant shift in the golden metric or our other key metrics. This surprised us, because chat, love it or hate it, is a big part of Twitch for engaged viewers. However, mobile web was a small share of minutes watched compared with the desktop site and the mobile apps, so a small effect there was hard to see, and its long-term impact was unclear. The product team wanted to ship chat, the test showed neither harm nor benefit, and the decision was theirs to make. This is a common outcome for an experiment. Greer made the same point in 2013, saying that most tests are inconclusive because it's hard to move important metrics.[^c17-greer2]

## What Three More Moves Do

The simulator plays out the level 12 experiment twice for every player, once with 20 moves on level 12 and once with 23, so we know the true effect for each player. The win rates with three more moves come from the engine's bot, which played level 12 both ways with the same game seeds at each skill (`code/ch17/level12_moves.py`). At skill 0.2, near the typical player, three more moves raise the win rate from ⟪level12_win_change_02_base|pct0⟫ to ⟪level12_win_change_02_more|pct0⟫. The experiment then sees one version for each player, the one that their group got. We compare the ⟪level12.exposed.treatment|int⟫ exposed treatment players with the ⟪level12.exposed.control|int⟫ exposed control players over the 14 days after each first started level 12 (@tbl-level12).

| Metric | Treatment | Control | Estimate | 95% interval | True effect |
|:--------------------|-----:|-----:|------:|----------------:|--------:|
| Attempts on level 12 | ⟪level12.metrics.level12_attempts.treatment|f2⟫ | ⟪level12.metrics.level12_attempts.control|f2⟫ | ⟪level12.metrics.level12_attempts.estimate|sf2⟫ | ⟪level12.metrics.level12_attempts.lo|sf2⟫ to ⟪level12.metrics.level12_attempts.hi|sf2⟫ | ⟪level12.metrics.level12_attempts.true|sf2⟫ |
| Level attempts, 14 days | ⟪level12.metrics.attempts.treatment|f1⟫ | ⟪level12.metrics.attempts.control|f1⟫ | ⟪level12.metrics.attempts.estimate|sf1⟫ | ⟪level12.metrics.attempts.lo|sf1⟫ to ⟪level12.metrics.attempts.hi|sf1⟫ | ⟪level12.metrics.attempts.true|sf1⟫ |
| Active days, 14 days | ⟪level12.metrics.active_days.treatment|f2⟫ | ⟪level12.metrics.active_days.control|f2⟫ | ⟪level12.metrics.active_days.estimate|sf2⟫ | ⟪level12.metrics.active_days.lo|sf2⟫ to ⟪level12.metrics.active_days.hi|sf2⟫ | ⟪level12.metrics.active_days.true|sf2⟫ |
| Revenue, 14 days | ⟪level12.metrics.revenue.treatment|usd⟫ | ⟪level12.metrics.revenue.control|usd⟫ | ⟪level12.metrics.revenue.estimate|susd⟫ | ⟪level12.metrics.revenue.lo|susd⟫ to ⟪level12.metrics.revenue.hi|susd⟫ | ⟪level12.metrics.revenue.true|susd⟫ |

: The level 12 experiment, per exposed player, over the 14 days after each first started level 12 (attempts on level 12 over the whole run), next to the simulator's true effect of three more moves. Simulated data, 100,000 installs. {#tbl-level12}

The experiment finds the effect on the level itself. Treated players need ⟪level12.metrics.level12_attempts.true_relative|apct0⟫ fewer attempts to clear level 12, and the estimate is close to the truth with a tight interval. It doesn't find an effect on the golden metric, and this is the correct result. The true effect on level attempts over 14 days is a drop of ⟪level12.metrics.attempts.true_relative|apct1⟫, which is too small to matter and far too small to measure. The smallest effect that this test could detect with 80% power is about ⟪level12.mde_relative|pct0⟫ of attempts. Detecting the true one would take about ⟪level12.needed_millions|f0⟫ million exposed players in each group, more than Gem Garden will ever have.

There are two things to take from this result. The first is that making a level easier can lower the golden metric. Players who clear level 12 sooner retry it less, so they make fewer attempts even though nothing got worse for them. This is why we also track session days and the win rate for Gem Garden, and don't make decisions from the golden metric alone. The second is that a change to one level is a small change to the whole game, which is why King runs long A/B tests on changes to Candy Crush levels, whose effects ripple through the progression.[^c17-king-levels] I'd recommend measuring a level change on the level itself, using the metric that found the problem, and using the whole-game metrics to check that nothing broke.

## How Many Players a Test Needs

The level 12 test could only have found an effect of about ⟪level12.mde_relative|pct0⟫. When planning a test, we want to work through this in the other direction, where we pick the smallest effect that's worth knowing about and then calculate how many players we need to see it. There are four inputs to this calculation:

- **The significance level**, usually 5%, is how often a change that does nothing will still look like a winner.
- **The power**, usually 80%, is how often the test will detect a change that has the effect.
- **The smallest effect worth detecting**, $\Delta$, is a product decision, and it should be the smallest change that would alter what the team does.
- **The metric's standard deviation**, $\sigma$, is how much players
  differ, measured on players from before the test.

Each group then needs about

$$n = \frac{2\,(z_{\alpha/2} + z_{\text{power}})^2\,\sigma^2}{\Delta^2}$$

players, where $z_{\alpha/2} = 1.96$ and $z_{\text{power}} = 0.84$ for a 5% significance level and 80% power. The effect is squared, so if you halve the smallest effect worth detecting, you'll need four times the players.

The metric that you choose has a big impact on the number of players (@tbl-sample-size). Over days 7 to 34 after install, Gem Garden's players make ⟪plan.sample_size.attempts.mean|f1⟫ level attempts on average, with a standard deviation ⟪plan.sample_size.attempts.cv|f1⟫ times as large. Detecting a 5% change takes ⟪plan.sample_size.attempts.players_a_group|int⟫ players a group. Revenue over the same days averages ⟪plan.sample_size.revenue.mean|usd⟫ a player, but only ⟪plan.payer_share|pct1⟫ of players pay anything, and its standard deviation is ⟪plan.sample_size.revenue.cv|f0⟫ times its mean. A 5% change in revenue takes ⟪plan.sample_size.revenue.players_a_group|int⟫ players a group, ⟪plan.revenue_ratio|f0⟫ times as many as level attempts. This means that a game with Gem Garden's 100,000 installs can test a change in engagement in a month, but can't test a 5% change in revenue at all. Because of this, monetization tests often use a metric that moves with revenue but has a shorter tail, such as the share of players who make a first purchase.

| Metric, days 7 to 34 | Mean | Standard deviation | Players a group, 5% change |
|:----------------------|-----:|-------------------:|---------------------------:|
| Level attempts | ⟪plan.sample_size.attempts.mean|f1⟫ | ⟪plan.sample_size.attempts.sd|f1⟫ | ⟪plan.sample_size.attempts.players_a_group|int⟫ |
| Active days | ⟪plan.sample_size.active_days.mean|f2⟫ | ⟪plan.sample_size.active_days.sd|f2⟫ | ⟪plan.sample_size.active_days.players_a_group|int⟫ |
| Revenue | ⟪plan.sample_size.revenue.mean|usd⟫ | ⟪plan.sample_size.revenue.sd|usd⟫ | ⟪plan.sample_size.revenue.players_a_group|int⟫ |

: The players each group needs to detect a 5% change at a 5% significance level with 80% power, from each metric's mean and standard deviation over days 7 to 34 after install. Simulated data, 100,000 installs. {#tbl-sample-size}

## Looking Too Often

A test with a planned length gives a 5% false-positive rate at its end. This isn't the case if you look at it every day and stop the first time that it looks significant. To see how much worse it gets, we split Gem Garden's players at random into two groups, an A/A test with no change at all, and compared their level attempts so far, once a day for 30 days.

Across ⟪peeking.splits|int⟫ such splits, ⟪peeking.significant_at_end|pct1⟫ were significant on day 30, about the 5% that we'd expect. However, ⟪peeking.ever_significant|pct0⟫ looked significant on at least one day (@fig-peeking). A team that stops at the first significant result would ship a change that does nothing about one time in ⟪peeking.one_in|int⟫. Evan Miller's 2010 post on peeking showed the same pattern for website tests.[^c17-miller]

![The share of 500 A/A tests, with no change at all, that looked significant on at least one daily look, against the share significant on the last day. Simulated data, 100,000 installs.](../assets/peeking.png){#fig-peeking fig-alt="A line chart over 30 days of daily looks. The share of A/A tests that have looked significant at least once rises steadily from about 6% on day 1 to ⟪peeking.ever_significant|pct0⟫ by day 30. A dashed line at ⟪peeking.significant_at_end|pct1⟫ marks the share significant on day 30."}

To avoid this problem, decide how long the test will run before it starts, based on the smallest effect worth detecting, and wait until then to pick a winner. You should still look at it daily to check for broken experiments, such as an exposure count that's off. If you need to be able to stop early, use a method that's built for it, such as the sequential tests in Frontier Methods below.

## When the Binary Changes

Some changes are too big for a flag. EOS could give a tenth of players a different reward or a different level, because both versions were in the same game binary and a setting chose between them. A new game engine needs a different binary. A redesigned app usually does too, because keeping both versions in one build bloats the app and makes the code harder to maintain.

Zynga found out how risky it is to ship a rebuilt client to everyone at once. In 2014, it overhauled Zynga Poker, its top-grossing game, with a new mobile app re-architected for phones and tablets.[^c17-poker-2014] So many players complained that Zynga brought back the old version as Zynga Poker Classic. Don Mattrick, then its CEO, said that the new app also didn't run well on many older devices and that Zynga had missed the mark.[^c17-poker-classic]

There was a better option when Zynga Poker moved from its native iOS app to Unity in late 2021.[^c17-poker-unity] Google Play's staged rollouts release an update to a share of users, chosen at random, and let the developer raise the share over time or halt the rollout if something goes wrong.[^c17-play] The store does the assignment instead of the game. This made it possible to test a new engine at scale, on real players and real devices, before every player had it, and the Unity build eventually reached all players. Staged rollouts can also limit the damage from a bug like the crash in @sec-funnels-and-the-first-time-user-experience, where one build crashed on one phone. If you ship to a small share of players first, you can find this type of bug in a split of the funnel before it reaches everyone.

We had used staged rollouts at Twitch for the same reason. The mobile app overhaul of July 2017 added streaming from the phone, the Pulse feed, notifications, and a dark mode, and rolled out over about two weeks.[^c17-engadget] We could have tested some of it with a flag, but this meant carrying both apps in one binary. We tested the overhaul as separate builds instead, and evaluated it on the golden metric, using a method that I had written up that January for an earlier Android release.[^c17-twitch-rollouts] The result was inconclusive, with no significant change in either direction. The decision to roll the new app out to everyone belonged to the product team, and the role of data scientists and analysts was to guide them. Since the result didn't point either way, we recommended building toward the platform's long-term goals.

We needed a different method because staged rollouts break one of the assumptions of an A/B test. The store picks who is eligible at random, but a user only joins the test group by installing the update, and users who update quickly aren't a random group. In the January test, users with the new version had been more active than other users before the release. The bias tracked how many updates a user had installed before and when they had started using the app, while country and device model didn't matter.

The test build went to 10% of users and took about two weeks to reach them. We counted users who updated within a week as the test group, dropped users who updated later, and left out new users, who had no history to compare. We then compared each group's change from the 14 days before the release to the 14 days after, which is a difference in differences, with intervals from a bootstrap. The release raised sessions per user by 5.4%, with a 95% interval of 3.9% to 6.9%.

## The Updaters Aren't Random

We can recreate this bias in Gem Garden, where we know the right answer. A new client build reaches the store on day 35 of the simulation, and the store offers it to the 10% of installs that its own hash picks. Players who leave automatic updates on install it the next time that they open the game, and the rest update now and then. More engaged players are more likely to have automatic updates on, which matches what we found at Twitch. Once installed, the build makes players start more levels per session, with a lasting lift and a novelty boost that fades over the first few days. We simulate each player with and without the build, three times over from the release on, so that we know their true effect.

We'll use the same method that we used at Twitch. We only count players who played in the two weeks before the release and in its first week, since installing an update means opening the game. Of those ⟪rollout.pre_active|int⟫ players, ⟪rollout.test|int⟫ installed the build in the first week and become the test group. We drop the ⟪rollout.late_dropped|int⟫ who installed it in the second week, and the remaining ⟪rollout.control|int⟫ are the control group. By the end of the two weeks, ⟪rollout.adoption_end|pct1⟫ of these players had the new build, approaching the 10% that the store offered it to.

The test group was already more engaged before the release. In the two weeks before it, these players made ⟪rollout.pre_attempts.test|f1⟫ level attempts each, against ⟪rollout.pre_attempts.control|f1⟫ for the control group (@fig-rollout-bias). If we only compare the groups after the release, then the build gets credit for this difference. The test group made ⟪rollout.naive_relative|pct0⟫ more attempts than the control group in the two weeks after, but the build's true effect on them was ⟪rollout.true_relative|pct0⟫.

![Level attempts per player each day, from two weeks before a new client build reached the store to two weeks after, for players who installed it in its first week (with it, and simulated without it) and for everyone else. Simulated data, 100,000 installs.](../assets/rollout-bias.png){#fig-rollout-bias fig-alt="A line chart of level attempts per player per day from 14 days before to 13 days after the release. The players who updated in the first week, in orange, play more than everyone else, in blue, before the release as well as after. After the release, the orange line with the build sits above a dashed orange line for the same players without it, most in the first few days."}

The difference in differences accounts for the earlier gap, and removes more than half of the bias. It estimates the effect at ⟪rollout.did_relative|pct0⟫, with a bootstrapped 95% interval of ⟪rollout.did_boot_lo|pct0⟫ to ⟪rollout.did_boot_hi|pct0⟫, against the true ⟪rollout.true_relative|pct0⟫. This is still too high, and the interval misses the truth. The reason is that the method assumes the two groups would have changed the same way without the build, and they wouldn't have. Gem Garden's players drift away over time, and the engaged players in the test group drift more slowly.

It's possible to check this assumption before trusting the result. We run the same comparison on the two weeks before the release, when nothing had changed, and the answer should be near zero. Here, from the second week before the release to the first, the test group's attempts held up better than the control group's, by ⟪rollout.placebo|f1⟫ attempts a player (⟪rollout.placebo_lo|f1⟫ to ⟪rollout.placebo_hi|f1⟫). The check fails, and it also tells us the direction of the error. The gap between the groups was already growing, so the difference in differences gives the build credit for some of it. When this check fails, you can report the estimate as an upper bound, shorten the windows so that trends have less time to diverge, or find a control group whose trend matched before the release.

We can see the novelty boost by looking at each week. In the first week after the release, the build's true effect on the test group was ⟪rollout.weeks.week_1.true_relative|pct0⟫, and in the second, ⟪rollout.weeks.week_2.true_relative|pct0⟫. The difference in differences, week by week, gives ⟪rollout.weeks.week_1.did_relative|pct0⟫ and ⟪rollout.weeks.week_2.did_relative|pct0⟫. If we had stopped the test after its first few days, we would have reported the novelty instead of the lasting effect, which is another reason to run a test for its planned length.

## Revenue's Long Tail

The long tails that Darley described are the biggest problem when the metric is revenue. To show this, we'll test the start booster from @sec-retention-and-churn as an A/B test. Half of the installs get a Garden Hose and a Rainbow at the start of every level on days 7 to 20 after install, assigned by `events/assign.py`, and we measure revenue on days 7 to 34. Only ⟪offer.payer_share|pct1⟫ of control players pay anything in that time, and the top 1% of players bring in ⟪offer.top_1pct_revenue_share|pct0⟫ of the revenue. One player spends ⟪offer.largest_player_usd|usd⟫, against an average of ⟪offer.revenue.control_mean|usd⟫. With a tail like this, a few players landing in one group by chance can move a result more than the change does.

The booster costs revenue. Its true effect is ⟪offer.revenue.true|susd⟫ a player, which is less than the $0.19 in @sec-retention-and-churn because this test counts every install, including the many who stopped playing before day 7. The test estimates ⟪offer.revenue.estimate|susd⟫, with a 95% interval of ⟪offer.revenue.lo|susd⟫ to ⟪offer.revenue.hi|susd⟫ (@fig-experiment-truth). A bootstrap gives ⟪offer.revenue.boot_lo|susd⟫ to ⟪offer.revenue.boot_hi|susd⟫, which is nearly the same.

One way to get narrower intervals is CUPED, which uses data from before the test.[^c17-cuped2] It adjusts each player's outcome by how much their first week, before the booster started, predicts it. Here, we use their revenue and level attempts on days 0 to 6. The adjustment uses only data from before the test, so the change can't bias it. In `code/ch17/experiments.py`, the adjustment is a regression of the outcome on the first week, fit on both groups together, with its prediction subtracted:

```python
X = np.column_stack([pre_rev, pre_att])[ok]
Xc = X - X.mean(axis=0)
theta = np.linalg.lstsq(Xc, y[ok] - y[ok].mean(), rcond=None)[0]
adj = y.copy()
adj[ok] = y[ok] - Xc @ theta
cup = welch(adj[tr], adj[co])
```

Centering the covariates keeps the overall average the same. The groups were randomized, so their first weeks differ only by chance, and the difference between the adjusted groups still estimates the effect, with less noise around it. For level attempts, it narrows the interval to ⟪offer.attempts.ci_width_ratio|pct0⟫ of its width. For revenue, it barely helps, ⟪offer.revenue.ci_width_ratio|pct0⟫, because most players haven't paid by day 6, so their first week doesn't tell us much about who will. CUPED is most useful when the past is a good predictor of the outcome, and revenue in a free-to-play game is hard to predict. Anshul Dhawan's 2016 GDC talk on evaluating Zynga's experiments made a related case, that the conventional analysis is fragile in freemium games, and that a reliable one has to account for what the most engaged players do.[^c17-dhawan]

The booster is also a good example of why a monetization test needs more than one metric. It lowers revenue, and it also lowers active days, by ⟪offer.active_days.true|af2⟫ days a player in truth and ⟪offer.active_days.estimate|af2⟫ in the test, because easy wins bore some players. If it had raised days while costing revenue, the team would have needed to decide between them. The average also hides who the booster helps. In @sec-retention-and-churn, we found that it helped frustrated players and hurt bored ones. This is why studios read results by persona (@sec-segmentation-and-anomaly-detection), and why we'll model effects player by player in @sec-propensity-and-uplift. The goal of the test is to measure each of these metrics, with its interval, so that the people making the decision can see the tradeoff.

![Each experiment's estimate and 95% interval, as a share of its comparison group, next to the simulator's true effect. For the rollout, the bootstrapped interval of the difference in differences. Simulated data, 100,000 installs.](../assets/experiment-truth.png){#fig-experiment-truth fig-alt="A dot plot with six rows. Level 12, attempts on level 12: estimate and truth both about ⟪level12.metrics.level12_attempts.true_relative|pct0⟫. Level 12, attempts in 14 days: estimate near zero with an interval spanning zero, truth near zero. Rollout, comparing the groups: estimate ⟪rollout.naive_relative|pct0⟫, far right of the truth at ⟪rollout.true_relative|pct0⟫. Rollout, difference in differences: estimate ⟪rollout.did_relative|pct0⟫, closer, with an interval just above the truth. Booster revenue and booster revenue with CUPED: estimates and truth all well below zero."}

## A t-Test or a Bootstrap?

The intervals in this chapter come from a t-test, using Welch's version, which lets the two groups have different variances. Its interval is the difference in means, plus or minus 1.96 standard errors. It relies on the averages being close to normal, which the central limit theorem says will be true for large samples whatever the shape of the metric. A bootstrap doesn't make this assumption. It resamples the players in each group with replacement, recomputes the difference hundreds of times, and takes the middle 95% of those differences as the interval.

We can use the simulator to see which one to trust. We reran the booster test ⟪plan.reruns|int⟫ times at each of three sizes, on random samples of players, and counted how often each 95% interval contained the true effect (@tbl-coverage). For level attempts, both intervals are close to 95% at every size. For revenue, both fall short with small samples. With 250 players a group, the t-test's interval contains the truth ⟪plan.cov.revenue.250.t|pct0⟫ of the time and the bootstrap's ⟪plan.cov.revenue.250.b|pct0⟫. Even at 5,000 players a group, they miss more than the 5% that they should. The bootstrap doesn't help when a small sample has a long tail. It does slightly worse, because resampling can't produce a big spender who isn't in the sample.

| Metric | Players a group | t-test | Bootstrap |
|:-------|----------------:|-------:|----------:|
| Level attempts | 250 | ⟪plan.cov.attempts.250.t|pct1⟫ | ⟪plan.cov.attempts.250.b|pct1⟫ |
| Level attempts | 1,000 | ⟪plan.cov.attempts.1000.t|pct1⟫ | ⟪plan.cov.attempts.1000.b|pct1⟫ |
| Level attempts | 5,000 | ⟪plan.cov.attempts.5000.t|pct1⟫ | ⟪plan.cov.attempts.5000.b|pct1⟫ |
| Revenue | 250 | ⟪plan.cov.revenue.250.t|pct1⟫ | ⟪plan.cov.revenue.250.b|pct1⟫ |
| Revenue | 1,000 | ⟪plan.cov.revenue.1000.t|pct1⟫ | ⟪plan.cov.revenue.1000.b|pct1⟫ |
| Revenue | 5,000 | ⟪plan.cov.revenue.5000.t|pct1⟫ | ⟪plan.cov.revenue.5000.b|pct1⟫ |

: How often a 95% interval contains the true effect of the booster, over ⟪plan.reruns|int⟫ reruns of the test on random samples of players, for a t-test and for a bootstrap. Both should be near 95%. Simulated data, 100,000 installs. {#tbl-coverage}

Based on these results, I'd use a t-test as the default for a difference in means. If the metric has a long tail, then you need more players or a metric with a shorter tail, and a different interval won't fix it. The bootstrap is useful when the estimate has no simple formula for its standard error, such as revenue per paying player, a median or another percentile, the difference in differences of each player's change, or a comparison standardized within apps. We used it at Twitch for this reason, and again at Chartboost, as we'll see below. If a test assigns players but measures sessions or purchases, then resample players instead of sessions, so that the interval reflects how the test was assigned.

## Champions and Challengers at Chartboost

You can also use experiments to test models. At Chartboost, our demand-side platform bought ad impressions for advertisers' apps, and a click-to-install model, a large logistic regression, decided what each impression was worth. When I joined, I added an affinity feature. Using data that wasn't tied to any attribution, we built a matrix of advertiser apps by publisher apps, from the same co-installs behind the app clusters in my other book.[^c17-adtech-glove] For each cell, we used a Jaccard-style similarity, which was the number of devices with both apps, squared, over the number with one app times the number with the other. For each impression, the feature looked up the advertiser's app against every app already installed on the device and kept the highest score. The new model was a challenger to the champion.

We scaled it up using the same process that we used for every model. A smoke test at 0.1% of traffic confirmed that the model wasn't broken, and then the challenger ramped to 1%, to 10%, and beyond. At every stage, a control cohort on the champion ran at the same size, 0.1% next to 0.1%, then 1% next to 1%, so that we could compare pacing and metrics directly. This is similar to the ramp that Pincus described in 2009, but for a model instead of a feature. After two weeks at 10%, we had enough installs, and at least a week of matured seven-day purchase labels. We used purchases as a guardrail, although they were noisy at 10% for a week, especially for genres like slots, where a few big spenders carry the revenue.

Because the model predicted installs, we evaluated it on cost per install. The challenger raised installs per thousand impressions, and it raised the cost per impression too, but the install rate rose more, so cost per install fell. However, in a demand-side platform, a better model and a different allocation can look the same. The challenger might have only moved budget toward apps that already had high install rates. To check this, we standardized impression counts by app, geo, and platform, and bootstrapped the comparison on Spark, to see whether installs per impression and cost per install improved within each app. The comparison showed overwhelming support that they had. My other book covers how to ramp and test bidding models.[^c17-adtech]

## Tests That Don't Sit Still

Live operations make experiments harder in ways that Gem Garden's simulator doesn't play out yet, and we'll return to them in @sec-live-ops:

- **Holdouts.** You can't evaluate a recurring event, such as a weekly tournament or a monthly sale, with one test, because players learn to expect it. Instead, you can keep a small holdout group that never gets the event for several months, and use it to measure what the whole program is worth.
- **Novelty and learning.** Players react to anything new, as we saw in the new build's first week, and then settle.
- **Players who interact.** In leaderboards, guilds, gifting, and head-to-head modes, a treated player's change reaches control players, and the groups are no longer independent. You can handle this by assigning whole groups of players together, such as a guild or a tournament bracket, but you'll have fewer units to compare.

## Frontier Methods

Sequential tests let a team look every day without inflating false positives, by widening the intervals at every look so that they hold no matter when the test stops.[^c17-johari] They give up some power in exchange.

There are also newer approaches to variance reduction that build on CUPED. A model trained on players' history, such as the ones from @sec-player-features-at-portfolio-scale, predicts each player's outcome, and the test analyzes what the prediction doesn't explain. 

::: {.callout-tip title="Try it on Gem Garden"}
Run Gem Garden's experiments and grade each against the truth:

```
docker compose run --rm try 17
```

It simulates 20,000 installs twelve ways in memory, then prints the level
12 experiment next to its true effect, the players a test needs for each
metric, how often t-test and bootstrap intervals contain the truth, the A/A tests' false positives with
and without peeking, the staged rollout's three estimates against the
truth, and the booster's revenue test with and without CUPED. With a
fifth of the players, which results become inconclusive? Then change
`CLIENT["novelty"]` at the top of `code/ch17/experiments.py` to 0 and run
it again. How much of the first week's effect was novelty?

:::

## Conclusion

We were able to check every experiment in this chapter against the truth, which isn't possible with a real test. Three more moves on level 12 cut the attempts that players needed on that level by ⟪level12.metrics.level12_attempts.true_relative|apct0⟫, and the test found it. However, the change was far too small to show up in the golden metric.  We also saw that ⟪peeking.ever_significant|pct0⟫ of A/A tests looked significant at some point when we checked them every day.

Staged rollouts were harder to evaluate. The players who updated first were more engaged before anything changed, so comparing groups overstated the new build's effect, ⟪rollout.naive_relative|pct0⟫ against a true ⟪rollout.true_relative|pct0⟫. A difference in differences removed more than half of the bias, and a check on the weeks before the release showed why it couldn't remove the rest.

Revenue's long tail made every interval wide, and detecting a 5% change would take ⟪plan.revenue_ratio|f0⟫ times the players that a change in level attempts needs. 

What I learned from these projects is that most of the work goes into setting up the right comparison, with the right unit, groups, metric, and length. This completes Part III and the analyze step. Part IV covers the refine step, and starts with measuring difficulty.

[^c17-pincus]: Mark Pincus, "Quick and Frequent Product Testing and Assessment," from "A Serious Take on Internet Game Play," Stanford eCorner, October 28, 2009. <!-- https://stvp.stanford.edu/clips/quick-and-frequent-product-testing-and-assessment -->

[^c17-gsn]: GSN Games, "A Holistic Approach to A/B Testing," GDC 2012 and GDC Online 2012. <!-- https://gdcvault.com/play/1016545/A-Holistic-Approach-to-A -->

[^c17-greer]: Emily Greer, "Data Gone Bad," GDC Next 2013. <!-- https://www2.slideshare.net/emily_greer/microsoft-power-point-gdc-next-2013-data-gone-badv2-notes -->

[^c17-cuped]: Alex Deng, Ya Xu, Ron Kohavi, and Toby Walker, "Improving the Sensitivity of Online Controlled Experiments by Utilizing Pre-Experiment Data," WSDM 2013. <!-- https://exp-platform.com/cuped/ -->

[^c17-darley]: "Interview: Vince Darley, King.com on the Serious Analytics behind Casual Gaming," KDnuggets, March 18, 2015. <!-- https://www.kdnuggets.com/2015/03/interview-vince-darley-king-analytics-gaming.html -->

[^c17-knopf]: Jonathan Knopf, "Recap: Gaming Analytics Summit 2015," Key Lime Interactive. <!-- https://info.keylimeinteractive.com/recap-gaming-analytics-summit-2015-2 -->

[^c17-greer2]: Greer, "Data Gone Bad," in the talk's notes. <!-- https://www2.slideshare.net/emily_greer/microsoft-power-point-gdc-next-2013-data-gone-badv2-notes -->

[^c17-king-levels]: "How King defines a 'good' Candy Crush Saga level," Mobilegamer.biz, from King's GDC 2024 talk "Sugary Statistics." <!-- https://mobilegamer.biz/how-king-defines-a-good-candy-crush-saga-level-and-why-it-constantly-prunes-the-bad-ones/ -->

[^c17-miller]: Evan Miller, "How Not To Run an A/B Test," April 18, 2010. <!-- https://www.evanmiller.org/how-not-to-run-an-ab-test.html -->

[^c17-poker-2014]: Dean Takahashi, "Zynga launches a major overhaul to its flagship poker game," GamesBeat, March 3, 2014; Zynga, "Zynga Announces the Launch of the New Zynga Poker," September 3, 2014. <!-- https://gamesbeat.com/zynga-launches-big-overhaul-to-its-flagship-poker-game/ -->

[^c17-poker-classic]: "Zynga shares more of its troubles with its flagship poker game," GamesBeat, 2014. <!-- https://gamesbeat.com/zynga-shares-more-of-its-troubles-with-its-flagship-poker-title/ -->

[^c17-poker-unity]: Bryan Leung's portfolio describes designing Zynga Poker features while the game moved from native iOS to Unity, and Jason Mallios's profile describes its Unity client on Android, Kindle, iOS, WebGL, and Steam. <!-- https://www.bryanleung.com/ and https://www.twine.net/jasonmallios -->

[^c17-play]: Google, "Release app updates with staged rollouts," Play Console Help. <!-- https://support.google.com/googleplay/android-developer/answer/6346149 -->

[^c17-engadget]: Jon Fingas, "Revamped Twitch app streams live from your phone," Engadget, June 28, 2017. <!-- https://www.engadget.com/2017-06-28-twitch-mobile-app-overhaul.html -->

[^c17-twitch-rollouts]: Ben Weber, "A/B Testing using Google's Staged Rollouts," Twitch Blog, January 12, 2017. <!-- https://blog.twitch.tv/en/2017/01/12/a-b-testing-using-googles-staged-rollouts-ea860727f8b2/ -->

[^c17-cuped2]: Deng, Xu, Kohavi, and Walker, "Improving the Sensitivity of Online Controlled Experiments by Utilizing Pre-Experiment Data." <!-- https://exp-platform.com/cuped/ -->

[^c17-dhawan]: Anshul Dhawan, "Evaluating Game Experiments: A More Robust Approach for Freemium Games," GDC 2016. <!-- https://gdcvault.com/play/1022978/Evaluating-Game-Experiments-A-More -->

[^c17-adtech-glove]: Ben Weber, *Machine Learning in Mobile AdTech*, 2026, "Gradient Boosted Conversion Models." <!-- https://bgweber.github.io/AdtechBook/ -->

[^c17-adtech]: Ben Weber, *Machine Learning in Mobile AdTech*, 2026, "Shadow Mode, Canaries, and A/B Tests." <!-- https://bgweber.github.io/AdtechBook/ -->

[^c17-johari]: Ramesh Johari, Pete Koomen, Leonid Pekelis, and David Walsh, "Peeking at A/B Tests: Why It Matters, and What to Do About It," KDD 2017. <!-- https://doi.org/10.1145/3097983.3097992 -->
