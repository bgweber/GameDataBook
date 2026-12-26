So far, we've focused on methods, and this chapter is about the people who use them. A finding is only useful if it reaches a designer, a product manager, or the game server, and a model is only useful if it reaches players. We'll cover where a data team sits in a studio or publisher, and how pods put analysts and engineers on one roadmap. We'll then look at what it takes for a team to follow its own data end to end, how the team works week to week, and how to build a culture that keeps it shipping without burning out.

In my experience, the best teams can add a new hook to the game and follow the event all the way to a query in the lake, which is how we've built Gem Garden since Part II. *Machine Learning in Mobile AdTech* covers much of the same ground for an ad tech team,[^c31-adtech] so this chapter focuses on what's different in games.

## Where the Team Sits

In @sec-data-science-for-games, I split game data work into two kinds. Studio analytics tunes one game, alongside its designers and product managers. Publishing analytics, sometimes called central analytics, owns the work that spans games, which includes lifetime value, user acquisition, marketing, and the portfolio. Most studios end up with both, and it can be difficult to decide where to draw the line between them.

At Daybreak Game Company in 2015, we split the work into embedded and central roles.[^c31-meetings] Embedded analysts sat with the teams for H1Z1, PlanetSide 2, and DC Universe Online. They supported each game's producer and creative director on game balance, retention funnels, and the marketplace. A central analyst built the portfolio's KPIs and reports for marketing and executives, such as user acquisition funnels and the return on email campaigns. A small central group owned the data architecture and the pipeline. Every game team got its own KPIs, and the whole company saw the portfolio's. This worked well because the embedded analysts knew their games, and the central team kept everyone's definitions the same.

Electronic Arts, where I worked from 2015 to 2016, also had embedded data scientists on game teams, and this part worked well. The challenge was that there were two central data science teams. I was on Marketing Intelligence, which reported to the chief marketing officer as part of the performance media platform. Its models supported performance marketing, so its work lined up with that executive's goals. The other team was in EADP, the Digital Platform group under the chief technology officer, paired with the data platform. It built central tools that game studios could plug into their own work. There were good reasons for both of these teams, but one had a marketing focus and the other had a technology platform focus, and they approached the same problems in different ways.

Battlefield 1 is an example of a project where this mattered. In @sec-the-game-server, I described its matchmaking, a skill model whose weights the data scientists fit and the game servers computed, and in @sec-the-lake, I described getting the beta's match data out of the lake in time. Both central teams worked on that project. Marketing Intelligence focused on the model's parameters and fitting, and EADP's data scientists focused on productizing it. The main interface between the two teams was JIRA tickets. Every change to the model crossed a team boundary, a reporting line, and a ticket queue, and this led to substantial inefficiencies. I'd expect this to happen at any company where two teams do similar work without clear boundaries between them, no matter who is on the teams.

EA did invest in shared tools for data scientists. An internal R package handled data access across its warehouses, and shared notebooks served the people who worked in Scala.[^c31-recs] What was missing was the step after the notebook. Looking back, I would have pushed earlier for a shared platform where data scientists could take a model from a notebook to production themselves, with less process between the two. Databricks is one of these platforms, and EA's job postings name it today.[^c31-ea-databricks] EADP's Data & AI group now describes running a unified data platform for data, analytics, data science, and player lifecycle work across the company.[^c31-eadp] What I'd recommend is having one team that owns the platform that every team builds on, and one team for each model that owns it from fitting to production.

Studio and publishing teams also need to share information, because each one's work changes the other's numbers. When a studio makes its early levels easier or changes its economy, players spend differently in their first week. Publishing's LTV curves from @sec-predicting-ltv shift with them, and so do the bids in @sec-user-acquisition-and-attribution. We saw with the tracking bug in the last chapter how quickly a model can learn from a change that nobody told it about. One way to handle this is to share the change timeline from @sec-red-alerts between both teams. A studio's releases and config pushes go on the timeline that publishing uses to check its models, and publishing's retrains and bid changes go on the one that the studios read.

