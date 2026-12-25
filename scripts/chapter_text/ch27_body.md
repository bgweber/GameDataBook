This chapter starts with why lifetime value matters and how I brought LTV prediction in house at Zynga. Then it covers the decisions behind an LTV model: what to predict, how to deal with labels you can't wait for, and which features help. Finally it builds one on a year of Gem Garden's simulated players, explains it with SHAP, and grades it against every player's true LTV.

A player installs your game today. A year from now, that player will have
spent nothing, a few dollars, or a few thousand. Lifetime value (LTV) is
the total revenue a player brings in over a window of time. Predicting it
early is one of the most useful things a game data team does, because it
sets how much you can afford to spend to find more players like them.

I've worked on that number from both sides of the purchase. At Zynga, I led
the effort to bring LTV prediction in house, for the studios to plan user
acquisition.
Later, at Chartboost and Aarki, I built the models on the other side, which
decide which players to acquire for a game and how much to pay for them. On
either side, a prediction made a few days after install stands in for
spending that nobody will see for months, and money moves on it.

## In-Housing LTV

<!-- Ben's account (Dec 23): in-housing LTV prediction is the story; he
owned development and deployment end to end; it won mostly on backtests
against AlgoLift ("predictions were better, closer to actuals"); he
doesn't know AlgoLift's method; studio heads had to be convinced. For Ben:
build details (Ben, Dec 23): one and two year horizons, with curve
fitting supporting other horizons; curve fitting from a nearer target to
the long one; the early version was single stage; a model per game; a
daily batch on Databricks; nothing public-safe on later versions. And
Ben (Dec 23): adoption was part of a larger effort to make performance
marketing more data driven; the data spoke for itself and drove adoption.
Don't mention Zynga's executives. The due diligence version for Peak and
Rollic is told in Ch 28 (Ben, Dec 23). -->

In 2019, Zynga had a choice to make about LTV. AlgoLift, a vendor that
predicted LTV for mobile game publishers, offered a platform the studios
could adopt as it was. The other option was to build our own. I led the
initial effort to bring LTV prediction in house and owned the model end to
end, from the first prototype through deployment. The model has been
iterated on and improved in the years since.

Most of the work was building the algorithm. We built a model for each
game, and each predicted a player's revenue over one year and over two.
The first version was a single-stage model that predicted a nearer target
from the first days of play. Curve fitting turned that prediction into the
long one. The curves could give other horizons too, so a team that needed
a different window didn't need a new model. The model ran as a daily batch
job on Databricks.

Every choice was tested the same way, with a backtest. We scored past
cohorts as if their installs were new, using only the data that existed at
the time. Their revenue had already happened, so each prediction could be
compared with what the cohort actually spent. AlgoLift's predictions for the same cohorts went through
the same comparison. I don't know the details of how AlgoLift made its
predictions. What mattered was that ours were closer to the actuals.

The model was part of a larger effort to make Zynga's performance
marketing more data driven. The backtest was the evidence, and the data
spoke for itself. We were able to drive adoption of the in-house model
across the studios. Getting a model adopted by the teams that spend the
budget is a large part of building an LTV model that matters.

This chapter builds an LTV model in the same order: decide what to predict,
build it, backtest it, and make the case per campaign, where the budget is
spent. Gem Garden adds one thing my backtests never had. The simulator
knows each player's true LTV, so every choice can be graded against the
truth, not only against one realized year.

## Why LTV Matters: Paying for Growth

Most mobile games grow by buying players. A studio runs ads on ad networks
and social platforms, and each install from those ads has a cost. This is
user acquisition (UA), and for many games it's the main lever for growth.
@sec-user-acquisition-and-attribution covers how installs are attributed to
campaigns and how to compare channels.

UA only works if the players you buy are worth more than they cost. That
makes LTV the ceiling on what you can spend. If players from a campaign are
predicted to spend $4 each over a year and an install costs $2, the
campaign can scale. If an install costs $6, it should be cut back.

The catch is time. You can't wait a year to find out what a cohort was
worth, because by then you've spent the budget. King's CTO has described
this decision directly. The studio sets UA spend from what it expects
players to spend over roughly 18 to 24 months, and it compares predicted
LTV with acquisition cost. Then it doubles down on the channels,
campaigns, and partners where the prediction comes out ahead. The goal is to make that decision in
as short a window as possible.[^c27-steve-collins]

