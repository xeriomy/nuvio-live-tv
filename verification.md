# Verification — nuvio-live.m3u8

- **Final test:** 2026-12-24T13:02:02Z (UTC), Malatya, TR egress (same network as the 2026-12-23 research pass)
- **Method:** `python3 tools/verify_playlist.py nuvio-live.m3u8 --json final-test.json` — stdlib verifier: grammar check against both Enhanced fork parsers, then per-channel live probe (HTTP 200 master/media, max variant by BANDWIDTH then RESOLUTION, last 3 segments HTTP 200, `#EXT-X-KEY` scan; `METHOD=NONE` accepted, any real key = fail)
- **Grammar:** OK
- **Result:** 68/68 channels OK, exit code 0. Offline re-check: `GRAMMAR: OK` (exit 0). Spot re-probe (TRT 1, DW English, TRT World, Kanal 7, Red Bull TV) at 2026-12-24T13:02Z: all OK with identical ladders.
- **Research source:** 2026-12-23 candidate JSONs were lost from tmp before this build and reconstructed from the research sessions' recorded history (identical URLs/qualities; see report note). Every shipped URL below was nonetheless re-probed live at build time — nothing untested was shipped.

## Dropped channels

None. All 68 approved channels passed the final live probe. One transient failure occurred during iteration and cleared on retry without a URL change: **Euronews English** (cdn-euronews feed) returned 2/3 segments on the first full run (~12:57Z) and 3/3 on immediate re-probe and on the final run; the documented sofast.tv alternate was not needed. The KiKA alternate `kikahls.akamaized.net/.../livetvkika_ww/master.m3u8` returned HTTP 503 and was not used (primary `kika-live.ard-mcdn.de` passed).

Excluded by design (not in the approved 68): EBS Kids, Cinevault Westerns/Classics, TVOKids (expiring signed URL), NOW TV (expiring token), CNN Türk (403), TRT 4K (no public web stream).

## Territory-risk flags

Flags below are from the 2026-12-23 research geo notes, re-confirmed live from TR at build time. "medium" = FAST/CDN feed observed working from TR but territory-scoped (Amagi/Wurl/CloudFront/MediaTailor) or US-facing; may 403 on other networks. "high" = tokenized/stale-parameter feed that passed at build time but deserves watching (Show TV stale `st/e` pair; still accepted today — if it dies, re-fetch from the official Show TV live page). "low" = global official feed, header-free.

### News (20)

