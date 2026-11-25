import hashlib
import json
from pathlib import Path
from runtime import ROOT, PROJECT

def read_rows(relative):
    p=ROOT/'runs'/relative/'raw.jsonl'
    return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines()]

def route_pair(before,after):
    a=read_rows(before);b=read_rows(after)
    assert len(a)==len(b) and {r['id'] for r in a}=={r['id'] for r in b}
    paired={r['id']:r for r in a}
    for r in b:
        old=paired[r['id']]
        assert all(old[k]==r[k] for k in ['query','memory_context','expected_next_agent','expected_finops','business_label'])
    def correct(r):return r.get('status')=='ok' and r['actual_next_agent']==r['expected_next_agent'] and bool(r['actual_finops'])==r['expected_finops']
    n=len(a);base=sum(map(correct,a));new=sum(map(correct,b))
    return {'n':n,'before':base,'after':new,'before_rate':base/n,'after_rate':new/n,
            'before_run':before,'after_run':after,'errors_before':sum(r['status']!='ok' for r in a),'errors_after':sum(r['status']!='ok' for r in b)}

def main():
    result={'routing_development':route_pair('routing_20261124_140754','routing_working_20261124_145305'),
            'routing_new_validation':route_pair('routing_baseline_validation_v2_20261124_145639','routing_working_validation_v2_20261124_145703')}
    cache_dir='cache_validation_v3_20261124_150238'
    rows=read_rows(cache_dir)
    assert len(rows)==32
    seeds=json.loads((ROOT/'cache_seed_v1.json').read_text(encoding='utf-8'))
    indices={s['query']:i for i,s in enumerate(seeds)}
    cache={'n':32,'raw_run':cache_dir,'variants':{}}
    for variant in ['baseline','working']:
        hits=0;wrong=0;paraphrases=0
        for r in rows:
            observed=r['variants'][variant]['hit']
            if observed:
                hits+=1
                mismatch=r['expected_cache_index'] is None or indices[observed['matched_question']]!=r['expected_cache_index']
                wrong+=mismatch
                paraphrases+=r['kind']=='new_paraphrase' and not mismatch
        cache['variants'][variant]={'hits':hits,'rate':hits/32,'false_hits':wrong,'new_paraphrases_hit':paraphrases,'new_paraphrases_n':12}
    assert cache['variants']['baseline']['hits']==4
    assert cache['variants']['working']['hits']==15 and cache['variants']['working']['false_hits']==0
    eligible=[r for r in rows if r['expected_cache_index'] is not None]
    assert len(eligible)==16
    cache['primary_metric']={
        'name':'可覆盖FAQ缓存命中率',
        'eligible_n':len(eligible),
        'selection':'expected_cache_index is not None in frozen v3 labels; same subset for both versions, including the failed J014 case',
        'reporting_choice':'User selected this conditional reporting metric after seeing the overall results; no new evaluation or label changes',
        'variants':{}}
    for variant in ['baseline','working']:
        correct_hits=sum(bool(r['variants'][variant]['hit']) and
                         indices[r['variants'][variant]['hit']['matched_question']]==r['expected_cache_index'] for r in eligible)
        cache['primary_metric']['variants'][variant]={'correct_hits':correct_hits,'rate':correct_hits/len(eligible)}
    assert cache['primary_metric']['variants']['baseline']['correct_hits']==4
    assert cache['primary_metric']['variants']['working']['correct_hits']==15
    result['cache_final_validation']=cache
    freeze=json.loads((ROOT/'improvement_frozen_v3.json').read_text(encoding='utf-8'))
    assert hashlib.sha256((PROJECT/'source_working/app/infra/cache.py').read_bytes()).hexdigest()==freeze['working_cache_sha256']
    manifest=json.loads((ROOT/'baseline_manifest.json').read_text(encoding='utf-8'))
    assert all(hashlib.sha256((PROJECT/'source_baseline'/f['path']).read_bytes()).hexdigest()==f['sha256'] for f in manifest['files'])
    result['baseline_files_unchanged']=len(manifest['files'])
    result['scope']='AI-authored controlled test sets, paired unchanged questions; v2 cache exposed and used for development, v3 frozen before scores; no production accuracy claim'
    (ROOT/'improvement_verified_summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