UA isn't the only use. LTV predictions also drive:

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

The ad tech side of this has a book of its own. The bidders and auctions
that sell those installs are the subject of *Machine Learning in Mobile
AdTech*,[^c27-ben-weber] which covers value prediction from the buyer's
side in depth.

## Two Kinds of Value Prediction

The same problem shows up on both sides of an ad auction, with different
data. The bidder buying the install and the game that receives it each
predict its value, from what each one can see.

**In the bidder.** An ad tech company bidding on an impression predicts how
much in-app purchase (IAP) or in-app advertising (IAA) revenue an install
will bring in within a short window, usually 7 days and sometimes 30. The
device hasn't installed the game yet, so there is no activity in the app to
use. The model works from what's known about the device: its model, its
country, and its past activity, which can include spending in other apps
when the bidder's company also runs a monetization SDK in those apps. The
bidder needs a prediction for every impression, in real time, so it doesn't
overpay.

**In the game.** A game's LTV model predicts value after install. It has
much more to work with: the attribution events the game sends to its mobile
measurement partner (MMP), the game's own telemetry, and any purchases in
the first days. But it has to predict much further out, often one to
three years, from only a week of data.

The bidder's task is harder in one way, because it has no in-game data. The
game's task is harder in another, because its horizon is so long. Most of
the methods carry over between the two. This chapter focuses on the game's
side.

## What to Predict

### One prediction or two

The simplest model predicts total revenue in a window directly: from what
we know at install, how much will this device spend by day 7? Revenue is a
hard target, though. Most players spend nothing, and a few spend a great
deal, so a single regression has to fit a spike at zero and a long tail at
once.

A common alternative, and the one I've used most, splits the prediction
into two stages:

1. **Will the player spend?** A classification model predicts the
   probability that the device makes a purchase in the window.
2. **If so, how much?** A regression model, trained only on spenders,
   predicts the amount.

Multiplying the two gives the expected value for the window. Each stage is
an easier problem, and each can be checked on its own.

A practical trick helps with the second stage. Even though it's a
regression, a logistic model can work better. Cap purchase amounts at a
ceiling, say $1,000, and scale them to the range 0 to 1. A logistic
regression (or any model with a sigmoid output) can then be fit to the
scaled amount with a cross-entropy loss. In my experience, this often beats
linear regression for spend amounts. It suffers when amounts span a very
wide range, because the cap squeezes the top of the distribution, but
that's rarely a problem for a single game's LTV.

A third option is a single model with a loss built for this shape of data.
The zero-inflated lognormal (ZILN) loss predicts the probability of
spending and the distribution of the amount together in one
network.[^c27-wang-liu] It's the deep learning version of the two-stage
idea.

All of this is about purchases. Revenue from in-app advertising (IAA) has a
different shape. Far more players see ads than ever make a purchase, so an
ad revenue target has far fewer zeros and a much shorter tail, and a
single-stage regression is often enough for it. Ad LTV is also easier to
predict, because ad revenue follows activity. A player who plays more
sessions sees more ads, so features that measure how intensely a player
plays, such as sessions per day and time played, tend to rank at the top of
an ad model's feature importance.

For a hybrid game, the usual approach is to train separate IAP and IAA
models and add their predictions. At Zynga, we kept separate LTV curves
for purchases and for ads. While I was there, *Words with Friends* was our
main ad-monetized game, but more games now show ads as part of a hybrid
strategy, so most LTV systems need both.

### Labels you can't wait for

A model is trained on labels, and an LTV label isn't known until the window
closes. For a 7-day target, that's a short wait. There are two common ways
to handle it:

- **Lag the training data.** Train only on installs at least 7 days old,
  whose labels are complete, and add each day's newly matured installs to
  the training set.
- **Use partial labels.** Predict day-7 revenue from day 1, and use the
  revenue the MMP has already reported as a partial label for installs that
  haven't matured yet.

For a game, the wait is the real problem. If the target is day-365 revenue,
mature labels arrive a year after install, and a new game would have no
labels at all for its first year. And the shape of the year varies a lot
from game to game (@fig-ltv-shapes). Some games earn most of their revenue
in the first few weeks. Others earn slowly for months, from a small group
of spenders who keep buying, or from ads. Kongregate's analysis of its
mid-core games, for example, made the case that retention after day 30 is a
key lever for revenue.[^c27-tamara-levy] In a game like that, much of the
year's value comes after the window a day-30 model sees.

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

