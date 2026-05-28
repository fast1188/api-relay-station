# -*- coding: utf-8 -*-
"""管理员路由 — 用户管理 + 充值审批 + 统计"""

from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from app.database import get_db, get_user_by_id, get_pending_recharges, approve_recharge, reject_recharge
from app.database import get_ip_reg_count, freeze_user_by_key
from app.auth_user import verify_token
from app.config_paygo import PACKAGES, PAYGO_TIERS
from app.config_payment import PAYMENT_MODE

router = APIRouter(prefix="/admin", tags=["管理"])

ADMIN_EMAILS = ["bwin36588@gmail.com"]  # 管理员邮箱白名单


def require_admin(request: Request):
    try:
        user_id = verify_token(request)
    except:
        return None

    with get_db() as db:
        user = get_user_by_id(db, user_id)
        if not user or user["email"] not in ADMIN_EMAILS:
            return None
        return dict(user)


# ═══════════════════════════════════════════════════
# 充值审批面板
# ═══════════════════════════════════════════════════

@router.get("/recharges", response_class=HTMLResponse)
async def admin_recharges(request: Request):
    admin = require_admin(request)
    if not admin:
        return RedirectResponse("/user/login")

    with get_db() as db:
        rows = get_pending_recharges(db)

    rows_html = ""
    for r in rows:
        status_badge = {"pending": "🟡 待审", "approved": "🟢 已通过", "rejected": "🔴 已拒"}.get(r["status"], r["status"])
        rows_html += f"""
        <tr>
          <td>{r['id']}</td>
          <td>{r['email']}</td>
          <td>{r['detail']}</td>
          <td>¥{r['amount']}</td>
          <td>{r['txn_ref']}</td>
          <td>{r['note'] or '—'}</td>
          <td>{status_badge}</td>
          <td>
            {'<button onclick="approve(' + str(r['id']) + ')" style="background:#52c41a;color:#fff;border:none;padding:4px 10px;border-radius:4px;cursor:pointer;margin-right:4px;">通过</button><button onclick="reject(' + str(r['id']) + ')" style="background:#ff4d4f;color:#fff;border:none;padding:4px 10px;border-radius:4px;cursor:pointer;">拒绝</button>' if r['status'] == 'pending' else '—'}
          </td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="UTF-8"><title>充值审批 - 管理后台</title>
<style>
  body {{ font-family: -apple-system, sans-serif; background:#f5f7fa; padding:24px; }}
  h2 {{ margin-bottom:20px; }}
  table {{ width:100%; border-collapse:collapse; background:#fff; border-radius:8px; overflow:hidden; }}
  th, td {{ padding:10px 14px; text-align:left; border-bottom:1px solid #f0f0f0; font-size:14px; }}
  th {{ background:#fafafa; font-weight:600; }}
  .back {{ color:#1677ff; text-decoration:none; font-size:14px; }}
</style></head>
<body>
<a href="/user/dashboard" class="back">← 返回控制台</a>
<h2>💰 充值审批（{PAYMENT_MODE} 模式）</h2>
<table><thead><tr><th>ID</th><th>用户</th><th>套餐</th><th>金额</th><th>参考号</th><th>备注</th><th>状态</th><th>操作</th></tr></thead>
<tbody>{rows_html}</tbody></table>
<script>
async function approve(id) {{
  if (!confirm('确认通过？')) return;
  const formData = new URLSearchParams(); formData.append('id', id);
  const r = await fetch('/admin/recharges/approve', {{ method:'POST', body:formData, credentials:'include' }});
  if ((await r.json()).ok) location.reload(); else alert('失败');
}}
async function reject(id) {{
  if (!confirm('确认拒绝？')) return;
  const formData = new URLSearchParams(); formData.append('id', id);
  const r = await fetch('/admin/recharges/reject', {{ method:'POST', body:formData, credentials:'include' }});
  if ((await r.json()).ok) location.reload(); else alert('失败');
}}
</script>
</body></html>"""
    return HTMLResponse(html)


