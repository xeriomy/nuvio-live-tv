#!/usr/bin/env python3
"""Build a slim XMLTV guide subset from the Broadcast Atlas guide.

Stdlib only. Reads our playlist (tvg-id + display name), matches each of our
channels against the upstream guide and writes only the matched channels and
their programmes to a deterministic gzip file (mtime=0).

Matching rules, in order:
  1. Guide channel id == playlist tvg-id (exact).
  2. Guide channel display-name == playlist display name (exact, unique after
     preferring non-UUID ids). Ambiguous display names are skipped, not guessed.

Safety rule: the Romanian channel `KanalD.ro@SD` (display name "Kanal D") is
never eligible for our Turkish "Kanal D". If no match is found we keep the old
playlist slug and report the channel as unmatched.

Usage:
  python3 tools/build_guide.py [UPSTREAM_GUIDE] [-o guide.xml.gz]
                               [-p nuvio-live.m3u8]
"""
import argparse
import gzip
import sys
import xml.etree.ElementTree as ET

DEFAULT_UPSTREAM = 'upstream-guide.xml.gz'
DEFAULT_OUTPUT = 'guide.xml.gz'
DEFAULT_PLAYLIST = 'nuvio-live.m3u8'

# Guide channels that must never be matched to a channel of the same name.
# KanalD.ro is the Romanian Kanal D, not the Turkish Kanal D in our playlist.
NEVER_MATCH = {
    'Kanal D': {'KanalD.ro@SD'},
}

