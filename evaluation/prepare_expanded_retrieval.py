"""Freeze 80 answerable questions and 12 out-of-knowledge diagnostics."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent
PROJECT=ROOT.parent
SOURCE=PROJECT/'source_baseline'
FACTS={}
CASES=[]


def fact(key,source,quote,graph=None):
    text=(SOURCE/'mock_data'/source).read_text(encoding='utf-8')
    assert quote in text,(key,quote)
    FACTS[key]=dict(source=source,quote=quote,graph=graph or [])


E='ecs_product_info.md'
B='billing_and_refund_policy.md'
N='ecs_network_security.md'
R='rds_product_info.md'
T='ecs_troubleshooting_guide.md'
S='ticket_and_support_guide.md'

fact('g8small_shape',E,'**ecs.g8a.xlarge**：4 vCPU，16 GiB 内存。',[dict(entity='ecs.g8a.xlarge',props={'vcpu':'4','memory':'16 GiB'})])
fact('g8small_net',E,'最高网络带宽 10 Gbps，最大收发包能力 200 万 PPS，最多支持绑定 3 个弹性网卡',[dict(entity='ecs.g8a.xlarge',props={'network_bandwidth':'10 Gbps','pps':'2000000','eni_count':'3'})])
fact('g8big_shape',E,'**ecs.g8a.4xlarge**：16 vCPU，64 GiB 内存。',[dict(entity='ecs.g8a.4xlarge',props={'vcpu':'16','memory':'64 GiB'})])
fact('g8big_net',E,'最高网络带宽 25 Gbps，最大收发包能力 600 万 PPS，最多支持绑定 8 个弹性网卡',[dict(entity='ecs.g8a.4xlarge',props={'network_bandwidth':'25 Gbps','pps':'6000000','eni_count':'8'})])
fact('c7small_shape',E,'**ecs.c7.large**：2 vCPU，4 GiB 内存。',[dict(entity='ecs.c7.large',props={'vcpu':'2','memory':'4 GiB'})])
fact('c7small_net',E,'最高网络带宽 5 Gbps，最大收发包能力 50 万 PPS，最多支持 2 个 ENI',[dict(entity='ecs.c7.large',props={'network_bandwidth':'5 Gbps','pps':'500000','eni_count':'2'})])
fact('c7big_shape',E,'**ecs.c7.8xlarge**：32 vCPU，64 GiB 内存。',[dict(entity='ecs.c7.8xlarge',props={'vcpu':'32','memory':'64 GiB'})])
fact('c7big_net',E,'最高网络带宽 40 Gbps，最大收发包能力 1200 万 PPS，最多支持 15 个 ENI',[dict(entity='ecs.c7.8xlarge',props={'network_bandwidth':'40 Gbps','pps':'12000000','eni_count':'15'})])
fact('gpu_shape',E,'**ecs.gn7i-c8g1.2xlarge**：8 vCPU，30 GiB 内存，搭载 1 块 NVIDIA A10 GPU（24GB 显存）。',[dict(entity='ecs.gn7i-c8g1.2xlarge',props={'vcpu':'8','memory':'30 GiB','gpu':'NVIDIA A10（24GB 显存）'})])
fact('gpu_disk',E,'必须搭配 ESSD PL2 及以上级别的系统盘启动',[dict(entity='ecs.gn7i-c8g1.2xlarge',props={'storage_requirement':'ESSD PL2 或更高'})])
fact('zone_g',E,'支持通用型 g8a、计算型 c8a，不支持 GPU 实例，仅支持 ESSD AutoPL 和 ESSD PL1 云盘。')
fact('zone_k',E,'支持全系第8代实例、GPU 计算型 gn7i。支持 ESSD 全系列（PL0/PL1/PL2/PL3）。')
fact('singapore',E,'支持 g7、c7，网络带宽出口限制较为严格（最高支持单实例 10Gbps）')
fact('pl0',E,'最高 IOPS 10000，最高吞吐 180 MB/s。')
fact('pl1',E,'最高 IOPS 50000，最高吞吐 350 MB/s。')
fact('pl2',E,'最高 IOPS 100000，最高吞吐 750 MB/s。')
fact('pl2_compat',E,'仅支持挂载于 g8a、gn7i 及 16 vCPU 以上规格的 c7 实例。')
fact('nvme',E,'不提供数据持久化保障，重启实例数据丢失，但具备极低延迟。仅搭配特定的本地盘实例族（如 i4）使用，**不支持** g8a 和 c7。')
fact('pay_convert',B,'支持将“按量付费”实例转为“包年包月”实例；但**不支持**将“包年包月”实例转为“按量付费”或“抢占式”实例。')
fact('pay_cycle',B,'后付费模式。按秒计费，每小时整点出具账单。')
fact('stopped_compute',B,'当实例状态变为 `Stopped` 且开启了“停机不收费”时，计算资源（vCPU 和内存）将停止计费。')
fact('stopped_exclude',B,'挂载了**本地盘 (NVMe SSD)** 的实例（如 i4 系列）或带有本地盘的 **GPU 实例 (gn7i)**，**不支持**停机不收费，关机后计算资源依然计费。云盘 (ESSD) 和保留的 EIP 无论是否关机都持续计费。')
fact('spot_protect',B,'创建后提供 1 小时的库存与价格保护期。')
fact('spot_notice',B,'提前 5 分钟发送系统事件通知')
fact('spot_convert',B,'抢占式实例**绝对不支持**转为包年包月。')
fact('refund_condition',B,'新购的“包年包月”实例，在购买后的 **5 天内**，且实例未发生过降配、续费等操作，支持全额退款。')
fact('refund_quota',B,'每个实名认证账号，每个自然年仅享有 1 次“五天无理由退款”权益（一次最多退订 10 台实例）。')
fact('refund_formula',B,'退款金额 = 订单实付金额 - (已使用天数 × 按量付费单价) - (订单实付金额 × 15% 退订手续费)。')
fact('refund_zero',B,'如果按照上述公式计算出的金额小于等于 0，则不予退款。')
fact('overdue',B,'实例将进入“欠费停机”状态（保留数据 15 天）。超过 15 天未充值，实例及挂载的云盘将被**彻底释放（销毁）**。')
fact('traffic',B,'出网流量 (Outbound)** 按 GB 计费（例如 0.8 元/GB）。**入网流量 (Inbound) 免费')
fact('vswitch',N,'交换机是可用区级别的')
fact('samevpc',N,'内网是默认完全互通的（不受网段限制，但受安全组控制）。')
fact('crossvpc',N,'生产环境 `vpc-prod-beijing` 的 ECS 默认绝对无法访问开发环境。必须配置 **云企业网 (CEN)** 实现路由打通。')
fact('eip_region',N,'北京的 EIP 只能绑定给北京地域的 ECS，**严禁跨地域绑定**。')
fact('eip_target',N,'EIP 只能绑定在**专有网络类型**的资源上。')
fact('shared_bandwidth',N,'“按固定带宽”计费，无法加入共享带宽，必须先变更为“按使用流量”计费。')
fact('eni_sg',N,'最多可加入 **5 个安全组**。系统会取这些安全组规则的并集。')
fact('sg_web',N,'允许特定堡垒机 IP (如 `203.0.113.1/32`) 访问 TCP `22` (SSH)。拒绝其他所有入站流量。')
fact('sg_db',N,'仅允许源安全组为 `sg-web-prod` 的实例，通过内网访问 TCP `3306` 端口。')
fact('rds_mysql',R,'**版本支持**：5.7, 8.0。')
fact('rds_pg',R,'**版本支持**：13, 14, 15。')
fact('rds_basic',R,'单节点部署，无备用节点')
fact('rds_failover',R,'30 秒内自动将 VIP（虚拟IP）漂移到可用区 L 的备节点上，业务代码无需修改任何连接串即可恢复服务。')
fact('rds_readonly',R,'高可用版 RDS 支持挂载最多 10 个只读实例。')
fact('rds_route',R,'写请求自动路由到主节点，读请求根据权重自动分发到各个只读实例。')
fact('rds_network',R,'必须位于**同一个地域（如华北2 北京）**且**同一个专有网络 VPC（如 vpc-prod-beijing）**内。')
fact('rds_whitelist',R,'将访问它的 ECS 实例的私网 IP（如 `10.0.0.15`）或者所在的 VPC 网段（如 `10.0.0.0/16`）添加到 RDS 的访问白名单中。')
fact('rds_egress',R,'确保放行目标为 RDS 内网 IP、目标端口为 **TCP 3306 (MySQL)** 或 **TCP 5432 (PostgreSQL)** 的流量。')
fact('zone_resolution',T,'建议 GPU 实例迁移至 **可用区 K** 部署。抢占式实例建议开启“可用区随机分配”策略，或选择 **可用区 L**')
fact('eni_resolution',T,'调用 `DescribeInstanceTypes` 接口查询当前规格的 `EniQuantity` 配额。如需更多网卡，必须升级（Upgrade）实例规格至更高核数。')
fact('windows',T,'Windows Server 2022 **强制要求 4 vCPU 及以上** 规格（如 ecs.g8a.xlarge）。')
fact('windows_fix',T,'强制停止实例，通过控制台“更换操作系统”变更为 Linux 3，或将实例规格升级至 4 vCPU 以上。')
fact('pps_fix',T,'此时调整安全组或系统参数无效，**必须变配**（例如升级到 ecs.c7.8xlarge，支持 1200 万 PPS 和 40 Gbps 带宽）。')
fact('basic_support',S,'工作日 9:00-18:00 响应，一般在 4-8 小时内首次回复。')
fact('enterprise_support',S,'7x24 小时响应，P1 级别故障（如核心数据库宕机）在 15 分钟内响应。')
fact('escalation',S,'低于 0.4），或者用户连续两次反馈“未解决”，系统将自动流转至人工兜底。')
fact('ticket_info',S,'完整的**实例 ID (如 i-bp1xxx)**、**地域 (Region)**、**报错信息截图**或**具体的错误码')
fact('maintenance',S,'提前 3-7 天发送“实例将发生重启或迁移”的通知。')
fact('ticket_network',S,'安全组的入方向规则截图，并确认 VPC 路由表中是否存在目标网段的路由条目。')


def add(category,query,*keys):
    assert all(k in FACTS for k in keys)
    CASES.append(dict(id=f'Q{len(CASES)+1:03}',category=category,query=query,
                      answerable=True,required_facts=list(keys),sources=sorted({FACTS[k]['source'] for k in keys})))


add('specification','我需要核对ecs.g8a.xlarge的CPU核数与内存容量，两项都给我。','g8small_shape')
add('specification','ecs.g8a.xlarge的网络带宽、包速率以及可挂载网卡的三个上限分别是？','g8small_net')
add('specification','准备核验ecs.g8a.4xlarge资源清单，它是几核、多少GiB内存？','g8big_shape')
add('specification','ecs.g8a.4xlarge的带宽、收发包和ENI限制都是多少？','g8big_net')
add('specification','ecs.c7.large的处理器核数和内存大小，请同时确认。','c7small_shape')
add('specification','c7.large最多几块ENI，同时网络Gbps和PPS的限制分别多少？','c7small_net')
add('specification','ecs.c7.8xlarge是几核配多少内存的？我在核对硬件参数。','c7big_shape')
add('specification','把ecs.c7.8xlarge的网卡数、带宽、PPS三个上限列齐。','c7big_net')
add('specification','ecs.gn7i-c8g1.2xlarge是什么CPU内存组合，用什么GPU、显存多大？','gpu_shape')
add('specification','gn7i-c8g1.2xlarge能用最低什么等级的系统盘启动？','gpu_disk')
add('specification','北京G区支持哪些通用和计算系列，GPU及云盘类型有哪些限制？','zone_g')
add('specification','北京K区对第八代、gn7i和ESSD各等级的支持范围是什么？','zone_k')
add('specification','新加坡A区能用哪两种规格族，单实例网络带宽最高多少？','singapore')
add('specification','ESSD PL0盘的IOPS与吞吐峰值这两项是多少？','pl0')
add('specification','PL1云盘的最高IOPS和每秒吞吐量分别多少？','pl1')
add('specification','PL2盘IOPS和吞吐上限各是多少，哪些规格能挂载它？','pl2','pl2_compat')
add('specification','本地NVMe盘重启的数据风险是什么，能给g8a和c7挂吗？','nvme')
add('policy','按量与包月相互转换是否对称？包月能否变抢占式？','pay_convert')
add('policy','按量付费是预付还是后付，以什么粒度计费、什么时间出账？','pay_cycle')
add('policy','想暂停vCPU和内存收费，需要哪个实例状态以及哪个开关？','stopped_compute')
add('policy','带本地盘的实例停机后是否免计算费，云盘和保留EIP是否继续收费？','stopped_exclude')
add('policy','Spot创建后有多久保护，被回收之前会提前多少时间通知？','spot_protect','spot_notice')
add('policy','抢占式机器能不能直接转为包年包月？','spot_convert')
add('policy','刚买包月云机想全额退，时限和续费降配条件分别是什么？','refund_condition')
add('policy','五天退订一年能享几次，一次最多可以退多少机器？','refund_quota')
add('policy','超过无理由期限的退订公式怎么写，算出来不大于零又怎么办？','refund_formula','refund_zero')
add('policy','按量实例欠费后数据保留几天，逾期后机器和云盘分别怎样处理？','overdue')
add('policy','公网按流量收费收哪个方向，单位是什么，进方向收费吗？','traffic')
add('network','VPC下面的交换机是地域级还是可用区级的？','vswitch')
add('network','同一个VPC里的两台ECS处于不同可用区，默认内网能否通信，有什么控制限制？','samevpc')
add('network','北京生产VPC要连开发VPC，默认能通吗，需要什么云服务？','crossvpc')
add('network','公网IP在北京，目标ECS在杭州，这样能直接绑定吗？','eip_region')
add('network','EIP能挂经典网络机器吗，绑定目标有什么网络类型限制？','eip_target')
add('network','包月ECS现在用固定带宽，加入共享带宽前要先做哪种计费变更？','shared_bandwidth')
add('network','单ENI可关联的安全组数量及规则合并方式，请一起说明。','eni_sg')
add('network','生产Web安全组的SSH端口开放给谁，其余入站流量怎样处理？','sg_web')
add('network','数据库安全组允许哪个来源安全组经哪个内网端口访问MySQL？','sg_db')
add('database','这份知识库中RDS MySQL与PostgreSQL分别列出哪些版本？','rds_mysql','rds_pg')
add('database','基础版RDS有没有备用节点，它的节点架构怎样？','rds_basic')
add('database','北京K区主RDS断电，VIP多久切到哪里，业务要不要改连接串？','rds_failover')
add('database','RDS读写分离最多几台只读实例，读写请求的路由分别怎样？','rds_readonly','rds_route')
add('database','ECS访问RDS需要什么地域/VPC条件，RDS白名单要填什么？','rds_network','rds_whitelist')
add('database','限制了ECS出网安全组时，连接MySQL和PostgreSQL各要放什么端口？','rds_egress')
add('troubleshooting','GPU遇到ZoneMismatch建议迁哪个可用区，Spot缺货的可用区策略是什么？','zone_resolution')
add('troubleshooting','ENI配额从哪个API的哪个字段查，不够时应如何解决？','eni_resolution')
add('troubleshooting','Windows Server 2022卡在启动，两核是不是不够，最低要求是多少？','windows')
add('troubleshooting','两核机启动Windows Server 2022失败，已有实例可以怎样调整？','windows_fix')
add('troubleshooting','网络PPS已经碰规格上限，还该调安全组吗，应当采取什么措施？','pps_fix')
add('support','基础支持在哪些时段响应，一般多久首次回复？','basic_support')
add('support','企业级支持有没有全天候服务，核心数据库P1故障首次响应多久？','enterprise_support')
add('support','智能客服在什么低置信度或连续未解决条件下转人工？','escalation')
add('support','准备提工单，实例、地域和报错相关的材料至少应该带哪些？','ticket_info')
add('support','宿主机计划维护会提前几天发送重启迁移通知？','maintenance')
add('support','网络类工单通常需要先提供哪种截图并核对什么路由内容？','ticket_network')
add('cross_document','我想用gn7i跑推理，系统盘最低等级和北京G区是否可部署请一起核验。','gpu_disk','zone_g')
add('cross_document','c7.large想跑Windows Server 2022，请把CPU内存规格和Windows最低CPU要求对照。','c7small_shape','windows')
add('cross_document','给g8a.xlarge挂本地NVMe以为能停机省钱，兼容性和本地盘停机计费规则分别是什么？','nvme','stopped_exclude')
add('cross_document','c7.8xlarge的网络三项上限是多少，碰到PPS瓶颈时调安全组有没有用？','c7big_net','pps_fix')
add('cross_document','g8a.xlarge可挂多少网卡及网络上限是多少，ENI配额不足要用哪个接口检查和怎么解决？','g8small_net','eni_resolution')
add('cross_document','RDS跨区容灾切换多久完成，企业支持遇到P1多久首次响应？','rds_failover','enterprise_support')
add('cross_document','g8a.xlarge和c7.large的CPU内存组合分别列出来。','g8small_shape','c7small_shape')
add('cross_document','g8a.4xlarge与c7.8xlarge的带宽、PPS、网卡三个上限分别列出来。','g8big_net','c7big_net')
add('cross_document','GPU gn7i的CPU、内存、显卡显存以及最低系统盘等级都请核对。','gpu_shape','gpu_disk')
add('cross_document','PL0和PL1两类盘的IOPS与吞吐上限各是多少？','pl0','pl1')
add('cross_document','PL1与PL2的IOPS和吞吐上限怎样对比，PL2支持哪些实例？','pl1','pl2','pl2_compat')
add('cross_document','RDS基础版的节点架构和高可用版在主区故障时的VIP切换行为分别是什么？','rds_basic','rds_failover')
add('cross_document','同VPC内网默认通不通，RDS白名单还需额外加入什么来源信息？','samevpc','rds_whitelist')
add('cross_document','ECS连RDS时地域VPC要满足什么条件，数据库安全组允许的来源和MySQL端口是什么？','rds_network','sg_db')
add('cross_document','ECS访问RDS时地域网络、白名单、出方向端口三项要求都列出。','rds_network','rds_whitelist','rds_egress')
add('cross_document','跨VPC连接需要什么服务，EIP能不能跨地域绑定？','crossvpc','eip_region')
add('cross_document','共享带宽要求怎样改计费，按流量模式是收进方向还是出方向？','shared_bandwidth','traffic')
add('cross_document','按量停机想免计算费要满足什么条件，本地盘、云盘和EIP各怎样计费？','stopped_compute','stopped_exclude')
add('cross_document','五天全退的购买和操作条件、年度次数以及单次实例数限制，一起说明。','refund_condition','refund_quota')
add('cross_document','全退不满足时按什么公式算，退款小于等于零如何处理，欠费数据又保留几天？','refund_formula','refund_zero','overdue')
add('cross_document','按量包月互转规则和Spot能否转包月，三种模式的转换限制一起核验。','pay_convert','spot_convert')
add('cross_document','要跑可中断的临时任务，Spot保护和回收通知各多长，库存不足时怎样选可用区？','spot_protect','spot_notice','zone_resolution')
add('cross_document','低置信度什么时候升级人工，基础与企业支持各自的服务时段和响应时间是多少？','escalation','basic_support','enterprise_support')
add('cross_document','数据库P1故障多久响应，工单提交需要哪些实例与报错资料？','enterprise_support','ticket_info')
add('cross_document','维护事件提前多久通知，RDS主节点故障后VIP切换及连接串如何处理？','maintenance','rds_failover')
add('cross_document','c7.large网卡带宽PPS三项限制和单网卡可加入安全组数量、规则合并方式分别是什么？','c7small_net','eni_sg')

UNANSWERABLE=[
 '查询我的真实订单ord-eval-999现在退款到哪一步。',
 '东京可用区D中ecs.c9i.32xlarge当前库存还有几台？',
 '请给出ecs.g8a.xlarge今天的官方实时成交价。',
 '这份知识库里Redis集群版的分片故障转移SLA是多少？',
 '香港可用区C是否有H200，今天能否预订？',
 '请给出我这个月的真实账户余额和欠费金额。',
 '使用平台的优惠券退订后一定会返还吗，多久到账？',
 '云平台云手机产品的安卓版本与单价分别是多少？',
 'RDS MySQL 9.0兼容性矩阵有哪些明确条目？',
 '我提交的模拟工单ticket-eval-901现在由谁处理？',
 '云平台电子发票能否重开，当前税率和到账期限是多少？',
 '平台跨境网络服务需要哪些实名材料，审批几天完成？',
]


def main():
    assert len(CASES)==80,len(CASES)
    assert len({c['query'] for c in CASES})==80
    assert {f['source'] for f in FACTS.values()}=={E,B,N,R,T,S}
    old=json.loads((ROOT/'retrieval_cases_v2.json').read_text(encoding='utf-8'))
    assert not ({c['query'] for c in CASES}&{c['query'] for c in old})
    payload=dict(facts=FACTS,answerable=CASES,unanswerable=[dict(id=f'U{i+1:03}',query=q,answerable=False) for i,q in enumerate(UNANSWERABLE)])
    dest=ROOT/'retrieval_cases_expanded_v1.json'
    raw=json.dumps(payload,ensure_ascii=False,indent=2)+'\n'
    if dest.exists():assert dest.read_text(encoding='utf-8')==raw
    else:dest.write_text(raw,encoding='utf-8')
    paths=['agent/tools/vector_tool.py','agent/tools/graph_tool.py']
    contract=dict(created_utc=datetime.now(timezone.utc).isoformat(),answerable_n=80,unanswerable_diagnostic_n=12,fact_groups=len(FACTS),cases_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
                  scope='Fresh AI-authored synthetic fixed holdout; no optimization after viewing outputs; 80 questions reuse 60 source fact groups and are not 80 independent facts; no production distribution assumption',
                  corpus='Existing six approved mock Markdown documents, 41 chunks, existing original graph, no new corpus or external material',
                  vector='Original tool, k=3, first 3000 characters',hybrid='Same vector query first 1500 + original tool captured graph query and actual rows first 1500; marker excluded; identical to earlier experiment',
                  grading='Every required source evidence anchor must be in evaluated context after stripping whitespace/Markdown. Predeclared graph entity/property equivalence accepted only from actual returned row fully inside budget; Cypher question text or graph model narrative alone never evidence. Structural projections require exact entity in query, one unambiguous projected row. Missing any required fact is failure. Equivalent evidence needing manual review is retained separately, no automatic relabeling.',
                  unanswerable='Diagnostic only, excluded from hit-rate numerator and denominator; retrieval tools have no implemented answer refusal; no final response generation or refusal accuracy claim',
                  source_sha256={p:hashlib.sha256((SOURCE/p).read_bytes()).hexdigest() for p in paths},
                  facts_sha256=hashlib.sha256(json.dumps(FACTS,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),
                  model='qwen-plus',embedding='text-embedding-v2',max_estimated_rmb=.9,retries=0,concurrency=2)
    p=ROOT/'retrieval_contract_expanded_v1.json'
    if not p.exists():p.write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(questions=len(CASES),facts=len(FACTS),diagnostics=len(UNANSWERABLE),sha256=contract['cases_sha256']),ensure_ascii=False))


if __name__=='__main__':main()
