# Nuvio Live TV Playlist — Design

**Date:** 2026-12-24
**Status:** Approved by user (2026-12-24), with Kanal 7 added to Türkiye. Implementation plan: `docs/superpowers/plans/2026-12-24-nuvio-live-tv-playlist.md`.

## Intent

Give the user a ready-to-use, lawful live-TV playlist for Nuvio on their Android phone, where every channel works on their network and each channel uses its best verified source.

## What research established

- **Official Nuvio has no native Live TV.** The playlist targets the Enhanced mobile forks: `luqmanfadlli/NuvioMobile-Enhanced` (1.x) and `AKRusso/NuvioMobile-Enhanced` (0.4.x). The file will follow the parser rules shared by both.
- **Local file import is the reliable delivery path.** Both forks accept a local playlist file. This avoids hosting, playlist fetch User-Agent differences, fetch size limits, and link expiry.
- **Playback:** HLS (`.m3u8`) with H.264 + AAC is the safe baseline. Both forks allow HTTPS streams by default; no custom headers are needed for selected feeds.
- **Lawful sources only:** official broadcaster/publisher streams that are free and publicly accessible, with no login, paywall, token hack, or real DRM. No paid channels (e.g., beIN Sports, Digiturk) are included.
- **Quality ceiling:** no official free 4K live feed was found. The best feeds are TRT's 2560×1440 streams at up to 11.5 Mbps; most international channels are 1080p at 3–8 Mbps.
- **Network-tested:** 51 global working channels and 18 Turkish working channels were verified from the user's network on 2026-12-23 21:35–22:03 UTC (Malatya, TR egress). Every selected channel will be re-tested at build time.

## Approach

**Chosen: one curated local `.m3u8` file.**

- Imported through Nuvio Enhanced's local playlist picker.
- No hosting dependency and no external account.
- Tailored to the user's network: Turkish official channels included alongside international channels.

**Not chosen:**

- **Hosted URL:** needs a stable external host and publishing authorization; not needed for a local playlist.
- **Localhost HTTP server:** works only while Termux stays alive; file import is more robust.
- **EPG in v1:** XMLTV needs a hosted URL for automatic matching. Channels play without it. Can be added later if the user has a host or wants a local-server setup.

## Playlist content (approved full lineup: 68 channels)

One entry per channel, one best verified URL, unique stream URLs, grouped with `group-title`.

| Group | Count | Channels |
|---|---|---|
| News | 20 | France 24 English, DW English, Al Jazeera English, NHK World-Japan, CNA, TRT World, ABC News Australia, ABC News Live, CBS News 24/7, NBC News NOW, Sky News, Euronews English, Africanews English, LiveNOW from FOX, Scripps News, Bloomberg TV, Bloomberg TV+, FOX Weather, Court TV, Cheddar News |
| Türkiye | 18 | TRT 1, TRT 2, TRT Haber, TRT Spor, TRT Spor Yıldız, TRT Belgesel, TRT Çocuk, TRT Müzik, TRT Avaz, TRT Arabi, TRT Kurdî, NTV, Habertürk, Kanal D, Kanal 7, TV8, Star TV, Show TV |
| Documentaries | 6 | Al Jazeera Documentary, Bloomberg Originals, CNA Originals, Documentary+, History & Warfare Now, WaterBear |
| Music & Ambience | 13 | Stingray Classica, CMusic, DJAZZ, Everything 80s, Hit List, Nothin' But 90s, Soul Storm, Your Country, Today's K-Pop, Naturescape, ZenLIFE; 4 Fun TV; Qmusic TV |
| Science & Nature | 3 | WildEarth, InWonder, Wonder |
| Entertainment | 4 | FilmRise Westerns, FilmRise Classic TV, Antiques Road Trip, Antiques Roadshow UK |
| Sports & Outdoors | 2 | Red Bull TV, Outside TV |
| Kids & Family | 2 | KiKA, 4 Fun Kids |

**Excluded on purpose:** EBS Kids (711×400), Cinevault Westerns/Classics (960×540), TVOKids (expiring signed URL), NOW TV (expiring token), CNN Türk (403), TRT 4K (no public web stream), and all dead, geo-blocked, encrypted, or unauthorized feeds.

**Fallback choices if the user prefers a different scope:**

- Global English only: drop the 18-channel Türkiye group → 50 channels.
- Smaller top-picks list: ~25 strongest channels across the same categories.
- Türkiye only: the 18 Turkish channels.

## M3U format

```m3u
#EXTM3U
#EXTINF:-1 tvg-id="dw-english" tvg-name="DW English" group-title="News",DW English
https://dwamdstream102.akamaized.net/hls/live/2015525/dwstream102/index.m3u8
```

- First line is `#EXTM3U`; no EPG URL in v1.
- Attributes are double-quoted; a real display name follows the comma.
- Absolute HTTPS URLs only; no inline URL suffixes.
- No `#EXTVLCOPT` headers unless a final check shows a provider requires one.
- No DRM/KODIPROP entries.
- Streams that need a custom UA/Referer or return errors at build time are dropped or replaced.

## Deliverables

1. **`nuvio-live.m3u8`** — final playlist.
   - Copy placed in the phone's shared `Download` folder for Nuvio's file picker if Termux storage access is granted.
   - Workspace copy kept alongside the docs.
   - If shared storage cannot be granted, fallback is a workspace copy plus an optional local URL server; I will tell the user before choosing that fallback.
2. **`README.md`** — import steps for both Enhanced forks, Nuvio version requirements, troubleshooting, and source/legal notes.
3. **`verification.md`** — per-channel test table: test time, status, resolution, frame rate, bitrate, codecs, segment checks, and notes; plus the validation checklist.
4. **`tools/verify_playlist.py`** — optional re-check script that tests the playlist's streams and reports live/dead; no automatic publishing or updating.

## Proof plan

Before delivery:

1. **Live re-test every stream** from the user's network at build time: HTTP status, content type, master/media playlist, variant ladder, resolution/fps/bitrate/codecs, media playlist, and several segments. Use `ffprobe` too if it can be installed; otherwise manifest-level checks plus segment integrity.
2. **Check DRM:** no real encryption keys; `#EXT-X-KEY:METHOD=NONE` accepted.
3. **Validate playlist grammar against both Enhanced forks:** header, attributes, header placement, absolute URLs, unique URLs, names.
4. **Final review of the generated file and report.**
5. **User-side smoke test in Nuvio:** import the file and confirm a channel plays. Actual in-app playback cannot be verified from the terminal; if Nuvio rejects the file or a channel fails, I will correct it.

## What is needed from the user

1. Approve this design and the lineup scope.
2. When I run storage setup, allow Termux access if Android asks, so the playlist can be saved to `Download`.
3. After delivery, import `nuvio-live.m3u8` in Nuvio Enhanced and confirm one channel plays.
