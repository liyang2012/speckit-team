#!/usr/bin/env python3
"""Find code candidates from requirement terms and exported commit changes.

Reads an explicitly authorised material root only; no Git, network or code execution.
Search results/commit IDs are navigation hints, not impact or deployment proof.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

PATTERNS = {
    'requirement': re.compile(r'(?:需求(?:\s*(?:id|编号))?|req(?:uirement)?(?:[_ -]?id)?|能效|牛牛)\s*[:：=#-]?\s*[【\[]?\s*(\d+)(?![A-Za-z0-9_])', re.I),
    'bug': re.compile(r'(?:bug(?:[_ -]?(?:id|编号))?|缺陷(?:\s*(?:id|编号))?)\s*[:：=#-]?\s*[【\[]?\s*(\d+)(?![A-Za-z0-9_])', re.I),
}
EXTENSIONS = {'.java', '.kt', '.go', '.py', '.ts', '.tsx', '.js', '.jsx', '.mjs',
              '.vue', '.html', '.xml', '.sql', '.proto', '.graphql'}
DOCUMENT_EXTENSIONS = {'.md', '.txt', '.json', '.yaml', '.yml'}
EXCLUDED = {'.git', 'node_modules', '.venv', '__pycache__', 'dist', 'build', 'target'}


def change_candidates(inventory, requirement, related_bugs):
    """Select typed exact IDs; keep complete parent lists and unresolved commits."""
    if not isinstance(inventory, dict) or not isinstance(inventory.get('commits'), list):
        raise ValueError('变更包需要commits数组')
    if not isinstance(inventory.get('scope',{}),dict):
        raise ValueError('变更包scope需要对象')
    selected, unresolved = [], []
    ids = set()
    for commit in inventory['commits']:
        identifier=commit.get('id',commit.get('commit')) if isinstance(commit,dict) else None
        if not isinstance(identifier,str) or not identifier or identifier in ids:
            raise ValueError('提交标识缺失或重复')
        ids.add(identifier)
        message = commit.get('message', '')
        if not isinstance(message, str) or not isinstance(commit.get('files', []), list):
            raise ValueError('提交原文/文件清单类型错误')
        reqs = set(PATTERNS['requirement'].findall(message))
        bugs = set(PATTERNS['bug'].findall(message))
        if requirement in reqs:
            reason = 'typed_requirement_id'
        elif bugs & set(related_bugs):
            reason = 'provided_related_bug_id'
        else:
            unresolved.append(identifier)
            continue
        if not isinstance(commit.get('parents', []), list) or not all(isinstance(p,str) for p in commit.get('parents', [])):
            raise ValueError('父提交关系必须为数组')
        files=[]
        for item in commit.get('files', []):
            if not isinstance(item,dict) or not isinstance(item.get('path'),str) or (item.get('old_path') is not None and not isinstance(item['old_path'],str)):
                raise ValueError('变更文件需要有效path/old_path')
            files.append({key:item[key] for key in ('path','old_path','status') if key in item})
        selected.append({'id': identifier, 'parents': commit.get('parents', []),
                         'reason': reason, 'files': files,
                         'attribution': 'candidate_only'})
    return selected, unresolved


def list_files(root, kind):
    # The caller explicitly authorises this root, even when its parent ignores
    # the checkout cache. Keep dependency/build exclusions in both backends.
    root = Path(root).resolve(strict=True)
    extensions = EXTENSIONS if kind == 'source' else DOCUMENT_EXTENSIONS
    command = ['rg', '--files', '--hidden', '--no-ignore-vcs']
    for ext in sorted(extensions):
        command += ['-g', '*' + ext]
    for folder in sorted(EXCLUDED):
        command += ['-g', '!**/' + folder + '/**']
    try:
        result = subprocess.run(command + [str(root)], capture_output=True, text=True, timeout=30)
    except FileNotFoundError:
        paths = []
        for directory, folders, files in os.walk(root, followlinks=False):
            folders[:] = sorted(name for name in folders
                                if name not in EXCLUDED and not (Path(directory) / name).is_symlink())
            paths.extend(Path(directory) / name for name in sorted(files)
                         if Path(name).suffix in extensions and not (Path(directory) / name).is_symlink())
        return paths
    if result.returncode not in (0, 1):
        raise ValueError('源码文件索引失败')
    return [Path(p) for p in result.stdout.splitlines() if p]


def discover(root, terms, requirement=None, inventory=None, related_bugs=(), *, max_files=1500, max_matches=150, kind='source', indexed_files=None):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('材料根目录必须为已授权目录')
    terms = list(dict.fromkeys(terms))
    if not all(isinstance(t, str) and t.strip() and len(t) <= 200 for t in terms) or len(terms) > 30:
        raise ValueError('检索词必须非空、有界；由Agent从需求/API/字段提取')
    if requirement is not None and not re.fullmatch(r'[1-9]\d*', requirement):
        raise ValueError('需求编号需为正整数文本')
    if kind not in ('source', 'developer_document'):
        raise ValueError('材料类型无效')
    if not 1 <= max_files <= 10000 or not 1 <= max_matches <= 1000:
        raise ValueError('检索上限无效')
    selected, unresolved = [], []
    unattributed_files=[]
    if inventory is not None:
        if requirement is None:
            raise ValueError('使用提交包时需要需求编号')
        selected, unresolved = change_candidates(inventory, requirement, related_bugs)
        diffs=inventory.get('endpoint_diffs',{})
        if not isinstance(diffs,dict):raise ValueError('endpoint_diffs必须为对象')
        for scope,files in diffs.items():
            if not isinstance(files,list):raise ValueError('区间变更必须为数组')
            for item in files:
                if not isinstance(item,dict) or not isinstance(item.get('path'),str):raise ValueError('区间变更需path')
                path=Path(item['path'])
                if path.is_absolute() or '..' in path.parts:raise ValueError('区间变更路径越界')
                unattributed_files.append({'file':path.as_posix(),'status':item.get('status'),
                                            'exported_diff_scope':scope,'attribution':'unverified'})
    if not terms and not selected:
        raise ValueError('需要需求检索词或已关联变更文件线索')
    by_path = {}
    for commit in selected:
        for change in commit['files']:
            if not isinstance(change, dict) or not isinstance(change.get('path'), str):
                raise ValueError('变更文件需要明确path')
            path = Path(change['path'])
            old_path = change.get('old_path')
            for candidate in [path] + ([Path(old_path)] if old_path else []):
                if candidate.is_absolute() or '..' in candidate.parts:
                    raise ValueError('变更路径不能超出授权根目录')
                rel = candidate.as_posix()
                by_path.setdefault(rel, []).append({'commit':commit['id'], 'status':change.get('status'), 'reason':commit['reason']})
    candidates = [{'file': rel, 'matched_changes': changes, 'evidence_kind': 'exported_change_metadata',
                   'current_file_exists': (root / rel).is_file(), 'source_read': False}
                  for rel, changes in by_path.items()]
    # Source terms help locate old paths before any new commit exists.
    paths = sorted(indexed_files if indexed_files is not None else list_files(root,kind)) if terms else []
    scanned, skipped, matches = 0, [], []
    truncated = len(paths) > max_files
    for raw_path in paths[:max_files]:
        path = Path(raw_path).resolve()
        if not path.is_relative_to(root) or any(part in EXCLUDED for part in path.relative_to(root).parts):
            skipped.append('outside_or_excluded')
            continue
        extensions=EXTENSIONS if kind=='source' else DOCUMENT_EXTENSIONS
        if path.suffix not in extensions or not path.is_file():
            skipped.append(str(path.relative_to(root)))
            continue
        if path.stat().st_size > 2_000_000:
            skipped.append(str(path.relative_to(root)))
            continue
        body = path.read_bytes()
        try:
            lines = body.decode('utf-8').splitlines()
        except UnicodeError:
            skipped.append(str(path.relative_to(root)))
            continue
        scanned += 1
        sha = hashlib.sha256(body).hexdigest()
        rel = path.relative_to(root).as_posix()
        for number, line in enumerate(lines, 1):
            found = [term for term in terms if term in line]
            if found:
                matches.append({'file':rel, 'line':number, 'matched_terms':found,
                                'sha256':sha, 'evidence_kind':kind,
                                'matched_changes':by_path.get(rel, [])})
                if len(matches) >= max_matches:
                    truncated = True
                    break
        if len(matches) >= max_matches:
            break
    return {'schema_version':'1.0', 'root':str(root), 'requirement':requirement,
            'captured_at':datetime.now(timezone.utc).isoformat(), 'terms':terms,
            'commit_candidates':selected, 'unattributed_commit_ids':unresolved,
            'unattributed_changed_files':unattributed_files,
            'exported_scope': {key:inventory.get('scope',{}).get(key) for key in ('history_complete','complete','next_skip','skip','limit')} if inventory else None,
            'changed_file_candidates':candidates, 'text_matches':matches,
            'scope':{'files_indexed':len(paths),'files_scanned':scanned,'skipped':skipped,
                     'truncated':truncated,'max_files':max_files,'max_matches':max_matches},
            'deployment_verified':False,
            'limit_note':'仅为导航线索。需求号缺失/改名/跨服务/间接消费者仍需Agent追踪，零命中不证明没有实现，提交关联不证明业务归属或已部署。未调用Git或网络。'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--term', action='append', default=[])
    parser.add_argument('--requirement')
    parser.add_argument('--changes', type=Path, help='已获准的提交/PR变更包JSON；不自行查询Git')
    parser.add_argument('--related-bug', action='append', default=[])
    parser.add_argument('--kind',choices=['source','developer_document'],default='source')
    parser.add_argument('--max-files',type=int,default=1500)
    parser.add_argument('--max-matches',type=int,default=150)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    try:
        inventory=None
        if args.changes:
            raw=args.changes.read_bytes()
            if len(raw)>4_000_000:raise ValueError('变更包过大')
            inventory=json.loads(raw)
        result=discover(args.root,args.term,args.requirement,inventory,args.related_bug,
                        max_files=args.max_files,max_matches=args.max_matches,kind=args.kind)
        if args.changes:result['change_inventory_sha256']=hashlib.sha256(raw).hexdigest()
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with args.output.open('x',encoding='utf-8') as stream:
            json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
        print(args.output)
    except (OSError,ValueError,subprocess.TimeoutExpired) as error:
        parser.exit(2,str(error)+'\n')


if __name__=='__main__':main()
