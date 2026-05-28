#!/usr/bin/env python3
"""台账输出模板 — 固定格式，数字红色 ANSI [31m"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

R = "\033[31m"  # 红色
N = "\033[0m"   # 重置

def board(todo, doing, done, todo_desc, doing_desc, done_desc):
    """输出标准台账格式"""
    print(f"待办:   {R}{todo}{N} 项  —  {todo_desc}")
    print(f"执行中: {R}{doing}{N} 项  —  {doing_desc}")
    print(f"已完成: {R}{done}{N} 项  —  {done_desc}")

if __name__ == "__main__":
    board(3, 5, 14,
        "定价策略 / 买服务器 / 部署",
        "闲鱼 / QQ群 / 知乎 / GitHub / B站 同步推进",
        "市场调研4 + 代码开发7 + 数据产出3 + 工具链1")
