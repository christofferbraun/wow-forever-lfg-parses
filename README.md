# Forever LFG Parses

Shows Warcraft Logs parse averages for players listed in Looking For Group on World of Warcraft: Forever.

Addons cannot call the network. The addon records full character names from LFG listings into SavedVariables. A Windows tray app reads those names, looks them up on Warcraft Logs Forever, and writes a Lua data file the addon loads on login or `/reload`.

## Install

1. Download `ForeverLFGParses-addon.zip` and `ForeverLFGParses.exe` from the latest release.
2. Extract the zip into `C:\Program Files (x86)\World of Warcraft\_forever_\Interface\AddOns\` so you have both `ForeverLFGParses` and `ForeverLFGParses_Data`.
3. Enable both addons on the character screen.
4. Create a free Warcraft Logs API client:
   - Open [https://www.warcraftlogs.com/api/clients/](https://www.warcraftlogs.com/api/clients/) and sign in.
   - Click **Create Client**.
   - Name it anything, set the redirect URL to `http://localhost`, and leave Public Client unchecked so a secret is issued.
   - Copy the client ID and client secret.
5. Run `ForeverLFGParses.exe`. On first launch, paste the client ID and secret, confirm the `_forever_` folder, and optionally enable Start with Windows.
6. Log into Forever or `/reload` after the tray app has written data. Unknown players show `pending` until the lookup finishes, then `no data` if Warcraft Logs has no ranking.

Credentials stay in `%APPDATA%\ForeverLFGParses\config.json`. They are never stored in this repository.

## What you see

Each known player shows best-performance average and median-performance average for Hyjal Summit, Barrow Deeps, and Onyxia, colored with Warcraft Logs parse colors. Healers use the healing metric. Other roles use damage. If the listing does not say, the higher of the two best averages is kept.

Group listings also show a group average. Hover a player for the per-raid numbers and the Warcraft Logs link. `/flp link First Surname` opens a box with the link selected so you can copy it.

Inline labels are added, when those windows are present, to:

- the Forever group finder
- LFG - How It Should Be
- Group Bulletin Board
- LFG Forever
- Dicebound

A GameTooltip hook covers other LFG rows.

## Companion

The tray menu shows queue size and points used, and can pause lookups, open config, or open the log.

The free Forever key is limited to 1000 points per hour. The companion defaults to 500 points per hour. Change **Point cap per hour** in config if you want a different budget. Lookups are cached for 7 days. Recently seen names are looked up first.

Python was chosen over .NET so the queue, cache, rate limiter, and Lua writer stay small and unit-tested, and PyInstaller can ship one Windows exe.

## Development

```bash
pip install -r companion/requirements.txt
cd companion && pytest -q
```

The GitHub Actions workflow builds the addon zip and the Windows exe. Pushing a `v*` tag publishes those files on a GitHub release.

Live API notes are in [docs/SPIKE.md](docs/SPIKE.md).
