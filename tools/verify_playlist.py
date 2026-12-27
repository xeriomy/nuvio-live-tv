#!/usr/bin/env python3
"""Validate grammar and live-probe HLS streams in a Nuvio Enhanced M3U playlist.

Stdlib only. Grammar checks enforce the rules shared by both Enhanced fork
parsers (luqman 1.x and AKRusso 0.4.x):
  - line 1 '#EXTM3U' optionally followed by url-tvg="https://.../guide.xml.gz"
  - double-quoted attributes; display name after first unquoted comma
  - absolute HTTPS URLs only; unique URLs; no spaces
  - tvg-logo (when present) must be an absolute HTTPS URL
  - header lines (#EXTVLCOPT) apply to the next URL only; spelling
    'http-referrer=' only; no #KODIPROP, no inline '|...' suffixes
Guide mode (--guide GUIDE.xml.gz): validates an XMLTV guide subset: parses
(gzip or plain XML), subset channel ids are a subset of playlist tvg-ids,
every programme references an existing guide channel, sizes are sane.
Probe: GET master (or media) playlist, pick best variant by BANDWIDTH then
RESOLUTION area, fetch its media playlist, GET last 3 segments, scan
EXT-X-KEY. `#EXT-X-KEY:METHOD=NONE` is not DRM; any other METHOD with a key
URI is a hard fail.
"""
import argparse
import datetime
import gzip
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

TIMEOUT = 20
SEGMENT_TIMEOUT = 20
UA = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131.0 Mobile Safari/537.36"

ATTR_RE = re.compile(r'([A-Za-z0-9_-]+)="([^"]*)"')
UNQUOTED_ATTR_RE = re.compile(r'([A-Za-z0-9_-]+)=([^,"\s]+)')
KEY_RE = re.compile(r'#EXT-X-KEY:\s*(.*)$')
STREAM_INF_RE = re.compile(r'#EXT-X-STREAM-INF:\s*(.*)$', re.MULTILINE)


def _now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def classify_key(method, uri):
    """True if this EXT-X-KEY describes real encryption (a hard fail)."""
    if method is None:
        return False
    method = str(method).strip().strip('"').upper()
    if method == 'NONE' or method == '':
        return False
    return True


def parse_attributes(text):
    """Parse key="value" attributes; return (attrs, had_unquoted)."""
    attrs = {}
    had_unquoted = False
    for m in ATTR_RE.finditer(text):
        attrs[m.group(1).lower()] = m.group(2)
    rest = ATTR_RE.sub('', text)
    for m in UNQUOTED_ATTR_RE.finditer(rest):
        if m.group(1).lower() not in attrs:
            attrs[m.group(1).lower()] = m.group(2)
            had_unquoted = True
    return attrs, had_unquoted


def split_display_name(line):
    """Split #EXTINF line at the first unquoted comma (double-quote toggling)."""
    in_quotes = False
    for i, ch in enumerate(line):
        if ch == '"':
            in_quotes = not in_quotes
        elif ch == ',' and not in_quotes:
            return line[:i], line[i + 1:]
    return line, ''


def _parse_hls_attrs(text):
    attrs = {}
    try:
        pairs = re.findall(r'([A-Z0-9_-]+)=("[^"]*"|[^,]+)', text)
    except re.error:
        return attrs
    for k, v in pairs:
        v = v.strip()
        if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
            v = v[1:-1]
        attrs[k] = v
    return attrs


