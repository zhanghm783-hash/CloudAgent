import ast
import hashlib
import json
from pathlib import Path
from runtime import ROOT, SOURCE

def main():
    tree = ast.parse((SOURCE/'app/preload_cache.py').read_text(encoding='utf-8'))
    qa = next(ast.literal_eval(n.value) for n in tree.body
              if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id=='PRESET_QA' for t in n.targets))
    variants = [
        ['ECS云服务器退订的政策是什么？','介绍一下云服务器的退款规定。','我想了解ECS退钱有哪些规则。'],
        ['退订审核通过后退款多久到？','退款一般几天能到账？','退款会在多长时间退回原支付账户？'],
        ['买的云计算架构师课程可以看多久？','云计算高级架构师认证课程激活后有效多少天？','架构师课程购买后的学习有效期是多少？'],
        ['专有网络VPC本身需要付费吗？','VPC网络的收费规则是什么？','介绍一下VPC及相关资源的计费。'],
    ]
    rows=[]
    for i,item in enumerate(qa):
        for query in [item['query']]+variants[i]:
            rows.append({'id':f'C{len(rows)+1:03}','query':query,'expected_cache_index':i,
                         'kind':'exact' if query==item['query'] else 'paraphrase'})
    negatives=[
        '帮我查最近的订单记录。','我的服务器现在是什么状态？','推荐正在销售的GPU商品。',
        '生成一张ECS推广海报。','我的资源闲置，怎么降配省钱？','ecs.c7.large最多能绑定几块网卡？',
        'RDS主备节点应该部署在哪些可用区？','我能否把北京的EIP绑定到杭州实例？',
        '同一账号今年已经用过五天退款权益，还能再次全额退款吗？','购买三个月的实例退订手续费具体多少？',
        '退款已超过十个工作日仍没到账，该怎么办？','我的课程已经过期，能免费延期两年吗？',
        '云服务器连接不上RDS怎么排查？','帮我查我的退款申请是否审核通过。',
        '我要关闭账号，数据能保留多久？','GPU实例启动能用ESSD PL0吗？',
    ]
    for query in negatives:rows.append({'id':f'C{len(rows)+1:03}','query':query,'expected_cache_index':None,'kind':'not_covered'})
    for filename,data in [('cache_seed_v1.json',qa),('cache_cases_v1.json',rows)]:
        payload=json.dumps(data,ensure_ascii=False,indent=2)+'\n'
        path=ROOT/filename
        if path.exists() and path.read_text(encoding='utf-8')!=payload:raise RuntimeError('Frozen fixture differs')
        path.write_text(payload,encoding='utf-8')
    contract={'cases':32,'composition':{'exact':4,'paraphrase':12,'not_covered':16},
              'scope':'AI-curated diagnostic distribution; not production hit rate',
              'fixture_sha256':hashlib.sha256((ROOT/'cache_cases_v1.json').read_bytes()).hexdigest(),
              'cache_logic':'baseline source; collection namespace only overridden',
              'thresholds':'baseline initially; any threshold repair is a separate later version',
              'expected_index':'cached answer suitable for query; negative questions require extra facts or user-specific action'}
    (ROOT/'cache_contract_v1.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(contract,ensure_ascii=False))

if __name__=='__main__':main()
