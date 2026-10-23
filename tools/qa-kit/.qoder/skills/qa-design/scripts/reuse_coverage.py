"""Read optional, reviewed R&D reuse from the existing QA plan.

This checks local references and declared scope; it never marks a QA run passed.
"""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re


def local_file(root, name):
    relative = Path(name)
    if relative.is_absolute() or '..' in relative.parts or not name:
        raise ValueError('证据须为需求内相对路径')
    path = root / relative
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('证据超出需求目录')
    if any(p.is_symlink() for p in (path, *path.parents) if p != root and p.is_relative_to(root)):
        raise ValueError('证据不能是符号链接')
    if not path.is_file() or not path.read_bytes().strip():
        raise ValueError('缺少非空本地证据：' + name)
    return path


def reviewed(value):
    match = re.fullmatch(r'已核对[（(]([^,，]+)[,，]\s*(\d{4}-\d{2}-\d{2})[)）]', value)
    if not match or match[1].strip() in ('姓名', '实际人员', '确认人', '待确认') or any(c in match[1] for c in '<>[]'):
        raise ValueError('缺少实际人员的范围/版本/原始结果核对记录')
    datetime.strptime(match[2], '%Y-%m-%d')


def read_reuse(feature, plan_text, requirements):
    active = False
    found, invalid, seen = {}, [], set()
    for line in plan_text.splitlines():
        if line.startswith('## '):
            active = line.strip() == '## 研发验证复用'
            continue
        if not active or not line.startswith('|'):
            continue
        cells = [v.strip().strip('`') for v in line.strip().strip('|').split('|')]
        if not cells or cells[0] == '需求' or re.fullmatch(r'[-: ]+', cells[0]):
            continue
        req = cells[0]
        try:
            if len(cells) != 5 or req not in requirements or req in seen:
                raise ValueError('复用行须为唯一已定义需求及五列信息')
            seen.add(req)
            _, scope, version, filename, reviewer = cells
            if not scope or not version or any(v in ('待确认', '待提供', 'TBD') or any(c in v for c in '<>[]') for v in (scope, version)):
                raise ValueError('须明确该需求全部验收范围与当前适用版本')
            reviewed(reviewer)
            path = local_file(feature, filename)
            record = json.loads(path.read_text())
            if record.get('schema_version') not in ('1.0', '1.1') or record.get('role') not in ('frontend', 'backend'):
                raise ValueError('研发记录须使用现有 handoff.json 协议')
            if record.get('version') != version or req not in record.get('scope', []):
                raise ValueError('研发记录版本或需求范围不匹配')
            test = record.get('self_test', {})
            statuses = [test.get(k) for k in ('unit_mock', 'interface_mock')]
            if any(s not in ('passed', 'not_applicable') for s in statuses) or 'passed' not in statuses:
                raise ValueError('研发原层自测未通过')
            if 'not_applicable' in statuses and not str(test.get('reason', '')).strip():
                raise ValueError('不适用层缺少理由')
            # A generic green handoff with unresolved items is not a full substitute.
            if record.get('known_issues') != [] or record.get('not_verified') != []:
                raise ValueError('研发仍有遗留/未验证项，先明确该需求可复用范围')
            references = test.get('evidence')
            if not isinstance(references, list) or not references:
                raise ValueError('缺少研发原始自测证据')
            inputs = [path] + [local_file(feature, p) for p in references]
            found[req] = {'scope': scope, 'role': record['role'], 'version': version,
                          'reviewer': reviewer, 'source': filename,
                          'inputs': {p.relative_to(feature).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}}
        except (ValueError, TypeError, KeyError, AttributeError, OSError) as error:
            found.pop(req, None)
            invalid.append(f'{req}: {error}')
    return found, invalid
