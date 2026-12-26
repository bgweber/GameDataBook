In Part V, we'll use the analytics loop to focus on the players who pay, and the first question is who should get an offer. This chapter covers two types of models that are easy to confuse. A propensity model predicts who will do something, such as buy, while an uplift model predicts whose behavior an offer will change.

We'll start with how we brought this work in house at Sony Online Entertainment, first for new subscribers and then for renewals. We'll then follow the same steps for Gem Garden's paying players over three quarters, with a personal discount in place of a subscription offer. The steps are a purchase model, then a random sample, then an uplift model. The simulator knows what each player would have done without the offer, so we can evaluate every targeting rule on the revenue that it really added. The chapter ends with public case studies, and with when a propensity score is all that a team needs.

In @sec-retention-and-churn, I introduced the models that we used to target subscription discounts at Sony Online Entertainment. We used the discounts for two purposes. One was turning free players into new subscribers, and the other was keeping subscribers from letting their membership lapse. Our baseline for both was Sonamine, a vendor of predictive scores for games. SOE's player relationship team had segmented players by payer status, membership, engagement, and Sonamine's scores for who would convert or buy again soon.[^c25-soe]

We built a first-purchase conversion model in house and tested it against Sonamine's, mostly by backtesting and comparing AUC. Ours was slightly more accurate, and it cost nothing in vendor fees, so we brought the work in house. Nick Lim, Sonamine's CEO, said that this wasn't surprising. We had built a model for one job, new subscribers in our games, while Sonamine had to serve many clients and couldn't give each model the same attention. Zynga's LTV model came in house in a similar way, which I'll cover in @sec-predicting-ltv.

Renewals were harder. We wanted to offer the discount only to subscribers who would lapse without it. This is an uplift question, and we couldn't build an uplift model at first, because a model of how players respond to an offer needs data on players who got the offer. We started with a churn model instead. Each month, the subscribers most likely to lapse got the discount, with a random holdout that didn't. It helped, but we couldn't scale it up without knowing whether we were giving discounts to players who would have renewed at full price. Once we had a record of who was shown the offer and who took it, we trained a response model on it, and collecting enough of this data took time. The final targeting combined the two models, the chance of lapsing and the chance of responding, with a threshold on each.[^c25-dcuo]

## Propensity and Uplift

A propensity model predicts an outcome, such as whether a player will buy in the next month. An uplift model predicts how much an action changes that outcome, which is the player's chance of buying with the offer minus their chance without it. Nicholas Radcliffe and Patrick Surry named the four groups of customers that you get from this difference.[^c25-radcliffe] Sure things buy either way, so an offer to them only gives away margin. Persuadables buy because of the offer, and they're the ones to target. Lost causes don't buy either way, and sleeping dogs buy less, or leave, because of the offer.

A propensity model can't separate these groups. The players most likely to buy are mostly sure things, and the players least likely to buy are mostly lost causes, so if you use this score to target an offer, then most of the offers will go to players that it can't help. To measure uplift, you need to know what every player would have done without the offer, which you can never observe for a real player. A studio can estimate it from a randomized holdout, and with the simulator, we can play each player both ways.

In @sec-player-features-at-portfolio-scale, we covered Zynga's AutoModel, which published propensity scores for churn, first purchase, and repeat purchase across the portfolio, and the games decided how to use them. A propensity score works well when an action has little cost for the players who would have acted anyway, such as showing more ads to the players least likely to buy. It doesn't work well when the action is a gift, such as a discount, because most of the value goes to sure things.

## Buy or Build

We'll recreate the first test from SOE by comparing two first-purchase models for Gem Garden. The vendor's model uses what a third-party analytics SDK sees in any game, which is sessions, days played, minutes, platform, country, and whether the install came from paid acquisition. The in-house model adds the game's own events, including its levels, wins and losses, times out of lives, refills, and coins. Both use the same learner, so the only difference is the features. Each model predicts whether a player who hasn't paid by day 3 will make a first purchase by day 30, from their first three days. As we did at SOE, we'll use a backtest. Each model trains on the installs before a week and predicts the installs of that week, for ⟪fp_weeks⟫.

⟪fp_sentence⟫ ⟪fp_lift_sentence⟫ The vendor's features are still useful, since a player who plays more is more likely to pay in any game. However, they can't see what's specific to this game, such as a player running out of lives on a level that they keep losing. ⟪fp_numbers_sentence⟫

