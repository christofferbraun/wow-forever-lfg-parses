# Spike: Forever LFG parses

Date: 2026-12-31. Lookup shape, zone IDs, regions, and point cost below come from a live Warcraft Logs Forever API session with the owner's client credentials. Interface numbers and LFG frame names come from current Forever addon TOCs and UI source. The companion still logs the measured `rateLimitData` cost of every request.

## Interface version

Current Forever addons declare `## Interface: 16001`:

| Addon | File checked | TOC Interface |
| --- | --- | --- |
| LFG Forever 4.6.0 (CurseForge, 2026-12-30, listed for game versions 1.60.2 and 1.60.1) | `LFGForever.toc` | `16001` |
| LFG - How It Should Be 1.9.23 (1.9.37, 2026-12-29, is still tagged game version 1.60.1) | `LFG - How It Should Be.toc` | `16001` |
| Dicebound 3.14.0 | `Dicebound_Forever.toc`, `Dicebound_Group_Forever.toc` | `16001` |

warcraft.wiki.gg lists live Forever 1.60.1 as interface `16001`. Forever 1.60.2 is the test client at `16002`. This addon uses `## Interface: 16001`.

Install path: `C:\Program Files (x86)\World of Warcraft\_forever_\Interface\AddOns`.

## API host

Forever has its own Warcraft Logs host. The `www` endpoint has no Forever zones.

- Token: `POST https://forever.warcraftlogs.com/oauth/token` (client credentials, HTTP basic auth)
- GraphQL: `https://forever.warcraftlogs.com/api/v2/client`

## Rate limit

The free key reported `limitPerHour` **1000**, not 3600. The companion defaults to a cap of **500 points per hour** (half of that live limit) and the cap is configurable. Before each batch it reads:

```graphql
rateLimitData { limitPerHour pointsSpentThisHour pointsResetIn currentRequest }
```

It also measures cost as the change in `pointsSpentThisHour` across the lookup, and logs `currentRequest` when the API returns it.

## Regions and servers

| Region | ID | `serverRegion` |
| --- | --- | --- |
| US | 16 | `US` |
| EU | 17 | `EU` |
| KR | 18 | `KR` |
| TW | 19 | `TW` |
| CN | 20 | `CN` |

Each region has only these servers. `serverSlug` is the slug, not the numeric id:

| Ruleset | Slug | Example |
| --- | --- | --- |
| PvP | `pvp` | |
| Normal | `normal` | US Normal id 15005, slug `normal` |
| Roleplay | `roleplay` | |
| Roleplay PvP | `roleplay-pvp` | |

In-game realm text such as `PvP`, `Normal`, `Roleplay`, and `Roleplay PvP` maps onto those slugs. A listing that does not name a ruleset uses the local player's ruleset. Region defaults to the local player's region. `serverRegion` is sent uppercase.

## Character lookup

The API wants the full name, first name and surname, separated by a space:

```graphql
characterData {
  character(name: "Goballistic Prfrslifeafk", serverSlug: "normal", serverRegion: "US") {
    id
    classID
  }
}
```

That call returned id `114068460`, classID `2` (Druid). A hyphenated name and a first name alone both returned null.

In-game strings can arrive as `First Surname-Realm`. The companion strips a trailing realm or ruleset suffix, turns a remaining `First-Surname` hyphen into a space, and sends the spaced full name. Lookups are not attempted for a first name with no surname.

Character page links use the same identity:

```
https://forever.warcraftlogs.com/character/us/normal/Goballistic%20Prfrslifeafk
```

## Zones

Expansion 3001 is Forever. Rankings used by this tool:

| Zone ID | Raid | Size | Difficulty used by rankings |
| --- | --- | --- | --- |
| 3002 | Hyjal Summit | 20 | 3 |
| 3003 | Barrow Deeps | 10 | 3 |

Onyxia (zone 3001) is not looked up and is not displayed. Zones 3004, 3005, and 3006 return `Unable to load rankings data for this zone.` Zones 3500-3503 are Complete Raid zones. Zone 3000 is Dungeons. The companion queries only the one raid on the listing, and only when that raid is 3002 or 3003.

Group Finder activity IDs from the English 1.60.1 dump: Hyjal Summit `1987`, The Barrow Deeps `1988`. Onyxia's Lair `838` and `1612` are ignored. Activity `1991` is the Hyjal quest zone, not the raid. Listing text such as `Hyjal`, `HS`, `Barrow`, and `BD` maps to those two zones. `Ony` and `Onyxia` do not.

`zoneRankings(zoneID: X, metric: hps)` works for healers. `metric: dps` is used for DPS and tanks. The JSON includes `bestPerformanceAverage`, `medianPerformanceAverage`, and `rankings[]` entries with `rankPercent`, `medianPercent`, `totalKills`, and `spec`.

## Point cost

The earlier live measurement was a character lookup plus aliased `zoneRankings` for several zones: roughly **8-16 points**, and **16 points** for 6 aliased zones including 3 that error.

A lookup now asks for one character and one `zoneRankings` field for the listed raid. This environment does not have the owner's Warcraft Logs credentials, so that single-zone request was not remeasured here. The companion measures each request from `rateLimitData` (`pointsSpentThisHour` before and after, plus `currentRequest` when present) and logs `cost` and `per_lookup`.

The companion batches several player-and-raid pairs in one GraphQL document with aliases, checks `rateLimitData` before the batch, and spends points in this order: DPS, healer, tank, then unknown role. Within a role, recently seen listings go first. A pure DPS class with no listing role counts as DPS. Cache entries are per player and zone, with a 7-day TTL.

## Sample parse used by tests

Owner sample, used as the fixture in `companion/tests/fixtures/sample_rankings.json`. Display uses only the raid on the listing:

| Raid | Best | Median |
| --- | --- | --- |
| Hyjal Summit (3002) | 80.2 | 73.3 |
| Barrow Deeps (3003) | 54.5 | 54.5 |

The Onyxia sample (56.7 / 51.1) is kept in the fixture only as a historical reading. Onyxia listings are not queried.

## LFG frames used by the inline adapters

| UI | What the adapter looks for |
| --- | --- |
| Base Forever LFG | `LFGBrowseFrame` entries. `LFGBrowseSearchEntry_Update` writes `leaderName` onto `self.Name`. Members come from `C_LFGList.GetSearchResultPlayerInfo` (`name`, `classFilename`, `specName`, `assignedRole`). |
| LFG - How It Should Be | Listing rows keep `row.entry` and `row.name`. The player is `entry.name` or `entry.leader.name`. |
| Group Bulletin Board | `GroupBulletinBoardFrame` request rows expose `request.name` / `requestData.name`. |
| LFG Forever | Global frame `LFGForeverFrame`. Player rows expose `row.Name`. |
| Dicebound | Global frame `DiceboundFinderFrame`. Rows keep `row.e.name`. |

Each adapter activates only when its frame exists and ignores errors if a later addon version changes the layout. A `GameTooltip` hook appends parse lines when the tooltip text contains a recorded full name.

## Still unverified in a running game client

- Whether live LFG APIs return `First Surname` or `First Surname-Realm`. The companion accepts both.
- Inline column placement on each of the five UIs.
- Tooltip hook behavior on secret or restricted name values.
- The measured point cost of one character plus one `zoneRankings` field. The companion logs that cost on each live request.
- Whether every LFG UI exposes the listing role. When it does not, pure DPS classes are queued as DPS and other classes wait behind known roles.
