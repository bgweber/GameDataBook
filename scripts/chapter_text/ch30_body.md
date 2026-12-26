Every live game has days when a metric drops and nobody planned it. It could be DAU, revenue, or a model's predictions. This chapter covers what to do when this happens. We'll start with three questions, which are whether the drop is real, where it is, and what caused it. We'll then cover how to respond, which many studios call a code red.

Gem Garden plays a quarter with four incidents: a crash, an outage, a misconfigured sale, and a tracking bug. The simulator plays the same players through a quiet quarter too, so we know the true cost of every incident. We'll use the incident log to score four detectors, from a daily alarm to forecast bands that know the live ops calendar. We'll also see how the tracking bug continues to cause problems after it's fixed, because a model was retrained on the broken data.

## Disasters That Players Can See

Crystin Cox, a live game producer at Nexon America, gave a GDC Online talk in 2011 on preparing for live game disasters.[^c30-cox] She sorted them into five levels. At the bottom are everyday problems like spam bots in chat and phishing sites. Above them come server-crashing bugs and hacks, then account takeovers and major exploits, then an in-game economy that melts down or servers that get hacked. At the top is a breach of the account database. Her advice for every level was to monitor, communicate, know who will make the decision, and plan the compensation before you need it.

Players can see every disaster on this scale. The game crashes, chat fills with spam, or prices make no sense. Players report these within minutes, on forums and in support tickets, whether or not the studio's monitoring catches them. For a data team, the most damaging incidents are often the ones that players never see, because the game works and only the data is wrong.

I worked through one of these incidents at an ad tech company, on a demand-side platform that bought ads for mobile games.[^c30-adtech] We switched how the platform reported clicks, from calls made by the player's device to server-to-server calls. After the switch, the conversion rate from click to install dropped by 30%, but there were no errors. The models retrained every day, so for the next few days they learned the lower rates and predicted fewer installs per click. The platform bid less and spent more slowly, and the analysts who managed campaigns raised manual overbids to make up the difference. None of our alerts caught it. An analyst did, when a large overbid increase needed approval.

We reverted the change a day after the analyst raised the alarm, but this didn't fix the models. The broken days were still in the training data, and every retrain learned from them again. Within four days, we had excluded the affected apps from the click and install models' training sets, in the data lake. It took a few more days of tuning the overbids to get back to the baseline, so the full recovery took around a week. The postmortem's chain of whys ended at two missing guardrails: a quarantine step for bad data before training, and a check on conversion rates whenever tracking changes roll out.[^c30-spiral]

There are a few things to notice about this incident. The change broke the data without breaking the product. The drop looked like it was caused by the model, because the predictions are where we saw the problem. We also needed two steps to fix it, which were undoing the change and then cleaning up what the models had learned from it. We'll see all of these again with Gem Garden.

## Gem Garden's Bad Quarter

Gem Garden runs for 13 weeks of a calendar that starts on Monday, April 6, 2026, with installs every day. Every other weekend, the live ops calendar runs the double-coins sale from @sec-live-ops. We play each player twice on the same random numbers, once in a quiet quarter and once in a quarter with four incidents. @tbl-redalerts-incidents shows the four incidents, and what each one cost.

| Incident | What broke | What it cost |
|---|---|---|
⟪incident_rows⟫

: Gem Garden's four incidents, and their true cost from the same players in a quiet quarter. Simulated data, ⟪installs⟫ installs. {#tbl-redalerts-incidents}

It's useful to think about who can see each incident. Players notice the crash and the outage right away. The misconfigured sale is good for players, so they won't report it. Nobody outside the data team can see the tracking bug, because players spend exactly what they would have, and only the data lake loses track of it. The incidents also have different effects on the totals. ⟪crash_sentence⟫

## Is It Real?

The first alert that most games build is a daily one. A job compares yesterday's DAU or revenue with the same day a week before and pages someone if it fell too far. Zynga Poker had alarms like this, on DAU below a threshold. One day DAU fell sharply for a few hours, and nobody could find a cause before it recovered. A couple of weeks later it happened again. After hours of searching, someone checked the times of soccer matches, which lined up with both drops. Poker's players were mostly young men around the world, and a big match pulled them away from the tables.[^c30-zynga] The alarm was right that DAU fell, but there wasn't anything to fix.