@router.post("/recharges/approve")
async def admin_approve(request: Request, id: int = Form(...)):
    admin = require_admin(request)
    if not admin:
        return JSONResponse({"error": "无权限"}, status_code=403)

    with get_db() as db:
        ok = approve_recharge(db, id)
        if ok:
            return JSONResponse({"ok": True, "message": "已通过"})
        return JSONResponse({"error": "订单不存在或已处理"}, status_code=400)


@router.post("/recharges/reject")
async def admin_reject(request: Request, id: int = Form(...)):
    admin = require_admin(request)
    if not admin:
        return JSONResponse({"error": "无权限"}, status_code=403)

    with get_db() as db:
        reject_recharge(db, id)
        return JSONResponse({"ok": True, "message": "已拒绝"})


# ═══════════════════════════════════════════════════
# 用户列表
# ═══════════════════════════════════════════════════

@router.get("/users", response_class=HTMLResponse)
async def admin_users(request: Request):
    admin = require_admin(request)
    if not admin:
        return RedirectResponse("/user/login")

    with get_db() as db:
        users = db.execute("SELECT * FROM users ORDER BY created_at DESC LIMIT 100").fetchall()

    users_html = ""
    for u in users:
        users_html += f"""
        <tr>
          <td>{u['id']}</td>
          <td>{u['email']}</td>
          <td>{'✅' if u['email_verified'] else '❌'}</td>
          <td>{u['remaining_calls']}</td>
          <td>¥{u['paygo_balance']:.2f}</td>
          <td>{'🚫 封禁' if u['banned'] else '🧊 冻结' if u['frozen'] else '✅ 正常'}</td>
          <td>
            <button onclick="toggleBan({u['id']}, {1 if u['banned'] else 0})" style="background:{'#52c41a' if u['banned'] else '#ff4d4f'};color:#fff;border:none;padding:4px 10px;border-radius:4px;cursor:pointer;">{'解封' if u['banned'] else '封禁'}</button>
            <button onclick="unfreeze({u['id']})" style="background:#fa8c16;color:#fff;border:none;padding:4px 10px;border-radius:4px;cursor:pointer;margin-left:4px;">解冻</button>
          </td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="UTF-8"><title>用户管理 - 管理后台</title>
<style>
  body {{ font-family: -apple-system, sans-serif; background:#f5f7fa; padding:24px; }}
  table {{ width:100%; border-collapse:collapse; background:#fff; border-radius:8px; overflow:hidden; }}
  th, td {{ padding:10px 14px; text-align:left; border-bottom:1px solid #f0f0f0; font-size:14px; }}
  th {{ background:#fafafa; font-weight:600; }}
</style></head>
<body>
<a href="/admin/recharges" style="color:#1677ff;text-decoration:none;font-size:14px;">← 充值审批</a>
<h2>👥 用户管理</h2>
<table><thead><tr><th>ID</th><th>邮箱</th><th>验证</th><th>次数</th><th>余额</th><th>状态</th><th>操作</th></tr></thead>
<tbody>{users_html}</tbody></table>
<script>
async function toggleBan(id, banned) {{
  const formData = new URLSearchParams(); formData.append('id', id); formData.append('ban', banned ? '0' : '1');
  await fetch('/admin/users/toggle-ban', {{ method:'POST', body:formData, credentials:'include' }});
  location.reload();
}}
async function unfreeze(id) {{
  const formData = new URLSearchParams(); formData.append('id', id);
  await fetch('/admin/users/unfreeze', {{ method:'POST', body:formData, credentials:'include' }});
  location.reload();
}}
</script>
</body></html>"""
    return HTMLResponse(html)


@router.post("/users/toggle-ban")
async def admin_toggle_ban(request: Request, id: int = Form(...), ban: int = Form(...)):
    admin = require_admin(request)
    if not admin:
        return JSONResponse({"error": "无权限"}, status_code=403)

    with get_db() as db:
        db.execute("UPDATE users SET banned = ? WHERE id = ?", (ban, id))
        return JSONResponse({"ok": True})


@router.post("/users/unfreeze")
async def admin_unfreeze(request: Request, id: int = Form(...)):
    admin = require_admin(request)
    if not admin:
        return JSONResponse({"error": "无权限"}, status_code=403)

    with get_db() as db:
        db.execute("UPDATE users SET frozen = 0 WHERE id = ?", (id,))
        return JSONResponse({"ok": True})
