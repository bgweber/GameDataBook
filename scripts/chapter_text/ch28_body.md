This chapter turns LTV into decisions about buying players. It starts with an idea I proposed at Zynga for measuring iOS campaigns, which was ahead of what ad networks could use at the time and is now becoming common practice. Then it follows a paid install through the two ways it gets credited to a campaign, device-level attribution and Apple's privacy-limited postbacks, and compares three ways to set the postback's conversion value on Gem Garden's simulated players. It separates the installs a campaign is credited with from the ones it caused, with a geo holdout test. It ends with yield curves, which say how much to spend on each network, and how to split a budget across games.

## Ahead of the Postback

<!-- Ben (Dec 23): the story is his proposal that didn't ship, framed as
getting ahead of things: it's now good practice, and Zynga leaned on more
basic approaches at the time. Zynga's own conversion value schema is not
described. -->

Apple's App Tracking Transparency (ATT) asks iOS players whether an app may
track them across other companies' apps. For the players who say no, a
studio can't tie an install to the ad that brought it. Apple's
privacy-preserving alternative is SKAdNetwork, now continued as
AdAttributionKit. It sends a postback for each install instead, carrying
the campaign and a 6-bit conversion value, a number from 0 to 63 that the
app sets in its first days. What that number means is up to the app.

At Zynga, I proposed a way to set it that didn't ship. An LTV model would
take the mobile measurement partner's real-time callbacks for an install
and update its predicted LTV as the player played through the conversion
window. The prediction would be encoded in the 6-bit value on an
exponential scale, sending the closest value. One scale would cover
everything from a hypercasual game, earning cents from ads, to a slots
game, where a player can spend hundreds of dollars. The idea was
encouraging, but it ran into practical limits. The biggest was that ad
networks had to work with our custom encoding, which was hard to arrange.
Zynga leaned on simpler approaches at the time.

In hindsight, I got ahead of things. AppsFlyer's chief product officer
wrote in 2020 that ad networks need to translate the conversion value to
optimize for each app's goals, so whoever sets it must integrate with
every network.[^c28-af-owner] A year later, Singular's CTO called encoding
conversion values in real time from predicted LTV the ideal, while
acknowledging it was challenging.[^c28-singular] Since then the pieces have
arrived. Adjust converts a predicted LTV into a conversion value and
decodes it again for reporting.[^c28-adjust-pltv] AppsFlyer lets an app
upload a mapping that gives each conversion value its own range of
revenue, so any scale, exponential included, can be decoded for the
networks.[^c28-af-decode] Adjust's guide for Meta's value optimization
asks for revenue ranges, at least four of them, all 63 values, and a
24-hour window.[^c28-meta] And studios already space their revenue buckets
unevenly. AppsFlyer found that 84% of games map conversion values to
revenue,[^c28-af-mapping] and Homa Games split its revenue distribution
into 63 slices of equal revenue, one per value.[^c28-homa] What's
distinctive about the fixed exponential scale is that it doesn't have to
be refit per game, so every title in a portfolio reports value on the
same terms. The idea is worth reconsidering, and this chapter tests it on
Gem Garden.

## From LTV to ROAS

A UA team's decisions are about campaigns. For each one, the LTV model's
predictions are summed over its installs and divided by what the
installs cost, which gives return on ad spend (ROAS). A campaign that
returns more than it costs can grow, and one that returns less should
shrink. The last chapter's UA report is that table, with a flag for calls too
close to break-even to trust.

The same arithmetic, run over time, shows how a UA program pays back. Fit
a cohort curve to each month's installs, roll the curves up, and you can
see when the spend comes back and how much of it ever does. That makes it
a way to judge any studio's UA, your own or one you might
acquire.

Two things stand between the LTV model and a trustworthy ROAS. The first
is knowing which campaign brought each install, which on iOS is often only
partly possible. The second is knowing whether the campaign caused the
install at all. The rest of the chapter takes them in turn, then asks how
much to spend.

## How a Paid Install Is Credited

@fig-ua-measurement-paths shows the two paths. On Android, and for iOS
players who allow tracking, the mobile measurement partner (MMP) matches
the install to the ad's click by device, and the game's server sends every
later purchase with the same identifiers. That's device-level attribution,
and it's what the LTV model used. For every other paid iOS install, the
studio gets a postback. The device sets the conversion value during a
window after install, and the postback arrives later, so it can't be tied
back to a player. Apple includes the fine 6-bit value only when enough
installs share the postback's campaign and source. With fewer, it carries
a coarse value (low, medium, or high). With fewer still, it carries no
value at all.[^c28-aak]

