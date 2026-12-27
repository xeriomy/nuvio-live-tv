# Verification v2 — nuvio-live.m3u8

- **Final test:** 2026-12-24T20:57:05Z–21:01:29Z (UTC), Malatya, TR egress
- **Method:** `python3 tools/verify_playlist.py nuvio-live.m3u8 --json v2-probe-final.json` — stdlib verifier: grammar check against both Enhanced fork parsers (now allowing `#EXTM3U url-tvg="…"` and `tvg-logo`), then per-channel live probe (HTTP 200 master/media, max variant by BANDWIDTH then RESOLUTION, last 3 segments HTTP 200, `#EXT-X-KEY` scan; `METHOD=NONE` accepted, any real key = fail). One automatic retry is allowed for transient connection resets / segment failures only.
- **Grammar:** OK
- **Result:** 68/68 channels OK, exit code 0. An earlier full run at 20:49Z had one transient failure — Sky News (`Connection reset by peer`); 3 immediate re-probes passed (1080p30, 5.25 Mbps, 3/3 segments) and the final run passed first-try, so no URL change was made.
- **Guide:** `tools/verify_playlist.py nuvio-live.m3u8 --guide guide.xml.gz` → OK (36 channels, 1422 programmes, 57163 bytes gz / 386640 bytes xml). See "EPG" below.
- **Logos:** 65/68 channels ship a live-verified `tvg-logo` (see "Logos" below).

## Dropped channels

None. All 68 channels passed the final live probe; no stream URL was changed in v2 except none — every shipped URL is the v1 URL, re-probed live. No silent swaps were made.

## Fragile-feed outcomes (checked 2026-12-24)

### Show TV — kept, no change needed

- Re-fetched the official live page `https://www.showtv.com.tr/canli-yayin` (HTTP 200): it still embeds exactly the shipped URL `https://ciner.daioncdn.net/showtv/showtv.m3u8?ce=3&app=4bc856ef-…&st=RBzhSuGauna0OGld-DJUVA&e=1664766175&tv=1`. No fresher parameter set exists.
- Probed 3× on 2026-12-24 (plus once in the final run): every time HTTP 200 master, ladder 1920×1080@2.20M / 1280×720 / 854×480 / 640×360, 3/3 segments, no `#EXT-X-KEY`. Stripped-parameter forms (`&st/&e` removed) also probe OK, so the stale-looking 2022 expiry is ignored by the CDN. **Kept as-is; risk remains "high" only in the sense that a future CDN change could break it — if it dies, re-fetch from the official page.**

### FOX Weather — kept 720p feed; official alternate rejected

- Shipped feed `https://247wlive.foxweather.com/stream/index.m3u8`: HTTP 200, **1280×720@30, 3.55 Mbps**, 3/3 segments, no DRM. Kept.
- Official live page `https://www.foxweather.com/live` embeds an Uplynk master (`content.uplynk.com/db88cebb80ea46269a1b2691871f3660.m3u8?rays=g`): its only rendition is 1056×594@30 @1.70 Mbps **with a real `#EXT-X-KEY:METHOD=AES-128`** — rejected (real DRM). `api3.fox.com/v2.0/screens/foxweather-live` returned HTTP 504. No official static 1080p-clean feed was found, so no swap.

### Star TV — kept (no 1080p official feed exists)

- Production app UUID `a20ac41e-…` (shipped) and the Puhutv alternate `1740db13-…` were both re-probed 2026-12-24: identical ladders, max **1280×720 @1.05 Mbps**, 3/3 segments, no DRM. The official player config (same player-live build as NTV) offers no 1080p variant. **Kept; no swap.** Future improvement requires Dogus published a higher rendition — nothing to do today.

## EPG (guide.xml.gz)

