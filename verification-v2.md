# Verification v2 — nuvio-live.m3u8

## Quality pinning — all 29 channels (2026-12-29)

User request: **"لازم نثبت الجودة بكل القنوات لاعلى شيء"** (pin/lock every channel to the highest possible quality so Nuvio/ExoPlayer ABR cannot pick a lower rendition, as done earlier for Kanal 7).

### Result

- **29/29 channels pinned to a single-rendition media playlist; 0 kept on master.** Kanal 7 was already pinned on 2026-12-27 and is unchanged; the other **28** channels were converted from master to their highest rendition.
- Resolutions: **2560×1440 ×12** (TRT World + all 11 other TRT channels), **1920×1080 ×15**, **1280×720 ×2** (Star TV, Wonder — official 720p ceilings). No channel was left on master because every channel had a durable static/token-free variant form.
- Low-bitrate official feeds kept at their official bitrate: **Kanal 7, NTV, Habertürk, Kanal D, TV8, Show TV** are 1080p @ **2.20 Mbps** (variant BANDWIDTH; 2.00 Mbps average); **Star TV** is 720p @ **1.05 Mbps** (official ladder has no 1080p rung). Star TV and Wonder are 720p-max official.

### How the rendition was chosen and tested

- Fetched all 29 current URLs (`2026-12-28T22:21Z–22:22Z` UTC, 2026-12-29 Europe/Istanbul) and saved raw playlists + parsed inventories in `/data/data/com.termux/files/usr/tmp/opencode/pin-quality/`. 28 were masters; Kanal 7 was already a media playlist.
- Selection rule: **max pixel area first, then max bandwidth**. In all 28 ladders the highest-resolution rung was also the highest-bandwidth rung (no lower-res/higher-bitrate conflict).
- **Durability rule:** a variant was pinned only after removing every per-session or expiring-looking parameter (`sid`, NTV `token`, Show TV stale `st`/`e`/`tv`, per-session app UUIDs where the master's static app works). Of the 28 newly pinned channels, 20 use clean static variant paths with no query at all and 8 (TRT Spor, TRT Spor Yıldız, NTV, Habertürk, Kanal D, TV8, Star TV, Show TV) use the variant path plus only the master's static query params; Kanal 7 (already pinned) uses static `app`+`ce=3`. No token was invented or hijacked, and no session `sid` is shipped. Kanal 7's static `app`+`ce=3` form is untouched.
- Each chosen URL was fetched as a **media playlist** (not a master), 3× with `probe_stream`: **29/29 all-OK** (HTTP 200, 3/3 segments every try, no `#EXT-X-KEY`/DRM, `is_master=false` all tries). A delayed re-probe **~2.5–3.5 min later** (`22:27:15Z–22:28:49Z`) also passed **29/29 × 3 tries** — the static forms show no sign of session/expiry rotation.
- `ffprobe` on every final URL measured width/height/fps matching the selected top variant exactly (table below); all are H.264. Raw results: `inventory.json`/`inventory.txt`, `query-candidates.json`, `chosen.json`, `chosen-probe-initial.json`, `chosen-probe-delayed.json`.

### Per-channel table (29/29)

| Channel | Pinned URL/rendition or kept-master reason | Shipped URL | Measured quality (ffprobe) · source BANDWIDTH |
|---|---|---|---|
| Al Jazeera English | Pinned 1080p; clean static path, no query/token | `https://live-hls-apps-aje-fa.getaj.net/AJE/01.m3u8` | 1920×1080 @ 25 fps, h264 · 6.13 Mbps (avg 4.79 Mbps) |
| TRT World | Pinned 1440p; clean static path, no query/token | `https://tv-trtworld.medya.trt.com.tr/master_1440.m3u8` | 2560×1440 @ 25 fps, h264 · 11.55 Mbps (avg 11.11 Mbps) |
| NBC News NOW | Pinned 1080p30; clean static path, no query/token | `https://xumo-drct-nbcnn-ir8ze.fast.nbcuni.com/live/master_5.m3u8` | 1920×1080 @ 30 fps, h264 · 5.25 Mbps (avg 5.06 Mbps) |
| Sky News | Pinned 1080p30; clean static path, no query/token | `https://d25w9q07b2mtmw.cloudfront.net/live/master_5.m3u8` | 1920×1080 @ 30 fps, h264 · 5.25 Mbps (avg 5.06 Mbps) |
| TRT 1 | Pinned 1440p50; clean static path, no query/token | `https://tv-trt1.medya.trt.com.tr/master_1440.m3u8` | 2560×1440 @ 50 fps, h264 · 11.55 Mbps (avg 11.11 Mbps) |
| TRT 2 | Pinned 1440p; clean static path, no query/token | `https://tv-trt2.medya.trt.com.tr/master_1440.m3u8` | 2560×1440 @ 25 fps, h264 · 11.55 Mbps (avg 11.11 Mbps) |
| TRT Haber | Pinned 1440p; clean static path, no query/token | `https://tv-trthaber.medya.trt.com.tr/master_1440.m3u8` | 2560×1440 @ 25 fps, h264 · 11.55 Mbps (avg 11.11 Mbps) |
| TRT Spor | Pinned 1440p; variant sid/app UUID/ce=2 stripped; master static `app=web&platform=trtspor` | `https://trt.daioncdn.net/trtspor/master_1440p.m3u8?app=web&platform=trtspor` | 2560×1440 @ 25 fps, h264 · 10.49 Mbps (avg 10.49 Mbps) |
| TRT Spor Yıldız | Pinned 1440p; same static rule as TRT Spor (no sid) | `https://trt.daioncdn.net/trtspor-yildiz/master_1440p.m3u8?app=web&platform=trtspor` | 2560×1440 @ 25 fps, h264 · 10.49 Mbps (avg 10.49 Mbps) |
| TRT Belgesel | Pinned 1440p; clean static path, no query/token | `https://tv-trtbelgesel.medya.trt.com.tr/master_1440.m3u8` | 2560×1440 @ 25 fps, h264 · 11.55 Mbps (avg 11.11 Mbps) |
| TRT Çocuk | Pinned 1440p; clean static path, no query/token | `https://tv-trtcocuk.medya.trt.com.tr/master_1440.m3u8` | 2560×1440 @ 25 fps, h264 · 9.26 Mbps (avg 8.91 Mbps) |
| TRT Müzik | Pinned 1440p; clean static path, no query/token | `https://tv-trtmuzik.medya.trt.com.tr/master_1440.m3u8` | 2560×1440 @ 25 fps, h264 · 11.55 Mbps (avg 11.11 Mbps) |
| TRT Avaz | Pinned 1440p; clean static path, no query/token | `https://tv-trtavaz.medya.trt.com.tr/master_1440.m3u8` | 2560×1440 @ 25 fps, h264 · 11.55 Mbps (avg 11.11 Mbps) |
| TRT Arabi | Pinned 1440p; clean static path, no query/token | `https://tv-trtarabi.medya.trt.com.tr/master_1440.m3u8` | 2560×1440 @ 25 fps, h264 · 11.55 Mbps (avg 11.11 Mbps) |
| TRT Kurdî | Pinned 1440p; clean static path, no query/token | `https://tv-trtkurdi.medya.trt.com.tr/master_1440.m3u8` | 2560×1440 @ 25 fps, h264 · 11.55 Mbps (avg 11.11 Mbps) |
| NTV | Pinned 1080p; master token dropped; token-free static `?ce=3` works | `https://dogus.daioncdn.net/ntv/ntv_1080p.m3u8?ce=3` | 1920×1080 @ 25 fps, h264 · 2.20 Mbps (avg 2.00 Mbps) |
| Habertürk | Pinned 1080p; session `sid` stripped; master static `app`+`ce=3` | `https://ciner.daioncdn.net/haberturktv/haberturktv_1080p.m3u8?app=c98ab0b0-50cc-495b-bb37-778e91f5ff5b&ce=3` | 1920×1080 @ 25 fps, h264 · 2.20 Mbps (avg 2.00 Mbps) |
| Kanal D | Pinned 1080p; session `sid` + variant alternate app UUID stripped; master static `app=kanald_web&ce=3` | `https://demiroren.daioncdn.net/kanald/kanald_1080p.m3u8?app=kanald_web&ce=3` | 1920×1080 @ 25 fps, h264 · 2.20 Mbps (avg 2.00 Mbps) |
| Kanal 7 | Pinned 1080p (existing 2026-12-27 fix, unchanged); static `app`+`ce=3` | `https://kanal7.daioncdn.net/kanal7/kanal7_1080p.m3u8?app=f99587ad-1637-494d-8255-da35b09d17a1&ce=3` | 1920×1080 @ 25 fps, h264 · 2.20 Mbps (existing 1080p feed; media playlist has no BANDWIDTH tag) |
| TV8 | Pinned 1080p; session `sid` stripped; master static `app`+`ce=3` | `https://tv8.daioncdn.net/tv8/tv8_1080p.m3u8?app=7ddc255a-ef47-4e81-ab14-c0e5f2949788&ce=3` | 1920×1080 @ 25 fps, h264 · 2.20 Mbps (avg 2.00 Mbps) |
| Star TV | Pinned 720p — official ceiling (no 1080p rung); session `sid` stripped | `https://dogus.daioncdn.net/startv/startv_720p.m3u8?ce=3&app=a20ac41e-bdc3-4aa1-934d-26b484480ac9` | 1280×720 @ 25 fps, h264 · 1.05 Mbps (avg 0.95 Mbps) |
| Show TV | Pinned 1080p; session `sid` + stale `st`/`e`/`tv` stripped; static `app`+`ce=3` works | `https://ciner.daioncdn.net/showtv/showtv_1080p.m3u8?app=4bc856ef-4c68-4a94-bc87-37dfaaa66558&ce=3` | 1920×1080 @ 25 fps, h264 · 2.20 Mbps (avg 2.00 Mbps) |
| Al Jazeera Documentary | Pinned 1080p; clean static path, no query/token | `https://live-hls-apps-ajd-fa.getaj.net/AJD/01.m3u8` | 1920×1080 @ 25 fps, h264 · 6.13 Mbps (avg 4.79 Mbps) |
| WildEarth | Pinned 1080p; clean static path, no query/token | `https://dqga3jatxofgx.cloudfront.net/WildEarth1080.m3u8` | 1920×1080 @ 29.97 fps, h264 · 4.72 Mbps (avg 4.54 Mbps) |
| InWonder | Pinned 1080p; clean static path, no query/token | `https://amg00861-amg00861c9-stirr-us-8243.playouts.now.amagi.tv/1080p-en/index.m3u8` | 1920×1080 @ 25 fps, h264 · 6.33 Mbps (avg 4.87 Mbps) |
| Wonder | Pinned 720p — official ceiling (ladder is only 720p/480p/360p) | `https://wonder-samsung-uk.amagi.tv/720p-vtt/index.m3u8` | 1280×720 @ 25 fps, h264 · 3.33 Mbps (avg 2.56 Mbps) |
| Red Bull TV | Pinned 1080p; clean static path, no query/token | `https://d1hlbgn3fph0cz.cloudfront.net/playlist_1920x1080.m3u8` | 1920×1080 @ 29.97 fps, h264 · 6.74 Mbps (avg 6.49 Mbps) |
| KiKA | Pinned 1080p; clean static path, no query/token | `https://kikahls.akamaized.net/hls/live/2022690/livetvkika_ww/master-1080p-5000.m3u8` | 1920×1080 @ 25 fps, h264 · 6.12 Mbps (avg 5.64 Mbps) |
| 4 Fun Kids | Pinned 1080p; clean static path, no query/token | `https://stream.4fun.tv:8889/hd/kids_hd_high.m3u8` | 1920×1080 @ 25 fps, h264 · 3.60 Mbps (avg 2.40 Mbps) |

### Final live probe and tests

- **Full playlist probe:** `python3 tools/verify_playlist.py nuvio-live.m3u8 --json pin-probe.json` at `2026-12-28T22:28:58Z–22:29:53Z` → **GRAMMAR: OK, 29/29 channels OK, exit code 0**, every channel HTTP 200 and 3/3 segments, no DRM. All 29 are media playlists, so the verifier prints `media` for resolution/bitrate; actual resolution/fps was measured with ffprobe above. Log: `pin-probe.log`. Two slow-but-successful fetches observed (Star TV in the final run; Habertürk/Show TV in the delayed probe) with no failed segment.
- **Guide unaffected by pinning:** `python3 tools/verify_playlist.py --offline --guide guide.xml.gz nuvio-live.m3u8` at the pin commit → **GRAMMAR: OK, GUIDE: OK** (27 channels, 1,574 programmes, 30,285 bytes gz / 263,760 bytes xml; guide md5 `2f4d08b4ccbf551cd28f3c2aa377b362`). tvg-ids, names, groups, order and logos unchanged.
- **Workflow dispatch (2026-12-29):** [run 52399912032](https://github.com/xeriomy/nuvio-live-tv/actions/runs/52399912032) on `d24c8ab` → **success (green)**, 1m44s. Unit tests 57/57 OK. US-runner live probe passed 22/29 and failed the same known 7 runner-region/Turkish feeds (TRT 2 HTTP 403, TRT Spor 0/3 segments, TRT Spor Yıldız 0/3, TRT Belgesel 403, Kanal 7 pinned 0/3, TV8 0/3, Al Jazeera Documentary 403) — all 29 pass locally from Türkiye (above); issue #1 was updated. The workflow refreshed the guide as usual and committed **`e66709a`** (`chore: refresh EPG guide`): **27/29 channels, 1,584 programmes, 30,340 bytes gz / 265,847 bytes xml, md5 `59f32773fe77bf534578f21c540d1be6`**; `--offline --guide` → GRAMMAR OK / GUIDE OK. tvg-ids unchanged.
- **Pages verification:** `https://xeriomy.github.io/nuvio-live-tv/nuvio-live.m3u8` → **29 EXTINF**, md5 **`a0093b5f775d69e142ef486d308b138a`** matching local, pinned URLs (`master_1440`, `kanal7_1080p`, `ntv_1080p`, `showtv_1080p`, `kids_hd_high`, …) present. Pages guide was checked at the pin commit (`2f4d08b4…`, 27/29 valid) before the workflow's guide commit.
- **Playlist md5:** `a0093b5f775d69e142ef486d308b138a` (29 EXTINF).
- **Tests:** `python3 -m unittest tools.test_verify_playlist tools.test_build_guide tools.test_build_extra_guide` → **57 tests, all pass**. Added `test_pinned_urls_replace_masters_except_documented_exceptions` (asserts every pinned channel's exact URL, no master URLs remain, exception map empty on 2026-12-29) plus verifier tests that `_pick_best_variant` prefers resolution area before bandwidth. `verify_playlist.py` now also selects max area then bandwidth to match the pin rule.
- **Changed:** `tools/build_playlist.py` (all 29 pinned URLs with per-channel durability comments), `nuvio-live.m3u8`, `tools/test_verify_playlist.py`, `tools/verify_playlist.py`, `README.md`, `verification-v2.md`. `guide.xml.gz` unchanged. `docs/` and `prune-probe.json` untouched.


## User-requested lineup prune (2026-12-29)

The user sent Nuvio Live TV screenshots with red/orange strokes and asked in Arabic: **"احذف كل الي فوقهم خط احمر"** ("delete every channel marked with a red line"). The lead's reading of the five screenshots was verified name-by-name against the actual `nuvio-live.m3u8` blocks and `tools/build_playlist.py` entries before editing; every removed name matched exactly. This was a manual, user-requested removal — no channel was dropped or swapped automatically, and the daily workflow's no-auto-swap/no-auto-delete rules are unchanged.

### Removed channels (39) — exact list

| Screenshot group | Removed (all marked with a red/orange stroke) |
|---|---|
| News (16) | ABC News Australia, ABC News Live, Africanews English, Bloomberg TV, Bloomberg TV+, CBS News 24/7, Cheddar News, CNA, Court TV, DW English, Euronews English, FOX Weather, France 24 English, LiveNOW from FOX, NHK World-Japan, Scripps News |
| Documentaries (5) | Bloomberg Originals, CNA Originals, Documentary+, History & Warfare Now, WaterBear |
| Music & Ambience (13, whole group) | 4 Fun TV, CMusic, DJAZZ, Everything 80s, Hit List, Naturescape, Nothin' But 90s, Qmusic TV, Soul Storm, Stingray Classica, Today's K-Pop, Your Country, ZenLIFE |
| Entertainment (4, whole group) | Antiques Road Trip, Antiques Roadshow UK, FilmRise Classic TV, FilmRise Westerns |
| Sports & Outdoors (1) | Outside TV |

Unmarked channels in those groups were kept: News — Al Jazeera English, NBC News NOW, Sky News, TRT World; Documentaries — Al Jazeera Documentary; Sports & Outdoors — Red Bull TV. Türkiye (18), Science & Nature (3) and Kids & Family (2) were untouched.

### Kept channels (29) — exact list

| Group | Count | Channels |
|---|---|---|
| News | 4 | Al Jazeera English, NBC News NOW, Sky News, TRT World |
| Türkiye | 18 | TRT 1, TRT 2, TRT Haber, TRT Spor, TRT Spor Yıldız, TRT Belgesel, TRT Çocuk, TRT Müzik, TRT Avaz, TRT Arabi, TRT Kurdî, NTV, Habertürk, Kanal D, Kanal 7, TV8, Star TV, Show TV |
| Documentaries | 1 | Al Jazeera Documentary |
| Science & Nature | 3 | WildEarth, InWonder, Wonder |
| Sports & Outdoors | 1 | Red Bull TV |
| Kids & Family | 2 | KiKA, 4 Fun Kids |

`Music & Ambience` and `Entertainment` are now empty and disappear completely from the generated playlist. `tools/build_playlist.py` was pruned and `python3 tools/build_playlist.py` regenerated `nuvio-live.m3u8`: **29 EXTINF entries**, 6 groups, 29/29 logos, playlist md5 **`94dd781e396d18a3c562872a7fd8fab9`**. Remaining channel order, names, URLs and groups are preserved. One EPG-only change accompanied the prune: Broadcast Atlas now carries KiKA, so its playlist `tvg-id` changed from legacy `kika` to `KiKA.de@SD` (same URL, name, group and logo; makes its EPG match valid). `tools/logos.json` keeps old entries harmlessly and only the 29 kept logos are rendered.

### Live probe (2026-12-29)

- **Command:** `python3 tools/verify_playlist.py nuvio-live.m3u8 --json prune-probe.json`
- **Time / egress:** 2026-12-28T22:07:38Z–22:08:22Z UTC (2026-12-29 01:07–01:08 Europe/Istanbul), Malatya, TR egress.
- **Result:** **29/29 channels OK, exit code 0**, all passed on try 1; HTTP 200, 3/3 segments, no real DRM key. No failures.
- **Resolutions:** 2560×1440 ×12 (TRT World, TRT 1, TRT 2, TRT Haber, TRT Spor, TRT Spor Yıldız, TRT Belgesel, TRT Çocuk, TRT Müzik, TRT Avaz, TRT Arabi, TRT Kurdî); 1920×1080 ×14 (Al Jazeera English, NBC News NOW, Sky News, NTV, Habertürk, Kanal D, TV8, Show TV, Al Jazeera Documentary, WildEarth, InWonder, Red Bull TV, KiKA, 4 Fun Kids); 1280×720 ×2 (Star TV, Wonder); media playlist ×1 (Kanal 7 pinned 1080p rendition, reported as `media`). Full per-channel JSON is in `prune-probe.json` (not committed).

### EPG regeneration (2026-12-29)

Pipeline run per the daily workflow: fresh `https://broadcastatlas.com/guide.xml.gz` → `tools/build_guide.py` → `tools/build_extra_guide.py` → `tools/merge_guide.py --previous guide.xml.gz` → `tools/verify_playlist.py --offline --guide` (validation passed before replacing `guide.xml.gz`).

- **Upstream:** Broadcast Atlas 844 channels / 30,905 programmes. Base subset: **9 channels / 461 programmes** (Al Jazeera English, NBC News NOW, Sky News, TRT Haber, KiKA, WildEarth, InWonder, Wonder, Red Bull TV).
- **Extra:** Türksat Kablo **18 channels / 1,113 programmes** (TRT 1, TRT 2, TRT Spor, TRT Spor Yıldız, TRT Belgesel, TRT Çocuk, TRT Müzik, TRT Avaz, TRT Arabi, TRT Kurdî, TRT World, NTV, Habertürk, Kanal D, Kanal 7, TV8, Star TV, Show TV). NHK World-Japan and kanya-us were skipped automatically because none of their mapped channels remain in the playlist (`build_extra_guide.py` now skips absent sources instead of reporting fetch/programme failures).
- **Merged guide:** **27/29 channels covered, 1,574 programmes, 30,285 bytes gz / 263,760 bytes xml**, deterministic gzip mtime=0, md5 **`2f4d08b4ccbf551cd28f3c2aa377b362`**. `verify_playlist.py --offline --guide guide.xml.gz nuvio-live.m3u8`: **GRAMMAR: OK, GUIDE: OK** (27 guide ids match playlist tvg-ids of 29 channels; every programme references a guide channel; XMLTV times valid and ordered).
- **Remaining channels without guide entries (2/29):** Al Jazeera Documentary (`al-jazeera-documentary`) and 4 Fun Kids (`4-fun-kids`). Both play normally without programme info.
- **Guard fix for a legitimate prune:** `merge_guide.py`'s loss guard now only guards channels still present in the playlist, so merging against the previous 56-channel guide does not treat the 39 intentional removals as unexpected EPG loss; it still refuses losing any covered channel that remains in the playlist (tested).

### Tests and files (2026-12-29)

- `python3 -m unittest tools.test_verify_playlist tools.test_build_guide tools.test_build_extra_guide`: **54 tests, all pass**. Added a test asserting the generated `build_playlist.py` output has exactly the 29 kept channels, none of the 39 removed channels, and exactly the six remaining groups; added tests for skipping absent extra sources and for the prune-aware loss guard.
- Changed: `tools/build_playlist.py`, `nuvio-live.m3u8`, `tools/build_extra_guide.py`, `tools/merge_guide.py`, `tools/test_verify_playlist.py`, `tools/test_build_guide.py` (closed file handles in deterministic test), `tools/test_build_extra_guide.py`, `guide.xml.gz`, `README.md`, `verification-v2.md`. `.github/workflows/daily-check.yml` needed no changes (same three test modules and guide pipeline; probe and guide logic scale to 29 channels). `docs/` remains untracked and untouched.

## Earlier v2.1 verification (2026-12-27)

> **v2.1 update (2026-12-27):** six channels that failed three consecutive live probes were dropped (see "Dropped channels"). The playlist briefly shipped **62 channels**; all 62 passed a fresh full live probe on 2026-12-27 (62/62 OK, exit 0). The original 2026-12-24 v2 result was 68/68 OK. The daily workflow's latest Broadcast Atlas refresh (commit `d79c18b`, 18:20 UTC) covers **34/68** channels: upstream no longer lists DW English or NHK World-Japan, so those two lost their guide entries.
>
> **Correction (2026-12-27, later same day): the drops in commit `e0eaf49` are reverted.** Dropping channels was never user-approved (approval covered EPG/logos/GitHub publishing), and a fresh 3-try re-probe from this device at 18:26:20Z–18:27:05Z contradicts the drop probe: TRT 2, TRT Spor, TRT Spor Yıldız, TRT Belgesel and TV8 passed first-try (HTTP 200, valid ladders, 3/3 segments) and Al Jazeera Documentary passed on try 2 (try 1 was HTTP 200 with only 2/3 segments). All six are restored; the playlist ships **68 channels** again. The 62-channel probe below is kept as the historical record of that run. See the restored-channel table under "Dropped channels" for per-try results.

## Final live probe (2026-12-27, v2.1)

- **Test:** 2026-12-27T05:25Z–05:29:16Z (UTC), Malatya, TR egress
- **Method:** `python3 tools/verify_playlist.py nuvio-live.m3u8 --json v2-probe-1227.json` — stdlib verifier: grammar check against both Enhanced fork parsers (allows `#EXTM3U url-tvg="…"` and HTTPS `tvg-logo`), then per-channel live probe (HTTP 200 master/media, max variant by BANDWIDTH then RESOLUTION, last 3 segments HTTP 200, `#EXT-X-KEY` scan; `METHOD=NONE` accepted, any real key = fail). One automatic retry is allowed for transient connection resets / partial-segment fetches only.
- **Grammar:** OK
- **Result:** **62/62 channels OK, exit code 0.**
- **Guide:** `python3 tools/verify_playlist.py nuvio-live.m3u8 --offline --guide guide.xml.gz` → OK (34 channels, 1129 programmes, 56634 bytes gz / 329052 bytes xml; after the restore, 34 guide ids match playlist tvg-ids of 68 channels — the six restored channels use legacy slug tvg-ids and have no guide entries).
- **Logos:** 65/68 channels ship a live-verified `tvg-logo` (see "Logos" below).

### Earlier v2 run (2026-12-24)

- 2026-12-24T20:57:05Z–21:01:29Z: **68/68 channels OK, exit 0** (same verifier, same 68 URLs as v1 re-probed live). An earlier run at 20:49Z had one transient Sky News `Connection reset by peer`; three immediate re-probes passed (1080p30, 5.25 Mbps, 3/3 segments) and the final run passed first-try, so no URL change was made. The 2026-12-24 guide subset had 36 channels / 1422 programmes. Workflow refreshes on 2026-12-27: commit `09764d5` (36 channels / 937 programmes), then commit `d79c18b` (34 channels / 1129 programmes — upstream dropped DW English and NHK World-Japan).

## Dropped channels (2026-12-27, v2.1) — REVERTED same day

Six channels failed **three consecutive live probes each** from the local TR egress (2026-12-27T05:22:55Z–05:24:30Z, 4 s apart; raw results in `/data/data/com.termux/files/usr/tmp/opencode/v2/reprobe-3x.json`) and were **dropped with no replacement** (no silent swaps) in commit `e0eaf49`. They were also among the 7 runner-side failures reported by the workflow on 2026-12-27. **Those drops are reverted:** a lineup change was never user-approved, and the fresh re-probe below (same device, 2026-12-27T18:26:20Z–18:27:05Z, `tools/verify_playlist.py` `probe_stream`, up to 3 tries each, 4 s apart; raw results in `/data/data/com.termux/files/usr/tmp/opencode/restore6-probe.json`) passed all six.

| Channel | Group | Master | Max variant | Segments (3 tries) | Error | Action |
|---|---|---|---|---|---|---|
| TRT 2 | Türkiye | HTTP 403 | — | 0/3 every try | `HTTP 403 on https://tv-trt2.medya.trt.com.tr/master.m3u8` | Dropped after 3 failures; restored same day (below) |
| TRT Spor | Türkiye | HTTP 200 | 2560×1440 @ 10.49 Mbps | 0/3 every try | `only 0/3 segments returned HTTP 200` | Dropped after 3 failures; restored same day (below) |
| TRT Spor Yıldız | Türkiye | HTTP 200 | 2560×1440 @ 10.49 Mbps | 0/3 every try | `only 0/3 segments returned HTTP 200` | Dropped after 3 failures; restored same day (below) |
| TRT Belgesel | Türkiye | HTTP 403 | — | 0/3 every try | `HTTP 403 on https://tv-trtbelgesel.medya.trt.com.tr/master.m3u8` | Dropped after 3 failures; restored same day (below) |
| TV8 | Türkiye | HTTP 200 | 1920×1080 @ 2.20 Mbps | 0/3 every try | `only 0/3 segments returned HTTP 200` | Dropped after 3 failures; restored same day (below) |
| Al Jazeera Documentary | Documentaries | HTTP 403 | — | 0/3 every try | `HTTP 403 on https://live-hls-apps-ajd-fa.getaj.net/AJD/index.m3u8` | Dropped after 3 failures; restored same day (below) |

Fresh re-probe contradicting the drops (2026-12-27T18:26:20Z–18:27:05Z, this device; up to 3 tries, 4 s apart):

| Channel | Result | Master | Max variant | Segments | Tested at (UTC) |
|---|---|---|---|---|---|
| TRT 2 | OK, try 1 | HTTP 200 | 2560×1440 @ 25 fps, 11.55 Mbps | 3/3 | 18:26:20Z |
| TRT Spor | OK, try 1 | HTTP 200 | 2560×1440 @ 25 fps, 10.49 Mbps | 3/3 | 18:26:28Z |
| TRT Spor Yıldız | OK, try 1 | HTTP 200 | 2560×1440 @ 25 fps, 10.49 Mbps | 3/3 | 18:26:29Z |
| TRT Belgesel | OK, try 1 | HTTP 200 | 2560×1440 @ 25 fps, 11.55 Mbps | 3/3 | 18:26:31Z |
| TV8 | OK, try 1 | HTTP 200 | 1920×1080, 2.20 Mbps | 3/3 | 18:26:33Z |
| Al Jazeera Documentary | OK, try 2 (try 1: HTTP 200, `only 2/3 segments returned HTTP 200`) | HTTP 200 | 1920×1080 @ 25 fps, 6.13 Mbps | 3/3 | try 1 18:26:34Z, try 2 18:27:05Z |

- **Kanal 7** also failed on the GitHub Actions US runner (`0/3 segments`) but passed locally first-try on 2026-12-27 (1920×1080, 2.20 Mbps, 3/3 segments) — kept; runner failure is treated as region/CDN difference, not channel death.
- No URLs were changed or replaced in this pass. All other 62 URLs are unchanged from v1/v2 and were re-probed live today. The drop probe and the restore probe disagree for all six channels, so the earlier 3× failures are treated as transient (CDN/egress) rather than channel death, and the user-approved 68-channel lineup is restored unchanged.

## Kanal 7 — pinned to 1080p rendition (2026-12-27)

- Official site (`https://www.kanal7.com/canli-yayin`) embeds the same master URL the playlist shipped, so the softness on Nuvio was not a lower-quality source: Nuvio ABR could downscale the master ladder to 720p/480p.
- Replaced the master URL with the direct 1080p media playlist from the same Daion CDN/app id:
  `https://kanal7.daioncdn.net/kanal7/kanal7_1080p.m3u8?app=f99587ad-1637-494d-8255-da35b09d17a1&ce=3`
- Re-probed locally on 2026-12-27T20:51:41Z with `verify_playlist.probe_stream`: HTTP 200, media playlist (single rendition), segments 3/3, no DRM (`#EXT-X-KEY` absent), header-free from TR. `ffprobe` on the live playlist measured **1920×1080 @ 25 fps** (matching the previous owner's 2.2 Mbps measurement). `tvg-id` stays `kanal-7`; no other channel changed (68 total).
- Trade-off: a single-rendition media playlist cannot adapt to slow connections, but it guarantees the 1080p stream instead of Nuvio's ABR picking 720p/480p.

## Fragile-feed outcomes (checked 2026-12-24, all still passing 2026-12-27)

### Show TV — kept, no change needed

- Re-fetched the official live page `https://www.showtv.com.tr/canli-yayin` (HTTP 200): it still embeds exactly the shipped URL `https://ciner.daioncdn.net/showtv/showtv.m3u8?ce=3&app=4bc856ef-…&st=RBzhSuGauna0OGld-DJUVA&e=1664766175&tv=1`. No fresher parameter set exists.
- Probed 3× on 2026-12-24: every time HTTP 200 master, ladder 1920×1080@2.20M / 1280×720 / 854×480 / 640×360, 3/3 segments, no `#EXT-X-KEY`; passed again in the 2026-12-27 run. Stripped-parameter forms (`&st/&e` removed) also probe OK, so the stale-looking 2022 expiry is ignored by the CDN. **Kept as-is;** if it dies, re-fetch from the official page.

### FOX Weather — kept 720p feed; official alternate rejected

- Shipped feed `https://247wlive.foxweather.com/stream/index.m3u8`: HTTP 200, **1280×720@30, 3.55 Mbps**, 3/3 segments, no DRM. Kept.
- Official live page `https://www.foxweather.com/live` embeds an Uplynk master (`content.uplynk.com/db88cebb80ea46269a1b2691871f3660.m3u8?rays=g`): its only rendition is 1056×594@30 @1.70 Mbps **with a real `#EXT-X-KEY:METHOD=AES-128`** — rejected (real DRM). `api3.fox.com/v2.0/screens/foxweather-live` returned HTTP 504. No official static 1080p-clean feed was found, so no swap.

### Star TV — kept (no 1080p official feed exists)

- Production app UUID `a20ac41e-…` (shipped) and the alternate `1740db13-…` were both re-probed 2026-12-24: identical ladders, max **1280×720 @1.05 Mbps**, 3/3 segments, no DRM. The official player config offers no 1080p variant. **Kept; no swap.**

## EPG (guide.xml.gz)

### Multi-source expansion (2026-12-27/28)

- **Coverage: 56/68 channels, 2674 programmes** (guide.xml.gz 98,220 bytes gz / 702,380 bytes xml, deterministic gzip mtime=0, commit `65f10d1` produced by workflow [run 52170453137](https://github.com/xeriomy/nuvio-live-tv/actions/runs/52170453137), 2026-12-27 20:59 UTC). Guide JSON for that run: 56 unique channel ids, no duplicate ids, all 56 are playlist `tvg-id`s, all programmes reference an existing guide channel, zero programmes for channels outside the guide.
- **Architecture:** `tools/build_guide.py` still builds the Broadcast Atlas subset (unchanged matching rules; Romanian `KanalD.ro@SD` hard-excluded). `tools/build_extra_guide.py` fetches and parses the three extra sources and writes an extra XMLTV with channel display names from our playlist, remapped to our playlist `tvg-id`s. `tools/merge_guide.py` merges base + extra (base wins overlapping tvg-ids), validates unique/playlist ids and programme references, refuses any build that drops a previously covered channel (`--previous guide.xml.gz`), and writes deterministic gzip. `tools/verify_playlist.py --guide` now also validates XMLTV start/stop format and ordering. Unit tests: 51 (including fixtures for all new parsers/mappers/merger; no network).
- **Source measurements (local TR egress, 2026-12-27 ~20:53Z):**
  - **Türksat Kablo public EPG JSON** `https://www.turksatkablo.com.tr/userUpload/EPG/{DD}.json`: day 27 HTTP 200, 484,652 bytes; day 28 HTTP 200, 488,849 bytes; 176 channel entries each. Explicit verified name→tvg-id map (exact names, first duplicate entry per day): `TRT 1→trt1`, `TRT 2→trt2`, `TRT Spor→trt-spor`, `TRT Spor Yıldız→trt-spor-yildiz`, `TRT Belgesel→trt-belgesel`, `TRT Çocuk→trt-cocuk`, `TRT Müzik→trt-muzik`, `TRT Avaz→trt-avaz`, `TRT Arabi→trt-arabi`, `TRT Kurdî→trt-kurdi`, `TRT World→trt-world`, `NTV→ntv`, `HABERTÜRK TV→haberturk`, `Kanal D→kanal-d`, `Kanal 7→kanal-7`, `TV 8→tv8`, `Show→show-tv`, `Star→star-tv`. Filler title `-` dropped; `d <= c` rolls stop into the next day (+0300); overlapping day files deduped. Result: **18 channels, 1088 programmes** over the two days; 135 unmatched source channel names logged. D-Smart backup was not needed because Türksat worked from both local TR and the Actions US runner.
  - **NHK World-Japan** `https://masterpl.hls.nhkworld.jp/epg/w/{YYYYMMDD}.json`: 20261227 HTTP 200, 159,115 bytes, 144 items; 20261228 HTTP 200, 192,873 bytes, 175 items; mapped to `NHKWorldJapan.jp@SD`, timestamps converted from +09:00 to XMLTV +0900 (`title` plus `episodeTitle` as `<sub-title>` and `description` as `<desc>`). Result: **1 channel, 319 programmes**. This restores NHK World-Japan's EPG lost from Broadcast Atlas earlier on 2026-12-27.
  - **kanya-us** `https://epg.kanya.io/us/guide.xml.gz`: HTTP 200, 4,728,330 bytes gz; upstream 1401 channels / 62,488 programmes. Extracted only the 3 remaps and rewrote channel ids to ours: `FilmRiseClassicTV.us@SD→filmrise-classic-tv`, `FilmRiseWestern.us@SD→filmrise-westerns`, `696998dfa2b623e8b20125a3→stingray-zenlife` (rich metadata preserved). Result: **3 channels, 197 programmes** (81 / 91 / 25). `stingray-everything-80s` has 0 programmes upstream and was skipped.
- **Coverage breakdown (56 unique channels):** Broadcast Atlas base **34 channels / 1070 programmes**; Türksat Kablo adds **18 / 1088** (TRT 1, TRT 2, TRT Spor, TRT Spor Yıldız, TRT Belgesel, TRT Çocuk, TRT Müzik, TRT Avaz, TRT Arabi, TRT Kurdî, TRT World, NTV, Habertürk, Kanal D, Kanal 7, TV8, Star TV, Show TV); NHK adds **1 / 319** (`NHKWorldJapan.jp@SD`); kanya-us adds **3 / 197** (FilmRise Classic TV, FilmRise Westerns, ZenLIFE). The base 34 are the previous Broadcast Atlas matches: France 24 English, Al Jazeera English, CNA, ABC News Australia, ABC News Live, CBS News 24/7, NBC News NOW, Sky News, Euronews English, LiveNOW from FOX, Scripps News, Bloomberg TV, Bloomberg TV+, FOX Weather, Court TV, Cheddar News, TRT Haber, Bloomberg Originals, Documentary+, WaterBear, Stingray Classica, DJAZZ, Hit List, Nothin' But 90s, Soul Storm, Today's K-Pop, Naturescape, WildEarth, InWonder, Wonder, Antiques Road Trip, Antiques Roadshow UK, Red Bull TV, Outside TV.
- **Still missing (12/68):** `DW.de@English` (DW English), `africanews-english` (Africanews English), `al-jazeera-documentary` (Al Jazeera Documentary), `cna-originals` (CNA Originals), `history-and-warfare-now` (History & Warfare Now), `stingray-cmusic` (CMusic), `stingray-everything-80s` (Everything 80s), `stingray-your-country` (Your Country), `4-fun-tv` (4 Fun TV), `qmusic-tv` (Qmusic TV), `kika` (KiKA), `4-fun-kids` (4 Fun Kids). They still play without EPG. DW English remains upstream-lost from Broadcast Atlas; the others are not carried by these sources.
- **Actions runner geo test (ubuntu-latest, US):** Run 52170453137 succeeded. All three extra sources were reachable from the US runner: Türksat Kablo OK (18 mapped channels, 1088 programmes), NHK OK (319 programmes), kanya-us OK (3 channels, 197 programmes); base Atlas 34 channels / 1070 programmes; merged 56 channels / 2674 programmes (98,220 bytes gz / 702,380 bytes xml); `GUIDE: OK`. D-Smart fallback was not needed. The workflow committed only refreshed `guide.xml.gz` (`65f10d1`). Its live probe passed 61/68 with the same 7 runner-region failures as before (TRT 2 403, TRT Spor 0/3, TRT Spor Yıldız 0/3, TRT Belgesel 403, Kanal 7 pinned 1080p 0/3 segments, TV8 0/3, Al Jazeera Documentary 403); the runner updated tracking issue #1. Kanal 7's new pinned 1080p URL passes locally (see Kanal 7 section). Pages check after deployment: playlist 68 EXTINF, md5 `5b53fbccbb4350d599a92771b3d09929` (matches local); Pages `guide.xml.gz` 56 channels / 2674 programmes / 98,220 bytes, md5 `f1d3feb102d3d4563ece1870a7e7de4b` (matches local).

### Earlier Broadcast Atlas-only EPG notes

- Upstream: Broadcast Atlas `https://broadcastatlas.com/guide.xml.gz` (iptv-org CC0 channel data). At the 2026-12-24 build the upstream had 717 channels / 27679 programmes; the daily workflow re-downloaded a fresh guide on 2026-12-27 and committed only the rebuilt subset (`09764d5`).
- Subset built by `tools/build_guide.py` (stdlib): match by playlist `tvg-id` first, then exact display-name (named `*.ca@SD` ids preferred over UUID duplicates). Romanian `KanalD.ro@SD` is hard-excluded from ever matching our Turkish Kanal D.
- **Coverage before expansion: 34/68 channels, 1129 programmes** (guide.xml.gz 56634 bytes gz / 329052 bytes xml, commit `d79c18b`, 2026-12-27 18:20 UTC refresh; unchanged by the restore — the six restored channels have no guide entries). The 34 use the guide ID as `tvg-id` in the playlist (so Nuvio can match guide ↔ channel).
- **Lost from upstream on 2026-12-27:** DW English (`DW.de@English`) and NHK World-Japan (`NHKWorldJapan.jp@SD`) are still in the playlist with their guide-style `tvg-id`s, but the refreshed Broadcast Atlas guide (816 channels; only `DW.de@Espanol` and `NHKWorldPremium.jp@SD` remain for those broadcasters) no longer contains their channels/programmes. NHK World-Japan is now covered again via the direct NHK source above; DW English remains without EPG.
- Output is deterministic (`gzip mtime=0`); a daily workflow refreshes it and commits only `guide.xml.gz` changes.
- Validated by `--guide` mode: XML parses, subset ids ⊆ playlist tvg-ids, every programme channel exists, times valid and ordered, sizes sane.

## Logos (tvg-logo)

- Mapping: `tools/logos.json` (65/68 shipped channels; the six restored channels' logo entries were restored with them). Every URL was fetched live 2026-12-24: HTTP 200, `image/*` content-type, PNG magic bytes, non-trivial size; a 12-logo visual spot-check confirmed the artwork matches the channel (France 24 English, ALJAZEERA, NHK WORLD JAPAN, NBC NEWS NOW, INWONDER, FOX WEATHER, Bloomberg Television, CNA, FILMRISE CLASSIC TV …). Wikimedia 429s on first pass cleared on retry with a descriptive UA.
- **Without logo (3, ship no `tvg-logo` rather than a broken URL):** Bloomberg TV+ (iptv-org host `jiotvimages.cdn.jio.com` does not resolve), History & Warfare Now (no usable public logo found), Your Country (no logo found). ZenLIFE uses the official `stingray.com` PNG instead of the white SVG.
- Sources: iptv-org database logo list (CC0/community) and broadcaster sites where noted per-entry in `tools/logos.json`.

## Daily workflow (2026-12-27 run)

- Run 1: https://github.com/xeriomy/nuvio-live-tv/actions/runs/52061964200 — **success (green)**, 1m58s, triggered via `workflow_dispatch` on `a556314`. Steps: unit tests, live probe, refresh EPG guide, validate, replace/commit guide only, report failures. It rebuilt and committed `guide.xml.gz` (`09764d5`); `nuvio-live.m3u8` was untouched. The US runner probe passed 61/68 and failed 7 (TRT 2, TRT Spor, TRT Spor Yıldız, TRT Belgesel, Kanal 7, TV8, Al Jazeera Documentary), so `tools/report_issue.py` opened tracking issue #1 (https://github.com/xeriomy/nuvio-live-tv/issues/1). Local re-probe confirmed 6 of the 7 fail 3× from TR too (dropped at the time, above; restored later the same day after a fresh re-probe passed all six) while Kanal 7 passes locally (kept). The workflow never auto-swaps URLs or deletes channels; dropping is a manual decision documented here.
- Run 2 (after the drops): https://github.com/xeriomy/nuvio-live-tv/actions/runs/52151510267 — **success (green)**, 2m20s, on `e0eaf49`. The US runner probe passed 60/62 and failed only TRT Çocuk (HTTP 403) and Kanal 7 (0/3 segments); both passed locally first-try at 18:23:50Z/18:23:51Z (TRT Çocuk 2560×1440 @ 9.26 Mbps 3/3; Kanal 7 1920×1080 @ 2.20 Mbps 3/3), so both are kept. The run commented the new report on issue #1 (left open as the runner-side tracking issue) and committed the refreshed guide (`d79c18b`, 34 channels / 1129 programmes).

## Quality summary (68 shipped channels, 2026-12-27; the 62-channel run plus the 6 restored channels re-probed above)

- **Result:** 62/62 OK in the 05:25Z run, plus 6/6 restored channels OK in the 18:26Z–18:27Z re-probe. Resolutions: 2560×1440 ×12, 1920×1080 ×42, 1280×720 ×13, media playlist (single rendition) ×1 (France 24 English).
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
| TRT 2 | OK (restored; re-probed 2026-12-27 18:26:20Z) | 2560x1440 | 25.0 | 11.55 | 3/3 | yes | trt2 |
| TRT Haber | OK | 2560x1440 | 25.0 | 11.55 | 3/3 | yes | TRTHaber.tr@SD |
| TRT Spor | OK (restored; re-probed 2026-12-27 18:26:28Z) | 2560x1440 | 25.0 | 10.49 | 3/3 | yes | trt-spor |
| TRT Spor Yıldız | OK (restored; re-probed 2026-12-27 18:26:29Z) | 2560x1440 | 25.0 | 10.49 | 3/3 | yes | trt-spor-yildiz |
| TRT Belgesel | OK (restored; re-probed 2026-12-27 18:26:31Z) | 2560x1440 | 25.0 | 11.55 | 3/3 | yes | trt-belgesel |
| TRT Çocuk | OK | 2560x1440 | 25.0 | 9.26 | 3/3 | yes | trt-cocuk |
| TRT Müzik | OK | 2560x1440 | 25.0 | 11.55 | 3/3 | yes | trt-muzik |
| TRT Avaz | OK | 2560x1440 | 25.0 | 11.55 | 3/3 | yes | trt-avaz |
| TRT Arabi | OK | 2560x1440 | 25.0 | 11.55 | 3/3 | yes | trt-arabi |
| TRT Kurdî | OK | 2560x1440 | 25.0 | 11.55 | 3/3 | yes | trt-kurdi |
| NTV | OK | 1920x1080 | - | 2.20 | 3/3 | yes | ntv |
| Habertürk | OK | 1920x1080 | - | 2.20 | 3/3 | yes | haberturk |
| Kanal D | OK | 1920x1080 | - | 2.20 | 3/3 | yes | kanal-d |
| Kanal 7 | OK | 1920x1080 | - | 2.20 | 3/3 | yes | kanal-7 |
| TV8 | OK (restored; re-probed 2026-12-27 18:26:33Z) | 1920x1080 | - | 2.20 | 3/3 | yes | tv8 |
| Star TV | OK | 1280x720 | - | 1.05 | 3/3 | yes | star-tv |
| Show TV | OK | 1920x1080 | - | 2.20 | 3/3 | yes | show-tv |

### Documentaries (6)

| Channel | Status | Max res | fps | Mbps | Segments | Logo | EPG id |
|---|---|---|---|---|---|---|---|
| Al Jazeera Documentary | OK (restored; re-probed 2026-12-27, passed try 2 at 18:27:05Z) | 1920x1080 | 25.0 | 6.13 | 3/3 | yes | al-jazeera-documentary |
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
python3 tools/verify_playlist.py nuvio-live.m3u8 --offline --guide guide.xml.gz  # grammar + EPG subset checks
python3 -m unittest discover -s tools -p "test_*.py"                # unit tests (35)
```