def validate_grammar(path):
    """Return a list of grammar errors (empty = valid)."""
    errors = []
    try:
        with open(path, encoding='utf-8-sig') as f:
            raw_lines = f.read().splitlines()
    except OSError as e:
        return [f"cannot read playlist: {e}"]

    if not raw_lines:
        return ["line 1: empty file, expected '#EXTM3U'"]

    lines = [(i + 1, ln.strip()) for i, ln in enumerate(raw_lines) if ln.strip() != '']

    first_no, first = lines[0]
    if first != '#EXTM3U' and not first.startswith('#EXTM3U '):
        errors.append(f"line {first_no}: first line must start with '#EXTM3U', got {first!r}")
    elif first != '#EXTM3U':
        head_attrs, had_unquoted = parse_attributes(first[len('#EXTM3U'):].strip())
        if had_unquoted:
            errors.append(f"line {first_no}: unquoted header attribute (use double quotes)")
        extra = set(head_attrs) - {'url-tvg'}
        if extra:
            errors.append(f"line {first_no}: unsupported #EXTM3U attribute(s): {sorted(extra)}")
        if 'url-tvg' in head_attrs:
            tvg = head_attrs['url-tvg']
            parsed_tvg = urllib.parse.urlsplit(tvg)
            if parsed_tvg.scheme != 'https' or not parsed_tvg.netloc:
                errors.append(f"line {first_no}: url-tvg must be an absolute HTTPS URL, got {tvg!r}")

    seen_urls = {}
    pending = None          # (lineno, name) of an #EXTINF waiting for its URL
    pending_headers = []    # (lineno, raw) header lines waiting for a URL
    header_after_url = False

    for lineno, line in lines[1:]:
        if line.startswith('#EXTINF:'):
            if pending is not None:
                errors.append(
                    f"line {pending[0]}: #EXTINF for '{pending[1]}' is not followed by a URL "
                    f"(another #EXTINF at line {lineno} supersedes it)"
                )
            if pending_headers:
                errors.append(
                    f"line {pending_headers[0][0]}: header line(s) appear before an #EXTINF "
                    f"instead of between it and its URL; in both Nuvio forks they would "
                    f"apply to the NEXT channel and silently misassign headers"
                )
                pending_headers = []
            header_after_url = False

            head, display = split_display_name(line)
            attrs, had_unquoted = parse_attributes(head)
            display = display.strip()
            if had_unquoted:
                errors.append(f"line {lineno}: unquoted attribute value in #EXTINF (use double quotes)")
            if not display:
                errors.append(f"line {lineno}: empty display name after comma")
            if attrs.get('group-title', '') == '':
                errors.append(f"line {lineno}: missing group-title attribute")
            if attrs.get('tvg-id', '') == '':
                errors.append(f"line {lineno}: missing tvg-id attribute")
            for key in ('tvg-id', 'tvg-name', 'tvg-logo', 'group-title'):
                v = attrs.get(key)
                if v is not None and ('"' in v or '\n' in v):
                    errors.append(f"line {lineno}: attribute {key} contains a quote or newline")
            logo = attrs.get('tvg-logo')
            if logo is not None:
                parsed_logo = urllib.parse.urlsplit(logo)
                if parsed_logo.scheme != 'https' or not parsed_logo.netloc or ' ' in logo:
                    errors.append(f"line {lineno}: tvg-logo must be an absolute HTTPS URL, got {logo!r}")
            if ',' in display:
                errors.append(f"line {lineno}: display name contains a comma; keep commas inside quoted attrs only")
            pending = (lineno, display or '?')
            continue

        if line.startswith('#EXTVLCOPT:'):
            option = line[len('#EXTVLCOPT:'):].strip()
            if pending is None and not pending_headers:
                if header_after_url:
                    errors.append(
                        f"line {lineno}: header line follows a URL and would apply to the "
                        f"next channel (headers must sit between #EXTINF and its URL)"
                    )
                else:
                    errors.append(f"line {lineno}: header line without a preceding #EXTINF")
            pending_headers.append((lineno, option))
            if '=http-referer' in option or option.startswith('http-referer='):
                errors.append(f"line {lineno}: use #EXTVLCOPT:http-referrer= spelling (AKRusso ignores http-referer=)")
            continue

        if line.startswith('#KODIPROP'):
            errors.append(f"line {lineno}: #KODIPROP is not allowed in this playlist (luqman-only DRM/metadata)")
            continue

        if line.startswith('#'):
            continue

        # URL line
        url = line
        if '|' in url:
            errors.append(f"line {lineno}: inline '|...' suffix is not allowed; URL must be bare")
            url = url.split('|', 1)[0].strip()
        if ' ' in url or '\t' in url:
            errors.append(f"line {lineno}: URL contains whitespace")
        if not url.startswith('https://'):
            errors.append(f"line {lineno}: URL must be absolute HTTPS, got {url!r}")
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme != 'https' or not parsed.netloc:
            errors.append(f"line {lineno}: malformed absolute HTTPS URL {url!r}")
        if pending is None:
            errors.append(f"line {lineno}: URL without a preceding #EXTINF")
        if url in seen_urls:
            errors.append(
                f"line {lineno}: duplicate URL (first seen at line {seen_urls[url]}); "
                f"both Nuvio forks collapse duplicate stream URLs"
            )
        else:
            seen_urls[url] = lineno
        pending = None
        pending_headers = []
        header_after_url = True

    if pending is not None:
        errors.append(f"line {pending[0]}: #EXTINF for '{pending[1]}' has no following URL")
    if pending_headers:
        errors.append(f"line {pending_headers[0][0]}: header line(s) with no following URL")

    return errors


