# log-peek

Offline CloudTrail summary tool. Python 3.8+ standard library only; no jq, pip packages, credentials, or network access required.

## Run from this directory

```bash
python3 log_peek.py samples/sample.json
python3 log_peek.py samples/lookup_events.json
python3 log_peek.py samples/sample.json.gz
python3 log_peek.py samples/sample.json --top 5 --json
python3 -m unittest discover -s tests -v
```

All three synthetic samples contain the same three events: CreateUser twice, DeleteUser once, one with errorCode. Reports count event names, sources, regions, identities, and source IPs. Ties sort alphabetically. Identities use ARN, then userName, then principalId; missing fields become `(unknown)`. These are identity strings, not unique people. Error counts are not security verdicts.

## How it works

In `python3 log_peek.py samples/sample.json`, the shell starts Python, which executes log_peek.py. The script uses argparse to interpret the next argument as the file path. The path is relative to the current terminal directory. The script opens it, parses JSON, counts values, and prints results.

Supports CloudTrail `Records` arrays and saved LookupEvents `Events` arrays. Each LookupEvents entry must contain a CloudTrailEvent JSON string: the script decodes the outer file, then that nested string. It processes every array entry; `[0]` would select only the first. Either format may be compressed with gzip and a `.gz` suffix.

Malformed JSON, bad wrappers, non-object records, and invalid nested JSON fail with a nonzero exit status. Empty arrays are valid. Optional event fields may be absent. Duplicate entries count as supplied. Files are read into memory, so this is intended for modest exports rather than huge datasets.

## Optional AWS export

With AWS CLI already configured and cloudtrail:LookupEvents permission:

```bash
aws cloudtrail lookup-events --region us-east-1 --output json > lookup.json
python3 log_peek.py lookup.json
```

Use the full JSON response without a query transformation. This tool reads local exports only; it does not call AWS or follow NextToken. AWS CLI normally handles pagination, but limited exports yield limited summaries. LookupEvents event history does not cover all trail event types.

## Verification and limits

Input shapes checked against official AWS documentation; tests use synthetic fixtures. No live AWS or LocalStack validation was performed. This is a learning and inspection tool, not a full schema validator, threat detector, or streaming processor. Review real logs for sensitive information before sharing them.

References:
- https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-log-file-examples.html
- https://docs.aws.amazon.com/awscloudtrail/latest/APIReference/API_LookupEvents.html
- https://docs.aws.amazon.com/cli/latest/reference/cloudtrail/lookup-events.html
