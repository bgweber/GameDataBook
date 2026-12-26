The last chapter had one offer, while many game stores have far too many items to train a model for each one. In this chapter, we'll build a recommender for this type of store. We'll start with the store in *EverQuest Landmark*, where players made most of what was for sale, and with Riot's personalized shop for *League of Legends*. We'll then add a store of player-made decorations to Gem Garden's simulator and compare a list of top sellers with two recommenders: user-based collaborative filtering, and a two-tower model followed by a ranking model. We'll evaluate each one offline on held-out purchases and live in a simulated test, and we'll see that the two results disagree. The chapter ends with prices, and where it stops being legal to personalize them.

At Sony Online Entertainment, I built the recommendation system for the marketplace in *EverQuest Landmark*. The marketplace was mostly a storefront for user-generated content (UGC). Players made items in the game and sold them to other players, so the store held thousands of items, and we expected far more once *EverQuest Next* shipped. With a few dozen items, we could have trained a propensity model for each one and ranked them, using the approach from @sec-propensity-and-uplift. However, we had thousands of items made by players, most with little description and many with almost no sales, so we needed to learn which items were similar in order to help players discover what others had made. I built a testbed on the backend with Apache Mahout, using user-based collaborative filtering, and then partnered with the game team to build it into the game server.[^c26-landmark]

If I rebuilt that system today, I would use a two-tower model, which I've since used in ad tech and in fintech. One tower turns a player-made item into a vector, the other turns a player into a vector, and the cosine between them picks what to show. The player's tower can take many kinds of input, including the sequence of what the player did, which attention pooling or a small transformer can summarize. This design is also a better fit for a game server than my Landmark approach. Machine learning pipelines compute the player and item vectors and write them to a key-value store, and the server looks them up. This is far easier to maintain than translating queries and Java into the server's C++, which I covered in @sec-the-game-server.

Riot built something similar with its personalized shop for *League of Legends*. Your Shop offered each player a personal set of champions and skins. Riot chose collaborative filtering because its content tags weren't consistent enough for a content-based recommender, and it learned from what players owned and played instead of from ratings.[^c26-riot] It handled two levels at once, since every skin belongs to a champion. Players with little history got default offers, because collaborative filtering needs history to work with. Riot also weighed accuracy against novelty and serendipity, arguing that accurate offers help in the short term while surprising ones help players over time.

## Recommending from a Large Catalog

A store recommender decides what each player should see in a few slots. When the catalog is small, you can train one model per item, each predicting whether a player will buy it. This stops working when the catalog has thousands of items and grows every day, because most items have too few sales to train a model of their own, and new ones have none.

There are two common ways to handle this. A content-based recommender describes each item by its attributes, such as a theme, a creator, or a price, and recommends items like the ones that a player liked. It needs good descriptions, which player-made content rarely has. Collaborative filtering ignores descriptions and learns similarity from behavior. User-based collaborative filtering finds the players who are most similar to a player and recommends what they bought, while item-based filtering finds the items that are most often bought together. Both learn from implicit feedback, which means the looks and purchases that players make instead of ratings.

A two-tower model combines both of these approaches. Its item tower can learn from an item's ID, as collaborative filtering does, and from its attributes, as a content-based recommender does. This means that it can recommend an item that no one has bought yet.

## Gem Garden's Decoration Store

Gem Garden's store sells three coin packs, which isn't enough to need a recommender. For this chapter, we've added a store of garden decorations to the simulator, which are made by players and sold for real money as cosmetics. It runs on the sessions of the hidden players from @sec-calibrating-the-simulator, ⟪installs⟫ installs over eight weeks, and it assumes that buying a decoration doesn't change how a player plays.

Each decoration has a style, which is a mix over eight themes such as flowers, gnomes, and water, and a quality. Each player has a taste, which is a mix over the same themes. The better a decoration fits a player's taste, the more likely the player is to look at it and buy it. The store never sees either of these. It sees a theme tag, which is right ⟪tag_right⟫ of the time, the decoration's creator, and its price.

