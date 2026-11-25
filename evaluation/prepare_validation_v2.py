import hashlib
import json
from runtime import ROOT

def frozen(name,data):
    p=ROOT/name
    text=json.dumps(data,ensure_ascii=False,indent=2)+'\n'
    if p.exists() and p.read_text(encoding='utf-8')!=text:raise RuntimeError('Frozen validation changed')
    p.write_text(text,encoding='utf-8')
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    routing={
      'product_agent':['一般来说，包月服务器的退订资格有哪些？','请解释关机后的计算费用和存储费用规则。','退款手续费的通用计算办法是什么？','VPC与交换机分别属于地域级还是可用区级？','介绍抢占式实例的保护和回收规则。','安全组作用在实例还是网卡上？'],
      'billing_agent':['请查看我名下的服务器运行情况。','列一下本账号最近购买的资源。','帮忙查我有没有还没支付的云产品订单。','我购买的服务器具体部署在哪个可用区？','查一下我那台实例的IP地址。','我最近一张订单实际支付了多少钱？'],
      'recommendation_agent':['想采购一款云数据库，给我商品购买入口。','推荐几款现售云服务器，附上购买活动地址。','我是来买GPU机器的，请给我可购买的产品。','为我们采购服务器挑商品，不需要推广佣金。','有哪些可下单的存储产品？帮我推荐。','帮我选购当前平台能卖的计算型商品。'],
      'promotion_agent':['我想做云产品推广员，有什么返利商品？','我需要向客户分享云主机的宣传图片。','给我生成RDS产品的营销海报。','如何拿到推广GPU的个人邀请链接？','我要赚服务器推荐佣金，准备哪些物料？','帮我制作适合发社群的云服务器广告图。'],
      'finops':['请分析我现有实例是不是配高了，如何节省支出？','结合最近一周监控，找出可以缩容的机器。','云账单压力大，帮我做成本优化。','我有哪些机器长期不用，可以停掉省费用？','检查我的实例利用率，给一份降本建议。','帮我判断服务器是否闲置，并提出降配置方案。']}
    rows=[]
    for label,queries in routing.items():
      for query in queries:
        rows.append({'id':f'V{len(rows)+1:03}','query':query,'memory_context':'','business_label':label,
                     'expected_next_agent':'billing_agent' if label=='finops' else label,'expected_finops':label=='finops'})
    sha=frozen('routing_cases_validation_v2.json',rows)
    frozen('routing_contract_validation_v2.json',{'cases':len(rows),'cases_sha256':sha,
           'scope':'30 new AI-authored validation queries, five classes balanced; prepared after working prompt repair, not used to tune it; no production distribution claim',
           'runtime':{'model':'qwen-plus','temperature':.1,'max_output_tokens':64,'retries':0,'concurrency':2}})
    seeds=json.loads((ROOT/'cache_seed_v1.json').read_text(encoding='utf-8'))
    variants=[
      ['ECS的退费政策请说明一下。','云主机退订都有哪些规则？','云服务器退钱的基本规定是什么？'],
      ['退款审核完成后，钱大约多久退回？','退费通常需要多少工作日？','退订款项一般什么时候回到支付账户？'],
      ['架构师课程激活之后能学多久？','云计算架构师课的使用期限是多少？','买了高级云计算架构师认证课，观看期多长？'],
      ['搭建一个VPC网络本体收费不？','专有网络以及它的配套服务如何收钱？','VPC本身的费用和相关网络服务怎么收取？']]
    cases=[]
    for i,seed in enumerate(seeds):
      for j,q in enumerate([seed['query']]+variants[i]):
        cases.append({'id':f'H{len(cases)+1:03}','query':q,'expected_cache_index':i,'kind':'exact_control' if j==0 else 'new_paraphrase'})
    negatives=['列出我账户所有订单。','请查看我的服务器是否已停机。','推荐可以购买的RDS商品。','为GPU商品做一张营销海报。',
      '分析资源监控，告诉我如何降低成本。','ecs.g8a.xlarge可以绑多少张网卡？','高可用RDS允许几个只读副本？','不同地域的EIP能互相绑定吗？',
      '账号今年已经退过一次，我还能再申请五天无理由吗？','实例续费以后能否再享受无理由退订？',
      '退费超过两周还未到账，帮我催一下。','课程已过期，帮我免费延长一年。','服务器访问数据库失败怎么处理？',
      '帮我查询这笔退款审核通过了没有。','退掉账号后还能恢复原来的实例数据吗？','实例降配后还能享有五天退款吗？']
    for q in negatives:cases.append({'id':f'H{len(cases)+1:03}','query':q,'expected_cache_index':None,'kind':'new_negative'})
    sha=frozen('cache_cases_validation_v2.json',cases)
    frozen('cache_contract_validation_v2.json',{'cases':32,'cases_sha256':sha,
      'composition':{'exact_controls_reused':4,'new_paraphrases':12,'new_negatives':16},
      'scope':'Validation queries frozen before examining their vector scores; same four preset answers; not production traffic',
      'metric':'Actual cache returned hit / all32, wrong matches reported separately; no overwriting development results'})
    print('frozen routing validation30, cache validation32 (28 new queries +4 controls)')

if __name__=='__main__':main()
