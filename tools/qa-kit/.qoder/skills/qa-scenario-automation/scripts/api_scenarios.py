#!/usr/bin/env python3
"""Draft case-linked configs and run bounded, declared read-only HTTP checks.

No model, browser, business writes, arbitrary code, automatic retries or signing.
Uses existing assertion run/manifest protocol and keeps every parameter instance.
"""
import argparse
from time import perf_counter
import copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener

import summarize_results as results

_fmt_spec = importlib.util.spec_from_file_location('qa_case_format', Path(__file__).resolve().parents[2] / 'qa-design/scripts/case_format.py')
_fmt = importlib.util.module_from_spec(_fmt_spec)
_fmt_spec.loader.exec_module(_fmt)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    raw = Path(path).read_bytes()
    if len(raw) > 4_000_000:
        raise ValueError('配置/证据文件过大')
    return json.loads(raw, object_pairs_hook=results.unique_object, parse_constant=results.reject_constant)


def save(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def local(root, relative):
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute() or '..' in Path(relative).parts:
        raise ValueError('输入必须为需求内相对文件路径')
    path = (root / relative).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError('输入越出需求或不是文件')
    return path


def pointer(value, expression):
    if not isinstance(expression, str) or (expression and not expression.startswith('/')):
        raise ValueError('观察点必须为JSON Pointer')
    for part in expression.split('/')[1:] if expression else []:
        part = part.replace('~1', '/').replace('~0', '~')
        if isinstance(value, list):
            if not re.fullmatch(r'0|[1-9]\d*', part):
                raise KeyError(part)
            value = value[int(part)]
        elif isinstance(value, dict):
            value = value[part]
        else:
            raise KeyError(part)
    return value


def equal(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(actual, dict):
        return set(actual) == set(expected) and all(equal(actual[k], expected[k]) for k in actual)
    if isinstance(actual, list):
        return len(actual) == len(expected) and all(equal(a, b) for a, b in zip(actual, expected))
    return actual == expected


def definitions(text):
    found = {}
    for case in _fmt.read_cases(text):
        cid, body, fields = case['id'], case['body'], case['fields']
        expectation = re.search(r'^- 预期（必查断言）：\s*\n((?:[ \t]+.*\n?)+)', body, re.M)
        aids = re.findall(r'^\s+- (A[1-9]\d*)[（(].*?[）)][:：](.+)$', expectation[1], re.M) if expectation else []
        if not aids or len(aids) != len({a for a, _ in aids}):
            raise ValueError(cid + '必查断言未识别或重复')
        found[cid] = {'id': cid, 'title': case['title'], 'batch': fields.get('批次'),
                      'requirements': re.findall(r'\b(?:FR|NFR|SC)-\d+\b', fields.get('需求', '')),
                      'data_refs': re.findall(r'\bS-\d+\b', fields.get('数据', '')),
                      'dependency_refs': re.findall(r'\bD-\d+\b', fields.get('依赖', '')),
                      'c1_record': fields.get('C1'),
                      'planned_execution_mode': fields.get('执行方式'),
                      'human_review_required': fields.get('人工复核', '').startswith('需要'),
                      'human_review_assertions': [cid + '-' + a for a in re.findall(r'\bA[1-9]\d*\b', fields.get('人工复核断言', ''))],
                      'assertions': {cid + '-' + a: value.strip() for a, value in aids}}
        human = fields.get('人工复核', '')
        if not human.startswith(('需要', '不需要')):
            raise ValueError(cid + '缺少人工复核范围')
        if found[cid]['human_review_required'] and not found[cid]['human_review_assertions']:
            found[cid]['human_review_assertions'] = list(found[cid]['assertions'])
    if not found:
        raise ValueError('未找到正式TC标题')
    return found


def draft(feature, cases_file, batches):
    root = Path(feature).resolve(strict=True)
    if cases_file == 'qa/cases.md' and not (root / 'qa/cases.md').exists() and (root / 'qa/test-cases.md').exists():
        cases_file = 'qa/test-cases.md'
    cases = definitions(local(root, cases_file).read_text(encoding='utf-8'))
    selected = [c for c in cases.values() if c['batch'] in batches]
    if {c['batch'] for c in selected} != set(batches):
        raise ValueError('批次不存在或为空')
    return {'schema_version': '1.0', 'state': 'draft', 'feature': str(root),
            'baseline_files': {'spec': 'spec.md', 'cases': cases_file},
            'baseline': {'spec': 'sha256:' + digest(local(root, 'spec.md')), 'cases': 'sha256:' + digest(local(root, cases_file))},
            'target': {'build': None, 'environment': None, 'validation_layer': None}, 'base_url': None,
            'headers_env': {}, 'preflight': {'ready': False, 'evidence': []},
            'scope_authorization': {'operation': 'read_only_query', 'evidence': None},
            'instance_scope': {'file': None, 'sha256': None},
            'timeout_seconds': 10,
            'cases': [dict(c, requests=[{'instance_id': None, 'method': None, 'path': None,
                                        'body': None, 'query_env': {},
                                        'checks': [{'id': aid, 'pointer': None,
                                                    'expected_source': {'file': None, 'sha256': None, 'pointer': None}}
                                                   for aid in c['assertions']]}]) for c in selected],
            'note': '配置草案，不是人员确认或运行结果；补齐真实入口/样本/全部参数实例及独立预期后核对清单。复杂页面/文件/内部调用断言交实际适配器，不用单次HTTP代替。'}


def env_values(mapping):
    if not isinstance(mapping, dict):
        raise ValueError('认证/签名配置需要环境变量映射')
    resolved = {}
    for key, name in mapping.items():
        if not isinstance(key, str) or not re.fullmatch(r'[A-Za-z0-9_-]+', key) or not isinstance(name, str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name):
            raise ValueError('环境变量映射无效')
        value = os.environ.get(name)
        if not value or '\n' in value or '\r' in value:
            raise ValueError('需要本机配置的认证/签名环境变量：' + name)
        resolved[key] = value
    return resolved


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def transport(url, method, body, headers, timeout):
    payload = None if body is None else json.dumps(body, ensure_ascii=False, allow_nan=False).encode('utf-8')
    request = Request(url, data=payload, headers={**headers, 'Content-Type': 'application/json'}, method=method)
    try:
        response = build_opener(NoRedirect).open(request, timeout=timeout)
    except HTTPError as error:
        response = error
    with response:
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError('响应过大')
        return {'http_status': response.code,
                'body': json.loads(raw, object_pairs_hook=results.unique_object, parse_constant=results.reject_constant)}


def redact(value, secrets):
    if isinstance(value, dict):
        return {k: '[REDACTED]' if re.search(r'token|password|authorization|cookie|secret|^_s$', k, re.I)
                else redact(v, secrets) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v, secrets) for v in value]
    if isinstance(value, str):
        for secret in secrets:
            value = value.replace(secret, '[REDACTED]')
    return value


def validate(config, manifest):
    if config.get('schema_version') != '1.0' or config.get('state') != 'ready':
        raise ValueError('配置未就绪')
    root = Path(config['feature']).resolve(strict=True)
    for name in ('spec', 'cases'):
        actual = digest(local(root, config['baseline_files'][name]))
        valid_references = (actual, 'sha256:' + actual)
        if config['baseline'][name] not in valid_references:
            raise ValueError('规格/用例发生变化：' + name)
        if manifest.get('baseline', {}).get(name) not in valid_references:
            raise ValueError('独立清单与当前文件内容哈希不一致：' + name)
    definitions_by_id = definitions(local(root, config['baseline_files']['cases']).read_text(encoding='utf-8'))
    target = config.get('target', {})
    if not all(isinstance(target.get(k), str) and target[k].strip() for k in ('build', 'environment')):
        raise ValueError('缺少实际版本/环境')
    if target.get('validation_layer') not in ('mock', 'environment'):
        raise ValueError('必须明确实际验证层级mock/environment；HTTP可达不证明真实链路')
    if 'versions' in target:
        versions = target['versions']
        if not isinstance(versions, dict) or not versions or any(
                role not in ('frontend', 'backend') or not isinstance(version, str) or not version.strip()
                for role, version in versions.items()):
            raise ValueError('target.versions必须为实际前后端角色及版本的非空映射')
    base = urlsplit(config.get('base_url') or '')
    if base.scheme not in ('http', 'https') or not base.hostname or base.username or base.password or base.query or base.fragment or base.path not in ('', '/'):
        raise ValueError('base_url必须为明确的HTTP(S)环境origin')
    preflight = config.get('preflight', {})
    authorization = config.get('scope_authorization', {})
    if preflight.get('ready') is not True or not preflight.get('evidence'):
        raise ValueError('缺少实际C2/预检证据')
    if authorization.get('operation') != 'read_only_query' or not authorization.get('evidence'):
        raise ValueError('此执行器仅支持已授权的只读查询')
    for evidence in [*preflight['evidence'], authorization['evidence']]:
        if not local(root, evidence).read_bytes().strip():
            raise ValueError('证据文件为空')
    timeout = config.get('timeout_seconds', 10)
    if type(timeout) not in (int, float) or not 0 < timeout <= 60:
        raise ValueError('超时必须在0到60秒之间')
    env_values(config.get('headers_env', {}))
    cases = config.get('cases')
    if not isinstance(cases, list) or not cases or len(cases) > 1000:
        raise ValueError('cases必须是有界非空列表')
    mids = {c['id']: c for c in manifest['cases']}
    ids = [c['id'] for c in cases]
    if len(ids) != len(set(ids)) or set(ids) != set(manifest['scope']):
        raise ValueError('运行配置与独立清单范围不一致')
    scope_ref = config.get('instance_scope', {})
    scope_path = local(root, scope_ref.get('file'))
    if digest(scope_path) != scope_ref.get('sha256'):
        raise ValueError('独立参数实例清单哈希无效')
    instance_scope = read(scope_path)
    if set(instance_scope) != set(ids):
        raise ValueError('参数清单与当前用例范围不一致')
    expected_values = {}
    observation_groups = {}
    for c in cases:
        cid, planned = c['id'], mids[c['id']]
        definition = definitions_by_id.get(cid)
        if not definition or set(definition['assertions']) != set(planned['expected_assertions']):
            raise ValueError('独立清单遗漏或改变Case断言：' + cid)
        if definition['planned_execution_mode'] == '人工':
            raise ValueError('人工主导用例不能用HTTP执行器替代：' + cid)
        record = definition['c1_record'] or ''
        confirmed = re.fullmatch(r'已确认[（(]([^,，]+)[,，]\s*(\d{4}-\d{2}-\d{2})[)）]', record.strip())
        if not confirmed or confirmed[1].strip() in ('确认人', '姓名', '实际人员') or any(x in confirmed[1] for x in '[]<>'):
            raise ValueError('用例未登记实际C1记录：' + cid)
        datetime.strptime(confirmed[2], '%Y-%m-%d')
        review = planned['human_review']
        if review['required'] != definition['human_review_required'] or (review['required'] and set(review['required_assertions']) != set(definition['human_review_assertions'])):
            raise ValueError('人工复核范围与Case不一致')
        if not c.get('requests') or len(c['requests']) > 1000:
            raise ValueError('必须显式枚举全部必需参数实例')
        results.strings(instance_scope[cid], 'instance_scope.' + cid, unique=True, nonempty_list=True)
        instance_ids = set()
        for req in c['requests']:
            iid = req.get('instance_id')
            if not isinstance(iid, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', iid) or iid in instance_ids:
                raise ValueError('参数实例编号缺失/重复/非法')
            instance_ids.add(iid)
            path = req.get('path')
            if req.get('method') not in ('GET', 'POST') or not isinstance(path, str) or not path.startswith('/') or path.startswith('//') or urlsplit(path).query or urlsplit(path).fragment or any(x in path for x in ('\r', '\n', '\\')):
                raise ValueError('只允许明确的GET/POST查询路径，参数单独配置')
            if req['method'] == 'GET' and req.get('body') is not None:
                raise ValueError('GET不接受body')
            env_values(req.get('query_env', {}))
            group = req.get('observation_group')
            if group is not None:
                if not isinstance(group, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', group):
                    raise ValueError('observation_group必须为明确的有界标识')
                signature = json.dumps([req['method'], path, req.get('body'), env_values(req.get('query_env', {}))], sort_keys=True, ensure_ascii=False)
                if group in observation_groups and observation_groups[group] != signature:
                    raise ValueError('同一observation_group不能包含不同请求或身份参数')
                observation_groups[group] = signature
            checks = req.get('checks', [])
            if len(checks) != len({a['id'] for a in checks}) or {a['id'] for a in checks} != set(planned['expected_assertions']):
                raise ValueError('每个参数实例必须承接全部必查断言')
            for check in checks:
                # Syntax only; missing response keys become actual failed assertions.
                point = check.get('pointer')
                if not isinstance(point, str) or (point and not point.startswith('/')):
                    raise ValueError('未配置实际观察点')
                source = check.get('expected_source', {})
                path = local(root, source.get('file'))
                if path == local(root, config['baseline_files']['cases']) or digest(path) != source.get('sha256'):
                    raise ValueError('独立预期数据哈希无效')
                value = pointer(read(path), source.get('pointer'))
                expected_values[(cid, iid, check['id'])] = value
        if instance_ids != set(instance_scope[cid]):
            raise ValueError('参数实例遗漏或超出独立清单：' + cid)
    stub = {'schema_version': '1.0', 'run_id': 'validation-only', 'target': target,
            'baseline': manifest['baseline'], 'scope': ids, 'cases': []}
    results.summarize(stub, manifest)
    return root, expected_values


def execute(config, manifest, output, *, send=transport):
    root, expected_values = validate(config, manifest)
    layer = config['target']['validation_layer']
    if send is not transport and layer != 'mock':
        raise ValueError('注入transport仅产生mock证据，不能声明environment')
    output = Path(output).resolve()
    if not output.is_relative_to(root):
        raise ValueError('运行输出必须位于当前需求内')
    output.mkdir(parents=True, exist_ok=False)
    evidence_dir = output / 'evidence'
    evidence_dir.mkdir()
    save(output / 'manifest.json', manifest)
    run = {'schema_version': '1.0', 'run_id': output.name, 'target': copy.deepcopy(config['target']),
           'baseline': copy.deepcopy(manifest['baseline']), 'scope': manifest['scope'], 'cases': [],
           'instances': [], 'started_at': datetime.now(timezone.utc).isoformat(),
           'adapter': {'script_sha256': digest(__file__),
                       'config_sha256': hashlib.sha256(json.dumps(config, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest(),
                       'instance_scope': config['instance_scope'],
                       'transport': 'http' if send is transport else 'injected'},
           'validation_layer': layer,
           'cleanup': {'status': 'not_needed', 'reason': '本工具仅执行声明的只读查询'}}
    started = perf_counter()
    cache = {}
    metrics = {'requests_sent': 0, 'observations_reused': 0}
    planned = {c['id']: c for c in manifest['cases']}
    headers = env_values(config.get('headers_env', {}))
    for c in config['cases']:
        cid, item = c['id'], planned[c['id']]
        grouped = {aid: [] for aid in item['expected_assertions']}
        for req in c['requests']:
            query = env_values(req.get('query_env', {}))
            secrets = list(headers.values()) + list(query.values())
            url = config['base_url'].rstrip('/') + req['path'] + ('?' + urlencode(query) if query else '')
            observation, issue = None, None
            group = req.get('observation_group')
            reused = group is not None and group in cache
            if reused:
                observation, issue, observed_at = cache[group]
                metrics['observations_reused'] += 1
            else:
                metrics['requests_sent'] += 1
                observed_at = datetime.now(timezone.utc).isoformat()
                try:
                    observation = send(url, req['method'], req.get('body'), headers, config.get('timeout_seconds', 10))
                except (OSError, ValueError, URLError) as error:
                    # Never persist raw transport exceptions/URLs (credentials may be present).
                    issue = type(error).__name__
                if group is not None:
                    cache[group] = observation, issue, observed_at
            checks = []
            for check in req['checks']:
                aid = check['id']
                expected = expected_values[(cid, req['instance_id'], aid)]
                actual, status = None, 'blocked' if issue else 'failed'
                if observation is not None:
                    try:
                        actual = pointer(observation, check['pointer'])
                        status = 'passed' if equal(actual, expected) else 'failed'
                    except (KeyError, IndexError, TypeError, ValueError):
                        status = 'failed'
                result = {'id': aid, 'status': status, 'expected': redact(expected, secrets),
                          'actual': redact(actual, secrets), 'pointer': check['pointer'],
                          'expected_source': check['expected_source']}
                checks.append(result)
            filename = cid + '-' + req['instance_id'] + '.json'
            evidence = evidence_dir / filename
            save(evidence, {'case_id': cid, 'instance_id': req['instance_id'],
                            'method': req['method'], 'path': req['path'],
                            'body': redact(req.get('body'), secrets),
                            'header_names': sorted(headers), 'query_env_names': req.get('query_env', {}),
                            'http_status': observation.get('http_status') if observation else None,
                            'transport_issue': issue, 'observed_at': observed_at, 'observation_group': group, 'observation_reused': reused, 'checks': checks})
            ref = str(evidence.relative_to(root))
            for result in checks:
                result['evidence'] = [ref]
                grouped[result['id']].append(result)
            run['instances'].append({'case_id': cid, 'instance_id': req['instance_id'],
                                     'checks': checks, 'evidence': [ref]})
        assertions = []
        for aid, values in grouped.items():
            status = next((s for s in ('failed', 'blocked') if any(v['status'] == s for v in values)), 'passed')
            assertions.append({'id': aid, 'status': status,
                               'expected': [v['expected'] for v in values], 'actual': [v['actual'] for v in values],
                               'evidence': [e for v in values for e in v['evidence']]})
        review = copy.deepcopy(item['human_review'])
        review.update(status='pending' if review['required'] else 'not_required',
                      checked_assertions=[], reviewer='', reviewed_at='', evidence=[],
                      reason='沿用独立清单的人工复核范围；不自动签认')
        run['cases'].append({'id': cid, 'mode': 'human_ai' if review['required'] else 'ai',
                             'boundary': {'real': ['declared HTTP query'] if layer == 'environment' else [],
                                          'mock': [] if layer == 'environment' else [
                                              'declared HTTP mock boundary' if send is transport else 'injected test transport']},
                             'data_refs': c.get('data_refs', []), 'expected_assertions': item['expected_assertions'],
                             'assertions': assertions, 'human_review': review})
    run['metrics'] = {**metrics, 'execution_seconds': round(perf_counter() - started, 6)}
    run['finished_at'] = datetime.now(timezone.utc).isoformat()
    save(output / 'run.json', run)
    summary = results.summarize(run, manifest)
    save(output / 'summary.json', summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('draft')
    p.add_argument('feature', type=Path)
    p.add_argument('--cases-file', default='qa/cases.md')
    p.add_argument('--batch', action='append', required=True)
    p.add_argument('--output', type=Path, required=True)
    for name in ('check', 'run'):
        p = commands.add_parser(name)
        p.add_argument('--config', type=Path, required=True)
        p.add_argument('--manifest', type=Path, required=True)
        if name == 'run':
            p.add_argument('--output', type=Path, required=True)
            p.add_argument('--allow-network', action='store_true', help='仅用于已授权范围；不代表新增授权')
    args = parser.parse_args()
    try:
        if args.command == 'draft':
            value = draft(args.feature, args.cases_file, args.batch)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            save(args.output, value)
            print(args.output)
        else:
            config, manifest = read(args.config), read(args.manifest)
            if args.command == 'check':
                validate(config, manifest)
                print('配置/清单结构及本地引用有效；未调用接口，不证明实际就绪或人员确认。')
            else:
                if not args.allow_network:
                    raise ValueError('网络执行须显式--allow-network且符合现有授权范围')
                summary = execute(config, manifest, args.output)
                print(json.dumps(summary, ensure_ascii=False, indent=2))
                if not summary['all_records_passed']:
                    parser.exit(1)
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, str(error) + '\n')


if __name__ == '__main__':
    main()
