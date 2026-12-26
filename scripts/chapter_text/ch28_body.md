Once you can predict what a player is worth, you can use this to decide how much to pay for one. We'll start this chapter with an approach that I proposed at Zynga for measuring iOS campaigns, which was ahead of what ad networks could use at the time and is now becoming common practice. We'll then look at the two ways that a paid install gets credited to a campaign, device-level attribution and Apple's privacy-limited postbacks, and compare three ways to set the postback's conversion value on Gem Garden's simulated players. We'll use a geo holdout test to separate the installs that a campaign is credited with from the ones that it caused. We'll finish with yield curves, which tell us how much to spend on each network, and how to split a budget across games.

## Ahead of the Postback

Apple's App Tracking Transparency (ATT) asks iOS players whether an app may track them across other companies' apps. For the players who say no, a studio can't tie an install to the ad that brought it. Apple's privacy-preserving alternative is SKAdNetwork, now continued as AdAttributionKit. It sends a postback for each install instead, with the campaign and a 6-bit conversion value, which is a number from 0 to 63 that the app sets in its first days. The app gets to decide what this number means.

At Zynga, I proposed a way to set this value that didn't ship. An LTV model would take the mobile measurement partner's real-time callbacks for an install and update its predicted LTV as the player played through the conversion window. We would then encode the prediction in the 6-bit value on an exponential scale, sending the closest value. One scale would cover everything from a hypercasual game, earning cents from ads, to a slots game, where a player can spend hundreds of dollars. The idea was encouraging, but it ran into practical limits. The biggest was that ad networks had to work with our custom encoding, which was hard to arrange, and Zynga used simpler approaches at the time.

Looking back, I was too early with this idea. AppsFlyer's chief product officer wrote in 2020 that ad networks need to translate the conversion value to optimize for each app's goals, so whoever sets it must integrate with every network.[^c28-af-owner] A year later, Singular's CTO called encoding conversion values in real time from predicted LTV the ideal, while acknowledging it was challenging.[^c28-singular]

This has become much easier since then. Adjust converts a predicted LTV into a conversion value and decodes it again for reporting.[^c28-adjust-pltv] AppsFlyer lets an app upload a mapping that gives each conversion value its own range of revenue, so any scale, exponential included, can be decoded for the networks.[^c28-af-decode] Adjust's guide for Meta's value optimization asks for revenue ranges, at least four of them, all 63 values, and a 24-hour window.[^c28-meta] Studios also already space their revenue buckets unevenly. AppsFlyer found that 84% of games map conversion values to revenue,[^c28-af-mapping] and Homa Games split its revenue distribution into 63 slices of equal revenue, one per value.[^c28-homa] The difference with a fixed exponential scale is that you don't have to refit it per game, so every title in a portfolio reports value on the same terms. I think that this idea is worth another look, and we'll test it on Gem Garden in this chapter.

## From LTV to ROAS

A UA team makes decisions about campaigns. For each one, we sum the LTV model's predictions over its installs and divide by what the installs cost, which gives return on ad spend (ROAS). A campaign that returns more than it costs can grow, and one that returns less should shrink. The UA report in the last chapter has this information, with a flag for calls that are too close to break-even to trust.

You can run the same calculation over time to see how a UA program pays back. If you fit a cohort curve to each month's installs and roll up the curves, you can see when the spend comes back and how much of it ever does. This is a useful way to evaluate any studio's UA, including a studio that you might acquire.

There are two problems to solve before you can trust ROAS. The first is finding out which campaign brought each install, which on iOS is often only partly possible. The second is finding out whether the campaign caused the install at all. We'll cover both of these, and then look at how much to spend.

## How a Paid Install Is Credited

@fig-ua-measurement-paths shows the two ways that this works. On Android, and for iOS players who allow tracking, the mobile measurement partner (MMP) matches the install to the ad's click by device, and the game's server sends every later purchase with the same identifiers. This is called device-level attribution, and it's what we used for the LTV model. For every other paid iOS install, the studio gets a postback. The device sets the conversion value during a window after install, and the postback arrives later, so it can't be tied back to a player. Apple includes the fine 6-bit value only when enough installs share the postback's campaign and source. With fewer, it carries a coarse value (low, medium, or high). With fewer still, it carries no value at all.[^c28-aak]

