This chapter covers why lifetime value matters and how I brought LTV prediction in house at Zynga. We'll then walk through the decisions behind an LTV model, which are what to predict, how to deal with labels that you can't wait for, and which features help. We'll finish by building a model on a year of Gem Garden's simulated players, explaining it with SHAP, and comparing it with every player's true LTV.

A player installs your game today. A year from now, that player will have spent nothing, a few dollars, or a few thousand. Lifetime value (LTV) is the total revenue that a player brings in over a window of time. Predicting it early is one of the most useful things that a game data team does, because it determines how much you can afford to spend to find more players like them.

I've worked on LTV from both sides of user acquisition. At Zynga, I led the effort to bring LTV prediction in house, for the studios to plan user acquisition. Later, at Chartboost and Aarki, I built the models on the other side, which decide which players to acquire for a game and how much to pay for them. In both cases, you're using a prediction made a few days after install in place of spending that nobody will see for months, and the budget depends on it.

## In-Housing LTV

In 2019, Zynga had to decide how to predict LTV. AlgoLift, a vendor that predicted LTV for mobile game publishers, offered a platform that the studios could adopt as it was, and the other option was to build our own. I led the initial effort to bring LTV prediction in house and owned the model end to end, from the first prototype through deployment. The model has been iterated on and improved in the years since.

Most of the work was building the algorithm. We built a model for each game, and each predicted a player's revenue over one year and over two. The first version was a single-stage model that predicted a nearer target from the first days of play, and we used curve fitting to turn that prediction into the long one. We could use the curves for other horizons too, so a team that needed a different window didn't need a new model. The model ran as a daily batch job on Databricks.

We tested every choice with a backtest. We scored past cohorts as if their installs were new, using only the data that existed at the time. Since their revenue had already happened, we could compare each prediction with what the cohort actually spent, and we ran AlgoLift's predictions for the same cohorts through the same comparison. I don't know the details of how AlgoLift made its predictions, but we found that ours were closer to the actuals.

The model was part of a larger effort to make Zynga's performance marketing more data driven. We used the results of the backtest to drive adoption of the in-house model across the studios. In my experience, a large part of building an LTV model is getting it adopted by the teams that spend the budget.

We'll build an LTV model in the same order in this chapter: decide what to predict, build it, backtest it, and make the case per campaign, where the budget is spent. With Gem Garden, we also have something that wasn't available for my backtests at Zynga. The simulator knows each player's true LTV, so we can compare every choice with the truth, in addition to one realized year.

## Why LTV Matters: Paying for Growth

Most mobile games grow by buying players. A studio runs ads on ad networks and social platforms, and each install from those ads has a cost. This is called user acquisition (UA), and for many games it's the main way to grow. We'll cover how installs are attributed to campaigns and how to compare channels in @sec-user-acquisition-and-attribution.

UA only works if the players that you buy are worth more than they cost, so LTV is the maximum that you can spend. If players from a campaign are predicted to spend $4 each over a year and an install costs $2, then you can scale the campaign. If an install costs $6, then you should cut it back.

The challenge is that you can't wait a year to find out what a cohort was worth, because by then you've spent the budget. King's CTO has described how the studio makes this decision. It sets UA spend from what it expects players to spend over roughly 18 to 24 months, and it compares predicted LTV with acquisition cost. It then increases spend on the channels, campaigns, and partners where the prediction comes out ahead. The goal is to make that decision in as short a window as possible.[^c27-steve-collins]

In addition to UA, LTV predictions are also used for:

- **Budget decisions by campaign.** Device-level predictions are rolled up
  to a daily total by platform, game, and campaign. Dividing predicted
  revenue by ad spend gives return on ad spend (ROAS), which tells the UA
  team whether to raise or lower a campaign's budget or change its goal
  settings. Use net revenue here: what the studio keeps after the app
  store's share (typically 30%) and, for a licensed game, the IP holder's
  share. A campaign that breaks even on gross revenue loses money.
- **Whether to show ads.** Most players never make a purchase. A model that
  predicts which players will never spend lets the game show ads to them
  as a second revenue stream, while keeping the ad-free experience for
  likely spenders. This is a device-level decision.
- **Forecasts for finance.** Aggregate predictions for a quarter or a year,
  by country or platform.

There's also an ad tech side to all of this. If you want to learn more about it, my book *Machine Learning in Mobile AdTech*[^c27-ben-weber] covers the bidders and auctions that sell these installs, including value prediction from the buyer's side.

## Two Kinds of Value Prediction

Value prediction is a problem for both sides of an ad auction, but each side has different data. The bidder buying the install and the game that receives it each predict its value, using what they can see.

**In the bidder.** An ad tech company bidding on an impression predicts how much in-app purchase (IAP) or in-app advertising (IAA) revenue an install will bring in within a short window, usually 7 days and sometimes 30. The device hasn't installed the game yet, so there is no activity in the app to use. The model uses what's known about the device, which includes its model, its country, and its past activity. This can include spending in other apps, when the bidder's company also runs a monetization SDK in those apps. The bidder needs a prediction for every impression, in real time, so that it doesn't overpay.

