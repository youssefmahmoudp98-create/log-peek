# log-peek

Offline AWS CloudTrail log summarizer. The Python CLI uses Python 3.8+ and the standard library only. No AWS credentials or network access required.

## Run from this directory

```bash
python3 log_peek.py samples/sample.json
python3 log_peek.py samples/lookup_events.json
python3 log_peek.py samples/sample.json.gz
python3 log_peek.py samples/sample.json --top 5 --json
```

All three synthetic samples contain the same three events: CreateUser twice, DeleteUser once, one with errorCode.

Reports count event names, sources, regions, identities, and source IPs. Ties sort alphabetically. Identities use ARN, then userName, then principalId. Missing or invalid field values become `(unknown)`.

## Automated tests

Install pytest on Ubuntu:

```bash
sudo apt install python3-pytest
```

Run the tests:

```bash
python3 -m pytest tests/test_log_peek.py -v
```

Tests cover:

- Records, LookupEvents, and gzip input formats.
- Malformed input and exception handling.
- Empty logs and missing fields.
- Frequency ranking and alphabetical tie-breaking.
- CLI execution, JSON output, and exit codes.

## How it works

The script uses argparse to process command-line arguments, reads and parses JSON, normalizes events, counts repeated values, and prints ranked results.

Supports CloudTrail `Records` arrays and saved LookupEvents `Events` arrays. Each LookupEvents entry contains a `CloudTrailEvent` JSON string that is decoded before processing.

Both formats can also be read from gzip-compressed files.

## jq equivalent

Install jq:

```bash
sudo apt install jq
```

The following pipeline produces the top 10 event names, identities, and source IPs from a Records-format JSON file.

```bash
jq '
def top10:
    group_by(.)
    | map({value: .[0], count: length})
    | sort_by(-.count, .value)
    | .[:10];

.Records
| {
    eventNames: (map(.eventName // "(unknown)") | top10),
    identities: (
        map(
            .userIdentity.arn
            // .userIdentity.userName
            // .userIdentity.principalId
            // "(unknown)"
        ) | top10
    ),
    sourceIPs: (map(.sourceIPAddress // "(unknown)") | top10)
}
' samples/sample.json
```

The pipeline extracts values, groups identical entries, counts occurrences, sorts by descending frequency with alphabetical tie-breaking, and retains the top 10 entries per category.

## Optional AWS export

With AWS CLI configured and `cloudtrail:LookupEvents` permission:

```bash
aws cloudtrail lookup-events --region us-east-1 --output json > lookup.json
python3 log_peek.py lookup.json
```

The included sample files contain synthetic CloudTrail data.