UUID_RE = __import__('re').compile(
    r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')


def load_playlist_channels(path):
    """Return ordered [(tvg_id, display_name, group)] from our M3U playlist."""
    channels = []
    tvg_id = None
    group = None
    with open(path, encoding='utf-8-sig') as f:
        for raw in f:
            line = raw.strip()
            if line.startswith('#EXTINF:'):
                head, _sep, display = line.partition(',')
                attrs = dict(__import__('re').findall(r'([A-Za-z0-9_-]+)="([^"]*)"', head))
                tvg_id = attrs.get('tvg-id', '')
                group = attrs.get('group-title', '')
                name = display.strip()
            elif line and not line.startswith('#') and tvg_id is not None:
                channels.append((tvg_id, name, group))
                tvg_id = None
    return channels


def _display_names(chan_el):
    return [d.text.strip() for d in chan_el.findall('display-name') if d.text and d.text.strip()]


def match_channels(playlist_channels, guide_root):
    """Return (mapping name -> guide_id or None, list of match notes)."""
    guide_channels = guide_root.findall('channel')
    by_id = {}
    for c in guide_channels:
        cid = c.get('id')
        if cid:
            by_id[cid] = c
    out = {}
    notes = []
    for tvg_id, name, _group in playlist_channels:
        blocked = NEVER_MATCH.get(name, set())
        chosen = None
        how = ''
        if tvg_id in by_id and tvg_id not in blocked:
            chosen = tvg_id
            how = 'tvg-id'
        else:
            hits = [c.get('id') for c in guide_channels
                    if c.get('id') and c.get('id') not in blocked
                    and name in _display_names(c)]
            named = [h for h in hits if not UUID_RE.match(h)]
            pool = named if named else hits
            if len(pool) == 1:
                chosen = pool[0]
                how = 'display-name'
            elif len(pool) > 1:
                notes.append(f"ambiguous display-name for {name!r}: {pool} (skipped)")
        out[name] = chosen
        if chosen:
            notes.append(f"matched {name!r} -> {chosen} ({how})")
        else:
            notes.append(f"unmatched {name!r} (kept tvg-id {tvg_id!r})")
    return out, notes


def build_subset(upstream_path, playlist_path, output_path):
    """Write guide subset; return stats dict."""
    playlist_channels = load_playlist_channels(playlist_path)
    if not playlist_channels:
        raise SystemExit(f"error: no channels found in playlist {playlist_path}")

    with open(upstream_path, 'rb') as f:
        magic = f.read(2)
    if magic == b'\x1f\x8b':
        with gzip.open(upstream_path, 'rb') as f:
            raw = f.read()
    else:
        with open(upstream_path, 'rb') as f:
            raw = f.read()

    root = ET.fromstring(raw)
    if root.tag != 'tv':
        raise SystemExit(f"error: upstream root element is <{root.tag}>, expected <tv>")

    mapping, notes = match_channels(playlist_channels, root)
    keep_ids = {gid for gid in mapping.values() if gid}

    # Build a fresh <tv> root: keep provenance attributes, drop the upstream
    # generation timestamp so the file only changes when the data changes.
    tv = ET.Element('tv')
    tv.set('generator-info-name', 'nuvio-live-tv guide subset (Broadcast Atlas upstream)')
    tv.set('generator-info-url', 'https://github.com/xeriomy/nuvio-live-tv')
    upstream_date = root.get('date')
    if upstream_date:
        tv.append(ET.Comment(f" upstream Broadcast Atlas date: {upstream_date} "))
    for attr in ('source-info-name', 'source-info-url'):
        if root.get(attr):
            tv.set(attr, root.get(attr))

    upto = len(root.findall('programme'))
    kept_programmes = 0
    for c in root.findall('channel'):
        if c.get('id') in keep_ids:
            tv.append(c)
    for p in root.findall('programme'):
        if p.get('channel') in keep_ids:
            tv.append(p)
            kept_programmes += 1

    ET.indent(tv, space='  ')
    xml_bytes = ET.tostring(tv, encoding='utf-8', xml_declaration=True)
    # XMLTV DTD is optional; a trailing newline keeps the file text-friendly.
    xml_bytes += b'\n'

    with open(output_path, 'wb') as raw_out:
        with gzip.GzipFile(filename='', mode='wb', fileobj=raw_out,
                           compresslevel=9, mtime=0) as gz:
            gz.write(xml_bytes)

    matched = sum(1 for v in mapping.values() if v)
    return {
        'total': len(playlist_channels),
        'matched': matched,
        'unmatched': [name for name, gid in mapping.items() if not gid],
        'mapping': mapping,
        'notes': notes,
        'upstream_channels': len(root.findall('channel')),
        'upstream_programmes': upto,
        'kept_channels': len(keep_ids),
        'kept_programmes': kept_programmes,
        'raw_bytes': len(xml_bytes),
        'gz_bytes': __import__('os').path.getsize(output_path),
        'output': output_path,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description='Build slim EPG subset for our playlist')
    ap.add_argument('upstream', nargs='?', default=DEFAULT_UPSTREAM,
                    help=f'upstream Broadcast Atlas guide.xml.gz (default: {DEFAULT_UPSTREAM})')
    ap.add_argument('-o', '--output', default=DEFAULT_OUTPUT,
                    help=f'output gzip guide (default: {DEFAULT_OUTPUT})')
    ap.add_argument('-p', '--playlist', default=DEFAULT_PLAYLIST,
                    help=f'our M3U playlist (default: {DEFAULT_PLAYLIST})')
    ap.add_argument('-v', '--verbose', action='store_true', help='print every match note')
    args = ap.parse_args(argv)

    stats = build_subset(args.upstream, args.playlist, args.output)
    print(f"EPG coverage: {stats['matched']}/{stats['total']} channels "
          f"({stats['kept_programmes']} programmes, "
          f"{stats['gz_bytes']} bytes gz / {stats['raw_bytes']} bytes xml)")
    print(f"upstream: {stats['upstream_channels']} channels, {stats['upstream_programmes']} programmes")
    if args.verbose:
        for n in stats['notes']:
            print('  ' + n)
    print(f"unmatched ({len(stats['unmatched'])}): " + (', '.join(stats['unmatched']) or 'none'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
