This chapter measures live ops, the events, sales, and discounts a studio runs on a game that's already out. Each one moves a number, and someone asks the analyst why. The chapter takes that question in three steps, each harder than the last. First, why did revenue move? Most of the time the answer is on the live ops calendar, or on the clock. Second, did a sale add anything, or only move purchases that would have happened anyway? Third, when players choose to take part, did the offer change what they spend, or did it just find the players who were going to spend more? Gem Garden runs a weekend sale and a discount club, and the simulator grades each answer against what the players would have done without them. The chapter ends with events and passes, and the rules on them that the EU has proposed.

## Why Did Revenue Move?

The most common live ops question an analyst gets isn't about a model. It's a message on a Monday morning asking why revenue dropped over the weekend, or why it spiked on Thursday. Most of the time, the answer is a change someone made on purpose. An event started or ended, a sale ran, or a content drop landed. A drop after an event ends is usually a return to normal, not a problem. The analyst's first job is to know what was running, and that only works if the calendar is data.

Chapter 7's game server serves every event, sale, and content drop through remote config, and it stamps the config version on every event the game sends. That makes the live ops calendar a table like any other. Each row holds what ran, when it started and ended, which players saw it, and its config version. Put it on the dashboard from Chapter 9, as shaded bands behind every chart, and most of the Monday morning questions answer themselves. @fig-liveops-calendar shows Gem Garden's daily revenue with a sale every weekend, against the same players with no sales. The spikes are the sales, and the dips after them are real but expected. ⟪calendar_sentence⟫

