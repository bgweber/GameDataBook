This chapter is about the moment a number drops and nobody planned it. DAU is down, or revenue, or a model's predictions. The chapter asks three questions in order: is the drop real, where is it, and what caused it? Then it asks a fourth, which is what to do about it, the part of the job that studios call a code red. Gem Garden plays a quarter with four incidents: a crash, an outage, a misconfigured sale, and a tracking bug. The simulator plays the same players through a quiet quarter too, so every incident's true cost is known. Four detectors are scored against the incident log, from a daily alarm to forecast bands that know the live ops calendar. The chapter ends with the tracking bug's second act, when a model retrained on broken data keeps making bad calls after the bug is fixed.

## Disasters That Announce Themselves

Crystin Cox, a live game producer at Nexon America, gave a GDC Online talk in 2011 on preparing for live game disasters.[^c30-cox] She sorted them into five levels. At the bottom are everyday problems like spam bots in chat and phishing sites. Above them come server-crashing bugs and hacks, then account takeovers and major exploits, then an in-game economy that melts down or servers that get hacked. At the top is a breach of the account database. Her advice for every level came down to four habits: monitor, communicate, know who will make the decision, and plan the compensation before you need it.

Every disaster on her scale is one that players can see. The game crashes, chat fills with spam, or prices make no sense. Players report these within minutes, on forums and in support tickets, whether or not the studio's monitoring catches them. The incidents that do the most damage to a data team are the ones players never see, because the game works and only the data is wrong.

One incident of that kind from my own work was at an ad tech company, on a demand-side platform that bought ads for mobile games.[^c30-adtech] We switched how the platform reported clicks, from calls made by the player's device to server-to-server calls. After the switch, the conversion rate from click to install dropped by 30%. Nothing errored. The models retrained every day, so for the next few days they learned the lower rates and predicted fewer installs per click. The platform bid less and spent more slowly, and the analysts who managed campaigns raised manual overbids to make up the difference. No alert caught it. An analyst did, when a large overbid increase needed approval.

We reverted the change a day after the analyst raised the alarm, but reverting didn't fix the models. The broken days were still in the training data, and every retrain learned from them again. About a week in, we excluded the affected apps from the click and install models' training sets, in the data lake. It took a few more days for the models to settle and for the overbids to come back down to where they started. The postmortem's chain of whys ended at two missing guardrails: a quarantine step for bad data before training, and a check on conversion rates whenever tracking changes roll out.[^c30-spiral]

That story has the shape of this chapter. A change broke the data without breaking the product. The drop looked like the model's fault, because predictions are where the damage showed. The fix needed two steps, undoing the change and then cleaning up what the models had learned from it.

## Gem Garden's Bad Quarter

Gem Garden runs for 13 weeks of a calendar that starts on Monday, April 6, 2026, with installs every day. Every other weekend, the live ops calendar runs Chapter 29's double-coins sale. Each player is played twice on the same random numbers, once in a quiet quarter and once in a quarter with four incidents. The four incidents, and what each one really cost, are in @tbl-redalerts-incidents.

| Incident | What broke | What it cost |
|---|---|---|
⟪incident_rows⟫

: Gem Garden's four incidents, and their true cost from the same players in a quiet quarter. Simulated data, ⟪installs⟫ installs. {#tbl-redalerts-incidents}

The incidents differ in who can see them. Players feel the crash and the outage right away. The misconfigured sale feels like a gift, and players won't report it. Nobody outside the data team can see the tracking bug, because players spend exactly what they would have, and only the data lake loses track of it. The incidents also differ in how much they move the totals. ⟪crash_sentence⟫

## Is It Real?

The first alert most games build is a daily one. A job compares yesterday's DAU or revenue with the same day a week before and pages someone if it fell too far. Zynga Poker had alarms like this, on DAU below a threshold. One day DAU fell sharply for a few hours, and nobody could find a cause before it recovered. A couple of weeks later it happened again. After hours of searching, someone checked the times of soccer matches, which lined up with both drops. Poker's players were mostly young men around the world, and a big match pulled them away from the tables.[^c30-zynga] The alarm was right that DAU fell, and wrong that anything was broken.

Gem Garden's version pages when DAU or the lake's revenue falls below 85% of the same day the week before. ⟪daily_sentence⟫ Comparing a day with one week earlier also mixes up the live ops calendar. With a sale every other weekend, the week before a sale is always quieter than the week after one, because players who have learned the calendar wait for it.