**In the game.** A game's LTV model predicts value after install, so it has much more data to work with. This includes the attribution events that the game sends to its mobile measurement partner (MMP), the game's own telemetry, and any purchases in the first days. However, it has to predict much further out, often one to three years, from only a week of data.

The bidder has no in-game data, while the game has to predict over a much longer horizon. Most of the methods work for both, and this chapter focuses on the game's side.

## What to Predict

### One prediction or two

The simplest approach is a model that predicts total revenue in a window directly. For example, based on what we know at install, how much will this device spend by day 7? However, revenue is a difficult target. Most players spend nothing, and a few spend a great deal, so a single regression has to fit a spike at zero and a long tail at once.

A common alternative, and the one that I've used most, splits the prediction into two stages:

1. **Will the player spend?** A classification model predicts the
   probability that the device makes a purchase in the window.
2. **If so, how much?** A regression model, trained only on spenders,
   predicts the amount.

You then multiply the two to get the expected value for the window. Each stage is an easier problem, and you can check each one on its own.

There's one approach for the second stage that I've found useful in practice. Even though it's a regression, a logistic model can work better. You cap purchase amounts at a ceiling, say $1,000, and scale them to the range 0 to 1. You can then fit a logistic regression (or any model with a sigmoid output) to the scaled amount with a cross-entropy loss. In my experience, this often beats linear regression for spend amounts. It doesn't work as well when amounts span a very wide range, because the cap squeezes the top of the distribution, but this is rarely a problem for a single game's LTV.

A third option is a single model with a loss function that's built for this type of data. The zero-inflated lognormal (ZILN) loss predicts the probability of spending and the distribution of the amount together in one network.[^c27-wang-liu] This is a deep learning version of the two-stage approach.

All of this is about purchases, and revenue from in-app advertising (IAA) is different. Far more players see ads than ever make a purchase, so an ad revenue target has far fewer zeros and a much shorter tail, and a single-stage regression is often enough. Ad LTV is also easier to predict, because ad revenue follows activity. A player who plays more sessions sees more ads, so features that measure how much a player plays, such as sessions per day and time played, tend to be at the top of an ad model's feature importance.

For a hybrid game, the usual approach is to train separate IAP and IAA models and add their predictions. At Zynga, we kept separate LTV curves for purchases and for ads. While I was there, *Words with Friends* was our main ad-monetized game, but more games now show ads as part of a hybrid strategy, so most LTV systems need both.

### Labels you can't wait for

You need labels to train a model, and an LTV label isn't known until the window closes. For a 7-day target, this is a short wait, and there are two common ways to handle it:

- **Lag the training data.** Train only on installs at least 7 days old,
  whose labels are complete, and add each day's newly matured installs to
  the training set.
- **Use partial labels.** Predict day-7 revenue from day 1, and use the
  revenue the MMP has already reported as a partial label for installs that
  haven't matured yet.

For a game, the wait is a much bigger problem. If the target is day-365 revenue, mature labels arrive a year after install, and a new game would have no labels at all for its first year. In addition, the way that revenue arrives over the year varies a lot from game to game (@fig-ltv-shapes). Some games earn most of their revenue in the first few weeks. Others earn slowly for months, from a small group of spenders who keep buying, or from ads. For example, Kongregate's analysis of its mid-core games made the case that retention after day 30 is a key lever for revenue.[^c27-tamara-levy] In a game like this, much of the year's value comes after the window that a day-30 model sees.

