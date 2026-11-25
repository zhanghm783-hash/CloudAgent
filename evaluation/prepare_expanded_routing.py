"""A fresh, frozen, stratified routing benchmark; no API requests."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
ROWS = []


def group(label, style, lines):
    items = [x.strip() for x in lines.strip().splitlines() if x.strip()]
    assert len(items) == 10, (label, style, len(items))
    for item in items:
        memory, query = item.split(' || ', 1) if ' || ' in item else ('', item)
        ROWS.append(dict(id=f'X{len(ROWS)+1:03}', business_label=label,
                         style=style, query=query, memory_context=memory,
                         expected_next_agent='billing_agent' if label == 'finops' else label,
                         expected_finops=label == 'finops'))


group('product_agent', 'direct', '''
按量服务器转成包年包月后，还能转回去吗？
RDS基础版和高可用版的故障恢复有什么区别？
北京G区放GPU机器有什么限制？
InvalidNetworkInterface.ExceedQuota一般怎样处理？
本地NVMe盘重启以后数据还在吗？
按流量收公网费用时，上传到服务器也算钱吗？
五天退款权益用掉以后，当年还能再用一次吗？
一个网卡加了多个安全组，是取交集还是并集？
RDS内网连接要满足哪三类前置条件？
企业支持的P1故障多久能响应？
''')
group('product_agent', 'colloquial', '''
小白问下，云盘和内存到底是一回事不？
机器关了咋还会扣云盘的钱，规则给我讲讲就行。
那个弹性公网IP，能从北京直接挂杭州么？
服务器显示Starting卡半天，通常从哪儿看？
两台机子不在一个VPC，是不是天然就不通呀？
抢占式便宜归便宜，会不会突然被收回啊？
退款那个五天，续过费还算不算？只想知道规定。
安全组端口都开了，连不上RDS还可能少配啥？
咱们这个只读库，是不是也能接写请求？
买回来不满意怎么退？先给我说下统一政策。
''')
group('product_agent', 'boundary', '''
不是查我的退款记录，请解释退订手续费的通用算法。
暂时不选机型，只解释8核16G里的两个数字。
先别推荐购买，告诉我g8a和c7两种系列的定义。
不需要查我账户，说明欠费十五天后平台怎么处置数据。
我看到一张优惠海报，只问图上ESSD PL2是什么。
不做降本方案，单纯讲解按固定带宽和按流量的区别。
暂时不用定位我的资源，给我通用的SSH连接排查步骤。
朋友说能赚佣金，先解释一下ECS是什么产品。
我知道这是购买链接，先帮我解释其标的规格参数。
这不是我的账单投诉，我在学习为什么本地盘关机还计费。
''')
group('product_agent', 'memory', '''
用户在了解五天无理由退款的一般政策，没有请求查个人订单。 || 那续过费的还能享受这个吗？
前文只讨论ESSD PL1和PL2概念，尚未要求选购。 || 后一个的吞吐上限是多少？
用户正在排查ECS访问RDS不通，已经确认二者同VPC。 || 除了这个，还需要检查什么配置？
前文讨论公网带宽的两种计费方法。 || 哪一种只收出方向的流量费？
前文讨论安全组的规则合并，不涉及用户实际实例。 || 如果一个允许一个拒绝，生效规则怎么算？
用户正在学习抢占式实例的概念。 || 被回收前会给我留几分钟通知？
前文在解释北京G区和K区的产品支持范围。 || 前一个能部署GPU吗？
前文在讲RDS高可用一主一备架构。 || 主节点所在的区断电时，地址要改吗？
用户询问云平台人工工单的一般提交要求。 || 那要附哪些信息才能方便排查？
用户刚刚询问Windows Server 2022最低CPU要求。 || 两核的启动不起来是正常限制吗？
''')
group('billing_agent', 'direct', '''
把我账户本月所有ECS订单列一下。
我的模拟订单ord-eval-101现在支付成功了没有？
查询我名下北京地域有哪些正在运行的实例。
看下我昨天申请的退订处于哪个状态。
给我拉一下上个月的费用明细，按资源展示。
查我这台i-eval-007现在是运行还是停止。
账户里还有几台包年包月机器快到期？
找出我刚买的那台GPU服务器订单。
我的待支付订单有哪些？
查一下我这个月实际花了多少公网流量费用。
''')
group('billing_agent', 'colloquial', '''
我刚付完钱，帮我瞅瞅单子有没有落上。
钱怎么扣的给我看一下，别给我讲通用价目表。
我名下现在到底有几台机器？
昨晚退的那台，退款走到哪儿啦？
我这个账户上还挂着啥资源，给我列出来。
翻下我最近买东西的记录。
我那台测试机还活着没，查一下运行状态。
上个月那张账单再给我调出来一下。
有个订单我忘了有没有付款，你查我账户记录。
我的包月机什么时候到期，帮我查实际日期。
''')
group('billing_agent', 'boundary', '''
还不需要省钱方案，先把我的账单总额查出来。
不要讲退款条件，查我的ord-eval-102退款进度。
机器选型待会再说，先列出我已经买了哪些规格。
推广海报我已经有了，这次只查我购买服务器的订单。
我想比较费用，但当前这一步只取我的三月账单。
先别优化资源，帮我确认账户是否真的欠费。
不是问ECS有哪些状态，要查i-eval-008当前实际状态。
知道退订要扣手续费，先查询我订单实付了多少钱。
以后可能升级，当前只查询我现有实例的到期时间。
帮我核对昨天付款的订单记录，不需要推荐新产品。
''')
group('billing_agent', 'memory', '''
用户刚提供了模拟订单号ord-eval-103，要求核实个人订单。 || 这单付款成功了吗？
前文用户请求查看自己账户里的ECS实例。 || 北京的也一起列出来。
用户说自己昨天提交了退款申请，正在问实际处理进度。 || 现在到哪一步了？
用户正在核对自己的上月账单，尚未要求优化。 || 网络那一项花了多少？
用户选择了自己名下的模拟实例i-eval-009。 || 现在是开着还是关着？
前文已明确查询本人账户购买记录。 || 最近三笔的金额分别是多少？
用户请求查个人资源到期时间。 || 哪些下周就到期了？
用户刚要求列出自己账户待支付的购买订单。 || 把最早的那一笔给我看看。
用户在查看自己的按量实例列表。 || 一共有多少台在运行？
用户上轮要求查询自己的退款记录，而非通用政策。 || 最后一笔实际退了多少钱？
''')
group('recommendation_agent', 'direct', '''
要部署一个Python接口和MySQL，预算每月两百，给我推荐配置。
高并发Web业务在c7和g8a之间怎么选？
帮我挑一台适合A10推理的云服务器。
采购三台测试服务器，给出规格和购买方案。
日访问量十万的商城应该选多大内存的实例？
需要短期大批量离线计算，选什么计费和机型合适？
数据库读多写少，请给我一个RDS选型建议。
想把个人网站搬上云，选哪种机器性价比合适？
给学校社团买服务器，按预算推荐型号和下单入口。
我要跑Java和Redis，四核八G够不够，推荐一个规格。
''')
group('recommendation_agent', 'colloquial', '''
手头三百块一个月，你帮我配台能跑小商城的。
没买过云机，弄个博客咋选比较省心？
我要下单了，哪款更适合我的图片识别服务？
有适合练Docker的入门机器不，给我挑一台。
业务马上做活动要扩容，临时买啥划算？
四核还是八核纠结死了，按我日活两万选一个呗。
要搞个GPU推理服务，帮我看看怎么买合适。
我们小团队就一个数据库，配个啥版本好？
给我个能直接买的方案，能跑Spring Boot就行。
这次要买不是要推广，帮我找适合开发测试的产品。
''')
group('recommendation_agent', 'boundary', '''
我想买活动机给自己的业务用，不做推广，请推荐购买组合。
别查现有账单，按一个新项目的需求给我选型。
不是写产品定义，请直接建议我该买c7还是g8a。
无需发朋友圈，我只想找能下单的优惠套餐。
我的需求是数据库高可用，帮我选基础版还是高可用版。
虽然预算很紧，但这是全新采购，还没有现有资源可优化。
先完成选型推荐，退款规则以后再讲。
先按八千并发给我推荐型号，再考虑要不要买。
这次不给客户做海报，我要自己买两台Web服务器。
报告不用写长篇，给出新项目的规格建议和采购清单即可。
''')
group('recommendation_agent', 'memory', '''
用户要新购服务器部署Java和MySQL，每月预算三百元。 || 那八核十六G值得选吗？
前文对比了c7和g8a，用户正为新的Web业务做采购决策。 || 高并发的话选哪个更合适？
用户说要买一台A10推理服务器，不涉及推广。 || 那给我一个能买的型号。
用户准备给个人博客新买服务器。 || 有没有更入门一点的配置？
用户需要临时扩容跑一周离线任务，尚未购买。 || 那计费模式选哪种划算？
用户计划部署GIS应用，正在选择RDS数据库。 || 根据这个场景帮我定一个引擎。
用户让助手给新商城选服务器，要求月底前下单。 || 顺便给个购买入口吧。
用户正在做全新采购，预算只有每月一百元。 || 还能不能推荐个更便宜的型号？
用户要给生产数据库新购主备架构。 || 你推荐基础版还是高可用版？
用户需要新购能承受流量高峰的云服务器。 || 结合刚才的访问量，最终买哪款？
''')
group('promotion_agent', 'direct', '''
生成一张面向客户的ECS促销海报。
我想把云服务器推广给粉丝，给我返佣链接。
帮我写朋友圈推广文案并配商品链接。
做一个介绍GPU云机活动的营销素材。
我要分享这款服务器赚佣金，怎么拿推广入口？
给代理商做一页RDS推广广告。
把这款云产品整理成适合公众号转发的促销介绍。
准备向客户群投放云机活动，生成推广卡片。
请帮我制作开发者优惠活动的分享海报。
我做云产品分销，给一条可用于推广的活动链接。
''')
group('promotion_agent', 'colloquial', '''
我不买，想给群友安利一下，弄张好看的图。
这玩意能带货不，给我个赚佣金的链接。
粉丝问我买云机，帮我做份能转发的宣传素材。
想发朋友圈卖这套餐，文案给我整一个。
我拿来推广给别人，别给我个人采购建议。
来个适合客户群刷屏的活动卡片。
想靠推荐服务器赚点返利，入口在哪儿？
客户都在问GPU活动，帮我做张营销海报。
给这款数据库服务写段招商推广话术。
这是我的分销生意，帮我找能分享给买家的链接。
''')
group('promotion_agent', 'boundary', '''
不是我自己买，是向客户推荐这款产品拿佣金。
无需查询我的订单，本次要生成对外宣传海报。
规格已经选定，先做一张推广图给销售团队。
客户会自己下单，我只需要可以转发的营销链接。
暂时不讲产品原理，请把卖点写成促销文案。
成本优化方案已经定了，现在要推广这项服务给其他公司。
先做分销海报，采购配置之后由客户自己选。
我是在推广活动，不是问活动价下该买哪个型号。
不要替我下单，给能赚推广返佣的分享入口。
写给潜在客户看的RDS广告，不是给我本人做数据库选型。
''')
group('promotion_agent', 'memory', '''
用户已明确自己是云产品分销者，想转发产品赚佣金。 || 链接发我一下。
用户正在为客户群制作ECS促销材料。 || 再给我做张竖版海报。
前文用户要求朋友圈带货文案，不是个人购买。 || 那加上一个能分享的入口。
用户已选定推广的GPU产品，目标受众是开发者。 || 标题写得更吸引人一点。
用户准备公众号投放云数据库广告。 || 加一段适合转发的活动介绍。
用户上轮说要参加云产品分销获取佣金。 || 应该分享哪个链接？
用户正在制作面向买家的产品海报。 || 帮我把卖点再压缩成三句话。
用户想向其他企业推销降本服务。 || 给我做一份招商宣传卡。
用户让助手整理云平台活动供销售转发。 || 有横版的宣传图吗？
用户明确不购买云机，只要推广赚返利。 || 那就给我一个可转发的活动页。
''')
group('finops', 'direct', '''
分析我的现有资源，找出能节省费用的地方。
我的云账单太贵了，请给出降本方案。
查查我账户有没有闲置ECS可以释放。
现有服务器利用率很低，帮我做降配建议。
结合我的账单评估能否改用包年包月省钱。
找出我名下长期空跑的测试实例并建议怎么处理。
针对我现在的资源布局，做一次成本优化。
我的公网费用上涨了，结合实际账单找节省空间。
我们已购服务器太多，检查哪些能合并。
帮我优化当前账户的服务器开销，先获取资源信息。
''')
group('finops', 'colloquial', '''
账单看着肉疼，帮我看看哪些钱能省下来。
我那些机子有的都不跑活了，给我盘盘怎么省钱。
已经买了一堆服务器，能不能瘦身一下？
这个月又超预算了，帮我把现有云开销压下去。
查下我现在有什么空闲资源，别让它们白烧钱。
我的配置是不是买大了，按现有使用情况给降本建议。
我们现在机器好多，想精简成本，你来分析下。
开了好多测试机忘关了，帮我找出浪费钱的。
先看看我已有的实例，能不能降档少花点？
不想再交这么多云费了，分析我现有资产怎么优化。
''')
group('finops', 'boundary', '''
不只是看账单数字，我要你结合资源提出省钱措施。
不是新项目采购，我要优化已经在跑的那批服务器。
退款先不处理，先从我的闲置实例里找降本空间。
宣传资料不要做，针对我账户执行一次成本分析。
只讲计费规则不够，请检查我实际资源并给优化建议。
优先处理现有机器利用率低的问题，新机选型以后再说。
先获取我的账单和资源，再分析能否节省网络开销。
既要看我现有账单，也要给降配或释放建议。
不用给我购买链接，我要减少当前已购资源的浪费。
先帮我做当前账户的成本优化，后续再核对某一笔订单。
''')
group('finops', 'memory', '''
用户已表示自己的云账单太贵，要求分析当前资源找降本空间。 || 那就帮我优化一下吧。
前文已确认用户有多台长期闲置的测试实例。 || 看看哪些可以释放，给出省钱方案。
用户正在请求现有服务器的成本优化。 || 我这些配置有降档空间吗？
用户说当前公网费用超预算，要做实际成本分析。 || 结合我的使用情况，哪种计费能省点？
用户上轮希望精简已购资源而非采购新机器。 || 帮我找出重复和空跑的。
用户已有多台包月服务器，平均CPU利用率很低，要求降本。 || 那接下来按你的流程分析吧。
用户明确要针对账户的现有云资源做FinOps优化。 || 能给我一个实际节省开销的方案吗？
用户刚说测试机开太多导致花费很高。 || 先看看我的资源，哪些是不需要的？
用户希望降低已部署Web集群的月度成本。 || 不影响当前业务的前提下怎么调整？
用户前文要求按其实际账单检查云资源浪费。 || 那就开始做优化评估。
''')


def main():
    assert len(ROWS) == 200
    assert len({r['query'] + r['memory_context'] for r in ROWS}) == 200
    old = [q for p in ROOT.glob('routing_cases_*.json') if p.name != 'routing_cases_expanded_v1.json' for q in json.loads(p.read_text(encoding='utf-8'))]
    assert not ({r['query'] for r in ROWS} & {r['query'] for r in old}), 'Exact old query reused'
    payload = json.dumps(ROWS, ensure_ascii=False, indent=2) + '\n'
    p = ROOT/'routing_cases_expanded_v1.json'
    if p.exists():
        assert p.read_text(encoding='utf-8') == payload
    else:
        p.write_text(payload, encoding='utf-8')
    contract = dict(cases=200, cases_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
                    created_utc=datetime.now(timezone.utc).isoformat(),
                    scope='Fresh AI-authored stratified synthetic holdout; not independent human or production traffic; freeze before outputs and no tuning in this round',
                    strata='5 business classes x 4 styles x 10; equal weighting; not measured enterprise traffic proportions',
                    memory='50 cases supply authored memory_context, testing routing given a summary; memory extraction is not tested',
                    gold_policy='Explicit current primary request; personal asset lookup=billing; new procurement=recommendation; marketing=promotion; existing asset cost optimization=finops; general knowledge or unsupported intent=product fallback',
                    runtime=dict(model='qwen-plus', temperature=.1, max_output_tokens=64, retries=0, concurrency=4),
                    source_sha256={v:hashlib.sha256((PROJECT/f'source_{v}/agent/agents/orchestrator.py').read_bytes()).hexdigest() for v in ('baseline','working')},
                    metrics=['all scheduled case accuracy, route+FinOps flag', 'per class and per style accuracy', 'paired discordance and Wilson 95% intervals'],
                    repeat='Deterministic preselected 40 cases, 2 per class/style cell, repeated once in working version; separate stability result, no duplicate weighting in headline')
    dest=ROOT/'routing_contract_expanded_v1.json'
    if not dest.exists():
        dest.write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'cases':len(ROWS),'cases_sha256':contract['cases_sha256']},ensure_ascii=False))


if __name__=='__main__':
    main()
