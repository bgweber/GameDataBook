Live ops are the events, sales, and discounts that a studio runs on a game that's already out. Each one of these moves a number, and the analyst usually gets asked why. In this chapter, we'll split this into three questions, each harder than the last. First, why did revenue move? Most of the time the answer is on the live ops calendar, or on the clock. Second, did a sale add anything, or did it only move purchases that would have happened anyway? Third, when players choose to take part, did the offer change what they spend, or did it find the players who were already going to spend more?

Gem Garden runs a weekend sale and a discount club, and we can use the simulator to compare each answer with what the players would have done without them. The chapter ends with events and passes, and the rules on them that the EU has proposed.

## Why Did Revenue Move?

The most common live ops question that an analyst gets doesn't need a model. It's a message on a Monday morning asking why revenue dropped over the weekend, or why it spiked on Thursday. Most of the time, the answer is a change that someone made on purpose. An event started or ended, a sale ran, or a content drop landed. When revenue drops after an event ends, it's usually returning to normal. The first thing that an analyst needs to know is what was running, so I'd recommend keeping the calendar as data.

The game server from @sec-the-game-server serves every event, sale, and content drop through remote config, and it stamps the config version on every event that the game sends. This means that we can treat the live ops calendar as a table. Each row holds what ran, when it started and ended, which players saw it, and its config version. If you add it to the dashboard from @sec-core-metrics-and-the-dashboard, as shaded bands behind every chart, then people can answer most of the Monday morning questions themselves. @fig-liveops-calendar shows Gem Garden's daily revenue with a sale every weekend, against the same players with no sales. ⟪calendar_sentence⟫

