#!/usr/bin/env python3
"""Tests for tools/verify_playlist.py (grammar + EXTX key classification)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify_playlist as vp


def write_playlist(text):
    fd, path = tempfile.mkstemp(suffix='.m3u8')
    os.write(fd, text.encode('utf-8'))
    os.close(fd)
    return path


def errors(text):
    path = write_playlist(text)
    try:
        return vp.validate_grammar(path)
    finally:
        os.unlink(path)


HEADER = '#EXTM3U\n'
BLOCK_1 = (
    '#EXTINF:-1 tvg-id="dw-english" tvg-name="DW English" group-title="News",DW English\n'
    'https://example.com/dw/index.m3u8\n'
)
BLOCK_2 = (
    '#EXTINF:-1 tvg-id="trt1" tvg-name="TRT 1" group-title="Türkiye",TRT 1\n'
    'https://example.com/trt1/master.m3u8\n'
)


class TestValidateGrammar(unittest.TestCase):
    def test_valid_fixture_passes(self):
        self.assertEqual(errors(HEADER + BLOCK_1 + BLOCK_2), [])

    def test_missing_header_fails(self):
        self.assertTrue(errors(BLOCK_1))

    def test_relative_url_fails(self):
        bad = HEADER + '#EXTINF:-1 tvg-id="x",X\nstreams/rel.m3u8\n'
        self.assertTrue(errors(bad))

    def test_duplicate_url_fails(self):
        bad = HEADER + BLOCK_1 + BLOCK_1
        self.assertTrue(errors(bad))

    def test_missing_quoted_attr_fails(self):
        bad = HEADER + '#EXTINF:-1 tvg-id=x tvg-name="X"\nhttps://example.com/x.m3u8\n'
        self.assertTrue(errors(bad))

    def test_unquoted_group_title_fails(self):
        bad = HEADER + '#EXTINF:-1 group-title=News,Name\nhttps://example.com/x.m3u8\n'
        self.assertTrue(errors(bad))

    def test_missing_display_name_fails(self):
        bad = HEADER + '#EXTINF:-1 tvg-id="x" tvg-name="Only Attr",\nhttps://example.com/x.m3u8\n'
        self.assertTrue(errors(bad))

    def test_http_url_fails(self):
        bad = HEADER + '#EXTINF:-1 tvg-id="x",X\nhttp://example.com/x.m3u8\n'
        self.assertTrue(errors(bad))

    def test_header_line_after_url_misassigns(self):
        # A header block placed after a URL applies to the *next* channel in
        # both Nuvio forks. The verifier must flag that orphan block so a
        # shipped file cannot silently misassign headers to the wrong channel.
        bad = (
            HEADER
            + '#EXTINF:-1 tvg-id="a",A\n'
            + 'https://example.com/a.m3u8\n'
            + '#EXTVLCOPT:http-referrer=https://example.com/\n'
            + '#EXTINF:-1 tvg-id="b",B\n'
            + 'https://example.com/b.m3u8\n'
        )
        errs = errors(bad)
        self.assertTrue(errs)
        self.assertTrue(any('header' in e.lower() for e in errs))

    def test_header_block_before_url_passes(self):
        good = (
            HEADER
            + '#EXTINF:-1 tvg-id="a" group-title="News",A\n'
            + '#EXTVLCOPT:http-referrer=https://example.com/\n'
            + 'https://example.com/a.m3u8\n'
        )
        self.assertEqual(errors(good), [])

    def test_wrong_referrer_spelling_fails(self):
        bad = (
            HEADER
            + '#EXTINF:-1 tvg-id="a",A\n'
            + '#EXTVLCOPT:http-referer=https://example.com/\n'
            + 'https://example.com/a.m3u8\n'
        )
        self.assertTrue(errors(bad))

    def test_kodiprop_fails(self):
        bad = (
            HEADER
            + '#EXTINF:-1 tvg-id="a",A\n'
            + '#KODIPROP:inputstream.adaptive.license_key=https://example.com/key\n'
            + 'https://example.com/a.m3u8\n'
        )
        self.assertTrue(errors(bad))

    def test_url_without_extinf_fails(self):
        bad = HEADER + 'https://example.com/orphan.m3u8\n'
        self.assertTrue(errors(bad))

    def test_name_after_first_unquoted_comma(self):
        # A comma inside a quoted attribute value must not be treated as the
        # display-name delimiter by the parser; group-title may contain one
        # as long as it stays inside quotes.
        good = (
            HEADER
            + '#EXTINF:-1 tvg-id="a" group-title="News, World",Some Name\n'
            + 'https://example.com/a.m3u8\n'
        )
        self.assertEqual(errors(good), [])


class TestClassifyKey(unittest.TestCase):
    def test_method_none_accepted(self):
        self.assertFalse(vp.classify_key('NONE', None))
        self.assertFalse(vp.classify_key('NONE', ''))

    def test_aes128_with_uri_rejected(self):
        self.assertTrue(vp.classify_key('AES-128', 'https://example.com/key.bin'))

    def test_any_other_method_is_real_drm(self):
        self.assertTrue(vp.classify_key('SAMPLE-AES', 'https://example.com/key.bin'))
        self.assertTrue(vp.classify_key('AES-128', 'https://example.com/key.bin'))


class TestPickBestVariant(unittest.TestCase):
    def test_prefers_resolution_area_before_bandwidth(self):
        variants = [
            {'resolution': '1920x1080', 'bandwidth': 9_000_000, 'uri': '1080-high'},
            {'resolution': '2560x1440', 'bandwidth': 6_000_000, 'uri': '1440-low'},
        ]
        self.assertEqual(vp._pick_best_variant(variants)['uri'], '1440-low')

    def test_same_resolution_prefers_bandwidth(self):
        variants = [
            {'resolution': '1920x1080', 'bandwidth': 3_000_000, 'uri': '1080-low'},
            {'resolution': '1920x1080', 'bandwidth': 6_000_000, 'uri': '1080-high'},
        ]
        self.assertEqual(vp._pick_best_variant(variants)['uri'], '1080-high')


class TestHeaderAndLogo(unittest.TestCase):
    def test_header_with_https_url_tvg_passes(self):
        hdr = '#EXTM3U url-tvg="https://example.github.io/repo/guide.xml.gz"\n'
        self.assertEqual(errors(hdr + BLOCK_1), [])

    def test_header_with_http_url_tvg_fails(self):
        hdr = '#EXTM3U url-tvg="http://example.github.io/repo/guide.xml.gz"\n'
        self.assertTrue(errors(hdr + BLOCK_1))

    def test_header_with_unquoted_url_tvg_fails(self):
        hdr = '#EXTM3U url-tvg=https://example.github.io/repo/guide.xml.gz\n'
        self.assertTrue(errors(hdr + BLOCK_1))

    def test_header_with_unknown_attribute_fails(self):
        hdr = '#EXTM3U url-tvg="https://example.com/g.xml.gz" foo="bar"\n'
        self.assertTrue(errors(hdr + BLOCK_1))

    def test_quoted_https_logo_passes(self):
        block = (
            '#EXTINF:-1 tvg-id="a" tvg-name="A" tvg-logo="https://example.com/a.png" group-title="News",A\n'
            'https://example.com/a.m3u8\n'
        )
        self.assertEqual(errors(HEADER + block), [])

    def test_http_logo_fails(self):
        block = (
            '#EXTINF:-1 tvg-id="a" tvg-logo="http://example.com/a.png" group-title="News",A\n'
            'https://example.com/a.m3u8\n'
        )
        self.assertTrue(errors(HEADER + block))


GUIDE_XML = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<tv generator-info-name="test">\n'
    '  <channel id="DW.de@English"><display-name>DW — English</display-name></channel>\n'
    '  <channel id="TRTHaber.tr@SD"><display-name>TRT Haber</display-name></channel>\n'
    '  <programme start="20261224200000 +0000" stop="20261224210000 +0000" channel="DW.de@English">'
    '<title>News</title></programme>\n'
    '  <programme start="20261224200000 +0000" stop="20261224210000 +0000" channel="TRTHaber.tr@SD">'
    '<title>Haber</title></programme>\n'
    '</tv>\n'
).encode('utf-8')

GUIDE_PLAYLIST = (
    '#EXTM3U url-tvg="https://example.github.io/repo/guide.xml.gz"\n'
    '#EXTINF:-1 tvg-id="DW.de@English" tvg-name="DW English" group-title="News",DW English\n'
    'https://example.com/dw/index.m3u8\n'
    '#EXTINF:-1 tvg-id="TRTHaber.tr@SD" tvg-name="TRT Haber" group-title="Türkiye",TRT Haber\n'
    'https://example.com/trt/index.m3u8\n'
)


class TestValidateGuide(unittest.TestCase):
    def make_files(self, xml_bytes=GUIDE_XML, playlist=GUIDE_PLAYLIST, raw=False):
        import gzip
        d = tempfile.mkdtemp()
        gpath = os.path.join(d, 'guide.xml' if raw else 'guide.xml.gz')
        ppath = os.path.join(d, 'p.m3u8')
        with open(gpath, 'wb') as f:
            if raw:
                f.write(xml_bytes)
            else:
                f.write(gzip.compress(xml_bytes, mtime=0))
        with open(ppath, 'w', encoding='utf-8') as f:
            f.write(playlist)
        return d, gpath, ppath

    def cleanup(self, d):
        import shutil
        shutil.rmtree(d, ignore_errors=True)

    def test_valid_gz_guide_passes(self):
        d, g, p = self.make_files()
        try:
            errs, info = vp.validate_guide(g, p)
            self.assertEqual(errs, [])
            self.assertEqual(info['channels'], 2)
            self.assertEqual(info['programmes'], 2)
            self.assertEqual(info['guide_ids_in_playlist'], 2)
        finally:
            self.cleanup(d)

    def test_valid_plain_xml_guide_passes(self):
        d, g, p = self.make_files(raw=True)
        try:
            errs, _info = vp.validate_guide(g, p)
            self.assertEqual(errs, [])
        finally:
            self.cleanup(d)

    def test_guide_channel_not_in_playlist_fails(self):
        bad = GUIDE_XML.replace(
            b'<channel id="TRTHaber.tr@SD">',
            b'<channel id="KanalD.ro@SD"><display-name>Kanal D</display-name></channel>\n'
            b'  <channel id="TRTHaber.tr@SD">'
        )
        d, g, p = self.make_files(xml_bytes=bad)
        try:
            errs, _info = vp.validate_guide(g, p)
            self.assertTrue(any('KanalD.ro@SD' in e for e in errs), errs)
        finally:
            self.cleanup(d)

    def test_programme_unknown_channel_fails(self):
        bad = GUIDE_XML.replace(b'channel="TRTHaber.tr@SD"', b'channel="Ghost.tv@SD"')
        d, g, p = self.make_files(xml_bytes=bad)
        try:
            errs, _info = vp.validate_guide(g, p)
            self.assertTrue(any('unknown guide channel' in e for e in errs), errs)
        finally:
            self.cleanup(d)

    def test_bad_xmltv_time_fails(self):
        bad = GUIDE_XML.replace(b'start="20261224200000 +0000"', b'start="2026-12-24 20:00"')
        d, g, p = self.make_files(xml_bytes=bad)
        try:
            errs, _info = vp.validate_guide(g, p)
            self.assertTrue(any('invalid/misordered XMLTV' in e for e in errs), errs)
        finally:
            self.cleanup(d)

    def test_stop_before_start_fails(self):
        bad = GUIDE_XML.replace(b'stop="20261224210000 +0000"',
                                b'stop="20261224190000 +0000"', 1)
        d, g, p = self.make_files(xml_bytes=bad)
        try:
            errs, _info = vp.validate_guide(g, p)
            self.assertTrue(any('invalid/misordered XMLTV' in e for e in errs), errs)
        finally:
            self.cleanup(d)

    def test_corrupt_gzip_fails(self):
        d, g, p = self.make_files()
        try:
            with open(g, 'wb') as f:
                f.write(b'\x1f\x8bnot really gzip' + b'x' * 300)
            errs, _info = vp.validate_guide(g, p)
            self.assertTrue(errs)
        finally:
            self.cleanup(d)

    def test_unparseable_xml_fails(self):
        d, g, p = self.make_files(xml_bytes=b'<tv><channel id="x"></tv>' + b' ' * 600)
        try:
            errs, _info = vp.validate_guide(g, p)
            self.assertTrue(any('does not parse' in e for e in errs), errs)
        finally:
            self.cleanup(d)

    def test_empty_guide_fails(self):
        d, g, p = self.make_files(xml_bytes=b'<tv></tv>' + b' ' * 600)
        try:
            errs, _info = vp.validate_guide(g, p)
            self.assertTrue(any('no <channel>' in e for e in errs), errs)
            self.assertTrue(any('no <programme>' in e for e in errs), errs)
        finally:
            self.cleanup(d)

    def test_oversized_fake_guide_fails(self):
        d, g, p = self.make_files()
        try:
            # 6 MB of zeros is not valid gzip and exceeds the compressed-size limit too.
            with open(g, 'wb') as f:
                f.write(b'\x1f\x8b' + b'\x00' * (vp.GUIDE_MAX_GZ_BYTES + 10))
            errs, _info = vp.validate_guide(g, p)
            self.assertTrue(any('outside sane range' in e for e in errs), errs)
        finally:
            self.cleanup(d)

    def test_missing_guide_file_fails(self):
        d, g, p = self.make_files()
        try:
            errs, _info = vp.validate_guide(os.path.join(d, 'nope.xml.gz'), p)
            self.assertTrue(any('cannot read guide' in e for e in errs), errs)
        finally:
            self.cleanup(d)


class TestPrunedLineup(unittest.TestCase):
    REMOVED = {
        'ABC News Australia', 'ABC News Live', 'Africanews English',
        'Bloomberg TV', 'Bloomberg TV+', 'CBS News 24/7', 'Cheddar News',
        'CNA', 'Court TV', 'DW English', 'Euronews English', 'FOX Weather',
        'France 24 English', 'LiveNOW from FOX', 'NHK World-Japan',
        'Scripps News', 'Bloomberg Originals', 'CNA Originals',
        'Documentary+', 'History & Warfare Now', 'WaterBear', '4 Fun TV',
        'CMusic', 'DJAZZ', 'Everything 80s', 'Hit List', 'Naturescape',
        "Nothin' But 90s", 'Qmusic TV', 'Soul Storm', 'Stingray Classica',
        "Today's K-Pop", 'Your Country', 'ZenLIFE', 'Antiques Road Trip',
        'Antiques Roadshow UK', 'FilmRise Classic TV', 'FilmRise Westerns',
        'Outside TV',
    }
    KEPT_GROUPS = {
        'News': {'Al Jazeera English', 'NBC News NOW', 'Sky News', 'TRT World'},
        'Türkiye': {
            'TRT 1', 'TRT 2', 'TRT Haber', 'TRT Spor', 'TRT Spor Yıldız',
            'TRT Belgesel', 'TRT Çocuk', 'TRT Müzik', 'TRT Avaz', 'TRT Arabi',
            'TRT Kurdî', 'NTV', 'Habertürk', 'Kanal D', 'Kanal 7', 'TV8',
            'Star TV', 'Show TV',
        },
        'Documentaries': {'Al Jazeera Documentary'},
        'Science & Nature': {'WildEarth', 'InWonder', 'Wonder'},
        'Sports & Outdoors': {'Red Bull TV'},
        'Kids & Family': {'KiKA', '4 Fun Kids'},
    }

    # 2026-12-29 quality pin: every channel is pinned to its highest durable
    # rendition (max pixel area, then max bandwidth). These are the exact
    # shipped URLs and the original master URLs they replace.
    PINNED = {
        'Al Jazeera English': 'https://live-hls-apps-aje-fa.getaj.net/AJE/01.m3u8',
        'TRT World': 'https://tv-trtworld.medya.trt.com.tr/master_1440.m3u8',
        'NBC News NOW': 'https://xumo-drct-nbcnn-ir8ze.fast.nbcuni.com/live/master_5.m3u8',
        'Sky News': 'https://d25w9q07b2mtmw.cloudfront.net/live/master_5.m3u8',
        'TRT 1': 'https://tv-trt1.medya.trt.com.tr/master_1440.m3u8',
        'TRT 2': 'https://tv-trt2.medya.trt.com.tr/master_1440.m3u8',
        'TRT Haber': 'https://tv-trthaber.medya.trt.com.tr/master_1440.m3u8',
        'TRT Spor': 'https://trt.daioncdn.net/trtspor/master_1440p.m3u8?app=web&platform=trtspor',
        'TRT Spor Yıldız': 'https://trt.daioncdn.net/trtspor-yildiz/master_1440p.m3u8?app=web&platform=trtspor',
        'TRT Belgesel': 'https://tv-trtbelgesel.medya.trt.com.tr/master_1440.m3u8',
        'TRT Çocuk': 'https://tv-trtcocuk.medya.trt.com.tr/master_1440.m3u8',
        'TRT Müzik': 'https://tv-trtmuzik.medya.trt.com.tr/master_1440.m3u8',
        'TRT Avaz': 'https://tv-trtavaz.medya.trt.com.tr/master_1440.m3u8',
        'TRT Arabi': 'https://tv-trtarabi.medya.trt.com.tr/master_1440.m3u8',
        'TRT Kurdî': 'https://tv-trtkurdi.medya.trt.com.tr/master_1440.m3u8',
        'NTV': 'https://dogus.daioncdn.net/ntv/ntv_1080p.m3u8?ce=3',
        'Habertürk': 'https://ciner.daioncdn.net/haberturktv/haberturktv_1080p.m3u8?app=c98ab0b0-50cc-495b-bb37-778e91f5ff5b&ce=3',
        'Kanal D': 'https://demiroren.daioncdn.net/kanald/kanald_1080p.m3u8?app=kanald_web&ce=3',
        'Kanal 7': 'https://kanal7.daioncdn.net/kanal7/kanal7_1080p.m3u8?app=f99587ad-1637-494d-8255-da35b09d17a1&ce=3',
        'TV8': 'https://tv8.daioncdn.net/tv8/tv8_1080p.m3u8?app=7ddc255a-ef47-4e81-ab14-c0e5f2949788&ce=3',
        'Star TV': 'https://dogus.daioncdn.net/startv/startv_720p.m3u8?ce=3&app=a20ac41e-bdc3-4aa1-934d-26b484480ac9',
        'Show TV': 'https://ciner.daioncdn.net/showtv/showtv_1080p.m3u8?app=4bc856ef-4c68-4a94-bc87-37dfaaa66558&ce=3',
        'Al Jazeera Documentary': 'https://live-hls-apps-ajd-fa.getaj.net/AJD/01.m3u8',
        'WildEarth': 'https://dqga3jatxofgx.cloudfront.net/WildEarth1080.m3u8',
        'InWonder': 'https://amg00861-amg00861c9-stirr-us-8243.playouts.now.amagi.tv/1080p-en/index.m3u8',
        'Wonder': 'https://wonder-samsung-uk.amagi.tv/720p-vtt/index.m3u8',
        'Red Bull TV': 'https://d1hlbgn3fph0cz.cloudfront.net/playlist_1920x1080.m3u8',
        'KiKA': 'https://kikahls.akamaized.net/hls/live/2022690/livetvkika_ww/master-1080p-5000.m3u8',
        '4 Fun Kids': 'https://stream.4fun.tv:8889/hd/kids_hd_high.m3u8',
    }
    MASTER_URLS = {
        'Al Jazeera English': 'https://live-hls-apps-aje-fa.getaj.net/AJE/index.m3u8',
        'TRT World': 'https://tv-trtworld.medya.trt.com.tr/master.m3u8',
        'NBC News NOW': 'https://xumo-drct-nbcnn-ir8ze.fast.nbcuni.com/live/master.m3u8',
        'Sky News': 'https://d25w9q07b2mtmw.cloudfront.net/live/master.m3u8',
        'TRT 1': 'https://tv-trt1.medya.trt.com.tr/master.m3u8',
        'TRT 2': 'https://tv-trt2.medya.trt.com.tr/master.m3u8',
        'TRT Haber': 'https://tv-trthaber.medya.trt.com.tr/master.m3u8',
        'TRT Spor': 'https://trt.daioncdn.net/trtspor/master.m3u8?app=web&platform=trtspor',
        'TRT Spor Yıldız': 'https://trt.daioncdn.net/trtspor-yildiz/master.m3u8?app=web&platform=trtspor',
        'TRT Belgesel': 'https://tv-trtbelgesel.medya.trt.com.tr/master.m3u8',
        'TRT Çocuk': 'https://tv-trtcocuk.medya.trt.com.tr/master.m3u8',
        'TRT Müzik': 'https://tv-trtmuzik.medya.trt.com.tr/master.m3u8',
        'TRT Avaz': 'https://tv-trtavaz.medya.trt.com.tr/master.m3u8',
        'TRT Arabi': 'https://tv-trtarabi.medya.trt.com.tr/master.m3u8',
        'TRT Kurdî': 'https://tv-trtkurdi.medya.trt.com.tr/master.m3u8',
        'NTV': 'https://dogus.daioncdn.net/ntv/ntv.m3u8?ce=3&token=e8c0dec16bf84c8cc187224d13811c0e705fd2c58b25d7ee',
        'Habertürk': 'https://ciner.daioncdn.net/haberturktv/haberturktv.m3u8?app=c98ab0b0-50cc-495b-bb37-778e91f5ff5b&ce=3',
        'Kanal D': 'https://demiroren.daioncdn.net/kanald/kanald.m3u8?app=kanald_web&ce=3',
        'Kanal 7': 'https://kanal7.daioncdn.net/kanal7/kanal7.m3u8?app=f99587ad-1637-494d-8255-da35b09d17a1&ce=3',
        'TV8': 'https://tv8.daioncdn.net/tv8/tv8.m3u8?app=7ddc255a-ef47-4e81-ab14-c0e5f2949788&ce=3',
        'Star TV': 'https://dogus.daioncdn.net/startv/startv.m3u8?ce=3&app=a20ac41e-bdc3-4aa1-934d-26b484480ac9',
        'Show TV': 'https://ciner.daioncdn.net/showtv/showtv.m3u8?ce=3&app=4bc856ef-4c68-4a94-bc87-37dfaaa66558&st=RBzhSuGauna0OGld-DJUVA&e=1664766175&tv=1',
        'Al Jazeera Documentary': 'https://live-hls-apps-ajd-fa.getaj.net/AJD/index.m3u8',
        'WildEarth': 'https://dqga3jatxofgx.cloudfront.net/WildEarth.m3u8',
        'InWonder': 'https://amg00861-amg00861c9-stirr-us-8243.playouts.now.amagi.tv/playlist.m3u8',
        'Wonder': 'https://wonder-samsung-uk.amagi.tv/playlist.m3u8',
        'Red Bull TV': 'https://d1hlbgn3fph0cz.cloudfront.net/playlist.m3u8',
        'KiKA': 'https://kika-live.ard-mcdn.de/kika/live/hls/de/master.m3u8',
        '4 Fun Kids': 'https://stream.4fun.tv:8889/hls/4fk.m3u8',
    }
    # Channels that must stay on their master because no durable static variant
    # exists (name -> master URL). Empty on 2026-12-29: all 29 were pinnable.
    MASTER_EXCEPTIONS = {}

    def test_pinned_urls_replace_masters_except_documented_exceptions(self):
        import contextlib
        import io
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import build_playlist as bp

        kept = set().union(*self.KEPT_GROUPS.values())
        self.assertEqual(set(self.PINNED) | set(self.MASTER_EXCEPTIONS), kept)
        self.assertFalse(set(self.PINNED) & set(self.MASTER_EXCEPTIONS))
        self.assertEqual(len(self.PINNED) + len(self.MASTER_EXCEPTIONS), 29)
        self.assertEqual(set(self.MASTER_URLS), kept)
        for name, url in self.PINNED.items():
            self.assertNotEqual(url, self.MASTER_URLS[name], name)
            self.assertNotIn(name, self.MASTER_EXCEPTIONS)

        d = tempfile.mkdtemp()
        out = os.path.join(d, 'nuvio-live.m3u8')
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                rc = bp.main(['-o', out])
            self.assertEqual(rc, 0)
            entries = vp.extract_entries(out)
        finally:
            import shutil
            shutil.rmtree(d, ignore_errors=True)
        by_name = dict(entries)
        self.assertEqual(len(by_name), 29)
        for name, pinned_url in self.PINNED.items():
            self.assertEqual(by_name[name], pinned_url, f'{name} must ship pinned URL')
            self.assertNotEqual(by_name[name], self.MASTER_URLS[name],
                                f'{name} still ships its master URL')
            self.assertNotIn(by_name[name], set(self.MASTER_URLS.values()),
                             f'{name} ships a master URL belonging to some channel')
        for name, master_url in self.MASTER_EXCEPTIONS.items():
            self.assertEqual(by_name[name], master_url,
                             f'{name} exception must stay on its master URL')
            self.assertNotIn(by_name[name], self.PINNED.values())
        # No master ladder entry points remain anywhere in the shipped file.
        self.assertFalse([u for u in by_name.values()
                          if u in set(self.MASTER_URLS.values())])
        self.assertFalse([u for u in by_name.values()
                          if u.split('?', 1)[0].endswith('/master.m3u8')])

    def test_build_playlist_output_has_exactly_pruned_lineup(self):
        import contextlib
        import io
        import re
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import build_playlist as bp

        kept = set().union(*self.KEPT_GROUPS.values())
        self.assertEqual(len(self.REMOVED), 39)
        self.assertEqual(len(kept), 29)
        self.assertFalse(self.REMOVED & kept)
        d = tempfile.mkdtemp()
        out = os.path.join(d, 'nuvio-live.m3u8')
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                rc = bp.main(['-o', out])
            self.assertEqual(rc, 0)
            with open(out, encoding='utf-8') as f:
                lines = f.read().splitlines()
        finally:
            import shutil
            shutil.rmtree(d, ignore_errors=True)
        extinf = [l for l in lines if l.startswith('#EXTINF:')]
        self.assertEqual(len(extinf), 29)
        names = set()
        groups = {}
        for line in extinf:
            m = re.search(r'tvg-name="([^"]+)".*group-title="([^"]+)",(.*)$', line)
            self.assertIsNotNone(m, line)
            name, group, display = m.group(1), m.group(2), m.group(3)
            self.assertEqual(name, display)
            names.add(name)
            groups.setdefault(group, set()).add(name)
        self.assertEqual(names, kept)
        self.assertEqual(groups, self.KEPT_GROUPS)
        self.assertFalse(names & self.REMOVED)
        self.assertNotIn('group-title="Music & Ambience"', '\n'.join(lines))
        self.assertNotIn('group-title="Entertainment"', '\n'.join(lines))


if __name__ == '__main__':
    unittest.main(verbosity=2)