- Upstream: Broadcast Atlas `https://broadcastatlas.com/guide.xml.gz` (iptv-org CC0 channel data), 717 channels / 27679 programmes at build time.
- Subset built by `tools/build_guide.py` (stdlib): match by playlist `tvg-id` first, then exact display-name (named `*.ca@SD` ids preferred over UUID duplicates). Romanian `KanalD.ro@SD` is hard-excluded from ever matching our Turkish Kanal D.
- **Coverage: 36/68 channels, 1422 programmes.** The 36 use the guide ID as `tvg-id` in the v2 playlist (so Nuvio can match guide ↔ channel): France 24 English, DW English, Al Jazeera English, NHK World-Japan, CNA, ABC News Australia, ABC News Live, CBS News 24/7, NBC News NOW, Sky News, Euronews English, LiveNOW from FOX, Scripps News, Bloomberg TV, Bloomberg TV+, FOX Weather, Court TV, Cheddar News, TRT Haber, Bloomberg Originals, Documentary+, WaterBear, Stingray Classica, DJAZZ, Hit List, Nothin' But 90s, Soul Storm, Today's K-Pop, Naturescape, WildEarth, InWonder, Wonder, Antiques Road Trip, Antiques Roadshow UK, Red Bull TV, Outside TV.
- **Unmatched (32, keep legacy slug tvg-ids, still play, no guide):** TRT World, Africanews English, TRT 1, TRT 2, TRT Spor, TRT Spor Yıldız, TRT Belgesel, TRT Çocuk, TRT Müzik, TRT Avaz, TRT Arabi, TRT Kurdî, NTV, Habertürk, Kanal D, Kanal 7, TV8, Star TV, Show TV, Al Jazeera Documentary, CNA Originals, History & Warfare Now, CMusic, Everything 80s, Your Country, ZenLIFE, 4 Fun TV, Qmusic TV, FilmRise Westerns, FilmRise Classic TV, KiKA, 4 Fun Kids. (Mostly Turkish Daion/TRT channels and a few FAST channels that Broadcast Atlas does not carry.)
- Output is deterministic (`gzip mtime=0`); a daily workflow refreshes it (see README) and commits only `guide.xml.gz` changes.
- Validated by `--guide` mode: XML parses, subset ids ⊆ playlist tvg-ids, every programme channel exists, sizes sane.

## Logos (tvg-logo)

- Mapping: `tools/logos.json` (65/68). Every URL was fetched live 2026-12-24: HTTP 200, `image/*` content-type, PNG magic bytes, non-trivial size; a 12-logo visual spot-check confirmed the artwork matches the channel (France 24 English, ALJAZEERA, NHK WORLD JAPAN, NBC NEWS NOW, INWONDER, FOX WEATHER, Bloomberg Television, CNA, FILMRISE CLASSIC TV …). Wikimedia 429s on first pass cleared on retry with a descriptive UA.
- **Without logo (3, ship no `tvg-logo` rather than a broken URL):** Bloomberg TV+ (iptv-org host `jiotvimages.cdn.jio.com` does not resolve), History & Warfare Now (no usable public logo found), Your Country (no logo found; Stingray product pages 404 for it). Two additional white-on-transparent risks were swapped for visible variants: ZenLIFE (official `stingray.com` PNG instead of the white SVG) and FilmRise Classic TV was accepted after visual check.
- Sources: iptv-org database logo list (CC0/community) and broadcaster sites where noted per-entry in `tools/logos.json`.

## Quality summary

- **Result:** 68/68 OK. Resolutions: 2560×1440 ×12, 1920×1080 ×42, 1280×720 ×13, media playlist (single rendition) ×1 (France 24 English).
- **Top bandwidths:** TRT World 2560x1440 11.55 Mbps; TRT 1 2560x1440 11.55 Mbps; TRT 2 2560x1440 11.55 Mbps; TRT Haber 2560x1440 11.55 Mbps; TRT Belgesel 2560x1440 11.55 Mbps.
- Speeds for every channel are in the table below (Mbps = max-variant BANDWIDTH).

### News (20)

