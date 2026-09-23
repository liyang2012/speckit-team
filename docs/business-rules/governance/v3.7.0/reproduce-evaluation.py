import sys,json,time,hashlib,concurrent.futures,multiprocessing,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'.agents/skills/business-wiki/scripts'))
from query_business_wiki import build_context_pack
from query_eval import evaluate_cases,load_cases,enforce_thresholds,QueryEvalError
OUT=ROOT/'docs/business-rules/governance/v3.7.0'
def manifest():
 paths=set()
 for base in [ROOT/'docs/business-rules',ROOT/'.agents/skills/business-wiki/scripts']:
  paths.update(p for p in base.rglob('*') if p.is_file() and p.suffix in ['.md','.json','.py'] and OUT not in p.parents and '__pycache__' not in p.parts)
 for p in (ROOT/'docs/business-rules').glob('*/.wiki-state.json'):
  for rule in json.loads(p.read_text()).get('rules',{}).values():
   paths.update(ROOT/e['path'] for e in rule.get('evidence',[]) if (ROOT/e['path']).is_file())
 return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}
def compact(d):
 return {k:d.get(k) for k in ['status','requires_source_check','answer_eligibility','retrieval_context']} | {'capability':d.get('capability'),'capabilities':d.get('capabilities',[]),'rules':[{'id':r['id'],'score':r.get('score'),'capability_slug':r.get('capability_slug')} for r in d.get('rules',[])],'weak_candidates':[{'id':r['id'],'score':r.get('score'),'capability_slug':r.get('capability_slug'),'requires_source_check':r.get('requires_source_check')} for r in d.get('weak_candidates',[])]}
def work(case):
 start=time.monotonic();answers={str(k):compact(build_context_pack(ROOT,case['question'],limit=k)) for k in [3,10]}
 return {'id':case['id'],'question':case['question'],'elapsed_seconds':round(time.monotonic()-start,3),'answers':answers}
def main():
 cases=load_cases(ROOT/'docs/business-rules/query-eval-cases.json');before=manifest();began=time.monotonic();results=[]
 with concurrent.futures.ProcessPoolExecutor(max_workers=4,mp_context=multiprocessing.get_context('spawn')) as pool:
  futures={pool.submit(work,c):c['id'] for c in cases}
  for future in concurrent.futures.as_completed(futures,timeout=1200):
   row=future.result();results.append(row)
   print(f"{len(results)}/{len(cases)} {row['id']} {row['elapsed_seconds']}s",flush=True)
   if len(results)%10==0:(OUT/'query-evaluation-progress.json').write_text(json.dumps({'completed':len(results),'total':len(cases),'elapsed_seconds':round(time.monotonic()-began,1)},ensure_ascii=False)+'\n')
 after=manifest();changes=[p for p in set(before)|set(after) if before.get(p)!=after.get(p)]
 if changes:raise RuntimeError('Evaluation inputs changed: '+str(changes))
 by_id={r['id']:r for r in results};ordered=[by_id[c['id']] for c in cases];answers={(r['question'],int(k)):v for r in results for k,v in r['answers'].items()}
 result=evaluate_cases(ROOT,cases,query_fn=lambda w,q,limit:answers[q,limit]);thresholds={'passed':True,'error':None}
 try:enforce_thresholds(result,.8,.7,1.,.8,1.,1.)
 except QueryEvalError as e:thresholds={'passed':False,'error':str(e)}
 (OUT/'query-evaluation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
 (OUT/'query-case-results.json').write_text(json.dumps({'format':'Actual query outputs projected to fields used by query_eval; weak candidates retained for diagnostics only','cases':ordered},ensure_ascii=False,indent=2)+'\n')
 (OUT/'query-evaluation-run.json').write_text(json.dumps({'date':'2026-09-20','workers':4,'total_cases':len(cases),'elapsed_seconds':round(time.monotonic()-began,3),'input_files':len(before),'inputs_changed':changes,'input_manifest_sha256':hashlib.sha256(json.dumps(before,sort_keys=True).encode()).hexdigest(),'default_thresholds':thresholds},ensure_ascii=False,indent=2)+'\n')
 print('DONE',len(cases),'failures',[(f['id'],f['failed_dimensions']) for f in result['failures']],thresholds,flush=True)
if __name__=='__main__':main()
