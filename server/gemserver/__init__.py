"""Gem Garden's game server (Chapter 7).

A small server on purpose, with nothing but Python's standard library,
SQLite, and the pyarrow the rest of the book already uses:

- app.py        a tiny JSON router over http.server, and the clock
- collector.py  checks client events, stamps server time, removes
                duplicates, holds each install to a budget, respects consent
- ledger.py     the authority on coins (paid and earned apart), lives, and
                hammers; every change is a server event
- store.py      a stand-in app store: signed receipts, refunds, chargebacks
- config.py     versioned settings and experiment assignment
- scores.py     model results the analytics team loads in batch
- identity.py   account links, and opt-out and deletion requests
- bronze.py     writes every accepted event to the lake's bronze layer

    python -m server.gemserver --lake lake_server --port 8081

Engineering owns all of it except the scores table, which analytics fills,
and the config files, which product changes.
"""
