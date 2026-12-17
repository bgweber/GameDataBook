# Event contracts

One YAML file per event in `contracts/`, plus `_envelope.yaml` for
the fields every event shares. The contracts are the source of
truth for Gem Garden's telemetry: the client, the game server, the
simulator, the collector's validation, the event dictionary, and
the pipeline's typed tables are all generated from or checked
against them. Chapter 5, "Telemetry Design," explains the design.

## Events

| Event | Tier | Source | Feature | Records |
|---|---|---|---|---|
| `install` | 1 | client | in game | First launch on a device or browser |
| `attribution` | 1 | server | mobile only | The MMP's record of an install's source |
| `heartbeat` | 1 | client | in game | The game is open and in the foreground |
| `level_start` | 1 | client | in game | A level attempt began |
| `level_end` | 1 | client | in game | How a level attempt ended, and why |
| `purchase` | 1 | server | in game | A completed store purchase |
| `booster_used` | 2 | client | in game | The hammer was used, and where |
| `extra_moves_offered` | 2 | client | planned | The out-of-moves offer and the response |
| `coins_changed` | 3 | server | in game | A coin balance changed, with the new total |
| `lives_changed` | 3 | server | in game | Lives changed, with the new count and why |
| `inventory_changed` | 3 | server | in game | A booster inventory changed, with the new count |
| `store_viewed` | 3 | client | in game | The store was opened, and from where |
| `account_linked` | 3 | server | in game | An install signed in to an account |
| `experiment_exposure` | 3 | server | planned | A player saw an experiment's variant |
| `replay_shared` | 3 | server | planned | A player shared a `.replay` file |

Tier 1 events are the standard set any game would send, tier 2 are
common to match-3 games, and tier 3 are specific to Gem Garden.

The feature column says whether the game has what the event records.
"In game" events describe things the web game does today; it doesn't
send them yet, because the collector arrives with the game server
(Chapter 7). "Planned" events wait for a feature the game doesn't have
(extra moves, experiments, `.replay` files). "Mobile only" events come
from systems a browser game doesn't use, here an MMP, so only the
simulator's mobile players send them.

## Checking events

`python events/validate.py lake` checks a sample of every event in a
lake's bronze layer (from the simulator, `sim/`) against these contracts:
required fields, types, enum values, minimums, patterns, and fields the
contract doesn't list. `--all` checks every event.

## Format

```yaml
event: level_end          # snake_case, unique, never reused
version: 1                # bump on any breaking change
tier: 1                   # 1 standard, 2 genre, 3 game-specific
source: client            # client or server
owner: game-analytics     # who approves changes
feature: in_game          # in_game, planned, or mobile_only
description: >            # what it records and when it's sent
  ...
fields:
  result:
    type: enum
    required: true
    values:               # every value, with its meaning
      win: All goals met before moves ran out.
```

Field types: `string`, `int`, `float`, `bool`, `uuid`,
`timestamp` (ISO 8601, UTC), `enum` (with `values`), `map` (with
`values` for the value type), `list` (with `items`), and `object`
(with nested `fields`). Optional keys: `required` (default false),
`nullable`, `min`, `pattern`, and `description`. Envelope fields
also say who sets them with `set_by`: `sender` or `collector`.

## Rules for changes

- Adding an optional field is safe and keeps the same `version`.
- Anything else is breaking and bumps `version`: removing or
  renaming a field, changing a type, making a field required, or
  changing what a value means. The pipeline reads both versions
  until the old one stops arriving.
- Add `deprecated: true` to an event before removing it, and
  remove it only when its volume has dropped to zero.
- Never reuse an event or field name with a new meaning.
- Every enum value gets a meaning. Numbers standing in for values
  aren't allowed; send the value's name.
- Anything involving money, coins, lives, or inventory comes from the
  server, which holds those balances.

## Open items

- Prices and amounts (lives refill, hammer packs, coin packs, extra
  moves, first-win rewards) are placeholders until Ch 24 tunes them.
- The heartbeat interval (draft: 60 seconds).
