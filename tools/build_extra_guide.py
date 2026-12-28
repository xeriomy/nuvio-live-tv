#!/usr/bin/env python3
"""Build an extra XMLTV guide from Türksat Kablo, NHK World-Japan and kanya-us.

Stdlib only. Fetches (or accepts) the live sources, remaps them to our
playlist's tvg-ids and writes a deterministic gzip XMLTV file (mtime=0) whose
channel display names come from our playlist. All times are emitted in XMLTV
format with explicit UTC offsets (+0300 for Türksat, +0900 for NHK).

Sources:
  1. Türksat Kablo public EPG JSON:
     GET https://www.turksatkablo.com.tr/userUpload/EPG/{DD}.json
     Today + tomorrow files merged; filler titles "-" dropped; programmes
     whose stop <= start end on the next day (Europe/Istanbul, +0300).
  2. NHK World-Japan:
     GET https://masterpl.hls.nhkworld.jp/epg/w/{YYYYMMDD}.json
     Mapped to playlist tvg-id NHKWorldJapan.jp@SD.
  3. kanya-us guide:
     GET https://epg.kanya.io/us/guide.xml.gz
     Only three remapped channels are extracted:
       FilmRiseClassicTV.us@SD -> filmrise-classic-tv
       FilmRiseWestern.us@SD   -> filmrise-westerns
       696998dfa2b623e8b20125a3 -> stingray-zenlife

Optional-source policy: if one source fails, the remaining sources are still
merged and logged; if ALL sources fail, the command exits non-zero and does
not leave an output file behind.

Usage:
  python3 tools/build_extra_guide.py [-p nuvio-live.m3u8]
                                     [-o extra-guide.xml.gz]
                                     [--date YYYY-MM-DD]
"""
import argparse
import datetime
import gzip
import json
import os
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_guide import load_playlist_channels  # noqa: E402

DEFAULT_PLAYLIST = 'nuvio-live.m3u8'
DEFAULT_OUTPUT = 'extra-guide.xml.gz'
UA = ("Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 "
      "Chrome/131.0 Mobile Safari/537.36")

TURKSAT_URL = 'https://www.turksatkablo.com.tr/userUpload/EPG/{day:02d}.json'
NHK_URL = 'https://masterpl.hls.nhkworld.jp/epg/w/{ymd}.json'
KANYA_URL = 'https://epg.kanya.io/us/guide.xml.gz'

TURKSAT_TZ = datetime.timezone(datetime.timedelta(hours=3))
JST = datetime.timezone(datetime.timedelta(hours=9))

# Explicit, live-verified mapping from Türksat Kablo channel names to our
# playlist tvg-ids (legacy slugs). Names are matched exactly (after stripping
# surrounding whitespace); anything not listed is reported as unmatched.
TURKSAT_NAME_TO_TVGID = {
    'TRT 1': 'trt1',
    'TRT 2': 'trt2',
    'TRT Spor': 'trt-spor',
    'TRT Spor Yıldız': 'trt-spor-yildiz',
    'TRT Belgesel': 'trt-belgesel',
    'TRT Çocuk': 'trt-cocuk',
    'TRT Müzik': 'trt-muzik',
    'TRT Avaz': 'trt-avaz',
    'TRT Arabi': 'trt-arabi',
    'TRT Kurdî': 'trt-kurdi',
    'TRT World': 'trt-world',
    'NTV': 'ntv',
    'HABERTÜRK TV': 'haberturk',
    'Kanal D': 'kanal-d',
    'Kanal 7': 'kanal-7',
    'TV 8': 'tv8',
    'Show': 'show-tv',
    'Star': 'star-tv',
}

NHK_TVGID = 'NHKWorldJapan.jp@SD'

KANYA_ID_TO_TVGID = {
    'FilmRiseClassicTV.us@SD': 'filmrise-classic-tv',
    'FilmRiseWestern.us@SD': 'filmrise-westerns',
    '696998dfa2b623e8b20125a3': 'stingray-zenlife',
}


