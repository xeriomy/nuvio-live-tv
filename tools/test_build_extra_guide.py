#!/usr/bin/env python3
"""Tests for tools/build_extra_guide.py and tools/merge_guide.py (no network)."""
import datetime
import gzip
import hashlib
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_extra_guide as bx
import merge_guide as mg

PLAYLIST = (
    '#EXTM3U url-tvg="https://example.github.io/repo/guide.xml.gz"\n'
    '#EXTINF:-1 tvg-id="trt1" tvg-name="TRT 1" group-title="Türkiye",TRT 1\n'
    'https://example.com/trt1.m3u8\n'
    '#EXTINF:-1 tvg-id="show-tv" tvg-name="Show TV" group-title="Türkiye",Show TV\n'
    'https://example.com/show.m3u8\n'
    '#EXTINF:-1 tvg-id="ntv" tvg-name="NTV" group-title="Türkiye",NTV\n'
    'https://example.com/ntv.m3u8\n'
    '#EXTINF:-1 tvg-id="NHKWorldJapan.jp@SD" tvg-name="NHK World-Japan" group-title="News",NHK World-Japan\n'
    'https://example.com/nhk.m3u8\n'
    '#EXTINF:-1 tvg-id="filmrise-classic-tv" tvg-name="FilmRise Classic TV" group-title="Entertainment",FilmRise Classic TV\n'
    'https://example.com/fr.m3u8\n'
    '#EXTINF:-1 tvg-id="filmrise-westerns" tvg-name="FilmRise Westerns" group-title="Entertainment",FilmRise Westerns\n'
    'https://example.com/frw.m3u8\n'
    '#EXTINF:-1 tvg-id="stingray-zenlife" tvg-name="ZenLIFE" group-title="Music & Ambience",ZenLIFE\n'
    'https://example.com/zen.m3u8\n'
    '#EXTINF:-1 tvg-id="DW.de@English" tvg-name="DW English" group-title="News",DW English\n'
    'https://example.com/dw.m3u8\n'
)

TURKSAT_DAY1 = {
    "k": [
        {"i": 22, "n": "TRT 1", "p": [
            {"a": "0", "b": "-", "c": "00:00", "d": "00:15"},
            {"a": "1", "b": "Yerli Dizi", "c": "23:50", "d": "00:30"},
            {"a": "2", "b": "Haber", "c": "00:15", "d": "01:00"},
        ]},
        {"i": 900, "n": "TRT 1", "p": [
            {"a": "3", "b": "DUPLICATE ENTRY", "c": "02:00", "d": "03:00"},
        ]},
        {"i": 24, "n": "Show", "p": [
            {"a": "4", "b": "Kızılcık Şerbeti", "c": "01:45", "d": "04:00"},
        ]},
        {"i": 57, "n": "NTV", "p": [
            {"a": "5", "b": "Haber Bülteni", "c": "00:00", "d": "00:55"},
        ]},
        {"i": 99, "n": "Unmapped Channel", "p": [
            {"a": "6", "b": "Something", "c": "00:00", "d": "01:00"},
        ]},
    ]
}

TURKSAT_DAY2 = {
    "k": [
        {"i": 22, "n": "TRT 1", "p": [
            {"a": "1", "b": "Yerli Dizi", "c": "00:15", "d": "01:00"},
            {"a": "7", "b": "Taşacak Bu Deniz", "c": "01:05", "d": "03:20"},
        ]},
    ]
}

NHK_DAY = {
    "data": [
        {"title": "NHK NEWSLINE", "episodeTitle": "", "description": "News desc",
         "startTime": "2026-12-27T00:00:00+09:00",
         "endTime": "2026-12-27T00:10:00+09:00"},
        {"title": "Design Ah neo", "episodeTitle": "Escape Routes",
         "description": "Design desc",
         "startTime": "2026-12-27T23:50:00+09:00",
         "endTime": "2026-12-28T00:05:00+09:00"},
    ]
}