| Channel | Status | Max res | fps | Mbps | Segments | Logo | EPG id |
|---|---|---|---|---|---|---|---|
| France 24 English | OK | media playlist | - | - | 3/3 | yes | France24.fr@English |
| DW English | OK | 1920x1080 | 50.0 | 6.22 | 3/3 | yes | DW.de@English |
| Al Jazeera English | OK | 1920x1080 | 25.0 | 6.13 | 3/3 | yes | AlJazeera.qa@English |
| NHK World-Japan | OK | 1920x1080 | 29.97 | 7.00 | 3/3 | yes | NHKWorldJapan.jp@SD |
| CNA | OK | 1920x1080 | 25.0 | 8.00 | 3/3 | yes | CNA.sg@SD |
| TRT World | OK | 2560x1440 | 25.0 | 11.55 | 3/3 | yes | trt-world |
| ABC News Australia | OK | 1280x720 | 25.0 | 4.81 | 3/3 | yes | ABCNews.au@Sydney |
| ABC News Live | OK | 1920x1080 | 29.97 | 5.98 | 3/3 | yes | ABCNewsLive.us@SD |
| CBS News 24/7 | OK | 1280x720 | 29.97 | 3.02 | 3/3 | yes | CBSNews247.us@SD |
| NBC News NOW | OK | 1920x1080 | 30.0 | 5.25 | 3/3 | yes | NBCNewsNOW.us@SD |
| Sky News | OK | 1920x1080 | 30.0 | 5.25 | 3/3 | yes | SkyNews.ie@SD |
| Euronews English | OK | 1280x720 | 25.0 | 4.01 | 3/3 | yes | EuronewsEnglish.fr@SD |
| Africanews English | OK | 1280x720 | 25.0 | 4.01 | 3/3 | yes | africanews-english |
| LiveNOW from FOX | OK | 1280x720 | 30.0 | 2.89 | 3/3 | yes | LiveNOWfromFOX.us@SD |
| Scripps News | OK | 1920x1080 | 29.97 | 4.91 | 3/3 | yes | ScrippsNews.us@SD |
| Bloomberg TV | OK | 1280x720 | - | 1.20 | 3/3 | yes | BloombergTV.us@US |
| Bloomberg TV+ | OK | 1920x1080 | - | 3.00 | 3/3 | no | BloombergTV.us@Plus |
| FOX Weather | OK | 1280x720 | 30.0 | 3.55 | 3/3 | yes | FoxWeather.us@SD |
| Court TV | OK | 1920x1080 | 29.97 | 5.06 | 3/3 | yes | CourtTV.us@SD |
| Cheddar News | OK | 1920x1080 | 29.97 | 7.00 | 3/3 | yes | CheddarNews.us@SD |

### Türkiye (18)

| Channel | Status | Max res | fps | Mbps | Segments | Logo | EPG id |
|---|---|---|---|---|---|---|---|
| TRT 1 | OK | 2560x1440 | 50.0 | 11.55 | 3/3 | yes | trt1 |
| TRT 2 | OK | 2560x1440 | 25.0 | 11.55 | 3/3 | yes | trt2 |
| TRT Haber | OK | 2560x1440 | 25.0 | 11.55 | 3/3 | yes | TRTHaber.tr@SD |
| TRT Spor | OK | 2560x1440 | 25.0 | 10.49 | 3/3 | yes | trt-spor |
| TRT Spor Yıldız | OK | 2560x1440 | 25.0 | 10.49 | 3/3 | yes | trt-spor-yildiz |
| TRT Belgesel | OK | 2560x1440 | 25.0 | 11.55 | 3/3 | yes | trt-belgesel |
| TRT Çocuk | OK | 2560x1440 | 25.0 | 9.26 | 3/3 | yes | trt-cocuk |
| TRT Müzik | OK | 2560x1440 | 25.0 | 11.55 | 3/3 | yes | trt-muzik |
| TRT Avaz | OK | 2560x1440 | 25.0 | 11.55 | 3/3 | yes | trt-avaz |
| TRT Arabi | OK | 2560x1440 | 25.0 | 11.55 | 3/3 | yes | trt-arabi |
| TRT Kurdî | OK | 2560x1440 | 25.0 | 11.55 | 3/3 | yes | trt-kurdi |
| NTV | OK | 1920x1080 | - | 2.20 | 3/3 | yes | ntv |
| Habertürk | OK | 1920x1080 | - | 2.20 | 3/3 | yes | haberturk |
| Kanal D | OK | 1920x1080 | - | 2.20 | 3/3 | yes | kanal-d |
| Kanal 7 | OK | 1920x1080 | - | 2.20 | 3/3 | yes | kanal-7 |
| TV8 | OK | 1920x1080 | - | 2.20 | 3/3 | yes | tv8 |
| Star TV | OK | 1280x720 | - | 1.05 | 3/3 | yes | star-tv |
| Show TV | OK | 1920x1080 | - | 2.20 | 3/3 | yes | show-tv |

### Documentaries (6)

| Channel | Status | Max res | fps | Mbps | Segments | Logo | EPG id |
|---|---|---|---|---|---|---|---|
| Al Jazeera Documentary | OK | 1920x1080 | 25.0 | 6.13 | 3/3 | yes | al-jazeera-documentary |
| Bloomberg Originals | OK | 1920x1080 | - | 3.00 | 3/3 | yes | BloombergOriginals.us@SD |
| CNA Originals | OK | 1920x1080 | 29.97 | 4.72 | 3/3 | yes | cna-originals |
| Documentary+ | OK | 1920x1080 | 29.97 | 4.91 | 3/3 | yes | DocumentaryPlus.us@US |
| History & Warfare Now | OK | 1920x1080 | 29.97 | 4.72 | 3/3 | no | history-and-warfare-now |
| WaterBear | OK | 1920x1080 | 25.0 | 4.72 | 3/3 | yes | WaterBear.ch@SD |

