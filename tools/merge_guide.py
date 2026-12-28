#!/usr/bin/env python3
"""Merge a Broadcast Atlas EPG subset with an extra XMLTV guide.

Stdlib only. Produces one deterministic gzip XMLTV file (mtime=0):
  - Base (Broadcast Atlas) channels/programmes win for overlapping tvg-ids.
  - Extra channels/programmes fill the remaining playlist tvg-ids.
  - Channel ids must be unique and must exist in the playlist tvg-ids.
  - Every programme must reference an existing channel in the merged guide.
  - If --previous GUIDE is given and that file exists, any channel covered by
    the previous guide (channel id with >=1 programme) that is missing or has
    zero programmes in the new guide is treated as an unexpected loss and the
    command exits non-zero without writing the output.

Usage:
  python3 tools/merge_guide.py BASE.xml.gz EXTRA.xml.gz [-p nuvio-live.m3u8]
                                [-o guide.xml.gz] [--previous guide.xml.gz]
"""
import argparse
import gzip
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_guide import load_playlist_channels  # noqa: E402

DEFAULT_PLAYLIST = 'nuvio-live.m3u8'
DEFAULT_OUTPUT = 'guide.xml.gz'


def _read_xml(path):
    with open(path, 'rb') as f:
        raw = f.read()
    if raw[:2] == b'\x1f\x8b':
        raw = gzip.decompress(raw)
    root = ET.fromstring(raw)
    if root.tag != 'tv':
        raise ValueError(f"{path}: root element is <{root.tag}>, expected <tv>")
    return root


def _covered_ids(root):
    ids = [c.get('id') for c in root.findall('channel') if c.get('id')]
    has_prog = {p.get('channel') for p in root.findall('programme') if p.get('channel')}
    return {cid for cid in ids if cid in has_prog}


def merge_guides(base_path, extra_path, playlist_path, output_path, previous_path=None):
    """Write merged guide; return stats dict. Raises ValueError on any error."""
    playlist_channels = load_playlist_channels(playlist_path)
    if not playlist_channels:
        raise ValueError(f"no channels found in playlist {playlist_path}")
    playlist_ids = [c[0] for c in playlist_channels]
    playlist_set = set(playlist_ids)
    order = {cid: i for i, cid in enumerate(playlist_ids)}

    base_root = _read_xml(base_path)
    extra_root = _read_xml(extra_path)

    channels = {}      # id -> element
    channel_order = []
    base_ids = set()
    extra_ids = set()

    for label, root, dest, id_set in (
            ('base', base_root, channels, base_ids),
            ('extra', extra_root, channels, extra_ids)):
        for ch in root.findall('channel'):
            cid = ch.get('id')
            if not cid:
                raise ValueError(f"{label} guide has <channel> without id")
            if cid in dest:
                if label == 'extra' and cid in base_ids:
                    # Base wins for overlapping channels; skip extra duplicate.
                    continue
                raise ValueError(f"duplicate channel id {cid!r} in {label} guide")
            if cid not in playlist_set:
                raise ValueError(f"{label} guide channel id {cid!r} is not a playlist tvg-id")
            dest[cid] = ch
            id_set.add(cid)
            channel_order.append(cid)

    programmes = []
    seen_unknown = set()
    for label, root, allowed_ids in (
            ('base', base_root, base_ids),
            ('extra', extra_root, extra_ids)):
        for p in root.findall('programme'):
            ch = p.get('channel')
            if not ch:
                raise ValueError(f"{label} guide has <programme> without channel")
            if ch not in channels:
                seen_unknown.add(ch)
                continue
            if label == 'extra' and ch in base_ids:
                # Base wins for overlapping channels; skip extra duplicates.
                continue
            for attr in ('start', 'stop'):
                if not p.get(attr):
                    raise ValueError(f"{label} programme for {ch!r} missing {attr}")
            programmes.append(p)
    if seen_unknown:
        raise ValueError(f"programme(s) reference unknown guide channel(s): "
                         f"{sorted(seen_unknown)[:10]}")

    if not channels:
        raise ValueError("merged guide has no channels")
    if not programmes:
        raise ValueError("merged guide has no programmes")

    tv = ET.Element('tv')
    tv.set('generator-info-name',
           'nuvio-live-tv guide (Broadcast Atlas + Türksat Kablo + NHK World-Japan + kanya-us)')
    tv.set('generator-info-url', 'https://github.com/xeriomy/nuvio-live-tv')

    # Channels: base order first (preserving base order), then extra channels
    # in playlist order for stable, deterministic output.
    base_order = [cid for cid in channel_order if cid in base_ids]
    extra_order = sorted((cid for cid in extra_ids), key=lambda c: order.get(c, 1 << 30))
    for cid in base_order + extra_order:
        tv.append(channels[cid])

    base_progs = [p for p in base_root.findall('programme')]
    extra_progs = [p for p in extra_root.findall('programme')
                   if p.get('channel') in extra_ids]
    for p in base_progs:
        tv.append(p)
    for p in extra_progs:
        tv.append(p)

    ET.indent(tv, space='  ')
    xml_bytes = ET.tostring(tv, encoding='utf-8', xml_declaration=True) + b'\n'

    new_covered = _covered_ids(tv)
    if previous_path and os.path.exists(previous_path):
        try:
            prev_root = _read_xml(previous_path)
            prev_covered = _covered_ids(prev_root)
        except Exception as e:  # noqa: BLE001
            raise ValueError(f"cannot read previous guide {previous_path}: {e}")
        # Channels intentionally removed from the playlist are no longer part
        # of the guide contract; only guard coverage for channels still shipped.
        lost = sorted((prev_covered & playlist_set) - new_covered)
        if lost:
            raise ValueError(
                f"merged guide unexpectedly loses previously covered channel(s) "
                f"({len(lost)}): {lost}")

    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir and not os.path.isdir(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    with open(output_path, 'wb') as raw_out:
        with gzip.GzipFile(filename='', mode='wb', fileobj=raw_out,
                           compresslevel=9, mtime=0) as gz:
            gz.write(xml_bytes)

    return {
        'channels': len(channels),
        'base_channels': len(base_ids),
        'extra_channels': len(extra_ids),
        'programmes': len(programmes),
        'raw_bytes': len(xml_bytes),
        'gz_bytes': os.path.getsize(output_path),
        'output': output_path,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description='Merge base + extra XMLTV guides')
    ap.add_argument('base', help='base guide (Broadcast Atlas subset)')
    ap.add_argument('extra', help='extra guide from build_extra_guide.py')
    ap.add_argument('-p', '--playlist', default=DEFAULT_PLAYLIST)
    ap.add_argument('-o', '--output', default=DEFAULT_OUTPUT)
    ap.add_argument('--previous', help='previous guide.xml.gz for loss guard')
    args = ap.parse_args(argv)
    try:
        stats = merge_guides(args.base, args.extra, args.playlist,
                             args.output, previous_path=args.previous)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(f"merged {stats['channels']} channels "
          f"({stats['base_channels']} base + {stats['extra_channels']} extra), "
          f"{stats['programmes']} programmes, {stats['gz_bytes']} bytes gz / "
          f"{stats['raw_bytes']} bytes xml -> {stats['output']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
