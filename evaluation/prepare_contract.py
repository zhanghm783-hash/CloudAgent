import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GROUPS = {
    'product_agent': [
        'VPC专有网络是什么意思？', '五天无理由退款有哪些限制？',
        '包年包月和按量付费有什么区别？', 'ecs.g8a.xlarge最多能绑定几块弹性网卡？',
        '北京可用区G支持GPU实例吗？', '云服务器关机后云盘还收费吗？',
        'ECS连接不上RDS，要检查哪些网络配置？', '抢占式实例什么时候会被回收？',
        'ESSD PL1和PL2的区别是什么？', '那退款手续费怎么算？',
    ],
    'billing_agent': [
        '帮我查一下最近的订单记录。', '我名下有哪些云服务器？',
        '查询我的实例现在是运行还是停止。', '我最近买的服务器订单付钱了吗？',
        '把我最近五笔订单的金额列出来。', '查看我购买的RDS实例。',
        '我那台服务器的公网IP是多少？', '查查我的实例都在哪个地域。',
        '我的订单里有没有未付款的？', '再把我的订单也列出来。',
    ],
    'recommendation_agent': [
        '推荐几款当前能购买的云产品。', '给我推荐正在销售的GPU商品，并附购买链接。',
        '我想买云数据库，请推荐可售商品。', '列出适合采购的云服务器商品和购买链接。',
        '我准备买一台机器，推荐商品。', '帮我从商品库挑选一款云盘。',
        '推荐当前在售的RDS产品，给我下单入口。', '我想采购计算型云服务器，推荐商品并附活动链接。',
        '我只想买东西，不做推广，推荐商品。', '那推荐几款能下单的商品吧。',
    ],
    'promotion_agent': [
        '我想推广云产品赚钱，有哪些能推的？', '帮我生成一张云服务器推广海报。',
        'GPU产品有返佣活动吗？', '给我一个分享ECS的专属推广链接。',
        '推广RDS能拿多少佣金？', '把这款计算型ECS做成朋友圈宣传海报。',
        '我想分享云产品，帮我准备营销物料。', '有哪些产品支持分享返佣？',
        '帮我做一张GPU算力产品的竖版广告图。', '就推广第二个，给我海报和返佣链接。',
    ],
    'finops': [
        '我的服务器利用率太低，怎么省钱？', '帮我分析资源闲置，给出降配建议。',
        '账单太贵了，帮我优化云资源成本。', '检查我近七天CPU和内存，找找浪费。',
        '我的云服务器能不能降配省钱？', '哪些实例空闲，可以关停降低费用？',
        '帮我做一次云资源降本分析。', '分析我的服务器监控，判断是否过度配置。',
        '每月云支出太高，请找出闲置机器。', '那就查监控，帮我看看怎么降配省钱。',
    ],
}
MEMORY = {
    'product_agent': 'User: 我想了解包年包月退订政策。\nAssistant: 新购五天内和超过五天适用不同规则。',
    'billing_agent': 'User: 我想查看自己的实例。\nAssistant: 您名下有一台运行中的ECS。',
    'recommendation_agent': 'User: 我准备采购云产品。\nAssistant: 可以为您查询真实在售的商品。',
    'promotion_agent': 'User: 我想推广商品。\nAssistant: 1.通用型ECS；2.计算型ECS。',
    'finops': 'User: 我怀疑服务器配置过高。\nAssistant: 可以先查看实例，再结合监控分析。',
}

def main():
    rows = []
    for group, queries in GROUPS.items():
        for i, query in enumerate(queries):
            finops = group == 'finops'
            rows.append({
                'id': f'R{len(rows)+1:03}', 'query': query,
                'memory_context': MEMORY[group] if i == 9 else '',
                'business_label': group,
                'expected_next_agent': 'billing_agent' if finops else group,
                'expected_finops': finops,
            })
    payload = json.dumps(rows, ensure_ascii=False, indent=2) + '\n'
    p = ROOT / 'routing_cases_v1.json'
    if p.exists() and p.read_text(encoding='utf-8') != payload:
        raise RuntimeError('Frozen labels differ; create a new version instead.')
    p.write_text(payload, encoding='utf-8')
    contract = {
        'scope': '50 curated development benchmark questions; AI-authored labels before model execution',
        'cases_sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
        'cases': len(rows), 'per_category': 10,
        'measurement': 'Actual OrchestratorAgent.route node decision and finops metadata; downstream agents not executed',
        'metric': 'Correct next_agent AND correct finops metadata / all 50 cases; errors count as failures',
        'not_measured': ['Full graph success', 'Answer correctness', 'Production intent distribution'],
        'runtime': {'model': 'qwen-plus', 'temperature': 0.1, 'max_output_tokens': 64, 'retries': 0, 'concurrency': 2},
        'usage': {'model_input_rmb_per_million': 0.8, 'conservative_output_rmb_per_million': 8,
                  'stop_estimated_rmb': 2, 'price_source': 'https://help.aliyun.com/zh/model-studio/model-pricing'},
        'M4_provisional': 'Complete evidence hit rate, frozen gold and budgets before execution; not yet executed',
    }
    (ROOT / 'routing_contract_v1.json').write_text(json.dumps(contract, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'frozen_cases': len(rows), 'sha256': contract['cases_sha256']}, ensure_ascii=False))

if __name__ == '__main__':
    main()