def fetch_url(url, timeout=45, retries=3, delay=2.0):
    """GET a URL and return bytes (transparently gunzip if gzipped)."""
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
            if data[:2] == b'\x1f\x8b':
                data = gzip.decompress(data)
            return data
        except Exception as e:  # noqa: BLE001 - report the last network error
            last = e
            if attempt + 1 < retries:
                time.sleep(delay)
    raise RuntimeError(f"GET {url} failed: {last}")


def _decode_json(data):
    if isinstance(data, dict):
        return data
    if isinstance(data, bytes):
        data = data.decode('utf-8-sig')
    return json.loads(data)


def _dedupe(programmes):
    seen = set()
    out = []
    for p in programmes:
        key = (p['tvg_id'], p['start'], p['stop'], p['title'])
        if key in seen:
            continue
        seen.add(key)
        out.append(p)
    return out


def _parse_hhmm(value):
    parts = str(value).strip().split(':')
    if len(parts) < 2:
        raise ValueError(f"bad HH:MM time {value!r}")
    return int(parts[0]), int(parts[1])


def parse_turksat_day(data, day_date):
    """Parse one Türksat Kablo EPG day JSON.

    Returns {'programmes': [...], 'matched': [...], 'unmatched': [...]}.
    Duplicate channel entries in the same day file are identical in practice;
    the first occurrence is used.
    """
    obj = _decode_json(data)
    entries = obj.get('k')
    if not isinstance(entries, list):
        raise ValueError("Türksat JSON has no 'k' channel list")
    programmes = []
    matched = []
    unmatched = []
    seen_names = set()
    for ch in entries:
        if not isinstance(ch, dict):
            continue
        name = str(ch.get('n') or '').strip()
        if not name:
            continue
        tvg_id = TURKSAT_NAME_TO_TVGID.get(name)
        if tvg_id is None:
            if name not in unmatched:
                unmatched.append(name)
            continue
        if name in seen_names:
            continue
        seen_names.add(name)
        matched.append(name)
        for p in ch.get('p') or []:
            if not isinstance(p, dict):
                continue
            title = str(p.get('b') or '').strip()
            if not title or title == '-':
                continue
            try:
                sh, sm = _parse_hhmm(p.get('c'))
                eh, em = _parse_hhmm(p.get('d'))
                start = datetime.datetime(day_date.year, day_date.month, day_date.day,
                                          sh, sm, tzinfo=TURKSAT_TZ)
                stop = datetime.datetime(day_date.year, day_date.month, day_date.day,
                                         eh, em, tzinfo=TURKSAT_TZ)
            except (TypeError, ValueError):
                continue
            if stop <= start:
                stop += datetime.timedelta(days=1)
            programmes.append({
                'tvg_id': tvg_id,
                'start': start,
                'stop': stop,
                'title': title,
                'sub_title': '',
                'desc': '',
            })
    return {'programmes': programmes, 'matched': matched,
            'unmatched': sorted(unmatched)}


def parse_turksat(days):
    """Parse [(date, json_data), ...] Türksat files into one result dict."""
    programmes = []
    matched = []
    unmatched = set()
    for day_date, data in days:
        res = parse_turksat_day(data, day_date)
        programmes.extend(res['programmes'])
        for name in res['matched']:
            if name not in matched:
                matched.append(name)
        unmatched.update(res['unmatched'])
    return {
        'programmes': _dedupe(programmes),
        'matched': matched,
        'unmatched': sorted(unmatched),
    }


def parse_nhk_day(data, tvg_id=NHK_TVGID):
    """Parse one NHK World-Japan EPG day JSON."""
    obj = _decode_json(data)
    items = obj.get('data')
    if not isinstance(items, list):
        raise ValueError("NHK JSON has no 'data' list")
    programmes = []
    for it in items:
        if not isinstance(it, dict):
            continue
        title = str(it.get('title') or '').strip()
        if not title:
            continue
        try:
            start = datetime.datetime.fromisoformat(str(it['startTime']))
            stop = datetime.datetime.fromisoformat(str(it['endTime']))
        except (KeyError, TypeError, ValueError):
            continue
        if start.tzinfo is None:
            start = start.replace(tzinfo=JST)
        if stop.tzinfo is None:
            stop = stop.replace(tzinfo=JST)
        start = start.astimezone(JST)
        stop = stop.astimezone(JST)
        if stop <= start:
            continue
        programmes.append({
            'tvg_id': tvg_id,
            'start': start,
            'stop': stop,
            'title': title,
            'sub_title': str(it.get('episodeTitle') or '').strip(),
            'desc': str(it.get('description') or '').strip(),
        })
    return {'programmes': _dedupe(programmes), 'matched': [tvg_id] if programmes else []}


