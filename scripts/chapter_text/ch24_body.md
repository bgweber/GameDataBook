This chapter designs Gem Garden's economy and tests it on the simulator. It starts with sources and sinks, the designer's vocabulary for where currency comes from and where it goes. Then it runs Gem Garden's economy, coins and lives, on the hidden players and finds where players hoard coins or run dry. Three experiments follow, each one a design choice a studio faces. The first pays coins for replaying beaten levels, the second ties lives to coins in a single currency, and the third adds the out-of-moves offer that difficulty tuning set aside. The chapter ends with rewarded ads, event passes, and the rules that now govern in-game currencies.

When I joined the user research team at Microsoft Studios, Xbox Live Arcade
was starting to experiment with free-to-play games. The portfolio included
*Happy Wars*, *World of Tanks: Xbox 360 Edition*, and *Ascend: Hand of
Kul*, an action RPG from Signal Studios.[^c24-ascend] *Ascend* launched on
Xbox 360 in September 2013 as a free beta. The team had telemetry early,
with some of the tracking gaps of the Xbox 360 platform. The game went
through playtests, a staged rollout, and then a wider launch, with
support from the game's own analytics and from the Microsoft Studios
analytics team.

*Ascend* had one currency, called Souls. Players earned Souls by defeating
enemies, or bought them with real money, and spent them to upgrade and
repair their weapons and armor. That made item durability the biggest dial
in the economy. Make items too brittle, and players' weapons fall apart,
they get frustrated, and they quit early. Make them too durable, and
players can grind enemies for Souls without ever needing to pay. My job
was analysis. I pulled the data that showed players hitting the first
problem, at a point where all of their items were falling apart and they
could no longer progress. Reviewers saw the same thing. One review found
the repairs irritatingly frequent, sell prices low, and the reviewer's own
hero left almost without armor after running out of Souls.[^c24-asylum]

A single currency had a second weakness. If players found an exploit, or
simply an easy place to grind, buying Souls would lose its point. *Destiny*
had a famous case in 2014, when players found a cave with endlessly
spawning enemies and shot into it for hours to farm loot. Bungie closed
the cave within weeks and raised loot drops across the
game.[^c24-lootcave] Developers move the faucets too. Signal's patch notes
for the PC version raised the Souls that controlled sites paid each hour
from 10 to 100.[^c24-patch]

*Ascend* closed off the easy grind through durability. Weapons wore down
in every fight, so the classic strategy of farming weaker enemies didn't
work, because an axe fell apart against easy enemies too. *Dark Souls*
also wears weapons down and teaches players to manage it through play.
*Ascend* wanted paying to be the way out. The developers used the feedback
from our research and slowed how fast items wore down. They had designed
one encounter as a difficulty check and a moment to sell Souls, but the
data showed it was mostly a point where players quit. *Ascend* stayed in
beta on Xbox 360, because the team never found a balance that would allow
a full release. Microsoft closed the Xbox 360 version in November 2014, a
little over a year after launch.[^c24-close]

Most free-to-play games now split their currencies so that each dial moves
one thing. Gem Garden is built that way, with lives and coins. Lives come
back on a timer, and coins come from wins and the store. This chapter
tests that design against the alternative *Ascend* used, on players whose
true willingness to pay the simulator knows.

## Sources and Sinks

A game economy has four parts. Currencies are what players hold.
Faucets, also called sources, put currency in, and sinks take it out.
Converters turn one resource into another, such as a store that turns real
money into coins.[^c24-unity] The designer's job is to pace the faucets
and sinks so that players always have something to earn and something
worth spending on. Most free-to-play games use at least two
separate currencies.[^c24-unity-2]

Sinks are where designers have the most choice and the least intuition.
Vili Lehdonvirta's talk at GDC 2014 sorted six currency sinks and eleven
item sinks by how easy each is to adjust and how willingly players accept
it.[^c24-lehdonvirta] Items that wear out, as *Ascend*'s did, rate poorly
on acceptance, because players notice and resent every repair. *Game Balance*, by
Ian Schreiber and Brenda Romero, gives the designer's toolkit for this
work, with cost curves, economic systems, and the spreadsheets that model
them.[^c24-balance] Ernest Adams and Joris Dormans's Machinations diagrams
draw an economy as flows between pools, so a designer can see a faucet
outrunning a sink before any code exists.[^c24-machinations]

