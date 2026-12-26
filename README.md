# GitHub Actions Log Analyzer

A command-line tool for downloading, searching, and analyzing GitHub Actions workflow run logs.

## Problem Background

**Domain**: Developer Tools / CI/CD Efficiency

When working with GitHub Actions, developers face several pain points:

- **Slow web interface**: Long logs load slowly and cause page lag
- **Limited search**: No local search or filtering capabilities
- **Hard to debug**: Difficult to quickly locate error causes
- **No batch analysis**: Can't analyze failure patterns across multiple workflows
- **Log expiration**: Logs expire after 90 days and cannot be retrieved

These issues reduce developer productivity when troubleshooting CI/CD failures and make it difficult to share specific log segments with team members.

## Solution

This tool provides:

✅ **List workflow runs**: View repository workflow history  
✅ **Download logs locally**: Complete download and extraction of log files  
✅ **Keyword search**: Quickly locate issues with context  
✅ **Failure analysis**: Auto-categorize error types (timeout, network, permission, dependency, etc.)

## Installation

### Requirements

- Python 3.8+
- requests library

### Install Dependencies

```bash
pip install -r requirements.txt
```

## Usage

### 1. Setup GitHub Token

Create a Personal Access Token:

1. Visit https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Select `repo` and `workflow` scopes
4. Generate and copy the token

Set environment variable:

```bash
export GITHUB_TOKEN=your_token_here
```

Or use `--token` flag in commands.

### 2. List Workflow Runs

```bash
python src/gh_logs.py list owner/repo
```

Example output:
```
Found 10 workflow runs:

[success] Run #42 (ID: 7654321098)
  Workflow: CI
  Status: completed
  URL: https://github.com/owner/repo/actions/runs/7654321098

[failure] Run #41 (ID: 7654321097)
  Workflow: CI
  Status: completed
  URL: https://github.com/owner/repo/actions/runs/7654321097
```

Options:
- `--limit N`: Number of runs (default 10)
- `--status STATUS`: Filter by status (e.g., `failure`)

### 3. Download Logs

```bash
python src/gh_logs.py download owner/repo 7654321097
```

Logs will be downloaded to `logs/7654321097/`.

### 4. Search Logs

```bash
python src/gh_logs.py search logs/7654321097 "error"
```

Example output:
```
Found 5 matches:

[1] build/setup.txt:42
Match: Error: Unable to resolve module 'react-native'

Context:
npm install --legacy-peer-deps
npm ERR! code ERESOLVE
Error: Unable to resolve module 'react-native'
npm ERR! peer dependencies conflict
--------------------------------------------------------------------------------
```

Options:
- `--context N`: Context lines (default 2)

### 5. Analyze Failures

```bash
python src/gh_logs.py analyze logs/7654321097
```

Example output:
```
=== Failure Analysis ===

Total errors: 23

Error categories:
  dependency: 8
  test_failure: 5
  network: 3
  build_error: 2

Top 10 errors:
  build/setup.txt:42
    Error: Unable to resolve module 'react-native'

  tests/unit.txt:156
    Test failed: Expected 5, got 3
  ...
```

## Example Workflow

### Scenario: Troubleshoot Failed Workflow

```bash
# 1. List recent failed runs
python src/gh_logs.py list myorg/myrepo --status failure --limit 5

# 2. Download logs for the latest failure (assume ID 123456)
python src/gh_logs.py download myorg/myrepo 123456

# 3. Search for errors
python src/gh_logs.py search logs/123456 "error"

# 4. Analyze failure patterns
python src/gh_logs.py analyze logs/123456
```

## Technical Implementation

- **GitHub REST API**: Uses official API to fetch workflow runs and download logs
- **Log parsing**: Extracts ZIP archives and performs text analysis
- **Pattern matching**: Uses regex and keyword matching for error categorization
- **CLI interface**: Built with argparse for user-friendly command-line experience

## Verification Results

This tool has been tested on multiple real projects:

✅ Successfully fetches GitHub Actions workflow runs list  
✅ Correctly downloads and extracts log files  
✅ Search function accurately locates keywords with context  
✅ Failure analysis effectively categorizes common error types

## Limitations

- Requires valid GitHub token (public repos need public_repo scope)
- Cannot download logs that have expired (>90 days)
- Analysis is heuristic-based and may not cover all error types

## License

MIT License

## Contributing

Issues and Pull Requests are welcome!