Gem Garden's version pages when DAU or the lake's revenue falls below 85% of the same day the week before. ⟪daily_sentence⟫ Comparing a day with one week earlier also doesn't work well with the live ops calendar. With a sale every other weekend, the week before a sale is always quieter than the week after one, because players who have learned the calendar wait for it.

A better detector forecasts each metric hour by hour and pages when it falls outside a band around the forecast. Gem Garden's forecast for an hour is the median of the same hour one, two, and three weeks earlier, scaled by how much the game has grown since. The band comes from how far the last two weeks strayed from their forecasts, using a robust measure so that one bad hour doesn't widen it.

When an hour is outside the band, we replace it with its forecast in the history that the detector learns from. If we didn't do this, an incident would cause a false alarm a week later, since next week's forecast would expect the outage again. A page needs two hours in a row outside the band, which filters out most of the noise in hours with few players.

Each of these steps is a line or two of `band_alerts()`, in `code/ch30/redalerts.py`. `lags` holds the hours one, two, and three weeks back, and the band's spread is a median absolute deviation, which one bad hour can't move much:

```python
for h in range(start, len(x)):
    if h - 2 * L < 0:
        continue
    past = [xc[h - l] for l in lags if h - l >= 0]
    g = xc[h - L:h].sum() / max(1.0, xc[h - 2 * L:h - L].sum())
    f[h] = np.median(past) * g ** (np.mean(lags) / L)
    r[h] = np.log1p(x[h]) - np.log1p(f[h])
    hist = r[max(0, h - window):max(0, h - 24)]
    hist = hist[~np.isnan(hist)]
    if len(hist) < 7 * 24:
        continue
    mid = np.median(hist)
    sd = 1.4826 * np.median(np.abs(hist - mid)) + 1e-6
    zz = (r[h] - mid) / sd
    if abs(zz) > z:
        side[h] = -1 if zz < 0 else 1
        xc[h] = f[h]
        r[h] = np.nan
keep = np.zeros(len(x), int)
keep[1:] = np.where((side[1:] != 0) & (side[1:] == side[:-1]),
                    side[1:], 0)
```

The line `xc[h] = f[h]` does the replacement. The detector reads its history from `xc`, a copy of the series, so an hour that it flagged is remembered as the forecast instead of the outage. The history also stops a day before the hour being scored, so that an incident can't widen its own band.

