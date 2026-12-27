#!/usr/bin/env python3
"""Open/update/close the daily-check tracking issue on GitHub via `gh`.

Never touches the playlist or guide: reporting only. Reads the verifier JSON
report and logs, then:
  - if anything failed: opens a tracking issue, or comments on the existing
    open one;
  - if everything passed and an open tracking issue exists: comments and
    closes it.

Usage (in the workflow):
  python3 tools/report_issue.py --report report.json --probe-log probe.log \
      --probe-exit 0 --guide-exit 0 --run-url URL [--run-url-full URL]
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
import tempfile

TITLE = 'Daily check failures — stream / EPG'


def _gh(*args, input_text=None):
    proc = subprocess.run(['gh', *args], input=input_text, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args)} failed ({proc.returncode}): {proc.stderr.strip()}")
    return proc.stdout.strip()


def _tail(path, lines=25):
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            return ''.join(f.readlines()[-lines:]).strip()
    except OSError:
        return ''


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--report', default='report.json')
    ap.add_argument('--probe-log', default='probe.log')
    ap.add_argument('--guide-log', default='guide-verify.log')
    ap.add_argument('--guide-build-log', default='guide-build.log')
    ap.add_argument('--probe-exit', default='1')
    ap.add_argument('--guide-build-exit', default='')
    ap.add_argument('--guide-exit', default='1')
    ap.add_argument('--run-url', default='')
    ap.add_argument('--dry-run', action='store_true', help='print the body, do not call gh')
    args = ap.parse_args(argv)

    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    failures = []
    recovered = []
    total = 0
    report_missing = False
    try:
        with open(args.report, encoding='utf-8') as f:
            report = json.load(f)
    except (OSError, ValueError):
        report = None
        report_missing = True
    results = (report or {}).get('results') or []
    for r in results:
        total += 1
        if not r.get('ok'):
            failures.append(r)
        elif r.get('attempts', 1) > 1:
            recovered.append(r)
    grammar_errors = (report or {}).get('grammar_errors') or []

    probe_exit = str(args.probe_exit).strip()
    guide_build_exit = str(args.guide_build_exit).strip()
    guide_ok = (str(args.guide_exit).strip() == '0'
                and guide_build_exit in ('', '0', 'success'))
    # An empty probe exit means the step never reported; treat as failure.
    probe_ok = probe_exit == '0' and not report_missing and not grammar_errors and not failures

    lines = [f"Daily check run: {args.run_url or '(no run URL)'}", f"Time (UTC): {now}", '']
    if report_missing:
        lines.append('**Stream probe:** no report produced (verifier did not finish). See log tail below.')
        failures = failures or [{'name': '(probe did not run)', 'error': 'no report.json'}]
    else:
        lines.append(f"**Stream probe:** {total - len(failures)}/{total} channels OK"
                     + ('' if probe_ok else f' — exit code {probe_exit or "?"}'))
        if grammar_errors:
            lines.append('')
            lines.append('Grammar errors:')
            lines += [f"- {e}" for e in grammar_errors]
        if failures:
            lines.append('')
            lines.append('| Channel | Error |')
            lines.append('|---|---|')
            for r in failures:
                err = str(r.get('error', '')).replace('|', '\\|')[:200]
                lines.append(f"| {r.get('name', '?')} | {err} |")
        if recovered:
            names = ', '.join(f"{r.get('name', '?')} ({r.get('attempts')} tries)" for r in recovered)
            lines.append('')
            lines.append(f"Recovered on retry (transient): {names}")
    lines.append('')
    if guide_ok:
        lines.append('**EPG refresh:** OK (fresh EPG guide built and validated).')
    else:
        lines.append('**EPG refresh:** FAILED (existing guide.xml.gz left untouched).')
        build_tail = _tail(args.guide_build_log)
        verify_tail = _tail(args.guide_log)
        if build_tail:
            lines += ['', '```', build_tail[-2000:], '```']
        if verify_tail:
            lines += ['', '```', verify_tail[-2000:], '```']
    if not probe_ok and not report_missing:
        tail = _tail(args.probe_log)
        if tail:
            lines += ['', 'Probe log tail:', '```', tail[-3000:], '```']
    lines += [
        '',
        '---',
        'This report is informational only. The daily workflow **never** auto-swaps stream URLs, '
        '**never** deletes channels, and **only** commits refreshed `guide.xml.gz` changes — '
        "test runners run from a different network/region than the playlist owner, so a runner "
        'failure is a signal to re-verify locally, not proof that a channel is dead.',
        f'Re-verify locally: `python3 tools/verify_playlist.py nuvio-live.m3u8`',
    ]
    body = '\n'.join(lines)

    if args.dry_run:
        print(body)
        return 0

    open_issues = json.loads(_gh('issue', 'list', '--state', 'open', '--limit', '100',
                                 '--json', 'number,title'))
    existing = next((i for i in open_issues if i.get('title') == TITLE), None)
    healthy = probe_ok and guide_ok

    with tempfile.NamedTemporaryFile('w', suffix='.md', delete=False, encoding='utf-8') as tf:
        tf.write(body)
        body_file = tf.name
    try:
        if healthy and existing:
            _gh('issue', 'comment', str(existing['number']), '--body-file', body_file)
            _gh('issue', 'close', str(existing['number']))
            print(f"commented and closed issue #{existing['number']}")
        elif healthy:
            print('all checks passed; no open tracking issue to update')
        elif existing:
            _gh('issue', 'comment', str(existing['number']), '--body-file', body_file)
            print(f"updated issue #{existing['number']}: {TITLE}")
        else:
            out = _gh('issue', 'create', '--title', TITLE, '--body-file', body_file)
            print(f"opened issue: {out}")
    finally:
        try:
            os.unlink(body_file)
        except OSError:
            pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
