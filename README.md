# Nuvio Live TV Playlist (v2.2)

A ready-to-use, lawful live-TV playlist (`nuvio-live.m3u8`) for **Nuvio Enhanced** on Android: **29 channels** after the user-requested prune on 2026-12-29 (39 channels marked with red/orange strokes in the Nuvio screenshots were removed; see `verification-v2.md` for the exact removed/kept lists). All 29 channels passed the full live probe that day (29/29 OK, first try), and **27/29** have EPG entries in the latest refresh. All 29 carry a live-verified logo. v2 is hosted on GitHub Pages so the same URLs work for phone and TV apps. **All 29 channels are pinned to their highest durable single rendition (2026-12-29)** so Nuvio/ExoPlayer ABR cannot fall back to a lower rung; Kanal 7's original 1080p pin from 2026-12-27 is unchanged.

## Stable URLs (phone + TV)

| Resource | URL |
|---|---|
| Playlist | `https://xeriomy.github.io/nuvio-live-tv/nuvio-live.m3u8` |
| EPG guide | `https://xeriomy.github.io/nuvio-live-tv/guide.xml.gz` |
| Repository | `https://github.com/xeriomy/nuvio-live-tv` |

The playlist's first line points at the guide automatically:

```
#EXTM3U url-tvg="https://xeriomy.github.io/nuvio-live-tv/guide.xml.gz"
```

## Requirement: Nuvio Enhanced, not the official app

The **official Nuvio app has no Live TV** — a plain M3U will not load as channels there. This playlist targets the two "Enhanced" mobile forks whose parsers it was validated against:

- **luqmanfadlli/NuvioMobile-Enhanced** (1.x, active fork) — multiple playlists by URL or local file, Xtream/Stalker, manual + auto EPG.
- **AKRusso/NuvioMobile-Enhanced** (0.4.x) — single active source (one playlist URL **or** local file), header-linked EPG only.

Install the Enhanced fork's APK (not the Play Store app), then import the file below.

## Import steps

**By URL (recommended — stays updated, EPG included)**

**luqman Enhanced (1.x)**
1. `Settings → Integrations → Live TV → Playlists`
2. **Add URL playlist** → paste `https://xeriomy.github.io/nuvio-live-tv/nuvio-live.m3u8`
3. Set the EPG/guide URL for the playlist to `https://xeriomy.github.io/nuvio-live-tv/guide.xml.gz` if your build does not read the `url-tvg` header automatically.
4. Make sure "Show Live TV in navigation" is on, then open the Live TV tab.

**AKRusso Enhanced (0.4.x)**
1. Open the **Live TV** tab → provider settings / advanced
2. M3U source → paste the playlist URL → Load. AKRusso reads the `url-tvg` header, so the guide attaches automatically.

**By local file**

Download `nuvio-live.m3u8` from the URLs above, then:

- **luqman:** `Settings → Integrations → Live TV → Playlists` → **Add local playlist** → pick the file.
- **AKRusso:** Live TV tab → provider settings / advanced → M3U source → **Load file** → pick the file.

> AKRusso uses a single active source: loading this file replaces any previously loaded playlist. luqman keeps multiple sources and merges them.

The same playlist URL can be pasted into other M3U players on TV/phone (TiviMate, VLC, …); the `url-tvg` header and per-channel `tvg-logo` are standard.

## What's inside

29 channels in 6 groups, one highest-quality pinned URL per channel (unique URLs — both forks collapse duplicates):

| Group | Count | Channels |
|---|---|---|
| News | 4 | Al Jazeera English, NBC News NOW, Sky News, TRT World |
| Türkiye | 18 | TRT 1, TRT 2, TRT Haber, TRT Spor, TRT Spor Yıldız, TRT Belgesel, TRT Çocuk, TRT Müzik, TRT Avaz, TRT Arabi, TRT Kurdî, NTV, Habertürk, Kanal D, Kanal 7, TV8, Star TV, Show TV |
| Documentaries | 1 | Al Jazeera Documentary |
| Science & Nature | 3 | WildEarth, InWonder, Wonder |
| Sports & Outdoors | 1 | Red Bull TV |
| Kids & Family | 2 | KiKA, 4 Fun Kids |

