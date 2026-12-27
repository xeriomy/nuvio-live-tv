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
CHANNELS = [
    # ---- News (20) ----
    ('France 24 English', 'france24-english', 'News',
     'https://live.france24.com/hls/live/2037218-b/F24_EN_HI_HLS/master_5000.m3u8',
     'France24.fr@English'),
    ('DW English', 'dw-english', 'News',
     'https://dwamdstream102.akamaized.net/hls/live/2015525/dwstream102/master.m3u8',
     'DW.de@English'),
    ('Al Jazeera English', 'al-jazeera-english', 'News',
     'https://live-hls-apps-aje-fa.getaj.net/AJE/index.m3u8',
     'AlJazeera.qa@English'),
    ('NHK World-Japan', 'nhk-world-japan', 'News',
     'https://masterpl.hls.nhkworld.jp/hls/w/live/smarttv.m3u8',
     'NHKWorldJapan.jp@SD'),
    ('CNA', 'cna', 'News',
     'https://d2e1asnsl7br7b.cloudfront.net/7782e205e72f43aeb4a48ec97f66ebbe/index.m3u8',
     'CNA.sg@SD'),
    ('TRT World', 'trt-world', 'News',
     'https://tv-trtworld.medya.trt.com.tr/master.m3u8',
     None),
    ('ABC News Australia', 'abc-news-australia', 'News',
     'https://abc-news-dmd-streams-1.akamaized.net/out/v1/abc83881886746b0802dc3e7ca2bc792/index.m3u8',
     'ABCNews.au@Sydney'),
    ('ABC News Live', 'abc-news-live', 'News',
     'https://abcnews-livestreams.akamaized.net/out/v1/42a9b78d0a1f4b6599bbdfb1ae512bc4/abcn-live-01-cmaf-manifest/abcn-live-01-index.m3u8',
     'ABCNewsLive.us@SD'),
    ('CBS News 24/7', 'cbs-news-247', 'News',
     'https://cbsn-us.cbsnstream.cbsnews.com/out/v1/55a8648e8f134e82a470f83d562deeca/master.m3u8',
     'CBSNews247.us@SD'),
    ('NBC News NOW', 'nbc-news-now', 'News',
     'https://xumo-drct-nbcnn-ir8ze.fast.nbcuni.com/live/master.m3u8',
     'NBCNewsNOW.us@SD'),
    ('Sky News', 'sky-news', 'News',
     'https://d25w9q07b2mtmw.cloudfront.net/live/master.m3u8',
     'SkyNews.ie@SD'),
    ('Euronews English', 'euronews-english', 'News',
     'https://cdn-euronews.akamaized.net/live/eds/euronews-en/25002/index.m3u8',
     'EuronewsEnglish.fr@SD'),
    ('Africanews English', 'africanews-english', 'News',
     'https://cdn-euronews.akamaized.net/live/eds/africanews-en/25049/index.m3u8',
     None),
    ('LiveNOW from FOX', 'livenow-from-fox', 'News',
     'https://amg00488-foxdigital-livenowbyfox-lgus-y0a81.amagi.tv/playlist/amg00488-foxdigital-livenowbyfox-lgus/playlist.m3u8',
     'LiveNOWfromFOX.us@SD'),
    ('Scripps News', 'scripps-news', 'News',
     'https://c58daada.wurl.com/master/f36d25e7e52f1ba8d7e56eb859c636563214f541/Vml6aW9fU2NyaXBwc05ld3NfSExT/playlist.m3u8',
     'ScrippsNews.us@SD'),
    ('Bloomberg TV', 'bloomberg-tv', 'News',
     'https://www.bloomberg.com/media-manifest/streams/us.m3u8',
     'BloombergTV.us@US'),
    ('Bloomberg TV+', 'bloomberg-tv-plus', 'News',
     'https://bloomberg.com/media-manifest/streams/phoenix-us.m3u8',
     'BloombergTV.us@Plus'),
    ('FOX Weather', 'fox-weather', 'News',
     'https://247wlive.foxweather.com/stream/index.m3u8',
     'FoxWeather.us@SD'),
    ('Court TV', 'court-tv', 'News',
     'https://cdn-uw2-prod.tsv2.amagi.tv/linear/amg01438-ewscrippscompan-courttv-tablo/playlist.m3u8',
     'CourtTV.us@SD'),
    ('Cheddar News', 'cheddar-news', 'News',
     'https://hls.livecdn.io/cheddar.com/cheddar/playlist.m3u8',
     'CheddarNews.us@SD'),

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

    # ---- Documentaries (6) ----
    ('Al Jazeera Documentary', 'al-jazeera-documentary', 'Documentaries',
     'https://live-hls-apps-ajd-fa.getaj.net/AJD/index.m3u8', None),
    ('Bloomberg Originals', 'bloomberg-originals', 'Documentaries',
     'https://www.bloomberg.com/media-manifest/streams/originals-global.m3u8',
     'BloombergOriginals.us@SD'),
    ('CNA Originals', 'cna-originals', 'Documentaries',
     'https://amg01082-cna-amg01082c1-vidaa-gb-7580.playouts.now.amagi.tv/playlist.m3u8', None),
    ('Documentary+', 'documentary-plus', 'Documentaries',
     'https://ef79b15c8c7c46c7a9de9d33001dbd07.mediatailor.us-west-2.amazonaws.com/v1/master/ba62fe743df0fe93366eba3a257d792884136c7f/LINEAR-859-DOCUMENTARYPLUS-DOCUMENTARYPLUS/mt/documentaryplus/859/hls/master/playlist.m3u8',
     'DocumentaryPlus.us@US'),
    ('History & Warfare Now', 'history-and-warfare-now', 'Documentaries',
     'https://d1nzda2a2b3swt.cloudfront.net/History_Warfare_Now.m3u8', None),
    ('WaterBear', 'waterbear', 'Documentaries',
     'https://waterbear-waterbear-rakuten.amagi.tv/playlist.m3u8',
     'WaterBear.ch@SD'),

    # ---- Music & Ambience (13) ----
    ('Stingray Classica', 'stingray-classica', 'Music & Ambience',
     'https://lotus.stingray.com/manifest/classica-cla008-montreal/samsungtvplus/master.m3u8',
     'StingrayClassica.ca@SD'),
    ('CMusic', 'stingray-cmusic', 'Music & Ambience',
     'https://lotus.stingray.com/manifest/cmusic-cme001-montreal/samsungtvplus/master.m3u8', None),
    ('DJAZZ', 'stingray-djazz', 'Music & Ambience',
     'https://lotus.stingray.com/manifest/djazz-djaads-montreal/samsungtvplus/master.m3u8',
     'StingrayDJAZZ.ca@SD'),
    ('Everything 80s', 'stingray-everything-80s', 'Music & Ambience',
     'https://lotus.stingray.com/manifest/ose-128ads-montreal/samsungtvplus/master.m3u8', None),
    ('Hit List', 'stingray-hit-list', 'Music & Ambience',
     'https://lotus.stingray.com/manifest/ose-107ads-montreal/samsungtvplus/master.m3u8',
     'StingrayHitList.ca@SD'),
    ("Nothin' But 90s", 'stingray-nothin-but-90s', 'Music & Ambience',
     'https://lotus.stingray.com/manifest/ose-142ads-montreal/samsungtvplus/master.m3u8',
     'StingrayNothinBut90s.ca@SD'),
    ('Soul Storm', 'stingray-soul-storm', 'Music & Ambience',
     'https://lotus.stingray.com/manifest/ose-134ads-montreal/samsungtvplus/master.m3u8',
     'StingraySoulStorm.ca@SD'),
    ('Your Country', 'stingray-your-country', 'Music & Ambience',
     'https://lotus.stingray.com/manifest/ose-108ads-montreal/samsungtvplus/master.m3u8', None),
    ("Today's K-Pop", 'stingray-todays-kpop', 'Music & Ambience',
     'https://lotus.stingray.com/manifest/ose-317ads-montreal/samsungtvplus/master.m3u8',
     'StingrayTodaysKPop.ca@SD'),
    ('Naturescape', 'stingray-naturescape', 'Music & Ambience',
     'https://lotus.stingray.com/manifest/naturescape-a003-montreal/samsungtvplus/master.m3u8',
     'StingrayNaturescape.ca@SD'),
    ('ZenLIFE', 'stingray-zenlife', 'Music & Ambience',
     'https://lotus.stingray.com/manifest/zenlife-zen001-montreal/samsungtvplus/master.m3u8', None),
    ('4 Fun TV', '4-fun-tv', 'Music & Ambience',
     'https://stream.4fun.tv:8888/hls/4f.m3u8', None),
    ('Qmusic TV', 'qmusic-tv', 'Music & Ambience',
     'https://stream.qmusic.nl/qmusic/videohls.m3u8', None),

    # ---- Science & Nature (3) ----
    ('WildEarth', 'wildearth', 'Science & Nature',
     'https://dqga3jatxofgx.cloudfront.net/WildEarth.m3u8', 'WildEarth.za@SD'),
    ('InWonder', 'inwonder', 'Science & Nature',
     'https://amg00861-amg00861c9-stirr-us-8243.playouts.now.amagi.tv/playlist.m3u8',
     'InWonder.nl@SD'),
    ('Wonder', 'wonder', 'Science & Nature',
     'https://wonder-samsung-uk.amagi.tv/playlist.m3u8', 'Wonder.uk@SD'),

    # ---- Entertainment (4) ----
    ('FilmRise Westerns', 'filmrise-westerns', 'Entertainment',
     'https://dz05z8iljgvbe.cloudfront.net/master.m3u8', None),
    ('FilmRise Classic TV', 'filmrise-classic-tv', 'Entertainment',
     'https://d2tv4k5moji5m7.cloudfront.net/v1/master/3722c60a815c199d9c0ef36c5b73da68a62b09d1/cc-lu4pzh9l4b57p/master.m3u8', None),
    ('Antiques Road Trip', 'antiques-road-trip', 'Entertainment',
     'https://d3v8uchko88gmi.cloudfront.net/PBSART_GB.m3u8',
     'AntiquesRoadTrip.us@SD'),
    ('Antiques Roadshow UK', 'antiques-roadshow-uk', 'Entertainment',
     'https://dbbg0ax8bgo7d.cloudfront.net/playlist.m3u8',
     'AntiquesRoadshowUK.us@SD'),

    # ---- Sports & Outdoors (2) ----
    ('Red Bull TV', 'red-bull-tv', 'Sports & Outdoors',
     'https://d1hlbgn3fph0cz.cloudfront.net/playlist.m3u8', 'RedBullTV.at@US'),
    ('Outside TV', 'outside-tv', 'Sports & Outdoors',
     'https://desdobebr2wri.cloudfront.net/Outside.m3u8', 'OutsideTV.us@SD'),

    # ---- Kids & Family (2) ----
    ('KiKA', 'kika', 'Kids & Family',
     'https://kika-live.ard-mcdn.de/kika/live/hls/de/master.m3u8', None),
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

    # sanity: unique URLs, unique tvg-ids, 68 channels
    urls = [c[3] for c in CHANNELS]
    assert len(urls) == len(set(urls)), 'duplicate stream URL'
    ids = [c[4] or c[1] for c in CHANNELS]
    assert len(ids) == len(set(ids)), 'duplicate tvg-id'
    assert len(CHANNELS) == 68, f'expected 68 channels, got {len(CHANNELS)}'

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
