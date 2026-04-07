# 三国狼人杀 Web 版 (Werewolf Web Pro)

本项目是一个基于 AgentScope 和 FastAPI 的前后端分离游戏平台。采用工程化标准设计，旨在打造一个可高度扩展的多智能体博弈演示系统。

## 1. 架构设计

### 1.1 后端 (Python/FastAPI)
- **`app/core`**: 全局配置、模型客户端、AgentScope 核心逻辑适配。
- **`app/services`**: 游戏引擎逻辑，采用异步状态机管理游戏生命周期。
- **`app/api`**: 定义 WebSocket 终端和 REST 接口。
- **`app/schemas`**: Pydantic 数据模型，作为前后端协议的 Single Source of Truth。

### 1.2 前端 (Vue 3/Vite/TS)
- **`src/stores`**: Pinia 状态管理，负责 WebSocket 长连接与 UI 状态同步。
- **`src/components`**: 高内聚的武将卡片、对话流组件。
- **`src/theme`**: 自定义 Tailwind 配置，支持水墨/暗黑主题切换。

## 2. 关键工程化改进
- **本地化存储 (Local Persistence)**: 武将名册存储在 `backend/data/characters.json` 中，支持通过 Web 界面实时招募（新增）武将并立即参与对局。
- **UI/UX**: 纸色卷轴基调 + Noto Serif SC 正文与书法标题字，避免「通用 AI 控制台」观感；武将牌阵、沙场日志、侧栏板子摘要与当前阶段同屏可读。
- **解耦设计**: 游戏引擎通过 `emit_callback` 与 WebSocket 通信，完全不感知 Web 层，方便测试与迁移。
- **鲁棒性**: 后端包含自动剥离 LLM 冗余 Markdown 的解析逻辑，确保 DeepSeek 等模型在 Web 端的输出稳定性。

## 3. 快速启动

### 后端
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

**说明**：务必在 **`backend` 目录**下执行上述命令（否则会出现 `No module named 'app'`）。若日志里出现 `No supported WebSocket library detected`，请重新执行 `pip install -r requirements.txt`（需包含 `websockets` / `uvicorn[standard]`）。

**环境变量（可选）**：`GAME_MAX_LLM_CALLS` — 正整数时为本局默认模型调用上限（`budget` 终局）；`0` 或未设表示不限制。开局也可在界面填写上限覆盖。

### 前端
```bash
cd frontend
npm install
npm run dev
```

## 4. 文档

- [docs/README.md](docs/README.md)：操作说明、产品与技术的后续迭代计划索引。  
- [docs/功能任务书.md](docs/功能任务书.md)：阶段性玩法与交互需求（含暂停省 Token、投票与阶段机等规划）。