def parse_nhk(days):
    """Parse [data, ...] NHK day JSON payloads into one result dict."""
    programmes = []
    for data in days:
        programmes.extend(parse_nhk_day(data)['programmes'])
    return {'programmes': _dedupe(programmes), 'matched': [NHK_TVGID] if programmes else []}


def _parse_xmltv_time(value):
    m = __import__('re').match(r'^(\d{14}) ([+-])(\d{2})(\d{2})$', str(value or '').strip())
    if not m:
        raise ValueError(f"bad XMLTV time {value!r}")
    dt = datetime.datetime.strptime(m.group(1), '%Y%m%d%H%M%S')
    sign = 1 if m.group(2) == '+' else -1
    tz = datetime.timezone(sign * datetime.timedelta(
        hours=int(m.group(3)), minutes=int(m.group(4))))
    return dt.replace(tzinfo=tz)


def parse_kanya(raw):
    """Extract and remap the three kanya-us channels/programmes."""
    if isinstance(raw, bytes) and raw[:2] == b'\x1f\x8b':
        raw = gzip.decompress(raw)
    root = ET.fromstring(raw)
    if root.tag != 'tv':
        raise ValueError(f"kanya guide root is <{root.tag}>, expected <tv>")
    found_ids = set()
    for ch in root.findall('channel'):
        orig = ch.get('id')
        if orig in KANYA_ID_TO_TVGID:
            found_ids.add(orig)
    programmes = []
    for p in root.findall('programme'):
        orig = p.get('channel')
        if orig not in KANYA_ID_TO_TVGID:
            continue
        tvg_id = KANYA_ID_TO_TVGID[orig]
        try:
            start = _parse_xmltv_time(p.get('start'))
            stop = _parse_xmltv_time(p.get('stop'))
        except ValueError:
            continue
        if stop <= start:
            continue
        # Preserve all rich metadata (sub-title, desc, category, episode-num...).
        children = [ET.fromstring(ET.tostring(c, encoding='utf-8'))
                    for c in list(p)]
        title_el = p.find('title')
        title = (title_el.text or '').strip() if title_el is not None else ''
        if not title and children:
            title = ''
        programmes.append({
            'tvg_id': tvg_id,
            'start': start,
            'stop': stop,
            'title': title,
            'sub_title': '',
            'desc': '',
            'children': children,
        })
    return {
        'programmes': _dedupe(programmes),
        'matched': sorted(KANYA_ID_TO_TVGID[o] for o in found_ids),
    }


def fmt_xmltv(dt):
    """Format a timezone-aware datetime as XMLTV 'YYYYMMDDHHMMSS +HHMM'."""
    return dt.strftime('%Y%m%d%H%M%S %z')


