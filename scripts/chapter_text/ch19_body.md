A simulator is only useful for making decisions if its players behave like the real ones. In this chapter, we'll fit the traits of Gem Garden's simulated players to a population's telemetry, and compare the fit with traits that we hid. We'll then look at three questions that a studio would have about a calibrated model. Do its predictions hold up on real players? What happens when the population shifts? Does it predict an experiment before the experiment runs?

Every bid that a mobile DSP makes depends on a prediction of what an install is worth. For a game advertiser, most of this comes from the few installs that turn into paying players, so one of the most important models at a DSP that I worked on was p_spend, the chance that an install would go on to spend money in the advertiser's game. A p_spend model that ranks installs well but predicts the wrong rates will still overpay or underbid on every impression, so we relied on calibration to check it. As in my ad tech book's click model chapter, we bucketed the predictions into 20 groups of equal size and compared each group's average prediction with the share of installs in it that paid.[^c19-adtech]

There were two problems that kept throwing off our calibration. The first was fraud. Some campaigns drove installs with no session data at all, which was likely bot activity, and those installs never paid. The model eventually learned which devices looked like bots, but new bots kept coming online and disrupting our traffic buying. The second was a change in who was installing. A common practice is to run catchy ad creatives that get attention but don't match the game's actual play. This type of creative can drive more installs and fewer payers, and it threw the model off until it had seen enough installs from that creative to learn the difference.

Both of these happen for the same reason, which is that a model is calibrated for the population that it was fit to. When the population changes, the model may not be calibrated anymore. To decide whether we could trust a new model, we ran it as a challenger against the champion in an A/B test, instead of relying on its offline metrics.

We need to do the same type of check for Gem Garden's simulator. When we built it, we gave the players traits for skill, patience, boredom, habits, and willingness to pay, and the distribution of each trait is an assumption that we chose to look plausible. So far, we've compared every analysis in this book with a simulator whose players might not resemble anyone's. If you want to use this approach for your own game, then you'll need to calibrate the simulator to your players.

## A Population to Fit

Gem Garden has no real players, so we'll need to make some. We draw a "real" population of ⟪installs⟫ installs from the same simulator, with six trait settings changed from their defaults, and hide those settings until the end of the chapter. The fit only gets to see telemetry, which means statistics that a studio could compute from its own events. The fit matches ⟪n_stats⟫ of them, each measured over a player's first 30 days:

- **Retention:** the share who play on day 1, day 7, and day 30, the
  average number of days played, and the share who play a single session
  and never return.
- **Play:** level attempts on a day played, the win rate on levels 1 to 10,
  11 to 20, and 21 to 30, and the number of levels cleared.
- **Spending:** the share of installs who pay, and revenue per install.

The fit adjusts six settings that we might be able to learn from these statistics. Three set the average starting skill and the median patience and boredom tolerance. The other three shift each player's chance of playing on a given day, willingness to pay, and chance of leaving after the first session. The simulator's defaults don't match the real population on any of the statistics (@fig-calibration-fit). Players in the default simulator clear ⟪def_cleared⟫ more levels than the real players do, come back on day 1 ⟪def_d1⟫ more often, and bring in ⟪def_rev⟫ less revenue per install.

## Fitting by Simulated Moments

With a regression, you can maximize a likelihood, but a simulator doesn't have one. However, it can produce telemetry for any settings, so we can compare statistics instead. We choose settings, simulate a population, compute the same statistics from its events, and measure how far they are from the real ones. Economists call this the method of simulated moments.[^c19-mcfadden]

It would be slow to search the settings one simulation at a time, so we'll use an emulator, which is a simple model of the simulator itself.[^c19-kennedy] The first step is to run the simulator ⟪design1⟫ times, at settings spread across the range of each trait, with ⟪fit_installs⟫ players in each run. We then fit a quadratic model of each statistic in the six settings, and use least squares to find the settings whose emulated statistics are closest to the real ones, with each statistic weighted by how precisely it's measured. A second round of ⟪design2⟫ runs, close to that answer, refines it. In all, the fit takes ⟪design_runs⟫ simulations, and a final run of ⟪installs⟫ players at the answer checks it.

