# -*- coding: utf-8 -*-
\"\"\"上游路由配置 — 国内模型直连\"\"\"

# 格式: \"模型ID\": (\"供应商\", \"上游端点\", \"API类型\")
# 次数包可用: 对话模型 | 仅按量: 长文本/推理模型

ROUTES = {
    # ═══ MiniMax / SenseNova ═══
    \"sensenova-u1-fast\": {
        \"provider\": \"minimax\",
        \"base_url\": \"https://token.sensenova.cn/v1\",
        \"type\": \"chat\",
        \"package_eligible\": True,
    },
    \"deepseek-chat\": {
        \"provider\": \"minimax\",
        \"base_url\": \"https://token.sensenova.cn/v1\",
        \"type\": \"chat\",
        \"package_eligible\": True,
    },

    # ═══ DeepSeek 直连 ═══
    \"deepseek-v4-flash\": {
        \"provider\": \"deepseek\",
        \"base_url\": \"https://api.deepseek.com/v1\",
        \"type\": \"chat\",
        \"package_eligible\": True,
    },
    \"deepseek-v4-pro\": {
        \"provider\": \"deepseek\",
        \"base_url\": \"https://api.deepseek.com/v1\",
        \"type\": \"chat\",
        \"package_eligible\": False,
    },
    \"deepseek-reasoner\": {
        \"provider\": \"deepseek\",
        \"base_url\": \"https://api.deepseek.com/v1\",
        \"type\": \"chat\",
        \"package_eligible\": False,
    },

    # ═══ 通义千问 ═══
    \"qwen-turbo\": {
        \"provider\": \"qwen\",
        \"base_url\": \"https://dashscope.aliyuncs.com/compatible-mode/v1\",
        \"type\": \"chat\",
        \"package_eligible\": True,
    },
    \"qwen-plus\": {
        \"provider\": \"qwen\",
        \"base_url\": \"https://dashscope.aliyuncs.com/compatible-mode/v1\",
        \"type\": \"chat\",
        \"package_eligible\": True,
    },
    \"qwen-max\": {
        \"provider\": \"qwen\",
        \"base_url\": \"https://dashscope.aliyuncs.com/compatible-mode/v1\",
        \"type\": \"chat\",
        \"package_eligible\": False,
    },

    # ═══ Kimi ═══
    \"kimi-k2\": {
        \"provider\": \"kimi\",
        \"base_url\": \"https://api.moonshot.cn/v1\",
        \"type\": \"chat\",
        \"package_eligible\": False,
    },

    # ═══ 混元 ═══
    \"hunyuan-turbo\": {
        \"provider\": \"hunyuan\",
        \"base_url\": \"https://api.hunyuan.cloud.tencent.com/v1\",
        \"type\": \"chat\",
        \"package_eligible\": True,
    },
    \"hunyuan-pro\": {
        \"provider\": \"hunyuan\",
        \"base_url\": \"https://api.hunyuan.cloud.tencent.com/v1\",
        \"type\": \"chat\",
        \"package_eligible\": False,
    },

    # ═══ 文心 ═══
    \"ernie-speed\": {
        \"provider\": \"baidu\",
        \"base_url\": \"https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop/chat\",
        \"type\": \"chat\",
        \"package_eligible\": True,
    },
    \"ernie-4.0-turbo\": {
        \"provider\": \"baidu\",
        \"base_url\": \"https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop/chat\",
        \"type\": \"chat\",
        \"package_eligible\": False,
    },

    # ═══ 豆包 ═══
    \"doubao-lite\": {
        \"provider\": \"doubao\",
        \"base_url\": \"https://ark.cn-beijing.volces.com/api/v3\",
        \"type\": \"chat\",
        \"package_eligible\": True,
    },
    \"doubao-pro\": {
        \"provider\": \"doubao\",
        \"base_url\": \"https://ark.cn-beijing.volces.com/api/v3\",
        \"type\": \"chat\",
        \"package_eligible\": True,
    },
}

def get_route(model_id: str) -> dict:
    if model_id not in ROUTES:
        raise ValueError(f\"不支持的模型: {model_id}\")
    return ROUTES[model_id]

def list_models(package_only: bool = False) -> list:
    \"\"\"列出模型，可选仅次数包可用\"\"\"
    if package_only:
        return [m for m, r in ROUTES.items() if r.get(\"package_eligible\")]
    return list(ROUTES.keys())