This matches what Nick told us at SOE. A vendor builds one model for many games and can only use what every game sends, while a studio can build a model for one decision in one game, and retrain it the week that the game changes. There are still two cases where I'd recommend buying. A vendor's model is a good baseline for the first in-house model, and if a studio doesn't have a data team, then it's better to have a vendor's score than no score.

## Gem Garden's Payers

To recreate the renewals work, we need a group of players that's similar to SOE's subscribers. Gem Garden has no subscription, so we'll use its paying players. A payer here is a player who bought coins in their first two weeks and still played in the second week, ⟪payers⟫ players out of ⟪installs⟫ installs. In place of a lapsed subscription, we'll look for a month without another purchase. Without an offer, ⟪lapse_rate⟫ of them didn't buy again in the four weeks after day 14.

The offer is a personal discount, and it's only in the simulator. For two weeks from day 14, any coin pack that the player buys after running out of lives costs ⟪discount_off⟫ less, and the chance that they buy one rises. How much it rises is the most important assumption in this chapter, and we can't calibrate it from telemetry, because Gem Garden has never run the offer. We'll use a log-odds shift of ⟪main_shift⟫ and also report results for ⟪shift_list⟫.

We play every payer twice from day 14, once with the offer and once without, on the same random numbers, using the paired runs from @sec-retention-and-churn. The difference in revenue over the next four weeks is that player's uplift. A single pair is noisy, so each payer's expected uplift is the average over ⟪reps⟫ pairs, each with new random numbers after day 14. The code is in `code/ch25/propensity.py`, and the listings in this chapter only show the most important lines:


```python
offer = dict(SERVER, discount={"days": WINDOW, "usd": PRICE,
                               "shift": MAIN})
ups = []
for rep in range(REPS):
    # each player's luck restarts on day 14 from a seed for this
    # pair, the same with the offer and without it
    no = outcome(simulate(payers, SERVER, reseed=rep))
    yes = outcome(simulate(payers, offer, reseed=rep))
    ups.append(yes.rev.values - no.rev.values)
true_uplift = np.mean(ups, axis=0)
```

A studio would never have this column. It only sees one of the two runs for each player, so the rest of the chapter is about how to estimate this value from one run. @tbl-propensity-groups sorts the payers by what their first pair did. ⟪groups_sentence⟫

⟪tbl_groups⟫

When we offered the discount to every payer, it changed revenue by ⟪all_uplift⟫ a payer over four weeks (standard error ⟪all_uplift_se⟫). ⟪spend_sentence⟫ ⟪shift_sentence⟫ For the rest of the chapter, we'll look at whether targeting can find the payers that the offer helps.

## Three Quarters

We'll build the targeting in three steps, and each step needs data from the one before (@fig-propensity-stages). In the first quarter, a purchase model picks who gets the offer, with a holdout. In the second, the offer goes to a random half of all payers, which logs how every kind of payer responds. In the third, an uplift model trained on that random sample picks who gets the offer. We split Gem Garden's payers into three quarters by install day, about ⟪q_payers⟫ payers each. The simulator compresses a quarter into ten days of installs to keep the run small. A studio would need a quarter or more for each step, because it takes this long to collect response data, as it did for us at SOE.