![Three shapes of LTV curve: cumulative net revenue per install over a year. The front-loaded game earns the most by day 30 and grows the least after it. The long-tail game overtakes it after about six months.](../assets/ltv-curve-shapes.png){#fig-ltv-shapes fig-alt="Line chart of cumulative net revenue per install from day 0 to day 365 for three illustrative games. The front-loaded curve rises fast and flattens near $2.20 by day 90. The long-tail curve rises steadily to about $3.05 at day 365, crossing the front-loaded curve near day 180. The ad-driven curve rises slowly to about $1.75."}

The approach I prefer is to split the horizon:

1. **Predict a nearer target from early data.** At day 7, predict day-30
   (or day-14, or day-90) revenue for each device. Labels for this target
   mature in weeks, not a year.
2. **Extrapolate with a cohort curve.** Fit a curve to how cumulative
   revenue grows with days since install, using cohorts rather than
   devices. The curve gives the ratio from day 30 to day 365 or day 730.
3. **Apply the cohort curve to each device.** Multiply each device's
   predicted day-30 value by the curve's ratio to get a device-level
   long-horizon prediction.

The type of curve matters more than how precisely you fit it. Power and logarithmic curves are the usual choices, and both keep rising for as long as you extend them, which works well for a game with a long tail. A front-loaded game needs a curve that levels off, such as a plateau curve, which rises fast and then flattens toward a ceiling. Gem Garden is front-loaded. ⟪front_loaded⟫

@fig-ltv-extrapolation fits all three curves to the same 30 days of Gem Garden's revenue, using the data that we'll build later in this chapter. All three match the first month closely. By day 365, ⟪fit30_sentence⟫ A UA team using the power curve would scale campaigns that lose money. It's hard to tell the curves apart using only the first month of data, so you need to make this choice based on older cohorts, other games, or both. We know the answer here because of the simulator, but in a real game, you'd find out a year later.

![Extrapolating from day 30 to day 365. Power, log, and plateau curves fit the same 30 days of revenue, then diverge. The true curve is known only because the data is simulated.](../assets/ltv-extrapolation.png){#fig-ltv-extrapolation fig-alt="⟪alt_extrapolation⟫"}

A simpler version of step 2 is to use a single coefficient, which is a historical multiplier from day-7 to day-365 revenue. Some studios use exactly this approach.[^c27-vungle-game] I'd recommend a fitted curve, because you can refit it as cohorts age, and it can differ by platform, country, or campaign.

If you don't have any history, then you'll need to make an assumption about the curve's shape. There are two sources of data that can help. A soft launch gives you early cohorts to fit, and data from similar games, such as earlier match-3 titles from the same studio, gives you a starting shape to use until the new game has its own.

## Device-Level and Cohort-Level Models

There are two ways to build an LTV model:

- **Device-level models** predict a value for each device. They can use
  everything known about a player, and they're required for any decision
  about one player, such as a bid or whether to show ads.
- **Cohort-level models** predict the value of a group, such as all installs from one campaign on one day. Curve fitting and survival analysis both work here. They're simpler and more robust, and they work well for tuning budgets in aggregate, but you can't use them to personalize anything.

Most of my work has been with device-level models, rolled up to cohorts for UA decisions. For the cohort-level approach in depth, including LTV built from retention and ARPDAU curves and ROAS predicted from a cohort's first week, see Ovans's *Game Analytics*.[^c27-russell-ovans] It's also useful to compare the two. A cohort model is a good reference for the sum of device-level predictions, a point that AlgoLift makes in its writing on validation (below).

Different teams need LTV at different levels of detail. AlgoLift's guidance pairs each use case with a level and a window: campaigns of a few hundred to a thousand users over the first two weeks for marketing automation, countries or platforms over quarters or years for finance, and individual users over days for CRM.[^c27-algolift-pitfalls] It's rare for one model to work equally well for all of these.

## One Model or Many

A studio with several games can build a model for each game, or a universal model trained on all of them. I started with game-specific models and now lean toward universal models, at least for device-level predictions. A universal model sees far more data, and a new game benefits from what the others have learned.

For platforms, I'd consider separate models. The data and telemetry are different between iOS and Android, and some features exist on one platform and not the other.

## Features

The features that predict LTV fall into a few groups. The first four are based on what the player does in the game, and the last is based on where the install came from.

**Events.** A game-specific model can use the game's own actions, such as how many levels a player has attempted. A universal model needs features that mean the same thing in every game, so you need to standardize the MMP events into a shared schema, with events such as level reached, joined a guild or clan, and completed the tutorial. We covered building features like these across a portfolio in @sec-player-features-at-portfolio-scale.

**Intensity.** How much a player plays matters more than any single action. Two features that work well are the number of distinct days played in the first week, and the number of four-hour blocks in which the player was active. The second one captures players who come back several times a day.

**Spending.** If a player has already spent, these features will likely be the strongest in the model. I'd recommend using totals, daily amounts, and running totals by day, so that the model can see whether spending is speeding up or slowing down.

**Flags.** Yes-or-no signals of intent: did the player finish the tutorial,
add a friend, or open the store and browse the purchase options without
buying?

**Source.** Where the install came from: platform, country, and the
campaign that bought it. Players from different campaigns can behave alike
in their first week and still differ later.

## Model Families

For the device-level model, I've used random forests and XGBoost to predict day-30 revenue from day-7 data as a single stage. I would now lean toward splitting the problem into the spend and amount tasks, and possibly training one model that learns both tasks at once.

With enough data, neural networks are worth trying. A deep and cross network (DCN-v2) learns interactions between features without hand-built crosses.[^c27-wang-et] A universal model can learn an embedding for each game, so that games share most of the network but keep their own offsets. Even so, it's hard to beat ensembles of trees on tabular data like this, so I'd use one as the baseline for any network.

There are also two classical baselines to try. The BG/NBD and Gamma-Gamma models predict repeat purchases and their value from each player's purchase history alone. They don't use any features, so they can show you how much the behavioral features add, and we'll run both of them below. For a broader survey of LTV methods and the challenges specific to free-to-play games, see Burelli's overview.[^c27-burelli-predicting]

## Building the Model

We'll now build the model that we've described, going from a table of installs to a ROAS report that a UA team could act on. We'll compare three approaches: a classical baseline that sees only purchases, a single-stage LightGBM model, and the two-stage model. We'll compare each of these with the true LTV of every device.

The listings in this chapter only show the most important code. The full pipeline, including data loading, plotting, and the boilerplate around training, is in `code/ch27/` in the repository. `python code/ch27/ltv.py` reproduces every number below, and `python scripts/figures/ch27_figures.py` redraws the figures.

### A Year of Gem Garden's Installs

The data comes from the player simulator, with the hidden players from @sec-calibrating-the-simulator. ⟪installs_sentence⟫ Every install plays a full year from its install day, with lives, coins, and purchases. The studio sees one run of that year. The simulator also plays each device's year again four more times from its day 7, with new random numbers, and true LTV is the average over the five runs. This gives us an expected value that doesn't depend on one lucky or unlucky year.

The results depend on a few assumptions, set in `sim/gemsim/yearly.py`:

- **Campaigns** differ only in platform and in how committed their players
  are, the simulator's intent shift. Real campaigns also differ in country
  mix, creative, and fraud.
- **Costs per install** are made up. I set them after a first run so that
  campaigns land on both sides of break-even, several of them close to it.
  They're small, from ⟪cpi_min⟫ to ⟪cpi_max⟫, because Gem Garden's economy
  is small.
- **Revenue** is purchases only, net of the store's 30%. The game shows no
  ads.
- **Players** are the simulator's, and most of them leave within a couple of months, which is why the year is front-loaded.

The data has the same properties that make LTV hard to predict in a real game. ⟪shape_sentence⟫

### The Training Table

Every model starts from the same table, with one row per install, features from the first seven days, and labels for later revenue. There are two rules to follow when building this table.

**Split by install date.** The model will be used on installs that it has never seen, from days that haven't happened yet. A random split puts installs from the same days in training and testing, and the test score will look better than the model will ever do in production. We'll split by the calendar instead:

```python
TODAY = 150                # the day the models are trained
TRAIN = (0, 80)            # install days used for training
VALID = (80, 90)           # early stopping
TEST = (90, 120)           # D30 labels matured by TODAY
RECENT = (120, TODAY - 7)  # a week of data, no labels yet
```

**Only use what has been observed by "today."** A purchase is visible only if it happened before the day that the model is trained, and a label exists only if its window has closed. An install that is 20 days old has no day-30 label yet. If you use its revenue so far as the label, then the model will learn that players spend less than they do.

```python
# only what has happened by today
pur = pur[pur.install_day + pur.day < today]
...
age_today = today - t.install_day
for h in (7, 30):
    rev = pur[pur.day < h].groupby("device_id").net.sum()
    t[f"rev_d{h}"] = rev.reindex(t.index).fillna(0)
    # the window is still open: no label yet
    t.loc[age_today < h, f"rev_d{h}"] = np.nan
```

The features are based on the groups from earlier in the chapter:

- **Intensity:** days active, sessions, minutes played, and distinct four-hour blocks.
- **Progress:** level attempts, wins, win rate, the highest level, and how often the player ran out of lives.
- **Spending:** the total, the count, the largest purchase, the day of the first purchase, and spending early and late in the week.
- **Source:** platform, country tier, and campaign.

We also include the coin balance on day 7. Gem Garden has no tutorial, friends, or teams, so there are no flags. LightGBM handles the categorical columns directly when they're stored as pandas categories.

A UA team cares the most about the "recent" installs, which are last week's campaigns, with only seven days of data and no labels. A real team would need to wait a year to check these predictions, but with the simulator, we can check them today.

### A Baseline That Sees Only Purchases

BG/NBD and Gamma-Gamma are the classical models for customer value.[^c27-fader-hardie] BG/NBD predicts how many more purchases a customer will make from three numbers: how many repeat purchases they've made, how recently, and how long they've been observed. Gamma-Gamma predicts the average value of those purchases. We fit both on first-week purchases, and they predict day-365 revenue with no behavioral features at all:

```python
bgf = BetaGeoFitter(penalizer_coef=0.01)
bgf.fit(tr.frequency, tr.recency, tr["T"])
ggf = GammaGammaFitter(penalizer_coef=0.01)
ggf.fit(rep.frequency, rep.monetary)
n_future = bgf.conditional_expected_number_of_purchases_up_to_time(
    horizon - WEEK, te.frequency, te.recency, te["T"])
value = ggf.conditional_expected_average_profit(
    te.frequency, te.monetary)
```

⟪btyd_sentence⟫ It's wrong for both spenders and non-spenders. ⟪btyd_detail⟫ BG/NBD assumes that a customer stays alive and keeps buying at a steady rate until they drop out, and Gem Garden's spenders buy most in their first weeks and then leave. The baseline also can't tell the engaged player who will start spending next month from the one who has already left, and this is why we need behavioral features.

### One Stage: Predicting D30 Revenue Directly

The first LightGBM model predicts day-30 revenue directly, with a Tweedie objective. The Tweedie distribution has a spike at zero and a long right tail, so it's commonly used when a target is mostly zeros with a few very large values:

```python
params = PARAMS | dict(objective="tweedie",
                       tweedie_variance_power=1.3)
single = _fit(params, train[FEATURES], train["rev_d30"],
              valid[FEATURES], valid["rev_d30"])
```

This model ranks well, but it's biased. ⟪single_sentence⟫ We tried other variance powers, and they moved the bias without removing it. It's easy to miss this type of error if you only look at ranking, so I'd recommend checking calibration before anything else.

### Two Stages: Will They Spend, and How Much

The two-stage model splits the problem as described earlier. The first stage is a classifier for the probability that a device spends anything by day 30. The second predicts how much, trained only on devices that did. For the amount, we use the approach from earlier in the chapter, where we cap the amount at $1,000, scale it to between 0 and 1, and fit it with a cross-entropy loss instead of squared error. LightGBM's `cross_entropy` objective takes labels from 0 to 1, so this is a one-line change:

```python
clf = _fit(PARAMS | dict(objective="binary"),
           train[FEATURES], (train[target] > 0).astype(int),
           valid[FEATURES], (valid[target] > 0).astype(int))
# the amount model sees only devices that spent
tr = train[train[target] > 0]
va = valid[valid[target] > 0]
scale = lambda y: np.minimum(y, AMOUNT_CAP) / AMOUNT_CAP
amt = _fit(PARAMS | dict(objective="cross_entropy",
                         min_data_in_leaf=50),
           tr[FEATURES], scale(tr[target]),
           va[FEATURES], scale(va[target]))

p_spend = clf.predict(X[FEATURES])
amount = amt.predict(X[FEATURES]) * AMOUNT_CAP
pred_d30 = p_spend * amount
```

⟪two_sentence⟫ Splitting the problem usually helps because each stage has an easier target, and we see this here.

Because the expected value is a product, the first stage's probabilities need to be accurate. If the classifier says 10%, about 10% of those devices should spend. A classifier that ranks well but is overconfident will inflate every prediction, so check its calibration on the test set before using the product. There are a few common causes for poor calibration. The first two are downsampling non-spenders and weighting classes to help the model learn, and you can correct for both of these after training. The third is drift, where newer cohorts behave differently from the ones that the model was trained on, so you should also check calibration on recent cohorts.

We also need to decide how to describe the campaign to the model. ⟪campaign_feature⟫ The difference is small here, but a UA team makes decisions about campaigns, so I'd recommend giving the model the campaign itself, in addition to its parts.

### From D30 to D365

Both LightGBM models predict day-30 revenue. To get day 365, we fit a cohort curve and multiply each device's prediction by the curve's day-365 to day-30 ratio, as described earlier.

The curve is cumulative net revenue per install by days since install, pooled across every cohort old enough to have reached each age. Older ages come from fewer cohorts, and by day 150, only the earliest installs have been around that long. To account for this, the fit weights each age by how many installs have reached it, and starts at day 7, after the install-day spike. We also fit the plateau curve in addition to the usual two:

```python
CURVES = {
    "power": lambda t, a, b: a * t ** b,
    "log": lambda t, a, b: a + b * np.log(t),
    # rises fast, then levels off at a
    "plateau": lambda t, a, k: a * t / (t + k),
}
c = curve[(curve.age >= min_age) & (curve.age <= max_age)]
params, _ = curve_fit(f, c.age, c.rev_per_install, p0=p0,
                      sigma=1 / np.sqrt(c.installs),
                      maxfev=10_000)
```

@tbl-ltv-ratios shows the day-365 to day-30 ratio that each curve gives, fit on more and more of the observed history. ⟪true_ratio_sentence⟫

⟪ratio_table⟫

⟪ratio_discussion⟫

If you use one curve for the whole game, then you'll miss a difference between campaigns. Players from committed campaigns stay longer, so more of their year comes after day 30. We can fit a plateau curve to each campaign's own installs, days 7 to 90, to get a ratio per campaign:

```python
for c, g in installs.groupby("campaign"):
    sub = {"installs": g, "purchases": purchases[
        purchases.device_id.isin(g.device_id)]}
    curve = cohort_curve(sub, TODAY)
    ratio[c] = m.d365_ratio(curve, "plateau", 90)
```

⟪campaign_ratio_sentence⟫ We then multiply each device's day-30 prediction by its campaign's ratio.

### What Drives the Model

If a UA team is going to act on a model, then you'll need to be able to explain it. SHAP values[^c27-lundberg-and] split each prediction into a contribution from each feature, so you can see what the model uses overall and how each feature changes a single prediction. For tree models they're fast and exact:

```python
sv = shap.TreeExplainer(clf).shap_values(sample[FEATURES])
```

@fig-ltv-shap-importance ranks the features in the spend classifier by
their average contribution. ⟪shap_sentence⟫

![The features that drive the spend classifier, ranked by mean absolute SHAP value.](../assets/ltv-shap-importance.png){#fig-ltv-shap-importance fig-pos="htbp" fig-alt="⟪alt_importance⟫"}

A dependence plot shows how one feature changes the prediction. @fig-ltv-shap-dependence plots the SHAP value for minutes played in the first week, for installs that haven't spent. ⟪dependence_sentence⟫ BG/NBD had no way to tell these players apart.

![How minutes played in week 1 change the predicted likelihood of spending, for installs with no spend in week 1.](../assets/ltv-shap-dependence.png){#fig-ltv-shap-dependence fig-pos="htbp" fig-alt="⟪alt_dependence⟫"}

It's important to remember that SHAP explains the model, and this isn't always the same as explaining the game. ⟪winrate_sentence⟫ In Gem Garden, a player who rarely loses rarely runs out of lives, and running out of lives is when players buy. This doesn't mean that you should make the levels harder. To find out whether harder levels earn more, and how much retention they cost, you'd need to run an experiment.

### Grading Against the Truth

LTV models are hard to evaluate, because the target is skewed and the errors that matter are in aggregate. The most practical guide that I know of is AlgoLift's published advice on validation.[^c27-algolift-ltv] It recommends checking for bias first, checking ranking, and finding out how small a cohort can be. It also recommends not relying on R² or mean squared error, because a few very large spenders dominate both, and being cautious about intervals. In AlgoLift's tests, intervals meant to hold 95% of outcomes held only about 50% to 60% of them.

With a backtest, like the one that we used at Zynga, you evaluate a model against the past. Here every device has a true expected LTV, so we can run each check against the truth, including for the recent installs that a real team would need to wait a year for.

**Bias.** @tbl-ltv-bias compares the day-365 predictions with the truth, averaged over the test and recent installs:

⟪bias_table⟫

⟪bias_discussion⟫

**Ranking.** @fig-ltv-deciles sorts installs into ten buckets by predicted
value and compares each bucket's average prediction with its average true
value. ⟪deciles_sentence⟫

![Mean predicted against mean true day-365 value, by decile of prediction, on log scales.](../assets/ltv-deciles.png){#fig-ltv-deciles fig-pos="htbp" fig-alt="⟪alt_deciles⟫"}

⟪multiplier_sentence⟫ This works for a campaign's total, because the top decile dominates it. It doesn't work for a decision about one player, such as whether to show ads to a likely non-spender or what value to send an ad partner. For these, I'd recommend using a nearer horizon or a ratio that differs by player, and evaluating it by decile.

**By campaign.** A UA team decides what to do with each campaign, so you should evaluate the model per campaign too. We roll up the two-stage predictions by campaign and divide by cost per install to get predicted ROAS. ⟪campaign_sentence⟫ @fig-ltv-campaign-roas plots each campaign's predicted ROAS against its true ROAS, with lines at 1.0. ⟪calls_sentence⟫

![Predicted against true day-365 ROAS for each paid campaign. Points in the top-right and bottom-left quadrants get the same scale or cut call as the truth.](../assets/ltv-campaign-roas.png){#fig-ltv-campaign-roas fig-pos="htbp" fig-alt="⟪alt_campaigns⟫"}

**How small can a cohort be?** Following AlgoLift's bootstrap, we draw random groups of installs of a given size and compare each group's mean prediction with its realized day-365 revenue, which is the revenue that those installs go on to earn. The calculation is a loop over random samples:

```python
for k in sizes:
    errs = []
    for _ in range(reps):
        i = rng.choice(len(t), k, replace=False)
        s = t.iloc[i]
        errs.append(abs(s[col].mean()
                        / s.realized_d365.mean() - 1))
    med[k] = float(np.median(errs))
```

You can run this on your own data, using cohorts that are old enough to have a full year of revenue. It gives you a minimum size for a campaign before its prediction is worth acting on, and this is one of the first questions that a UA team will ask about a new model. You can also use it to choose between daily and weekly reports. If a campaign needs 3,000 installs for a useful prediction and gets 100 a day, then a daily ROAS for that campaign is mostly noise, and it's better to report it over a month.

@fig-ltv-bootstrap shows the median error by group size. ⟪bootstrap_sentence⟫

![Median error of predicted day-365 LTV against realized revenue, by cohort size.](../assets/ltv-bootstrap.png){#fig-ltv-bootstrap fig-pos="htbp" fig-alt="⟪alt_bootstrap⟫"}

### The UA Report

A UA team doesn't work with device-level predictions. What it needs is a table with a row for each campaign, showing the installs, the cost, the predicted day-365 net revenue per install, the predicted ROAS, and the call. We can roll up the predictions with a group-by, and then add two flags based on the results above: calls within the model's error of break-even, and campaigns too small for their prediction to mean much.

```python
camp = t.groupby("campaign", observed=True).agg(
    installs=("device_id", "size"), cpi=("cpi", "first"),
    pred_ltv=("pred365_two", "mean"))
camp["pred_roas"] = camp.pred_ltv / camp.cpi
camp["call"] = np.where(camp.pred_roas >= 1, "scale", "cut")
camp["close_call"] = (camp.pred_roas - 1).abs() < margin
camp["too_small"] = camp.installs < min_installs
```

⟪report_sentence⟫ It's more useful to tell the team that a campaign should scale but is a close call than to make every recommendation sound certain. This type of report is also a good way to get a model adopted. A studio head doesn't need to understand the model, but they can follow a table of campaigns, the calls that the model would have made last quarter, and how those calls turned out. I'd recommend building this report as a portfolio project.

## When the Model Leaves the Building

You may also need to share an LTV model's output outside of the studio. Some studios send their predictions to ad partners, so that the partner's bidder can optimize for the same value that the studio uses.

This helps with the bidder's problem from earlier in the chapter. A demand-side platform (DSP) trains its value model on the revenue that it can observe, usually the first 7 days after install. A game with slow, steady monetization looks poor on that label, even when its players are worth a lot over a year. A studio can fix this by sending the DSP its own predicted day-365 value for each install that it bought. These are sometimes called boosted labels, where the studio's long-horizon prediction replaces or scales up the DSP's 7-day label. The bidder then learns to find players who are valuable over a year, instead of only in their first week.

Ad platforms offer versions of this too. In one published example, a studio sent predicted LTV from its MMP to Facebook's value optimization campaigns, configured as ranges of value.[^c27-appsflyer-rocket] On iOS, much of this has to pass through the 6-bit conversion value in Apple's postbacks, which we'll cover in the next chapter.

When you share a model this way, errors have a bigger impact. If the model is biased, every partner using its output learns the wrong signal, and campaigns across all of them drift toward the wrong players. Gem Garden's model is an example of how this could happen, because it's right for campaigns and wrong for most single devices, and a partner gets single devices. A model that's shared outside the studio needs the same monitoring as one that runs inside the game (@sec-red-alerts).

## Buy or Build

Many studios buy LTV predictions from a vendor. Vendors such as AlgoLift built LTV platforms for game publishers. Vungle acquired AlgoLift in 2020,[^c27-vungle-vungle] and Vungle merged with Liftoff the next year.[^c27-liftoff-vungle] The methods in this chapter are based on my work at Zynga and in ad tech, but they're a general approach and don't describe any one company's model.

A vendor gives you a model that works on day one and a team that has seen many games. If you own the model, then you control the features, the labels, and the horizon, and you can change them when the game changes. This is most useful when player behavior shifts suddenly. The team behind *Magic: The Gathering Arena* described taking its LTV model through four versions in a single year, starting with only about three months of data and then adjusting to the pandemic's shift in player behavior.[^c27-dylan-rogerson]

Both of my in-housing projects started with a vendor's model as the baseline, which was Sonamine's at Sony Online Entertainment and AlgoLift's at Zynga (@sec-building-a-great-data-team). In both cases, we used a backtest to decide whether to build.

## Frontier Methods

There are a few newer approaches to LTV prediction to consider:

- **Sequence embeddings for early LTV:** a pretrained player embedding, like the ones in @sec-player-features-at-portfolio-scale, summarizes the first day of play better than hand-picked counts, and can be used as the input to a ZILN head or a gradient-boosted model. King and KTH's player2vec learns this kind of representation from players' event sequences.[^c27-player2vec] I've written about transformers for mobile user acquisition, where a similar approach predicts conversions from early sequences.[^c27-transformers-ua]
- **Multi-task models:** one network predicting retention, payer
  conversion, and spend together, sharing a player representation. I've
  described running a multi-task conversion model on precomputed
  transformer embeddings at ad-tech scale.[^c27-dnn-embeddings]
- **Temporal difference targets:** training on a later model's prediction
  rather than waiting for the actual label, an approach Pocket Gems has
  described.[^c27-pocket-gems]
- **The question to answer with the simulator:** how much earlier a
  sequence model can estimate LTV to a given accuracy, compared with the
  baselines, graded against true LTV.

::: {.callout-tip title="Try it on Gem Garden"}
Run the walkthrough on ⟪try_installs⟫ simulated installs:

```bash
docker compose run --rm try 27
```

With a tenth of the chapter's installs, the day-30 models have less to
learn from, and their errors can cancel in ways the chapter's run doesn't
show. Grade each step on its own, as the chapter does. Then change one
decision at a time and grade every change against the true LTV, not only
the realized revenue. Fit the cohort curve on days 7 to
21 instead of 7 to 90, and count how many scale or cut calls change. Fit
separate curves for installs that spent in their first week and those that
didn't, and see whether the deciles move closer to the diagonal. Replace
the two LightGBM stages with a small network and a zero-inflated lognormal
loss, and check its calibration at day 30. Build the features from the
first three days instead of seven, and see how much the campaign ranking
suffers for acting four days earlier.

:::

## Conclusion

An LTV model is used to make budget decisions, and you need to make these long before the labels mature. Splitting the prediction into whether a player will spend and how much makes each part easier, and you can get to a long horizon by predicting a nearer target and extrapolating with a cohort curve. The curve's shape needs to fit the game. For Gem Garden, where most revenue arrives early, a power curve would have scaled campaigns that lose money, and a plateau curve fit by campaign made ⟪calls_short⟫.

When building your own model, split the training table by the calendar, so that the model only sees what existed on the training day. Then check for bias and ranking per campaign, and look closely at the campaigns near break-even. At Zynga, a backtest showed that the in-house model was closer to the actuals, and this is what drove adoption across the studios.

We now have a model that predicts what a player is worth. In the next chapter, we'll use it for user acquisition, and look at how installs get credited to the campaigns that brought them.

[^c27-steve-collins]: Steve Collins (King), "Integrating AI into the Game," UXDX 2023. <!-- https://uxdx.com/session/integrating-ai-into-the-game-king-games-journey-of-technological-transformation/ -->
[^c27-wang-liu]: Wang, Liu, and Miao, "A Deep Probabilistic Model for Customer Lifetime Value Prediction" (ZILN), 2019. <!-- https://arxiv.org/abs/1912.07753 -->
[^c27-tamara-levy]: Tamara Levy (Kongregate), "Lifetime Value: The Long Tail of Mid-Core Mobile Games," GDC 2017. <!-- https://blog.kongregate.com/gdc-talk-lifetime-value-and-the-long-tail-of-mid-core-games -->
[^c27-vungle-game]: Vungle, "Game Developer Meets ROAS Goals With Over 95% Accurate LTV Predictions," 2020. <!-- https://vungle.com/success-story/game-developer-meets-roas-goals-with-over-95-percent-accurate-ltv-predictions/ -->
[^c27-russell-ovans]: Russell Ovans, *Game Analytics: Retention and Monetization in Free-to-Play Mobile Games*, 2023. <!-- https://play.google.com/books/reader?id=sv5gEQAAQBAJ -->
[^c27-algolift-pitfalls]: AlgoLift, "Pitfalls of modeling LTV and how to overcome them," 2020. <!-- https://www.appsflyer.com/blog/overcoming-ltv-modeling-pitfalls/ -->
[^c27-wang-et]: Wang et al., "DCN V2: Improved Deep & Cross Network," 2020. <!-- https://arxiv.org/abs/2008.13535 -->
[^c27-burelli-predicting]: Burelli, "Predicting Customer Lifetime Value in Free-to-Play Games," 2022. <!-- https://arxiv.org/abs/2209.12619 -->
[^c27-ben-weber]: Ben Weber, *Machine Learning in Mobile AdTech*, 2026. <!-- https://bgweber.github.io/AdtechBook/ -->
[^c27-fader-hardie]: Fader, Hardie, and Lee, "'Counting Your Customers' the Easy Way: An Alternative to the Pareto/NBD Model," 2005. <!-- https://doi.org/10.1287/mksc.1040.0098 -->
[^c27-lundberg-and]: Lundberg and Lee, "A Unified Approach to Interpreting Model Predictions," 2017. <!-- https://arxiv.org/abs/1705.07874 -->
[^c27-algolift-ltv]: AlgoLift, "LTV forecasts: testing, validation and error analysis," 2020. <!-- https://www.adjust.com/blog/ltv-forecasts-with-algolift/ -->
[^c27-appsflyer-rocket]: AppsFlyer, "Rocket Studio," customer story. <!-- https://www.appsflyer.com/es/customers/rocket-studio/ -->
[^c27-vungle-vungle]: Vungle, "Vungle Acquires AlgoLift," 2020. <!-- https://vungle.com/news/vungle-acquires-algolift-a-leading-marketing-intelligence-platform-for-mobile-advertising/ -->
[^c27-liftoff-vungle]: Liftoff and Vungle, "Liftoff and Vungle Join Forces to Form Leading Independent Mobile Growth Platform," 2021. <!-- https://vungle.com/news/liftoff-and-vungle-join-forces-to-form-leading-independent-mobile-growth-platform/ -->
[^c27-dylan-rogerson]: Dylan Rogerson (Wizards of the Coast), "Lifetime Value in the Time of Covid," GDC 2021. <!-- https://www.gdcvault.com/play/1027112 -->
[^c27-player2vec]: Wang et al. (King and KTH), "player2vec: A Language Modeling Approach to Understand Player Behavior in Games," 2024. <!-- https://arxiv.org/abs/2404.04234 -->
[^c27-pocket-gems]: Pocket Gems, "How We Strengthened Our Approach to Predicting Lifetime Value," 2020. <!-- https://medium.com/pocket-gems/how-we-strengthened-our-approach-to-predicting-lifetime-value-960a8e35c158 -->
[^c27-transformers-ua]: Ben Weber, "Transformers for Mobile User Acquisition," Medium. <!-- https://medium.com/p/f3816d8b0c41 -->
[^c27-dnn-embeddings]: Ben Weber, "Using DNN Embedding Models in PySpark at AdTech Scale," Medium. <!-- https://medium.com/p/8f8fdd00fc17 -->