Newer books carry the same craft into free-to-play. Will Luton's
*Free-to-Play* explains virtual currencies and the pinch points where
supply runs short and demand appears.[^c24-luton] Charlie Czerkawski is an
economy and monetization designer whose work includes *Shadowgun Legends*.
His *Game Economy Design* covers the metagame, monetization, and live
operations.[^c24-czerkawski] Oscar Clark's *Playing with Balance* adds
sustainability and ethical design, and argues that short-term exploitative
tactics undermine long-term loyalty.[^c24-clark]

⟪tbl_economy⟫

@tbl-economy-gem-garden lists Gem Garden's economy as built. Its prices are the web game's placeholders. A
spreadsheet can check its pacing. A player who wins one new level a session
earns ⟪fw_normal⟫ coins on a normal level, so a ⟪refill⟫-coin refill costs about
⟪wins_per_refill⟫ first wins. What a spreadsheet can't say is how many players lose
enough to need a refill, and when. Lehdonvirta's talk models a sink
in a spreadsheet, which is the right first step. The simulator goes one
step further, because its players lose levels at the
rates the bot measured and quit when frustrated or bored.

## Gem Garden's Economy in the Simulator

The experiments in this chapter use the hidden players, ⟪installs⟫ installs over ⟪install_days⟫ days, followed for
⟪days⟫ days. Every run uses the same players and the same seeds, so each
change is compared on the same people, and every number is over a player's
first ⟪horizon⟫ days.

One fix comes first. Building the game server found that the simulator gives lives back only at the start of a session, while the game server gives
them back whenever the timer says so. For an economy chapter that
difference could matter, since running out of lives is the moment a player
decides whether to pay. The simulator's new `economy` option can follow the
server's clock. On the same players, the shortcut changed 30-day revenue by
⟪srv_rev⟫ a player (standard error ⟪srv_rev_se⟫), and week-5 retention by ⟪srv_w5⟫
points. ⟪srv_sentence⟫ Every run that follows uses the server's clock.

The first finding is that Gem Garden's coins pile up. Over their first ⟪horizon⟫
days, players earned ⟪faucet_wins⟫ coins each on average from first wins and
bought ⟪faucet_buy⟫ more, while refills took out ⟪sink_refill⟫. Refills are the only
sink the simulated players use, since they don't buy hammers, and refills
don't keep up. @fig-economy-coins

Sources and sinks come straight from the coin ledger, the rows that
become `coins_changed` events, summed by reason, in `code/ch24/economy.py`:

```python
sinks = (co[(co.d < HORIZON) & (co.delta < 0)]
         .groupby("reason").delta.sum().abs())
faucets = (co[(co.d < HORIZON) & (co.delta > 0)]
           .groupby("reason").delta.sum())
```

A studio can run the same two lines on its own ledger. If the faucets
outrun the sinks for players who are still playing, balances grow, and
coins lose their pull.
follows the coin balances of players still playing in their fourth week.
On day 28, half of those players held more than ⟪bal28_median⟫ coins, enough for
⟪bal28_refills⟫ refills. Among players who never paid, only ⟪np_dry⟫ held less than
one refill's worth.