![The three quarters of Gem Garden's offer targeting. Each quarter's offers are the training data for the next.](../assets/propensity-stages.png){#fig-propensity-stages fig-alt="Diagram of three boxes joined by arrows. Quarter one: a purchase model predicts who buys without an offer, and the 30% least likely get the offer with a fifth held out. Quarter two: a random half of all payers get the offer, and who got it, who bought, and what they spent are logged. Quarter three: an uplift model learns the offer's effect from both halves, the top payers get the offer, and a random holdout measures it."}

## Quarter One: A Purchase Model

The first rule is the same one that we started with at SOE. A purchase model, boosted trees on the game's own features, predicts which payers will buy again in the next four weeks without an offer. It has no offer data to learn from, only the payers' natural behavior, and it ranks them with an AUC of ⟪q1_auc⟫. We choose the ⟪q1_targeted⟫ payers least likely to buy, the bottom ⟪target_share⟫, for the offer, and hold out a random ⟪holdout_share⟫ of them. We need this holdout because payers who didn't qualify are different from the targeted ones in every way that the model measured, so we can't use them for a fair comparison.

```python
q1["p_buy"] = 1 - cross_val_predict(
    learner(), q1[cols], q1.lapse, cv=5,
    method="predict_proba")[:, 1]
cut = np.quantile(q1.p_buy, TARGET)   # the least likely to buy
q1["targeted"] = q1.p_buy <= cut
q1["held"] = q1.targeted & (rng.random(len(q1)) < HOLDOUT)
q1["offered"] = q1.targeted & ~q1.held
```

A studio can then estimate the effect as the difference in means between the offered and held-out payers, with its standard error:

```python
def estimate(frame, offered, held, cap=None):
    y1 = frame.loc[offered, "rev1"]   # four weeks with the offer
    y0 = frame.loc[held, "rev0"]      # four weeks without it
    if cap is not None:
        y1, y0 = y1.clip(upper=cap), y0.clip(upper=cap)
    se = np.sqrt(y1.var() / len(y1) + y0.var() / len(y0))
    return y1.mean() - y0.mean(), se
```

⟪q1_sentence⟫ The purchase model found players who weren't going to buy again, but the offer didn't do much for them. Without the offer, ⟪q1_lapse⟫ of the targeted payers didn't buy again, and only ⟪q1_sure⟫ were sure things. The reason is that the discount applies to a coin pack bought after running out of lives, so it only reaches payers who keep playing, and the payers least likely to buy are mostly the ones who stop.

At SOE, renewal offers went out by email and in the game, so they reached subscribers at the moment when they decided whether to renew. Even so, we were in a similar position after our first step. We had a holdout that was too small to settle the question, and no way to scale up the offer without knowing whether we were giving discounts away.

## Quarter Two: A Random Sample

In the second quarter, we give up some revenue in order to collect data. Every payer has an even chance of getting the offer whatever their scores, so ⟪q2_offered⟫ payers got it and ⟪q2_held⟫ didn't. This random sample measures the offer's average effect on all payers without bias. It also logs how every kind of payer responds, including the ones that a purchase model would never pick. If we had kept using a targeted offer, then we could only have learned about the players that it targets.

⟪q2_sentence⟫ Among the offered half, ⟪q2_sale⟫ bought a coin pack on the discount, and we'll use this record to train the next quarter's models.

## Quarter Three: The Uplift Model

An uplift model predicts the difference that the offer makes for each payer. The simplest version is the two-model approach (also called a T-learner), which fits one model to each half of the random sample, as @fig-uplift-model-stages shows.[^c25-kunzel] The with-offer model learns four weeks' spend from the offered half, and the without-offer model learns it from the held-out half. For a new payer, both models predict, and the difference is the predicted uplift. We cap revenue at ⟪cap⟫ before training, so that a handful of big spenders don't decide what the models learn. This approach works because the two halves of the random sample differ only by the offer.

```python
def uplift_model(offered, held):
    # spend with the offer, learned from the offered half
    mt = reg().fit(offered[cols], offered.rev1.clip(upper=cap))
    # spend without it, learned from the held-out half
    mc = reg().fit(held[cols], held.rev0.clip(upper=cap))
    return mt.predict(q3[cols]) - mc.predict(q3[cols])
```

![The two-model uplift model. Each half of quarter two's random sample trains its own model of four weeks' spend, and a quarter-three payer's predicted uplift is the difference between the two predictions.](../assets/uplift-model-stages.png){#fig-uplift-model-stages fig-alt="Diagram. Quarter two's random sample at the top splits into an offered half and a held-out half. The offered half trains a with-offer model of four weeks' spend, and the held-out half trains a without-offer model from the same features. Arrows from both models lead to a box at the bottom, predicted uplift, the with-offer spend minus the without-offer spend for each quarter-three payer."}

Each of the two models has its own error, and the uplift is a small difference between two larger predictions. ⟪curve_sentence⟫ If a studio only saw the first result, then it would ship the model, but the other runs show that most of that result was luck. ⟪response_sentence⟫ 

To get these ranges, we refit both models on different random halves of the same data. The loop below draws a new sample and a new split each time, and scores both models on quarter three's payers:

```python
for d in range(DRAWS):
    rr = np.random.default_rng([SEED, 11, d])
    sub = q2[rr.random(len(q2)) < frac]
    tt = rr.random(len(sub)) < 0.5
    vals.append(float(q3.true_uplift.values[np.argsort(
        -uplift_model(sub[tt], sub[~tt]))[:nt]].mean()))
    rs = learner().fit(sub.loc[tt, cols], sub.loc[tt, "sale"])
    rs = rs.predict_proba(q3[cols])[:, 1]
    resp_vals.append(float(
        q3.true_uplift.values[np.argsort(-rs)[:nt]].mean()))
```

A studio can't use the true uplift for this, but it can still refit a model on different samples and check how much the list of targeted players changes. If the list is very different each time, then the model hasn't learned much, no matter how good one result looks.

The response model is similar to the with-offer half of the uplift model, but it uses a cleaner label, which is whether the payer bought on the discount instead of how much they spent. With this much data, the without-offer half added more noise than signal.

![Expected uplift a targeted payer in quarter three for the uplift and response models, each refit on ten random halves of quarter two's sample at three sizes. Points are the means, and bars run from the lowest refit to the highest. Simulated data, ⟪installs⟫ installs.](../assets/uplift-refits.png){#fig-uplift-refits fig-alt="Line chart with error bars at three training sizes, 1,229, 2,458, and 4,916 payers. The response model stays near 25 cents a targeted payer, with ranges above zero. The uplift model stays near zero, with ranges on both sides of zero."}

⟪decile_sentence⟫ @fig-propensity-deciles shows all three rankings, and only the response model was able to rank the payers that the offer helps at the top.

![Expected uplift from the discount over four weeks, in dollars a payer, by tenth of quarter three's payers ranked by the purchase model, the response model, and the uplift model. Simulated data, ⟪installs⟫ installs, ⟪q3⟫ payers in quarter three.](../assets/propensity-deciles.png){#fig-propensity-deciles fig-alt="Three bar charts of expected uplift in dollars by decile from 1 to 10. Ranked by the purchase model, the bars are small and close to zero. Ranked by the response model, the bars are near zero until the top decile, which is the tallest bar. Ranked by the uplift model, the bars go up and down with no clear trend."}

## Grading the Rules

@tbl-propensity-rules compares the targeting rules on quarter three's payers by the expected revenue that each one added. The two-stage design that we used at SOE offers the discount to payers below quarter one's purchase cutoff whose response score is above the median among quarter two's payers below it. This selects ⟪two_n⟫ payers, ⟪two_share⟫ of the quarter. The rules that rank by one score take the same number of payers, except for the purchase model's own rule, which takes every payer below the cutoff.

```python
# who buys again without an offer, from payers never offered it
purchase = learner().fit(natural[cols], natural.lapse)
# who bought on the discount, from quarter two's offered half
response = learner().fit(offered[cols], offered.sale)
below = 1 - purchase.predict_proba(q2[cols])[:, 1] <= cut
scores = response.predict_proba(q2.loc[below, cols])[:, 1]
rcut = np.median(scores)
two = (q3.p_buy <= cut) & (q3.response >= rcut)
```

⟪tbl_rules⟫

⟪rules_sentence⟫ @fig-propensity-rules compares them.

⟪holdout_sentence⟫ With effects this small, a holdout of a hundred payers isn't large enough to tell a rule that works from one that doesn't. You can use the sample size calculation from @sec-experiments to find out how many you need.

![Expected revenue the discount added in quarter three, in dollars a targeted payer, for each targeting rule. Error bars are one standard error. Simulated data, ⟪installs⟫ installs.](../assets/propensity-rules.png){#fig-propensity-rules fig-alt="Horizontal bar chart of incremental revenue a targeted payer for seven rules: every payer, a random group, the least likely to buy, the most likely to buy, two stages, the uplift model, and the response model. The response model and the uplift model are highest, with wide error bars, and the purchase model's rule and two stages are near zero."}

If you only keep one of these steps, I'd recommend the random sample. It costs a quarter of discounts given at random, but you get an unbiased estimate, training data for every later model, and a fair test for each new one. You can then run a smaller random sample every quarter, which adds to the uplift model's training data and gives you a holdout for evaluating every rule.

## What Others Found

Other studios have published similar results. Wooga predicted churn among the high-value players of two casual games, then tested free in-game currency on the players that the model flagged. Contacting players just before their predicted churn made the message more effective, but the free currency didn't change churn or spending.[^c25-wooga] The churn model was accurate, but this wasn't enough to make the offer work. At GDC 2017, Steve Palley described how Pixelberry Studios tried to fix in-game messages driven by predictive models, and how what finally worked was uplift modeling.[^c25-pixelberry] Sifa and colleagues focused on propensity, and predicted whether, and how often, players of a free-to-play game would buy.[^c25-sifa]

## Frontier Methods

- **Uplift on revenue.** Most uplift models predict whether a player converts. For an offer, you care more about revenue, and most of the values are zeros. Gubela, Lessmann, and Jaroszewicz model revenue uplift in two stages, whether a customer buys and how much, which is close to the design that we used at SOE.[^c25-gubela]
- **Many offers at once.** Most games have more than one offer. Wei and colleagues estimate each player's response to several bonuses at once, on more than one outcome, and deploy the model on their gaming platform.[^c25-mtmt] We'll look at choosing between offers for each player in @sec-recommendations-and-personalized-offers.
- **When a propensity score is enough.** Some actions cost very little when they reach the wrong player, such as a message, or an ad shown to players who are unlikely to buy. In these cases, a propensity score is the simplest approach that works. You should still use a holdout to find out whether it worked.

::: {.callout-tip title="Try it on Gem Garden"}
Run the chapter's targeting on a smaller population:

```
docker compose run --rm try 25
```

It runs the buy-or-build backtest and the three quarters of offers on
⟪try_installs⟫ installs, and prints each rule's incremental revenue against
the truth, in about ⟪try_minutes⟫ minutes. With a sixth of the payers,
the rules' standard errors grow about two and a half times, and their
order can change from one seed to the next. To try your own offer, change the discount or its
effect at the top of `code/ch25/propensity.py`.

:::

## Conclusion

A propensity model tells you who will buy, but an offer only makes money on the players that it changes. When we gave the discount to all of Gem Garden's payers, it lost money, mostly on the biggest spenders, who would have bought anyway. Targeting by lapse risk, which was our first step at SOE, found players that the offer couldn't reach, because Gem Garden's discount only applies to players who keep playing. A random sample of payers gave us an unbiased measure of the offer and the training data for the later models. The uplift model trained on it needed more data, and its results changed from one random sample to the next, while a response model from the same sample was steadier.

We also found that the in-house first-purchase model beat the vendor's because it used the game's own events, which is why we brought this work in house at SOE. All of the numbers for the offer depend on how much the discount raises a player's chance of buying, and you'd need to run a test in the game to measure this. The next chapter goes from one offer to many, and covers how to choose which one each player should see.

[^c25-soe]: Lisa Nicklin (Sony Online Entertainment) and Nick Lim (Sonamine), "How Sony Online Entertainment Optimizes Player Relationship Management (PRM) with Predictive Analytics," GDC, 2012. <!-- https://www.slideshare.net/sonamine/gdc-2012-how-sony-online-entertainment-optimizes-player-relationship-management-prm-with-predictive-analytics ; https://gdcvault.com/play/1016555 -->
[^c25-dcuo]: Ben Weber, "Game Analytics & Machine Learning," guest lecture, UC Santa Cruz CMPM 146 (slides), on membership conversion and uplift in DC Universe Online. <!-- https://www.slideshare.net/slideshow/game-analytics-machine-learning/59126255 -->
[^c25-radcliffe]: Nicholas J. Radcliffe and Patrick D. Surry (Stochastic Solutions and Pitney Bowes), "Real-World Uplift Modelling with Significance-Based Uplift Trees," Stochastic Solutions technical report, 2011. <!-- https://stochasticsolutions.com/pdf/sig-based-up-trees.pdf -->
[^c25-kunzel]: Sören R. Künzel, Jasjeet S. Sekhon, Peter J. Bickel, and Bin Yu, "Metalearners for Estimating Heterogeneous Treatment Effects Using Machine Learning," *PNAS*, 2019. <!-- https://doi.org/10.1073/pnas.1804597116 -->
[^c25-wooga]: Julian Runge, Peng Gao, Florent Garcin, and Boi Faltings (Wooga and EPFL), "Churn Prediction for High-Value Players in Casual Social Games," IEEE CIG, 2014. <!-- https://doi.org/10.1109/CIG.2014.6932875 -->
[^c25-pixelberry]: Steve Palley (Pixelberry Studios), "Getting the Message: Machine Learning + In-Game Messaging FTW!," GDC, 2017. <!-- https://gdcvault.com/play/1023995 -->
[^c25-sifa]: Rafet Sifa, Fabian Hadiji, Julian Runge, Anders Drachen, Kristian Kersting, and Christian Bauckhage, "Predicting Purchase Decisions in Mobile Free-to-Play Games," AIIDE, 2015. <!-- https://ojs.aaai.org/index.php/AIIDE/article/view/12788 -->
[^c25-gubela]: Robin M. Gubela, Stefan Lessmann, and Szymon Jaroszewicz, "Response Transformation and Profit Decomposition for Revenue Uplift Modeling," *European Journal of Operational Research*, 2020. <!-- https://doi.org/10.1016/j.ejor.2019.11.030 ; https://arxiv.org/abs/1911.08729 -->
[^c25-mtmt]: Yuxiang Wei, Zhaoxin Qiu, Yingjie Li, Yuke Sun, and Xiaoling Li, "Multi-Treatment Multi-Task Uplift Modeling for Enhancing User Growth," arXiv, 2024. <!-- https://arxiv.org/abs/2408.12803 -->