![Gem Garden's daily revenue with a double-coins sale every weekend from day 40, against the same players with no sales. Sale days are shaded.](../assets/liveops-calendar.png){#fig-liveops-calendar fig-alt="⟪alt_calendar⟫"}

The calendar table doesn't need to be elaborate, but it does need to be complete. @tbl-liveops-calendar shows the columns that answer most questions. The audience column matters as much as the dates. An event that ran only on iOS, or only for players past level 20, changes only those players' numbers, and a drilldown by platform or level should line up with it. The config version ties each event back to the exact settings that ran. Months later, an analysis can still look up the exact sale price or reward table that players saw.

| Column | Example | Why it's there |
|---|---|---|
| `event_id` | `sale_2026_02_14` | Joins the calendar to every event the game logged under it |
| `kind` | sale, event, pass, content drop | Groups like with like when comparing |
| `starts_at`, `ends_at` | 2026-02-14 00:00 UTC | Shades the dashboard and bounds every comparison |
| `audience` | all players, iOS, level 20 and up | Says whose numbers should move |
| `config_version` | 2.41 | Ties the event to the settings that ran |
| `owner` | live ops, monetization | Says who to ask |

: The live ops calendar as a table, one row per event, sale, or content drop. {#tbl-liveops-calendar}

With the table in place, the Monday morning question has a routine answer. Look up what was running, compare against the same days of a week with the same calendar, and only then look for a cause in the game. Most questions end at the first step.

Some changes come from the calendar itself. On the second Sunday of March, clocks in the US move forward an hour. A dashboard that reports by Pacific time has a day that's only 23 hours long, so that day's revenue falls about 4% against the Sunday before. Every spring, someone sees the drop and asks what broke. ⟪dst_sentence⟫ In the fall the reverse happens, a 25-hour day with a bump that nobody asks about. A reporting day defined in UTC shows neither, which is one more reason Chapter 9 defines its metrics on UTC days and converts only for display.

![Gem Garden's level attempts by day around March 8, 2026, counted on Pacific days and on UTC days, each against its average.](../assets/liveops-dst.png){#fig-liveops-dst fig-alt="⟪alt_dst⟫"}

## Did the Sale Add Anything?

When I was at Sony Online Entertainment, from 2013 to 2015, we ran Double Station Cash days. Station Cash was SOE's currency, and on those days a purchase gave twice as much of it. Players took advantage of the promo days, and they didn't monetize as well afterward. There was a layover effect. We also found that running the promotions too often, or on a regular cadence, trained the player base. Players learned to buy a lot during these events, and to wait for the bigger ones, like the holiday event, to get more for their money. The revenue on a promo day was real, but some of it was revenue we would have earned on other days.

A sale's dashboard can't show that. It shows revenue on sale days against revenue on other days, and the gap looks like what the sale earned. Two things hide in it. Some of the sale's buyers would have bought anyway, a few days later, so their purchase moved rather than appeared. And players who learn the calendar hold off between sales, which lowers the other days and makes the gap look even bigger.

Gem Garden's version is a double-coins weekend. From day 40, every Saturday and Sunday, a coin pack gives twice the coins at its usual price. The simulator's `sale` setting (off by default, so no earlier chapter's numbers change) makes three assumptions, set in `code/ch29/liveops.py`. On a sale day, a player out of lives is likelier to buy, by ⟪sale_shift⟫ in log-odds. A player who has bought on a sale has learned the calendar, and when the next sale is a week away or less, they're less likely to buy, by ⟪wait⟫ in log-odds. And the coins they stocked up on buy lives later, without new money. Every run is paired with one with no sales, on the same random numbers, so each player's true difference is known day by day.

@tbl-liveops-sales compares what the dashboard says with the truth. ⟪sales_sentence⟫

| Sale | Sale days against other days | True change in revenue | On sale days | On other days |
|---|---:|---:|---:|---:|
⟪sales_rows⟫

: What a dashboard says about each sale, and what it really added over days 40 to 120. The last two columns split the true change between sale days and the other days. {#tbl-liveops-sales}

⟪wait_sentence⟫ ⟪monthly_sentence⟫ That's the trade SOE's promotions taught us. A frequent sale earns more in total, but much less than its spikes suggest, and some of what it earns comes from training players to wait.

![True change in revenue from each sale schedule, split into sale days and the other days, against the gain a dashboard would credit to the sale.](../assets/liveops-sales.png){#fig-liveops-sales fig-alt="⟪alt_sales⟫"}

Steam has had the same problem in public. Until 2015, its seasonal sales added daily deals and eight-hour flash sales on top of a sale-wide discount, so a careful shopper waited for the deepest price. Valve then dropped them and kept each game's discount the same for the whole sale. It said the change served customers who might visit only once or twice during the event, and it reported three times as many page views and 45% more revenue for games outside the top 500.[^c29-valve] Steam's rules also keep a game from running discounts back to back. Steamworks requires 30 days between the end of one discount and the start of the next, with only the four seasonal sales exempt.[^c29-steamworks] And the returns to discounting shrink. Sulka Haro's study of about 25,000 discounts on 602 Steam games found that a 20% discount raised daily revenue by about 40%, discounts of half off or more often earned less than no sale at all, and a repeat sale did less than the first.[^c29-haro]

The economics behind it is old. Harikesh Nair's study of console games modeled buyers who expect prices to fall and delay their purchases to get the lower price. He found that this forward-looking behavior has a large effect on the price a publisher should set.[^c29-nair] There's one difference worth keeping in mind. A premium game's sale reaches people who don't own the game yet, and developers have reported sales well above normal for weeks after a Steam sale.[^c29-curtis] A free-to-play currency sale mostly reaches players who already spend. More of what it earns comes from those players' later purchases, so its layover is larger.

A studio never sees the run without the sale, so it needs another way to judge one. Three habits get most of the way there. Judge a sale by whole weeks, sale days and the days around them together, because the cost lands on the days after and before. Compare those weeks with weeks before the sales started, adjusted for the game's trend, rather than with the other days of the same week. And when the stakes are high, hold the sale back in a random set of regions, as in Chapter 28's geo holdout, so some players show what the game earns without it. The holdout costs some revenue in those regions, and in return it answers the question the dashboard can't.

## Who Chose the Discount?

Chapter 25's offers went to players the studio chose, with a random group held out, so the effect of an offer could be read off the holdout. Many live ops offers don't work that way. A subscription, a club, or a discount program is open to everyone, and players decide whether to join. That makes the question harder, because the players who join aren't like the players who don't.

At EA, from 2015 to 2016, I worked on one of these. EA had a subscription service, and its subscribers got 10% off their purchases. The concern was cannibalization. Subscribers would pay 10% less for what they were going to buy anyway, so the discount would cost EA money. Comparing subscribers with everyone else couldn't settle it. Engaged players were the ones who subscribed, and they spent more than other players before the discount ever applied. I did a pre and post analysis, comparing what subscribers spent after they subscribed with what an LTV model expected them to spend, given how they'd played before. The players who opted in leaned into the discount to take advantage of it, the way people chase credit card rewards. Their lifetime value was about 15% higher than it would have been without the discount. It took years of data to show, but the cannibalization concern was the wrong way around.

Gem Garden's version is a discount club, 20% off every coin pack from a player's 14th day, for good. Joining is likelier for engaged players, an assumption that ties each player's chance of joining to their minutes played in their first two weeks. The club launches for installs from day 30, so the earlier installs never see it, as a studio's older players wouldn't. ⟪club_join_sentence⟫ How much members lean into the discount is the key assumption, a lift in their chance of buying when out of lives. The chapter's main run sets it at ⟪club_shift⟫ in log-odds. Each member is played twice from their 14th day, with and without the club, on the same random numbers. That way the simulator knows the club's true effect on every member.

⟪club_truth_sentence⟫ @tbl-liveops-club grades the three ways a studio could estimate it.

| Estimate | Change in members' revenue | Error against the truth |
|---|---:|---:|
⟪club_rows⟫

: The discount club's effect on members' revenue over the eight weeks after they join, estimated three ways and by the simulator's truth. {#tbl-liveops-club}

⟪club_naive_sentence⟫ ⟪club_prepost_sentence⟫ ⟪club_ltv_sentence⟫

![Left, the discount club's effect on members' revenue, by each estimate and by the truth. Right, the true effect for each setting of how far members lean into the discount.](../assets/liveops-club.png){#fig-liveops-club fig-alt="⟪alt_club⟫"}

A studio can set itself up for this analysis before it launches a program like the club. Log who was eligible and when, not just who joined, so the comparison group is defined by the same rules. Keep a cohort that never had the choice, such as installs from before the launch or a small random group the offer is never shown to. That cohort trains the baseline. And record each member's history from before they joined, since the baseline needs it as input. Without those three things, every estimate falls back to comparing members with the players who chose not to join.

⟪club_shift_sentence⟫ That's what the cannibalization concern misses. A discount only cannibalizes if players keep buying what they would have bought anyway. When it changes how they play and buy, as it did at EA, it can pay for itself. The way to find out is a baseline that knows what each player would have spent, not a comparison with players who chose not to join.

## Events and Passes

Gem Garden runs sales and a club, but a live game's calendar holds much more. Limited-time events give players a reason to come back on a schedule. Season passes sell a track of rewards that players unlock by playing over weeks. Empires & Puzzles, which came up in @sec-economy-design, runs a steady calendar of themed and challenge events. Its Path of Valor season, added in 2020, runs for 50 days. It has daily and tiered challenges, a free reward track, and a premium track unlocked by the Valor Pass.[^c29-valor] By late 2019, the game had passed $500 million in lifetime revenue.[^c29-sensor] Supercell has been open about what it learns from changes like these. At GDC 2024, its team described removing loot boxes from Brawl Stars, finding the game less engaging without random rewards, and bringing them back as rewards earned through play.[^c29-brawl]

Live ops also changes the game under its own models. In @sec-data-science-for-games, the StarCraft metagame kept changing as top players adapted to each other, so what a bot learned from last year's games aged. A live calendar does the same to a game's numbers, and Gem Garden's players who learned the sale calendar are one small case of it. A churn model, a difficulty curve, or an LTV benchmark from Parts III to V was fit to the calendar a game had then, so it needs refitting as the calendar changes.

Each of these has the same measurement problems as the sale and the club. An event's participants chose to take part, a pass's buyers were already engaged, and both pull activity and spending toward the event's dates. The methods carry over. Read the calendar first, pair a change with a baseline of what would have happened, and be wary of any comparison between players who joined and players who didn't. The design side has its own books on running these systems over a game's life. They include Charlie Czerkawski's *Game Economy Design*, Oscar Clark's *Playing with Balance*, and Stanislav Stanković's *Game Design for Free-to-Play Live Service*.[^c29-books]

Some of these mechanics may soon need an off switch in the EU. The European Commission published its proposal for a Digital Fairness Act on November 11, 2026. As drafted, it would let adult players switch off features that encourage compulsive use. Its examples include daily streaks, rewards that penalize missed play, and fear-of-missing-out events.[^c29-dfa] It's a proposal, and its wording may change before it becomes law. If it passes in that form, a live ops calendar will need to log which players switched what off, since an event's audience will no longer be everyone.

## Frontier Methods

- **Synthetic controls and Bayesian structural time series.** When a change reaches every player at once, there's no one left to compare against. A synthetic control builds a stand-in from other series that the change didn't touch, such as other regions, platforms, or games in a portfolio. Google's CausalImpact fits a Bayesian structural time-series model to those series before the change and forecasts what would have happened after.[^c29-causalimpact] Both need series that track the treated one closely before the change, which a single game rarely has. A portfolio of games often does.
- **Geo holdouts for live ops.** Chapter 28's geo holdout works for live ops too. A sale or event can run in some regions and not others, chosen at random, and the difference measures it. The cost is that some players miss the event, and a studio has to decide that the measurement is worth it.
- **Models of forward-looking players.** Nair's model treats each buyer as deciding when to buy, given the prices they expect. A studio can fit a version of it to its own purchase data and ask how much of a sale is pulled forward before it runs one, not after.[^c29-nair-2]
- **Forecasts that know the calendar.** A forecast of daily revenue that takes each kind of event as an input learns what a normal sale weekend, or the week after one, looks like. Its forecast for a week with a sale is then the baseline to compare against, and a week that misses it is worth a question. That's also the forecast the next chapter's alerts need, so an event ending doesn't page anyone.
- **Uplift for events.** Chapter 25's uplift models choose who gets an offer. The same approach can choose who sees an event or a sale, so the calendar reaches the players it changes and skips the ones who would have bought anyway.

::: {.callout-tip title="Try it on Gem Garden"}
Run this chapter's analysis on ⟪try_installs⟫ simulated installs:

```bash
docker compose run --rm try 29
```

With a tenth of the installs, the club has a few hundred members, and the
estimates spread out. See which ones still land near the truth. Then
change one assumption at a time in `code/ch29/liveops.py`. Set `WAIT` to
zero and watch the weekly sale's true gain rise toward what the dashboard
says. Move the sale to one weekend in four and see how much of the gain
survives. Set `CLUB_SHIFT` to zero, the cannibalization concern, and see
which estimates notice that the club now loses money.

*Status: runs today on simulated Gem Garden players, in under a minute.
Tested with the tools image (Python 3.11, scikit-learn 1.9.1).*

:::

## Conclusion

Every live change makes a number move, and the analyst's job is to say what the change did. Most moves are on the calendar, so log it as data and read every metric against it. Some are on the clock, like the 23-hour day each spring. When a sale makes revenue spike, the spike overstates what it added, because some of its purchases would have happened anyway and players learn to wait for the next one. On Gem Garden, the weekly sale's dashboard said ⟪conc_dash⟫, and the truth was ⟪conc_true⟫. When players choose to take part, comparing them with everyone else measures who joined, not what joining did. A baseline of what each player would have spent, from an LTV model trained on players who never had the choice, came closest to the truth, as it did for EA's subscribers. The dollar figures come from the simulator's assumptions about waiting and joining, and a real game's would differ. The gaps between the estimates come from how each one is built, so they hold in any game: a dashboard that credits every sale day overstates the sale, and comparing joiners with everyone else measures who joined.

Measuring live ops assumes the game is working. The next chapter asks what to do when it isn't, when a metric moves for a reason nobody planned.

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
