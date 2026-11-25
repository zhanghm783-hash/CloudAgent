# 结果与文件索引

| 结果 | 原始文件 |
|---|---|
| 200题原版路由193题正确 | `evaluation/runs/routing_expanded_baseline_main_20261124_160942/raw.jsonl` |
| 200题改进路由198题正确 | `evaluation/runs/routing_expanded_working_main_20261124_160944/raw.jsonl` |
| 40题重复决策一致 | `evaluation/runs/routing_expanded_working_repeat_20261124_161104/raw.jsonl` |
| FAQ4/16 → 15/16 | `evaluation/runs/cache_validation_v3_20261124_150238/raw.jsonl` |
| HTTP每侧6次 | `evaluation/runs/latency_working_20261124_142333/raw.jsonl` |
| 检索71/80 → 74/80，另12题诊断 | `evaluation/runs/retrieval_expanded_uncapped_20261124_161941/raw.jsonl` |
| 检索逐事实判定 | `evaluation/expanded_retrieval_evidence_audit.json` |
| 四项离线复算 | `scripts/verify_results.py` |

## 路由分类

| 类型 | 原版 | 改进 |
|---|---:|---:|
| 产品政策 | 36/40 | 40/40 |
| 个人账单与资产 | 40/40 | 40/40 |
| 采购推荐 | 38/40 | 40/40 |
| 推广 | 40/40 | 40/40 |
| 现有资源降本 | 39/40 | 38/40 |

## 检索分类

| 类型 | 向量 | 混合 |
|---|---:|---:|
| 规格限制 | 15/17 | 17/17 |
| 计费退款 | 11/11 | 11/11 |
| 网络安全 | 9/9 | 9/9 |
| 数据库 | 6/6 | 6/6 |
| 故障排查 | 5/5 | 5/5 |
| 客服运维 | 5/6 | 5/6 |
| 多事实组合 | 20/26 | 21/26 |

两道改进版路由错误为X163、X198。六道混合检索证据不完整题为Q054、Q060、Q062、Q068、Q071、Q080。具体问题、所需事实与实际返回均可按题号定位。
