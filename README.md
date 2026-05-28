# API Relay Station (API 中转站)

一个基于 Python FastAPI 的 AI API 中转站，支持包月制 + 按量计费双模式。

## 功能

- 🔑 统一 API Key，调用所有主流 AI 模型
- 📦 包月制：¥1-¥99/月，不限调用次数
- ⚡ 按量计费：充值后按 token 扣费
- 🤖 已接入：MiniMax / DeepSeek / Qwen / OpenAI
- 🔐 用户管理：Key 生成 / 用量监控 / 套餐管理
- 📊 管理后台：用户管理 / 用量统计 / 定价配置

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env 填入上游 API Key

# 3. 启动服务
python run.py
```

## 技术栈

- Python 3.11+
- FastAPI
- SQLite
- httpx (异步上游转发)

## 文档

详见 `app/templates/docs.html`
