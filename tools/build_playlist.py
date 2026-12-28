#!/usr/bin/env python3
"""Generate the v2 Nuvio playlist from the curated channel table.

Stdlib only. EPG-matched channels use the Broadcast Atlas / iptv-org guide ID
as tvg-id; unmatched channels keep their legacy slug. Logos come from
tools/logos.json (only live-verified URLs; missing => no tvg-logo attribute).

Usage:
  python3 tools/build_playlist.py [-o nuvio-live.m3u8] [--pages-base URL]
"""
import argparse
import json
import os
import sys

DEFAULT_PAGES_BASE = 'https://xeriomy.github.io/nuvio-live-tv'

# (display name, legacy tvg-id slug, group-title, stream URL, EPG guide id or None)
# 2026-12-29: pruned to 29 channels per user request (removed marked channels).
# 2026-12-29: ALL 29 URLs are pinned to the highest rendition (max pixel area,
# then max bandwidth) so ExoPlayer ABR cannot fall back to a lower rung.
# Durability rule: only token-free / static variant URLs are pinned. Any
# per-session `sid`, rotating `token`, `exp`, or `sig` was stripped by using
# the variant path with the master URL's static query params only (or no query
# where the CDN allows it); all 29 passed 3x probe + delayed re-probe + ffprobe
# resolution check. Kanal 7 was already pinned to 1080p on 2026-12-27 and is
# intentionally unchanged. No channel remains on a master URL; if a pinned
# variant ever dies and no durable static variant exists, restore that
# channel's master from git history and document it in verification-v2.md.
CHANNELS = [
    # ---- News (4) ----
    # Pinned 1080p media playlist (clean static path; master ladder reaches 240p).
    ('Al Jazeera English', 'al-jazeera-english', 'News',
     'https://live-hls-apps-aje-fa.getaj.net/AJE/01.m3u8',
     'AlJazeera.qa@English'),
    # Pinned 1440p media playlist (clean static path; master ladder reaches 360p).
    ('TRT World', 'trt-world', 'News',
     'https://tv-trtworld.medya.trt.com.tr/master_1440.m3u8',
     None),
    # Pinned 1080p30 media playlist (clean static path; master ladder reaches 240p).
    ('NBC News NOW', 'nbc-news-now', 'News',
     'https://xumo-drct-nbcnn-ir8ze.fast.nbcuni.com/live/master_5.m3u8',
     'NBCNewsNOW.us@SD'),
    # Pinned 1080p30 media playlist (clean static path; master ladder reaches 240p).
    ('Sky News', 'sky-news', 'News',
     'https://d25w9q07b2mtmw.cloudfront.net/live/master_5.m3u8',
     'SkyNews.ie@SD'),

    # ---- Türkiye (18) ----
    # Pinned 1440p50 media playlist (clean static path; master ladder reaches 360p).
    ('TRT 1', 'trt1', 'Türkiye',
     'https://tv-trt1.medya.trt.com.tr/master_1440.m3u8', None),
    # Pinned 1440p media playlist (clean static path; master ladder reaches 360p).
    ('TRT 2', 'trt2', 'Türkiye',
     'https://tv-trt2.medya.trt.com.tr/master_1440.m3u8', None),
    # Pinned 1440p media playlist (clean static path; master ladder reaches 360p).
    ('TRT Haber', 'trt-haber', 'Türkiye',
     'https://tv-trthaber.medya.trt.com.tr/master_1440.m3u8', 'TRTHaber.tr@SD'),
    # Pinned 1440p media playlist. Variant carried session sid/app/ce=2; stripped
    # to the master's static app=web&platform=trtspor query (durable, no sid).
    ('TRT Spor', 'trt-spor', 'Türkiye',
     'https://trt.daioncdn.net/trtspor/master_1440p.m3u8?app=web&platform=trtspor', None),
    # Pinned 1440p media playlist. Same static-form rule as TRT Spor (no sid).
    ('TRT Spor Yıldız', 'trt-spor-yildiz', 'Türkiye',
     'https://trt.daioncdn.net/trtspor-yildiz/master_1440p.m3u8?app=web&platform=trtspor', None),
    # Pinned 1440p media playlist (clean static path; master ladder reaches 360p).
    ('TRT Belgesel', 'trt-belgesel', 'Türkiye',
     'https://tv-trtbelgesel.medya.trt.com.tr/master_1440.m3u8', None),
    # Pinned 1440p media playlist (clean static path; master ladder reaches 360p).
    ('TRT Çocuk', 'trt-cocuk', 'Türkiye',
     'https://tv-trtcocuk.medya.trt.com.tr/master_1440.m3u8', None),
    # Pinned 1440p media playlist (clean static path; master ladder reaches 360p).
    ('TRT Müzik', 'trt-muzik', 'Türkiye',
     'https://tv-trtmuzik.medya.trt.com.tr/master_1440.m3u8', None),
    # Pinned 1440p media playlist (clean static path; master ladder reaches 360p).
    ('TRT Avaz', 'trt-avaz', 'Türkiye',
     'https://tv-trtavaz.medya.trt.com.tr/master_1440.m3u8', None),
    # Pinned 1440p media playlist (clean static path; master ladder reaches 360p).
    ('TRT Arabi', 'trt-arabi', 'Türkiye',
     'https://tv-trtarabi.medya.trt.com.tr/master_1440.m3u8', None),
    # Pinned 1440p media playlist (clean static path; master ladder reaches 360p).
    ('TRT Kurdî', 'trt-kurdi', 'Türkiye',
     'https://tv-trtkurdi.medya.trt.com.tr/master_1440.m3u8', None),
    # Pinned 1080p media playlist. Master carries a token, but the variant path
    # with static ?ce=3 works token-free (no rotating token in the playlist).
    ('NTV', 'ntv', 'Türkiye',
     'https://dogus.daioncdn.net/ntv/ntv_1080p.m3u8?ce=3', None),
    # Pinned 1080p media playlist. Variant's session sid stripped; master's
    # static app id + ce=3 kept (durable, no sid).
    ('Habertürk', 'haberturk', 'Türkiye',
     'https://ciner.daioncdn.net/haberturktv/haberturktv_1080p.m3u8?app=c98ab0b0-50cc-495b-bb37-778e91f5ff5b&ce=3', None),
    # Pinned 1080p media playlist. Variant's session sid and alternate app UUID
    # stripped; the master's static app=kanald_web&ce=3 works (durable, no sid).
    ('Kanal D', 'kanal-d', 'Türkiye',
     'https://demiroren.daioncdn.net/kanald/kanald_1080p.m3u8?app=kanald_web&ce=3', None),
    # Pinned 1080p on 2026-12-27 (existing fix; left unchanged). Variant's sid
    # was already removed and app/ce are static; master ladder reaches 360p.
    ('Kanal 7', 'kanal-7', 'Türkiye',
     'https://kanal7.daioncdn.net/kanal7/kanal7_1080p.m3u8?app=f99587ad-1637-494d-8255-da35b09d17a1&ce=3', None),
    # Pinned 1080p media playlist. Variant's session sid stripped; master's
    # static app id + ce=3 kept (durable, no sid).
    ('TV8', 'tv8', 'Türkiye',
     'https://tv8.daioncdn.net/tv8/tv8_1080p.m3u8?app=7ddc255a-ef47-4e81-ab14-c0e5f2949788&ce=3', None),
    # Pinned 720p (official ceiling; master ladder has no 1080p variant).
    # Variant's session sid stripped; master's static ce=3&app kept.
    ('Star TV', 'star-tv', 'Türkiye',
     'https://dogus.daioncdn.net/startv/startv_720p.m3u8?ce=3&app=a20ac41e-bdc3-4aa1-934d-26b484480ac9', None),
    # Official live page https://www.showtv.com.tr/canli-yayin has a master with
    # stale-looking st/e/tv params. Pinned 1080p variant strips session sid and
    # those stale params; static app + ce=3 works (durable, no expiry/signature).
    ('Show TV', 'show-tv', 'Türkiye',
     'https://ciner.daioncdn.net/showtv/showtv_1080p.m3u8?app=4bc856ef-4c68-4a94-bc87-37dfaaa66558&ce=3', None),

    # ---- Documentaries (1) ----
    # Pinned 1080p media playlist (clean static path; master ladder reaches 240p).
    ('Al Jazeera Documentary', 'al-jazeera-documentary', 'Documentaries',
     'https://live-hls-apps-ajd-fa.getaj.net/AJD/01.m3u8', None),

    # ---- Science & Nature (3) ----
    # Pinned 1080p media playlist (clean static path; master ladder reaches 360p).
    ('WildEarth', 'wildearth', 'Science & Nature',
     'https://dqga3jatxofgx.cloudfront.net/WildEarth1080.m3u8', 'WildEarth.za@SD'),
    # Pinned 1080p media playlist (clean static path; master ladder reaches 240p).
    ('InWonder', 'inwonder', 'Science & Nature',
     'https://amg00861-amg00861c9-stirr-us-8243.playouts.now.amagi.tv/1080p-en/index.m3u8',
     'InWonder.nl@SD'),
    # Pinned 720p (official ceiling; master ladder has only 720p/480p/360p).
    ('Wonder', 'wonder', 'Science & Nature',
     'https://wonder-samsung-uk.amagi.tv/720p-vtt/index.m3u8', 'Wonder.uk@SD'),

    # ---- Sports & Outdoors (1) ----
    # Pinned 1080p media playlist (clean static path; master ladder reaches 216p).
    ('Red Bull TV', 'red-bull-tv', 'Sports & Outdoors',
     'https://d1hlbgn3fph0cz.cloudfront.net/playlist_1920x1080.m3u8', 'RedBullTV.at@US'),

    # ---- Kids & Family (2) ----
    # Pinned 1080p media playlist (clean static path; master ladder reaches 360p).
    ('KiKA', 'kika', 'Kids & Family',
     'https://kikahls.akamaized.net/hls/live/2022690/livetvkika_ww/master-1080p-5000.m3u8', 'KiKA.de@SD'),
    # Pinned 1080p media playlist (clean static path; master ladder reaches 288p).
    ('4 Fun Kids', '4-fun-kids', 'Kids & Family',
     'https://stream.4fun.tv:8889/hd/kids_hd_high.m3u8', None),
]