### Music & Ambience (13)

| Channel | Status | Max res | fps | Mbps | Segments | Logo | EPG id |
|---|---|---|---|---|---|---|---|
| Stingray Classica | OK | 1920x1080 | 29.97 | 5.71 | 3/3 | yes | StingrayClassica.ca@SD |
| CMusic | OK | 1920x1080 | 29.97 | 5.71 | 3/3 | yes | stingray-cmusic |
| DJAZZ | OK | 1920x1080 | 29.97 | 5.71 | 3/3 | yes | StingrayDJAZZ.ca@SD |
| Everything 80s | OK | 1920x1080 | 29.97 | 1.79 | 3/3 | yes | stingray-everything-80s |
| Hit List | OK | 1920x1080 | 29.97 | 1.79 | 3/3 | yes | StingrayHitList.ca@SD |
| Nothin' But 90s | OK | 1920x1080 | 29.97 | 1.79 | 3/3 | yes | StingrayNothinBut90s.ca@SD |
| Soul Storm | OK | 1920x1080 | 29.97 | 1.79 | 3/3 | yes | StingraySoulStorm.ca@SD |
| Your Country | OK | 1920x1080 | 29.97 | 1.79 | 3/3 | no | stingray-your-country |
| Today's K-Pop | OK | 1920x1080 | 29.97 | 1.79 | 3/3 | yes | StingrayTodaysKPop.ca@SD |
| Naturescape | OK | 1920x1080 | 29.97 | 5.71 | 3/3 | yes | StingrayNaturescape.ca@SD |
| ZenLIFE | OK | 1920x1080 | 29.97 | 5.71 | 3/3 | yes | stingray-zenlife |
| 4 Fun TV | OK | 1920x1080 | 25.0 | 3.60 | 3/3 | yes | 4-fun-tv |
| Qmusic TV | OK | 1280x720 | 25.0 | 5.76 | 3/3 | yes | qmusic-tv |

### Science & Nature (3)

| Channel | Status | Max res | fps | Mbps | Segments | Logo | EPG id |
|---|---|---|---|---|---|---|---|
| WildEarth | OK | 1920x1080 | 29.97 | 4.72 | 3/3 | yes | WildEarth.za@SD |
| InWonder | OK | 1920x1080 | 25.0 | 6.33 | 3/3 | yes | InWonder.nl@SD |
| Wonder | OK | 1280x720 | 25.0 | 3.33 | 3/3 | yes | Wonder.uk@SD |

### Entertainment (4)

| Channel | Status | Max res | fps | Mbps | Segments | Logo | EPG id |
|---|---|---|---|---|---|---|---|
| FilmRise Westerns | OK | 1280x720 | - | 5.00 | 3/3 | yes | filmrise-westerns |
| FilmRise Classic TV | OK | 1280x720 | - | 5.00 | 3/3 | yes | filmrise-classic-tv |
| Antiques Road Trip | OK | 1920x1080 | 29.97 | 6.05 | 3/3 | yes | AntiquesRoadTrip.us@SD |
| Antiques Roadshow UK | OK | 1280x720 | - | 3.07 | 3/3 | yes | AntiquesRoadshowUK.us@SD |

### Sports & Outdoors (2)

| Channel | Status | Max res | fps | Mbps | Segments | Logo | EPG id |
|---|---|---|---|---|---|---|---|
| Red Bull TV | OK | 1920x1080 | 29.97 | 6.74 | 3/3 | yes | RedBullTV.at@US |
| Outside TV | OK | 1920x1080 | 29.97 | 6.05 | 3/3 | yes | OutsideTV.us@SD |

### Kids & Family (2)

| Channel | Status | Max res | fps | Mbps | Segments | Logo | EPG id |
|---|---|---|---|---|---|---|---|
| KiKA | OK | 1920x1080 | 25.0 | 6.12 | 3/3 | yes | kika |
| 4 Fun Kids | OK | 1920x1080 | 25.0 | 3.60 | 3/3 | yes | 4-fun-kids |

## How to re-verify

```bash
python3 tools/verify_playlist.py nuvio-live.m3u8                    # grammar + live probe (exit 0 = healthy)
python3 tools/verify_playlist.py nuvio-live.m3u8 --offline          # grammar only
python3 tools/verify_playlist.py nuvio-live.m3u8 --guide guide.xml.gz  # grammar + EPG subset checks
python3 -m unittest discover -s tools -p "test_*.py"                # unit tests (35)
```