def build_extra_xml(source_results, playlist_channels,
                    generator_name='nuvio-live-tv extra guide'):
    """Build the extra XMLTV tree/bytes from parsed source results.

    source_results: dict source_name -> {'programmes': [...]}.
    playlist_channels: ordered [(tvg_id, display_name, group), ...].
    Returns (xml_bytes, stats dict). Channels with no programmes are omitted;
    programme tvg-ids not present in the playlist are dropped and reported.
    """
    playlist_ids = [c[0] for c in playlist_channels]
    id_to_name = {}
    for tvg_id, name, _group in playlist_channels:
        if tvg_id and tvg_id not in id_to_name:
            id_to_name[tvg_id] = name
    playlist_set = set(playlist_ids)

    progs_by_id = {}
    dropped_unknown = set()
    for source in source_results.values():
        for p in source.get('programmes', []):
            tvg_id = p['tvg_id']
            if tvg_id not in playlist_set:
                dropped_unknown.add(tvg_id)
                continue
            progs_by_id.setdefault(tvg_id, []).append(p)

    tv = ET.Element('tv')
    tv.set('generator-info-name', generator_name)
    tv.set('generator-info-url', 'https://github.com/xeriomy/nuvio-live-tv')

    kept_ids = []
    for tvg_id in playlist_ids:
        progs = progs_by_id.get(tvg_id)
        if not progs:
            continue
        kept_ids.append(tvg_id)
        ch = ET.SubElement(tv, 'channel', id=tvg_id)
        dn = ET.SubElement(ch, 'display-name')
        dn.text = id_to_name[tvg_id]

    total = 0
    per_channel = {}
    for tvg_id in kept_ids:
        seen = set()
        progs = sorted(progs_by_id[tvg_id],
                       key=lambda p: (p['start'], p['stop'], p['title']))
        count = 0
        for p in progs:
            key = (p['start'], p['stop'], p['title'])
            if key in seen:
                continue
            seen.add(key)
            el = ET.SubElement(tv, 'programme', {
                'start': fmt_xmltv(p['start']),
                'stop': fmt_xmltv(p['stop']),
                'channel': tvg_id,
            })
            if p.get('children'):
                for child in p['children']:
                    el.append(child)
            else:
                t = ET.SubElement(el, 'title')
                t.text = p['title']
                if p.get('sub_title'):
                    st = ET.SubElement(el, 'sub-title')
                    st.text = p['sub_title']
                if p.get('desc'):
                    d = ET.SubElement(el, 'desc')
                    d.text = p['desc']
            count += 1
            total += 1
        per_channel[tvg_id] = count

    ET.indent(tv, space='  ')
    xml_bytes = ET.tostring(tv, encoding='utf-8', xml_declaration=True) + b'\n'
    stats = {
        'channels': len(kept_ids),
        'channel_ids': kept_ids,
        'programmes': total,
        'per_channel': per_channel,
        'dropped_unknown_ids': sorted(dropped_unknown),
        'raw_bytes': len(xml_bytes),
    }
    return xml_bytes, stats


def write_gzip_deterministic(path, xml_bytes):
    with open(path, 'wb') as raw_out:
        with gzip.GzipFile(filename='', mode='wb', fileobj=raw_out,
                           compresslevel=9, mtime=0) as gz:
            gz.write(xml_bytes)
    return os.path.getsize(path)


