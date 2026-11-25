import hashlib
import json
from runtime import ROOT, SOURCE

CASES = [
 ('ecs_product_info.md','ecs.g8a.xlarge有多少vCPU、多少内存、最多几块网卡？','4 vCPU，16 GiB 内存。最高网络带宽 10 Gbps，最大收发包能力 200 万 PPS，最多支持绑定 3 个弹性网卡'),
 ('ecs_product_info.md','ecs.g8a.4xlarge的带宽、PPS和网卡数量上限分别是多少？','最高网络带宽 25 Gbps，最大收发包能力 600 万 PPS，最多支持绑定 8 个弹性网卡'),
 ('ecs_product_info.md','ecs.c7.large的CPU、内存和ENI配额是什么？','2 vCPU，4 GiB 内存。最高网络带宽 5 Gbps，最大收发包能力 50 万 PPS，最多支持 2 个 ENI'),
 ('ecs_product_info.md','ecs.c7.8xlarge最高网络带宽和收发包能力分别是多少？','最高网络带宽 40 Gbps，最大收发包能力 1200 万 PPS'),
 ('ecs_product_info.md','北京G区支持GPU吗，允许哪些ESSD云盘？','不支持 GPU 实例，仅支持 ESSD AutoPL 和 ESSD PL1 云盘'),
 ('ecs_product_info.md','新加坡可用区A支持哪些规格族，单实例网络上限是多少？','支持 g7、c7，网络带宽出口限制较为严格（最高支持单实例 10Gbps）'),
 ('ecs_product_info.md','GPU型号ecs.gn7i-c8g1.2xlarge的GPU显存和系统盘最低要求是什么？','搭载 1 块 NVIDIA A10 GPU（24GB 显存）。网络带宽 16 Gbps。**约束**：必须搭配 ESSD PL2 及以上级别的系统盘启动'),
 ('ecs_product_info.md','ESSD PL2的IOPS和吞吐上限分别是多少？','最高 IOPS 100000，最高吞吐 750 MB/s'),
 ('billing_and_refund_policy.md','五天无理由退款的年度次数和单次台数限制是什么？','每个实名认证账号，每个自然年仅享有 1 次“五天无理由退款”权益（一次最多退订 10 台实例）'),
 ('billing_and_refund_policy.md','包年包月超过五天退订，退款金额如何计算？','退款金额 = 订单实付金额 - (已使用天数 × 按量付费单价) - (订单实付金额 × 15% 退订手续费)'),
 ('billing_and_refund_policy.md','抢占式实例保护期多长，回收前提前多久通知？','保护期结束后，如果市场价格高于您的出价，或者资源池库存不足，系统将在**提前 5 分钟发送系统事件通知**后，自动回收'),
 ('ecs_network_security.md','一块ENI最多加入几个安全组，多安全组规则怎样合并？','最多可加入 **5 个安全组**。系统会取这些安全组规则的并集'),
 ('ecs_network_security.md','北京的弹性公网IP能否绑到其他地域的ECS？','北京的 EIP 只能绑定给北京地域的 ECS，**严禁跨地域绑定**'),
 ('rds_product_info.md','高可用RDS最多支持多少只读实例，读写分离怎样路由？','支持挂载最多 10 个只读实例'),
 ('ecs_troubleshooting_guide.md','为ecs.c7.large绑定第三块ENI会发生什么，怎样解决？','最多仅支持绑定 **2 个 ENI**（1个主网卡 + 1个辅助网卡）'),
 ('ticket_and_support_guide.md','企业级支持对P1故障的响应时间是什么？','P1 级别故障（如核心数据库宕机）在 15 分钟内响应'),
]

def main():
    rows=[]
    for source,query,quote in CASES:
        text=(SOURCE/'mock_data'/source).read_text(encoding='utf-8')
        assert quote in text,(source,quote)
        pos=text.index(quote)
        rows.append({'id':f'K{len(rows)+1:03}','query':query,'gold_source':source,'gold_quote':quote,
                     'gold_reference_excerpt':text[max(0,pos-350):pos+len(quote)+350]})
    p=ROOT/'retrieval_cases_v2.json'
    payload=json.dumps(rows,ensure_ascii=False,indent=2)+'\n'
    if p.exists() and p.read_text(encoding='utf-8')!=payload:raise RuntimeError('Frozen gold differs')
    p.write_text(payload,encoding='utf-8')
    contract={'n':len(rows),'cases_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
              'metric':'All requested facts supported in retrieval context / all questions; gold quote is minimum evidence anchor, full source governs remaining requested facts',
              'scope':'AI-curated 16-question diagnostic dataset; not an independent production benchmark',
              'vector':'original query_vector_db, k=3, first 3000 characters',
              'hybrid':'original vector tool k=3 first 1500 characters plus captured original graph queries and actual database rows first 1500 characters; always call both, no learned fusion; model narrative alone is not graph evidence',
              'context_budget_chars_per_arm':3000,
              'grading':'Blind paired model review with fixed gold, then local evidence inspection; preserve raw judgments separately',
              'source_changes':'Dedicated collection and Neo4j endpoint only; fixed both-tool harness is experiment behavior, not proof of original agent always invoking both'}
    (ROOT/'retrieval_contract_v2.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(contract,ensure_ascii=False))

if __name__=='__main__':main()