KANYA_XML = b'''<?xml version="1.0" encoding="UTF-8"?>
<tv date="20261227">
  <channel id="FilmRiseClassicTV.us@SD"><display-name>FilmRise Classic TV</display-name></channel>
  <channel id="FilmRiseWestern.us@SD"><display-name>FilmRise Western</display-name></channel>
  <channel id="696998dfa2b623e8b20125a3"><display-name>ZenLIFE by Stingray</display-name></channel>
  <channel id="StingrayClassica.ca@SD"><display-name>Not wanted</display-name></channel>
  <programme start="20261226235641 +0000" stop="20261227002831 +0000" channel="FilmRiseClassicTV.us@SD">
    <title lang="en">Death Valley Days</title>
    <sub-title lang="en">The Courtship of Carrie Huntington</sub-title>
    <desc lang="en">A freight hauler marries a rich girl.</desc>
    <category lang="en">Classic tv</category>
  </programme>
  <programme start="20261227000000 +0000" stop="20261227010000 +0000" channel="FilmRiseWestern.us@SD">
    <title lang="en">The Rifleman</title>
  </programme>
  <programme start="20261227000000 +0000" stop="20261227040000 +0000" channel="696998dfa2b623e8b20125a3">
    <title lang="en">ZenLIFE by Stingray</title>
  </programme>
  <programme start="20261227000000 +0000" stop="20261227010000 +0000" channel="StingrayClassica.ca@SD">
    <title lang="en">Should be dropped</title>
  </programme>
</tv>
'''

BASE_XML = b'''<?xml version="1.0" encoding="UTF-8"?>
<tv generator-info-name="base" date="20261227">
  <channel id="DW.de@English"><display-name>DW English</display-name></channel>
  <programme start="20261227200000 +0000" stop="20261227210000 +0000" channel="DW.de@English">
    <title>DW News</title>
  </programme>
</tv>
'''


class TestTurksat(unittest.TestCase):
    def test_parse_day_rollover_filler_duplicates_and_unmatched(self):
        res = bx.parse_turksat_day(TURKSAT_DAY1, datetime.date(2026, 12, 27))
        progs = res['programmes']
        trt1 = [p for p in progs if p['tvg_id'] == 'trt1']
        self.assertEqual([p['title'] for p in trt1], ['Yerli Dizi', 'Haber'])
        self.assertNotIn('DUPLICATE ENTRY', [p['title'] for p in progs])
        self.assertNotIn('-', [p['title'] for p in progs])
        rollover = next(p for p in trt1 if p['title'] == 'Yerli Dizi')
        self.assertEqual(bx.fmt_xmltv(rollover['start']), '20261227235000 +0300')
        self.assertEqual(bx.fmt_xmltv(rollover['stop']), '20261228003000 +0300')
        haber = next(p for p in trt1 if p['title'] == 'Haber')
        self.assertEqual(bx.fmt_xmltv(haber['start']), '20261227001500 +0300')
        self.assertEqual(bx.fmt_xmltv(haber['stop']), '20261227010000 +0300')
        self.assertEqual([p['tvg_id'] for p in progs if p['title'] == 'Kızılcık Şerbeti'], ['show-tv'])
        self.assertIn('Unmapped Channel', res['unmatched'])
        self.assertNotIn('TRT 1', res['unmatched'])

    def test_two_days_dedupe_overlap(self):
        res = bx.parse_turksat([
            (datetime.date(2026, 12, 27), TURKSAT_DAY1),
            (datetime.date(2026, 12, 28), TURKSAT_DAY2),
        ])
        keys = [(p['tvg_id'], bx.fmt_xmltv(p['start']), p['title']) for p in res['programmes']]
        self.assertEqual(len(keys), len(set(keys)))
        trt1 = [p for p in res['programmes'] if p['tvg_id'] == 'trt1']
        self.assertEqual([p['title'] for p in trt1],
                         ['Yerli Dizi', 'Haber', 'Yerli Dizi', 'Taşacak Bu Deniz'])
        # The day-2 01:05 programme is on 2026-12-28.
        t = next(p for p in trt1 if p['title'] == 'Taşacak Bu Deniz')
        self.assertEqual(bx.fmt_xmltv(t['start']), '20261228010500 +0300')
        # Feeding the same day file twice deduplicates identical programmes.
        again = bx.parse_turksat([
            (datetime.date(2026, 12, 27), TURKSAT_DAY1),
            (datetime.date(2026, 12, 27), TURKSAT_DAY1),
        ])
        self.assertEqual(len(again['programmes']), 4)  # 2 TRT 1 + Show + NTV