def collect_sources(playlist_channels, base_date, fetcher=None, log=print):
    """Fetch and parse all optional extra sources; tolerate per-source failure."""
    if fetcher is None:
        fetcher = fetch_url
    playlist_set = {c[0] for c in playlist_channels}
    results = {}
    failures = {}

    def _filter_result(source, res):
        # Only keep programmes for channels present in our playlist.
        kept = [p for p in res.get('programmes', []) if p['tvg_id'] in playlist_set]
        res['programmes'] = kept
        return res

    # 1. Türksat Kablo (today + tomorrow day-of-month files)
    if not (set(TURKSAT_NAME_TO_TVGID.values()) & playlist_set):
        log("source turksat: SKIPPED — no mapped channels in playlist")
    else:
        try:
            days = []
            for offset in (0, 1):
                day = base_date + datetime.timedelta(days=offset)
                url = TURKSAT_URL.format(day=day.day)
                days.append((day, fetcher(url)))
            res = _filter_result('turksat', parse_turksat(days))
            if not res['programmes']:
                raise RuntimeError('no mapped programmes found')
            # Ensure all mapped tvg-ids exist in our playlist.
            missing_ids = sorted({p['tvg_id'] for p in res['programmes']} - playlist_set)
            if missing_ids:
                raise RuntimeError(f"mapped ids missing from playlist: {missing_ids}")
            res['unmatched_names'] = res.get('unmatched', [])
            results['turksat'] = res
            log(f"source turksat: OK — {len(res['matched'])} channels mapped, "
                f"{len(res['programmes'])} programmes")
            log(f"turksat unmatched source channel names ({len(res['unmatched_names'])}): "
                + ', '.join(res['unmatched_names']))
        except Exception as e:  # noqa: BLE001
            failures['turksat'] = str(e)
            log(f"source turksat: FAILED — {e}")

    # 2. NHK World-Japan (today + tomorrow JST files)
    if NHK_TVGID not in playlist_set:
        log("source nhk: SKIPPED — no mapped channels in playlist")
    else:
        try:
            days = []
            for offset in (0, 1):
                day = base_date + datetime.timedelta(days=offset)
                url = NHK_URL.format(ymd=day.strftime('%Y%m%d'))
                days.append(fetcher(url))
            res = _filter_result('nhk', parse_nhk(days))
            if not res['programmes']:
                raise RuntimeError('no programmes found')
            results['nhk'] = res
            log(f"source nhk: OK — {len(res['programmes'])} programmes")
        except Exception as e:  # noqa: BLE001
            failures['nhk'] = str(e)
            log(f"source nhk: FAILED — {e}")

    # 3. kanya-us guide (3 remapped channels)
    if not (set(KANYA_ID_TO_TVGID.values()) & playlist_set):
        log("source kanya: SKIPPED — no mapped channels in playlist")
    else:
        try:
            res = _filter_result('kanya', parse_kanya(fetcher(KANYA_URL)))
            if not res['programmes']:
                raise RuntimeError('no remapped programmes found')
            results['kanya'] = res
            log(f"source kanya: OK — {len(set(p['tvg_id'] for p in res['programmes']))} "
                f"channels, {len(res['programmes'])} programmes")
        except Exception as e:  # noqa: BLE001
            failures['kanya'] = str(e)
            log(f"source kanya: FAILED — {e}")

    return results, failures


def main(argv=None):
    ap = argparse.ArgumentParser(description='Build extra XMLTV guide from optional sources')
    ap.add_argument('-p', '--playlist', default=DEFAULT_PLAYLIST)
    ap.add_argument('-o', '--output', default=DEFAULT_OUTPUT)
    ap.add_argument('--date', help='base date YYYY-MM-DD (default: UTC today); '
                                   'today+tomorrow are fetched')
    ap.add_argument('-v', '--verbose', action='store_true')
    args = ap.parse_args(argv)

    playlist_channels = load_playlist_channels(args.playlist)
    if not playlist_channels:
        print(f"error: no channels found in playlist {args.playlist}", file=sys.stderr)
        return 1
    if args.date:
        try:
            base_date = datetime.date.fromisoformat(args.date)
        except ValueError as e:
            print(f"error: bad --date: {e}", file=sys.stderr)
            return 1
    else:
        base_date = datetime.datetime.now(datetime.timezone.utc).date()

    results, failures = collect_sources(playlist_channels, base_date)
    if not results:
        print("error: ALL extra EPG sources failed; not writing output", file=sys.stderr)
        try:
            os.unlink(args.output)
        except OSError:
            pass
        return 1

    sources = ', '.join(sorted(results))
    xml_bytes, stats = build_extra_xml(
        results, playlist_channels,
        generator_name=f'nuvio-live-tv extra guide ({sources})')
    gz_bytes = write_gzip_deterministic(args.output, xml_bytes)
    print(f"wrote {args.output}: {stats['channels']}/{len(playlist_channels)} channels, "
          f"{stats['programmes']} programmes, {gz_bytes} bytes gz / "
          f"{stats['raw_bytes']} bytes xml (sources: {sources}"
          + (f"; failed: {', '.join(sorted(failures))}" if failures else '') + ')')
    if stats['dropped_unknown_ids']:
        print(f"warning: dropped programmes for unknown playlist tvg-id(s): "
              f"{stats['dropped_unknown_ids']}")
    if args.verbose:
        for cid, count in stats['per_channel'].items():
            print(f"  {cid}: {count} programmes")
    return 0


if __name__ == '__main__':
    sys.exit(main())