def _fetch(url, timeout=TIMEOUT, max_bytes=2_000_000):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        code = getattr(resp, 'status', 200)
        ctype = resp.headers.get_content_type() if resp.headers else 'text/plain'
        body = resp.read(max_bytes)
        return code, ctype, body.decode('utf-8', 'replace'), resp.geturl()


def _segment_ok(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=SEGMENT_TIMEOUT) as resp:
            code = getattr(resp, 'status', 200)
            resp.read(65536)
            return code in (200, 206), code
    except urllib.error.HTTPError as e:
        return False, e.code
    except Exception:
        return False, 0


def _pick_best_variant(variants):
    def area(v):
        m = re.match(r'(\d+)x(\d+)', v.get('resolution') or '')
        return int(m.group(1)) * int(m.group(2)) if m else 0
    return max(variants, key=lambda v: (v['bandwidth'] or 0, area(v)))


def _parse_key_line(line):
    m = KEY_RE.search(line)
    if not m:
        return None, None
    attrs = _parse_hls_attrs(m.group(1))
    return attrs.get('METHOD'), attrs.get('URI')


def probe_stream(url, name=None):
    """Probe one HLS URL. Returns dict with the plan's keys."""
    result = {
        'name': name or '',
        'url': url,
        'http_code': 0,
        'content_type': '',
        'is_master': False,
        'max_resolution': None,
        'max_frame_rate': None,
        'max_bandwidth': None,
        'max_codecs': None,
        'variants': [],
        'segments_ok': 0,
        'drm_methods': [],
        'ok': False,
        'error': '',
        'tested_at_utc': _now_utc(),
    }
    try:
        code, ctype, text, effective = _fetch(url)
    except urllib.error.HTTPError as e:
        result['http_code'] = e.code
        result['error'] = f"HTTP {e.code} on {url}"
        return result
    except Exception as e:
        result['error'] = f"fetch failed: {e}"
        return result

    result['http_code'] = code
    result['content_type'] = ctype or ''
    if code != 200:
        result['error'] = f"HTTP {code}"
        return result
    if '#EXTM3U' not in text[:2000]:
        result['error'] = 'response is not an HLS playlist'
        return result

    lines = text.splitlines()
    has_stream_inf = any(l.startswith('#EXT-X-STREAM-INF') for l in lines)
    result['is_master'] = has_stream_inf

    drm = []
    for l in lines:
        if l.startswith('#EXT-X-KEY'):
            method, uri = _parse_key_line(l)
            if method and classify_key(method, uri):
                drm.append(method.upper())
    result['drm_methods'] = sorted(set(drm))
    if drm:
        result['error'] = f"real #EXT-X-KEY present: {sorted(set(drm))}"
        return result

    media_text = text
    media_url = effective
    if has_stream_inf:
        variants = []
        cur = None
        for i, l in enumerate(lines):
            if l.startswith('#EXT-X-STREAM-INF'):
                attrs = _parse_hls_attrs(l.split(':', 1)[1] if ':' in l else '')
                cur = {
                    'bandwidth': int(attrs.get('BANDWIDTH') or 0) or None,
                    'average_bandwidth': int(attrs.get('AVERAGE-BANDWIDTH') or 0) or None,
                    'resolution': attrs.get('RESOLUTION') or None,
                    'frame_rate': float(attrs.get('FRAME-RATE') or attrs.get('FRAME_RATE') or 0) or None,
                    'codecs': attrs.get('CODECS') or None,
                    '_line': l,
                }
            elif cur is not None and l.strip() and not l.startswith('#'):
                cur['uri'] = urllib.parse.urljoin(effective, l.strip())
                variants.append(cur)
                cur = None
        result['variants'] = [{k: v for k, v in x.items() if k != '_line'} for x in variants]
        if not variants:
            result['error'] = 'master playlist has no parseable variants'
            return result
        best = _pick_best_variant(variants)
        result['max_resolution'] = best.get('resolution')
        result['max_frame_rate'] = best.get('frame_rate')
        result['max_bandwidth'] = best.get('bandwidth') or best.get('average_bandwidth')
        result['max_codecs'] = best.get('codecs')
        try:
            mcode, _mctype, media_text, media_url = _fetch(best['uri'])
        except Exception as e:
            result['error'] = f"best variant fetch failed: {e}"
            return result
        if mcode != 200:
            result['error'] = f"best variant HTTP {mcode}"
            return result
    else:
        result['is_master'] = False

    media_drm = []
    for l in media_text.splitlines():
        if l.startswith('#EXT-X-KEY'):
            method, uri = _parse_key_line(l)
            if method and classify_key(method, uri):
                media_drm.append(method.upper())
    if media_drm:
        result['drm_methods'] = sorted(set(result['drm_methods']) | set(media_drm))
        result['error'] = f"real #EXT-X-KEY in media playlist: {sorted(set(media_drm))}"
        return result

    seg_uris = [l.strip() for l in media_text.splitlines()
                if l.strip() and not l.startswith('#')]
    if len(seg_uris) < 1:
        result['error'] = 'media playlist has no segments'
        return result
    seg_ok = 0
    for s in seg_uris[-3:]:
        okk, _code = _segment_ok(urllib.parse.urljoin(media_url, s))
        if okk:
            seg_ok += 1
    result['segments_ok'] = seg_ok
    if seg_ok == 3 and not result['drm_methods']:
        result['ok'] = True
    else:
        result['error'] = f"only {seg_ok}/3 segments returned HTTP 200"
    return result