| Channel | Tested (UTC) | Status | Max res | fps | Mbps | Codecs | Segments | Risk | Notes |
|---|---|---|---|---|---|---|---|---|---|
| France 24 English | 2026-12-24T12:59:23Z | OK | media playlist | - | - | - | 3/3 | low | Media playlist (single rendition, nominal 5 Mbps). |
| DW English | 2026-12-24T12:59:24Z | OK | 1920x1080 | 50 | 6.22 | avc1.64002A,mp4a.40.2 | 3/3 | low | Media carries #EXT-X-KEY:METHOD=NONE only (not encryption). |
| Al Jazeera English | 2026-12-24T12:59:26Z | OK | 1920x1080 | 25 | 6.13 | avc1.640028,mp4a.40.2 | 3/3 | low |  |
| NHK World-Japan | 2026-12-24T12:59:29Z | OK | 1920x1080 | 29.97 | 7.00 | avc1.4d4029,mp4a.40.2 | 3/3 | low | smarttv ladder is the higher-quality one. |
| CNA | 2026-12-24T12:59:30Z | OK | 1920x1080 | 25 | 8.00 | avc1.4D4028,mp4a.40.2 | 3/3 | medium |  |
| TRT World | 2026-12-24T12:59:31Z | OK | 2560x1440 | 25 | 11.55 | avc1.640033,mp4a.40.2 | 3/3 | low |  |
| ABC News Australia | 2026-12-24T12:59:32Z | OK | 1280x720 | 25 | 4.81 | avc1.4D401F,mp4a.40.2 | 3/3 | low |  |
| ABC News Live | 2026-12-24T12:59:36Z | OK | 1920x1080 | 29.97 | 5.98 | avc1.4D4028,mp4a.40.2 | 3/3 | medium | US CMAF feed (hudson1 feed was dead). |
| CBS News 24/7 | 2026-12-24T12:59:39Z | OK | 1280x720 | 29.97 | 3.02 | avc1.4D401F,mp4a.40.2 | 3/3 | medium |  |
| NBC News NOW | 2026-12-24T12:59:41Z | OK | 1920x1080 | 30 | 5.25 | avc1.640028,mp4a.40.2 | 3/3 | medium |  |
| Sky News | 2026-12-24T12:59:43Z | OK | 1920x1080 | 30 | 5.25 | avc1.640028,mp4a.40.2 | 3/3 | medium | CloudFront host; research flagged for re-verify. |
| Euronews English | 2026-12-24T12:59:44Z | OK | 1280x720 | 25 | 4.01 | avc1.64001f,mp4a.40.2 | 3/3 | medium |  |
| Africanews English | 2026-12-24T12:59:46Z | OK | 1280x720 | 25 | 4.01 | avc1.64001f,mp4a.40.2 | 3/3 | medium |  |
| LiveNOW from FOX | 2026-12-24T12:59:47Z | OK | 1280x720 | 30 | 2.89 | avc1.64001f,mp4a.40.2 | 3/3 | medium | Amagi LG feed (Roku/Uplynk variants were real AES-128). |
| Scripps News | 2026-12-24T12:59:51Z | OK | 1920x1080 | 29.97 | 4.91 | avc1.640029,mp4a.40.2 | 3/3 | medium |  |
| Bloomberg TV | 2026-12-24T12:59:54Z | OK | 1280x720 | - | 1.20 | avc1.64001f,mp4a.40.2 | 3/3 | low |  |
| Bloomberg TV+ | 2026-12-24T12:59:56Z | OK | 1920x1080 | - | 3.00 | avc1.64002a,mp4a.40.2 | 3/3 | low |  |
| FOX Weather | 2026-12-24T13:00:01Z | OK | 1280x720 | 30 | 3.55 | avc1.42c01f,mp4a.40.2 | 3/3 | medium |  |
| Court TV | 2026-12-24T13:00:04Z | OK | 1920x1080 | 29.97 | 5.06 | avc1.640028,mp4a.40.2 | 3/3 | medium | Amagi feed (Uplynk variant was real AES-128). |
| Cheddar News | 2026-12-24T13:00:07Z | OK | 1920x1080 | 29.97 | 7.00 | avc1.64002a,mp4a.40.2 | 3/3 | low |  |

### Türkiye (18)

