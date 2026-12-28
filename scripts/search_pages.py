"""Prepares the web edition's pages for search engines and shared links.

Runs after a render (post-render in _quarto.yml) and changes only what's in
each page's <head>, so the chapters, the PDF, and the EPUB stay the same.
For every page of the web edition, it sets:

- a title and a description of its own, from PAGES below
- a canonical address, so each page is indexed under one URL
- a preview image that exists (Quarto points some pages at a missing one)
- citation tags, which Google Scholar and reference managers such as Zotero read

It also describes the book as structured data on the home page, and adds
the game at /play/ to sitemap.xml. If you add a chapter, add it to PAGES.
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOK = ROOT / "_book"
SITE = "https://bgweber.github.io/GameDataBook/"
NAME = "Making Games with Data"
COVER = "images/cover-front.jpg"
PAPERBACK = "https://www.amazon.com/dp/B0HY226YGN"
ISBN = "9798157829315"
SUBTITLE = "Simulation, Analytics, Experimentation, and Personalization"
AUTHOR = "Weber, Ben G"
YEAR = "2026"

# page: (title, description). Keep a title under about 60 characters and a
# description under about 160, because search results cut off the rest.
PAGES = {
    "index": ("Making Games with Data: A Free Game Analytics Book",
              "A free, open-source book on game analytics. Build a match-3 game, simulate its players, and learn telemetry, retention, difficulty tuning, A/B tests, and LTV."),
    "preface": ("Preface: Who This Game Data Book Is For",
                "What you'll learn about game analytics and data science, who the book is for, how to read it, and how to run its game, simulator, and code."),
    "parts/part-1-game-and-players": ("Part I: The Game and Its Players",
                "Build a match-3 game, run it without a screen, and simulate the players who install, play, pay, and quit."),
    "parts/part-2-analytics-pipeline": ("Part II: Building a Game Analytics Pipeline",
                "Build a game analytics pipeline, from telemetry design and player identity to the game server, data lake, metrics, dashboard, and governance."),
    "parts/part-3-understanding-players": ("Part III: Understanding Players with Game Data",
                "Understand a game's players with funnels, user research, retention curves, churn models, segmentation, and A/B tests."),
    "parts/part-4-designing-with-data": ("Part IV: Data-Driven Game Design",
                "Use data to design a game. Measure and tune level difficulty, playtest with bots, generate new levels, and balance the economy."),
    "parts/part-5-monetization-and-growth": ("Part V: Game Monetization and Growth",
                "Models for free-to-play monetization and growth, including propensity, uplift, store recommendations, lifetime value, and user acquisition."),
    "parts/part-6-running-a-live-game": ("Part VI: Running a Live Game with Data",
                "Measure live ops, respond when a game's metrics drop, and build a game data team."),
    "chapters/01-data-science-for-games": ("Data Science for Games: Teams, Roles, and the Analytics Loop",
                "What a game data team does, who's on it, how free-to-play games make money, and the loop that connects game analytics to game design."),
    "chapters/02-a-match-3-game-from-scratch": ("Building a Match-3 Game from Scratch",
                "How a match-3 game works, including the board, moves, power-ups, obstacles, levels, and economy, with the rules kept in an engine of their own."),
    "chapters/03-determinism-headless-play-and-replays": ("Deterministic Game Engines, Headless Play, and Replays",
                "How to make a game engine deterministic, share it between the browser and a simulator, and use replay tests to catch drift."),
    "chapters/04-simulating-players": ("Simulating Players for Game Analytics",
                "Build simulated players who install, play, pay, and churn, and find the difficulty sweet spot that comes out of the model."),
    "chapters/05-telemetry-design": ("Game Telemetry Design: Events and Event Contracts",
                "What a game should log, where each event comes from, how events travel to storage, and how to write event contracts that people can trust."),
    "chapters/06-identity": ("Player Identity in Games: Devices, Accounts, and Installs",
                "How to count a game's players when the data only has devices and accounts, with reinstalls, sign-ins, consent, and platform privacy rules."),
    "chapters/07-the-game-server": ("The Game Server from an Analytics Perspective",
                "Why server events are a game's most reliable data, and how to handle client events, remote config, experiments, purchases, and refunds."),
    "chapters/08-the-lake": ("Building a Game Data Lake with DuckDB and Parquet",
                "Build a game data lake with bronze, silver, and gold layers in Parquet and DuckDB, and handle duplicate events, late events, and sessions."),
    "chapters/09-core-metrics-and-the-dashboard": ("Core Game Metrics: DAU, Retention, ARPDAU, and Dashboards",
                "Define free-to-play metrics such as DAU, retention, and ARPDAU as code, choose a golden metric, and build a dashboard and a user walk."),
    "chapters/10-governance-lineage-quality-and-privacy": ("Game Data Governance: Lineage, Quality, and Privacy",
                "Build a lineage graph from SQL, add data quality checks between a lake's layers, and carry player deletion requests through every one."),
    "chapters/11-the-pipeline-at-scale": ("Scaling a Game Analytics Pipeline with dbt",
                "How to take a game's data pipeline to studio scale, with data volumes, streaming, incremental runs, dbt models, schema changes, and backfills."),
    "chapters/12-funnels-and-the-first-time-user-experience": ("Game Funnels and the First-Time User Experience (FTUE)",
                "Build a funnel of a player's first week, split it to find a bug that the overall funnel hides, and learn what new players understand."),
    "chapters/13-mixed-methods": ("Mixed Methods: Combining Telemetry and Games User Research",
                "Use telemetry and user research together, with playtests, heatmaps, surveys corrected for who answers, and segments built from both."),
    "chapters/14-retention-and-churn": ("Player Retention and Churn Prediction in Games",
                "Fit retention curves, predict churn from a player's first week, and see why the players most likely to churn aren't always the ones to target."),
    "chapters/15-segmentation-and-anomaly-detection": ("Player Segmentation and Cheat Detection in Games",
                "Sort players into personas, see what the segments can and can't tell you, and compare four ways to find players who aren't playing fair."),
    "chapters/16-player-features-at-portfolio-scale": ("Automated Feature Engineering for Player Models",
                "Generate player features in SQL from event contracts, use a small feature store to avoid leaks, and predict player behavior across games."),
    "chapters/17-experiments": ("A/B Testing in Games: Designing and Reading Experiments",
                "How to run A/B tests in a game, from Zynga's experimentation culture to handling noisy, long-tailed revenue in a test's results."),
    "chapters/18-measuring-difficulty": ("Measuring Level Difficulty in Match-3 Games",
                "Measure a level's difficulty from its starting board, from simulated play, and from real attempts, and separate a player's skill from the level."),
    "chapters/19-calibrating-the-simulator": ("Calibrating a Player Simulator to Game Telemetry",
                "Fit simulated players to a game's telemetry, check the fit against hidden traits, and test whether the model can predict an experiment."),
    "chapters/20-tuning-difficulty": ("Difficulty Tuning: What Win Rate Keeps Players Playing?",
                "Find the win rate that keeps players playing, using telemetry and a randomized test of move limits, and tune a game's first ten levels."),
    "chapters/21-playtesting-with-bots": ("Automated Playtesting with Bots",
                "When you can trust a bot to playtest a level. Build a series of match-3 bots and score how well each one predicts difficulty for people."),
    "chapters/22-bots-that-play-like-people": ("Game Bots That Play Like People",
                "Measure how closely a bot plays like a person, move by move, and train an imitation model from recorded replays."),
    "chapters/23-generating-levels": ("Procedural Level Generation for Match-3 Games",
                "Build a match-3 level generator and the design loop that tests its levels with bots and decides which ones ship."),
    "chapters/24-economy-design": ("Game Economy Design: Sources, Sinks, and Simulation",
                "Design a free-to-play economy with sources and sinks, find where players hoard coins or run out, and test changes on simulated players."),
    "chapters/25-propensity-and-uplift": ("Propensity vs. Uplift Models for Game Offers",
                "The difference between predicting who will buy and predicting whose behavior an offer will change, and how to use each one in a game."),
    "chapters/26-recommendations-and-personalized-offers": ("Recommender Systems for Game Stores",
                "Build a game store recommender with collaborative filtering and a two-tower model, and compare them offline and in a simulated store."),
    "chapters/27-predicting-ltv": ("Predicting Player Lifetime Value (LTV) in Games",
                "Build an LTV model for a free-to-play game, choose what to predict, handle labels you can't wait for, and explain the model with SHAP."),
    "chapters/28-user-acquisition-and-attribution": ("Mobile Game User Acquisition and Attribution",
                "How paid installs are credited with device-level attribution and Apple's postbacks, and how a geo holdout finds what a campaign added."),
    "chapters/29-live-ops": ("Measuring Live Ops: Events, Sales, and Player Spending",
                "Find out why a game's revenue moved, whether a sale added anything, and whether an event changed what its players spend."),
    "chapters/30-red-alerts": ("Red Alerts: What to Do When a Game's Metrics Drop",
                "How to respond when DAU, revenue, or a model's predictions drop. Check that it's real, find where it is, and work out the cause."),
    "chapters/31-building-a-great-data-team": ("Building a Great Game Data Team",
                "Where a data team sits in a game studio, how pods share a roadmap, and how to build a culture that ships without burning people out."),
    "chapters/epilogue": ("Epilogue: Building 15 New Levels with AI",
                "Use the book's tools to make 15 new match-3 levels with a language model, and see what the process can and can't do."),
    "appendices/a-glossary": ("Game Analytics Glossary",
                "Definitions of the game analytics terms used in the book."),
    "appendices/b-further-reading": ("Game Analytics Books, Talks, and Papers",
                "Books, talks, papers, and articles on game analytics and data science for games, organized by topic."),
}


def set_meta(head, attribute, key, value):
    """Sets one <meta> tag's content, and adds the tag if it's missing."""
    tag = f'<meta {attribute}="{key}" content="{html.escape(value)}">'
    pattern = rf'<meta {attribute}="{re.escape(key)}" content="[^"]*"\s*/?>'
    head, found = re.subn(pattern, lambda _: tag, head)
    return head if found else head + tag + "\n"


def citation_tags(page, address, heading):
    """Tags for citing the book, or a chapter in it, by its own heading."""
    book = f"{NAME}: {SUBTITLE}"
    if page == "index":
        tags = [("title", book)]
    elif page.startswith("chapters/"):
        tags = [("title", heading), ("inbook_title", book)]
    else:
        return ""
    tags += [("author", AUTHOR), ("publication_date", YEAR), ("isbn", ISBN), ("language", "en"),
             ("fulltext_html_url", address)]
    return "".join(f'<meta name="citation_{key}" content="{html.escape(value)}">\n' for key, value in tags)


def book_data():
    """The book and its editions, in schema.org's vocabulary."""
    author = {"@type": "Person", "name": "Ben G Weber", "url": "https://github.com/bgweber"}
    return {
        "@context": "https://schema.org",
        "@type": "Book",
        "@id": SITE,
        "name": NAME,
        "alternativeHeadline": SUBTITLE,
        "description": PAGES["index"][1],
        "url": SITE,
        "image": SITE + COVER,
        "author": author,
        "inLanguage": "en",
        "isAccessibleForFree": True,
        "license": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
        "about": ["Game analytics", "Data science", "Game design", "Player simulation"],
        "workExample": [
            {"@type": "Book", "name": NAME, "bookFormat": "https://schema.org/EBook",
             "url": SITE, "isAccessibleForFree": True, "inLanguage": "en"},
            {"@type": "Book", "name": NAME, "bookFormat": "https://schema.org/Paperback",
             "isbn": ISBN, "url": PAPERBACK, "inLanguage": "en"},
        ],
    }


