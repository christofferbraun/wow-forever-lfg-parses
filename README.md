# Forever LFG Parses

Shows Warcraft Logs parse averages for players listed in Looking For Group on World of Warcraft: Forever.

Addons cannot call the network. Click **Scan** on a Hyjal Summit or Barrow Deeps listing to queue that listing's leader and known members. The click reloads the UI so the companion can read SavedVariables immediately. A Windows tray app looks up only that raid on Warcraft Logs Forever and writes a Lua data file. Click **Refresh** or `/reload` after the tray tooltip says the queue is done.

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
6. Open Looking For Group and click **Scan** on a Hyjal Summit or Barrow Deeps listing. After the reload, queued players show `scanning…`. When the tray tooltip shows the queue is empty, click **Refresh**.

Credentials stay in `%APPDATA%\ForeverLFGParses\config.json`. They are never stored in this repository.

## What you see

Each scanned player shows that listing's raid only: best-performance average and median-performance average for Hyjal Summit or Barrow Deeps, colored with Warcraft Logs parse colors. Healers use the healing metric. DPS and tanks use damage. Onyxia, dungeon, and unknown listings have no Scan button and are not looked up.

A result already in the 7-day cache is shown without scanning again. Group listings also show a group average for that same raid. Hover a player for that raid's numbers and the Warcraft Logs link. `/flp link First Surname` opens a box with the link selected so you can copy it.

Scan buttons are added, when those windows are present, to:

- the Forever group finder
- LFG - How It Should Be
- Group Bulletin Board
- LFG Forever
- Dicebound

Shift-click a listing row, or use `/lfgparses scan First Surname`, when a Scan button is not available. Scan queues the leader and every member or applicant the listing UI currently exposes. `/lfgparses refresh` reloads the UI to pick up finished results. `/lfgparses auto on` restores automatic scanning of every visible listing. Auto scan is off by default. `/lfgparses auto off` turns it off again. Changing auto scan reloads the UI so the setting is saved and the companion can read it. With auto scan on, click Refresh after the tray tooltip shows the queue is done.

SavedVariables are written to disk only on `/reload` or logout. `ReloadUI()` from the Scan click is the supported way to hand the queue to the companion immediately. The addon does not read the companion's data file until the next reload.

## Companion

The tray tooltip shows how many lookups are queued and how many have finished. The tray menu can pause lookups, open config, or open the log.

The free Forever key is limited to 1000 points per hour. The companion defaults to that same 1000 point cap. A config saved by v0.1.0 with the old 500 point default is raised to 1000 on the next launch. It stops fetching when the next lookup would pass `limitPerHour` minus 10 points, and it resumes after `pointsResetIn`. A single-raid lookup costs about 5.5 points. Batching several characters into one request does not reduce that cost, so the companion looks up one player at a time. Lookups are cached for 7 days per player and raid.

The queue looks up DPS first, then healers, then tanks. The listing or application role is used when the LFG UI provides it. If the role is missing, a pure DPS class (hunter, mage, rogue, warlock) counts as DPS. Any other unknown role is looked up after those three. Within a role, recently seen listings come first.

Python was chosen over .NET so the queue, cache, rate limiter, and Lua writer stay small and unit-tested, and PyInstaller can ship one Windows exe.

## Development

```bash
pip install -r companion/requirements.txt
cd companion && pytest -q
```

The GitHub Actions workflow builds the addon zip and the Windows exe. Pushing a `v*` tag publishes those files on a GitHub release.

Live API notes are in [docs/SPIKE.md](docs/SPIKE.md).
