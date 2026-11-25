"""Render the reviewed complete result, never publish a partial score as final."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
PROJECT=ROOT.parent


def pct(x):return f'{100*x:.2f}'.rstrip('0').rstrip('.')+'%'


def link(label,path):return f'[{label}]({path.resolve().as_posix()})'


def main():
    s=json.loads((ROOT/'expanded_verified_summary.json').read_text(encoding='utf-8'))
    route=s['routing'];retr=s['retrieval']
    assert retr['executed']==92 and retr['answerable_executed']==80
    rp=ROOT/retr['raw']
    env=json.loads((rp.parent/'summary.json').read_text(encoding='utf-8'))
    assert env['errors']==0 and env['environment_counts_unchanged']
    before=route['baseline'];after=route['working']
    vec=retr['by_arm']['vector'];hyb=retr['by_arm']['hybrid']
    case_data=json.loads((ROOT/'retrieval_cases_expanded_v1.json').read_text(encoding='utf-8'))
    cross=sum(len(c['sources'])>1 for c in case_data['answerable'])
    all_rows=[json.loads(x) for x in rp.read_text(encoding='utf-8').splitlines()]
    answerable=[r for r in all_rows if r['answerable']]
    diagnostics=[r for r in all_rows if not r['answerable']]
    graph_fail=sum(any(c.get('error_type') for c in r.get('graph_raw',[])) or len(r.get('graph_raw',[]))>1 for r in answerable)
    graph_empty=sum(not any(c.get('rows') for c in r.get('graph_raw',[])) for r in answerable)
    auxiliary=dict(answerable_graph_query_error_or_fallback=graph_fail,answerable_no_graph_rows=graph_empty,
                   unknown_questions=len(diagnostics),unknown_vector_nonempty=sum(bool(r.get('vector_tool_output')) and not r.get('vector_tool_output','').startswith('未在文档中') for r in diagnostics),
                   cross_document_questions=cross)
    (ROOT/'expanded_operational_diagnostics.json').write_text(json.dumps(auxiliary,ensure_ascii=False,indent=2),encoding='utf-8')
    route_cost=sum(json.loads(p.read_text(encoding='utf-8'))['conservative_estimated_rmb'] for p in (ROOT/'runs').glob('routing_expanded_*/summary.json'))
    excluded_cost=sum(json.loads(p.read_text(encoding='utf-8'))['estimated_rmb'] for p in (ROOT/'runs').glob('retrieval_expanded_202*/excluded_run_note.json'))
    fee=dict(routing=route_cost,excluded_capped_run=excluded_cost,complete_uncapped_retrieval=env['conservative_estimated_rmb'],recorded_round_total=route_cost+excluded_cost+env['conservative_estimated_rmb'],scope='Recorded model token usage estimates; embedding and in-flight aborted requests not fully itemized; actual provider bill governs')
    (ROOT/'expanded_cost_record.json').write_text(json.dumps(fee,ensure_ascii=False,indent=2),encoding='utf-8')
    lines=['# CloudAgent 扩量评测结果','',
           '日期：2026-11-24。路由新增200题；检索新增80道可回答题和12道知识库外诊断题。题集、标签、原版和改进版源码均在本轮调用前冻结，最终采用完整题集。','',
           '| 指标 | 同题原版／向量检索 | 同题改进版／混合检索 | 范围 |',
           '|---|---|---|---|',
           f'| 路由正确率 | {before["correct"]}/200，{pct(before["rate"])} | **{after["correct"]}/200，{pct(after["rate"])}** | 五类业务各40题，判定节点和FinOps标记 |',
           f'| 固定证据完整命中率 | {vec["complete"]}/80，{pct(vec["rate"])} | **{hyb["complete"]}/80，{pct(hyb["rate"])}** | 同80题、相同字符预算，缺少任一要求的事实即不完整 |','',
           '本次结果比此前30题路由、16题检索覆盖更广；仍然是自建模拟评测，尚无真实企业工单、生产问题分布或外部人工盲标。不能写成“线上准确率”或“企业场景保证”。旧的小样本结果保留为历史诊断，当前汇总优先采用扩量结果。','',
           '## 路由','',
           '| 业务类型 | 原版正确数 | 改进版正确数 |','|---|---|---|']
    names={'product_agent':'产品与通用政策','billing_agent':'个人账单与资源查询','recommendation_agent':'新采购与选型','promotion_agent':'推广与返佣','finops':'现有资源降本'}
    for label in ('product_agent','billing_agent','recommendation_agent','promotion_agent','finops'):
        lines.append(f'| {names[label]} | {before["by_class"][label]["correct"]}/40 | {after["by_class"][label]["correct"]}/40 |')
    lines+=['','200题包含直接提问、口语表达、业务边界、带记忆的省略问法各50题；50道记忆题直接提供编写好的背景摘要，未测试从真实聊天自动生成记忆的质量。五类等权，尚未用企业流量分布加权。','',
            f'同题配对：修正{route["paired"]["corrected"]}题、退步{route["paired"]["regressed"]}题，其余{route["paired"]["unchanged"]}题结果一致。改进版剩余错误如下：','']
    for r in route['errors']['working']:
        lines.append(f'- **{r["id"]}**：{r["query"]}'+(f' 背景：{r["memory_context"]}' if r['memory_context'] else '')+' 实际走到Billing节点，但未开启FinOps标记，按冻结标准判错。')
    lines+=['',f'预先从每个类别／表达分层抽2题，共40题做一次改进版重复调用：正确{route["repeat"]["correct"]}/40，与首次决策一致{route["repeat"]["decision_agreement"]}/40。复测题单独统计，不再加入200题分母，也不能解释为所有场景都稳定。','',
            '本题集由了解项目与改动的AI编制，并非企业问题的随机独立抽样；结果不用于宣称生产总体准确率或统计显著提升。','',
            '## 检索','',
            f'80道可回答题覆盖六份文档、60组来源事实，其中{cross}题涉及多份文档；部分题共用事实，不能把题数视为80份独立知识。题目按规格、政策、网络、数据库、故障排查、支持及多事实组合分组。下表“多事实组合”包含同文档对比与真正跨文档问题。','',
            '| 题型 | 题数 | 向量完整命中 | 混合完整命中 |','|---|---|---|---|']
    cn={'specification':'规格与限制','policy':'计费退款政策','network':'网络与安全','database':'数据库','troubleshooting':'故障排查','support':'客服与运维','cross_document':'多事实组合'}
    for cat in cn:
        v=vec['by_category'].get(cat)
        h=hyb['by_category'].get(cat)
        if v:lines.append(f'| {cn[cat]} | {v["n"]} | {v["complete"]}/{v["n"]} | {h["complete"]}/{h["n"]} |')
    lines+=['',f'同题配对：混合检索补齐{retr["paired"]["corrected"]}题，丢失原向量已完整命中的{retr["paired"]["regressed"]}题。80道可回答题中，{graph_fail}题出现图查询异常或进入兜底，{graph_empty}题没有真实图记录返回。是否最终命中仍按预算内的实际证据判定，调用图工具本身不算命中。','',
            '向量侧使用原工具Top3，截取前3000字符；混合侧采用同次向量前1500字符，加原图工具实际查询和数据库记录的前1500字符。沿用首轮方法，未新增融合、重排或自动选择策略。图查询、报错及冗余数据也会占据图侧预算，因此这组结果检验的是当前固定组合，不能外推所有Hybrid RAG设计。原Agent是否自主选择两个工具、最终回答是否正确，均不在此项范围。','',
            '完整命中按事先冻结的来源证据锚点核对；规格类另支持预先声明的实体／属性等价。实际返回值必须完整出现在上下文预算内，只在Cypher或模型总结中出现不算证据。没有使用模型自动判分。该指标更接近固定证据覆盖，不能直接称为完整的语义回答准确率；其他等价表述不自动补分。逐题缺失项均可查。','',
            f'另外12题明确不在该静态知识库范围，如个人订单状态、实时库存、实时价格及未收录产品政策。{auxiliary["unknown_vector_nonempty"]}/12仍返回了文档片段；“有检索结果”因此不能当作“问题可回答”。工具层没有据此实现拒答，本次未生成最终回答，不报拒答准确率。12题未加入80题命中率的分母，也没有当成正确拒答加分。','',
            '## 实验记录与保留范围','',
            '首次扩量检索脚本额外设置512输出token上限，造成部分Cypher在生成完成前被截断。该批22题已停止并标记不用于主结果，原始输出与费用保留；取消额外上限，恢复原模型默认值后，按完全相同的冻结题集整组重跑。没有修改业务源码、题目、标签或筛掉错误题。两次结果不拼接。','',
            '无额外输出上限的完整评测在68题触及脚本内部单段费用上限，随后仅续跑尚未执行的24题。前68题未重跑，合并记录具有92个唯一题号；这属于同一冻结题集的分段执行，不是挑选不同轮次的较好输出。','',
            '原41条文档块及隔离图谱188节点、230关系在前后计数一致；原57个基线文件哈希一致。只复测路由与检索，缓存和首字延迟沿用先前测量，不声称其样本量也已扩大。实现、执行及证据核对均由AI承担，未新增本人独立练习或知识通关记录。','',
            f'本轮已归集模型token用量估算合计约{fee["recorded_round_total"]:.2f}元，包含被排除的截断批次。费用记录分别保留于三次路由汇总、被排除批次说明和最终检索汇总；向量调用及停止时可能在途的调用未逐笔归账，实际金额以百炼账单为准。此前2元暂停线继续有效。','',
            '## 数据入口','',
            '- '+link('完整复算汇总',ROOT/'expanded_verified_summary.json'),
            '- '+link('200题路由题集',ROOT/'routing_cases_expanded_v1.json')+'、'+link('冻结口径与源码哈希',ROOT/'routing_contract_expanded_v1.json'),
            '- '+link('原版逐题路由',ROOT/before['raw'])+'、'+link('改进版逐题路由',ROOT/after['raw']),
            '- '+link('80题检索与12题诊断、60组事实标准',ROOT/'retrieval_cases_expanded_v1.json')+'、'+link('冻结检索口径',ROOT/'retrieval_contract_expanded_v1.json'),
            '- '+link('最终实际检索输出',rp)+'、'+link('逐题证据核对',ROOT/'expanded_retrieval_evidence_audit.json'),
            '- '+link('脚本修正说明',ROOT/'retrieval_runtime_revision_v2.json')+'、'+link('本地复算脚本',ROOT/'audit_expanded.py'),'',
            '## 简历采用范围','',
            f'> 梳理通用政策、个人账单、采购推广与成本优化的路由边界，在200条自建测试请求上将路由准确率由{pct(before["rate"])}提升至{pct(after["rate"])}，覆盖五类业务及带记忆的省略问法。','',
            '路由表述可以采用，但保留“自建测试”条件。混合检索是否保留提升数字，以本次扩量结果为准；此前16/16不再作为当前主指标，不将两轮题集的前后值拼接。']
    if hyb['complete']>vec['complete']:
        lines+=['',f'> 基于Milvus与Neo4j构建混合检索，在80道自建文档测试题上，将固定证据完整命中率由{pct(vec["rate"])}提升至{pct(hyb["rate"])}。','',
                '这条衡量固定证据完整命中，保留80题和自建测试条件；不将其改称最终回答准确率。']
    else:
        lines+=['','当前扩量对照不支持混合检索整体提升的数字主张，简历先描述实现与适用范围。']
    path=PROJECT/'扩量评测结果_20261124.md'
    path.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(path)


if __name__=='__main__':main()