The choice of curve matters more than how precisely it's fit. Power and
logarithmic curves are the usual choices, and both keep rising for as long
as you extend them. That suits a game with a long tail. A front-loaded game
needs a curve that levels off, such as a plateau curve, which rises fast
and then flattens toward a ceiling. Gem Garden is front-loaded. ⟪front_loaded⟫

@fig-ltv-extrapolation fits all three curves to the same 30 days of Gem
Garden's revenue, from the walkthrough later in this chapter. All three
match the first month closely. By day 365, ⟪fit30_sentence⟫ A UA team using
the power curve would scale campaigns that lose money. The data from the
first month can barely tell the curves apart, so the choice has to come
from older cohorts, other games, or both. Here the simulator knows the
answer. In a real game, you find out a year later.

![Extrapolating from day 30 to day 365. Power, log, and plateau curves fit the same 30 days of revenue, then diverge. The true curve is known only because the data is simulated.](../assets/ltv-extrapolation.png){#fig-ltv-extrapolation fig-alt="⟪alt_extrapolation⟫"}

The simpler version of step 2 is a single coefficient: a historical
multiplier from day-7 to day-365 revenue. Some studios use exactly
that.[^c27-vungle-game] A fitted curve is better because it can be refit as
cohorts age, and it can differ by platform, country, or campaign.

Without history, the curve's shape is an assumption. Two sources help. Data
from a soft launch gives early cohorts to fit. Data from similar games,
such as earlier match-3 titles from the same studio, gives a starting shape
to use until the new game has its own.

## Device-Level and Cohort-Level Models

There are two ways to build an LTV model:

- **Device-level models** predict a value for each device. They can use
  everything known about a player, and they're required for any decision
  about one player, such as a bid or whether to show ads.
- **Cohort-level models** predict the value of a group, such as all
  installs from one campaign on one day. Curve fitting and survival
  analysis both work here. They're simpler and more robust, and they're
  good for tuning budgets in aggregate. They can't personalize anything.

Most of my work has been with device-level models, rolled up to cohorts for
UA decisions. For the cohort-level approach in depth, including LTV built
from retention and ARPDAU curves and ROAS predicted from a cohort's first
week, see Ovans's *Game Analytics*.[^c27-russell-ovans] The two kinds also
check each other. A cohort model is a useful reference for the sum of
device-level predictions, a point AlgoLift makes in its writing on
validation (below).

Different users of LTV need different granularity. AlgoLift's guidance
pairs each use case with a level and a window: campaigns of a few hundred
to a thousand users over the first two weeks for marketing automation,
countries or platforms over quarters or years for finance, and individual
users over days for CRM.[^c27-algolift-pitfalls] One model rarely serves
all of them equally well.

## One Model or Many

A studio with several games has a choice. It can build a model for each
game, or a universal model trained on all of them. I started with
game-specific models and now lean toward universal models, at least for
device-level predictions. A universal model sees far more data, and a new
game benefits from what the others have learned.

Platform is a different matter. It can make sense to build separate models
for iOS and Android, because the data and telemetry differ between them,
and some features exist on one platform and not the other.

## Features

The features that predict LTV fall into a few groups. The first four come
from what the player does in the game, and the last from where the install
came from.

**Events.** A game-specific model can use the game's own actions, such as
how many levels a player has attempted. A universal model needs features
that mean the same thing in every game, so the MMP events have to be
standardized into a shared schema: level reached, joined a guild or clan,
completed the tutorial. Chapter 16 covers building features like these
across a portfolio.

**Intensity.** How much a player plays matters more than any single action.
Good intensity features include the number of distinct days played in the
first week, and the number of four-hour blocks in which the player was
active. The second captures players who come back several times a day.

**Spending.** If a player has already spent, those features will likely be
the strongest in the model. Use totals, daily amounts, and running totals
by day, so the model can see whether spending is speeding up or slowing
down.

**Flags.** Yes-or-no signals of intent: did the player finish the tutorial,
add a friend, or open the store and browse the purchase options without
buying?

**Source.** Where the install came from: platform, country, and the
campaign that bought it. Players from different campaigns can behave alike
in their first week and still differ later.

## Model Families

For the device-level model, I've used random forests and XGBoost to predict
day-30 revenue from day-7 data as a single stage. Now I would lean toward
decomposing the problem into the spend and amount tasks, and possibly
training one model that learns both tasks at once.

With enough data, neural networks are worth exploring. A deep and cross
network (DCN-v2) learns interactions between features without hand-built
crosses.[^c27-wang-et] A universal model can learn an embedding for each
game, so games share most of the network but keep their own offsets. Even
so, ensembles of trees are hard to beat on tabular data like this, and
they're the baseline any network has to clear.

Two classical baselines are also worth running. The BG/NBD and Gamma-Gamma
models predict repeat purchases and their value from each player's purchase
history alone. They need no features, and they're a useful reference for
what behavior adds. The walkthrough below runs both. For a broader survey
of LTV methods and the challenges specific to free-to-play games, see
Burelli's overview.[^c27-burelli-predicting]

## Building the Model

This section builds the model the rest of the chapter describes, from a
table of installs to a ROAS report a UA team could act on. It compares
three approaches: a classical baseline that sees only purchases, a
single-stage LightGBM model, and the two-stage model. Each is graded
against the true LTV of every device.

The chapter shows only the code that carries an idea. The full pipeline,
including data loading, plotting, and the boilerplate around training, is
in `code/ch27/` in the repository. `python code/ch27/ltv.py` reproduces
every number below, and `python scripts/figures/ch27_figures.py` redraws
the figures.

### A Year of Gem Garden's Installs

The data comes from the player simulator, with the hidden players from the
calibration chapter. ⟪installs_sentence⟫ Every install plays a full
year from its install day, with lives, coins, and purchases. The studio sees one run of that year. The simulator
also plays each device's year again four more times from its day 7, with
fresh luck, and true LTV is the average over the five runs. It's an
expected value, not one lucky or unlucky year.

The results rest on a few assumptions, set in `code/ch27/simdata.py`:

- **Campaigns** differ only in platform and in how committed their players
  are, the simulator's intent shift. Real campaigns also differ in country
  mix, creative, and fraud.
- **Costs per install** are made up. I set them after a first run so that
  campaigns land on both sides of break-even, several of them close to it.
  They're small, from ⟪cpi_min⟫ to ⟪cpi_max⟫, because Gem Garden's economy
  is small.
- **Revenue** is purchases only, net of the store's 30%. The game shows no
  ads.
- **Players** are the simulator's, and most of them leave within a couple
  of months, which is what makes the year front-loaded.

The data has the shape that makes LTV hard. ⟪shape_sentence⟫

### The Training Table

Every model starts from the same table: one row per install, with features
from the first seven days and labels for later revenue. Two rules keep this
table honest.

**Split by install date, not at random.** The model will be used on
installs it has never seen, from days that haven't happened yet. A random
split puts installs from the same days in training and testing, and the
test score comes out better than the model will ever do in use. So the
split follows the calendar:

```python
TODAY = 150                # the day the models are trained
TRAIN = (0, 80)            # install days used for training
VALID = (80, 90)           # early stopping
TEST = (90, 120)           # D30 labels matured by TODAY
RECENT = (120, TODAY - 7)  # a week of data, no labels yet
```

**Only use what has been observed by "today."** A purchase is visible only
if it happened before the day the model is trained. A label exists only if
its window has closed. An install that is 20 days old has no day-30 label
yet, and treating its revenue so far as the label would teach the model
that players spend less than they do.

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

The features are the groups from earlier in the chapter. Intensity of play
covers days active, sessions, minutes played, and distinct four-hour
blocks. Progress covers level attempts, wins, win rate, the highest level,
and how often the player ran out of lives. First-week spending covers the
total, the count, the largest purchase, the day of the first purchase, and
spending early and late in the week. The source is platform, country tier,
and campaign, plus the coin balance on day 7. Gem Garden has no tutorial,
friends, or teams, so there are no flags. LightGBM handles the categorical
columns directly when they're stored as pandas categories.

The "recent" installs are the ones a UA team cares about most: last week's
campaigns, with only seven days of data and no labels. A real team can't
grade predictions for them for a year. The simulator can grade them today.

### A Baseline That Sees Only Purchases

BG/NBD and Gamma-Gamma are the classical models for customer
value.[^c27-fader-hardie] BG/NBD predicts how many more purchases a
customer will make from three numbers: how many repeat purchases they've
made, how recently, and how long they've been observed. Gamma-Gamma
predicts the average value of those purchases. Fit both on first-week
purchases, and they predict day-365 revenue with no behavioral features at
all:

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

⟪btyd_sentence⟫ It fails in both directions. ⟪btyd_detail⟫ BG/NBD assumes
a customer stays alive and keeps buying at a steady rate until they drop
out, and Gem Garden's spenders buy most in their first weeks and then
leave. The baseline also can't tell the engaged player who will start
spending next month from the one who has already left. That's what
behavioral features add.

### One Stage: Predicting D30 Revenue Directly

The first LightGBM model predicts day-30 revenue directly, with a Tweedie
objective. The Tweedie distribution has a spike at zero and a long right
tail, which makes it the usual choice for a target that's mostly zeros with
a few very large values:

```python
params = PARAMS | dict(objective="tweedie",
                       tweedie_variance_power=1.3)
single = _fit(params, train[FEATURES], train["rev_d30"],
              valid[FEATURES], valid["rev_d30"])
```

It ranks well, but it's biased. ⟪single_sentence⟫ Trying other variance
powers moves the bias without removing it. This is the kind of error the
grading step exists to catch, and the reason to check calibration before
anything else.

### Two Stages: Will They Spend, and How Much

The two-stage model splits the problem as described earlier. The first
stage is a classifier for the probability that a device spends anything by
day 30. The second predicts how much, trained only on devices that did. For
the amount, the model uses the trick from earlier in the chapter: cap the
amount at $1,000, scale it to between 0 and 1, and fit it with a
cross-entropy loss rather than squared error. LightGBM's `cross_entropy`
objective takes labels from 0 to 1, so it's a one-line change:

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

⟪two_sentence⟫ Splitting the problem helped here for the reason it usually
does. Each stage has an easier target.

Because the expected value is a product, the first stage's probabilities
have to mean what they say. If the classifier says 10%, about 10% of those
devices should spend. A classifier that ranks well but is overconfident
inflates every prediction, so check its calibration on the test set before
trusting the product. Calibration usually breaks in a few predictable ways:
downsampling non-spenders or weighting classes to help the model learn, and
drift as newer cohorts behave differently from the ones the model was
trained on. The first two can be corrected after training. The third is a
reason to check calibration on recent cohorts, not only once.

One choice in the features mattered more than expected. ⟪campaign_feature⟫
A campaign is the unit a UA team acts on, so give the model the campaign
itself, not only its parts.

### From D30 to D365

Both LightGBM models predict day-30 revenue. To get day 365, the pipeline
fits a cohort curve and multiplies each device's prediction by the curve's
day-365 to day-30 ratio, as described earlier.

The curve is cumulative net revenue per install by days since install,
pooled across every cohort old enough to have reached each age. Older ages
come from fewer cohorts. By day 150, only the earliest installs have been
around that long. So the fit weights each age by how many installs have
reached it, and starts at day 7, after the install-day spike. The plateau
curve sits beside the usual two:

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

The table shows the day-365 to day-30 ratio each curve gives, fit on more
and more of the observed history. ⟪true_ratio_sentence⟫

⟪ratio_table⟫

⟪ratio_discussion⟫

One curve for the whole game hides a difference between campaigns. Players
from committed campaigns stay longer, so more of their year comes after
day 30. Fitting a plateau curve to each campaign's own installs, days 7 to
90, gives a ratio per campaign:

```python
for c, g in installs.groupby("campaign"):
    sub = {"installs": g, "purchases": purchases[
        purchases.device_id.isin(g.device_id)]}
    curve = cohort_curve(sub, TODAY)
    ratio[c] = m.d365_ratio(curve, "plateau", 90)
```

⟪campaign_ratio_sentence⟫ The pipeline multiplies each device's day-30
prediction by its campaign's ratio.

### What Drives the Model

A model that a UA team will act on needs to be explainable. SHAP
values[^c27-lundberg-and] split each prediction into a contribution from
each feature, so you can see what the model relies on overall and how each
feature moves a single prediction. For tree models they're fast and exact:

```python
sv = shap.TreeExplainer(clf).shap_values(sample[FEATURES])
```

@fig-ltv-shap-importance ranks the features in the spend classifier by
their average contribution. ⟪shap_sentence⟫

![The features that drive the spend classifier, ranked by mean absolute SHAP value.](../assets/ltv-shap-importance.png){#fig-ltv-shap-importance fig-pos="htbp" fig-alt="⟪alt_importance⟫"}

A dependence plot shows how one feature moves the prediction.
@fig-ltv-shap-dependence plots the SHAP value for minutes played in the
first week, for installs that haven't spent. ⟪dependence_sentence⟫ These
are the players BG/NBD couldn't tell apart.

![How minutes played in week 1 change the predicted likelihood of spending, for installs with no spend in week 1.](../assets/ltv-shap-dependence.png){#fig-ltv-shap-dependence fig-pos="htbp" fig-alt="⟪alt_dependence⟫"}

One caution. SHAP explains the model, not the game. ⟪winrate_sentence⟫ In
Gem Garden, a player who rarely loses rarely runs out of lives, and running
out of lives is when players buy. Don't read that as "make the levels
harder." Whether harder levels earn more, and at what cost to retention, is
a question for an experiment, not for a model's explanation.

### Grading Against the Truth

LTV models are hard to grade, because the target is skewed and the errors
that matter are in aggregate. AlgoLift's published advice on validation is
the most practical guide I know of.[^c27-algolift-ltv] In short: check for
bias first, check ranking, find out how small a cohort can be, don't lean
on R² or mean squared error (a few very large spenders dominate both), and
be humble about intervals. In AlgoLift's tests, intervals meant to hold 95%
of outcomes held only about 50% to 60% of them.

A backtest, like the one at Zynga, grades a model against the past. Here
every device has a true expected LTV, so each check can be run against the
truth, including for the recent installs that a real team couldn't grade
for a year.

**Bias.** Averaged over the test and recent installs, the day-365
predictions compare with the truth as follows:

⟪bias_table⟫

⟪bias_discussion⟫

**Ranking.** @fig-ltv-deciles sorts installs into ten buckets by predicted
value and compares each bucket's average prediction with its average true
value. ⟪deciles_sentence⟫

![Mean predicted against mean true day-365 value, by decile of prediction, on log scales.](../assets/ltv-deciles.png){#fig-ltv-deciles fig-pos="htbp" fig-alt="⟪alt_deciles⟫"}

⟪multiplier_sentence⟫ That's fine for a campaign's total, which the top
decile dominates. It's wrong for any decision about one player, such as
whether to show ads to a likely non-spender or what value to send an ad
partner. For those, use a nearer horizon or a ratio that differs by
player, and grade it by decile.

**By campaign.** The decision a UA team makes is per campaign, so grade per
campaign too. Rolling the two-stage predictions up by campaign and dividing
by cost per install gives predicted ROAS. ⟪campaign_sentence⟫
@fig-ltv-campaign-roas plots each campaign's predicted ROAS against its
true ROAS, with lines at 1.0. ⟪calls_sentence⟫

![Predicted against true day-365 ROAS for each paid campaign. Points in the top-right and bottom-left quadrants get the same scale or cut call as the truth.](../assets/ltv-campaign-roas.png){#fig-ltv-campaign-roas fig-pos="htbp" fig-alt="⟪alt_campaigns⟫"}

**How small can a cohort be?** Following AlgoLift's bootstrap, the pipeline
draws random groups of installs of a given size and compares each group's
mean prediction with its realized day-365 revenue, the revenue those
installs actually go on to earn. @fig-ltv-bootstrap shows the median error
by group size. ⟪bootstrap_sentence⟫

![Median error of predicted day-365 LTV against realized revenue, by cohort size.](../assets/ltv-bootstrap.png){#fig-ltv-bootstrap fig-pos="htbp" fig-alt="⟪alt_bootstrap⟫"}

### The UA Report

The output a UA team uses isn't a device-level prediction. It's a table:
for each campaign, the installs, the cost, the predicted day-365 net
revenue per install, the predicted ROAS, and the call. Rolling the
predictions up is a group-by, and the grading above adds two flags: calls
within the model's error of break-even, and campaigns too small for their
prediction to mean much.

```python
camp = t.groupby("campaign", observed=True).agg(
    installs=("device_id", "size"), cpi=("cpi", "first"),
    pred_ltv=("pred365_two", "mean"))
camp["pred_roas"] = camp.pred_ltv / camp.cpi
camp["call"] = np.where(camp.pred_roas >= 1, "scale", "cut")
camp["close_call"] = (camp.pred_roas - 1).abs() < margin
camp["too_small"] = camp.installs < min_installs
```

⟪report_sentence⟫ A report that says "scale, but this one is close" is more
useful than one that says "scale" with false confidence. It's also the
report that persuades. A studio head doesn't need to follow the model, but
can follow a table of campaigns, the calls the model would have made last
quarter, and how those calls turned out. Building that report is this
chapter's portfolio project.

## When the Model Leaves the Building

An LTV model often isn't only for internal use. Some studios share their
predictions with ad partners, so the partner's bidder can optimize for the
same value the studio uses.

Recall the bidder's problem from earlier in the chapter. A demand-side
platform (DSP) trains its value model on the revenue it can observe,
usually the first 7 days after install. A game with slow, steady
monetization looks poor on that label, even when its players are worth a
lot over a year. A studio can fix this by sending the DSP its own predicted
day-365 value for each install it bought. These are sometimes called
boosted labels: the DSP's 7-day label, replaced or scaled up by the
studio's long-horizon prediction. The bidder then learns to find players
who are valuable over a year, not only in their first week.

Ad platforms offer versions of this too. In one published example, a studio
sent predicted LTV from its MMP to Facebook's value optimization campaigns,
configured as ranges of value.[^c27-appsflyer-rocket] On iOS, much of this
has to pass through the 6-bit conversion value in Apple's postbacks, which
the next chapter takes up.

This raises the stakes. If the model is biased, every partner using its
output learns the wrong signal, and campaigns across all of them drift
toward the wrong players. Gem Garden's model shows one way this goes wrong:
it's right for campaigns and wrong for most single devices, and a partner
gets single devices. A model that's shared outside the studio needs the
same monitoring as one that runs inside the game (@sec-red-alerts).

## Buy or Build

LTV is one of the most common models to buy. Vendors such as AlgoLift built
LTV platforms for game publishers. Vungle acquired AlgoLift in
2020,[^c27-vungle-vungle] and Vungle merged with Liftoff the next
year.[^c27-liftoff-vungle] The methods in this chapter come from my work at
Zynga and in ad tech, but they're a general approach, not a description of
any one company's model.

What a vendor gives you is a model that works on day one and a team that
has seen many games. What owning the model gives you is control over the
features, the labels, and the horizon, and the ability to change them when
the game changes. That ability matters most when player behavior shifts
suddenly. The team behind *Magic: The Gathering Arena* described taking its
LTV model through four versions in a single year, starting with only about
three months of data and then adjusting to the pandemic's shift in player
behavior.[^c27-dylan-rogerson]

Both of my in-housing projects started from a vendor's model as the
baseline to beat, Sonamine's at Sony Online Entertainment and AlgoLift's at
Zynga (@sec-building-a-great-data-team). In both, a backtest made the case
for building.

## Frontier Methods

Pointers to the state of the art:

- **Sequence embeddings for early LTV:** a pretrained player embedding
  (Chapter 16) summarizes the first day of
  play better than hand-picked counts, and feeds a ZILN head or a
  gradient-boosted model. King and KTH's player2vec learns this kind of
  representation from players' event sequences.[^c27-player2vec] I've
  written about transformers for mobile user acquisition, where the same
  idea predicts conversions from early sequences.[^c27-transformers-ua]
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

*Status: runs today on simulated Gem Garden players, about ⟪try_minutes⟫
minutes. The chapter's numbers come from 200,000 installs (`python
code/ch27/simdata.py`, about ⟪ref_minutes⟫ minutes on two cores, then
`python code/ch27/ltv.py`). Tested with the tools image (Python 3.11, LightGBM 4.7.0,
shap 0.51.0, lifetimes 0.11.3).*

:::

## Conclusion

An LTV model is judged by the budget decisions it supports, and those
decisions have to be made long before the labels mature. Splitting the
prediction into whether a player will spend and how much makes each part
easier, and long horizons come from predicting a nearer target and
extrapolating with a cohort curve. The curve's shape has to fit the game.
On Gem Garden's front-loaded year, a power curve would have scaled
campaigns that lose money, and a plateau curve fit by campaign made ⟪calls_short⟫.
The training table is built by the calendar, so the model only sees what
existed on the training day. Grading is for bias and ranking per campaign,
where the money is spent, and the close calls near break-even matter most.
At Zynga, a backtest showed the in-house model was closer to the actuals,
and that evidence drove adoption across the studios.

The model says what a player is worth. Next, we use it to buy players: user
acquisition, and how installs get credited to the campaigns that brought
them.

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
