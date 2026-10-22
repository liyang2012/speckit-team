"""Record standalone QA skill runs; this is evidence indexing, not an agent runner."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import uuid

SKILLS = ('qa-spec-review', 'qa-plan', 'qa-design', 'qa-scenario-automation')


def now():
    return datetime.now(timezone.utc)


def file_record(value):
    path = Path(value).expanduser().resolve()
    if not path.is_file():
        raise ValueError(f'证据文件不存在：{path}')
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def begin(skill, inputs, output_root, skill_root=None):
    if skill not in SKILLS or not inputs:
        raise ValueError('必须指定现有QA技能和实际输入文件')
    sources = [file_record(p) for p in inputs]
    skills = Path(skill_root) if skill_root else Path(__file__).resolve().parents[2]
    # Pin cross-skill references too; loading one entry does not mean all were used.
    resources = []
    for name in SKILLS:
        directory = skills / name
        if not (directory / 'SKILL.md').is_file():
            raise ValueError(f'缺少技能入口：{name}')
        for p in sorted(directory.rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc':
                resources.append((p.relative_to(skills), p.read_bytes()))
    started = now()
    run_id = started.strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8]
    directory = Path(output_root).resolve() / run_id
    directory.mkdir(parents=True, exist_ok=False)
    snapshots = {}
    for relative, content in resources:
        dest = directory / 'skill-snapshot' / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
        snapshots[str(relative)] = hashlib.sha256(content).hexdigest()
    receipt = {'schema_version': '1.0', 'run_id': run_id, 'requested_skill': skill,
               'started_at': started.isoformat(), 'finished_at': None, 'status': 'running',
               'inputs': sources, 'skill_files': snapshots, 'artifacts': [],
               'steps': [], 'trace': None, 'wall_seconds': None, 'efficiency': None,
               'limitations': ['技能快照和文件哈希不证明模型已读或按技能执行；步骤为Agent自述，需对照产物/原始工具记录复核。',
                               'completed只表示本次工作结束，不表示测试通过、人员确认或发布接受。']}
    write(directory / 'receipt.json', receipt)
    return directory / 'receipt.json'


def read_receipt(path):
    path = Path(path).resolve()
    record = json.loads(path.read_text(encoding='utf-8'))
    if record.get('schema_version') != '1.0':
        raise ValueError('不支持的运行记录格式')
    return path, record


def finish(path, status, artifacts, steps=(), trace=None, measurement=None):
    path, record = read_receipt(path)
    if record['status'] != 'running':
        raise ValueError('已结束的运行不可覆盖；复测创建新运行')
    if status not in ('completed', 'partial', 'failed'):
        raise ValueError('未知工作状态')
    if status == 'completed' and not artifacts:
        raise ValueError('完成记录至少需一个实际产物')
    output_files = [file_record(p) for p in artifacts]
    changes = []
    for source in record['inputs']:
        p = Path(source['path'])
        changes.append({'path': str(p), 'unchanged': p.is_file() and
                        hashlib.sha256(p.read_bytes()).hexdigest() == source['sha256']})
    metrics = None
    if measurement:
        evidence = file_record(measurement)
        data = json.loads(Path(evidence['path']).read_text())
        baseline = data['baseline_human_minutes']
        assisted = data['assisted_human_minutes']
        if any(isinstance(v, bool) or not isinstance(v, (float, int)) or not math.isfinite(v)
               for v in (baseline, assisted)) or baseline <= 0 or assisted < 0:
            raise ValueError('人工耗时必须有限，基线大于0，辅助耗时非负')
        metrics = {'basis': 'human_reported_with_source_files', 'measurement': evidence,
                   'baseline_source': file_record(data['baseline_source']),
                   'assisted_source': file_record(data['assisted_source']),
                   'baseline_human_minutes': baseline, 'assisted_human_minutes': assisted,
                   'human_time_reduction_percent': round((baseline-assisted)/baseline*100, 2),
                   'limitation': '来源文件存在不证明样本同等或计时准确；比较口径由人员复核，非技能独立因果归因。'}
    finished = now()
    record.update({'status': status, 'finished_at': finished.isoformat(),
                   'wall_seconds': round((finished-datetime.fromisoformat(record['started_at'])).total_seconds(), 3),
                   'artifacts': output_files, 'input_state_at_finish': changes,
                   'steps': [{'description': s, 'basis': 'agent_declared'} for s in steps],
                   'trace': file_record(trace) if trace else None, 'efficiency': metrics})
    write(path, record)
    return record


def summary(path):
    _, r = read_receipt(path)
    changed = sum(not s['unchanged'] for s in r.get('input_state_at_finish', []))
    return {'run_id': r['run_id'], 'skill': r['requested_skill'], 'status': r['status'],
            'input_files': len(r['inputs']), 'artifact_files': len(r['artifacts']),
            'changed_inputs': changed, 'wall_seconds': r['wall_seconds'],
            'steps_basis': 'agent_declared', 'trace_attached': r['trace'] is not None,
            'human_time_reduction_percent': (r['efficiency']['human_time_reduction_percent']
                                             if r['efficiency'] else None)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    start = commands.add_parser('start')
    start.add_argument('--skill', choices=SKILLS, required=True)
    start.add_argument('--input', action='append', required=True)
    start.add_argument('--output-root', required=True)
    end = commands.add_parser('finish')
    end.add_argument('--run', required=True, help='receipt.json路径')
    end.add_argument('--status', choices=('completed', 'partial', 'failed'), required=True)
    end.add_argument('--artifact', action='append', default=[])
    end.add_argument('--step', action='append', default=[])
    end.add_argument('--trace')
    end.add_argument('--measurement')
    show = commands.add_parser('summary')
    show.add_argument('--run', required=True)
    args = parser.parse_args()
    try:
        if args.command == 'start':
            print(begin(args.skill, args.input, args.output_root))
        elif args.command == 'finish':
            finish(args.run, args.status, args.artifact, args.step, args.trace, args.measurement)
            print(json.dumps(summary(args.run), ensure_ascii=False, indent=2))
        else:
            print(json.dumps(summary(args.run), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