![Gem Garden's daily revenue with a double-coins sale every weekend from day 40, against the same players with no sales. Sale days are shaded.](../assets/liveops-calendar.png){#fig-liveops-calendar fig-alt="⟪alt_calendar⟫"}

The calendar table can be simple, but it does need to be complete. @tbl-liveops-calendar shows the columns that answer most questions. The audience column is as important as the dates. An event that ran only on iOS, or only for players past level 20, changes only those players' numbers, and a drilldown by platform or level should line up with it. The config version ties each event back to the exact settings that ran, so if you're running an analysis months later, you can still look up the sale price or reward table that players saw.

| Column | Example | Why it's there |
|---|---|---|
| `event_id` | `sale_2026_02_14` | Joins the calendar to every event the game logged under it |
| `kind` | sale, event, pass, content drop | Groups like with like when comparing |
| `starts_at`, `ends_at` | 2026-02-14 00:00 UTC | Shades the dashboard and bounds every comparison |
| `audience` | all players, iOS, level 20 and up | Says whose numbers should move |
| `config_version` | 2.41 | Ties the event to the settings that ran |
| `owner` | live ops, monetization | Says who to ask |

: The live ops calendar as a table, one row per event, sale, or content drop. {#tbl-liveops-calendar}

Once you have this table, you can use the same process for every Monday morning question. Look up what was running, compare against the same days of a week with the same calendar, and only then look for a cause in the game. Most of the time, you'll be done after the first step.

Some changes come from the calendar itself. On the second Sunday of March, clocks in the US move forward an hour. A dashboard that reports by Pacific time has a day that's only 23 hours long, so that day's revenue falls about 4% against the Sunday before. Every spring, someone sees the drop and asks what broke. ⟪dst_sentence⟫ In the fall there's a 25-hour day, with a bump that nobody asks about. You can avoid both of these by defining a reporting day in UTC, which is another reason why we defined our metrics on UTC days in @sec-core-metrics-and-the-dashboard and only convert for display.

![Gem Garden's level attempts by day around March 8, 2026, counted on Pacific days and on UTC days, each against its average.](../assets/liveops-dst.png){#fig-liveops-dst fig-alt="⟪alt_dst⟫"}

## Did the Sale Add Anything?

When I was at Sony Online Entertainment, from 2013 to 2015, we ran Double Station Cash days. Station Cash was SOE's currency, and for a fixed time, topping off your wallet gave you twice as much of it. A $10 top-off that usually bought 1,000 Station Cash would buy 2,000. Players took advantage of the promo days, and they didn't monetize as well afterward, which we called a layover effect. We also found that running the promotions too often, or on a regular cadence, trained the player base. Players learned to buy a lot during these events, and to wait for the bigger ones, like the holiday event, to get more for their money. The revenue on a promo day was real, but some of it was revenue that we would have earned on other days.

You can't see this on a dashboard. It shows revenue on sale days against revenue on other days, and it looks like the sale earned the difference. There are two problems with this. The first is that some of the sale's buyers would have bought anyway, a few days later, so the sale only moved their purchase. The second is that players who learn the calendar hold off between sales, which lowers the other days and makes the difference look even bigger.

For Gem Garden, we'll use a double-coins weekend. From day 40, every Saturday and Sunday, a coin pack gives twice the coins at its usual price. The simulator's `sale` setting (off by default, so it doesn't change the numbers in earlier chapters) makes three assumptions, set in `code/ch29/liveops.py`. On a sale day, a player who is out of lives is more likely to buy, by ⟪sale_shift⟫ in log-odds. A player who has bought on a sale has learned the calendar, and when the next sale is a week away or less, they're less likely to buy, by ⟪wait⟫ in log-odds. The coins that they stocked up on also buy lives later, without new money. We pair every run with one with no sales, on the same random numbers, so that we know each player's true difference day by day.

@tbl-liveops-sales compares what the dashboard shows with the truth. ⟪sales_sentence⟫

```{=latex}
\Needspace{13\baselineskip}
```

| Sale | Sale days against other days | True change in revenue | On sale days | On other days |
|--------------------------|---------------:|-----------------:|------------:|------------:|
⟪sales_rows⟫

: What a dashboard says about each sale, and what it really added over days 40 to 120. The last two columns split the true change between sale days and the other days. {#tbl-liveops-sales}

⟪wait_sentence⟫ ⟪monthly_sentence⟫ @fig-liveops-sales shows all three schedules. This matches what we learned from the promotions at SOE. A frequent sale earns more in total, but much less than its spikes suggest, and it also teaches players to wait.

![True change in revenue from each sale schedule, split into sale days and the other days, against the gain a dashboard would credit to the sale.](../assets/liveops-sales.png){#fig-liveops-sales fig-alt="⟪alt_sales⟫"}

Steam has dealt with the same problem. Until 2015, its seasonal sales added daily deals and eight-hour flash sales on top of a sale-wide discount, so a careful shopper waited for the deepest price. Valve then dropped them and kept each game's discount the same for the whole sale. It said that the change served customers who might visit only once or twice during the event, and it reported three times as many page views and 45% more revenue for games outside the top 500.[^c29-valve] Steam's rules also keep a game from running discounts back to back. Steamworks requires 30 days between the end of one discount and the start of the next, with only the four seasonal sales exempt.[^c29-steamworks] There's also a limit to how much a discount can help. Sulka Haro's study of about 25,000 discounts on 602 Steam games found that a 20% discount raised daily revenue by about 40%. Discounts of half off or more often earned less than no sale at all, and a repeat sale did less than the first.[^c29-haro]

Economists have studied this type of behavior in games. Harikesh Nair's study of console games modeled buyers who expect prices to fall and delay their purchases to get the lower price. He found that this forward-looking behavior has a large effect on the price that a publisher should set.[^c29-nair] There's an important difference between premium and free-to-play games. A premium game's sale reaches people who don't own the game yet, and developers have reported sales well above normal for weeks after a Steam sale.[^c29-curtis] A free-to-play currency sale mostly reaches players who already spend. More of what it earns comes from those players' later purchases, so I'd expect a larger layover effect.

A studio never sees the run without the sale, so it needs another way to evaluate one. There are three things that I'd recommend. The first is to look at whole weeks, with sale days and the days around them together, because the cost shows up on the days after and before. The second is to compare those weeks with weeks before the sales started, adjusted for the game's trend, instead of with the other days of the same week. The third is for when a lot of revenue depends on the answer. You can hold the sale back in a random set of regions, as we did with the geo holdout in @sec-user-acquisition-and-attribution, so that some players show what the game earns without it. This costs some revenue in those regions, but it's the most accurate way to find out what the sale added.

## Who Chose the Discount?

In @sec-propensity-and-uplift, the studio chose which players got an offer, with a random group held out, so we could measure the offer's effect using the holdout. Many live ops offers don't work this way. A subscription, a club, or a discount program is open to everyone, and players decide whether to join. This makes it harder to measure, because the players who join are different from the players who don't.

At EA, from 2015 to 2016, I worked on one of these. EA had a subscription service, and its subscribers got 10% off their purchases. The concern was cannibalization, where subscribers would pay 10% less for what they were going to buy anyway, and the discount would cost EA money. We couldn't answer this by comparing subscribers with everyone else, because engaged players were the ones who subscribed, and they spent more than other players before the discount ever applied.

I did a pre and post analysis, comparing what subscribers spent after they subscribed with what an LTV model expected them to spend, given how they'd played before. The players who opted in leaned into the discount to take advantage of it, similar to how people chase credit card rewards. Their lifetime value was about 15% higher than it would have been without the discount. It took years of data to show this, but the effect was in the opposite direction from the cannibalization concern.

For Gem Garden, we'll use a discount club, which gives 20% off every coin pack from a player's 14th day, for good. Engaged players are more likely to join, which is an assumption that ties each player's chance of joining to their minutes played in their first two weeks. The club launches for installs from day 30, so the earlier installs never see it. ⟪club_join_sentence⟫

The most important assumption is how much members lean into the discount, which we model as a lift in their chance of buying when out of lives. We'll use ⟪club_shift⟫ in log-odds for the main run. We play each member twice from their 14th day, with and without the club, on the same random numbers, so that we know the club's true effect on every member.

⟪club_truth_sentence⟫ @tbl-liveops-club compares three ways that a studio could estimate it.

| Estimate | Change in members' revenue | Error against the truth |
|---|---:|---:|
⟪club_rows⟫

: The discount club's effect on members' revenue over the eight weeks after they join, estimated three ways and by the simulator's truth. {#tbl-liveops-club}

⟪club_naive_sentence⟫ ⟪club_prepost_sentence⟫ ⟪club_ltv_sentence⟫

![Left, the discount club's effect on members' revenue, by each estimate and by the truth. Right, the true effect for each setting of how far members lean into the discount.](../assets/liveops-club.png){#fig-liveops-club fig-alt="⟪alt_club⟫"}

If you're planning to launch a program like this, there are three things to set up first. Log who was eligible and when, in addition to who joined, so that you can define the comparison group using the same rules. Keep a cohort that never had the choice, such as installs from before the launch or a small random group that never sees the offer, and use this cohort to train the baseline. You should also record each member's history from before they joined, since the baseline needs it as input. Without all three, you'll only be able to compare members with the players who chose not to join.

⟪club_shift_sentence⟫ A discount only cannibalizes revenue if players keep buying what they would have bought anyway. When it changes how they play and buy, as it did at EA, it can pay for itself. To find out which one you have, you need a baseline that estimates what each player would have spent.

## Events and Passes

Gem Garden runs sales and a club, but a live game's calendar has much more. Limited-time events give players a reason to come back on a schedule, and season passes sell a track of rewards that players unlock by playing over weeks. For example, Empires & Puzzles, which we covered in @sec-economy-design, runs a steady calendar of themed and challenge events. Its Path of Valor season, added in 2020, runs for 50 days. It has daily and tiered challenges, a free reward track, and a premium track unlocked by the Valor Pass.[^c29-valor] By late 2019, the game had passed $500 million in lifetime revenue.[^c29-sensor] Supercell has been open about what it learns from changes like these. At GDC 2024, its team described removing loot boxes from Brawl Stars, finding the game less engaging without random rewards, and bringing them back as rewards earned through play.[^c29-brawl]

Live ops also changes the game that your models were trained on. In @sec-data-science-for-games, I described how the StarCraft metagame kept changing as top players adapted to each other, so what a bot learned from last year's games became less accurate. This also happens with a live game, and Gem Garden's players who learned the sale calendar are a small example. A churn model, a difficulty curve, or an LTV benchmark from Parts III to V was fit to the calendar that a game had at the time, so you'll need to refit it as the calendar changes.

Events and passes have the same measurement problems as the sale and the club. An event's participants chose to take part, a pass's buyers were already engaged, and both pull activity and spending toward the event's dates. You can use the same methods. Look at the calendar first, pair a change with a baseline of what would have happened, and be careful with any comparison between players who joined and players who didn't. If you want to learn more about designing these systems, I'd recommend Charlie Czerkawski's *Game Economy Design*, Oscar Clark's *Playing with Balance*, and Stanislav Stanković's *Game Design for Free-to-Play Live Service*.[^c29-books]

Some of these mechanics may soon need an off switch in the EU. The European Commission published its proposal for a Digital Fairness Act on November 11, 2026. As drafted, it would let adult players switch off features that encourage compulsive use. Its examples include daily streaks, rewards that penalize missed play, and fear-of-missing-out events.[^c29-dfa] This is a proposal, and its wording may change before it becomes law. If it passes in this form, you'll need to log which players switched what off, since an event's audience will no longer be everyone.

## Frontier Methods

- **Synthetic controls and Bayesian structural time series.** When a change reaches every player at once, there's no one left to compare against. A synthetic control builds a stand-in from other series that the change didn't touch, such as other regions, platforms, or games in a portfolio. Google's CausalImpact fits a Bayesian structural time-series model to those series before the change and forecasts what would have happened after.[^c29-causalimpact] Both need series that track the treated one closely before the change. It's rare for a single game to have this, but a portfolio of games often does.
- **Geo holdouts for live ops.** You can also use the geo holdout from @sec-user-acquisition-and-attribution for live ops. A sale or event runs in some regions and not others, chosen at random, and the difference measures it. The cost is that some players miss the event, so a studio has to decide whether the measurement is worth it.
- **Models of forward-looking players.** Nair's model treats each buyer as deciding when to buy, given the prices that they expect. A studio could fit a version of this to its own purchase data, and estimate how much of a sale is pulled forward before running one.[^c29-nair-2]
- **Forecasts that know the calendar.** If a forecast of daily revenue takes each kind of event as an input, it can learn what a normal sale weekend, or the week after one, looks like. You can then use its forecast as the baseline for a week with a sale, and look into any week that misses it. We'll need this type of forecast for the alerts in the next chapter, so that an event ending doesn't page anyone.
- **Uplift for events.** In @sec-propensity-and-uplift, we used uplift models to choose who gets an offer. You can use the same approach to choose who sees an event or a sale, so that it reaches the players that it changes and skips the ones who would have bought anyway.

::: {.callout-tip title="Try it on Gem Garden"}
Run this chapter's analysis on ⟪try_installs⟫ simulated installs:

```bash
docker compose run --rm try 29
```

With a tenth of the installs, the club has a few hundred members, and the estimates spread out. See which ones are still close to the truth. Then change one assumption at a time in `code/ch29/liveops.py`. Set `WAIT` to zero and watch the weekly sale's true gain rise toward what the dashboard says. Move the sale to one weekend in four and see how much of the gain is left. Set `CLUB_SHIFT` to zero, which is the cannibalization concern, and see which estimates notice that the club now loses money.

:::

## Conclusion

Every live change moves a number, and an analyst needs to work out what the change did. Most of these moves are on the calendar, so I'd recommend logging it as data and checking every metric against it. Some are on the clock, like the 23-hour day each spring. When a sale makes revenue spike, the spike overstates what it added, because some of its purchases would have happened anyway and players learn to wait for the next one. On Gem Garden, the weekly sale's dashboard said that ⟪conc_dash⟫, and the truth was ⟪conc_true⟫.

When players choose to take part, comparing them with everyone else tells you who joined, and it doesn't tell you what joining did. A baseline of what each player would have spent, from an LTV model trained on players who never had the choice, was the closest to the truth, and it also worked for EA's subscribers. The dollar figures depend on the simulator's assumptions about waiting and joining, and a real game's would be different. However, I'd expect these estimates to have the same problems in any game, because they come from how each one is calculated.

We've assumed in this chapter that the game is working. In the next chapter, we'll look at what to do when it isn't, and a metric moves for a reason that nobody planned.

[^c29-valve]: GameSpot, "Steam Winter Sale With No Daily/Flash Sales Was Big Hit - Report," January 2016, reporting Valve's note to developers. <!-- https://www.gamespot.com/articles/steam-winter-sale-with-no-dailyflash-sales-was-big/1100-6433732/ -->
[^c29-steamworks]: Valve, "Discounting," Steamworks documentation. <!-- https://partner.steamgames.com/doc/marketing/discounts -->
[^c29-haro]: Sulka Haro (Mainframe Industries), study of Steam discounts, reported by WN Hub, December 7, 2026. <!-- https://wnhub.io/news/analytics/item-52938 -->
[^c29-nair]: Harikesh S. Nair, "Intertemporal Price Discrimination with Forward-Looking Consumers: Application to the US Market for Console Video-Games," *Quantitative Marketing and Economics* 5(3), 2007. <!-- https://link.springer.com/doi/10.1007/s11129-007-9026-4 -->
[^c29-curtis]: Tom Curtis, "Steam sales: How deep discounts really affect your games," Game Developer, July 25, 2012. <!-- https://gamedeveloper.com/business/steam-sales-how-deep-discounts-i-really-i-affect-your-games -->
[^c29-valor]: Small Giant Games, Empires & Puzzles version 26 release notes, January 2020. <!-- https://smallgiantgames.helpshift.com/hc/en/4-empires-puzzles/faq/507-version-26-release-notes-status/?l=en -->
[^c29-sensor]: Sensor Tower, "Empires & Puzzles Storms Past $500 Million in Lifetime Revenue," October 2019. <!-- https://sensortower.com/blog/empires-and-puzzles-revenue-500-million -->
[^c29-brawl]: Frank Keienburg and Frank Yan (Supercell), "Brawl Stars: Learnings from the Removal of Loot Boxes," GDC 2024. <!-- https://schedule.gdconf.com/session/brawl-stars-learnings-from-the-removal-of-loot-boxes/902677 -->
[^c29-books]: Charlie Czerkawski, *Game Economy Design: Metagame, Monetization and Live Operations*, CRC Press, 2024; Oscar Clark, *Playing with Balance: Game Economy Design*, CRC Press, 2026; Stanislav Stanković, *Game Design for Free-to-Play Live Service*, Springer, 2024. <!-- https://www.routledge.com/Game-Economy-Design-Metagame-Monetization-and-Live-Operations/Czerkawski/p/book/9781032479927 ; https://libcat.library.tamu.edu/Record/in00005779052 ; https://openlibrary.org/works/OL37927459W -->
[^c29-dfa]: HCR Law, "What the proposed EU Digital Fairness Act means for game development," November 23, 2026, on the European Commission's proposal COM(2026) 1100 of November 11, 2026. <!-- https://www.hcrlaw.com/news-and-insights/what-the-proposed-eu-digital-fairness-act-means-for-game-development/ -->
[^c29-causalimpact]: Kay H. Brodersen, Fabian Gallusser, Jim Koehler, Nicolas Remy, and Steven L. Scott (Google), "Inferring Causal Impact Using Bayesian Structural Time-Series Models," *Annals of Applied Statistics* 9(1), 2015. <!-- https://arxiv.org/abs/1506.00356 -->
[^c29-nair-2]: Nair, "Intertemporal Price Discrimination with Forward-Looking Consumers," 2007. <!-- https://link.springer.com/doi/10.1007/s11129-007-9026-4 -->
