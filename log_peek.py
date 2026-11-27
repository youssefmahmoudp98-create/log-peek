#!/usr/bin/env python3
"""Summarize saved CloudTrail JSON using only the Python standard library."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import sys


def parse_events(document):
    """Validate and normalize Records or LookupEvents Events to event dictionaries."""
    if not isinstance(document, dict):
        raise ValueError('expected a JSON object containing Records or Events')
    keys = [key for key in ('Records', 'Events') if key in document]
    if len(keys) != 1:
        raise ValueError('expected exactly one of Records or Events')
    key = keys[0]
    if not isinstance(document[key], list):
        raise ValueError(f'{key} must be an array')
    result = []
    for index, item in enumerate(document[key]):
        location = f'{key}[{index}]'
        if not isinstance(item, dict):
            raise ValueError(f'{location} must be an object')
        if key == 'Events':
            raw = item.get('CloudTrailEvent')
            if not isinstance(raw, str):
                raise ValueError(f'{location}.CloudTrailEvent must be a JSON string')
            try:
                item = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f'{location}.CloudTrailEvent contains invalid JSON: {exc.msg}') from exc
            if not isinstance(item, dict):
                raise ValueError(f'{location}.CloudTrailEvent must decode to an object')
        result.append(item)
    return result


def load_events(path):
    path = Path(path)
    opener = gzip.open if path.suffix.lower() == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig') as stream:
        return parse_events(json.load(stream))


def label(value):
    return value if isinstance(value, str) and value else '(unknown)'


def summarize(events, top=10):
    identities = []
    for event in events:
        identity = event.get('userIdentity')
        identity = identity if isinstance(identity, dict) else {}
        identities.append(label(identity.get('arn') or identity.get('userName') or identity.get('principalId')))
    fields = {
        'eventNames': [label(e.get('eventName')) for e in events],
        'eventSources': [label(e.get('eventSource')) for e in events],
        'regions': [label(e.get('awsRegion')) for e in events],
        'identities': identities,
        'sourceIPs': [label(e.get('sourceIPAddress')) for e in events],
    }
    return {'totalEvents': len(events),
            'eventsWithErrorCode': sum(bool(e.get('errorCode')) for e in events),
            'top': {name: [{'value': value, 'count': count} for value, count in
                           sorted(Counter(values).items(), key=lambda pair: (-pair[1], pair[0]))[:top]]
                    for name, values in fields.items()}}


def positive_int(text):
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError('must be at least 1')
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', help='Records or LookupEvents JSON file, optionally gzip compressed')
    parser.add_argument('--top', type=positive_int, default=10, help='entries per category (default: 10)')
    parser.add_argument('--json', action='store_true', help='print machine-readable summary')
    args = parser.parse_args(argv)
    try:
        summary = summarize(load_events(args.path), args.top)
    except (OSError, EOFError, UnicodeError, ValueError) as exc:
        print(f'log-peek: {exc}', file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"Total events: {summary['totalEvents']}")
        print(f"Events with errorCode: {summary['eventsWithErrorCode']}")
        for category, rows in summary['top'].items():
            print(f'\nTop {args.top} {category}:')
            for row in rows:
                print(f"  {row['count']:>5}  {row['value']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
