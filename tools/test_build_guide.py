#!/usr/bin/env python3
"""Tests for tools/build_guide.py (XMLTV subset matching + deterministic gzip)."""
import gzip
import hashlib
import os
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_guide as bg

UPSTREAM = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<tv date="20261224183305 +0000" generator-info-name="Broadcast Atlas">\n'
    '  <channel id="DW.de@English"><display-name>DW — English</display-name></channel>\n'
    '  <channel id="KanalD.ro@SD"><display-name>Kanal D</display-name></channel>\n'
    '  <channel id="TRTHaber.tr@SD"><display-name>TRT Haber</display-name></channel>\n'
    '  <channel id="SkyNews.ie@SD"><display-name>Sky News</display-name></channel>\n'
    '  <channel id="ded5da95-9ee2-418e-a247-b3248a4c705e"><display-name>Bloomberg TV</display-name></channel>\n'
    '  <channel id="BloombergTV.us@US"><display-name>Bloomberg TV</display-name></channel>\n'
    '  <channel id="Other.us@SD"><display-name>Other</display-name></channel>\n'
    '  <programme start="20261224200000 +0000" stop="20261224210000 +0000" channel="DW.de@English"><title>DW</title></programme>\n'
    '  <programme start="20261224200000 +0000" stop="20261224210000 +0000" channel="KanalD.ro@SD"><title>RO</title></programme>\n'
    '  <programme start="20261224200000 +0000" stop="20261224210000 +0000" channel="TRTHaber.tr@SD"><title>TRT</title></programme>\n'
    '  <programme start="20261224200000 +0000" stop="20261224210000 +0000" channel="SkyNews.ie@SD"><title>Sky</title></programme>\n'
    '  <programme start="20261224200000 +0000" stop="20261224210000 +0000" channel="BloombergTV.us@US"><title>BB</title></programme>\n'
    '  <programme start="20261224200000 +0000" stop="20261224210000 +0000" channel="Other.us@SD"><title>Other</title></programme>\n'
    '</tv>\n'
).encode('utf-8')

PLAYLIST = (
    '#EXTM3U url-tvg="https://example.github.io/repo/guide.xml.gz"\n'
    '#EXTINF:-1 tvg-id="DW.de@English" tvg-name="DW English" group-title="News",DW English\n'
    'https://example.com/dw.m3u8\n'
    '#EXTINF:-1 tvg-id="kanal-d" tvg-name="Kanal D" group-title="Türkiye",Kanal D\n'
    'https://example.com/kd.m3u8\n'
    '#EXTINF:-1 tvg-id="kanal-7" tvg-name="Kanal 7" group-title="Türkiye",Kanal 7\n'
    'https://example.com/k7.m3u8\n'
    '#EXTINF:-1 tvg-id="trt-haber" tvg-name="TRT Haber" group-title="Türkiye",TRT Haber\n'
    'https://example.com/trt.m3u8\n'
    '#EXTINF:-1 tvg-id="sky-news" tvg-name="Sky News" group-title="News",Sky News\n'
    'https://example.com/sky.m3u8\n'
    '#EXTINF:-1 tvg-id="bloomberg-tv" tvg-name="Bloomberg TV" group-title="News",Bloomberg TV\n'
    'https://example.com/bb.m3u8\n'
    '#EXTINF:-1 tvg-id="unknown" tvg-name="Other" group-title="News",Other\n'
    'https://example.com/other.m3u8\n'
)


class TestBuildGuide(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.up = os.path.join(self.dir, 'upstream.xml.gz')
        self.out = os.path.join(self.dir, 'guide.xml.gz')
        self.pl = os.path.join(self.dir, 'playlist.m3u8')
        with open(self.up, 'wb') as f:
            f.write(gzip.compress(UPSTREAM, mtime=0))
        with open(self.pl, 'w', encoding='utf-8') as f:
            f.write(PLAYLIST)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def build(self):
        return bg.build_subset(self.up, self.pl, self.out)

    def test_matching_and_coverage(self):
        stats = self.build()
        m = stats['mapping']
        self.assertEqual(m['DW English'], 'DW.de@English')        # by tvg-id
        self.assertEqual(m['Sky News'], 'SkyNews.ie@SD')          # by display-name
        self.assertEqual(m['TRT Haber'], 'TRTHaber.tr@SD')        # by display-name
        self.assertEqual(m['Bloomberg TV'], 'BloombergTV.us@US')  # named id beats UUID
        self.assertEqual(m['Other'], 'Other.us@SD')               # display-name
        self.assertIsNone(m['Kanal 7'])                           # no match
        self.assertEqual(stats['matched'], 5)
        self.assertEqual(stats['total'], 7)
        self.assertEqual(stats['kept_programmes'], 5)             # KanalD.ro + Other excluded

    def test_kanal_d_never_matches_romanian_kanal_d(self):
        stats = self.build()
        self.assertIsNone(stats['mapping']['Kanal D'])
        self.assertIn('Kanal D', stats['unmatched'])
        root = ET.fromstring(gzip.open(self.out, 'rb').read())
        ids = [c.get('id') for c in root.findall('channel')]
        self.assertNotIn('KanalD.ro@SD', ids)
        self.assertNotIn('ded5da95-9ee2-418e-a247-b3248a4c705e', ids)

    def test_output_is_valid_xml_and_deterministic(self):
        self.build()
        with open(self.out, 'rb') as f:
            first = f.read()
        h1 = hashlib.sha256(first).hexdigest()
        self.build()
        with open(self.out, 'rb') as f:
            second = f.read()
        self.assertEqual(first, second)
        self.assertEqual(h1, hashlib.sha256(second).hexdigest())
        # gzip mtime bytes (offset 4..8) must be zero
        self.assertEqual(first[4:8], b'\x00\x00\x00\x00')
        root = ET.fromstring(gzip.decompress(first))
        self.assertEqual(root.tag, 'tv')
        self.assertEqual([c.get('id') for c in root.findall('channel')],
                         ['DW.de@English', 'TRTHaber.tr@SD', 'SkyNews.ie@SD', 'BloombergTV.us@US', 'Other.us@SD'])
        self.assertEqual({p.get('channel') for p in root.findall('programme')},
                         {'DW.de@English', 'TRTHaber.tr@SD', 'SkyNews.ie@SD', 'BloombergTV.us@US', 'Other.us@SD'})


if __name__ == '__main__':
    unittest.main(verbosity=2)
