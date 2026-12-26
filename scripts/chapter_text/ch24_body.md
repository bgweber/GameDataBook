A free-to-play game needs an economy that gives players a reason to spend without pushing them away. In this chapter, we'll design Gem Garden's economy and test it on the simulator. We'll start with sources and sinks, which describe where currency comes from and where it goes, and then run Gem Garden's economy on the hidden players to find where they hoard coins or run out. We'll then run three experiments, each one a design decision that a studio may need to make. The first pays coins for replaying beaten levels, the second ties lives to coins in a single currency, and the third adds the out-of-moves offer that we left out when tuning difficulty. We'll finish with rewarded ads, event passes, and the rules that now govern in-game currencies.

When I joined the user research team at Microsoft Studios, Xbox Live Arcade was starting to experiment with free-to-play games. The portfolio included *Happy Wars*, *World of Tanks: Xbox 360 Edition*, and *Ascend: Hand of Kul*, an action RPG from Signal Studios.[^c24-ascend] *Ascend* launched on Xbox 360 in September 2013 as a free beta. The team had telemetry early, with some of the tracking gaps of the Xbox 360 platform. The game went through playtests, a staged rollout, and then a wider launch, with support from the game's own analytics and from the Microsoft Studios analytics team.

*Ascend* had one currency, called Souls. Players earned Souls by defeating enemies, or bought them with real money, and spent them to upgrade and repair their weapons and armor. This meant that item durability had the biggest impact on the economy. If items are too brittle, players' weapons fall apart, they get frustrated, and they quit early. If they're too durable, players can grind enemies for Souls without ever needing to pay. My role was analysis. I pulled the data that showed players hitting the first problem, at a point where all of their items were falling apart and they could no longer progress. Reviewers ran into this too. One review found the repairs irritatingly frequent, sell prices low, and the reviewer's own hero left almost without armor after running out of Souls.[^c24-asylum]

There's another problem with having a single currency, which is that if players find an exploit, or an easy place to grind, then there's no reason to buy the currency. *Destiny* had a famous case of this in 2014, when players found a cave with endlessly spawning enemies and shot into it for hours to farm loot. Bungie closed the cave within weeks and raised loot drops across the game.[^c24-lootcave] Developers can also change how much currency players earn. Signal's patch notes for the PC version raised the Souls that controlled sites paid each hour from 10 to 100.[^c24-patch]

*Ascend* used durability to prevent easy grinding. Weapons wore down in every fight, so the classic strategy of farming weaker enemies didn't work, because an axe fell apart against easy enemies too. *Dark Souls* also wears weapons down, and teaches players to manage it through play, while in *Ascend* the solution was meant to be paying. The developers used the feedback from our research and slowed how fast items wore down. They had designed one encounter as a difficulty check and a moment to sell Souls, but the data showed that it was mostly a point where players quit. *Ascend* stayed in beta on Xbox 360, because the team never found a balance that would allow a full release. Microsoft closed the Xbox 360 version in November 2014, a little over a year after launch.[^c24-close]

Most free-to-play games now use more than one currency, so that a designer can change one part of the economy without affecting the others. Gem Garden is built this way, with lives and coins. Lives come back on a timer, and coins come from wins and the store. In this chapter, we'll compare this design with the one that *Ascend* used, on players whose true willingness to pay the simulator knows.

## Sources and Sinks

A game economy has four parts. Currencies are what players hold, faucets (also called sources) put currency in, and sinks take it out. Converters turn one resource into another, such as a store that turns real money into coins.[^c24-unity] The designer's job is to pace the faucets and sinks so that players always have something to earn and something worth spending on. Most free-to-play games use at least two separate currencies.[^c24-unity-2]

Sinks are usually the harder part to design. Vili Lehdonvirta's talk at GDC 2014 sorted six currency sinks and eleven item sinks by how easy each is to adjust and how willingly players accept it.[^c24-lehdonvirta] Items that wear out, as *Ascend*'s did, rate poorly on acceptance, because players notice and resent every repair. *Game Balance*, by Ian Schreiber and Brenda Romero, covers the tools that designers use for this work, with cost curves, economic systems, and the spreadsheets that model them.[^c24-balance] Ernest Adams and Joris Dormans's Machinations diagrams draw an economy as flows between pools, so that a designer can see a faucet outrunning a sink before there's any code.[^c24-machinations]