The emulator and the fit are a few lines of NumPy and SciPy in `code/ch19/calibrate.py`. The emulator is a quadratic in each setting, with no cross terms, fit by least squares to the runs. The fit weights each statistic's gap by one over its standard error:

```python
def quad(X, lo, hi):
    Z = (X - lo) / (hi - lo) * 2 - 1
    return np.hstack([np.ones((len(Z), 1)), Z, Z ** 2])


def emulate(X, Y, lo, hi):
    A = quad(X, lo, hi)
    B, *_ = np.linalg.lstsq(A, Y, rcond=None)
    return lambda th: quad(np.atleast_2d(th), lo, hi) @ B


def fit(target, se, X, Y, lo, hi, start):
    em = emulate(X, Y, lo, hi)
    w = 1 / np.array([se[k] for k in STATS])
    t = np.array([target[k] for k in STATS])
    res = optimize.least_squares(lambda th: (em(th)[0] - t) * w, start,
                                 bounds=(lo, hi))
    return res.x, em
```

Each of these runs simulates ⟪fit_installs⟫ players, while the emulator answers in microseconds, so the search can try thousands of settings for the cost of a few dozen runs. @fig-calibration-fit shows the results.

![Daily retention for the real players, the default simulator, and the calibrated one, and each telemetry statistic's gap from the real value before and after calibration. Simulated data, ⟪installs⟫ installs in each population.](../assets/calibration-fit.png){#fig-calibration-fit fig-alt="On the left, three retention curves over days 1 to 29. The default simulator's curve sits above the real players' dashed curve, and the calibrated curve lies on top of it. On the right, horizontal bars for twelve statistics. The default simulator's orange bars reach up to ⟪def_rev_abs⟫ away from the real value, and the calibrated blue bars are close to zero."}

The calibrated simulator is a close match for the real players. The two retention curves are on top of each other, and ⟪within1⟫ of the ⟪n_stats⟫ statistics are within 1% of the real values. The largest remaining gap is revenue per install, ⟪cal_rev⟫, which is also the noisiest statistic, since a few big spenders move it. Measured in standard errors of the real population's statistics, the typical gap fell from ⟪z_def⟫ for the default simulator to ⟪z_cal⟫ after the fit, which is about what we'd expect from sampling noise alone.

## What the Fit Can't Tell Apart

A simulator can match the telemetry and still have the wrong traits, because different mixes of traits can produce the same behavior. This is why we hid the real population's settings, so that we can check how well the fit recovered them (@fig-calibration-recovery).

![Each of the six fitted settings with two standard errors, against the simulator's default and the hidden real value, on the range the search covered. Simulated data.](../assets/calibration-recovery.png){#fig-calibration-recovery fig-alt="Six rows, one per setting. For five of them, the blue fitted point and its short interval sit on or next to the black diamond for the real value, away from the orange default square. For boredom tolerance, the interval is wide and the fit sits well to the right of the real value."}

Five of the six settings came back close to the truth. The average skill was fit at ⟪fit_skill⟫ against a real ⟪real_skill⟫, the shift in willingness to pay at ⟪fit_spend⟫ against ⟪real_spend⟫, and the shift in leaving after one session at ⟪fit_fq⟫ against ⟪real_fq⟫, each within its standard error or close to it. Boredom tolerance is the exception. The fit put its median at ⟪fit_bored⟫ wins against a real ⟪real_bored⟫, with a standard error of ⟪se_bored⟫.

We can use the emulator to see why. The estimate for boredom is tangled with average skill, with a correlation of ⟪corr_bored_skill⟫, and with leaving after one session, at ⟪corr_bored_fq⟫. A player who is bored by easy wins, a player who is good enough to win easily, and a player who leaves early for no reason in the game all look alike in these statistics. A studio's telemetry doesn't record why a player left, so it would run into the same problem.

It's important to know about this limit before using a calibrated simulator. You can trust it for the settings that the fit was able to recover. If an analysis depends on one of the other settings, such as an experiment aimed at bored players, then you'll need evidence from somewhere else. This is usually user research, because surveys and playtests can tell you why players leave.

## Calibration Curves

The next step is to use the calibrated simulator for something, so we'll train a model with it. We train a first-day p_spend model, a logistic regression on each player's first day of play, on simulated players, and use it to score the real players. @fig-calibration-pspend shows its calibration curve in 20 buckets, which is the same check that we ran at the DSP.

![Calibration curves for a first-day payer model trained on the calibrated simulator: on the real players, and a month later, when a new creative brings in 30% of installs. Each point is one of 20 equal buckets of the predictions, or one of 5 for the new creative's installs, since few of them pay. The dashed line is perfect calibration. Simulated data.](../assets/calibration-pspend.png){#fig-calibration-pspend fig-alt="Two log-scale plots of actual against predicted share who pay. On the left, the points for the real players follow the dashed diagonal. On the right, installs from earlier campaigns still follow the diagonal, while installs from the new creative sit below it, paying less than predicted in every bucket."}

The model trained on the calibrated simulator is well calibrated on the real players, off by ⟪gap_cal_pts⟫ points on average across the buckets. The model trained on the uncalibrated default also does well, at ⟪gap_def_pts⟫. This is because the model predicts paying from a player's first day of play, and the relationship between the two is the same in both populations, even though the default simulator's players pay less overall. A model that uses behavior to predict behavior may still work when a population's traits change.

It won't work if the relationship itself changes, which is what happens with a creative that doesn't match the game. A month later, a new campaign brings in ⟪shift_share⟫ of installs. Its players play their first day much like everyone else's, but are less committed, with D7 retention of ⟪d7_new⟫ against ⟪d7_old⟫ for the other campaigns. The model, trained before the campaign existed, predicts that ⟪pred_new⟫ of the new installs will pay, but only ⟪act_new⟫ do. For the earlier campaigns, it still predicts ⟪pred_old⟫ against an actual ⟪act_old⟫. A bidder using this model would pay twice what the new creative's installs are worth until the model had seen enough of them to learn the difference, which is the problem that we had at the DSP.

Fraud is a more extreme case. A bot install has no first day of play at all, and new bots arrive faster than any model learns them. We'll cover fraud and creatives as traffic quality problems in @sec-user-acquisition-and-attribution. For calibration, I'd recommend watching the curve by campaign and by creative in addition to the overall curve, because a new segment can be far off while the total still looks fine.

When I built EISBot, its goal-driven autonomy loop did a version of this for a game of StarCraft. It watched for expectations that the game had violated, and changed its plan when it found one.[^c19-gda] Calibrated models in production need a similar check. Populations change with every campaign and release, so you should refit the simulator on a schedule, and whenever a calibration curve drifts.

## Predicting an Experiment

The best way to test a calibrated simulator is to have it predict an experiment before the experiment runs. We'll use the start booster from @sec-experiments, which put power-ups on the board on days 7 to 20 after install. Each simulator predicts the booster's effect, and a test on the real players measures it. Each comparison uses ⟪boost_installs⟫ players in matched pairs, one run with the booster and one without.

| Effect of the start booster, days 0 to 29 | Default simulator | Calibrated simulator | Real players |
|:--|--:|--:|--:|
| Days played | ⟪b_def_days⟫ | ⟪b_cal_days⟫ | ⟪b_real_days⟫ |
| Revenue per install | ⟪b_def_rev⟫ | ⟪b_cal_rev⟫ | ⟪b_real_rev⟫ |

: The start booster's effect over each player's first 30 days, predicted by the default and calibrated simulators and measured on the real players, with standard errors. Simulated data, ⟪boost_installs⟫ players in each pair of runs. {#tbl-calibration-booster}

Both simulators get the revenue roughly right (@tbl-calibration-booster). The booster costs about ⟪b_real_rev_abs⟫ per install, because players who get free power-ups need fewer of the ones that they'd buy. On days played, the default simulator predicts a loss of ⟪b_def_days_abs⟫ days per install, which could have been enough for a team to cancel the feature. The real players lost almost nothing. The calibrated simulator's prediction of ⟪b_cal_days⟫ is much closer, though it's still off by more than its standard error.

Part of this error comes from boredom, which was the setting that we couldn't recover. The booster helps frustrated players and hurts bored ones, and the fit overestimated boredom tolerance. If we set boredom tolerance to its real value and leave everything else as fitted, the calibrated simulator's prediction falls to ⟪b_calb_days⟫. I wouldn't use a simulator to replace the experiment, but a calibrated one can help you decide which experiments are worth running.

## Frontier Methods

Calibrating a simulator is an old problem in science and engineering, and newer methods are making it practical for simulators like this one. Here are some pointers to the state of the art:

- **Simulation-based inference.** Neural networks trained on simulator runs estimate the full posterior over settings instead of a single best fit, so confounded settings like boredom show up as wide, correlated distributions.[^c19-sbi]
- **AI players in a simulated population.** Rovio and Aalto University used deep reinforcement learning agents to estimate each level's difficulty in *Angry Birds Dream Blast*. A simulated population of players with skill, persistence, and boredom turned those estimates into pass and churn rates, which makes it the closest published work to Gem Garden's simulator.[^c19-roohi]
- **Best runs instead of average runs.** Tactile Games found that an agent's best few runs predict player completion rates in *Lily's Garden* better than its average. This means that you may also need to calibrate how a bot's results map to a player's.[^c19-tactile]

We'll improve the bots that the simulated players use in @sec-playtesting-with-bots and @sec-bots-that-play-like-people. A better bot changes the simulator's pass rates, so you'd need to rerun the calibration in this chapter after making that change.

::: {.callout-tip title="Try it on Gem Garden"}
Fit the simulator to a hidden population and grade the fit:

```
docker compose run --rm try 19
```

It simulates a real population of 20,000 installs and fits the six settings with 36 small runs. Then it checks the answer and runs the p_spend, creative, and booster tests. The whole run takes about ⟪try_minutes⟫ minutes. Then change `REAL` in `sim/gemsim/populations.py` to a population of your own, or drop a statistic
from `STATS`, and see which settings the fit can still recover.

:::

## Conclusion

The traits in a simulator are settings that you can fit to data, and calibrating them is what allows us to trust a prediction before a change ships. We used simulated moments to bring Gem Garden's simulator from a typical gap of ⟪z_def⟫ standard errors to ⟪z_cal⟫, and an emulator made the search fast enough to be practical. With a gap this small, the simulator's retention, play, and spending match the real population's.

The fit recovered five of the six hidden settings. The one that it missed was boredom tolerance, because we can't separate it from skill and early quitting using telemetry. A model of paying trained on the calibrated simulator was calibrated on the real players, but it broke when a new creative changed who was installing, which is the same way that our p_spend models broke. The calibrated simulator predicted the start booster's cost to revenue, and came much closer than the default on days played, but we still needed the experiment to get the right answer.

Now that we have a simulator that we can trust for most of its settings, we can use it to improve the game. We'll start with Gem Garden's difficulty.

[^c19-adtech]: Ben Weber, *Machine Learning in Mobile AdTech*, 2026, "A Click Model." <!-- https://bgweber.github.io/AdtechBook/ -->

[^c19-mcfadden]: Daniel McFadden, "A Method of Simulated Moments for Estimation of Discrete Response Models Without Numerical Integration," *Econometrica*, 1989. <!-- https://doi.org/10.2307/1913621 -->

[^c19-kennedy]: Marc C. Kennedy and Anthony O'Hagan, "Bayesian Calibration of Computer Models," *Journal of the Royal Statistical Society: Series B*, 2001. <!-- https://doi.org/10.1111/1467-9868.00294 -->

[^c19-gda]: Ben G. Weber, Michael Mateas, and Arnav Jhala, "Applying Goal-Driven Autonomy to StarCraft," AIIDE 2010. <!-- https://ojs.aaai.org/index.php/AIIDE/article/view/12401 -->

[^c19-sbi]: Kyle Cranmer, Johann Brehmer, and Gilles Louppe, "The Frontier of Simulation-Based Inference," *PNAS*, 2020. <!-- https://doi.org/10.1073/pnas.1912789117 -->

[^c19-roohi]: Shaghayegh Roohi, Asko Relas, Jari Takatalo, Henri Heiskanen, and Perttu Hämäläinen (Aalto University and Rovio), "Predicting Game Difficulty and Churn Without Players," CHI PLAY 2020. <!-- https://arxiv.org/abs/2008.12937 -->

[^c19-tactile]: Jeppe Theiss Kristensen, Arturo Valdivia, and Paolo Burelli (Tactile Games), "Estimating Player Completion Rate in Mobile Puzzle Games Using Reinforcement Learning," CoG 2020. <!-- https://arxiv.org/abs/2306.14626 -->
