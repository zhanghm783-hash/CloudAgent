# CloudAgent · 多 Agent 云服务智能客服

围绕云产品咨询、个人账单、采购推荐、推广营销与资源降本构建的全栈智能客服。LangGraph负责业务路由与状态接力，Milvus提供FAQ复用和文档检索，Neo4j补充产品属性关系，FastMCP连接订单、实例与监控工具。

**技术栈**：Python 3.12 · FastAPI · LangGraph · FastMCP · MySQL · Redis · Milvus · Neo4j · Vue3 · TypeScript · DashScope

## 功能

- **多Agent编排**：总控路由连接产品、账单、推荐、推广与降本五类业务；降本流程按“获取实例 → 分析监控”接力。
- **精确与语义缓存**：按用户或公共范围检索标准答案，结合COSINE方向修正、候选差距和业务条件过滤。
- **图向量检索**：向量搜索处理概念和规则文本，图查询提供实例参数、地域与规格关系。
- **业务工具**：使用MCP注册订单查询、实例查询、七天监控分析、商品目录与推广能力。
- **分层记忆**：Redis保存近期对话窗口，Milvus保存和检索长期偏好；服务层在执行前注入历史上下文。
- **Web交互**：Vue3聊天页面通过HTTP事件流接收分段文本。

## 评测结果

评测使用自建题集与本机HTTP测量。题目、标签、参数及逐题结果见[评测方法](docs/evaluation.md)和[结果索引](docs/results.md)。

| 指标 | 对照 | 改进 | 样本与口径 |
|---|---:|---:|---|
| 意图路由正确率 | 96.5%（193/200） | **99%（198/200）** | 五类业务各40题，检查节点与降本标记 |
| 可覆盖FAQ缓存命中率 | 25%（4/16） | **93.75%（15/16）** | 固定16条适用FAQ；另16条反例单列 |
| 本机平均首字响应 | 14.37 s | **9.77 ms** | 同修复版，无缓存与精确命中，每侧6次 |
| 题目证据完整命中率 | 88.75%（71/80） | **92.5%（74/80）** | 同80道可回答题，使用相同字符预算 |

完整32条缓存请求的总体命中为12.5% → 46.88%。检索另有12道知识库外诊断题。分组统计与失败题均随仓库保存。

```bash
python scripts/verify_results.py
```

上面的命令使用已保存的逐题记录，复算四项指标及源码、题集哈希。

## 架构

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

## 快速启动

1. 安装Python 3.12、Node.js 22与Docker Compose。
2. 创建虚拟环境，安装依赖。
3. 将`.env.example`复制为`.env`，填写`DASHSCOPE_API_KEY`。
4. 启动本地数据服务，导入六份文档、图谱和四条FAQ。
5. 启动API与前端。

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux: source .venv/bin/activate

python -m pip install -r requirements.txt
docker compose --env-file .env -f infra/compose.yml up -d
python scripts/prepare_data.py --mode app
python scripts/run_api.py
```

另开终端：

```bash
cd frontend
npm ci
npm run dev
```

前端访问`http://localhost:5173`，API文档访问`http://127.0.0.1:5000/docs`。完整配置见[运行说明](docs/setup.md)。

## 目录

```text
source_working/        当前后端、Agent、工具、记忆及模拟业务数据
source_baseline/       路由与缓存的对照源码快照
frontend/              Vue3应用与依赖锁文件
scripts/               启动、数据准备、评测入口与离线复算
evaluation/            题集、口径、执行脚本、原始记录和汇总
evaluation/runs/       逐题测量记录
docs/                  架构、运行、评测方法与版本说明
infra/                 本地数据服务配置
extras/deep_research/  独立研究应用源码
NOTICE.md              工程来源与依赖说明
```

## 重新执行评测

```bash
python scripts/prepare_data.py --mode evaluation
python scripts/evaluate.py routing --variant baseline
python scripts/evaluate.py routing --variant working
python scripts/evaluate.py cache
python scripts/evaluate.py retrieval
```

模型调用使用根目录`.env`中的配置，新记录写入`evaluation/local_runs/`。[评测方法](docs/evaluation.md)包含延迟对照的双终端步骤、预算和数据解释。

## 文档

- [运行与数据初始化](docs/setup.md)
- [多Agent与工具架构](docs/architecture.md)
- [四项评测的定义和复现](docs/evaluation.md)
- [结果与原始文件索引](docs/results.md)
- [优化过程与失败案例](docs/case-study.md)

工程来源见[NOTICE](NOTICE.md)。