A better detector forecasts each metric hour by hour and pages when it falls outside a band around the forecast. Gem Garden's forecast for an hour is the median of the same hour one, two, and three weeks earlier, scaled by how much the game has grown since. The band comes from how far the last two weeks strayed from their forecasts, measured robustly so that one bad hour doesn't widen it. An hour outside the band is replaced by its forecast in the history the detector learns from. Otherwise an incident comes back a week later as a false alarm, since next week's forecast would expect the outage again. A page needs two hours in a row outside the band, which filters out most of the noise in hours with few players.

Each of those ideas is a line or two of `band_alerts()`, in
`code/ch30/redalerts.py`. `lags` holds the hours one, two, and three
weeks back, and the band's spread is a median absolute deviation, which
one bad hour can't move much:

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

The line `xc[h] = f[h]` is the replacement. The detector reads its history
from `xc`, a copy of the series, so an hour it flagged is remembered as
the forecast, not as the outage. The history also stops a day short of the
hour being scored, so an incident can't widen its own band.

![iOS sessions by hour around the outage on day ⟪outage_day⟫, against the forecast and the same players in a quiet quarter. The shaded band is the four hours the iOS app wouldn't load.](../assets/redalerts-outage.png){#fig-redalerts-outage width="100%" fig-alt="⟪alt_outage⟫"}

⟪outage_sentence⟫ After the outage ends, sessions spike above the forecast as the players who couldn't get in try again. That rebound is one more reason to keep flagged hours out of the history.

⟪bands_sentence⟫ Bands on totals and on each platform find big, sudden breaks. They miss the incidents that move a small group of players or move nothing that players do.

For the disasters players can see, players are a detector too. Support tickets, forum threads, store reviews, and posts on social media all spike when the game breaks, often before any metric does. They also say what broke, in the players' own words. Counting them by hour, with a band like the one on sessions, turns them into one more source of pages. Gem Garden's simulated players don't write tickets, so this chapter can't score that detector. It also can't see the incidents that matter most to a data team, since players never notice a tracking bug.

## Where Is It, and What Caused It?

The best detector Gem Garden has adds three things. The first is the calendar. The detector forecasts each hour from the same hour two and four weeks back, the same point in the last two sale cycles, so a sale weekend is compared with the last sale weekend and the waiting week with the last waiting week. The second is a drilldown. Every metric is split by platform, and the new-install funnel from @sec-funnels-and-the-first-time-user-experience is split by platform too. The third is a set of checks that know the game. These are rules that compare one record of the game with another, where a gap means something is broken, not that players changed. Two of them matter here. One compares the coins each sale purchase granted with what the catalog says it should grant. The other checks the lake's revenue against the receipts from the store.
@tbl-redalerts-detectors scores all four detectors against the incident log.

| Detector | Crash | Outage | Misconfigured sale | Tracking bug | False alarms |
|---|---|---|---|---|---|
⟪detector_rows⟫

: Hours from each incident's start to the first page, and pages that matched no incident, for four detectors over the quarter from day ⟪score_from⟫. Simulated data, ⟪installs⟫ installs. {#tbl-redalerts-detectors}

⟪best_sentence⟫

The checks that know the game do the most work, and they're the cheapest to build. A coin pack that grants ten times its coins is wrong on the first purchase, before revenue has had time to move. ⟪misconfig_sentence⟫ The lake and the receipts should agree to within a percent or two, so a gap of more is a data incident by definition. When the lake's revenue drops and the receipts don't, the drop isn't real, and the right response is to fix the pipeline, not to change the game. Gem Garden reconciles the two once a day, the way many studios check the lake against the stores' daily sales reports. So the check can't page until a day is over, the same as the daily alarm. A studio that records each receipt as its server validates it could run the same check every hour.

![Android revenue by day in the data lake and in the store's receipts, around the tracking bug. The shaded band is build 1.5.0's week, when purchase events lost the player ID.](../assets/redalerts-tracking.png){#fig-redalerts-tracking width="100%" fig-alt="⟪alt_tracking⟫"}

⟪tracking_sentence⟫

The drilldown answers where, and the change timeline answers what. A change timeline is one table of every change to the game, each stamped with when it finished rolling out, not when someone merged it. It covers client releases, server deploys, remote config pushes, model retrains, experiments, and live ops events. Chapter 29's live ops calendar is one part of it. On the ad tech platform, the timeline showed that no model had shipped in the window before the drop, and that a tracking change had just finished rolling out. That turned the question from what the model did to what else changed.[^c30-spiral] Rollouts take time, sometimes up to a day to reach every server, so a merge time can put a change on the wrong side of a drop.

The timeline can be one table, in the same shape as Chapter 29's live ops calendar (@tbl-liveops-calendar), with a row per change and a column for each thing a page needs to join on. @tbl-redalerts-timeline is Gem Garden's for the quarter, apart from the daily model retrains and the sale weekends, which are logged in tables of their own.

| Rolled out (UTC) | Kind | Platform | Change |
|---|---|---|---|
⟪timeline_rows⟫

: Gem Garden's change timeline for the quarter, one row per change, stamped when it finished rolling out. Simulated data; the changes and their hours are assumptions in the chapter's code. {#tbl-redalerts-timeline}

⟪join_sentence⟫

## When the Data Is Wrong, the Models Learn It

Gem Garden's tracking bug has a second act, the same one as my ad tech story. Chapter 27's LTV model feeds Chapter 28's bids, and it retrains often. Gem Garden's version is small. Every day, a model trained on the cohorts whose first week has ended predicts each new install's first-week revenue from their first two days. It learns from the lake, the same data the dashboards read.

![The LTV model's prediction for new installs, retrained every day on the lake, against the same model trained on correct data. The shaded band is the tracking bug's week. One line keeps the broken days in its training data, and the other leaves them out from day ⟪quarantine_day⟫ on.](../assets/redalerts-ltv.png){#fig-redalerts-ltv width="100%" fig-alt="⟪alt_ltv⟫"}

⟪ltv_sentence⟫

If bids follow the model, as they do in @sec-user-acquisition-and-attribution, a prediction ⟪ltv_low⟫ low buys fewer installs at the right price. Holding the old bids would have taken a manual overbid of ⟪overbid⟫, the same move the analysts made on the ad tech platform. Overbids like that are hard to remove once they're in place, and they hide the problem from the next person who looks.

The fix is the two guardrails from the postmortem. The first is a quarantine step. Any day an incident touched is marked in the lake, and the training jobs leave it out until someone clears it. The second is a check on every tracking change before it reaches all players. Roll it out to a share of players, and compare purchases per session, or conversions per click, with the players still on the old build.

## Code Reds

A code red is the name many studios use for an incident serious enough to pull people off their work until it's fixed. The data team's part in one is to say how bad it is, where, and since when, fast enough that the people deciding can act on it.

Cox's levels are a good start for saying how bad. Each level should come with a decision about who gets paged and who decides. A crash on one phone model is a problem for the client team in the morning. An economy problem like Gem Garden's sale needs a decision within the hour, on whether to end the sale, take back the extra coins, or let players keep them. For an economy meltdown, Cox's advice was to be ready to shut down, to keep talking to players, and to roll back the database if it came to that. Taking coins back from players who did nothing wrong is a choice to make carefully, and it's one for the game's leads, not the analyst.

Big studios publish postmortems of their worst incidents, and three of them have lessons for the data team. When a League of Legends shard in Western Europe went down for just over five hours in January 2021, the cause was a hardware failure in a database that served minor features. The alert for that database fired, but it sat in a flood of alerts from everything that failed after it, and nobody noticed it for about an hour.[^c30-riot] A detector that pages too often teaches people to skim, which is why @tbl-redalerts-detectors counts false alarms. Roblox's 73-hour outage in October 2021 was harder to diagnose because the monitoring depended on the same system that had failed.[^c30-roblox] Watch the game from outside the game, with at least one check that doesn't share the infrastructure it watches. At GDC 2025, Destiny 2's principal designer Alan Blaine described how a team formed to win back players shipped a character corruption bug. It led to a takedown of about a day and a rollback of the character database. A test pass had shown symptoms of the bug, and the team hadn't taken them seriously enough.[^c30-bungie] A live ops change can break the game as surely as a code change, so it belongs on the change timeline too.

Someone has to be holding the pager when a page fires. Most studios put the people who own the alerts on an on-call rotation, a week at a time, with a written runbook for each alert that says what to check first and who to call. A rotation is only as good as its alerts. An alert that fires every week for nothing gets muted, and then it's silent the night it matters. That's why the false alarms in @tbl-redalerts-detectors aren't a detail: a daily alarm with ⟪daily_false⟫ false pages a quarter would wear down whoever carries it.

After the code red comes the postmortem. At Twitch, we wrote postmortems around the five W's.[^c30-incidents] They ask what went wrong, when and where it happened, who was involved, and why. The why matters most. Keep asking why until the answer is something the team can fix, not someone to blame. "The model got worse" is the first why, not the last. For the data team, every postmortem should also add a row to the incident log. That log is the ground truth the detectors are scored against, and a detector that would have missed the last incident is the next thing to build.

## Frontier Methods

Gem Garden's forecasts are simple on purpose. Production systems go further in four directions.

- **Learned forecasts.** Models such as Prophet fit the trend, the weekly and daily cycles, and holidays together.[^c30-prophet] They replace the median of past weeks. The calendar's events can enter them as known effects, so a sale is forecast, not excused.
- **Automatic drilldowns.** The system searches every combination of platform, country, build, and campaign for the slice that explains most of a drop. It pages with that slice in the message, instead of the few splits someone thought of ahead of time.
- **Scoring against injected incidents.** Teams that take alerting seriously break things on purpose, in a test environment or a copy of the lake, and score the detectors on how fast they catch each kind. That's what this chapter's simulator does.
- **Triage by agents.** Language model agents can read the change timeline, run the drilldowns, and draft the first page of the postmortem. They're only as good as the timeline and the checks they can call, which is also why Gem Garden's best detector was the one that knew the game.

::: {.callout-tip title="Try it on Gem Garden"}
Run this chapter's analysis on ⟪try_installs⟫ simulated installs:

```bash
docker compose run --rm try 30
```

With a fifth of the installs, hourly purchases and revenue are sparse, and the bands by platform page more often. See which detectors still catch every incident without crying wolf. Then change one assumption at a time in `code/ch30/redalerts.py`. Shorten the outage to one hour, and see which detectors still catch it. Lower `TRACK_SHARE` until the receipts check is the only one that notices the tracking bug. Move `QUARANTINE_DAY` later, and watch the LTV model stay wrong for longer. At this size each day's LTV is noisy enough that quarantine can come out worse than doing nothing, so read that one against the chapter's full run.

:::

## Conclusion

Most of what breaks in a live game isn't a disaster players can see. It's a change that quietly breaks the data, and the alerts that matter most are the ones that can tell those changes apart from what players did. On Gem Garden, a daily alarm on totals raised ⟪daily_false⟫ false alarms, most of them from the live ops calendar, and didn't see the outage the day it happened. Hourly forecast bands caught the outage within two hours and missed everything subtler. The detector that caught all four combined bands that knew the live ops calendar, drilldowns by platform, and checks that compare one record of the game with another. The worst incident was the one with no player symptoms at all. A tracking bug made the lake's revenue fall, a model retrained on it kept predicting low after the fix, and only a quarantine of the broken days brought it back. When a code red does come, say how bad it is, where, and since when. Afterward, add it to the incident log, so the next detector is scored against it.

Alerts and postmortems only work if someone owns them, and they're only as good as the team's habits. The next chapter is about that team: how to build a data team that a live game can trust, how to share the on-call load so it doesn't burn people out, and what keeps the trust from wearing away.

[^c30-cox]: Crystin Cox (Nexon America), "Live Game Disasters: How to Prepare for the Worst Before It Happens," GDC Online 2011. <!-- https://gdcvault.com/play/1015044/Live-Game-Disasters-How-to -->
[^c30-adtech]: Ben Weber, *Machine Learning in Mobile AdTech*, 2026, "Building a Healthy ML Culture," which tells this incident with the full chain of whys. <!-- https://bgweber.github.io/AdtechBook/ -->
[^c30-spiral]: Ben Weber, "The ML Death Spiral and How to Get Out of It," Level Up Coding, December 15, 2026. <!-- https://levelup.gitconnected.com/the-ml-death-spiral-and-how-to-get-out-of-it-ec0dc182f077 -->
[^c30-zynga]: Alicia Shiu, "Zynga Analytics at its Peak," Amplitude, June 24, 2015, recalled by Niko Vuori, a former Zynga general manager. <!-- https://amplitude.com/blog/zynga-analytics-at-its-peak -->
[^c30-riot]: Brian Bossé (Riot Games), "Keeping Legacy Software Alive: A Case Study." <!-- https://technology.riotgames.com/node/119 -->
[^c30-roblox]: Daniel Sturman (Roblox), "Roblox Return to Service 10/28-10/31 2021," January 2022. <!-- https://about.roblox.com/newsroom/2022/01/roblox-return-to-service-10-28-10-31-2021 -->
[^c30-bungie]: Alan Blaine (Bungie), "Rescuing a Playerbase from the Doldrums," GDC 2025, as reported by PC Gamer. <!-- https://pcgamer.com/games/fps/we-made-one-big-mistake-destiny-2-developer-reveals-how-a-small-team-dedicated-to-player-retention-led-to-a-20-hour-server-outage-and-character-rollback -->
[^c30-incidents]: Ben Weber, "Machine Learning Incidents in AdTech," TDS Archive, January 29, 2025. <!-- https://medium.com/data-science/machine-learning-incidents-in-adtech-e3f48d858054 -->
[^c30-prophet]: Sean J. Taylor and Benjamin Letham, "Forecasting at Scale," *The American Statistician* 72(1), 2018. <!-- https://doi.org/10.1080/00031305.2017.1380080 -->