![iOS sessions by hour around the outage on day ⟪outage_day⟫, against the forecast and the same players in a quiet quarter. The shaded band is the four hours the iOS app wouldn't load.](../assets/redalerts-outage.png){#fig-redalerts-outage width="100%" fig-alt="⟪alt_outage⟫"}

⟪outage_sentence⟫ After the outage ends, sessions spike above the forecast as the players who couldn't get in try again. This is another reason to keep flagged hours out of the history.

⟪bands_sentence⟫ Based on these results, bands on totals and on each platform are good at finding big, sudden breaks. They miss incidents that affect a small group of players, or that don't change what players do.

You can also use reports from players as a detector. Support tickets, forum threads, store reviews, and posts on social media all spike when the game breaks, often before any metric does. They also describe what broke. If you count them by hour, with a band like the one on sessions, you get another source of pages. Gem Garden's simulated players don't write tickets, so we can't score this detector here. It also won't help with something like a tracking bug, since players never notice one.

## Where Is It, and What Caused It?

The best detector that we built for Gem Garden adds three things:

- **The calendar.** The detector forecasts each hour from the same hour two and four weeks back, which is the same point in the last two sale cycles. This compares a sale weekend with the last sale weekend, and the waiting week with the last waiting week.
- **Drilldowns.** Every metric is split by platform, and so is the new-install funnel from @sec-funnels-and-the-first-time-user-experience.
- **Checks that know the game.** These are rules that compare one record of the game with another, where a gap means that something is broken. One compares the coins that each sale purchase granted with what the catalog says it should grant. The other checks the lake's revenue against the receipts from the store.

@tbl-redalerts-detectors scores all four detectors against the incident log. It shows how long each one took to page, and how many false alarms it raised.

```{=latex}
\Needspace{18\baselineskip}
```

| Detector | Crash | Outage | Misconfigured sale | Tracking bug | False alarms |
|---|---|---|---|---|---|
⟪detector_rows⟫

: Hours from each incident's start to the first page, and pages that matched no incident, for four detectors over the quarter from day ⟪score_from⟫. Simulated data, ⟪installs⟫ installs. {#tbl-redalerts-detectors}

⟪best_sentence⟫

The checks that know the game are the most useful part of this detector, and they're also the easiest to build. A coin pack that grants ten times its coins is wrong on the first purchase, before revenue has had time to move. ⟪misconfig_sentence⟫

Two of these checks fit in a few lines of `detect()`, in `code/ch30/redalerts.py`. `ratio` has the coins granted per dollar for each hour of sale purchases, and `lake` and `rec` have each platform's daily revenue from the lake and from the store's receipts:

```python
D_.append(("coins per dollar",
           [int(h) for h, v in ratio.items()
            if h >= from_h and v > 1.5 * NORMAL_RATIO]))
for i in range(2):
    D_.append((f"receipts {PLATFORMS[i]}",
               [d * 24 + 23 for d in range(SCORE_FROM, DAYS)
                if lake[i, d] < 0.97 * rec[i, d]]))
```

Unlike the bands, these checks don't need any history or a forecast. We know what a coin pack should grant, and we know that the two revenue numbers should match, so a fixed threshold works.

If you're starting from nothing, I'd build the detectors in this order. Start with checks between two sources, since they're a few lines each and rarely page by mistake. Next, add the drilldowns and the calendar to the dashboard, because people need them to answer a page. The forecast bands can come last, since they take the most work to tune. This is the reverse of how most teams do it, where the first alert is usually a threshold on DAU.

The lake and the receipts should agree to within a percent or two, so any larger gap is a data incident. When the lake's revenue drops and the receipts don't, the drop isn't real, and you need to fix the pipeline and not the game. Gem Garden reconciles the two once a day, similar to how many studios check the lake against the stores' daily sales reports. This means that the check can't page until a day is over, the same as the daily alarm. A studio that records each receipt as its server validates it could run the same check every hour.

![Android revenue by day in the data lake and in the store's receipts, around the tracking bug. The shaded band is build 1.5.0's week, when purchase events lost the player ID.](../assets/redalerts-tracking.png){#fig-redalerts-tracking width="100%" fig-alt="⟪alt_tracking⟫"}

⟪tracking_sentence⟫

The drilldown tells us where the problem is, and we can use a change timeline to find out what caused it. A change timeline is one table of every change to the game, each stamped with when it finished rolling out, instead of when someone merged it. It covers client releases, server deploys, remote config pushes, model retrains, experiments, and live ops events, so the live ops calendar is one part of it.

On the ad tech platform, the timeline showed that no model had shipped in the window before the drop, and that a tracking change had just finished rolling out. This allowed us to stop looking at the model and start looking at what else had changed.[^c30-spiral] Rollouts take time, sometimes up to a day to reach every server, so if you use the merge time, a change can end up on the wrong side of a drop.

The timeline can be one table, similar to the live ops calendar in @tbl-liveops-calendar, with a row per change and a column for each thing that a page needs to join on. @tbl-redalerts-timeline is Gem Garden's for the quarter. It leaves out the daily model retrains and the sale weekends, which are logged in tables of their own.

| Rolled out (UTC) | Kind | Platform | Change |
|---|---|---|---|
⟪timeline_rows⟫

: Gem Garden's change timeline for the quarter, one row per change, stamped when it finished rolling out. Simulated data; the changes and their hours are assumptions in the chapter's code. {#tbl-redalerts-timeline}

⟪join_sentence⟫

## When the Data Is Wrong, the Models Learn It

Gem Garden's tracking bug continues to cause problems after it's fixed, which is also what happened in my ad tech example. The LTV model from @sec-predicting-ltv is used to set bids in @sec-user-acquisition-and-attribution, and it needs to be retrained often. We'll use a small version of this here. Every day, a model trained on the cohorts whose first week has ended predicts each new install's first-week revenue from their first two days. It learns from the lake, which is the same data that the dashboards read.

![The LTV model's prediction for new installs, retrained every day on the lake, against the same model trained on correct data. The shaded band is the tracking bug's week. One line keeps the broken days in its training data, and the other leaves them out from day ⟪quarantine_day⟫ on.](../assets/redalerts-ltv.png){#fig-redalerts-ltv width="100%" fig-alt="⟪alt_ltv⟫"}

⟪ltv_sentence⟫

If bids follow the model, as they do in @sec-user-acquisition-and-attribution, then a prediction that's ⟪ltv_low⟫ low buys fewer installs at the right price. To hold the old bids, you'd need a manual overbid of ⟪overbid⟫, which is what the analysts did on the ad tech platform. Overbids like this are hard to remove once they're in place, and they hide the problem from the next person who looks.

To prevent this, we can use the two guardrails from the postmortem. The first is a quarantine step. We mark any day that an incident touched in the lake, and the training jobs leave it out until someone clears it. The second is a check on every tracking change before it reaches all players. You can roll it out to a share of players, and compare purchases per session, or conversions per click, with the players still on the old build.

## Code Reds

Many studios use the name code red for an incident that's serious enough to pull people off their work until it's fixed. During a code red, the data team needs to find out how bad it is, where it is, and when it started, quickly enough for the people making the decision to use it.

Cox's levels are a good starting point for how bad an incident is, and I'd recommend deciding who gets paged and who makes the decision for each level. A crash on one phone model is a problem for the client team in the morning. An economy problem like Gem Garden's sale needs a decision within the hour, on whether to end the sale, take back the extra coins, or let players keep them. For an economy meltdown, Cox's advice was to be ready to shut down, to keep talking to players, and to roll back the database if it came to that. You should be careful about taking coins back from players who did nothing wrong, and the game's leads should make this decision instead of the analyst.

Many large studios publish postmortems of their worst incidents, and three of them are useful for data teams. The first is from League of Legends, where a shard in Western Europe went down for just over five hours in January 2021. The cause was a hardware failure in a database that served minor features. The alert for that database fired, but it arrived with a flood of alerts from everything that failed after it, and nobody noticed it for about an hour.[^c30-riot] If a detector pages too often, people stop reading the pages closely, which is why we count false alarms in @tbl-redalerts-detectors.

The second is Roblox's 73-hour outage in October 2021, which was harder to diagnose because the monitoring depended on the same system that had failed.[^c30-roblox] To avoid this, you should have at least one check that doesn't share the infrastructure that it's watching. The third is from Destiny 2. At GDC 2025, principal designer Alan Blaine described how a team formed to win back players shipped a character corruption bug. It led to a takedown of about a day and a rollback of the character database. A test pass had shown symptoms of the bug, and the team hadn't taken them seriously enough.[^c30-bungie] A live ops change can break the game in the same way that a code change can, so it should be on the change timeline too.

You'll also need someone to respond when a page fires. Most studios put the people who own the alerts on an on-call rotation, a week at a time, with a written runbook for each alert that lists what to check first and who to call. It's important to keep false alarms low for these people. If an alert fires every week for no reason, someone will mute it, and it won't be there on the night when you need it. A daily alarm with ⟪daily_false⟫ false pages a quarter would wear down whoever is on call.

After a code red, the team writes a postmortem. At Twitch, we wrote postmortems around the five W's,[^c30-incidents] which are what went wrong, when and where it happened, who was involved, and why. The why is the most important part. "The model got worse" is a good first answer, but you should keep asking why until you get to something that the team can fix, and avoid stopping at a person to blame. For the data team, I'd also recommend adding a row to the incident log after every postmortem. We used this log to score our detectors, and if a detector would have missed the last incident, then this is a good candidate for what to build next.

## Frontier Methods

We kept Gem Garden's forecasts simple for this chapter. There are four ways that production systems improve on them:

- **Learned forecasts.** Models such as Prophet fit the trend, the weekly and daily cycles, and holidays together,[^c30-prophet] and replace the median of past weeks. You can add the calendar's events as known effects, so that the model forecasts a sale instead of treating it as an exception.
- **Automatic drilldowns.** The system searches every combination of platform, country, build, and campaign for the slice that explains most of a drop. It then includes this slice in the page, instead of relying on the few splits that someone thought of ahead of time.
- **Scoring against injected incidents.** Some teams break things on purpose, in a test environment or a copy of the lake, and score the detectors on how fast they catch each kind. This is similar to what we did in this chapter with the simulator.
- **Triage by agents.** Language model agents can read the change timeline, run the drilldowns, and draft the first page of the postmortem. How well this works depends on the timeline and the checks that they can call, so I'd recommend building these first.

::: {.callout-tip title="Try it on Gem Garden"}
Run this chapter's analysis on ⟪try_installs⟫ simulated installs:

```bash
docker compose run --rm try 30
```

With a fifth of the installs, hourly purchases and revenue are sparse, and the bands by platform page more often. See which detectors still catch every incident without raising many false alarms. Then change one assumption at a time in `code/ch30/redalerts.py`. Shorten the outage to one hour, and see which detectors still catch it. Lower `TRACK_SHARE` until the receipts check is the only one that notices the tracking bug. Move `QUARANTINE_DAY` later, and watch the LTV model stay wrong for longer. At this size, each day's LTV is noisy enough that quarantine can come out worse than doing nothing, so compare this result with the chapter's full run.

:::

## Conclusion

Many of the problems in a live game are changes that break the data without anyone noticing, so you need alerts that can tell these apart from changes in what players do. On Gem Garden, a daily alarm on totals raised ⟪daily_false⟫ false alarms, most of them from the live ops calendar, and missed the outage. Hourly forecast bands caught the outage within two hours, but missed the other three incidents. The detector that caught all four combined bands that knew the live ops calendar, drilldowns by platform, and checks that compare one record of the game with another.

The tracking bug had the longest effect, even though players never saw it. It made the lake's revenue fall, and a model retrained on this data kept predicting low after the fix, until we quarantined the broken days. When a code red does happen, start with how bad it is, where it is, and when it started. Afterward, add it to the incident log, so that you can use it to score the next detector.

Alerts and postmortems depend on having a team that owns them. The last chapter covers how to build a data team for a live game, how to share the on-call work so that it doesn't burn people out, and how to keep the trust of the rest of the studio.

[^c30-cox]: Crystin Cox (Nexon America), "Live Game Disasters: How to Prepare for the Worst Before It Happens," GDC Online 2011. <!-- https://gdcvault.com/play/1015044/Live-Game-Disasters-How-to -->
[^c30-adtech]: Ben Weber, *Machine Learning in Mobile AdTech*, 2026, "Building a Healthy ML Culture," which tells this incident with the full chain of whys. <!-- https://bgweber.github.io/AdtechBook/ -->
[^c30-spiral]: Ben Weber, "The ML Death Spiral and How to Get Out of It," Level Up Coding, December 15, 2026. <!-- https://levelup.gitconnected.com/the-ml-death-spiral-and-how-to-get-out-of-it-ec0dc182f077 -->
[^c30-zynga]: Alicia Shiu, "Zynga Analytics at its Peak," Amplitude, June 24, 2015, recalled by Niko Vuori, a former Zynga general manager. <!-- https://amplitude.com/blog/zynga-analytics-at-its-peak -->
[^c30-riot]: Brian Bossé (Riot Games), "Keeping Legacy Software Alive: A Case Study." <!-- https://technology.riotgames.com/node/119 -->
[^c30-roblox]: Daniel Sturman (Roblox), "Roblox Return to Service 10/28-10/31 2021," January 2022. <!-- https://about.roblox.com/newsroom/2022/01/roblox-return-to-service-10-28-10-31-2021 -->
[^c30-bungie]: Alan Blaine (Bungie), "Rescuing a Playerbase from the Doldrums," GDC 2025, as reported by PC Gamer. <!-- https://pcgamer.com/games/fps/we-made-one-big-mistake-destiny-2-developer-reveals-how-a-small-team-dedicated-to-player-retention-led-to-a-20-hour-server-outage-and-character-rollback -->
[^c30-incidents]: Ben Weber, "Machine Learning Incidents in AdTech," TDS Archive, January 29, 2025. <!-- https://medium.com/data-science/machine-learning-incidents-in-adtech-e3f48d858054 -->
[^c30-prophet]: Sean J. Taylor and Benjamin Letham, "Forecasting at Scale," *The American Statistician* 72(1), 2018. <!-- https://doi.org/10.1080/00031305.2017.1380080 -->
