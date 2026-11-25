import hashlib
import json
from runtime import ROOT,PROJECT
from prepare_validation_v2 import frozen

def main():
    seeds=json.loads((ROOT/'cache_seed_v1.json').read_text(encoding='utf-8'))
    groups=[['请讲讲ECS云主机的退订规定。','云服务器申请退费的基本政策有哪些？','ECS产品退款应遵循什么规则？'],
            ['退款申请处理完成，多久能拿回钱？','退订成功后，款项通常几天退回？','退款一般等几个工作日能收到？'],
            ['云计算架构师这门课程能观看多长时间？','架构师认证课程的有效期怎么规定？','高级云计算架构师课买完后可以使用多久？'],
            ['创建专有网络本身要交钱吗？','VPC自身以及关联资源如何计费？','使用VPC会产生哪些网络费用？']]
    rows=[]
    for i,seed in enumerate(seeds):
        for j,q in enumerate([seed['query']]+groups[i]):
            rows.append({'id':f'J{len(rows)+1:03}','query':q,'expected_cache_index':i,'kind':'exact_control' if j==0 else 'new_paraphrase'})
    negatives=['查一下我名下有哪些待支付订单。','我的ECS机器公网IP是什么？','帮我选购一款GPU产品并给购买入口。','做一张云数据库宣传图。',
      '请判断我的实例是不是资源闲置。','Windows系统能否在2核服务器启动？','计算型实例最大支持几个ENI？','NAT网关每小时的具体单价是多少？',
      '我已经享受过年度退款权益，这次还能用吗？','机器降配以后再退款有何额外限制？','退款迟迟未收到，请帮我处理。','架构师课程过期了能续多久？',
      '如何排查ECS数据库连接被拒绝？','请查这笔订单的退款进度。','注销账号后能否找回删除的数据？','已经续费的ECS是否仍可全额退订？']
    for q in negatives:rows.append({'id':f'J{len(rows)+1:03}','query':q,'expected_cache_index':None,'kind':'new_negative'})
    sha=frozen('cache_cases_validation_v3.json',rows)
    frozen('cache_contract_validation_v3.json',{'cases':32,'cases_sha256':sha,'composition':{'exact_controls_reused':4,'new_paraphrases':12,'new_negatives':16},
      'scope':'Final fresh AI-authored diagnostic set after development on v1 and exposed v2; AI knows task and fixes; not external blind validation or production traffic',
      'locked_before_scores':{'cosine_similarity':.65,'candidate_margin':.10,'exception_bypass':True},
      'cache_sha256':hashlib.sha256((PROJECT/'source_working/app/infra/cache.py').read_bytes()).hexdigest()})
    print('final cache validation frozen32; v2 retained as exposed development evidence')

if __name__=='__main__':main()
