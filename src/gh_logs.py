#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GitHub Actions Log Analyzer
Download and analyze GitHub Actions workflow logs
"""
import os, sys, argparse, requests, zipfile, io
from pathlib import Path

class GitHubActionsLogs:
    def __init__(self, token=None):
        self.token = token or os.environ.get('GITHUB_TOKEN')
        self.session = requests.Session()
        self.session.headers.update({'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28'})
        if self.token:
            self.session.headers['Authorization'] = f'Bearer {self.token}'
    
    def list_workflow_runs(self, repo, limit=10, status=None):
        url = f'https://api.github.com/repos/{repo}/actions/runs'
        params = {'per_page': min(limit, 100)}
        if status:
            params['status'] = status
        response = self.session.get(url, params=params)
        response.raise_for_status()
        return response.json().get('workflow_runs', [])[:limit]
    
    def download_logs(self, repo, run_id, output_dir='logs'):
        url = f'https://api.github.com/repos/{repo}/actions/runs/{run_id}/logs'
        print(f"Downloading logs for run {run_id}...")
        response = self.session.get(url, stream=True)
        response.raise_for_status()
        output_path = Path(output_dir) / str(run_id)
        output_path.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(response.content)) as zf:
            zf.extractall(output_path)
        print(f"Logs extracted to: {output_path}")
        return str(output_path)
    
    def search_in_logs(self, log_dir, keyword, context_lines=2):
        results = []
        log_path = Path(log_dir)
        for log_file in log_path.rglob('*.txt'):
            try:
                with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()
                for i, line in enumerate(lines):
                    if keyword.lower() in line.lower():
                        start, end = max(0, i - context_lines), min(len(lines), i + context_lines + 1)
                        results.append({
                            'file': str(log_file.relative_to(log_path)),
                            'line_number': i + 1,
                            'match': line.strip(),
                            'context': ''.join(lines[start:end])
                        })
            except:
                pass
        return results
    
    def analyze_failures(self, log_dir):
        error_patterns = {
            'timeout': ['timeout', 'timed out'],
            'network': ['connection refused', 'network error'],
            'permission': ['permission denied', 'forbidden'],
            'dependency': ['not found', 'cannot find module'],
            'test_failure': ['test failed', 'assertion'],
            'build_error': ['build failed', 'compilation error']
        }
        analysis = {k: 0 for k in error_patterns}
        analysis['total_errors'], analysis['error_lines'] = 0, []
        for log_file in Path(log_dir).rglob('*.txt'):
            try:
                with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                    for line_num, line in enumerate(f, 1):
                        line_lower = line.lower()
                        if 'error' in line_lower or 'failed' in line_lower:
                            analysis['total_errors'] += 1
                            analysis['error_lines'].append({
                                'file': str(log_file.relative_to(Path(log_dir))),
                                'line': line_num,
                                'content': line.strip()[:200]
                            })
                            for category, patterns in error_patterns.items():
                                if any(p in line_lower for p in patterns):
                                    analysis[category] += 1
                                    break
            except:
                pass
        return analysis

def main():
    parser = argparse.ArgumentParser(description='GitHub Actions Log Analyzer')
    parser.add_argument('--token', help='GitHub Personal Access Token')
    subparsers = parser.add_subparsers(dest='command', required=True)
    
    list_parser = subparsers.add_parser('list', help='List workflow runs')
    list_parser.add_argument('repo', help='Repository (owner/repo)')
    list_parser.add_argument('--limit', type=int, default=10, help='Number of runs')
    list_parser.add_argument('--status', help='Filter by status')
    
    dl_parser = subparsers.add_parser('download', help='Download logs')
    dl_parser.add_argument('repo', help='Repository (owner/repo)')
    dl_parser.add_argument('run_id', type=int, help='Run ID')
    dl_parser.add_argument('--output', default='logs', help='Output directory')
    
    srch_parser = subparsers.add_parser('search', help='Search in logs')
    srch_parser.add_argument('log_dir', help='Log directory')
    srch_parser.add_argument('keyword', help='Search keyword')
    srch_parser.add_argument('--context', type=int, default=2, help='Context lines')
    
    ana_parser = subparsers.add_parser('analyze', help='Analyze failures')
    ana_parser.add_argument('log_dir', help='Log directory')
    
    args = parser.parse_args()
    gh = GitHubActionsLogs(token=args.token)
    
    try:
        if args.command == 'list':
            runs = gh.list_workflow_runs(args.repo, args.limit, args.status)
            print(f"\nFound {len(runs)} workflow runs:\n")
            for run in runs:
                status = run.get('conclusion', 'N/A')
                print(f"[{status}] Run #{run['run_number']} (ID: {run['id']})")
                print(f"  Workflow: {run['name']}")
                print(f"  Status: {run['status']}")
                print(f"  URL: {run['html_url']}\n")
        
        elif args.command == 'download':
            log_dir = gh.download_logs(args.repo, args.run_id, args.output)
            print(f"\nLogs downloaded to: {log_dir}")
        
        elif args.command == 'search':
            results = gh.search_in_logs(args.log_dir, args.keyword, args.context)
            print(f"\nFound {len(results)} matches:\n")
            for i, r in enumerate(results[:50], 1):
                print(f"[{i}] {r['file']}:{r['line_number']}")
                print(f"Match: {r['match']}\n")
                if args.context > 0:
                    print(f"Context:\n{r['context']}")
                    print("-" * 80 + "\n")
        
        elif args.command == 'analyze':
            analysis = gh.analyze_failures(args.log_dir)
            print(f"\n=== Failure Analysis ===")
            print(f"Total errors: {analysis['total_errors']}\n")
            print("Error categories:")
            for cat in ['timeout', 'network', 'permission', 'dependency', 'test_failure', 'build_error']:
                if analysis[cat] > 0:
                    print(f"  {cat}: {analysis[cat]}")
            print(f"\nTop 10 errors:")
            for err in analysis['error_lines'][:10]:
                print(f"  {err['file']}:{err['line']}")
                print(f"    {err['content']}\n")
    
    except requests.exceptions.HTTPError as e:
        print(f"API error: {e}", file=sys.stderr)
        if hasattr(e, 'response') and e.response.status_code == 401:
            print("Hint: Valid GitHub token required", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