![Two ways a paid install is credited. Device-level data ties purchases to a player and a campaign; a postback carries only the campaign and a value set in the first days, when enough installs share it.](../assets/ua-measurement-paths.png){#fig-ua-measurement-paths fig-alt="Diagram. A paid install box on the left splits into two paths. The upper path, device-level, covers Android and the 30% of iOS players who allow tracking, and leads to the MMP and server, which see device IDs, the campaign, and every purchase. The lower path, the postback, covers every paid iOS install with a 6-bit value set on the device in the first two days and sent later, and leads to the ad network and MMP, which get the campaign and the value only if the campaign had enough installs that day."}

Gem Garden's simulator gives every install a true LTV, so both paths can be
graded on the same players. The comparison uses the last chapter's simulated
installs and these assumptions, set in `code/ch28/ua.py`:

- **Opt-in.** ⟪opt_in⟫ of iOS players allow tracking, the identity layer's
  setting. They're chosen at random, so they're a fair sample of each
  campaign.
- **The window.** The conversion value is set from the first ⟪window⟫ days
  of play. The postback's later windows are left out.
- **Crowd anonymity.** A campaign's postbacks for a day carry the fine
  value with at least ⟪fine⟫ installs that day, a coarse value with at
  least ⟪coarse⟫, and nothing below that. Apple doesn't publish its
  thresholds, so these are made up.

The test covers the ⟪ios_installs⟫ paid iOS installs from install days 90
to 143, the installs the LTV model was graded on. ⟪truth_sentence⟫

## Setting the Conversion Value

The value has to stand for what a player is worth, from only the first
days. This section compares three ways to set it:

- **Two-day revenue in $1 steps.** Value 1 for $1, value 2 for $2, and so
  on, the plainest mapping.
- **Two-day revenue on the exponential scale.** The scale from my proposal:
  value 0 for nothing, value 1 for up to five cents, and values 2 to 63
  spaced evenly in logarithm between $0.05 and $500.
- **Predicted LTV on the exponential scale.** The two-stage LTV model,
  trained on the first two days of play from devices the studio can see,
  predicts each install's year, and the prediction goes on the same scale.

The scale takes a few lines. Each step is ⟪step⟫ larger than the one before
it. Decoding a value to the middle of its range is never off by more than
⟪rounding⟫, at any level of spending:

```python
MIN_VAL, MAX_VAL = 0.05, 500.0
R = (MAX_VAL / MIN_VAL) ** (1 / 61)   # 61 steps, CV 2 to 63
THRESH = np.array([0.0, 0.0001] +
                  [MIN_VAL * R ** (i - 2) for i in range(2, 64)])

def encode_exp(v):
    """The highest CV whose lower bound is at or below v."""
    cv = np.searchsorted(THRESH, v, side="right") - 1
    return np.where(v <= 0, 0, np.maximum(cv, 1))
```

The two revenue mappings report two-day revenue, so the decoder multiplies
each campaign's average by the ratio from day 2 to day 365, measured on
older installs the studio can see. The predicted-LTV mapping needs no
ratio, since it already predicts the year. @tbl-ua-postbacks grades each
one, beside the opted-in players alone.

⟪tbl_postbacks⟫

⟪postback_sentence⟫

![Error in each iOS campaign's value per install, by how it was measured, against the simulator's true LTV.](../assets/ua-postback-errors.png){#fig-ua-postback-errors fig-pos="htbp" fig-alt="⟪alt_postbacks⟫"}

The last two rows of @tbl-ua-postbacks combine the paths, and they're the
best of all. The opted-in players are a random sample of each campaign, so
the MMP sees both their seven-day prediction and the value their postback
would have carried. The ratio between the two, per campaign, corrects the
postbacks for what the device couldn't know, which campaign it came from.
⟪calibration_sentence⟫ The postbacks give volume, and the opted-in
players give calibration.

The thresholds matter more than the scale for a small studio. ⟪small_sentence⟫

## Attributed Is Not Incremental

Attribution says which campaign gets credit for an install. It doesn't
say whether the install would have happened anyway. Players who were about
to search the store for a match-3 game, saw an ad first, and tapped it are
credited to the ad. A campaign that finds many such players looks better
than it is. The share of installs an ad network caused is its
incrementality, which attribution can't measure.

Gem Garden's simulator doesn't know why a player installs, so the
incremental share of each network is an assumption, set in
`code/ch28/ua.py`, from ⟪incr_min⟫ to ⟪incr_max⟫. ⟪incr_sentence⟫

A randomized test can measure it. In a geo holdout, the network's ads are
turned off in a random set of regions, and installs in those regions are
compared with the rest, before and during the test.[^c28-geo] It's the
same idea as the random sample of payers that measured the discount,
applied to regions. The simulation spreads installs over ⟪geos⟫ regions of similar
size and runs two designs for each network, ⟪short_desc⟫ and ⟪long_desc⟫.
⟪geo_sentence⟫

![Left, each network's ROAS over a year as attributed and as caused by its ads. Right, the share of installs each network caused, estimated by a geo holdout (dots, with 95% intervals) and the truth (bars).](../assets/ua-incrementality.png){#fig-ua-incrementality fig-pos="htbp" fig-alt="⟪alt_incr⟫"}

A test this size can find a network that's far off, and not much finer
than that. A bigger game has more installs per region and gets narrower
intervals from the same design.

## Yield Curves

The last question is how much to spend. Each network's return falls as
its budget grows, because a network shows the ads to its best-matched
players first, and each extra dollar reaches players less likely to
install or to pay. Plot a network's ROAS against its weekly spend, and the
points fall along a curve. A common practice is to fit that curve with a
straight line through the inverse:

$$
\frac{1}{\text{ROAS}} = a + b\,x, \qquad \text{ROAS}(x) = \frac{1}{a + b\,x}
$$

where $x$ is the weekly budget and each point is one week of history. The
fit is an ordinary linear regression on 1/ROAS, and the curve it gives is
smooth and only goes down. Each parameter means something. The first
dollar returns $1/a$, and $b$ sets how fast the return falls.

Not every fit gives a usable curve. It needs $0 < a < 1$ and $b > 0$.
With $b \le 0$, the return never falls, so the curve sets no limit. With
$a \le 0$, the return runs off to infinity at small budgets. And with
$a \ge 1$, even the first dollar returns less than a dollar, and the
network should get nothing. An unusable fit often means the budget never
varied enough to show the decline, which is a reason to vary budgets on
purpose.

The curve gives two budgets. Break-even, where average ROAS is 1, is at
$x = (1 - a)/b$. But the decision depends on the next dollar, not the
average. Revenue is $x/(a + bx)$, so the next dollar returns
$a/(a + bx)^2$, and profit is greatest where that reaches 1:

$$
x^\ast = \frac{\sqrt{a} - a}{b}
$$

which is always below break-even. Between the two, the network still
earns back its spend on average, but every extra dollar loses money.
Revenue as a function of spend, $x/(a + bx)$, is also the plateau curve
from the last chapter, rising fast and leveling off at $1/b$. Revenue saturates
with spend the way it saturates with time.

Gem Garden's six networks each get a true curve that falls with spend, an
assumption in `code/ch28/ua.py` with a different steepness for each. The
UA team sees ⟪weeks⟫ weeks of history per network, with budgets that
varied around their current level, and ROAS measured on each week's
installs' realized revenue, scaled by the incremental share from the geo
test. ⟪viable_sentence⟫ @fig-ua-yield-curves shows one network's weeks with
its fit and true curve, and each network's spend under three plans.

![Left, one network's weekly ROAS against its weekly spend, with the fitted and true curves. Right, each network's weekly spend now, at the fitted curves' profit point, and at the true curves'.](../assets/ua-yield-curves.png){#fig-ua-yield-curves fig-pos="htbp" fig-alt="⟪alt_yield⟫"}

⟪plans_sentence⟫

⟪extrapolation_sentence⟫

⟪attributed_sentence⟫

The same rule splits a budget across a portfolio of games. With a usable
curve for each title, spend where the next dollar earns most, until every
title's next dollar earns the same. Each title's budget then has a closed
form, $(\sqrt{a/\lambda} - a)/b$, where $\lambda$ is that shared return,
and a one-dimensional search finds the $\lambda$ whose budgets add up to
the total. A title whose curve isn't usable drops out until there's data
to fit it. When the total isn't fixed, $\lambda = 1$ gives the most profit.
The curves are an input to the budget, not a replacement for it. They know
nothing of a launch, a season, or a game's plans.

## Frontier Methods

Pointers to the state of the art:

- **Media mix models.** Where neither attribution nor tests reach, a
  regression of revenue on spend by channel over time estimates each
  channel's effect, with carryover and diminishing returns built
  in.[^c28-mmm] A yield curve is a one-channel version, and a model of all
  channels together can calibrate against geo tests.
- **Continuous geo experiments.** Rotating which regions are held out,
  period after period, gives a running measure of incrementality rather
  than one test.[^c28-geo-periodic]
- **Predicted value at the bidder.** The same predicted LTV, sent to a
  network or its bidder, can set what it bids. *Machine Learning in Mobile
  AdTech* covers that side.[^c28-adtech]
- **The question to answer with the simulator:** how a conversion value
  scale fit per game compares with a fixed exponential one across a
  portfolio of games with very different spending.

## First-Time Pitfalls

**Parse campaign names with care.** Gem Garden's campaigns are named like
`net_a_ios`, and an early version of the code took the network as
everything before the first underscore. Every network became `net`, and a
comparison in the last chapter ran on that broken column before the yield curves
here, which group by network, failed loudly. Store the network, platform,
and country as their own columns when the MMP or the ad network provides
them, rather than parsing them out of names.

::: {.callout-tip title="Try it on Gem Garden"}
Run the LTV walkthrough and this chapter's on ⟪try_installs⟫
simulated installs:

```bash
docker compose run --rm try 28
```

With a tenth of the installs, every campaign is a small studio's
campaign. Expect most postbacks to carry a coarse value or none. Expect
few networks to get a usable yield curve from weeks that noisy. Then
change one assumption at a time in `code/ch28/ua.py` and watch which
conclusions move. Raise the opt-in rate and see how much calibration
improves. Lower the fine threshold. Swap the exponential scale for 63
equal-revenue slices fit to Gem Garden, Homa's approach, and compare the
errors. Give the yield curves a year of history instead of half a year,
and see whether more networks get a usable fit.

*Status: runs today on simulated Gem Garden players, about ⟪try_minutes⟫
minutes, most of it the LTV walkthrough's simulation. Tested with the tools image
(Python 3.11, LightGBM 4.7.0).*

:::

## Conclusion

Buying players well takes three numbers per campaign: what its players
are worth, which installs it really brought, and how its return falls as
it spends more. On iOS, the first comes partly through a 6-bit value set
on the device. On Gem Garden, predicted LTV on a fixed exponential scale
came closest to the truth once calibrated with the players who allow
tracking. That's the idea I proposed at Zynga before ad networks could use
it. Attribution credits a campaign with installs it didn't cause, and only
a test, such as a geo holdout, can say how many. And a yield curve, a line
fit through 1/ROAS, says where the next dollar stops paying, which on
Gem Garden was far below what was being spent.

This ends Part V's question of who pays and what they're worth. Part VI
runs the live game: the events and updates that change those numbers week
by week, and the alerts that say when something has broken.

[^c28-af-owner]: Barak Witkowski (AppsFlyer), "Who should own the conversion value in SKAdNetwork?," August 25, 2020. <!-- https://www.appsflyer.com/blog/mobile-marketing/skadnetwork-conversion-value-ios-14 -->
[^c28-singular]: John Koetsier (Singular), "Making SKAdNetwork performant," quoting Eran Friedman, August 20, 2021. <!-- https://www.singular.net/blog/making-skadnetwork-performant-fingerprinting/ -->
[^c28-adjust-pltv]: Adjust, "Predictive lifetime value," help center. <!-- https://help.adjust.com/en/article/pltv -->
[^c28-af-decode]: AppsFlyer, "SKAN CV decode (map your CV to events)," help center. <!-- https://support.appsflyer.com/hc/en-us/articles/360014696297 -->
[^c28-meta]: Adjust, "SKAdNetwork Meta integration," help center. <!-- https://help.adjust.com/en/article/skad-facebook-integration -->
[^c28-af-mapping]: Shani Rosenfelder (AppsFlyer), "SKAdNetwork conversion value mapping data shows gaps between gaming and non-gaming apps," December 27, 2021. <!-- https://www.appsflyer.com/blog/trends-insights/skadnetwork-conversion-value-mapping/ -->
[^c28-homa]: Khanh Nguyen (Homa Games), "Navigating SKAdNetwork: Build Your Game's Conversion Schema in 4 Easy Steps," April 10, 2024. <!-- https://medium.com/homa-engineering/navigating-skadnetwork-build-your-games-conversion-schema-in-4-easy-steps-96074acf7f65 -->
[^c28-aak]: Apple, "AdAttributionKit," developer documentation. <!-- https://developer.apple.com/documentation/adattributionkit -->
[^c28-geo]: Jon Vaver and Jim Koehler (Google), "Measuring Ad Effectiveness Using Geo Experiments," 2011. <!-- https://research.google/pubs/measuring-ad-effectiveness-using-geo-experiments/ -->
[^c28-mmm]: Yueqing Wang, Jim Koehler, and others (Google), "Bayesian Methods for Media Mix Modeling with Carryover and Shape Effects," 2017. <!-- https://research.google/pubs/bayesian-methods-for-media-mix-modeling-with-carryover-and-shape-effects/ -->
[^c28-geo-periodic]: Jon Vaver and Jim Koehler (Google), "Periodic Measurement of Advertising Effectiveness Using Multiple-Test-Period Geo Experiments," 2012. <!-- https://research.google/pubs/periodic-measurement-of-advertising-effectiveness-using-multiple-test-period-geo-experiments/ -->
[^c28-adtech]: Ben Weber, *Machine Learning in Mobile AdTech*, 2026. <!-- https://bgweber.github.io/AdtechBook/ -->
