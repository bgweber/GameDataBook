"""The server's state: one SQLite file, small on purpose.

Each table belongs to one part of the server. The analytics team writes
only to `scores`; product changes config files, not tables; everything
else is engineering's.
"""
import pathlib
import sqlite3
import threading

SCHEMA = """
-- ledger: what each install owns. The server is the authority on all of it.
CREATE TABLE IF NOT EXISTS wallets (
  install_id TEXT PRIMARY KEY,
  coins_paid INTEGER NOT NULL, coins_earned INTEGER NOT NULL,
  lives INTEGER NOT NULL, life_clock REAL,          -- when the next life started counting
  hammers INTEGER NOT NULL,
  platform TEXT, country TEXT, account_id TEXT, consent INTEGER NOT NULL,
  created_ts REAL NOT NULL);
CREATE TABLE IF NOT EXISTS levels_won (install_id TEXT, level_id INTEGER, PRIMARY KEY (install_id, level_id));

-- store: verified purchases, and the receipts already used
CREATE TABLE IF NOT EXISTS purchases (
  transaction_id TEXT PRIMARY KEY, install_id TEXT, product_id TEXT, usd REAL,
  coins INTEGER, purchase_ts REAL, reversed TEXT);

-- collector: event IDs already seen
CREATE TABLE IF NOT EXISTS seen (event_id TEXT PRIMARY KEY);

-- config: which variant each install got, and when it was first exposed
CREATE TABLE IF NOT EXISTS exposures (install_id TEXT, experiment_id TEXT, variant TEXT,
  assigned_ts REAL, exposed_ts REAL, PRIMARY KEY (install_id, experiment_id));

-- scores: filled by the analytics team in batch, read by the server
CREATE TABLE IF NOT EXISTS scores (install_id TEXT, model TEXT, score REAL, model_version TEXT,
  loaded_ts REAL, PRIMARY KEY (install_id, model));

-- identity: account links with the time they started and ended
CREATE TABLE IF NOT EXISTS links (install_id TEXT, account_id TEXT, provider TEXT,
  valid_from REAL, valid_to REAL);

-- privacy: opt-out and deletion requests, and the installs they cover
CREATE TABLE IF NOT EXISTS requests (request_id TEXT PRIMARY KEY, kind TEXT, received_ts REAL,
  id_type TEXT, id_value TEXT);
CREATE TABLE IF NOT EXISTS blocked (install_id TEXT PRIMARY KEY, request_id TEXT, since_ts REAL);
"""


class State:
    """SQLite with one lock: the server handles requests on several threads,
    and one writer at a time is plenty for a game this size."""

    def __init__(self, path: pathlib.Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.execute("PRAGMA journal_mode = WAL")
        self.db.execute("PRAGMA synchronous = OFF")
        self.db.executescript(SCHEMA)
        self.lock = threading.RLock()

    def one(self, sql: str, *args):
        return self.db.execute(sql, args).fetchone()

    def all(self, sql: str, *args):
        return self.db.execute(sql, args).fetchall()

    def run(self, sql: str, *args) -> int:
        return self.db.execute(sql, args).rowcount
