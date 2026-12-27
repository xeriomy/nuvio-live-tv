# Nuvio Live TV Playlist (v2.1)

A ready-to-use, lawful live-TV playlist (`nuvio-live.m3u8`) for **Nuvio Enhanced** on Android: 68 channels. The 62 channels shipped after the 2026-12-27 v2.1 run passed a full live probe that day (62/62 OK), and the 6 channels dropped in that run were restored the same day after a fresh re-probe contradicted the drops (all 6 passed — see `verification-v2.md`). v2 adds an **EPG guide** (56/68 channels in the latest refresh) and **channel logos** (65/68), and is hosted on GitHub Pages so the same URLs work for phone and TV apps. Kanal 7 was pinned to its direct 1080p rendition on 2026-12-27.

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

68 channels in 8 groups, one best verified URL per channel (unique URLs — both forks collapse duplicates):

| Group | Count |
|---|---|
| News | 20 |
| Türkiye | 18 |
| Documentaries | 6 |
| Music & Ambience | 13 |
| Science & Nature | 3 |
| Entertainment | 4 |
| Sports & Outdoors | 2 |
| Kids & Family | 2 |

Full per-channel test results (resolution, fps, bitrate, segments): see `verification-v2.md`. The v1 report is kept as `verification.md` for history.

**Best-quality highlights**
- **TRT family + TRT World: 2560×1440** up to 11.55 Mbps (TRT 1 is 1440p50) — the highest-quality lawful free feeds found. TRT 2, TRT Spor, TRT Spor Yıldız and TRT Belgesel were briefly dropped on 2026-12-27 after failing 3× probes, then restored the same day when a fresh re-probe passed all of them first-try.
- **DW English:** 1920×1080 @ 50 fps, 6.22 Mbps — smoothest international news feed.
- **CNA:** 1080p @ 8.00 Mbps; **NHK World-Japan (smarttv):** 1080p @ 7.00 Mbps; **Cheddar News:** 1080p @ 7.00 Mbps.
- Most other international channels: 1080p @ 3–6 Mbps; a handful are 720p (see `verification-v2.md`). No official free 4K live feed was found.

## EPG guide

`guide.xml.gz` is a single deterministic XMLTV file built by merging the Broadcast Atlas subset with three extra sources (`tools/merge_guide.py`):