The catalog starts with ⟪start_items⟫ decorations from ⟪creators⟫ creators. Another ⟪new_per_day⟫ go on sale every day, for ⟪items⟫ in all over twelve weeks. A player who opens the store sees ⟪slots⟫ "For you" slots, which a recommender fills, and usually a theme page, which shows two best sellers and ⟪page_new⟫ recent decorations with one tag. A player buys at most one decoration a visit. We key every random draw by the player, the day, and the decoration, so if two recommenders run on the same players and show the same thing, the outcome is the same. This makes the simulated tests paired, like the runs with and without the offer in @sec-propensity-and-uplift.

For the first eight weeks, the "For you" slots show the week's top sellers. ⟪train_sentence⟫ Sales are concentrated in a small number of items, which is the same long tail that we had in *Landmark*. ⟪tail_sentence⟫

## Collaborative Filtering

The first recommender uses the *Landmark* design. It builds a matrix with a row for each player and a column for each decoration, where a look counts 1 and a purchase counts 3. For each player, it finds the ⟪neighbors⟫ players whose rows are most similar by cosine, among players with at least three looks, and scores each decoration by how much those neighbors liked it. Decorations that the player already looked at are kept but scored lower, and decorations that the player owns are dropped. A player with no looks yet gets the top sellers, similar to Riot's default offer. The code is in `code/ch26/recs.py` and `code/ch26/two_tower.py`, and the listings in this chapter only show the most important lines. Here is the main part of `UserCF`:

```python
# a row per player, a column per decoration, unit length
X = sparse.csr_matrix((inter.w, (inter.k, inter.item)))
Xn = sparse.diags(1 / row_norms(X)) @ X
S = (Xn[players] @ Xn[pool].T).toarray()   # cosine similarity
for r, u in enumerate(players):
    nb = np.argpartition(-S[r], NEIGHBORS)[:NEIGHBORS]
    # what the neighbors liked, weighted by how alike they are
    score = X[pool[nb]].T @ S[r, nb]
    score[X[u].indices] *= 0.5   # already looked at: lower
```

User-based collaborative filtering doesn't need a description of the items, which is why it was a good fit for *Landmark*. It also has two weaknesses that we'll see in this store. The first is that it can't recommend a decoration that no one has looked at, no matter how well it would fit. The second is that it computes similarity from a player's whole row, so it needs history before it can recommend anything.

## Two Towers

The two-tower model follows the design in my post on intent signals for mobile DSPs, scaled down to a store.[^c26-intent] @fig-recs-two-tower shows its parts. The item tower sums learned embeddings of a decoration's ID, tag, creator, and price, then passes them through a small network. During training, we drop the ID at random, so that the tower also learns to place a decoration from its tag, creator, and price alone. This allows a decoration that went on sale today to get a vector, even with no looks. The player tower runs each of the player's last ⟪seq⟫ looks and purchases through the item tower, weighs them with attention pooling, and adds the player's platform and country.

```python
class ItemTower(nn.Module):
    def forward(self, ids, tags, creators, prices, drop=0.0):
        if drop > 0:   # hide the ID, learn from what's left
            hide = torch.rand(ids.shape) < drop
            ids = torch.where(hide, torch.zeros_like(ids), ids)
        x = (self.id(ids) + self.tag(tags)
             + self.creator(creators) + self.price(prices))
        return self.head(x)

class PlayerTower(nn.Module):
    def forward(self, hist, bought, mask, platform, country):
        h = hist + self.bought(bought)   # batch x looks x dims
        att = (h @ self.query).masked_fill(~mask, -1e9)
        w = torch.softmax(att, 1)        # attention pooling
        pooled = (w.unsqueeze(-1) * h).sum(1)
        ctx = self.platform(platform) + self.country(country)
        return self.head(torch.cat([pooled, ctx], 1))
```

