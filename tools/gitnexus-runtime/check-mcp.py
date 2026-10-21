#!/usr/bin/env python3
"""Probe a fresh GitNexus MCP process using the saved Codex configuration.

Only queries the existing index. Does not restart the app or rebuild indexes.
"""

import argparse
import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tomllib
from urllib.parse import urlsplit, urlunsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/gitnexus'))
from gitnexus_storage import index_metadata


PROBE = r"""
import { pathToFileURL } from 'node:url';
const root = process.env.GITNEXUS_PROBE_SDK;
const { Client } = await import(pathToFileURL(root + '/client/index.js'));
const { StdioClientTransport } = await import(pathToFileURL(root + '/client/stdio.js'));
const client = new Client({name: 'dev2-governance-check', version: '1.0.0'});
const transport = new StdioClientTransport({
  command: process.env.GITNEXUS_PROBE_COMMAND,
  args: JSON.parse(process.env.GITNEXUS_PROBE_ARGS),
  env: process.env,
  stderr: 'ignore',
});
const timeout = setTimeout(() => process.exit(2), 45000);
try {
  await client.connect(transport);
  const result = await client.callTool({name: 'query', arguments: {
    repo: 'jzt-item-cc', search_query: 'ItemStoreInfoActiveMinApiImpl',
    limit: 1, max_symbols: 1, maxTokens: 1600, include_content: false,
  }}, undefined, {timeout: 35000});
  const blocks = (result.content ?? []).filter(c => c.type === 'text').map(c => c.text);
  const payload = JSON.parse(blocks[0].split('\n\n---')[0]);
  const warning = payload.warning ?? null;
  const matched = (payload.definitions?.length ?? 0) + (payload.process_symbols?.length ?? 0);
  const ok = !result.isError && !payload.error && !warning && matched > 0;
  process.stdout.write(JSON.stringify({ok, warning, matched, timing: payload.timing}) + '\n');
  if (!ok) process.exitCode = 1;
} finally {
  await client.close();
  clearTimeout(timeout);
}
"""


def safe_endpoint(value):
    if not isinstance(value, str):
        return None
    try:
        parts = urlsplit(value)
        host = parts.hostname or ''
        if ':' in host:
            host = '[' + host + ']'
        if parts.port:
            host += ':' + str(parts.port)
        return urlunsplit((parts.scheme, host, parts.path,
                           '[REDACTED]' if parts.query else '', ''))
    except ValueError:
        return '[INVALID ENDPOINT]'


def run_probe(config):
    server = tomllib.loads(config.read_text())['mcp_servers']['gitnexus']
    if not isinstance(server, dict):
        raise ValueError('MCP server configuration must be an object')
    embedding = server.get('env', {})
    if not isinstance(embedding, dict) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in embedding.items()
    ):
        raise ValueError('MCP environment must contain string values')
    arguments = server.get('args', [])
    if not isinstance(arguments, list) or not all(isinstance(value, str) for value in arguments):
        raise ValueError('MCP arguments must be a list of strings')
    command = shutil.which(server['command'])
    if not command:
        raise ValueError('Configured GitNexus command is unavailable')
    package = None
    for parent in Path(command).resolve().parents:
        candidate = parent / 'package.json'
        if candidate.is_file():
            metadata = json.loads(candidate.read_text())
            if isinstance(metadata, dict) and metadata.get('name') == 'gitnexus':
                package = parent
                break
    if package is None:
        raise ValueError('Could not locate the installed GitNexus SDK')
    env = os.environ.copy()
    env.update(embedding)
    env.update({
        'GITNEXUS_PROBE_SDK': str(package / 'node_modules/@modelcontextprotocol/sdk/dist/esm'),
        'GITNEXUS_PROBE_COMMAND': command,
        'GITNEXUS_PROBE_ARGS': json.dumps(arguments),
    })
    result = subprocess.run(['node', '--input-type=module', '-'], input=PROBE,
                            env=env, capture_output=True, text=True, timeout=50)
    try:
        probe = json.loads(result.stdout)
        if not isinstance(probe, dict):
            raise ValueError('Unexpected MCP result')
    except json.JSONDecodeError:
        probe = {'ok': False, 'error': 'MCP probe did not return a valid result; check the local installation'}
    # Keep only expected diagnostics; arbitrary server messages can contain URLs
    # or credentials. Do not persist raw stdout/stderr or configuration secrets.
    safe_probe = {
        'ok': probe.get('ok') is True and not probe.get('warning') and not probe.get('error'),
        'warning': 'MCP_QUERY_WARNING' if probe.get('warning') else None,
        'matched': probe.get('matched') if isinstance(probe.get('matched'), int) else None,
    }
    if probe.get('error'):
        safe_probe['error'] = 'MCP_QUERY_FAILED'
    index = index_metadata(Path(__file__).resolve().parents[2] / 'jzt-item-cc', env)
    if not isinstance(index, dict):
        raise ValueError('Index metadata must be an object')
    return {
        'embedding': {
            'GITNEXUS_EMBEDDING_URL': safe_endpoint(embedding.get('GITNEXUS_EMBEDDING_URL')),
            'GITNEXUS_EMBEDDING_MODEL': embedding.get('GITNEXUS_EMBEDDING_MODEL'),
            'GITNEXUS_EMBEDDING_DIMS': embedding.get('GITNEXUS_EMBEDDING_DIMS'),
        },
        'index_dims': index.get('embeddingDims'),
        'query': safe_probe,
        'exit_code': result.returncode,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=Path.home() / '.codex/config.toml')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    report = {
        'checked_at': datetime.datetime.now().astimezone().isoformat(),
        'scope': 'Fresh MCP process using saved config; does not verify an already connected session',
    }
    try:
        report.update(run_probe(args.config))
    except subprocess.TimeoutExpired:
        report.update({'query': {'ok': False, 'error': 'MCP_PROBE_TIMEOUT'}, 'exit_code': 124})
    except (OSError, ValueError, KeyError, TypeError):
        report.update({'query': {'ok': False, 'error': 'MCP_CONFIG_OR_PROBE_INVALID'}, 'exit_code': 1})
    text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    output_failed = False
    if args.output:
        try:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(text)
        except OSError:
            output_failed = True
            report['output_error'] = 'FAILED_TO_SAVE_REPORT'
            text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    print(text, end='')
    return 0 if not output_failed and report['exit_code'] == 0 and report['query'].get('ok') else 1


if __name__ == '__main__':
    raise SystemExit(main())
