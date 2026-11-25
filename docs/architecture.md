# 多Agent与工具架构

```mermaid
flowchart TB
    UI["Vue3 聊天界面"] --> API["FastAPI 服务网关"]
    API --> CACHE["L1 / L2 语义缓存<br/>命中直接返回"]
    CACHE -->|未命中| MEMORY["短期对话 / 长期偏好"]
    MEMORY --> ORCH["Orchestrator 总控路由"]

    subgraph PRODUCT["产品知识服务"]
        direction TB
        P["产品咨询智能体"] -->|知识检索| PK["文档与图谱检索"]
    end
    subgraph BILLING["账单降本服务"]
        direction TB
        B["账单资产智能体"] -->|降本任务| F["成本分析智能体"]
    end
    subgraph RECOMMEND["采购推荐服务"]
        direction TB
        R["采购推荐智能体"] -->|选型工具| RK["商品与选型工具"]
    end
    subgraph PROMOTION["营销推广服务"]
        direction TB
        M["推广营销智能体"] -->|推广工具| MK["活动与推广工具"]
    end

    ORCH --> PRODUCT
    ORCH --> BILLING
    ORCH --> RECOMMEND
    ORCH --> PROMOTION
    PRODUCT --> ANSWER["答案汇总"]
    BILLING --> ANSWER
    RECOMMEND --> ANSWER
    PROMOTION --> ANSWER
    ANSWER --> SSE["SSE 分段响应"]
    SSE --> VIEW["Vue3 展示结果"]

    classDef entry fill:#eff6ff,stroke:#93c5fd,color:#1e3a8a
    classDef agent fill:#eef2ff,stroke:#a5b4fc,color:#312e81
    classDef tool fill:#f0fdfa,stroke:#99d5cc,color:#134e4a
    class UI,API,CACHE,MEMORY,ORCH,ANSWER,SSE,VIEW entry
    class P,B,F,R,M agent
    class PK,RK,MK tool
    style PRODUCT fill:#f8fafc,stroke:#dbe3ed
    style BILLING fill:#f8fafc,stroke:#dbe3ed
    style RECOMMEND fill:#f8fafc,stroke:#dbe3ed
    style PROMOTION fill:#f8fafc,stroke:#dbe3ed
```

## 状态图

`AgentGraphManager`构建6个节点：总控，以及产品、账单、采购推荐、推广、成本优化5个业务专家。

总控决定基础分支；账单节点完成后，根据降本标记选择继续成本分析或结束。状态携带消息、用户、会话、记忆与流程元数据。消息采用追加合并，业务节点返回新增消息。

| 需求 | 路由目标 | 事实来源 |
|---|---|---|
| 概念、政策与操作说明 | 产品咨询 | Milvus文档与Neo4j |
| 本人订单、实例状态 | 账单查询 | MCP业务查询 |
| 新业务采购、预算选型 | 推荐 | 商品目录与文档 |
| 分享、返佣、宣传物料 | 推广 | 活动物料与海报工具 |
| 现有资源浪费与降配 | 账单 → 成本分析 | 实例列表与监控聚合 |

## 缓存

查询顺序为用户精确条目、公共精确条目、业务条件门控和语义候选。COSINE按相似度解释，转换距离后使用0.35上限；前两名相似度差要求至少0.10。包含特殊条件或个人动作的语义请求进入后续工作流。

缓存条目包括问题、标准化问题、答案、范围、归属用户、启用状态和1536维向量。四条FAQ由预加载脚本维护。

## 知识检索

向量工具返回Top3文档块，适合语义问法与连续规则文本。图工具根据schema生成Cypher，查询结构化节点和关系；异常分支使用关键词兜底。

产品专家可选择一路或组合两路。固定评测对每道题执行两路，并按预定字符预算检查证据。评测脚本记录真实查询与返回行。

## 工具与业务数据

FastMCP使用stdio服务配置。专家按工具名称筛选能力，账单专家使用订单与实例查询，成本专家使用实例与监控分析。

工具调用拦截器从执行上下文取用户身份并覆盖模型参数。订单与实例SQL按归属过滤；监控工具先核对实例归属，再聚合CPU、内存与网络数据。Web演示入口通过请求体提供用户标识。

## 记忆与正文传输

Redis以用户和会话组成键，值为JSON消息数组，默认TTL1800秒；超过10条消息时保留最近6条非系统消息。Milvus按用户存储并检索长期偏好，抽取器提供结构化偏好提取与文本去重。

Web服务在缓存未命中后加载历史上下文，图执行完成后保存本轮对话，再将最终答案按每段5字符、20毫秒间隔发送。前端使用fetch读取事件流、保留半行缓冲并累加正文。

## 代码入口

| 模块 | 路径 |
|---|---|
| HTTP服务 | `source_working/app/app_main.py` |
| 聊天服务 | `source_working/app/service/chat_service.py` |
| 缓存 | `source_working/app/infra/cache.py` |
| 状态图 | `source_working/agent/core/workflow/graph_manager.py` |
| 路由 | `source_working/agent/agents/orchestrator.py` |
| MCP工具 | `source_working/agent/mcp_servers/cloud_platform_server.py` |
| 记忆 | `source_working/agent/core/memory/` |
| 前端 | `frontend/src/App.vue` |