| Channel | Tested (UTC) | Status | Max res | fps | Mbps | Codecs | Segments | Risk | Notes |
|---|---|---|---|---|---|---|---|---|---|
| TRT 1 | 2026-12-24T13:00:13Z | OK | 2560x1440 | 50 | 11.55 | avc1.640033,mp4a.40.2 | 3/3 | low |  |
| TRT 2 | 2026-12-24T13:00:13Z | OK | 2560x1440 | 25 | 11.55 | avc1.640033,mp4a.40.2 | 3/3 | low |  |
| TRT Haber | 2026-12-24T13:00:14Z | OK | 2560x1440 | 25 | 11.55 | avc1.640032,mp4a.40.2 | 3/3 | low |  |
| TRT Spor | 2026-12-24T13:00:15Z | OK | 2560x1440 | 25 | 10.49 | avc1.640032,mp4a.40.2 | 3/3 | medium | Short (~66 s) segment window per research; İzle-API app=clean form returned empty body - not used. |
| TRT Spor Yıldız | 2026-12-24T13:00:17Z | OK | 2560x1440 | 25 | 10.49 | avc1.640032,mp4a.40.2 | 3/3 | medium |  |
| TRT Belgesel | 2026-12-24T13:00:18Z | OK | 2560x1440 | 25 | 11.55 | avc1.640032,mp4a.40.2 | 3/3 | low |  |
| TRT Çocuk | 2026-12-24T13:00:19Z | OK | 2560x1440 | 25 | 9.26 | avc1.640032,mp4a.40.2 | 3/3 | low |  |
| TRT Müzik | 2026-12-24T13:00:20Z | OK | 2560x1440 | 25 | 11.55 | avc1.640032,mp4a.40.2 | 3/3 | low |  |
| TRT Avaz | 2026-12-24T13:00:21Z | OK | 2560x1440 | 25 | 11.55 | avc1.640032,mp4a.40.2 | 3/3 | low |  |
| TRT Arabi | 2026-12-24T13:00:22Z | OK | 2560x1440 | 25 | 11.55 | avc1.640032,mp4a.40.2 | 3/3 | low |  |
| TRT Kurdî | 2026-12-24T13:00:23Z | OK | 2560x1440 | 25 | 11.55 | avc1.640032,mp4a.40.2 | 3/3 | low |  |
| NTV | 2026-12-24T13:00:24Z | OK | 1920x1080 | - | 2.20 | - | 3/3 | medium | Static player token from official page; variant URIs get per-fetch sid tokens (Daion pattern). |
| Habertürk | 2026-12-24T13:00:26Z | OK | 1920x1080 | - | 2.20 | - | 3/3 | medium |  |
| Kanal D | 2026-12-24T13:00:28Z | OK | 1920x1080 | - | 2.20 | - | 3/3 | medium |  |
| Kanal 7 | 2026-12-24T13:00:29Z | OK | 1920x1080 | - | 2.20 | - | 3/3 | medium | Task 1: official iframe player src; static app UUID, header-free probe passed twice (see kanal7.json). |
| TV8 | 2026-12-24T13:00:31Z | OK | 1920x1080 | - | 2.20 | - | 3/3 | medium |  |
| Star TV | 2026-12-24T13:00:33Z | OK | 1280x720 | - | 1.05 | - | 3/3 | medium | 720p ladder (no 1080p). |
| Show TV | 2026-12-24T13:00:35Z | OK | 1920x1080 | - | 2.20 | - | 3/3 | high | Page st/e pair is stale (e=2022-10-03) yet was accepted at research; must pass this build probe or be dropped. |

### Documentaries (6)

| Channel | Tested (UTC) | Status | Max res | fps | Mbps | Codecs | Segments | Risk | Notes |
|---|---|---|---|---|---|---|---|---|---|
| Al Jazeera Documentary | 2026-12-24T13:00:36Z | OK | 1920x1080 | 25 | 6.13 | avc1.640028,mp4a.40.2 | 3/3 | low |  |
| Bloomberg Originals | 2026-12-24T13:00:39Z | OK | 1920x1080 | - | 3.00 | avc1.640028,mp4a.40.2 | 3/3 | low |  |
| CNA Originals | 2026-12-24T13:00:41Z | OK | 1920x1080 | 29.97 | 4.72 | avc1.4d4028,mp4a.40.2 | 3/3 | medium |  |
| Documentary+ | 2026-12-24T13:00:42Z | OK | 1920x1080 | 29.97 | 4.91 | avc1.640028,mp4a.40.2 | 3/3 | medium | MediaTailor FAST host. |
| History & Warfare Now | 2026-12-24T13:00:45Z | OK | 1920x1080 | 29.97 | 4.72 | avc1.4d4028,mp4a.40.2 | 3/3 | medium |  |
| WaterBear | 2026-12-24T13:00:46Z | OK | 1920x1080 | 25 | 4.72 | avc1.4d4028,mp4a.40.2 | 3/3 | medium |  |

### Music & Ambience (13)