def probe_with_retry(url, name=None, attempts=2, delay=1.5):
    """probe_stream with one retry for transient network/segment errors.

    A channel that is really down still fails: retries only cover connection
    resets/timeouts and partial-segment fetches, never a real DRM key or a
    non-HLS response.
    """
    import time
    r = probe_stream(url, name=name)
    used = 1
    while (not r['ok'] and used < attempts
           and (r['error'].startswith(('fetch failed', 'best variant fetch failed'))
                or r['error'].startswith('only '))):
        time.sleep(delay)
        r = probe_stream(url, name=name)
        used += 1
    r['attempts'] = used
    return r


def extract_entries(path):
    """Yield (name, url) pairs from a playlist (assumes grammar is valid)."""
    entries = []
    cur_name = None
    with open(path, encoding='utf-8-sig') as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            if line.startswith('#EXTINF:'):
                _head, display = split_display_name(line)
                cur_name = display.strip()
            elif line.startswith('#'):
                continue
            else:
                entries.append((cur_name or '', line))
                cur_name = None
    return entries


GUIDE_MIN_GZ_BYTES = 200
GUIDE_MAX_GZ_BYTES = 5_000_000
GUIDE_MIN_RAW_BYTES = 200
GUIDE_MAX_RAW_BYTES = 50_000_000
XMLTV_TIME_RE = re.compile(r'^(\d{14}) ([+-])(\d{2})(\d{2})$')