def update_page(path, page):
    title, description = PAGES[page]
    full = title if page == "index" else f"{title} | {NAME}"
    address = SITE if page == "index" else f"{SITE}{page}.html"
    head, rest = path.read_text(encoding="utf-8").split("</head>", 1)

    head = re.sub(r"<title>.*?</title>", lambda _: f"<title>{html.escape(full)}</title>", head, flags=re.S)
    head = set_meta(head, "name", "description", description)
    for attribute, prefix in (("property", "og:"), ("name", "twitter:")):
        head = set_meta(head, attribute, prefix + "title", full)
        head = set_meta(head, attribute, prefix + "description", description)
        image = re.search(rf'<meta {attribute}="{prefix}image" content="{re.escape(SITE)}([^"]*)"', head)
        if not image or not (BOOK / image.group(1)).exists():
            head = set_meta(head, attribute, prefix + "image", SITE + COVER)
    head = set_meta(head, "property", "og:url", address)
    head = re.sub(r'<link rel="canonical"[^>]*>\n?', "", head)
    head += f'<link rel="canonical" href="{address}">\n'
    head = re.sub(r'<meta name="citation_[^>]*>\n?', "", head)
    heading = re.search(r'<h1 class="title">(.*?)</h1>', rest, re.S)
    heading = html.unescape(re.sub(r"<[^>]+>", "", heading.group(1))).strip() if heading else title
    head += citation_tags(page, address, re.sub(r"^\d+\s+", "", heading))      # without the chapter number
    head = re.sub(r'<script type="application/ld\+json" id="book-data">.*?</script>\n?', "", head, flags=re.S)
    if page == "index":
        head += f'<script type="application/ld+json" id="book-data">{json.dumps(book_data())}</script>\n'
    path.write_text(head + "</head>" + rest, encoding="utf-8", newline="\n")


def update_sitemap():
    path = BOOK / "sitemap.xml"
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8").replace(f"<loc>{SITE}index.html</loc>", f"<loc>{SITE}</loc>")
    if f"<loc>{SITE}play/</loc>" not in text:
        text = text.replace("</urlset>", f"  <url>\n    <loc>{SITE}play/</loc>\n  </url>\n</urlset>")
    path.write_text(text, encoding="utf-8", newline="\n")


def main():
    if not (BOOK / "index.html").exists():
        return                      # a PDF or EPUB render has no web pages
    pages = {p.relative_to(BOOK).with_suffix("").as_posix(): p
             for p in BOOK.rglob("*.html") if p.name in ("index.html", "preface.html") and p.parent == BOOK
             or p.parent.name in ("chapters", "parts", "appendices") and p.parent.parent == BOOK}
    for page, path in sorted(pages.items()):
        if page in PAGES:
            update_page(path, page)
        else:
            print(f"search_pages: add {page} to PAGES in scripts/search_pages.py", file=sys.stderr)
    update_sitemap()
    print(f"search_pages: updated {len(pages.keys() & PAGES.keys())} pages")


if __name__ == "__main__":
    main()
