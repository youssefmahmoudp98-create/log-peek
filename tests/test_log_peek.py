"""Pytest tests for the log_peek.py version with parse_events/load_events."""

import json
from pathlib import Path
import subprocess
import sys

import pytest
import log_peek


ROOT = Path(__file__).resolve().parents[1]


def test_formats():
    baseline = log_peek.load_events(ROOT / 'samples' / 'sample.json')

    for name in ('lookup_events.json', 'sample.json.gz'):
        assert baseline == log_peek.load_events(ROOT / 'samples' / name)

    summary = log_peek.summarize(baseline)

    assert summary['totalEvents'] == 3
    assert summary['eventsWithErrorCode'] == 1
    assert summary['top']['eventNames'][0] == {
        'value': 'CreateUser',
        'count': 2
    }


def test_invalid():
    invalid_documents = (
        [],
        {},
        {'Records': {}},
        {'Records': [1]},
        {'Records': [], 'Events': []},
        {'Events': [{}]},
        {'Events': [{'CloudTrailEvent': '{'}]},
        {'Events': [{'CloudTrailEvent': '[]'}]},
    )

    for value in invalid_documents:
        with pytest.raises(ValueError):
            log_peek.parse_events(value)


def test_empty_missing_and_ties():
    assert log_peek.summarize([])['totalEvents'] == 0

    assert (
        log_peek.summarize([{}])['top']['identities'][0]['value']
        == '(unknown)'
    )

    assert (
        log_peek.summarize([{'eventName': 'Z'}, {'eventName': 'A'}], 1)
        ['top']['eventNames'][0]['value']
        == 'A'
    )


def test_cli():
    for name in ('sample.json', 'lookup_events.json', 'sample.json.gz'):
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / 'log_peek.py'),
                str(ROOT / 'samples' / name),
                '--json'
            ],
            capture_output=True,
            text=True
        )

        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout)['totalEvents'] == 3

    for args in (
        ['missing.json'],
        ['samples/sample.json', '--top', '0']
    ):
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / 'log_peek.py'),
                *args
            ],
            capture_output=True,
            text=True
        )

        assert result.returncode != 0
        assert 'Traceback' not in result.stderr