| Source | Builder | Channels covered | Programmes (latest refresh) |
|---|---|---|---|
| [Broadcast Atlas](https://broadcastatlas.com/guide.xml.gz) (iptv-org CC0 channel data) | `tools/build_guide.py` | 34 | 1070 |
| [Türksat Kablo](https://www.turksatkablo.com.tr/) public EPG JSON (`EPG/{DD}.json`, today + tomorrow, Europe/Istanbul +0300) | `tools/build_extra_guide.py` | 18 Turkish channels | 1088 |
| [NHK World-Japan](https://www3.nhk.or.jp/nhkworld/) public EPG JSON (`masterpl.hls.nhkworld.jp/epg/w/{YYYYMMDD}.json`, +0900) | `tools/build_extra_guide.py` | 1 (`NHKWorldJapan.jp@SD`) | 319 |
| [kanya-us](https://epg.kanya.io/us/guide.xml.gz) guide (3 remapped channels: FilmRise Classic TV, FilmRise Westerns, ZenLIFE) | `tools/build_extra_guide.py` | 3 | 197 |

- **Coverage: 56/68 channels (2674 programmes, 98220 bytes gz / 702380 bytes xml) in the 2026-12-27 refresh, commit `65f10d1`.** For Broadcast Atlas-matched channels the playlist `tvg-id` *is* the guide ID (e.g. `France24.fr@English`). Extra sources are remapped to our legacy slug `tvg-id`s (`trt1`, `ntv`, `kanal-7`, `filmrise-classic-tv`, …) and channel display names come from our playlist.
- **Per-source coverage (no duplicates):** Broadcast Atlas 34 channels (France 24 English, Al Jazeera English, CNA, ABC News Australia, ABC News Live, CBS News 24/7, NBC News NOW, Sky News, Euronews English, LiveNOW from FOX, Scripps News, Bloomberg TV, Bloomberg TV+, FOX Weather, Court TV, Cheddar News, TRT Haber, Bloomberg Originals, Documentary+, WaterBear, Stingray Classica, DJAZZ, Hit List, Nothin' But 90s, Soul Storm, Today's K-Pop, Naturescape, WildEarth, InWonder, Wonder, Antiques Road Trip, Antiques Roadshow UK, Red Bull TV, Outside TV) + Türksat Kablo 18 (TRT 1, TRT 2, TRT Spor, TRT Spor Yıldız, TRT Belgesel, TRT Çocuk, TRT Müzik, TRT Avaz, TRT Arabi, TRT Kurdî, TRT World, NTV, Habertürk, Kanal D, Kanal 7, TV8, Star TV, Show TV) + NHK World-Japan 1 + kanya-us 3 (FilmRise Classic TV, FilmRise Westerns, ZenLIFE).
- **Still missing (12/68):** DW English, Africanews English, Al Jazeera Documentary, CNA Originals, History & Warfare Now, CMusic, Everything 80s (kanya-us has no programmes for it), Your Country, 4 Fun TV, Qmusic TV, KiKA, 4 Fun Kids. They still play normally without programme info. DW English was dropped by Broadcast Atlas upstream on 2026-12-27; the others are not carried by the four sources above.
- **Never matched:** the Romanian `KanalD.ro@SD` is hard-excluded — it is not our Turkish Kanal D.
- **Refresh:** `.github/workflows/daily-check.yml` runs daily at 03:17 UTC (and on manual dispatch): rebuilds the Broadcast Atlas subset, fetches today+tomorrow Türksat Kablo and NHK files plus kanya-us, merges and validates (`tools/verify_playlist.py --guide`), refuses any build that loses previously covered channels or fails all extra sources, and commits **only** `guide.xml.gz` when it changes. A single optional source failure is logged and the other sources still merge. The latest green run is [run 52170453137](https://github.com/xeriomy/nuvio-live-tv/actions/runs/52170453137) (all three extra sources succeeded from the US runner). See below.

## Logos

- 65/68 channels carry a `tvg-logo`; every URL in `tools/logos.json` was fetched live (HTTP 200, image content-type, PNG signature checked) — no broken logo URLs are shipped.
- 3 channels ship without a logo rather than a broken image: Bloomberg TV+, History & Warfare Now, Your Country.
- Sources: the iptv-org database logo list and broadcaster sites (noted per entry in `tools/logos.json`).

## File format

Designed to the intersection of both forks' parsers: line 1 `#EXTM3U url-tvg="https://xeriomy.github.io/nuvio-live-tv/guide.xml.gz"`, double-quoted attributes, real display name after the first unquoted comma, absolute HTTPS URLs only, no custom header lines needed (all selected feeds tested header-free). No `#KODIPROP`, no DRM entries.

## Daily check workflow

`.github/workflows/daily-check.yml` runs daily at 03:17 UTC (and on demand):

1. Runs the unit tests, then live-probes all 68 streams (`tools/verify_playlist.py --json report.json`).
2. Downloads a fresh Broadcast Atlas guide and builds the base subset (`tools/build_guide.py`), fetches today+tomorrow Türksat Kablo and NHK World-Japan EPG plus kanya-us (`tools/build_extra_guide.py`; one optional source may fail and be logged, all failing aborts), merges them with a loss guard against the existing `guide.xml.gz` (`tools/merge_guide.py`), validates the result (`--guide`), and **commits only `guide.xml.gz`** when it changes. The guide is replaced only after validation succeeds.
3. If streams fail or the guide build fails, it opens/updates a single tracking issue ("Daily check failures — stream / EPG") via `tools/report_issue.py`; a later all-green run comments and closes it. Runs on 2026-12-27 ([run 52061964200](https://github.com/xeriomy/nuvio-live-tv/actions/runs/52061964200), [run 52151510267](https://github.com/xeriomy/nuvio-live-tv/actions/runs/52151510267) and [run 52170453137](https://github.com/xeriomy/nuvio-live-tv/actions/runs/52170453137)) were green and committed refreshed guides; their US runner saw region-scoped failures (issue #1). The latest run built the 56/68-channel multi-source guide (Türksat Kablo, NHK and kanya-us all succeeded from the US runner) and committed `guide.xml.gz` (`65f10d1`); its probe passed 61/68 with the same 7 region-scoped runner failures (TRT 2, TRT Spor, TRT Spor Yıldız, TRT Belgesel, Kanal 7 pinned 1080p, TV8, Al Jazeera Documentary) that pass locally. The first run's failures briefly led to 6 channels being dropped after failing 3× locally; a fresh re-probe the same day passed all 6 and they were restored (see `verification-v2.md`).

**It never auto-swaps stream URLs and never deletes channels.** CI runners run from a different network/region than you, and several feeds are territory-scoped — a runner failure is a signal to re-verify locally, not proof a channel is dead. Stream URL changes are always a human decision.

## Troubleshooting

- **A channel is dead:** streams rotate. Re-run the verifier (below) to see which entry fails, then try the alternate feed documented for that channel in the v1 research notes, or drop/replace the entry manually.
- **403 / "not available in your region":** several feeds are territory-scoped FAST/CDN streams (Amagi/Wurl/CloudFront) that worked from Türkiye at build time but may be blocked elsewhere. Show TV is the one to watch: v2 re-fetched its official live page and the embedded URL is unchanged and still accepted (see `verification-v2.md`) — if it dies, re-fetch `https://www.showtv.com.tr/canli-yayin`.
- **No guide for a channel:** expected for the 12 channels without guide entries listed above; they play without programme info.
- **Kanal 7 / Daion feeds:** the master URL is static, but variant/segment URIs carry per-request tokens the CDN generates itself — that is normal and needs no action.
- **Nuvio shows fewer channels than 68:** check for duplicate URLs (the file has none) or an old cached copy of the playlist; re-import the current `nuvio-live.m3u8` from the URL above.

## Re-verify

```bash
python3 tools/verify_playlist.py nuvio-live.m3u8                      # grammar + live probe; exit 0 = healthy
python3 tools/verify_playlist.py nuvio-live.m3u8 --offline            # grammar only
python3 tools/verify_playlist.py nuvio-live.m3u8 --offline --guide guide.xml.gz # grammar + EPG subset checks
python3 -m unittest discover -s tools -p "test_*.py"                  # unit tests (51)
```

`tools/verify_playlist.py` is stdlib-only Python: it validates M3U grammar against both fork parsers, validates XMLTV guide structure/times, and live-probes each stream (HTTP 200 master/media, max variant, 3 segments, DRM scan — `#EXT-X-KEY:METHOD=NONE` is accepted as non-DRM; any real key is a hard fail).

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
