#!/usr/bin/env python3
"""Generate bounded synthetic inputs; catalogue is not live data or readiness evidence."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path


def materialize(value, depth=0):
    if depth > 12:
        raise ValueError('配方嵌套过深')
    if isinstance(value, dict) and set(value) == {'$repeat'}:
        recipe = value['$repeat']
        if not isinstance(recipe, dict) or set(recipe) != {'text', 'count'}:
            raise ValueError('repeat需要text/count')
        text, count = recipe['text'], recipe['count']
        if not isinstance(text, str) or type(count) is not int or not 0 <= count <= 10000 or len(text) * count > 10000:
            raise ValueError('repeat长度或类型无效')
        return text * count
    if isinstance(value, dict) and set(value) == {'$concat'}:
        parts = value['$concat']
        if not isinstance(parts, list) or len(parts) > 100:
            raise ValueError('concat需要有界数组')
        result = [materialize(part, depth + 1) for part in parts]
        if not all(isinstance(part, str) for part in result) or sum(map(len, result)) > 10000:
            raise ValueError('concat只能连接有界文本')
        return ''.join(result)
    if isinstance(value, dict):
        if any(k.startswith('$') for k in value):
            raise ValueError('未知配方操作')
        return {k: materialize(v, depth + 1) for k, v in value.items()}
    if isinstance(value, list):
        if len(value) > 1000:
            raise ValueError('数组过长')
        return [materialize(v, depth + 1) for v in value]
    return value


def build(recipes):
    if recipes.get('schema_version') != '1.0' or not isinstance(recipes.get('samples'), list) or not recipes['samples']:
        raise ValueError('需要非空samples及schema_version=1.0')
    if len(recipes['samples']) > 1000:
        raise ValueError('样本数超过上限')
    samples, ids = [], set()
    for item in recipes['samples']:
        sid = item.get('instance_id')
        if not isinstance(sid, str) or not sid.strip() or sid in ids:
            raise ValueError('样本编号缺失或重复')
        ids.add(sid)
        if not isinstance(item.get('data_ref'), str) or not item['data_ref'].strip():
            raise ValueError('样本需关联数据清单S项')
        if not isinstance(item.get('expected_source'), str) or not item['expected_source'].strip():
            raise ValueError('需要独立预期来源')
        if 'input' not in item or 'expected' not in item:
            raise ValueError('输入与独立预期必须分别提供')
        samples.append({'instance_id': sid, 'data_ref': item['data_ref'],
                        'input': materialize(item['input']),
                        'expected': item['expected'], 'expected_source': item['expected_source'],
                        'evidence_kind': 'synthetic_fixture', 'live_readiness_verified': False})
    return {'schema_version': '1.0', 'evidence_kind': 'synthetic_fixture',
            'created_at': datetime.now(timezone.utc).isoformat(), 'samples': samples,
            'limitation': '仅生成离线输入，不推导业务预期、不创建商品、不证明业务环境或场景通过。'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recipes', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    try:
        raw = args.recipes.read_bytes()
        if len(raw) > 2_000_000:
            raise ValueError('配方文件过大')
        data = build(json.loads(raw))
        data['recipe_sha256'] = hashlib.sha256(raw).hexdigest()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('x', encoding='utf-8') as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write('\n')
        print(args.output)
    except (ValueError, OSError, TypeError) as error:
        parser.exit(2, str(error) + '\n')


if __name__ == '__main__':
    main()