def parse_xmltv_time(value):
    """Parse XMLTV 'YYYYMMDDHHMMSS +HHMM' into an aware datetime."""
    m = XMLTV_TIME_RE.match(str(value or '').strip())
    if not m:
        raise ValueError(f"bad XMLTV time {value!r}")
    dt = datetime.datetime.strptime(m.group(1), '%Y%m%d%H%M%S')
    sign = 1 if m.group(2) == '+' else -1
    tz = datetime.timezone(sign * datetime.timedelta(
        hours=int(m.group(3)), minutes=int(m.group(4))))
    return dt.replace(tzinfo=tz)


def playlist_tvg_ids(path):
    """Return the list of tvg-id values from a playlist (in order)."""
    ids = []
    try:
        with open(path, encoding='utf-8-sig') as f:
            for raw in f:
                line = raw.strip()
                if line.startswith('#EXTINF:'):
                    head, _display = split_display_name(line)
                    attrs, _unq = parse_attributes(head)
                    if attrs.get('tvg-id'):
                        ids.append(attrs['tvg-id'])
    except OSError:
        pass
    return ids


def validate_guide(guide_path, playlist_path):
    """Validate an XMLTV guide subset against the playlist.

    Returns (errors, info). Empty errors means the guide is sane.
    """
    errors = []
    info = {
        'path': guide_path,
        'gz_bytes': 0,
        'raw_bytes': 0,
        'channels': 0,
        'programmes': 0,
        'playlist_channels': 0,
        'guide_ids_in_playlist': 0,
    }
    try:
        gz_bytes = os.path.getsize(guide_path)
    except OSError as e:
        return [f"cannot read guide: {e}"], info
    info['gz_bytes'] = gz_bytes
    if not (GUIDE_MIN_GZ_BYTES <= gz_bytes <= GUIDE_MAX_GZ_BYTES):
        errors.append(f"guide compressed size {gz_bytes} bytes is outside sane range "
                      f"({GUIDE_MIN_GZ_BYTES}..{GUIDE_MAX_GZ_BYTES})")

    try:
        with open(guide_path, 'rb') as f:
            magic = f.read(2)
        if magic == b'\x1f\x8b':
            with gzip.open(guide_path, 'rb') as f:
                raw = f.read(GUIDE_MAX_RAW_BYTES + 1)
        else:
            with open(guide_path, 'rb') as f:
                raw = f.read(GUIDE_MAX_RAW_BYTES + 1)
    except (OSError, EOFError, gzip.BadGzipFile) as e:
        return errors + [f"cannot decompress/read guide: {e}"], info
    info['raw_bytes'] = len(raw)
    if len(raw) > GUIDE_MAX_RAW_BYTES:
        errors.append(f"guide XML exceeds {GUIDE_MAX_RAW_BYTES} bytes")
        return errors, info
    if len(raw) < GUIDE_MIN_RAW_BYTES:
        errors.append(f"guide XML too small ({len(raw)} bytes)")
    if not raw.strip():
        return errors + ['guide XML is empty'], info

    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        return errors + [f"guide XML does not parse: {e}"], info
    if root.tag != 'tv':
        errors.append(f"guide root element is <{root.tag}>, expected <tv>")
        return errors, info

    channels = root.findall('channel')
    programmes = root.findall('programme')
    info['channels'] = len(channels)
    info['programmes'] = len(programmes)
    if not channels:
        errors.append('guide contains no <channel> entries')
    if not programmes:
        errors.append('guide contains no <programme> entries')

    guide_ids = []
    seen = set()
    for c in channels:
        cid = c.get('id')
        if not cid:
            errors.append('guide <channel> without id attribute')
            continue
        if cid in seen:
            errors.append(f"duplicate guide channel id {cid!r}")
        seen.add(cid)
        guide_ids.append(cid)

    playlist_ids = playlist_tvg_ids(playlist_path)
    playlist_set = set(playlist_ids)
    info['playlist_channels'] = len(playlist_ids)
    in_playlist = [gid for gid in guide_ids if gid in playlist_set]
    info['guide_ids_in_playlist'] = len(in_playlist)
    not_in_playlist = sorted(set(guide_ids) - playlist_set)
    if not_in_playlist:
        errors.append(f"guide channel id(s) not present as playlist tvg-id: {not_in_playlist}")

    unknown = {}
    bad_times = {}
    for p in programmes:
        ch = p.get('channel')
        if not ch:
            errors.append('guide <programme> without channel attribute')
            continue
        if ch not in seen:
            unknown[ch] = unknown.get(ch, 0) + 1
        try:
            start = parse_xmltv_time(p.get('start'))
            stop = parse_xmltv_time(p.get('stop'))
            if stop <= start:
                bad_times[ch] = bad_times.get(ch, 0) + 1
        except ValueError:
            bad_times[ch] = bad_times.get(ch, 0) + 1
    if unknown:
        sample = ', '.join(f"{k} ({v})" for k, v in sorted(unknown.items())[:10])
        errors.append(f"programme(s) reference unknown guide channel(s): {sample}")
    if bad_times:
        sample = ', '.join(f"{k} ({v})" for k, v in sorted(bad_times.items())[:10])
        errors.append(f"programme(s) with invalid/misordered XMLTV start/stop time: {sample}")

    return errors, info


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--offline', action='store_true',
                        help='only validate grammar, skip live probes')
    parser.add_argument('--guide', metavar='GUIDE',
                        help='validate an XMLTV guide subset against the playlist '
                             '(grammar + guide checks only, no stream probes)')
    parser.add_argument('--json', dest='json_out',
                        help='write probe results JSON to this path')
    parser.add_argument('playlist', help='path to .m3u8 playlist')
    args = parser.parse_args(argv)

    grammar_errors = validate_grammar(args.playlist)
    if grammar_errors:
        print(f"GRAMMAR: FAIL ({len(grammar_errors)} error(s))")
        for e in grammar_errors:
            print(f"  - {e}")
    else:
        print("GRAMMAR: OK")

    results = []
    guide_info = None
    guide_errors = None
    exit_code = 0 if (not grammar_errors and args.offline) else 1
    if grammar_errors:
        exit_code = 1
    if args.guide:
        guide_errors, guide_info = validate_guide(args.guide, args.playlist)
        if guide_errors:
            print(f"GUIDE: FAIL ({len(guide_errors)} error(s))")
            for e in guide_errors:
                print(f"  - {e}")
        else:
            print(f"GUIDE: OK ({guide_info['channels']} channels, "
                  f"{guide_info['programmes']} programmes, "
                  f"{guide_info['gz_bytes']} bytes gz / {guide_info['raw_bytes']} bytes xml; "
                  f"{guide_info['guide_ids_in_playlist']} guide ids match playlist tvg-ids "
                  f"of {guide_info['playlist_channels']} channels)")
        exit_code = 0 if (not grammar_errors and not guide_errors) else 1
    elif not args.offline:
        entries = extract_entries(args.playlist)
        print(f"PROBES: {len(entries)} channel(s)")
        all_ok = not grammar_errors
        for name, url in entries:
            r = probe_with_retry(url, name=name)
            results.append(r)
            if r['ok']:
                bw = r['max_bandwidth']
                bw_s = f"{bw/1e6:.2f} Mbps" if bw else "?"
                tries = f" (try {r['attempts']})" if r.get('attempts', 1) > 1 else ''
                print(f"  OK   {name} | {r['max_resolution'] or 'media'} "
                      f"@ {r['max_frame_rate']} | {bw_s} | segs {r['segments_ok']}/3 | {r['tested_at_utc']}{tries}")
            else:
                all_ok = False
                print(f"  FAIL {name} | {r['url']} | {r['error']}")
        exit_code = 0 if (all_ok and not grammar_errors) else 1
        print("RESULT:", "OK" if exit_code == 0 else "FAIL")

    if args.json_out:
        payload = {
            'tested_at_utc': _now_utc(),
            'playlist': args.playlist,
            'grammar_errors': grammar_errors,
            'results': results,
        }
        if args.guide:
            payload['guide'] = dict(guide_info or {}, errors=guide_errors or [])
        with open(args.json_out, 'w', encoding='utf-8') as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
        print(f"wrote {args.json_out}")

    return exit_code


if __name__ == '__main__':
    sys.exit(main())