class TestNHK(unittest.TestCase):
    def test_parse_times_offsets_and_fields(self):
        res = bx.parse_nhk([NHK_DAY])
        progs = res['programmes']
        self.assertEqual(len(progs), 2)
        self.assertEqual(progs[0]['tvg_id'], 'NHKWorldJapan.jp@SD')
        self.assertEqual(bx.fmt_xmltv(progs[0]['start']), '20261227000000 +0900')
        self.assertEqual(bx.fmt_xmltv(progs[0]['stop']), '20261227001000 +0900')
        self.assertEqual(progs[1]['sub_title'], 'Escape Routes')
        self.assertEqual(bx.fmt_xmltv(progs[1]['stop']), '20261228000500 +0900')
        self.assertEqual(progs[1]['desc'], 'Design desc')


class TestKanya(unittest.TestCase):
    def test_extract_and_remap_only_three_channels(self):
        res = bx.parse_kanya(gzip.compress(KANYA_XML, mtime=0))
        ids = {p['tvg_id'] for p in res['programmes']}
        self.assertEqual(ids, {'filmrise-classic-tv', 'filmrise-westerns', 'stingray-zenlife'})
        self.assertNotIn('StingrayClassica.ca@SD', ids)
        self.assertEqual(sorted(res['matched']),
                         ['filmrise-classic-tv', 'filmrise-westerns', 'stingray-zenlife'])
        classic = next(p for p in res['programmes'] if p['tvg_id'] == 'filmrise-classic-tv')
        self.assertEqual(classic['title'], 'Death Valley Days')
        # Rich metadata children are preserved.
        tags = [c.tag for c in classic['children']]
        self.assertIn('sub-title', tags)
        self.assertIn('category', tags)