## Pods: One Roadmap from Telemetry to the Game

The structure that worked best for me was a pod. At Twitch, the mobile app had a small team of about ten people, with designers, product managers, analysts, and engineers all working from one roadmap. This worked well when we overhauled the mobile app in 2017, which I described in @sec-experiments. Every change was an experiment, and every experiment needed telemetry in place before it shipped. With the analysts and the engineers on one team, we could plan the hooks alongside the features that they measured.

Pods also help with a problem that we've run into several times in this book, which is what happens when one team hands off its work to another. In @sec-the-game-server, I described how we built a recommendation system for EverQuest Landmark by translating queries and Java into the server's C++. In @sec-playtesting-with-bots, I described how the Crazy Cake Swap simulator drifted from the game that it was meant to copy. In both cases, one team's code had to be rewritten to match another's, and it was hard to keep the two versions the same. If a pod owns a model from the telemetry to the game server, then you can avoid this.

A pod also has one roadmap. A model that needs a client update or a level designer's time will only ship if that work is planned alongside the model. If the teams have separate roadmaps, the model can be finished and unused, while the team that built it looks like it isn't delivering. A pod can also change who writes the production code. Instead of handing a script to engineers to rewrite in another language, a data scientist can submit the model as a pull request that the engineers review, which I started doing after leaving games.[^c31-recs]

The pod at Twitch didn't solve the path from the science team to production. I wrote at the time that Twitch's data scientists either owned a model as a live service or handed it off to engineering, with tradeoffs either way.[^c31-productizing] In practice, each productization was a one-off, without a blueprint.[^c31-recs] A separate machine learning team in engineering built products like recommendations of streamers to watch, and it had its own path to production. Twitch Science was a mix of user researchers and product data scientists, and its models didn't have a standard one. As I described in @sec-mixed-methods, this changed a few years after I left. Science focused on user research, and the product data scientists moved to applied scientist roles reporting to engineering managers. This gave models a path to production, and allowed the researchers to focus on why users behave the way that they do.

If you split research from data science, I'd recommend keeping the two teams in close contact. Analytics tells you what players do, and research tells you why (@sec-mixed-methods), and most questions about a game need both. On Ryse, it took both the researcher's finding and the map of player deaths to get the difficulty spike eased before launch. The simplest way to do this is a shared roadmap with the game team, or at least a weekly meeting where researchers and analysts bring their findings to the same people.

## From the Hook to the Query

Second Dinner, the studio behind *Marvel Snap*, is a good example of a team that can follow its own data end to end. A customer story from Databricks describes how the studio personalized its daily shop. Before, one feature iteration could take a month, which limited the team to about ten use cases a year. After moving the work onto one platform, it reported launching more than 50 features a year, about five times as many, and running experiments weekly instead of about ten times a year. Its data scientists could deploy on their own schedule, without waiting for a client or server release.[^c31-seconddinner] These numbers come from the vendor, so you should treat them as the studio's own account. However, it's a good example of what a shared platform allows, where the team that has the question can answer it, ship the answer, and measure what happened.

This example doesn't show how data gets from the game client to the lake, but we can see this with Gem Garden. Every event in this book has a contract (@sec-telemetry-design), code that logs it, rows in bronze and silver (@sec-the-lake), tables downstream in the lineage graph (@sec-governance-lineage-quality-and-privacy), and metrics that read those tables (@sec-core-metrics-and-the-dashboard). The script for this chapter follows one event through all of these steps. @tbl-team-trace traces two events on a lake of ⟪installs⟫ installs where the daily reward from @sec-player-features-at-portfolio-scale ships on day ⟪reward_day⟫.

| Step | `level_end` | `daily_reward_claimed` |
|---|---|---|
⟪trace_rows⟫