| Channel | Tested (UTC) | Status | Max res | fps | Mbps | Codecs | Segments | Risk | Notes |
|---|---|---|---|---|---|---|---|---|---|
| Stingray Classica | 2026-12-24T13:00:47Z | OK | 1920x1080 | 29.97 | 5.71 | avc1.640028,mp4a.40.2 | 3/3 | medium | Samsung TV Plus / Stingray FAST. |
| CMusic | 2026-12-24T13:00:50Z | OK | 1920x1080 | 29.97 | 5.71 | avc1.640028,mp4a.40.2 | 3/3 | medium | Samsung TV Plus / Stingray FAST. |
| DJAZZ | 2026-12-24T13:01:00Z | OK | 1920x1080 | 29.97 | 5.71 | avc1.640028,mp4a.40.2 | 3/3 | medium | Samsung TV Plus / Stingray FAST. |
| Everything 80s | 2026-12-24T13:01:01Z | OK | 1920x1080 | 29.97 | 1.79 | avc1.640028,mp4a.40.2 | 3/3 | medium | Samsung TV Plus / Stingray FAST. |
| Hit List | 2026-12-24T13:01:04Z | OK | 1920x1080 | 29.97 | 1.79 | avc1.640028,mp4a.40.2 | 3/3 | medium | Samsung TV Plus / Stingray FAST. |
| Nothin' But 90s | 2026-12-24T13:01:06Z | OK | 1920x1080 | 29.97 | 1.79 | avc1.640028,mp4a.40.2 | 3/3 | medium | Samsung TV Plus / Stingray FAST. |
| Soul Storm | 2026-12-24T13:01:09Z | OK | 1920x1080 | 29.97 | 1.79 | avc1.640028,mp4a.40.2 | 3/3 | medium | Samsung TV Plus / Stingray FAST. |
| Your Country | 2026-12-24T13:01:11Z | OK | 1920x1080 | 29.97 | 1.79 | avc1.640028,mp4a.40.2 | 3/3 | medium | Samsung TV Plus / Stingray FAST. |
| Today's K-Pop | 2026-12-24T13:01:13Z | OK | 1920x1080 | 29.97 | 1.79 | avc1.640028,mp4a.40.2 | 3/3 | medium | Samsung TV Plus / Stingray FAST. |
| Naturescape | 2026-12-24T13:01:16Z | OK | 1920x1080 | 29.97 | 5.71 | avc1.640028,mp4a.40.2 | 3/3 | medium | Ambience. |
| ZenLIFE | 2026-12-24T13:01:19Z | OK | 1920x1080 | 29.97 | 5.71 | avc1.640028,mp4a.40.2 | 3/3 | medium | Ambience. |
| 4 Fun TV | 2026-12-24T13:01:21Z | OK | 1920x1080 | 25 | 3.60 | - | 3/3 | low |  |
| Qmusic TV | 2026-12-24T13:01:34Z | OK | 1280x720 | 25 | 5.76 | avc1.64001f,mp4a.40.2 | 3/3 | low |  |

### Science & Nature (3)

| Channel | Tested (UTC) | Status | Max res | fps | Mbps | Codecs | Segments | Risk | Notes |
|---|---|---|---|---|---|---|---|---|---|
| WildEarth | 2026-12-24T13:01:37Z | OK | 1920x1080 | 29.97 | 4.72 | avc1.4d4028,mp4a.40.2 | 3/3 | medium |  |
| InWonder | 2026-12-24T13:01:38Z | OK | 1920x1080 | 25 | 6.33 | avc1.4d4028,mp4a.40.2 | 3/3 | medium |  |
| Wonder | 2026-12-24T13:01:39Z | OK | 1280x720 | 25 | 3.33 | avc1.64101f,mp4a.40.2 | 3/3 | medium |  |

### Entertainment (4)

| Channel | Tested (UTC) | Status | Max res | fps | Mbps | Codecs | Segments | Risk | Notes |
|---|---|---|---|---|---|---|---|---|---|
| FilmRise Westerns | 2026-12-24T13:01:41Z | OK | 1280x720 | - | 5.00 | avc1.64001f,mp4a.40.2 | 3/3 | medium |  |
| FilmRise Classic TV | 2026-12-24T13:01:43Z | OK | 1280x720 | - | 5.00 | avc1.64001f,mp4a.40.2 | 3/3 | medium |  |
| Antiques Road Trip | 2026-12-24T13:01:45Z | OK | 1920x1080 | 29.97 | 6.05 | avc1.640028,mp4a.40.2 | 3/3 | medium |  |
| Antiques Roadshow UK | 2026-12-24T13:01:46Z | OK | 1280x720 | - | 3.07 | avc1.4d0029,mp4a.40.2 | 3/3 | medium | Media carries #EXT-X-KEY:METHOD=NONE only. |

