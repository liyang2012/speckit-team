"""Read plain Markdown business cases and their compact, end-of-file index.

Legacy per-case fields remain supported. This module only decodes authoring
format; it does not create confirmations or judge product behavior.
"""
import re

INDEX_COLUMNS = ['用例', '需求/验收', '批次/任务', '依赖/数据', '执行/复核']


def without_fences(text):
    lines, fence = [], None
    for line in text.splitlines():
        mark = re.match(r'^\s*(`{3,}|~{3,})', line)
        if mark:
            token = mark[1]
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence) and not line[mark.end():].strip():
                fence = None
            lines.append('')
        else:
            lines.append(line if fence is None else '')
    if fence:
        raise ValueError('用例围栏未闭合')
    return '\n'.join(lines)


def indexed_fields(cells, c1):
    cid, req, work, data, execution = cells
    dependencies = re.findall(r'\bD-\d+\b', data)
    samples = re.findall(r'\bS-\d+\b', data)
    # The compact column combines two optional kinds. S-only does not require
    # inventing a D reference (or repeating every global gate), and vice versa.
    has_references = bool(dependencies or samples) or data == '无'
    layers = [x for x in ('接口', '页面', '文件', '人工') if x in execution.split('；')[0]]
    if not layers:
        raise ValueError('用例缺少执行承接字段：' + cid + '/验证层级')
    mode = next((m for m in ('人机', '人工', 'AI') if m in execution.split('；')[1:]), None)
    if not mode:
        raise ValueError('关联索引缺少执行方式：' + cid)
    review = re.search(r'复核\s*(A\d+(?:[、, ]+A\d+)*)', execution)
    if '复核' in execution and review is None:
        raise ValueError('关联索引人工复核编号缺失：' + cid)
    return {
        '需求': ', '.join(re.findall(r'\b(?:FR|SC|NFR)-\d+\b', req)),
        '验收': ', '.join(re.findall(r'\bAC-\d+\b', req)),
        '批次': ', '.join(re.findall(r'\bB\d+\b', work)),
        '测试任务': ', '.join(re.findall(r'\b(?:qa:)?(?:QAT|T)\d+\b', work)),
        '依赖': ', '.join(dependencies) or ('无' if has_references else ''),
        '数据': ', '.join(samples) or ('无' if has_references else ''),
        '执行方式': mode, '验证层级': '/'.join(layers),
        '验证主责': '实际人员参与，QA记录' if mode == '人工' else 'QA',
        '人工复核': '需要：' + review[0] if review else '不需要',
        '人工复核断言': review[1] if review else '', 'C1': c1,
    }


def read_cases(text):
    clean = without_fences(text)
    first = re.search(r'^## TC-\d+ ', clean, re.M)
    common = clean[:first.start()] if first else ''
    c1 = re.search(r'^- C1：(.*)$', common, re.M)
    c1 = c1[1].strip() if c1 else '待确认'
    index, in_index, has_index = {}, False, False
    for line in clean.splitlines():
        if not line.startswith('|'):
            in_index = False
            continue
        cells = [cell.strip() for cell in line.strip().strip('|').split('|')]
        if cells == INDEX_COLUMNS:
            in_index = has_index = True
            continue
        if not in_index or all(re.fullmatch(r':?-+:?', c) for c in cells):
            continue
        if len(cells) != len(INDEX_COLUMNS) or not re.fullmatch(r'TC-\d+', cells[0]):
            raise ValueError('关联索引行格式无效')
        if cells[0] in index:
            raise ValueError('关联索引编号重复：' + cells[0])
        index[cells[0]] = indexed_fields(cells, c1)
    found = []
    for match in re.finditer(r'^## (TC-\d+) ([^\n]+)(?:\n|\Z)(.*?)(?=^## |\Z)', clean, re.M | re.S):
        cid, title, body = match.groups()
        pairs = re.findall(r'^- ([^：:\n]+)[：:][ \t]*(.*)$', body, re.M)
        if len(pairs) != len(dict(pairs)):
            raise ValueError('用例字段重复：' + cid)
        fields = dict(pairs)
        for key, value in index.get(cid, {}).items():
            if key in fields and key != 'C1' and fields[key].strip() != value:
                raise ValueError('正文与关联索引冲突：' + cid + '/' + key)
            fields.setdefault(key, value)
        if cid in index:
            # Preparation is stated once, in the business precondition.
            fields['触发方式'] = fields.get('前置条件', '')
        found.append({'id': cid, 'title': title.strip(), 'body': body,
                      'fields': fields, 'source_excerpt': match[0].strip()})
    ids = [x['id'] for x in found]
    if len(ids) != len(set(ids)):
        raise ValueError('用例编号重复')
    if has_index and set(ids) != set(index):
        raise ValueError('关联索引用例有缺失或多余')
    return found