There are also newer books that focus on free-to-play. Will Luton's *Free-to-Play* explains virtual currencies and the pinch points where supply runs short and demand appears.[^c24-luton] Charlie Czerkawski is an economy and monetization designer whose work includes *Shadowgun Legends*, and his *Game Economy Design* covers the metagame, monetization, and live operations.[^c24-czerkawski] Oscar Clark's *Playing with Balance* adds sustainability and ethical design, and argues that short-term exploitative tactics undermine long-term loyalty.[^c24-clark]

⟪tbl_economy⟫

@tbl-economy-gem-garden lists Gem Garden's economy, using the web game's placeholder prices. We can use a spreadsheet to check its pacing. For example, a player who wins one new level a session earns ⟪fw_normal⟫ coins on a normal level, so a ⟪refill⟫-coin refill costs about ⟪wins_per_refill⟫ first wins. However, a spreadsheet can't tell us how many players lose enough to need a refill, or when. Lehdonvirta's talk models a sink in a spreadsheet, and I'd recommend starting there. The simulator can then answer these additional questions, because its players lose levels at the rates that the bot measured, and quit when they're frustrated or bored.

## Gem Garden's Economy in the Simulator

For the experiments in this chapter, we'll use the hidden players, with ⟪installs⟫ installs over ⟪install_days⟫ days, followed for ⟪days⟫ days. Every run uses the same players and the same seeds, so that we can compare each change on the same people, and every number is over a player's first ⟪horizon⟫ days.

We need to make one fix first. When we built the game server, we found that the simulator gives lives back only at the start of a session, while the game server gives them back whenever the timer says so. This could matter for an economy, since running out of lives is the moment when a player decides whether to pay. The simulator now has an `economy` option that can follow the server's clock. On the same players, the shortcut changed 30-day revenue by ⟪srv_rev⟫ a player (standard error ⟪srv_rev_se⟫), and week-5 retention by ⟪srv_w5⟫ points. ⟪srv_sentence⟫ Every run below uses the server's clock.

The first thing that we found is that players accumulate far more coins than they spend. Over their first ⟪horizon⟫ days, players earned ⟪faucet_wins⟫ coins each on average from first wins and bought ⟪faucet_buy⟫ more, while refills took out ⟪sink_refill⟫. Refills are the only sink that the simulated players use, since they don't buy hammers, and refills don't keep up.

We can calculate sources and sinks directly from the coin ledger, which has the rows that become `coins_changed` events. The listing below sums them by reason, in `code/ch24/economy.py`:

```python
sinks = (co[(co.d < HORIZON) & (co.delta < 0)]
         .groupby("reason").delta.sum().abs())
faucets = (co[(co.d < HORIZON) & (co.delta > 0)]
           .groupby("reason").delta.sum())
```

A studio can run the same two lines on its own ledger. If the faucets outrun the sinks for players who are still playing, then balances grow, and players have less reason to want more coins. @fig-economy-coins follows the coin balances of players still playing in their fourth week. On day 28, half of those players held more than ⟪bal28_median⟫ coins, enough for ⟪bal28_refills⟫ refills. Among players who never paid, only ⟪np_dry⟫ held less than one refill's worth.