class TestBuildExtraXml(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.pl = os.path.join(self.dir, 'playlist.m3u8')
        with open(self.pl, 'w', encoding='utf-8') as f:
            f.write(PLAYLIST)
        self.channels = bx.load_playlist_channels(self.pl)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def _results(self):
        return {
            'turksat': bx.parse_turksat([(datetime.date(2026, 12, 27), TURKSAT_DAY1)]),
            'nhk': bx.parse_nhk([NHK_DAY]),
            'kanya': bx.parse_kanya(KANYA_XML),
        }

    def test_display_names_from_playlist_and_unknown_ids_dropped(self):
        results = self._results()
        results['turksat']['programmes'].append({
            'tvg_id': 'not-in-playlist', 'start': datetime.datetime(2026, 12, 27, tzinfo=bx.TURKSAT_TZ),
            'stop': datetime.datetime(2026, 12, 27, 1, tzinfo=bx.TURKSAT_TZ),
            'title': 'Ghost', 'sub_title': '', 'desc': '',
        })
        xml_bytes, stats = bx.build_extra_xml(results, self.channels)
        root = ET.fromstring(xml_bytes)
        ch_names = {c.get('id'): c.find('display-name').text for c in root.findall('channel')}
        self.assertEqual(ch_names['trt1'], 'TRT 1')
        self.assertEqual(ch_names['show-tv'], 'Show TV')
        self.assertEqual(ch_names['NHKWorldJapan.jp@SD'], 'NHK World-Japan')
        self.assertEqual(ch_names['filmrise-classic-tv'], 'FilmRise Classic TV')
        self.assertEqual(ch_names['stingray-zenlife'], 'ZenLIFE')
        self.assertNotIn('not-in-playlist', ch_names)
        self.assertEqual(stats['dropped_unknown_ids'], ['not-in-playlist'])
        # Every programme channel exists and times are valid XMLTV with offsets.
        programme_channels = {p.get('channel') for p in root.findall('programme')}
        self.assertTrue(programme_channels <= set(ch_names))
        for p in root.findall('programme'):
            self.assertRegex(p.get('start'), r'^\d{14} [+-]\d{4}$')
            self.assertRegex(p.get('stop'), r'^\d{14} [+-]\d{4}$')
        # Türksat uses +0300 and NHK uses +0900 offsets.
        offsets = {p.get('start')[-5:] for p in root.findall('programme')
                   if p.get('channel') in ('trt1', 'NHKWorldJapan.jp@SD')}
        self.assertIn('+0300', offsets)
        self.assertIn('+0900', offsets)
        self.assertEqual(stats['channels'], 7)  # trt1, show-tv, ntv, NHK, 3 kanya

    def test_collect_sources_skips_sources_with_no_playlist_channels(self):
        pl = os.path.join(self.dir, 'tr_pruned.m3u8')
        with open(pl, 'w', encoding='utf-8') as f:
            f.write(PLAYLIST.split('#EXTINF:-1 tvg-id="NHKWorldJapan.jp@SD"')[0])
            f.write('#EXTINF:-1 tvg-id="DW.de@English" tvg-name="DW English" group-title="News",DW English\n')
            f.write('https://example.com/dw.m3u8\n')
        channels = bx.load_playlist_channels(pl)
        requested = []

        def fake_fetch(url):
            requested.append(url)
            if 'turksatkablo' in url:
                day = 27 if url.endswith('/27.json') else 28
                import json
                return json.dumps(TURKSAT_DAY1 if day == 27 else TURKSAT_DAY2).encode()
            raise AssertionError(f'unexpected fetch for absent source: {url}')

        logs = []
        results, failures = bx.collect_sources(
            channels, datetime.date(2026, 12, 27), fetcher=fake_fetch, log=logs.append)
        self.assertEqual(sorted(results), ['turksat'])
        self.assertEqual(failures, {})
        self.assertTrue(all('turksatkablo' in u for u in requested))
        self.assertTrue(any('source nhk: SKIPPED' in line for line in logs))
        self.assertTrue(any('source kanya: SKIPPED' in line for line in logs))

    def test_deterministic_output(self):
        results = self._results()
        xml1, _ = bx.build_extra_xml(results, self.channels)
        xml2, _ = bx.build_extra_xml(results, self.channels)
        self.assertEqual(xml1, xml2)
        out = os.path.join(self.dir, 'extra.xml.gz')
        bx.write_gzip_deterministic(out, xml1)
        with open(out, 'rb') as f:
            first = f.read()
        bx.write_gzip_deterministic(out, xml2)
        with open(out, 'rb') as f:
            second = f.read()
        self.assertEqual(first, second)
        self.assertEqual(first[4:8], b'\x00\x00\x00\x00')
        self.assertEqual(hashlib.sha256(first).hexdigest(),
                         hashlib.sha256(second).hexdigest())

    def test_collect_sources_tolerates_partial_failure(self):
        def fake_fetch(url):
            if 'turksatkablo' in url:
                day = 27 if url.endswith('/27.json') else 28
                import json
                return json.dumps(TURKSAT_DAY1 if day == 27 else TURKSAT_DAY2).encode()
            raise RuntimeError('blocked in test')
        logs = []
        results, failures = bx.collect_sources(
            self.channels, datetime.date(2026, 12, 27), fetcher=fake_fetch, log=logs.append)
        self.assertEqual(sorted(results), ['turksat'])
        self.assertEqual(sorted(failures), ['kanya', 'nhk'])
        self.assertTrue(any('turksat: OK' in line for line in logs))
        self.assertTrue(any('nhk: FAILED' in line for line in logs))

    def test_all_sources_fail_no_output(self):
        out = os.path.join(self.dir, 'extra.xml.gz')
        with open(out, 'wb') as f:
            f.write(b'stale')
        with mock.patch.object(bx, 'fetch_url', side_effect=RuntimeError('geo-blocked')):
            rc = bx.main(['-p', self.pl, '-o', out, '--date', '2026-12-27'])
        self.assertEqual(rc, 1)
        self.assertFalse(os.path.exists(out))


class TestMergeGuide(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.pl = os.path.join(self.dir, 'playlist.m3u8')
        self.base = os.path.join(self.dir, 'base.xml.gz')
        self.extra = os.path.join(self.dir, 'extra.xml.gz')
        self.out = os.path.join(self.dir, 'guide.xml.gz')
        with open(self.pl, 'w', encoding='utf-8') as f:
            f.write(PLAYLIST)
        with open(self.base, 'wb') as f:
            f.write(gzip.compress(BASE_XML, mtime=0))
        channels = bx.load_playlist_channels(self.pl)
        results = {
            'turksat': bx.parse_turksat([(datetime.date(2026, 12, 27), TURKSAT_DAY1)]),
            'nhk': bx.parse_nhk([NHK_DAY]),
            'kanya': bx.parse_kanya(KANYA_XML),
        }
        xml_bytes, _ = bx.build_extra_xml(results, channels)
        with open(self.extra, 'wb') as f:
            f.write(gzip.compress(xml_bytes, mtime=0))

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_merge_channels_programmes_deterministic(self):
        stats = mg.merge_guides(self.base, self.extra, self.pl, self.out)
        with open(self.out, 'rb') as f:
            root = ET.fromstring(gzip.decompress(f.read()))
        ids = [c.get('id') for c in root.findall('channel')]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids, ['DW.de@English', 'trt1', 'show-tv', 'ntv',
                               'NHKWorldJapan.jp@SD', 'filmrise-classic-tv',
                               'filmrise-westerns', 'stingray-zenlife'])
        self.assertEqual(stats['channels'], 8)
        self.assertEqual(stats['base_channels'], 1)
        self.assertEqual(stats['extra_channels'], 7)
        self.assertTrue({p.get('channel') for p in root.findall('programme')} <= set(ids))
        with open(self.out, 'rb') as f:
            first = f.read()
        mg.merge_guides(self.base, self.extra, self.pl, self.out)
        with open(self.out, 'rb') as f:
            second = f.read()
        self.assertEqual(first, second)
        self.assertEqual(first[4:8], b'\x00\x00\x00\x00')

    def test_base_wins_on_overlapping_channel_id(self):
        # Add a same-id channel to extra; base keeps its channel + programme.
        with gzip.open(self.extra, 'rb') as f:
            extra_root = ET.parse(f).getroot()
        c = ET.SubElement(extra_root, 'channel', id='DW.de@English')
        ET.SubElement(c, 'display-name').text = 'DW English'
        p = ET.SubElement(extra_root, 'programme',
                          start='20261227210000 +0000', stop='20261227220000 +0000',
                          channel='DW.de@English')
        ET.SubElement(p, 'title').text = 'DW Extra'
        with open(self.extra, 'wb') as f:
            f.write(gzip.compress(ET.tostring(extra_root), mtime=0))
        stats = mg.merge_guides(self.base, self.extra, self.pl, self.out)
        with open(self.out, 'rb') as f:
            root = ET.fromstring(gzip.decompress(f.read()))
        self.assertEqual([c.get('id') for c in root.findall('channel')].count('DW.de@English'), 1)
        dw_titles = [p.find('title').text for p in root.findall('programme')
                     if p.get('channel') == 'DW.de@English']
        self.assertEqual(dw_titles, ['DW News'])
        self.assertEqual(stats['channels'], 8)

    def test_duplicate_channel_in_extra_errors(self):
        extra_root = ET.parse(gzip.open(self.extra)).getroot()
        c = ET.SubElement(extra_root, 'channel', id='trt1')
        ET.SubElement(c, 'display-name').text = 'Dup'
        with open(self.extra, 'wb') as f:
            f.write(gzip.compress(ET.tostring(extra_root), mtime=0))
        with self.assertRaises(ValueError):
            mg.merge_guides(self.base, self.extra, self.pl, self.out)

    def test_guide_channel_not_in_playlist_errors(self):
        bad = BASE_XML.replace(b'DW.de@English', b'NotInPlaylist@SD')
        with open(self.base, 'wb') as f:
            f.write(gzip.compress(bad, mtime=0))
        with self.assertRaises(ValueError):
            mg.merge_guides(self.base, self.extra, self.pl, self.out)

    def test_orphan_programme_errors(self):
        bad = BASE_XML.replace(
            b'<channel id="DW.de@English"><display-name>DW English</display-name></channel>',
            b'')
        with open(self.base, 'wb') as f:
            f.write(gzip.compress(bad, mtime=0))
        with self.assertRaises(ValueError):
            mg.merge_guides(self.base, self.extra, self.pl, self.out)

    def test_loss_guard_ignores_channels_pruned_from_playlist(self):
        prev = os.path.join(self.dir, 'prev.xml.gz')
        prev_xml = b'''<tv>
 <channel id="DW.de@English"><display-name>DW English</display-name></channel>
 <channel id="trt1"><display-name>TRT 1</display-name></channel>
 <channel id="removed-channel"><display-name>Removed</display-name></channel>
 <programme start="20261227200000 +0000" stop="20261227210000 +0000" channel="DW.de@English">
  <title>DW News</title></programme>
 <programme start="20261227000000 +0300" stop="20261227010000 +0300" channel="trt1">
  <title>Old</title></programme>
 <programme start="20261227000000 +0300" stop="20261227010000 +0300" channel="removed-channel">
  <title>Gone</title></programme>
</tv>'''
        with open(prev, 'wb') as f:
            f.write(gzip.compress(prev_xml, mtime=0))
        stats = mg.merge_guides(self.base, self.extra, self.pl, self.out,
                                previous_path=prev)
        self.assertTrue(os.path.exists(self.out))
        with open(self.out, 'rb') as f:
            root = ET.fromstring(gzip.decompress(f.read()))
        ids = [c.get('id') for c in root.findall('channel')]
        self.assertNotIn('removed-channel', ids)
        self.assertIn('trt1', ids)
        self.assertGreater(stats['channels'], 0)

    def test_loss_guard_refuses_dropped_channel_and_keeps_output_untouched(self):
        prev = os.path.join(self.dir, 'prev.xml.gz')
        # Previous guide covered DW + trt1; make new extra miss trt1.
        prev_xml = b'''<tv>
 <channel id="DW.de@English"><display-name>DW English</display-name></channel>
 <channel id="trt1"><display-name>TRT 1</display-name></channel>
 <programme start="20261227200000 +0000" stop="20261227210000 +0000" channel="DW.de@English">
  <title>DW News</title></programme>
 <programme start="20261227000000 +0300" stop="20261227010000 +0300" channel="trt1">
  <title>Old</title></programme>
</tv>'''
        with open(prev, 'wb') as f:
            f.write(gzip.compress(prev_xml, mtime=0))
        channels = bx.load_playlist_channels(self.pl)
        results = {
            'nhk': bx.parse_nhk([NHK_DAY]),
        }
        xml_bytes, _ = bx.build_extra_xml(results, channels)
        with open(self.extra, 'wb') as f:
            f.write(gzip.compress(xml_bytes, mtime=0))
        with self.assertRaises(ValueError) as ctx:
            mg.merge_guides(self.base, self.extra, self.pl, self.out, previous_path=prev)
        self.assertIn('trt1', str(ctx.exception))
        self.assertFalse(os.path.exists(self.out))


if __name__ == '__main__':
    unittest.main(verbosity=2)