![The two-tower model for Gem Garden's decoration store. Each tower turns its input into a vector, and the cosine between them scores a decoration for a player.](../assets/recs-two-tower.png){#fig-recs-two-tower fig-alt="Diagram. On the left, a player's history of recent looks and purchases, plus platform and country, feeds the player tower, which runs each past decoration through the item tower, applies attention pooling, then a small network. On the right, a decoration's ID, tag, creator, and price, with the ID dropped at random in training, feed the item tower, which sums embeddings and applies a small network. Both towers feed a cosine similarity box, noting that vectors are precomputed and looked up."}

For training, we pair each player's history with the next decoration that the player chose to look at or buy. Each pair is scored against the other decorations in its batch, which serve as negatives, so one matrix multiplication gives us thousands of comparisons. Popular decorations appear in many batches, which means that the model would learn to rank them low as negatives. A logQ correction subtracts each decoration's log frequency to offset this.[^c26-logq] In this store, half of the full correction worked best. One training step looks like this:

```python
logq = 0.5 * torch.log(freq / freq.sum())   # half strength
pv = model.player_vecs(history, platform, country)
iv = model.item_vecs(items, drop=ID_DROP)
# every other decoration in the batch is a negative
logits = model.scale * pv @ iv.T - logq[items][None, :]
dup = (items[None, :] == items[:, None]) & ~eye
logits = logits.masked_fill(dup, -1e9)   # not its own twin
loss = cross_entropy(logits, torch.arange(len(items)))
```

Both vectors are normalized to unit length, so `pv @ iv.T` is the cosine, and the learned `scale` sets how sharp the softmax is. We leave looks at the "For you" slots out of the targets, because every player saw the same top sellers there, so these looks tell us more about what the store showed than about what the player liked. They stay in the history.

At serving time, we only need lookups and a dot product. A pipeline computes every decoration's vector and every active player's vector, and the game server reads them from a key-value store. This is the same approach that my intent-signals post describes for a bidder, and it's how I'd integrate a recommender like *Landmark*'s today.

## Retrieval, Then Ranking

A two-tower model is a retrieval model. It can quickly score every decoration for every player, because the score is a dot product, but it can't use features that depend on the pair, such as how many of this creator's decorations the player has already looked at. Large recommenders handle this by splitting the work in two. A light model narrows a big catalog to a few hundred or thousand candidates, and a heavier model ranks those.[^c26-snap] Snap describes ad ranking this way, with lightweight models finding candidates for heavy multi-task models.

We used a similar approach in ad tech. A DSP chooses which advertiser's app to show, and it wins the auction by bidding the most that it can afford, but it would take too long to predict conversion and a bid price for every campaign on every request. At Chartboost, we built a two-tower bid price predictor that narrowed hundreds of candidate campaigns to dozens, and we only ran the full conversion models and bid prices for those.

@fig-recs-retrieval-ranking shows how we split this for Gem Garden. The two-tower model retrieves the ⟪candidates⟫ decorations with the highest cosine from everything on sale. A boosted-tree model then reorders them, using the cosine and eight more features: the price, the decoration's age, its looks and purchases in the last week, the player's looks and purchases, the share of the player's looks with the same tag, and the player's looks at the same creator. The ranking model learns from the store's last two weeks of impressions, which has every decoration shown and whether it sold. ⟪rank_sentence⟫

![Retrieval, then ranking. The two-tower model narrows the catalog to candidates, and a ranking model orders them for the player's slots.](../assets/recs-retrieval-ranking.png){#fig-recs-retrieval-ranking fig-alt="Diagram of four boxes joined by arrows. The catalog of decorations from many creators, with new ones daily. Retrieval, the two-tower cosine for every decoration on sale, keeping the top 100. Ranking, boosted trees on the cosine and eight more features, reordering the list. For you, the top 4 the player doesn't own yet."}

## Judging Recommenders Offline

The most common offline test is to hide purchases and check whether a recommender can find them. Here, each recommender makes a list for every player at the start of weeks 7 and 8, using only the data before that day, and the purchases of the following week are the answers. We only count decorations that were already on sale, since no list could include a decoration that didn't exist yet. This leaves ⟪offline_n⟫ held-out purchases. @tbl-recs-offline gives the share found in each recommender's top 4, top 20, and top 100.

```python
def recall(lists, fallback, buys, ns=(4, 20, 100)):
    """Share of held-out purchases in each player's top n."""
    hits = {n: 0 for n in ns}
    for k, item in zip(buys.k, buys.item):
        lst = lists.get(k, fallback)   # no history: top sellers
        for n in ns:
            hits[n] += item in lst[:n]
    return {n: hits[n] / len(buys) for n in ns}
```

⟪tbl_offline⟫

⟪offline_sentence⟫ However, this result depends more on how we collected the data than on the recommenders. ⟪exposure_sentence⟫ If a slot shows top sellers to everyone, then every purchase from it is a top seller, and a test built from these purchases will favor the list that made them.

Two other columns in @tbl-recs-offline give a more accurate picture. ⟪pages_sentence⟫ The last column uses something that we can only get from a simulator, which is the fit between each player's taste and the top four decorations on the list. ⟪fit_sentence⟫

## Judging Recommenders Live

The live test runs the store's last four weeks once for each recommender, and once with no "For you" slots at all, on the same players with the same random draws. Every recommender refreshes its lists weekly from everything logged so far, including the purchases that it caused, as it would in production. To get the purchases that a recommender caused, we subtract the purchases in the run with no slots. @tbl-recs-online gives the results for the ⟪test_visitors⟫ players who visited the store in those weeks.

⟪tbl_online⟫

⟪online_sentence⟫ ⟪anyway_sentence⟫ @fig-recs-offline-online shows the offline and live results side by side.

![Offline and live verdicts on the same recommenders. Left, the share of held-out purchases in each recommender's top 4. Right, the revenue each added over four weeks per visiting player, against a store with no "For you" slots, with standard errors. Simulated data, ⟪installs⟫ installs.](../assets/recs-offline-online.png){#fig-recs-offline-online fig-alt="Two bar charts. On the left, offline recall at 4 for top sellers, collaborative filtering, and the two-tower model, all close together, with top sellers near the top. On the right, revenue added per visitor live, rising from top sellers, the lowest, to collaborative filtering, then the two-tower model, then the two-tower model with ranking, the highest."}

The ranking model had the biggest effect on new decorations. ⟪new_sentence⟫ This is known as the cold-start problem, and collaborative filtering can't solve it, since a decoration with no looks has no column to compare. The two-tower model gives a new decoration a vector from its tag, creator, and price, but on its own it ranked new decorations below proven ones. The ranking model also sees a decoration's age and its looks in the last week, and this allowed it to put more new decorations in the slots.

The size of these gaps depends on the simulator's assumptions. Taste here is a mix over eight themes that never changes, and the tag is right ⟪tag_right⟫ of the time. The gaps would be different in a store where taste changes over time, or where tags are better. We didn't calibrate these settings, so the results tell us which design works best under these assumptions, but they don't tell us how much a real store would gain.

## Personalized Offers and Prices

So far, we've personalized which decorations a player sees, and every player pays the same price for the same item. Personalizing the price is a different matter. The law calls it personalized pricing, or surveillance pricing, and it's changing quickly, so this section is dated to late 2026 and isn't legal advice.

In August 2026, the US Federal Trade Commission proposed an enforcement policy statement on personalized pricing.[^c26-ftc] It describes the practice as setting prices from personal data and the conclusions drawn from it, such as a consumer's estimated willingness to pay. Hiding that a price is personalized could be deceptive, and so could presenting a personalized higher price as a discount. A disclosure should say that the price is personalized, what it's based on, and what kinds of data it used.

Some states had already acted. New York has required a disclosure on algorithmic prices set from personal data since November 2025.[^c26-gt] Connecticut bans surveillance pricing by retail sellers from July 2027 and requires a disclosure elsewhere, with exceptions for discounts, loyalty programs, and offers to win or keep customers. In Europe, the Commission's proposed Digital Fairness Act would restrict personalized pricing that targets minors or exploits sensitive data. It would also require prices in virtual currency to show their value in real money.[^c26-dfa]

Based on this, there are a few rules that I'd recommend for a game:

- Personalize which offers a player sees and when, and keep the price of the same item the same for everyone.
- Use what players did in the game, not sensitive personal data, and
  never target minors.
- Where a price or discount is personalized, say so plainly, and never
  present a personalized price as a deal.
- Log every offer and price shown, with the model and data behind it, so that you can audit it later. The exposure events in @sec-telemetry-design already cover most of this.

## What Others Found

King has published two papers on personalizing its store. One describes King's machine learning platform and a model that personalizes in-app purchase offers in production.[^c26-king-iap] The other recommends bundles in *Candy Crush Saga* to players who spend at very different scales. It predicts the mix of items that a player wants, groups those mixes into a set of bundles, and offers the closest one.[^c26-king-bundles] In live tests the model beat random bundles, a boosted-tree model, and King's own rules. The authors also saw the diversity of recommendations peak after launch and then fall, which they linked to the model retraining on data that its own recommendations had shaped. Gem Garden's recommenders also retrain on their own logs, so they could run into the same problem.

Zynga's applied machine learning team used reinforcement learning for personalization. Its RL Bakery library learned from logged play with real users to personalize difficulty, game modes, and the timing of daily messages, and the team called contextual bandits the simpler alternative.[^c26-rlbakery]

## Frontier Methods

- **Sequences in the player tower.** The player tower here pools a short
  history. Pinterest's PinnerFormer trains a transformer over each user's
  action sequence to predict long-term engagement.[^c26-pinnerformer]
  King's player2vec treats a player's events as language and learns player
  embeddings from them.[^c26-player2vec] Either could replace the
  attention pooling.
- **Generative recommenders.** Meta's HSTU models recommendation as sequence transduction, predicting a user's next actions at very large scale.[^c26-hstu] Netflix described a foundation model for recommendation built the same way.[^c26-netflix] These replace the retrieval and ranking split with one large sequence model, and you'd need far more data than a game store has to benefit from them.
- **Bandits.** If a recommender only shows what it believes is best, then it never learns about the rest. A contextual bandit shows something else some of the time and learns from it, which is similar to the random sample in @sec-propensity-and-uplift, but built into the store. If your catalog grows daily, this is the easiest way to avoid the feedback loop that King saw.
- **When top sellers are enough.** With a few dozen items, it's hard to beat a top-sellers list or one propensity model per item, and you won't need a pipeline. The methods in this chapter are most useful when the catalog is too big for players to browse.

## First-Time Pitfalls

**A two-tower model that doesn't learn anything.** Gem Garden's first two-tower model trained without errors, and its loss fell. However, its top picks fit players' tastes no better than random decorations, because every decoration and every player had ended up with nearly the same vector. There were two defaults that caused this. Embeddings start at unit scale, and sums of them fed through a ReLU network all point the same way. The flag marking a past decoration as bought started at that scale too, and it was much larger than the decoration that it was added to. We fixed both with small starting embeddings and a linear path beside the network. You can't catch this problem by looking at the loss, so I'd recommend comparing the model's picks with something simpler. We found it by training a plain matrix factorization on the same pairs. With a simulator, you can also measure it directly, using the fit column in @tbl-recs-offline.

**Comparing every player with every other.** User-based collaborative filtering scores a player by searching all other players for neighbors, so its cost grows with the square of the player count. In Gem Garden's reference run, the weekly refits of collaborative filtering took longer than the rest of the live test combined, even with neighbors drawn only from players with three or more looks and players scored in batches. At a real store's scale, you can avoid this cost with item-based filtering, which compares decorations instead of players, or with an approximate nearest-neighbor index over the two-tower vectors.

::: {.callout-tip title="Try it on Gem Garden"}
Run the store and the recommenders on a smaller population:

```
docker compose run --rm try 26
```

It runs the eight logged weeks, the offline test, and the four live weeks
for each recommender on ⟪try_installs⟫ installs, in about ⟪try_minutes⟫ minutes. With a
tenth of the players, the two-tower model has far less to learn from, so
its offline recall drops and the live gaps between recommenders shrink. To try your own store, change
the tag accuracy or the weight of taste in `sim/gemsim/ugc_store.py`, or
the number of candidates in `code/ch26/recs.py`.

:::

## Conclusion

When you're choosing a recommender for a large catalog, it's important to measure the purchases that it causes. In Gem Garden's decoration store, the offline test ranked top sellers near the top, because we had logged the data while showing a top-sellers list. In the live test, compared with a store with no recommendations, top sellers added the least and the two-tower model with a ranking stage added the most. The ranking stage was also what sold new decorations.

*Landmark*'s user-based collaborative filtering still beat top sellers by a wide margin. What the two-tower design adds is a way to recommend decorations that no one has bought, and an integration that only needs a table lookup. I'd stop short of personalizing prices, and new laws may soon require this. So far, we've focused on what a player buys today, and the next chapter covers what a player is worth over a lifetime.

[^c26-landmark]: Ben Weber (Daybreak Game Company, formerly SOE), "Building a Recommendation System for EverQuest Landmark's Marketplace," GDC 2015. <!-- https://www.gdcvault.com/play/1021850/Building-a-Recommendation-System-for -->
[^c26-riot]: Riley Howsden (Riot Games), "Stocking Your Shop With Data Science," Riot Games Technology blog. <!-- https://technology.riotgames.com/node/95 -->
[^c26-intent]: Ben Weber, "Pretrained Deep Learning Intent Signals for Mobile DSPs," Medium, 2026. <!-- https://medium.com/p/2eb1834c62db -->
[^c26-logq]: Xinyang Yi et al. (Google), "Sampling-Bias-Corrected Neural Modeling for Large Corpus Item Recommendations," RecSys 2019. <!-- https://research.google/pubs/sampling-bias-corrected-neural-modeling-for-large-corpus-item-recommendations/ -->
[^c26-snap]: Snap Engineering, "Machine Learning for Snapchat Ad Ranking," 2022. <!-- https://eng.snap.com/machine-learning-snap-ad-ranking -->
[^c26-ftc]: US Federal Trade Commission, "Proposed Enforcement Policy Statement Regarding Personalized Pricing," August 19, 2026. <!-- https://www.ftc.gov/system/files/ftc_gov/pdf/p034101-ftc-enforcement-policy-statement-re-personalized-pricing-proposed-for-public-comment.pdf -->
[^c26-gt]: Timothy A. Butler, Matthew M. White, and Cody B. Davis (Greenberg Traurig), "Algorithmic Pricing Under Fire: State Restrictions on Personalized and Surveillance Pricing," September 3, 2026. <!-- https://www.gtlaw.com/en/insights/2026/9/algorithmic-pricing-under-fire-state-restrictions-on-personalized-and-surveillance-pricing -->
[^c26-dfa]: Laura Harper, Aaron Trebble, and Helen Hart (Lewis Silkin), "Come on now, play fair: What the Digital Fairness Act means for video games," November 12, 2026. <!-- https://www.lewissilkin.com/insights/2026/11/12/come-on-now-play-fair-what-the-digital-fairness-act-means-for-video-games-102o9e6 -->
[^c26-king-iap]: Varelas, Bonan, Anderson, Englesson, Åhrling, and Chmielewski-Anders (King), "Development of an End-to-end Machine Learning System with Application to In-app Purchases," 2023. <!-- https://arxiv.org/abs/2412.12390 -->
[^c26-king-bundles]: Katsarou et al. (King), "On a Scale-Invariant Approach to Bundle Recommendations in Candy Crush Saga," 2024. <!-- https://arxiv.org/abs/2408.06799 -->
[^c26-rlbakery]: Patrick Halina and Mehdi Ben Ayed (Zynga), "Productionizing Deep Reinforcement Learning with Spark and MLflow," Spark + AI Summit 2020. <!-- https://www.slideshare.net/slideshow/productionizing-deep-reinforcement-learning-with-spark-and-mlflow/236692042 -->
[^c26-pinnerformer]: Nikil Pancha et al. (Pinterest), "PinnerFormer: Sequence Modeling for User Representation at Pinterest," KDD 2022. <!-- https://arxiv.org/abs/2205.04507 -->
[^c26-player2vec]: Wang et al. (King and KTH), "player2vec: A Language Modeling Approach to Understand Player Behavior in Games," 2024. <!-- https://arxiv.org/abs/2404.04234 -->
[^c26-hstu]: Jiaqi Zhai et al. (Meta), "Actions Speak Louder than Words: Trillion-Parameter Sequential Transducers for Generative Recommendations," ICML 2024. <!-- https://arxiv.org/abs/2402.17152 -->
[^c26-netflix]: Netflix Technology Blog, "Foundation Model for Personalized Recommendation," 2025. <!-- https://netflixtechblog.com/foundation-model-for-personalized-recommendation-1a0bd8e02d39 -->
