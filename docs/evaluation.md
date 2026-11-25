# 四项评测方法

## 运行入口

```bash
# Python标准库即可运行的历史结果复算
python scripts/verify_results.py

# 使用模型和本地数据库重新测量
python scripts/prepare_data.py --mode evaluation
python scripts/evaluate.py routing --variant baseline
python scripts/evaluate.py routing --variant working
python scripts/evaluate.py cache
python scripts/evaluate.py retrieval
```

历史记录位于`evaluation/runs/`，新调用位于`evaluation/local_runs/`。根目录`.env`提供模型与数据库配置。每个执行脚本保存逐题输出、用量和汇总；脚本中的预算检查按批次执行。

## 1. 路由

**题集**：`routing_cases_expanded_v1.json`。共200题，5类业务×4种表达×10题。每类40题；直接、口语、边界、记忆省略各50题。

**标签**：目标节点与降本流程标记。记忆题直接提供背景摘要。原版与改进版使用同题、同标签。

```text
正确 = 实际节点符合标签 AND 实际降本标记符合标签
正确率 = 正确题数 / 200
```

运行模型`qwen-plus`，温度0.1，输出上限64，重试0，并发4。原版193题正确，改进版198题正确；配对修正6题、退步1题。预选40题另作一次重复调用，首次与重复决策一致40题。

## 2. 缓存

**内容**：四条原始预置QA。**题集**：最终v3共32条，包含4条原问、12条新改写、16条反例。`expected_cache_index`在执行前确定。

两版共享同一次实际Embedding，各自执行真实Milvus查询。返回条目的问题映射到冻结缓存ID，再判断是否匹配适用答案。

```text
可覆盖FAQ命中率 = 正确命中的适用FAQ / 16
全部请求命中率 = 全部缓存命中 / 32
错误命中 = 不适用请求被复用，或复用到错误条目
```

原版FAQ4/16，改进版15/16；总体4/32与15/32。16条反例两版均未错误复用。J014漏命中仍计入FAQ分母。

FAQ展示口径在查看结果后选定，全部请求命中率同步报告。开发题集与独立验证题集分别保存。

## 3. 首字延迟

**两个问题**：退款规则、VPC计费。每题3轮；每轮在关闭缓存和精确命中两条路径间随机排列，因此每侧6次、总12次。

计时从客户端发出本机HTTP请求前开始，到解析到首个非空`content`事件结束。两侧使用修复版、空记忆、相同服务端处理器；Agent模型输出上限800、重试0。

```bash
# 终端一：评测服务
python scripts/evaluate.py latency-server --port 15002

# 终端二：客户端顺序对照
python scripts/evaluate.py latency --port 15002
```

无缓存均值14368.5947ms，精确命中均值9.7698ms。计时对象是本机HTTP首正文；正文分段发生在完整图调用完成之后。

## 4. 证据完整命中

**语料**：六份文档、41块；图谱188节点、230关系。**题集**：80道可回答题、60组来源事实；26道多事实题中11道涉及多份文档；另12道知识库外诊断。

| 路径 | 上下文预算 |
|---|---|
| 纯向量 | 同次Top3工具结果前3000字符 |
| 混合 | 向量前1500字符＋图查询与真实返回记录前1500字符 |

每道题预先列出必需事实。预算内全部事实有证据记1，缺任意一项记0。原文锚点先去空白和Markdown标记；已声明的结构化等价按实体、属性和返回值核对。查询文本与模型总结单独出现的数值不作为数据库证据。

纯向量71/80，混合74/80；补齐3题、反向退步0题。12道知识库外题单列为诊断。当前结果衡量固定证据覆盖，最终回答和拒答按独立协议评估。

## 文件组织

- `*_cases_*.json`：题目、标签与标准事实。
- `*_contract_*.json`：样本、预算、运行参数与SHA-256。
- `runs/*/raw.jsonl`：逐题实际结果和上下文。
- `expanded_retrieval_evidence_audit.json`：逐事实核对。
- `expanded_verified_summary.json`：路由与检索扩量汇总。
- `improvement_verified_summary.json`：FAQ条件口径与历史改进汇总。
- `scripts/verify_results.py`：当前四项指标的离线复算入口。

## 结果保存与续跑

新执行保留独立时间戳目录。比较前后版本时固定同题、同标签、同一分母与相同上下文预算；把题目级错误、请求错误与未完成记录分开计数。记录模型名称、温度、用量、服务配置和代码哈希，再从逐题结果生成汇总。

检索脚本达到分段预算后，可从原目录继续未完成题目：

```bash
python evaluation/run_expanded_retrieval.py --resume evaluation/local_runs/<运行目录>
```