The **Music & Ambience** (13) and **Entertainment** (4) groups were removed entirely in the 2026-12-29 prune and no longer appear in the playlist. Removed channels (39 total): ABC News Australia, ABC News Live, Africanews English, Bloomberg TV, Bloomberg TV+, CBS News 24/7, Cheddar News, CNA, Court TV, DW English, Euronews English, FOX Weather, France 24 English, LiveNOW from FOX, NHK World-Japan, Scripps News, Bloomberg Originals, CNA Originals, Documentary+, History & Warfare Now, WaterBear, 4 Fun TV, CMusic, DJAZZ, Everything 80s, Hit List, Naturescape, Nothin' But 90s, Qmusic TV, Soul Storm, Stingray Classica, Today's K-Pop, Your Country, ZenLIFE, Antiques Road Trip, Antiques Roadshow UK, FilmRise Classic TV, FilmRise Westerns, Outside TV. Kept unmarked channels that remain: the 29 in the table above (Türkiye, Science & Nature and Kids & Family were untouched, plus Al Jazeera English, TRT World, NBC News NOW, Sky News, Al Jazeera Documentary, Red Bull TV). `tools/build_playlist.py` is the source of truth; `tools/logos.json` keeps the old entries harmlessly (only kept channels are rendered).

Full per-channel test results (resolution, fps, bitrate, segments): see `verification-v2.md`. The v1 report is kept as `verification.md` for history.

**Best-quality highlights (all pinned — ABR cannot downscale)**
- **Pinning (2026-12-29):** every channel is a direct single-rendition media playlist, chosen by max pixel area then max bandwidth from its master. All 29 were probed 3× (then re-probed ~3 min later) as media playlists: HTTP 200, 3/3 segments, no DRM, and ffprobe confirmed the pinned resolution. Session `sid`/rotating tokens were stripped; no expiring/signed URL is shipped.
- **TRT family + TRT World: 2560×1440** up to 11.55 Mbps (TRT 1 is 1440p50) — 12 of the 29 channels are 2560×1440.
- **News:** Al Jazeera English 1080p @ 6.13 Mbps; NBC News NOW and Sky News 1080p @ 5.25 Mbps; TRT World 1440p @ 11.55 Mbps.
- **Documentaries / Nature:** Al Jazeera Documentary 1080p @ 6.13 Mbps; InWonder 1080p @ 6.33 Mbps; WildEarth 1080p @ 4.72 Mbps; Wonder 720p @ 3.33 Mbps.
- **720p-max official feeds:** Star TV (720p @ 1.05 Mbps) and Wonder (720p @ 3.33 Mbps) — their official ladders have no 1080p rung.
- **Low-bitrate official 1080p feeds:** Kanal 7, NTV, Habertürk, Kanal D, TV8 and Show TV are pinned at 2.20 Mbps (the highest bitrate those official Daion feeds offer).
- The remaining channels are 1080p (15 total). No official free 4K live feed was found. Full table in `verification-v2.md`.

## EPG guide

`guide.xml.gz` is a single deterministic XMLTV file built by merging the Broadcast Atlas subset with Türksat Kablo's Turkish EPG (`tools/merge_guide.py`). NHK World-Japan and kanya-us are skipped automatically when none of their mapped channels are in the playlist (as after the 2026-12-29 prune):

