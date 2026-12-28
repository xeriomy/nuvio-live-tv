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
CHANNELS = [
    # ---- News (4) ----
    ('Al Jazeera English', 'al-jazeera-english', 'News',
     'https://live-hls-apps-aje-fa.getaj.net/AJE/index.m3u8',
     'AlJazeera.qa@English'),
    ('TRT World', 'trt-world', 'News',
     'https://tv-trtworld.medya.trt.com.tr/master.m3u8',
     None),
    ('NBC News NOW', 'nbc-news-now', 'News',
     'https://xumo-drct-nbcnn-ir8ze.fast.nbcuni.com/live/master.m3u8',
     'NBCNewsNOW.us@SD'),
    ('Sky News', 'sky-news', 'News',
     'https://d25w9q07b2mtmw.cloudfront.net/live/master.m3u8',
     'SkyNews.ie@SD'),

    # ---- Türkiye (18) ----
    ('TRT 1', 'trt1', 'Türkiye',
     'https://tv-trt1.medya.trt.com.tr/master.m3u8', None),
    ('TRT 2', 'trt2', 'Türkiye',
     'https://tv-trt2.medya.trt.com.tr/master.m3u8', None),
    ('TRT Haber', 'trt-haber', 'Türkiye',
     'https://tv-trthaber.medya.trt.com.tr/master.m3u8', 'TRTHaber.tr@SD'),
    ('TRT Spor', 'trt-spor', 'Türkiye',
     'https://trt.daioncdn.net/trtspor/master.m3u8?app=web&platform=trtspor', None),
    ('TRT Spor Yıldız', 'trt-spor-yildiz', 'Türkiye',
     'https://trt.daioncdn.net/trtspor-yildiz/master.m3u8?app=web&platform=trtspor', None),
    ('TRT Belgesel', 'trt-belgesel', 'Türkiye',
     'https://tv-trtbelgesel.medya.trt.com.tr/master.m3u8', None),
    ('TRT Çocuk', 'trt-cocuk', 'Türkiye',
     'https://tv-trtcocuk.medya.trt.com.tr/master.m3u8', None),
    ('TRT Müzik', 'trt-muzik', 'Türkiye',
     'https://tv-trtmuzik.medya.trt.com.tr/master.m3u8', None),
    ('TRT Avaz', 'trt-avaz', 'Türkiye',
     'https://tv-trtavaz.medya.trt.com.tr/master.m3u8', None),
    ('TRT Arabi', 'trt-arabi', 'Türkiye',
     'https://tv-trtarabi.medya.trt.com.tr/master.m3u8', None),
    ('TRT Kurdî', 'trt-kurdi', 'Türkiye',
     'https://tv-trtkurdi.medya.trt.com.tr/master.m3u8', None),
    ('NTV', 'ntv', 'Türkiye',
     'https://dogus.daioncdn.net/ntv/ntv.m3u8?ce=3&token=e8c0dec16bf84c8cc187224d13811c0e705fd2c58b25d7ee', None),
    ('Habertürk', 'haberturk', 'Türkiye',
     'https://ciner.daioncdn.net/haberturktv/haberturktv.m3u8?app=c98ab0b0-50cc-495b-bb37-778e91f5ff5b&ce=3', None),
    ('Kanal D', 'kanal-d', 'Türkiye',
     'https://demiroren.daioncdn.net/kanald/kanald.m3u8?app=kanald_web&ce=3', None),
    ('Kanal 7', 'kanal-7', 'Türkiye',
     'https://kanal7.daioncdn.net/kanal7/kanal7_1080p.m3u8?app=f99587ad-1637-494d-8255-da35b09d17a1&ce=3', None),
    ('TV8', 'tv8', 'Türkiye',
     'https://tv8.daioncdn.net/tv8/tv8.m3u8?app=7ddc255a-ef47-4e81-ab14-c0e5f2949788&ce=3', None),
    ('Star TV', 'star-tv', 'Türkiye',
     'https://dogus.daioncdn.net/startv/startv.m3u8?ce=3&app=a20ac41e-bdc3-4aa1-934d-26b484480ac9', None),
    # Official live page https://www.showtv.com.tr/canli-yayin re-fetched 2026-12-24:
    # still embeds this exact URL (stale-looking e/st pair is ignored by the CDN).
    ('Show TV', 'show-tv', 'Türkiye',
     'https://ciner.daioncdn.net/showtv/showtv.m3u8?ce=3&app=4bc856ef-4c68-4a94-bc87-37dfaaa66558&st=RBzhSuGauna0OGld-DJUVA&e=1664766175&tv=1', None),

    # ---- Documentaries (1) ----
    ('Al Jazeera Documentary', 'al-jazeera-documentary', 'Documentaries',
     'https://live-hls-apps-ajd-fa.getaj.net/AJD/index.m3u8', None),

    # ---- Science & Nature (3) ----
    ('WildEarth', 'wildearth', 'Science & Nature',
     'https://dqga3jatxofgx.cloudfront.net/WildEarth.m3u8', 'WildEarth.za@SD'),
    ('InWonder', 'inwonder', 'Science & Nature',
     'https://amg00861-amg00861c9-stirr-us-8243.playouts.now.amagi.tv/playlist.m3u8',
     'InWonder.nl@SD'),
    ('Wonder', 'wonder', 'Science & Nature',
     'https://wonder-samsung-uk.amagi.tv/playlist.m3u8', 'Wonder.uk@SD'),

    # ---- Sports & Outdoors (1) ----
    ('Red Bull TV', 'red-bull-tv', 'Sports & Outdoors',
     'https://d1hlbgn3fph0cz.cloudfront.net/playlist.m3u8', 'RedBullTV.at@US'),

    # ---- Kids & Family (2) ----
    ('KiKA', 'kika', 'Kids & Family',
     'https://kika-live.ard-mcdn.de/kika/live/hls/de/master.m3u8', 'KiKA.de@SD'),
    ('4 Fun Kids', '4-fun-kids', 'Kids & Family',
     'https://stream.4fun.tv:8889/hls/4fk.m3u8', None),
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
