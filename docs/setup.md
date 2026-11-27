# 运行与数据初始化

## 环境

Python使用3.12，前端使用Node.js 22。`requirements.txt`固定直接运行依赖，`requirements-lock.txt`保存测量环境的完整Python包版本。

```bash
python -m venv .venv
python -m pip install -r requirements.txt
```

Windows激活：`.venv\Scripts\Activate.ps1`；macOS/Linux激活：`source .venv/bin/activate`。

将仓库根目录`.env.example`复制为`.env`。填写DashScope密钥，服务地址沿用模板中的本地端口。前端API地址通过`frontend/.env.example`中的`VITE_API_BASE_URL`设置，默认`http://127.0.0.1:5000`。

## 数据服务

```bash
docker compose --env-file .env -f infra/compose.yml up -d
docker compose --env-file .env -f infra/compose.yml ps
```

| 服务 | 本机端口 | 数据 |
|---|---|---|
| MySQL | 3307 | 演示订单、实例和按当前日期生成的七天监控 |
| Redis | 16379 | 会话近期消息 |
| Milvus | 19530 | 文档、FAQ和长期偏好向量 |
| Neo4j | 17687 / 17474 | 图查询 / Browser |

Compose中的MySQL首次启动会执行`source_working/agent/database/init_mock_data.sql`。演示用户为`user_1001`与`user_1002`。

Milvus包含etcd与MinIO配套服务，配置参考[官方standalone部署文件](https://raw.githubusercontent.com/milvus-io/milvus/v2.6.5/deployments/docker/standalone/docker-compose.yml)。Neo4j启动时加载APOC。

MinIO使用`milvusdb/minio:RELEASE.2024-12-18T13-15-44Z`，镜像地址采用[Milvus当前官方部署配置](https://github.com/milvus-io/milvus/blob/master/deployments/docker/standalone/docker-compose.yml)。

## 文档、图谱与FAQ

```bash
python scripts/prepare_data.py --mode app
```

脚本对六份Markdown做500字符、50字符重叠切分，调用`text-embedding-v2`写入文档集合；导入三份已有图谱JSON；写入四条预置问答。新建图谱由188个节点与230条关系组成，文档为41块。

已有文档集合与图数据保留，四条预置FAQ按问题和范围更新。操作后的计数写入`evaluation/local_knowledge/app.json`。

应用集合：`cloud_product_docs`和`qa_semantic_cache`。评测集合：`cloudagent_eval_docs_20261124`和`cloudagent_eval_cache_20261124`。

## API与前端

```bash
python scripts/run_api.py --host 127.0.0.1 --port 5000
```

启动入口统一加载根目录配置，设置后端导入路径与MCP子进程工作目录。另开终端进入`frontend`，执行`npm ci`和`npm run dev`。

聊天请求示例：

```json
{
  "query": "VPC专有网络怎么计费？",
  "user_id": "user_1001",
  "session_id": "demo-session"
}
```

Vue页面使用演示用户`user_1001`。API响应以`content`发送分段正文，以`done`表示完成。

聊天记录按会话保存在当前浏览器的`localStorage`中，支持切换与刷新后恢复；再次访问时使用同一浏览器和页面地址。回复期间可以切换会话，内容继续写回原会话，完成后可发送下一条消息。清除该站点的浏览器数据会移除本地记录。

## 常用检查

- `python scripts/verify_results.py`：离线复算已归档结果。
- `npm run build`：前端类型与构建检查。
- `docker compose --env-file .env -f infra/compose.yml logs neo4j`：查看图服务启动与APOC状态。
- `docker compose --env-file .env -f infra/compose.yml stop`：停止本地服务，保留数据卷。

## 独立研究应用

`extras/deep_research/`拥有自己的Python依赖、配置与前端。按该目录的`.env.example`配置后，从其独立入口启动。CloudAgent评测使用主工程中的文档、Agent与工具。