| Source | Builder | Channels covered | Programmes (2026-12-29 refresh) |
|---|---|---|---|
| [Broadcast Atlas](https://broadcastatlas.com/guide.xml.gz) (iptv-org CC0 channel data) | `tools/build_guide.py` | 9 | 461 |
| [Türksat Kablo](https://www.turksatkablo.com.tr/) public EPG JSON (`EPG/{DD}.json`, today + tomorrow, Europe/Istanbul +0300) | `tools/build_extra_guide.py` | 18 Turkish channels | 1113 |

- **Coverage: 27/29 channels (1574 programmes, 30285 bytes gz / 263760 bytes xml, mobile md5 `2f4d08b4ccbf551cd28f3c2aa377b362`) in the 2026-12-29 refresh.** For Broadcast Atlas-matched channels the playlist `tvg-id` *is* the guide ID (e.g. `AlJazeera.qa@English`, `KiKA.de@SD`). Türksat channels use legacy slug `tvg-id`s (`trt1`, `ntv`, `kanal-7`, …) and channel display names come from our playlist. KiKA moved from legacy slug `kika` to guide id `KiKA.de@SD` on 2026-12-29 because Broadcast Atlas now carries it; its stream URL, name, group and logo are unchanged.
- **Covered by source (no duplicates):** Broadcast Atlas 9 (Al Jazeera English, NBC News NOW, Sky News, TRT Haber, WildEarth, InWonder, Wonder, Red Bull TV, KiKA) + Türksat Kablo 18 (TRT 1, TRT 2, TRT Spor, TRT Spor Yıldız, TRT Belgesel, TRT Çocuk, TRT Müzik, TRT Avaz, TRT Arabi, TRT Kurdî, TRT World, NTV, Habertürk, Kanal D, Kanal 7, TV8, Star TV, Show TV).
- **Still missing (2/29):** Al Jazeera Documentary (`al-jazeera-documentary`) and 4 Fun Kids (`4-fun-kids`). Both play normally without programme info; Broadcast Atlas and Türksat do not carry guide data for them.
- **Never matched:** the Romanian `KanalD.ro@SD` is hard-excluded — it is not our Turkish Kanal D.
- **Refresh:** `.github/workflows/daily-check.yml` runs daily at 03:17 UTC (and on manual dispatch): rebuilds the Broadcast Atlas subset, fetches today+tomorrow Türksat Kablo (and only fetches NHK/kanya-us if their channels are in the playlist), merges and validates (`tools/verify_playlist.py --guide`), refuses any build that loses a previously covered channel still in the playlist or fails all extra sources, and commits **only** `guide.xml.gz` when it changes. A single optional source failure is skipped/logged and the other sources still merge. The previous 2026-12-27 green run was [run 52170453137](https://github.com/xeriomy/nuvio-live-tv/actions/runs/52170453137); its 56/68 guide was regenerated for the pruned lineup on 2026-12-29.

## Logos

- 29/29 channels carry a `tvg-logo`; every URL in `tools/logos.json` was fetched live (HTTP 200, image content-type, PNG signature checked) — no broken logo URLs are shipped. Logo entries for removed channels remain in `tools/logos.json` harmlessly but are not rendered.
- Sources: the iptv-org database logo list and broadcaster sites (noted per entry in `tools/logos.json`).

## File format

Designed to the intersection of both forks' parsers: line 1 `#EXTM3U url-tvg="https://xeriomy.github.io/nuvio-live-tv/guide.xml.gz"`, double-quoted attributes, real display name after the first unquoted comma, absolute HTTPS URLs only, no custom header lines needed (all selected feeds tested header-free). No `#KODIPROP`, no DRM entries.

## Daily check workflow

`.github/workflows/daily-check.yml` runs daily at 03:17 UTC (and on demand):

1. Runs the unit tests (57), then live-probes all 29 streams (`tools/verify_playlist.py --json report.json`).
2. Downloads a fresh Broadcast Atlas guide and builds the base subset (`tools/build_guide.py`), fetches today+tomorrow Türksat Kablo EPG and any still-applicable extra sources (`tools/build_extra_guide.py`; one optional source may fail and be logged, all failing aborts), merges them with a loss guard for channels still in the playlist (`tools/merge_guide.py`), validates the result (`--guide`), and **commits only `guide.xml.gz`** when it changes. The guide is replaced only after validation succeeds.
3. If streams fail or the guide build fails, it opens/updates a single tracking issue ("Daily check failures — stream / EPG") via `tools/report_issue.py`; a later all-green run comments and closes it. Earlier 2026-12-27 runs ([run 52061964200](https://github.com/xeriomy/nuvio-live-tv/actions/runs/52061964200), [run 52151510267](https://github.com/xeriomy/nuvio-live-tv/actions/runs/52151510267) and [run 52170453137](https://github.com/xeriomy/nuvio-live-tv/actions/runs/52170453137)) were green and committed refreshed guides; their US runner saw region-scoped failures (issue #1), while the same feeds passed locally in Türkiye. The 2026-12-29 prune was manual and user-requested; no channel is dropped automatically.

**It never auto-swaps stream URLs and never deletes channels.** CI runners run from a different network/region than you, and several feeds are territory-scoped — a runner failure is a signal to re-verify locally, not proof a channel is dead. Stream URL changes and channel removals are always human decisions.

## Troubleshooting

- **A channel is dead:** streams rotate. Re-run the verifier (below) to see which entry fails, then try the alternate feed documented for that channel in the v1 research notes, or drop/replace the entry manually.
- **403 / "not available in your region":** several feeds are territory-scoped FAST/CDN streams (Amagi/Wurl/CloudFront) that worked from Türkiye at build time but may be blocked elsewhere. Show TV is the one to watch: v2 re-fetched its official live page and the embedded URL is unchanged and still accepted (see `verification-v2.md`) — if it dies, re-fetch `https://www.showtv.com.tr/canli-yayin`.
- **No guide for a channel:** expected for the 2 channels without guide entries listed above (Al Jazeera Documentary, 4 Fun Kids); they play without programme info.
- **Pinned feeds / Daion channels:** all 29 playlist URLs point directly at single-rendition media playlists, not masters. For the 9 Daion channels (TRT Spor, TRT Spor Yıldız, NTV, Habertürk, Kanal D, Kanal 7, TV8, Star TV, Show TV), session `sid`/expiring params were stripped and only static `app`/`platform`/`ce` params remain; segment URIs inside the media playlist still carry per-request tokens the CDN generates itself — that is normal and needs no action. If a pinned URL ever dies, restore that channel's master from git history and re-test before shipping.
- **Nuvio shows fewer channels than 29:** check for duplicate URLs (the file has none) or an old cached copy of the playlist; re-import the current `nuvio-live.m3u8` from the URL above.

## Re-verify

```bash
python3 tools/verify_playlist.py nuvio-live.m3u8                      # grammar + live probe; exit 0 = healthy
python3 tools/verify_playlist.py nuvio-live.m3u8 --offline            # grammar only
python3 tools/verify_playlist.py nuvio-live.m3u8 --offline --guide guide.xml.gz # grammar + EPG subset checks
python3 -m unittest discover -s tools -p "test_*.py"                  # unit tests (57)
```

`tools/verify_playlist.py` is stdlib-only Python: it validates M3U grammar against both fork parsers, validates XMLTV guide structure/times, and live-probes each stream (HTTP 200 media playlist or best master variant by resolution area then bandwidth, 3 segments, DRM scan — `#EXT-X-KEY:METHOD=NONE` is accepted as non-DRM; any real key is a hard fail).

Regenerate the playlist guide locally:

```bash
curl -o upstream-guide.xml.gz https://broadcastatlas.com/guide.xml.gz
python3 tools/build_guide.py upstream-guide.xml.gz --playlist nuvio-live.m3u8 --output base-guide.xml.gz
python3 tools/build_extra_guide.py --playlist nuvio-live.m3u8 --output extra-guide.xml.gz
python3 tools/merge_guide.py base-guide.xml.gz extra-guide.xml.gz \
  --playlist nuvio-live.m3u8 --previous guide.xml.gz --output guide.xml.gz  # deterministic, mtime=0
python3 tools/build_playlist.py                      # rewrites nuvio-live.m3u8 from tools/build_playlist.py + tools/logos.json
```

## Sources and legal note

Every channel is an **official, free, publicly accessible stream** from the broadcaster/publisher's own site or official FAST distribution — no login, no paywall, no token hijacking, no real DRM, and no paid channels (e.g. beIN Sports, Digiturk are not included). Excluded on purpose: dead/geo-blocked/encrypted feeds, expiring signed URLs (TVOKids, NOW TV), CNN Türk (403), TRT 4K (no public web stream), and sub-720p feeds (EBS Kids, Cinevault). Availability is territory-dependent. Streams are the broadcasters' property — this playlist only links to their public feeds.
