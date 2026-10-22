#!/usr/bin/env python3
"""Capture explicitly selected files/lines; never traverse repositories or use Git."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path


def capture(root, source, start, end, *, kind='source', version=None):
    root = Path(root).resolve(strict=True)
    path = Path(source).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError('文件必须属于明确授权的材料根目录')
    if kind not in ('source', 'developer_document'):
        raise ValueError('材料类型无效')
    raw = path.read_bytes()
    if len(raw) > 2_000_000:
        raise ValueError('材料过大，请缩小文件范围')
    lines = raw.decode('utf-8').splitlines()
    if not 1 <= start <= end <= len(lines) or end - start >= 250:
        raise ValueError('行号越界或一次超过250行')
    return {'schema_version': '1.0', 'evidence_kind': kind,
            'root': str(root), 'file': str(path.relative_to(root)),
            'sha256': hashlib.sha256(raw).hexdigest(),
            'provided_version': version, 'deployment_verified': False,
            'captured_at': datetime.now(timezone.utc).isoformat(),
            'start_line': start, 'end_line': end,
            'lines': [{'line': n, 'text': lines[n - 1]} for n in range(start, end + 1)],
            'limitation': '读取选定材料不证明调用可达、业务正确、实际部署或影响分析完整；开发文档不能冒充源码。'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--file', required=True, type=Path)
    parser.add_argument('--start', required=True, type=int)
    parser.add_argument('--end', required=True, type=int)
    parser.add_argument('--kind', choices=['source', 'developer_document'], default='source')
    parser.add_argument('--version')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    try:
        result = capture(args.root, args.file, args.start, args.end, kind=args.kind, version=args.version)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('x', encoding='utf-8') as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
        print(args.output)
    except (ValueError, OSError, UnicodeError) as error:
        parser.exit(2, str(error) + '\n')


if __name__ == '__main__':
    main()