: Two events traced from their contracts to the metrics that read them. Simulated data, ⟪installs⟫ installs. {#tbl-team-trace}


⟪trace_sentence⟫

You can use this type of trace to check whether a hook is finished. An event that stops at silver is logged, stored, and correct, but it won't show up in any report that the studio reads. A team that owns every step can see the gap and close it in an afternoon, with a column in the player-day table and a definition in the metrics file. If the steps are split across three teams, then you'd need three tickets, and it could take a quarter.

You also need this trace in order to certify a metric. A certified metric is one that the whole studio agrees to use in reviews and decisions, and there are a few requirements for it:

- The metric has one definition, in code, like the `METRICS` in @sec-core-metrics-and-the-dashboard.
- Its lineage goes back to contracts with named owners, using the graph from @sec-governance-lineage-quality-and-privacy.
- The quality checks on its tables pass every day.
- A change to its definition goes through review.

Most of these requirements are about the team instead of the technology. Every step needs an owner, and one team, usually the central one, has to own certification itself. An embedded analyst can propose a metric, and the central team certifies it once its lineage and checks are in place. On Gem Garden, we couldn't certify a metric for daily reward claims yet, because the step from silver to gold has no owner. Dashboards should mark which metrics are certified, so that nobody mistakes a number from someone's notebook for the official one. I'd recommend starting with the handful of metrics that the monthly business review reads, and adding others once their owners and checks are in place.

We can also use these steps to describe what the data team owns. It owns the event contracts and their versions, the lake from bronze to gold, the metric definitions, the experiment readouts, the models running in the game, and the alerts from @sec-red-alerts. Game engineering owns the game server, the client, and the currency ledger. Designers own the game. The data team informs their decisions, and there will be times when a design goal is more important than a finding.

There are two more decisions to make when building a team. The first is what to buy. I'd recommend buying the parts that are the same everywhere, such as a mobile measurement partner for attribution, a cloud warehouse, and an orchestrator. Build the parts that are unique to your game, such as its telemetry, its simulator, and its models. Many small studios start with an off-the-shelf analytics service, such as Firebase, Unity Analytics, GameAnalytics, or Amplitude, and this is a good choice for a first game. You've outgrown it when you have questions that the dashboard can't answer, such as a funnel by build, an experiment readout, or a join with attribution data. At this point, you'll want the raw events in a lake that you control.

I've also used a vendor's model as the baseline for building our own twice in my career. At Sony Online Entertainment, our first-purchase and churn models replaced Sonamine's (@sec-propensity-and-uplift), and at Zynga, an in-house LTV model replaced AlgoLift (@sec-predicting-ltv). In both cases, buying first meant that we had something to compare the in-house model with on day one.

The second decision is who to hire. For a studio's first data hire, breadth is more important than depth. This means SQL and Python, enough engineering to own a pipeline, statistical judgment about skewed revenue and delayed labels, and a feel for the game. Ask candidates to play the game before the interview, and look at portfolios more than credentials. You should also be honest about the job. If most of the work is dashboards and tracking specs, a candidate who wants to build models will leave.[^c31-recs] It's also important to listen to what candidates want. At EA, a candidate interviewing for a central data science role said that they'd rather work embedded with a game team, and they were hired onto an embedded analytics team instead.

The team should then grow in stages that follow the game. In soft launch, one or two generalists set up the contracts, the lake, and the first dashboard, and answer the questions that decide whether the game launches at all. After launch, the live game needs a data engineer to keep the pipeline healthy, an analyst embedded with the designers, and someone who owns experiments. With a second or third game, the shared parts move to a central team, which includes the platform, the metric definitions, and models like LTV that span games. This is when you'll run into the same questions that we had at EA, so I'd recommend deciding who owns what before two teams start building the same thing.

Working in more than one of these roles is a good way to learn how the whole process works. I started as an analyst with the user research team at Microsoft Studios, where the job was to turn playtests into evidence that a game team would act on. At Daybreak, I led the BI and analytics team, with its embedded analysts and central reports. At EA, I was a data scientist on a central team building models for marketing, and at Twitch, I worked with a product pod and saw how much easier experiments are on one roadmap. At Zynga, I worked on machine learning at portfolio scale, with models that served every game at once. I learned something different from each of these, and moving between embedded and central roles showed me both sides of the handoffs that I described above.

Making it easy to follow an event is also useful for the coding agents that many teams now work with. This book's repository has a short file, `AGENTS.md`, that tells an agent where things are and lists a few rules that keep the numbers accurate. Analysis reads the lake and never the simulator's truth tables, the seeds stay fixed, and changes to the game go in the engine. A studio's version would add its own rules, such as read-only access to the warehouse by default and no player IDs in logs. An agent that can follow an event from the contract to the dashboard can make a change across all of these steps. I'd still have people decide what ships, especially anything that touches players or money.

Both agents and new hires need to know why things are the way that they are. A decision record is a page that covers what was decided, what else was considered, and why. For example, why is Gem Garden's golden metric level attempts per active player (@sec-core-metrics-and-the-dashboard)? Why does the economy keep lives separate from coins (@sec-economy-design)? Without this record, each new person has to go through the same debate again, or may change the decision without knowing the reason for it.

## Week to Week

In addition to where a team sits, you need to decide how it works with the rest of the studio. At Daybreak, we ran four kinds of meetings with the game teams:[^c31-meetings]

- **Analytics 101,** for everyone, explained the automated reports: what each acronym meant and why each metric was tracked.
- **Data scrums** ran weekly with each game team's leads, its brand manager, and the ecommerce team. They reviewed KPI trends against targets, picked the next analyses, and judged how promotions did.
- **Data insights meetings,** scheduled when there was something to share, presented an analysis to a game's leads and decided what to do about it. One found that an item's drop rate was set too high.
- **Monthly business reviews,** with senior management and game leads, went over the month's KPIs and key findings, with the goal of turning executives into advocates for the data.

I'd recommend keeping a close eye on the business reviews. Recurring metric meetings can take over a data team's week, especially when each one wants its own custom metrics and a written narrative. At Daybreak, we tracked a handful of metrics across every title and automated them in Tableau. We showed the reports themselves instead of copying them into slides, and the game producers wrote the narratives explaining why the numbers moved.[^c31-recs] This allowed the data team to spend its time on the analyses behind them.

There are four ways that an insight can change the game, and each one needs a different amount of work from the game team. The same 2015 talk described them with examples from Daybreak's games:[^c31-meetings]

1. **Hand off the results.** The data team analyzes and the game team decides, as with PlanetSide 2's starter bundles. It works best when the game team joins early and sees the first findings.
2. **Own a model.** The data team runs a model and sends the game a list of players to target every day or week, as with DC Universe Online's nudge system. It's fast to start, but every manual handoff is a place to fail, so automate as much as possible.
3. **Share a model.** The data team builds and validates the model, and the game team builds it into the game, as with EverQuest Landmark's recommendations. Expose many parameters, and give the game a fallback for when the model fails.
4. **Show the return.** Some work needs nothing from the game team, like A/B tests of email campaigns or ads on the PlayStation Network. Measure it and share the results to plan the next campaign.

For all four of these, the change itself is usually a remote config push, an experiment, a change to a level or the economy, or a score written to the game server. The difference is who makes the change and who maintains it afterward.

It's important to remember that the data team isn't the game's designer. In @sec-mixed-methods, Halo 3's designers rejected fixes that balanced the sniper rifle on paper but no longer felt like a sniper rifle. In @sec-tuning-difficulty, the research team measured how often players failed Sunset Overdrive's arena fights, and Insomniac's designers decided what to do about it. If a data team informs these decisions without trying to make them, then designers will be more likely to include it in the next one.

The way that you present a finding also has a big impact on whether anyone uses it. On Ryse, we found that it's better to show a problem than to describe it (@sec-mixed-methods). I'd recommend starting with the decision that the finding supports, then the one chart that makes the case, and then the caveats. Bring the finding to the meeting where the decision gets made, which at Daybreak was the weekly data scrum, instead of sending a report to a list. You should also be clear about what you don't know. If you include an honest confidence interval, people will be more likely to trust you when a finding turns out to be wrong.

It's also useful to give the team places to share its work more widely. At Twitch, long-form reports went to an email list with a high bar. At EA, data scientists presented at internal events like EA DevCon.[^c31-recs] Both companies supported talks at conferences such as GDC, and many of this book's sources are talks like those.

## Culture

One way to learn about a data team's culture is to look at what it counts as delivered. Drew Harry, who led Twitch's science team, had a test for a healthy team. Can the CEO, or another leader, name at least one way that the team contributed that quarter?[^c31-harry] His list also asked for data that people can query themselves, review of results before they're shared, controlled experiments, and the habit of reporting negative results.

It's easy for a team that ships models and moves metrics to pass this test, and harder for a team whose experiments came back negative. I think that a well-run experiment with a negative result should count as a delivery. It saved the studio from shipping something that didn't work, and you should write it up and share it like any other result. For example, the mobile web chat test at Twitch that I described in @sec-experiments found no significant shift in the golden metric, but it still gave the product team a clear answer to use in its decision. This is another reason to have a shared roadmap, because the game team chose to run the experiment too.

You can also build trust with small wins. I'd recommend splitting the team's work into two types. Evergreen work is what the team can do on its own, such as metric fixes, retrained models, and faster readouts, while longer projects need a game team's roadmap. The evergreen work gives you a steady record of delivery, and this makes it easier to ask for patience on the longer projects.

How you handle incidents also matters. When a metric drops after a client release, the data team usually hears about it first, often as "the dashboard is wrong." In @sec-red-alerts, we covered how to use a change timeline to find out what shipped in the window, and how a blameless postmortem looks for the missing guardrail instead of the person. I'd recommend inviting the game teams to the data team's postmortems, and asking to attend theirs. Share the write-ups widely, including the ones where the data team caused the incident.[^c31-allspaw] If you're open about your own mistakes, other teams will be more willing to work with you on the next incident.

Live games also have some additional sources of stress. Players are online in every time zone, launches and live events land on weekends, and a sale that goes wrong on Saturday night can't wait for Monday. The game industry also has a long history of crunch. In the 2023 Developer Satisfaction Survey from the International Game Developers Association, 28% of respondents said their job involved crunch, down from 33% in 2021.[^c31-igda] The World Health Organization describes burnout as the result of chronic workplace stress that hasn't been successfully managed, which means that a team should look for the cause in the workplace, and not in the person.[^c31-who]

For a data team, much of this stress comes from the on-call rotation in @sec-red-alerts. There are a few things that can help:

- Page people at night only for problems that need someone right away, and leave the rest for working hours.
- Plan the rotation around the live ops calendar from @sec-live-ops, so that the weekend of a big sale has someone rested on call and someone senior a phone call away.
- Rotate fairly, give people time to recover after a bad night, and don't let one expert become the person that everyone calls.
- Keep a written log of what the team shipped, so that you can look up the answers after an incident.
- Get to know people on the game teams before something goes wrong, so that your first conversation with an engineer or a producer isn't in the middle of a code red.

If you lead the team, then part of your job is to absorb pressure from above instead of passing it down.

::: {.callout-tip title="Try it on Gem Garden"}
Trace this chapter's two events on ⟪installs⟫ simulated installs:

```bash
docker compose run --rm try 31
```

Then draw an ownership map for each trace. Make a table with a row for each step, from the contract to the metrics, and two columns: who owns the step, and whether it crosses a team boundary on the way to the next one. Start with Gem Garden. Its contracts name an owner, `game-analytics`. Decide who would own the rest at a studio that's Gem Garden's size, including the logging code, the game server, the pipeline, and the metrics, and mark any step with no owner. The daily reward's step from silver to gold should be one of these, and it's the reason that no report can see the feature. Then draw the same map for a game that you work on, or one that you know well. Count the boundaries that an event crosses between the hook and the dashboard, and note which team would have to notice a gap like the daily reward's. To close the gap yourself, add a column to the player-day table and a metric to `METRICS` in `code/ch09/metrics.py`, and trace again with `--events daily_reward_claimed`.

:::

## Conclusion

The best data teams that I've worked with could follow their own data from the hook in the client to the query in the lake. They sit close enough to the game to know it, share a platform and a set of definitions with every other team, and own each model from fitting to production. At Daybreak, embedded analysts and a small central team made this work. At EA, having two central teams with different goals and a ticket queue between them made it harder to ship a shared project. At Twitch, a pod of about ten people on one roadmap made experiments easy to measure, and a standard path to production came later.

On Gem Garden, our trace showed that one event makes it through every step and another stops at silver, and a team that owns all of the steps could close this gap in an afternoon. I'd put just as much effort into how the team works, which includes meetings that turn findings into decisions, counting negative results as delivered, postmortems that look for guardrails, and on-call shifts that don't wear people down.

We've now covered every step of the analytics loop. In the epilogue, we'll use everything that we've built to make and tune 15 new levels for Gem Garden, and then look at what's next.

[^c31-adtech]: Ben Weber, *Machine Learning in Mobile AdTech*, 2026, "Building the ML Team" and "Building a Healthy ML Culture." <!-- https://bgweber.github.io/AdtechBook/ -->
[^c31-meetings]: Ben Weber, "Holding Effective Data Meetings," Gaming Analytics Summit, San Francisco, April 30, 2015, while Director of BI and Analytics at Daybreak Game Company. <!-- https://www.slideshare.net/slideshow/holding-effective-data-meetings/59136348 -->
[^c31-ea-databricks]: For example, Electronic Arts, "Data Scientist" (Frostbite Analytics), asking for experience with "ML and analytics platforms such as Databricks or SageMaker." <!-- https://jobs.ea.com/en_US/careers/JobDetail/Data-Scientist/207485 -->
[^c31-eadp]: Electronic Arts, "Software Engineer I, Data Platform" (EADP Data & AI). <!-- https://jobs.ea.com/en_US/careers/JobDetail/Software-Engineer-I-Data-Platform/200554 -->
[^c31-productizing]: Ben Weber, "Productizing Data Science at Twitch," Twitch Blog, June 1, 2017. <!-- https://blog.twitch.tv/en/2017/06/01/productizing-data-science-at-twitch-67a643fd8c44/ -->
[^c31-recs]: Ben Weber, "7 Recommendations for Data Science Leaders," Game Developer, October 24, 2017. <!-- https://gamedeveloper.com/business/7-recommendations-for-data-science-leaders -->
[^c31-seconddinner]: Databricks, "Second Dinner" customer story, October 2024. <!-- https://www.databricks.com/customers/second-dinner -->
[^c31-harry]: Drew Harry, "What Makes a Great Data Science Team?," Twitch Blog, July 12, 2016. <!-- https://blog.twitch.tv/en/2016/07/12/what-makes-a-great-data-science-team-891c056a3a36 -->
[^c31-allspaw]: John Allspaw, "Blameless PostMortems and a Just Culture," Etsy Code as Craft, 2012. <!-- https://www.etsy.com/codeascraft/blameless-postmortems -->
[^c31-igda]: International Game Developers Association and Western University, 2023 Developer Satisfaction Survey, press release, May 2, 2024. <!-- https://igda.org/?p=8060 -->
[^c31-who]: World Health Organization, "Burn-out an 'occupational phenomenon': International Classification of Diseases," May 28, 2019. <!-- https://www.who.int/news-room/detail/28-05-2019-burn-out-an-occupational-phenomenon-international-classification-of-diseases -->