![Median coin balance of players still playing in their fourth week, at the end of days 1, 7, 14, and 28 since install, with and without the out-of-moves offer. The dashed line is the price of a refill. Simulated data, ⟪installs⟫ installs.](../assets/economy-coins.png){#fig-economy-coins fig-alt="Line chart of median coin balance against day since install, at days 1, 7, 14, and 28. As built, the median climbs from about ⟪bal1_median⟫ on day 1 to ⟪bal28_median⟫ on day 28, far above the dashed refill price of ⟪refill⟫. With the out-of-moves offer the median stays near ⟪offer_bal28_median⟫ by day 28."}

A hoard like this one is the economy telling the designer that a sink is
missing. A player who can always afford a refill never meets the store,
and a free first win pays the same whether the player has 300 coins or
30,000. The simulated players never buy hammers, the other sink, and I
never used one in my playtests either. A player reaches for a hammer when
close to a level's goals, which makes it a step toward spending, and a
sink the simulator could add. The out-of-moves offer later in this
chapter is the sink that match-3 games use, and @fig-economy-coins shows it
soaking up the hoard.

## Grinding Against Buying

*Ascend* paid Souls for every kill but wore weapons down in every fight,
so grinding cost about as much as it earned. Gem Garden pays coins only
for a level's first win. The first experiment pays coins for wins on levels already
beaten too, at ⟪grind_list⟫ coins a win. A player who has lost the current level
twice and can't afford a refill then replays the beaten level they're most
likely to win, instead of trying again.

⟪grind_sentence⟫ ⟪grind_share_sentence⟫ The simulator knows each player's willingness to pay.
⟪grind_top_sentence⟫

⟪grind_w5_sentence⟫ The replays weren't easy for the players who needed
them. A player grinds when stuck and short of coins, and those players won
only ⟪grind_win⟫ of their replays, even on the beaten level they were likeliest
to win. In the simulator a lost replay costs a life and adds frustration
like any loss, and a won one counts as an easy win for boredom. Both are
assumptions about how players feel, and calibration couldn't pin boredom tolerance down from telemetry. A studio would measure
the effect with an experiment, on players who can grind.

## One Currency or Two

*Ascend* bought repairs with the same Souls that bought everything else.
In Gem Garden the closest version takes away the life timer, so lives come
back only by paying coins. The second experiment runs Gem Garden both ways
at refill prices of ⟪price_list⟫ coins.

![Revenue and week-5 retention over a player's first 30 days at three refill prices, with lives on a 30-minute timer (two currencies) and with lives that come back only by paying coins (one currency). Simulated data, ⟪installs⟫ installs in each run.](../assets/economy-currencies.png){#fig-economy-currencies fig-alt="Two line charts against the refill price of 250, 500, and 1,000 coins. On the left, revenue per player: with the timer it stays near ⟪sep_rev_500⟫, and with coins only it is several times higher, rising with price. On the right, week-5 retention: with the timer it is flat near ⟪sep_w5_500⟫, and with coins only it falls as the price rises."}

@fig-economy-currencies shows the trade. With one currency, revenue was
⟪one_vs_two_rev⟫ times as high at a ⟪refill⟫-coin refill, because a player out of
lives and coins has no way forward but the store. Retention paid for it.
Week-5 retention fell from ⟪sep_w5_500⟫ to ⟪one_w5_500⟫, and ⟪one_early⟫ of installs quit
after playing on three days or fewer, against ⟪sep_early⟫ with the timer. The
second difference is the one a designer feels. With the timer, moving the
refill price from ⟪price_lo⟫ to ⟪price_hi⟫ coins moved week-5 retention by
⟪sep_w5_span⟫ points. With one currency, the same change moved it by ⟪one_w5_span⟫. A
single currency puts every price on the path of every player, so each
change to it is a change to retention. Two currencies let the designer
price the store without moving the game.

The revenue side of this result rests on how the simulator's players buy.
A player out of lives and unable to refill buys a coin pack with a chance
that rises with willingness to pay and frustration, and otherwise stops
for the session. With no timer, that player meets the same choice every
session until they pay or quit. The simulator doesn't model what *Ascend*'s
reviews describe, players who feel shaken down and leave a bad review, so
it likely overstates what one currency earns over a longer horizon.

## The Out-of-Moves Offer

Difficulty tuning found that harder levels earned more in the simulator, and noted that the genre's main source of revenue was missing.
Games like Royal Match earn most of their money on the screen that
appears when a player runs out of moves, which offers a few more moves for
coins.[^c24-naavik] I've heard a purchase made at that moment called a
desperate buy, and it's highly effective. The simulator now has that offer, in the simulator only,
not in the web game. After running out of moves, a player is offered ⟪em_moves⟫
more moves for ⟪em_coins⟫ coins. They take it with a chance that rises as the
goals left shrink. A player without enough coins may buy a coin pack first,
with a chance that depends on willingness to pay, frustration, and how
close they came. Whether the extra moves win comes from the bot's tables
at ⟪em_moves⟫ more moves, scaled by how close the player was.

The offer is a few lines of `simulate_player()`, in
`sim/gemsim/play.py`, on the branch where an attempt runs out of moves.
`close` is the share of the goals done, and `pack_shift` is the setting
for the desperate buy:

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

Players took the offer at ⟪em_take⟫ of the attempts that ran out of moves, and
⟪em_won⟫ of the offers they took ended in a win. @tbl-economy-offer shows why
the offer works the way designers describe it. The closer a player came,
the more often they bought, and the more often the moves were enough.
Revenue over the first ⟪horizon⟫ days rose from ⟪base_rev⟫ to ⟪offer_rev⟫ a player, and the
share of players who paid anything rose from ⟪base_payers⟫ to ⟪offer_payers⟫. ⟪offer_w5_sentence⟫

How much the offer earns rests on one setting. It's how often a player who
is short of coins makes a desperate buy, a coin pack to keep going, and no telemetry from Gem
Garden can calibrate it, because the game has never shown the offer. At
the settings on either side of the one used here, 30-day revenue was
⟪sens_lo_rev⟫ and ⟪sens_hi_rev⟫ a player. The offer earns more than the refill at every
setting tried, but the amount is a guess until a test in the game
measures it. That test is cheap, because the offer is a config change.

The offer also changes what difficulty is worth. @fig-economy-offer reruns the move-limit experiment from difficulty tuning, with every level played at 6 fewer, 3
fewer, the designed, 3 more, or 6 more moves, with and without the offer.
Without it, revenue at the hardest limits came from refills. With it,
⟪exp_sentence⟫ ⟪exp_w5_sentence⟫ The designer's trade between money and
players' patience doesn't go away with the offer. Every near miss is now a
sale, so a harder limit earns more from the players who keep playing.

![Revenue and week-5 retention over a player's first 30 days for five groups that played every level with a different move limit, with and without the out-of-moves offer. Error bars are one standard error. Simulated data, ⟪installs⟫ installs in each run.](../assets/economy-offer.png){#fig-economy-offer fig-alt="Two charts against the move limit offset from 6 fewer to 6 more moves. On the left, revenue per player with the offer is far above revenue without it, and highest at the hardest limits. On the right, week-5 retention is lowest at 6 fewer moves in both runs."}

## Rewarded Ads

Many match-3 games also pay players for watching an ad, with a life, a few
moves, or a booster. Gem Garden's playable game has no ads. The simulator
can test one anyway. Out of lives, a player watches a rewarded ad for one
life with chance ⟪ad_watch⟫, up to ⟪ad_cap⟫ a day, and each view earns the game ⟪ad_usd⟫,
an assumed $10 for a thousand views.

⟪ad_lead⟫ Players watched ⟪ad_views⟫ ads each over their first ⟪horizon⟫ days, worth
⟪ad_rev⟫ a player. ⟪ad_iap_sentence⟫ The simulator can say whose purchases moved.
Among the tenth of players most willing to pay, revenue changed by ⟪ad_top⟫
a player. That's cannibalization measured
against the truth, which a real game can only estimate with an
experiment. The result rests on the assumed value of a view and on how
often players choose an ad over a refill. ⟪ad_breakeven_sentence⟫ What an impression is worth is set by the
other side of the market, the ad networks and bidders that my book *Machine Learning in Mobile AdTech* covers.[^c24-adtech]

## Events and Passes

Gem Garden has no live events and no season pass, but most long-running
free-to-play games do, and both are pieces of the economy. *Empires &
Puzzles*, a match-3 RPG from Small Giant, which Zynga bought in
2019,[^c24-zynga] runs events with a path of milestones. The one tied to the Giants Pass
runs 28 days with 30 milestones, and each milestone has free rewards. The
pass is a purchase that adds premium rewards on top of the free
ones.[^c24-giants] The game later sold its Valor and Giants passes in its
own web store too.[^c24-valor] Events earn heavily in games like this one.
While I was at Zynga, *Empires & Puzzles* had a $1 million day during an
event.
<!-- Ben's account (Dec 22). No public source found for the $1 million
day; Sensor Tower's October 2019 post gives $507 million lifetime. -->

In the terms of this chapter, a pass is a faucet the player buys. Progress
along a path works like a currency of its own, earned in the event and
spent on milestones. When that progress resets at the event's end, the
end is a sink too. A team running an event would measure the same things
this chapter measured. They would track where players' progress piles up
or runs short, which milestones players stall at, and whether the pass
takes revenue from the store or adds to it. @sec-live-ops covers
running events as live operations.

## Veterans and Social Economies

Gem Garden's coins already pile up over a player's first 30 days, and the game has only 50 levels. A game that runs for years has players hundreds of levels in, who have mastered the mechanics and win most levels on the first try. Each win pays, few attempts need a refill, and their balances grow with nothing to spend them on. That's inflation inside one player's account, and a sale or a gift of coins means little to a player who already has more than they can spend. One answer is a sink aimed at veterans, such as cosmetics, collections, entry to harder events, or boosters that matter only on the hardest levels. Another is a faucet that pays in event progress rather than in the shared currency. The test is the one this chapter used. Track balances by how far players have progressed, not only by days since install, and watch for the group whose balance only climbs.

Social systems tie different players' economies together. Many match-3 games let players send lives to friends or ask their team for them, and team chests pay out when a group reaches a goal together. A gifted life is a faucet for the player who receives it and usually costs the sender nothing, so a refill price set for solo players overstates what a player on an active team needs to pay. Experiments change too. If treated players gift to players in the control group, the control group's economy moves as well. That's the problem of players who interact from @sec-experiments, and the fix is the same, assigning whole teams together instead of single players. Gem Garden's simulated players don't interact, so these effects have to be measured in a game that has them.

## Rules on Virtual Currencies

The design advice above meets consumer law, and that law is changing.
Statutes date fast, so this section is dated December 2026. In March 2025
the EU's Consumer Protection Cooperation Network, the national consumer
authorities working with the European Commission, published key principles
on in-game virtual currencies.[^c24-cpc] They ask for clear prices and
information before purchase, no practices that hide what digital content
costs, respect for the right of withdrawal, and care for vulnerable
players such as children. They also discourage using several virtual
currencies in one game, or making players exchange one for
another.[^c24-reedsmith] The principles cover currencies bought with real
money, not ones that can only be earned in play.[^c24-linklaters] So the
split this chapter recommends, an earned currency apart from a paid one,
fits them. Several paid currencies don't.

In September 2026 the network opened coordinated action against the
companies behind nine games, including *Candy Crush Saga*. In November the
Commission published its proposal for a Digital Fairness Act, which would
require a game to show the real-money value of an item priced in a paid
virtual currency.[^c24-pinsent] For games aimed at minors, paid virtual
currencies would be off by default until a parent turns them
on.[^c24-lewissilkin] The proposal goes next to the European Parliament and
the Council, and its details may change. For Gem Garden, whose coins are
sold for money and earned in play, the practical step is the same either
way. A store that shows what each item costs in money is simple to build,
and the server already knows the price of every coin a player bought.

## Frontier Methods

- **Pricing the grind.** Lundy, Raman, Fu, and Leyton-Brown model games
  whose players wait or grind and are offered a skip for money, and derive
  how a designer should price the skip.[^c24-lundy] Gem Garden's life timer
  and refill are that structure. A simulator like this one is a way to
  check such a model against players who don't follow it.
- **Personalized economies.** Ascarza, Netzer, and Runge's field experiment varied difficulty by player and
  measured both retention and revenue.[^c24-ascarza] The same design applies
  to offers. @sec-recommendations-and-personalized-offers covers choosing
  which offer a player sees, and why the book personalizes offers, not
  prices.
- **When a spreadsheet is enough.** For checking the pacing of faucets and
  sinks, a spreadsheet or a Machinations diagram answers in minutes. A
  simulator earns its place when the question is how players respond, such
  as who grinds, who pays, and who quits.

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

An economy is a set of dials, and a good design gives each dial one job. Changing one is a turn of the analytics loop like any other, with a question about where coins go, a record of balances, an analysis, and a change worth testing before it ships.
*Ascend* had one currency, so durability, the store, and late-game income
all moved the same balance, and the team never found the right one. Gem Garden splits
lives from coins. On the simulator's players, tying lives to coins earned
more and kept fewer players, and its retention swung with every price
change. ⟪grind_conclusion⟫ Gem Garden's own coins pile up, because first wins pay
faster than refills drain. The out-of-moves offer is the sink that soaks
them up, and it turns near misses into revenue. Every one of these predictions rests on how the simulated players buy, which only a test in the game can confirm. The methods don't rest on it. Tracking sources and sinks, testing a price before it ships, and reading retention beside revenue work in any economy, whatever its players turn out to do.

That ends Part IV, which tuned the game's difficulty, levels, and economy
with data. Part V turns to the players who pay.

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