![Two ways a paid install is credited. Device-level data ties purchases to a player and a campaign; a postback carries only the campaign and a value set in the first days, when enough installs share it.](../assets/ua-measurement-paths.png){#fig-ua-measurement-paths fig-alt="Diagram. A paid install box on the left splits into two paths. The upper path, device-level, covers Android and the 30% of iOS players who allow tracking, and leads to the MMP and server, which see device IDs, the campaign, and every purchase. The lower path, the postback, covers every paid iOS install with a 6-bit value set on the device in the first two days and sent later, and leads to the ad network and MMP, which get the campaign and the value only if the campaign had enough installs that day."}

Gem Garden's simulator gives every install a true LTV, so we can compare both approaches on the same players. We'll use the simulated installs from the last chapter and these assumptions, set in `code/ch28/ua.py`:

- **Opt-in.** ⟪opt_in⟫ of iOS players allow tracking, which is the same setting that we used for the identity layer. They're chosen at random, so they're a fair sample of each campaign.
- **The window.** The conversion value is set from the first ⟪window⟫ days of play. We leave out the postback's later windows.
- **Crowd anonymity.** A campaign's postbacks for a day carry the fine
  value with at least ⟪fine⟫ installs that day, a coarse value with at
  least ⟪coarse⟫, and nothing below that. Apple doesn't publish its
  thresholds, so these are made up.

The test covers the ⟪ios_installs⟫ paid iOS installs from install days 90 to 143, which are the installs that we used to evaluate the LTV model. ⟪truth_sentence⟫

## Setting the Conversion Value

We need to pick a value that represents what a player is worth, using only the first few days. We'll compare three ways to do this:

- **Two-day revenue in $1 steps.** This is the simplest mapping, with value 1 for $1, value 2 for $2, and so on.
- **Two-day revenue on the exponential scale.** The scale from my proposal:
  value 0 for nothing, value 1 for up to five cents, and values 2 to 63
  spaced evenly in logarithm between $0.05 and $500.
- **Predicted LTV on the exponential scale.** The two-stage LTV model,
  trained on the first two days of play from devices the studio can see,
  predicts each install's year, and the prediction goes on the same scale.

The scale only takes a few lines of code. Each step is ⟪step⟫ larger than the one before it. If we decode a value to the middle of its range, it's never off by more than ⟪rounding⟫, at any level of spending:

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

The two revenue mappings report two-day revenue, so the decoder multiplies each campaign's average by the ratio from day 2 to day 365, measured on older installs that the studio can see. The predicted-LTV mapping doesn't need a ratio, since it already predicts the year. @tbl-ua-postbacks shows the results for each one, along with the opted-in players alone.

⟪tbl_postbacks⟫

⟪postback_sentence⟫ @fig-ua-postback-errors shows the errors for each campaign.

![Error in each iOS campaign's value per install, by how it was measured, against the simulator's true LTV.](../assets/ua-postback-errors.png){#fig-ua-postback-errors fig-pos="htbp" fig-alt="⟪alt_postbacks⟫"}

The last two rows of @tbl-ua-postbacks combine the two sources of data, and they have the best results. The opted-in players are a random sample of each campaign, so the MMP sees both their seven-day prediction and the value that their postback would have carried. We can use the ratio between the two, per campaign, to correct the postbacks for the campaign, which the device didn't know. ⟪calibration_sentence⟫ This approach uses the postbacks for volume, and the opted-in players for calibration.

For a small studio, the thresholds matter more than the scale. ⟪small_sentence⟫

## Attributed Is Not Incremental

Attribution tells you which campaign gets credit for an install, but it doesn't tell you whether the install would have happened anyway. For example, a player may be about to search the store for a match-3 game, see an ad first, and tap it, and the ad gets the credit. A campaign that finds many players like this looks better than it is. The share of installs that an ad network caused is called its incrementality, and you can't measure it with attribution.

Gem Garden's simulator doesn't know why a player installs, so we set the incremental share of each network as an assumption in `code/ch28/ua.py`, from ⟪incr_min⟫ to ⟪incr_max⟫. ⟪incr_sentence⟫

You can measure incrementality with a randomized test. In a geo holdout, you turn off the network's ads in a random set of regions, and compare installs in those regions with the rest, before and during the test.[^c28-geo] This is similar to the random sample of payers that we used to measure the discount, but for regions. The simulation spreads installs over ⟪geos⟫ regions of similar size and runs two designs for each network, ⟪short_desc⟫ and ⟪long_desc⟫. ⟪geo_sentence⟫ @fig-ua-incrementality shows the results for the longer test.

![Left, each network's ROAS over a year as attributed and as caused by its ads. Right, the share of installs each network caused, estimated by a geo holdout (dots, with 95% intervals) and the truth (bars).](../assets/ua-incrementality.png){#fig-ua-incrementality fig-pos="htbp" fig-alt="⟪alt_incr⟫"}

A test this size can find a network that's far off, but it can't detect smaller differences. A bigger game has more installs per region, so it would get narrower intervals from the same design.

## Yield Curves

We can now look at how much to spend. Each network's return falls as its budget grows, because a network shows the ads to its best-matched players first, and each additional dollar reaches players who are less likely to install or to pay. If you plot a network's ROAS against its weekly spend, the points fall along a curve. A common practice is to fit this curve with a straight line through the inverse:

$$
\frac{1}{\text{ROAS}} = a + b\,x, \qquad \text{ROAS}(x) = \frac{1}{a + b\,x}
$$

where $x$ is the weekly budget and each point is one week of history. The fit is an ordinary linear regression on 1/ROAS, and it gives a smooth curve that only goes down. The first dollar returns $1/a$, and $b$ sets how fast the return falls.

Not every fit gives a usable curve. It needs $0 < a < 1$ and $b > 0$. With $b \le 0$, the return never falls, so the curve sets no limit. With $a \le 0$, the return goes to infinity at small budgets. With $a \ge 1$, even the first dollar returns less than a dollar, so the network should get nothing. When you get an unusable fit, it often means that the budget never varied enough to show the decline, so I'd recommend varying budgets on purpose.

We can get two budgets from this curve. The first is break-even, where average ROAS is 1, which is at $x = (1 - a)/b$. However, when deciding how much to spend, you want to know what the next dollar returns, and the average doesn't tell you this. Revenue is $x/(a + bx)$, so the next dollar returns $a/(a + bx)^2$, and profit is greatest where this reaches 1:

$$
x^\ast = \frac{\sqrt{a} - a}{b}
$$

which is always below break-even. Between the two, the network still earns back its spend on average, but every additional dollar loses money. Revenue as a function of spend, $x/(a + bx)$, is also the same plateau curve that we used in the last chapter, which rises fast and levels off at $1/b$.

We give each of Gem Garden's six networks a true curve that falls with spend, which is an assumption in `code/ch28/ua.py` with a different steepness for each. The UA team sees ⟪weeks⟫ weeks of history per network, with budgets that varied around their current level, and ROAS measured on each week's installs' realized revenue, scaled by the incremental share from the geo test. ⟪viable_sentence⟫ @fig-ua-yield-curves shows one network's weeks with its fit and true curve, and each network's spend under three plans.

![Left, one network's weekly ROAS against its weekly spend, with the fitted and true curves. Right, each network's weekly spend now, at the fitted curves' profit point, and at the true curves'.](../assets/ua-yield-curves.png){#fig-ua-yield-curves fig-pos="htbp" fig-alt="⟪alt_yield⟫"}

⟪plans_sentence⟫

⟪extrapolation_sentence⟫

⟪attributed_sentence⟫

You can use the same method to split a budget across a portfolio of games. With a usable curve for each title, you spend where the next dollar earns the most, until every title's next dollar earns the same. Each title's budget then has a closed form, $(\sqrt{a/\lambda} - a)/b$, where $\lambda$ is that shared return, and a one-dimensional search finds the $\lambda$ whose budgets add up to the total. If a title's curve isn't usable, then we leave it out until there's data to fit it. When the total isn't fixed, $\lambda = 1$ gives the most profit. I'd use these curves as one input to a budget, because they don't know about a launch, a season, or a game's plans.

## Frontier Methods

Here are some ways to improve on the measurements in this chapter:

- **Media mix models.** When you can't use attribution or tests, a regression of revenue on spend by channel over time estimates each channel's effect, with carryover and diminishing returns built in.[^c28-mmm] A yield curve is a one-channel version, and you can calibrate a model of all channels together with geo tests.
- **Continuous geo experiments.** Rotating which regions are held out, period after period, gives you a running measure of incrementality instead of one test.[^c28-geo-periodic]
- **Predicted value at the bidder.** You can also send the same predicted LTV to a network or its bidder, and use it to set bids, which I cover in *Machine Learning in Mobile AdTech*.[^c28-adtech]
- **The question to answer with the simulator:** how a conversion value
  scale fit per game compares with a fixed exponential one across a
  portfolio of games with very different spending.

## First-Time Pitfalls

**Parsing campaign names.** Gem Garden's campaigns are named like `net_a_ios`, and an early version of the code took the network as everything before the first underscore. Every network became `net`, and a comparison in the last chapter ran on this broken column. We didn't notice until we got to the yield curves, which group by network and failed. If the MMP or the ad network provides the network, platform, and country, then store them as their own columns instead of parsing them out of names.

::: {.callout-tip title="Try it on Gem Garden"}
Run the LTV walkthrough and this chapter's on ⟪try_installs⟫
simulated installs:

```bash
docker compose run --rm try 28
```

With a tenth of the installs, every campaign is a small studio's campaign. You should expect most postbacks to carry a coarse value or none, and few networks to get a usable yield curve from weeks that are this noisy. Then change one assumption at a time in `code/ch28/ua.py` and see which conclusions change. Raise the opt-in rate and see how much calibration improves, or lower the fine threshold. Swap the exponential scale for 63 equal-revenue slices fit to Gem Garden, which is Homa's approach, and compare the errors. Give the yield curves a year of history instead of half a year, and see whether more networks get a usable fit.

:::

## Conclusion

To decide how to buy players, you need to know three things about each campaign: what its players are worth, which installs it really brought, and how its return falls as it spends more. On iOS, part of the first one comes from a 6-bit value set on the device. For Gem Garden, predicted LTV on a fixed exponential scale was the closest to the truth, once we calibrated it with the players who allow tracking. This is the same approach that I proposed at Zynga before ad networks could use it.

Attribution credits a campaign with installs that it didn't cause, and you need a test, such as a geo holdout, to find out how many. You can then fit a yield curve, a line through 1/ROAS, to find where the next dollar stops paying, and for Gem Garden this was far below what we were spending.

This completes Part V, where we looked at who pays and what they're worth. In Part VI, we'll run a live game, starting with the events and sales that change these numbers from week to week.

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
