# -*- coding: utf-8 -*-
"""支付配置"""

# ══════════════════════════════════════════════════════════
# 支付模式（初期用 manual，放量后切 xorpay/payjs）
# ══════════════════════════════════════════════════════════

PAYMENT_MODE = "manual"   # manual | xorpay | payjs

# ── 手动模式（个人收款码）──
WECHAT_QR_URL = ""        # 微信收款码图片 URL
ALIPAY_QR_URL = ""        # 支付宝收款码图片 URL
PAYMENT_REMARK = "付款后请在下方填写交易单号（微信/支付宝账单里的商户单号后4位），管理员核对后到账"
ADMIN_CONTACT_QQ = ""     # 管理员联系QQ
AUTO_APPROVE_MINUTES = 0  # 自动到账等待分钟（0=纯人工）

# ── XorPay（后续升级）──
XORPAY_APP_ID = ""
XORPAY_APP_SECRET = ""

# ── PayJS（后续升级）──
PAYJS_MCH_ID = ""
PAYJS_KEY = ""

# ── 支付的合规文案 ──
REFUND_POLICY = "虚拟数字服务，一经充值概不退款，请确认后再付款。"
COMPLIANCE_TEXT = "本平台为个人运营，暂不支持发票，请谅解。"