### Sports & Outdoors (2)

| Channel | Tested (UTC) | Status | Max res | fps | Mbps | Codecs | Segments | Risk | Notes |
|---|---|---|---|---|---|---|---|---|---|
| Red Bull TV | 2026-12-24T13:01:48Z | OK | 1920x1080 | 29.97 | 6.74 | avc1.640028,mp4a.40.2 | 3/3 | medium | CloudFront FAST (rbmn-live master variants 404 - not used). |
| Outside TV | 2026-12-24T13:01:49Z | OK | 1920x1080 | 29.97 | 6.05 | avc1.641028,mp4a.40.2 | 3/3 | medium |  |

### Kids & Family (2)

| Channel | Tested (UTC) | Status | Max res | fps | Mbps | Codecs | Segments | Risk | Notes |
|---|---|---|---|---|---|---|---|---|---|
| KiKA | 2026-12-24T13:01:51Z | OK | 1920x1080 | 25 | 6.12 | avc1.640028,mp4a.40.2 | 3/3 | medium | Worldwide feed; some programmes may be DE-only per KiKA FAQ. |
| 4 Fun Kids | 2026-12-24T13:01:52Z | OK | 1920x1080 | 25 | 3.60 | - | 3/3 | low |  |

## Quality summary

- **Best feeds overall:** TRT family + TRT World — 2560×1440, TRT 1 at 50 fps, up to 11.55 Mbps (11 TRT channels + TRT World).
- **Best international:** DW English 1080p50 @ 6.22 Mbps; CNA 1080p @ 8.00 Mbps; NHK World-Japan (smarttv) 1080p29.97 @ 7.00 Mbps; Cheddar News 1080p @ 7.00 Mbps.
- **1440p channels (12):** TRT 1 (50 fps), TRT 2, TRT Haber, TRT Spor, TRT Spor Yıldız, TRT Belgesel, TRT Çocuk, TRT Müzik, TRT Avaz, TRT Arabi, TRT Kurdî, TRT World.
- **1080p channels:** 42. **720p channels:** 13 (ABC News Australia, CBS News 24/7, Euronews/Africanews English, LiveNOW from FOX, Bloomberg TV, FOX Weather, Star TV, Qmusic TV, Wonder, FilmRise Westerns/Classic TV, Antiques Roadshow UK). **Media-playlist (single rendition):** France 24 English.
- **Daion private feeds (NTV, Habertürk, Kanal D, Kanal 7, TV8, Show TV, Star TV)** and TRT Spor pairs use static page app/tokens; variant/segment URIs carry per-fetch `sid` tokens generated by the CDN — the shipped master URLs are static. Show TV is the one to watch (stale page pair).

## Kanal 7 evidence

Official page `https://www.kanal7.com/canli-izle` embeds `canli-yayin-iframe.php`; its `daionPlayer()` (geo-checked for TR/blank) sets `https://kanal7.daioncdn.net/kanal7/kanal7.m3u8?app=f99587ad-1637-494d-8255-da35b09d17a1&ce=3`. Probed header-free: master 200, ladder 1920×1080@2.20M / 1280×720 / 854×480 / 640×360, 3/3 segments 200, no EXT-X-KEY (twice, plus final run and 13:02Z spot-check). The iframe fallback `live.kanal7.com/...` is unreachable from this device (no route to host) and was not used. Full record: `kanal7.json` (tmp).

## How to re-verify

```bash
python3 tools/verify_playlist.py nuvio-live.m3u8            # grammar + live probe (exit 0 = healthy)
python3 tools/verify_playlist.py nuvio-live.m3u8 --offline  # grammar only
python3 tools/test_verify_playlist.py                       # verifier unit tests
```