![Median coin balance of players still playing in their fourth week, at the end of days 1, 7, 14, and 28 since install, with and without the out-of-moves offer. The dashed line is the price of a refill. Simulated data, ⟪installs⟫ installs.](../assets/economy-coins.png){#fig-economy-coins fig-alt="Line chart of median coin balance against day since install, at days 1, 7, 14, and 28. As built, the median climbs from about ⟪bal1_median⟫ on day 1 to ⟪bal28_median⟫ on day 28, far above the dashed refill price of ⟪refill⟫. With the out-of-moves offer the median stays near ⟪offer_bal28_median⟫ by day 28."}

When balances grow like this, it usually means that the economy needs another sink. A player who can always afford a refill has no reason to visit the store, and a first win pays the same whether the player has 300 coins or 30,000. The simulated players never buy hammers, the other sink, and I never used one in my playtests either. A player is most likely to use a hammer when they're close to a level's goals, so it could be a first step toward spending, and we could add it to the simulator. Most match-3 games use an out-of-moves offer as a sink, which we'll test later in this chapter, and @fig-economy-coins shows how much lower balances are with this offer.

## Grinding Against Buying

*Ascend* paid Souls for every kill but wore weapons down in every fight, so grinding cost about as much as it earned. Gem Garden pays coins only for a level's first win. In the first experiment, we'll also pay coins for wins on levels that a player has already beaten, at ⟪grind_list⟫ coins a win. If a player has lost the current level twice and can't afford a refill, then they'll replay the beaten level that they're most likely to win, instead of trying again.

⟪grind_sentence⟫ ⟪grind_share_sentence⟫ The simulator knows each player's willingness to pay.
⟪grind_top_sentence⟫

⟪grind_w5_sentence⟫ The replays weren't easy for the players who needed them. A player grinds when they're stuck and short of coins, and these players won only ⟪grind_win⟫ of their replays, even on the beaten level that they were most likely to win. In the simulator, a lost replay costs a life and adds frustration like any loss, and a win counts as an easy win for boredom. Both of these are assumptions about how players feel, and we weren't able to calibrate boredom tolerance from telemetry. A studio would need to run an experiment to measure this effect.

## One Currency or Two

In *Ascend*, players bought repairs with the same Souls that bought everything else. The closest version of this in Gem Garden is to remove the life timer, so that lives come back only by paying coins. In the second experiment, we'll run Gem Garden both ways at refill prices of ⟪price_list⟫ coins.

![Revenue and week-5 retention over a player's first 30 days at three refill prices, with lives on a 30-minute timer (two currencies) and with lives that come back only by paying coins (one currency). Simulated data, ⟪installs⟫ installs in each run.](../assets/economy-currencies.png){#fig-economy-currencies fig-alt="Two line charts against the refill price of 250, 500, and 1,000 coins. On the left, revenue per player: with the timer it stays near ⟪sep_rev_500⟫, and with coins only it is several times higher, rising with price. On the right, week-5 retention: with the timer it is flat near ⟪sep_w5_500⟫, and with coins only it falls as the price rises."}

@fig-economy-currencies shows the results. With one currency, revenue was ⟪one_vs_two_rev⟫ times as high at a ⟪refill⟫-coin refill, because a player who is out of lives and coins can only continue by going to the store. However, retention was much lower. Week-5 retention fell from ⟪sep_w5_500⟫ to ⟪one_w5_500⟫, and ⟪one_early⟫ of installs quit after playing on three days or fewer, against ⟪sep_early⟫ with the timer.

It also becomes harder to change prices. With the timer, moving the refill price from ⟪price_lo⟫ to ⟪price_hi⟫ coins moved week-5 retention by ⟪sep_w5_span⟫ points. With one currency, the same change moved it by ⟪one_w5_span⟫. When there's only one currency, every player runs into every price, so any change to a price is also a change to retention. With two currencies, a designer can set prices in the store without having as much of an effect on the rest of the game.

The only difference between the two versions is how lives come back. In `sim/gemsim/play.py`, the one-currency version leaves this function before it adds any lives:

```python
def regen(now: float) -> None:
    nonlocal lives, life_clock
    if regen_mode == "none":
        return
    if lives < MAX_LIVES and life_clock is not None:
        back = int((now - life_clock) // LIFE_SECONDS)
        if back > 0:
            gained = min(back, MAX_LIVES - lives)
            lives += gained
```

The revenue results depend on how the simulator's players buy. A player who is out of lives and unable to refill buys a coin pack with a chance that rises with willingness to pay and frustration, and otherwise stops for the session. Without a timer, this player gets the same choice every session until they pay or quit. We don't model what *Ascend*'s reviews describe, where players feel that they're being pushed to pay and leave a bad review, so the simulator likely overestimates what one currency would earn over a longer period.

## The Out-of-Moves Offer

In @sec-tuning-difficulty, we found that harder levels earned more in the simulator, but the genre's main source of revenue was missing. Games like Royal Match earn most of their money on the screen that appears when a player runs out of moves, which offers a few more moves for coins.[^c24-naavik] I've heard a purchase made at that moment called a desperate buy, and it's highly effective.

We've now added this offer to the simulator, but not to the web game. After running out of moves, a player is offered ⟪em_moves⟫ more moves for ⟪em_coins⟫ coins. They take it with a chance that rises as the goals left shrink. A player without enough coins may buy a coin pack first, with a chance that depends on willingness to pay, frustration, and how close they came. Whether the extra moves win comes from the bot's tables at ⟪em_moves⟫ more moves, scaled by how close the player was.

The offer is a few lines of `simulate_player()`, in `sim/gemsim/play.py`, in the branch where an attempt runs out of moves. `close` is the share of the goals done, and `pack_shift` is the setting for the desperate buy:

```python
if extra is not None:
    # The out-of-moves offer: more moves for coins.
    close = 1.0 - left
    take = False
    if coins >= extra["coins"]:
        take = econ_rng.random() < sigmoid(-2.0 + 4.0 * close)
    elif econ_rng.random() < sigmoid(
            p.spend - 2.9 + extra.get("pack_shift", 0.0)
            + 0.3 * frustration + 1.5 * (close - 0.5)):
        pack = (COIN_PACKS[0] if p.spend < 1.0
                else COIN_PACKS[1] if p.spend < 2.5 else COIN_PACKS[2])
        ...
        take = True
    if take:
        coins -= extra["coins"]
        ...
        q = float(np.interp(min(max(skill, 0.0), 1.0), lv.skills,
                            extra["win"][base]))
        q = min(1.0, max(0.0, q * close
                         / max(0.05, 1.0 - lv.left_lost[base])))
        won = econ_rng.random() < q
```

⟪tbl_offer⟫

Players took the offer at ⟪em_take⟫ of the attempts that ran out of moves, and ⟪em_won⟫ of the offers that they took ended in a win. @tbl-economy-offer shows why this type of offer works. The closer a player was to winning, the more often they bought, and the more often the moves were enough. Revenue over the first ⟪horizon⟫ days rose from ⟪base_rev⟫ to ⟪offer_rev⟫ a player, and the share of players who paid anything rose from ⟪base_payers⟫ to ⟪offer_payers⟫. ⟪offer_w5_sentence⟫

How much the offer earns depends on one setting, which is how often a player who is short of coins buys a coin pack to keep going. We can't calibrate this using Gem Garden's telemetry, because the game has never shown the offer. At the settings on either side of the one that we used, 30-day revenue was ⟪sens_lo_rev⟫ and ⟪sens_hi_rev⟫ a player. The offer earns more than the refill at every setting that we tried, but you'd need to test it in the game to find out how much more. This would be an easy test to run, because the offer is a config change.

The offer also changes the relationship between difficulty and revenue. @fig-economy-offer repeats the move-limit experiment from @sec-tuning-difficulty, with every level played at 6 fewer, 3 fewer, the designed, 3 more, or 6 more moves, with and without the offer. Without it, revenue at the hardest limits came from refills. With it, ⟪exp_sentence⟫ ⟪exp_w5_sentence⟫ The designer still has to decide between revenue and retention. Every near miss is now a chance to make a sale, so a harder limit earns more from the players who keep playing.

![Revenue and week-5 retention over a player's first 30 days for five groups that played every level with a different move limit, with and without the out-of-moves offer. Error bars are one standard error. Simulated data, ⟪installs⟫ installs in each run.](../assets/economy-offer.png){#fig-economy-offer fig-alt="Two charts against the move limit offset from 6 fewer to 6 more moves. On the left, revenue per player with the offer is far above revenue without it, and highest at the hardest limits. On the right, week-5 retention is lowest at 6 fewer moves in both runs."}

## Rewarded Ads

Many match-3 games also reward players for watching an ad, with a life, a few moves, or a booster. Gem Garden's playable game has no ads, but we can still test one in the simulator. When a player is out of lives, they watch a rewarded ad for one life with chance ⟪ad_watch⟫, up to ⟪ad_cap⟫ a day, and each view earns the game ⟪ad_usd⟫, which assumes $10 for a thousand views.

⟪ad_lead⟫ Players watched ⟪ad_views⟫ ads each over their first ⟪horizon⟫ days, worth ⟪ad_rev⟫ a player. ⟪ad_iap_sentence⟫ We can also use the simulator to see whose purchases changed. Among the tenth of players most willing to pay, revenue changed by ⟪ad_top⟫ a player. This effect is called cannibalization, and in a real game you'd need to run an experiment to estimate it. The result depends on the value of a view and on how often players choose an ad over a refill, and both of these are assumptions. ⟪ad_breakeven_sentence⟫ The value of an impression is set by the ad networks and bidders on the other side of the market, which I cover in my book *Machine Learning in Mobile AdTech*.[^c24-adtech]

## Events and Passes

Gem Garden has no live events and no season pass, but most long-running free-to-play games do, and both are part of the economy. *Empires & Puzzles*, a match-3 RPG from Small Giant, which Zynga bought in 2019,[^c24-zynga] runs events with a path of milestones. The one tied to the Giants Pass runs 28 days with 30 milestones, and each milestone has free rewards. The pass is a purchase that adds premium rewards on top of the free ones.[^c24-giants] The game later sold its Valor and Giants passes in its own web store too.[^c24-valor] Events can be a large share of revenue for games like this one. While I was at Zynga, *Empires & Puzzles* had a $1 million day during an event.

In terms of sources and sinks, a pass is a faucet that the player buys. Progress along a path works like a separate currency, which players earn in the event and spend on milestones. When this progress resets at the event's end, it's also a sink. If you're running an event, you can measure the same things that we've measured in this chapter. For example, you can track where players' progress accumulates or runs short, which milestones players stall at, and whether the pass takes revenue from the store or adds to it. We'll cover running events in @sec-live-ops.

## Veterans and Social Economies

Gem Garden's players already accumulate coins over their first 30 days, and the game has only 50 levels. A game that runs for years has players who are hundreds of levels in, who have mastered the mechanics and win most levels on the first try. Each win pays, few attempts need a refill, and they have nothing to spend their coins on. This is a form of inflation inside one player's account, and a sale or a gift of coins isn't worth much to a player who already has more than they can spend.

One option is to add a sink for these players, such as cosmetics, collections, entry to harder events, or boosters that matter only on the hardest levels. Another is a faucet that pays in event progress instead of the shared currency. To find out whether you have this problem, I'd recommend tracking balances by how far players have progressed, in addition to days since install, and looking for a group whose balance only goes up.

Social features connect the economies of different players. Many match-3 games let players send lives to friends or ask their team for them, and team chests pay out when a group reaches a goal together. A gifted life is a faucet for the player who receives it and usually costs the sender nothing, so a refill price that works for solo players will be too high for a player on an active team. It's also harder to run experiments. If treated players send gifts to players in the control group, then the control group's economy changes as well. We covered this problem in @sec-experiments, and you can handle it the same way, by assigning whole teams together instead of single players. Gem Garden's simulated players don't interact, so you'd need a game with these features to measure the effects.

## Rules on Virtual Currencies

Economy design also has to follow consumer law, and these laws are changing, so this section is dated December 2026. In March 2025, the EU's Consumer Protection Cooperation Network, the national consumer authorities working with the European Commission, published key principles on in-game virtual currencies.[^c24-cpc] They ask for clear prices and information before purchase, no practices that hide what digital content costs, respect for the right of withdrawal, and care for vulnerable players such as children. They also discourage using several virtual currencies in one game, or making players exchange one for another.[^c24-reedsmith] The principles cover currencies bought with real money, and don't cover ones that can only be earned in play.[^c24-linklaters] This means that the split that I'd recommend, with an earned currency apart from a paid one, is consistent with these principles, but having several paid currencies isn't.

As we covered in @sec-governance-lineage-quality-and-privacy, the network opened coordinated action against the companies behind nine games in September 2026, and the Commission published its proposal for a Digital Fairness Act in November. The act would require a game to show the real-money value of an item priced in a paid virtual currency.[^c24-pinsent] For games aimed at minors, paid virtual currencies would be off by default until a parent turns them on.[^c24-lewissilkin] The proposal goes next to the European Parliament and the Council, and its details may change. Gem Garden's coins are both sold for money and earned in play, so I'd recommend preparing for this by showing what each item costs in money. This is simple to build, because the server already knows the price of every coin that a player bought.

## Frontier Methods

- **Pricing the grind.** Lundy, Raman, Fu, and Leyton-Brown model games whose players wait or grind and are offered a skip for money, and derive how a designer should price the skip.[^c24-lundy] Gem Garden's life timer and refill have this same structure. You could use a simulator like this one to check this type of model against players who don't follow it.
- **Personalized economies.** Ascarza, Netzer, and Runge's field experiment varied difficulty by player and measured both retention and revenue.[^c24-ascarza] You can use the same design for offers. In @sec-recommendations-and-personalized-offers, we'll cover how to choose which offer a player sees, and why we personalize offers and not prices.
- **When a spreadsheet is enough.** For checking the pacing of faucets and sinks, a spreadsheet or a Machinations diagram will give you an answer in minutes. A simulator is worth the additional work when the question is how players respond, such as who grinds, who pays, and who quits.

::: {.callout-tip title="Try it on Gem Garden"}
Run the economy experiments on a smaller population:

```
docker compose run --rm try 24
```

It runs every experiment in this chapter on ⟪try_installs⟫ installs and prints
revenue, retention, and the coin balances for each, in about ⟪try_minutes⟫
minutes. To try your own economy, change the prices at the top of
`code/ch24/economy.py`, such as the refill price or the offer's moves and
coins, and run it again.

:::

## Conclusion

What I learned from *Ascend* is that it's hard to balance an economy when everything depends on one currency. Durability, the store, and late-game income all changed the same balance, and the team never found the right one. Gem Garden splits lives from coins. When we tied them together on the simulator's players, the game earned more and kept fewer players, and its retention changed with every price. ⟪grind_conclusion⟫

We also found that Gem Garden's players accumulate coins, because first wins pay faster than refills drain. The out-of-moves offer is a sink that brings these balances down, and it turns near misses into revenue. Every one of these predictions depends on how the simulated players buy, and you'd need to test them in the game to confirm them. However, you can use the same methods for any economy, which are tracking sources and sinks, testing a price before it ships, and looking at retention alongside revenue.

This completes Part IV, where we used data to tune the game's difficulty, levels, and economy. In Part V, we'll focus on the players who pay.

[^c24-ascend]: Wikipedia, "Ascend: Hand of Kul." <!-- https://en.wikipedia.org/wiki/Ascend:_Hand_of_Kul ; Xbox Live Arcade Sept 25, 2013; beta; never saw full release; delisted Aug 18, 2014; servers closed Nov 18, 2014 -->
[^c24-asylum]: Matt Gander, "Ascend: Hand of Kul – Review," Games Asylum, 2013. <!-- https://www.gamesasylum.com/2013/10/08/ascend-hand-of-kul-review/ -->
[^c24-lootcave]: Engadget, "Bungie Closes Destiny's 'Loot Cave,' Discusses Future Fixes," 2014. <!-- https://www.engadget.com/2014/09/25/bungie-closes-destinys-loot-cave-discusses-future-fixes/ -->
[^c24-patch]: Signal Studios, "Patch #6 Notes!," Ascend: Hand of Kul news on Steam, June 17, 2014. <!-- https://steamcommunity.com/app/233630/allnews/ -->
[^c24-close]: Windows Central, "Xbox 360 Free-to-Play Game Ascend: Hand of Kul Shutting Down Nov. 18," 2014. <!-- https://www.windowscentral.com/xbox-360-free-play-game-ascend-hand-kul-shutting-down-nov-18 ; also Game Informer, Aug 21, 2014 -->
[^c24-unity]: Daniel Godley (Unity), "How to Design a Game Economy That Supports IAP, Hybrid, and D2C Transactions," Unity, 2026. <!-- https://unity.com/resources/game-economy-design-guide -->
[^c24-unity-2]: Daniel Godley (Unity), "How to Design a Game Economy That Supports IAP, Hybrid, and D2C Transactions," Unity, 2026. <!-- https://unity.com/resources/game-economy-design-guide -->
[^c24-lehdonvirta]: Vili Lehdonvirta (Oxford Internet Institute), "Economic Balancing and Improved Monetization Through Clever Sink Design," GDC Free to Play Design and Business Summit, 2014. <!-- https://gdcvault.com/play/1020524/Economic-Balancing-and-Improved-Monetization ; slides: https://fr2.slideshare.net/vlehdonv/economic-balancing-and-improved-monetization-through-clever-sink-design-gdc-2014-f2p-summit -->
[^c24-balance]: Ian Schreiber and Brenda Romero, *Game Balance*, CRC Press, 2021. <!-- https://www.routledge.com/Game-Balance/Schreiber-Romero/p/book/9781315156422 -->
[^c24-machinations]: Ernest Adams and Joris Dormans, *Game Mechanics: Advanced Game Design*, New Riders, 2012. <!-- https://www.oreilly.com/library/view/game-mechanics-advanced/9780132946728/ -->

[^c24-luton]: Will Luton, *Free-to-Play: Making Money From Games You Give Away*, New Riders, 2013. <!-- https://www.oreilly.com/library/view/free-to-play-making-money/9780133411263/ -->

[^c24-czerkawski]: Charlie Czerkawski, *Game Economy Design: Metagame, Monetization and Live Operations*, CRC Press, 2024. <!-- https://www.routledge.com/Game-Economy-Design-Metagame-Monetization-and-Live-Operations/Czerkawski/p/book/9781032479927 -->

[^c24-clark]: Oscar Clark, *Playing with Balance: Game Economy Design*, CRC Press, 2026. <!-- https://libcat.library.tamu.edu/Record/in00005779052 -->
[^c24-naavik]: Harshal Karvande, "Puzzle Games Go Super," Naavik, March 10, 2024. <!-- https://naavik.co/digest/puzzle-games-go-super/ -->
[^c24-adtech]: Ben Weber, *Machine Learning in Mobile AdTech*, 2026. <!-- https://bgweber.github.io/AdtechBook/ -->
[^c24-zynga]: Zynga Inc., Form 10-K for 2019, "Small Giant Games Acquisition," 2020. <!-- https://www.sec.gov/Archives/edgar/data/1439404/000156459020007803/znga-10k_20191231.htm -->
[^c24-giants]: Small Giant Games, "What Is the Giants Pass?," Empires & Puzzles help center. <!-- https://smallgiantgames.helpshift.com/hc/en/4-empires-puzzles/faq/1072-what-is-the-giants-pass/?l=en -->
[^c24-valor]: Small Giant Games, "Giant Passes Are Coming to the E&P Store!," Empires & Puzzles news, June 29, 2023. <!-- https://www.empiresandpuzzles.com/news/giant-pass-ep-store -->
[^c24-cpc]: Forbrukertilsynet (Norwegian Consumer Authority), "National Consumer Authorities and Commission Take Action on Harmful Practices in the Gaming Industry," March 21, 2025. <!-- https://www.forbrukertilsynet.no/eng-articles/national-consumer-authorities-and-commission-take-action-on-harmful-practices-in-the-gaming-industry ; European Commission, coordinated actions page: https://commission.europa.eu/topics/consumers/consumer-rights-and-complaints/enforcement-consumer-protection/coordinated-actions/social-media-online-games-and-search-engines_en -->
[^c24-reedsmith]: Reed Smith, "Q&As on the EU Consumer Protection Authorities' Joint Guidance Paper," 2025. <!-- https://www.reedsmith.com/articles/qas-on-the-eu-consumer-protection-authorities-joint-guidance-paper/ -->
[^c24-linklaters]: Linklaters, "Game Changer: EU Introduces Consumer Protection Guidance for In-Game Virtual Currencies," 2025. <!-- https://techinsights.linklaters.com/post/102k6t4/game-changer-eu-introduces-consumer-protection-guidance-for-in-game-virtual-curr -->
[^c24-pinsent]: Pinsent Masons, "Digital Fairness Act Proposal Puts Video Game Monetisation Models in Focus," Out-Law, 2026. <!-- https://www.pinsentmasons.com/out-law/analysis/digital-fairness-act-proposal-puts-video-game-monetisation-models-in-focus ; CPC action Sept 30, 2026; proposal Nov 11, 2026, COM(2026) 1100 -->
[^c24-lewissilkin]: Laura Harper, Aaron Trebble, and Helen Hart (Lewis Silkin), "Come On Now, Play Fair: What the Digital Fairness Act Means for Video Games," November 12, 2026. <!-- https://www.lewissilkin.com/insights/2026/11/12/come-on-now-play-fair-what-the-digital-fairness-act-means-for-video-games-102o9e6 ; Article 14 real-money value; minors default off -->
[^c24-lundy]: Taylor Lundy, Narun Raman, Hu Fu, and Kevin Leyton-Brown (University of British Columbia and Shanghai University of Finance and Economics), "Pay to (Not) Play: Monetizing Impatience in Mobile Games," AAAI, 2024. <!-- https://arxiv.org/abs/2312.10205 -->
[^c24-ascarza]: Eva Ascarza, Oded Netzer, and Julian Runge, "Personalized Game Design for Improved User Retention and Monetization in Freemium Games," *International Journal of Research in Marketing*, 2025. <!-- https://doi.org/10.1016/j.ijresmar.2025.01.006 -->