def load_logos(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    return {name: rec['url'] for name, rec in data.get('logos', {}).items()
            if rec.get('ok') and rec.get('url')}


def render_playlist(pages_base, logos):
    lines = [f'#EXTM3U url-tvg="{pages_base.rstrip("/")}/guide.xml.gz"']
    for name, legacy_id, group, url, epg_id in CHANNELS:
        tvg_id = epg_id or legacy_id
        attrs = [f'tvg-id="{tvg_id}"', f'tvg-name="{name}"']
        logo = logos.get(name)
        if logo:
            attrs.append(f'tvg-logo="{logo}"')
        attrs.append(f'group-title="{group}"')
        lines.append(f'#EXTINF:-1 {" ".join(attrs)},{name}')
        lines.append(url)
    return '\n'.join(lines) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser(description='Generate nuvio-live.m3u8 v2')
    ap.add_argument('-o', '--output', default='nuvio-live.m3u8')
    ap.add_argument('--pages-base', default=DEFAULT_PAGES_BASE)
    ap.add_argument('--logos', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logos.json'))
    args = ap.parse_args(argv)

    # sanity: unique URLs, unique tvg-ids, 29 channels
    urls = [c[3] for c in CHANNELS]
    assert len(urls) == len(set(urls)), 'duplicate stream URL'
    ids = [c[4] or c[1] for c in CHANNELS]
    assert len(ids) == len(set(ids)), 'duplicate tvg-id'
    assert len(CHANNELS) == 29, f'expected 29 channels, got {len(CHANNELS)}'

    logos = load_logos(args.logos)
    text = render_playlist(args.pages_base, logos)
    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(text)
    matched = sum(1 for c in CHANNELS if c[4])
    with_logo = sum(1 for c in CHANNELS if c[0] in logos)
    print(f"wrote {args.output}: {len(CHANNELS)} channels, EPG ids {matched}/{len(CHANNELS)}, "
          f"logos {with_logo}/{len(CHANNELS)}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
