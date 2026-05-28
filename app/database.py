## ============================================================
## database.py — 数据库模型（含包月 + 按量双模式）
## ============================================================

from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/relay.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


# ══════════════════════════════════════════════
# 包月制用户表
# ══════════════════════════════════════════════
class SubUser(Base):
    """包月制用户 — 按月付费，有限额"""
    __tablename__ = "sub_users"
    id = Column(Integer, primary_key=True)
    api_key = Column(String(64), unique=True, index=True, nullable=False)
    name = Column(String(64), default="")
    tier = Column(String(16), default="basic")       # trial/basic/standard/pro/ultimate
    qps = Column(Integer, default=2)
    daily_tokens = Column(Integer, default=500000)
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)       # 套餐到期时间
    total_spent = Column(Float, default=0.0)           # 累计消费（¥）

# ══════════════════════════════════════════════
# 按量计费用户表
# ══════════════════════════════════════════════
class PayGoUser(Base):
    """按量计费用户 — 预充值，按量扣费"""
    __tablename__ = "paygo_users"
    id = Column(Integer, primary_key=True)
    api_key = Column(String(64), unique=True, index=True, nullable=False)
    name = Column(String(64), default="")
    balance = Column(Float, default=0.0)               # 账户余额（¥）
    total_recharged = Column(Float, default=0.0)       # 累计充值（¥）
    total_spent = Column(Float, default=0.0)           # 累计消费（¥）
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)

# ══════════════════════════════════════════════
# 充值记录表（按量计费用户）
# ══════════════════════════════════════════════
class RechargeLog(Base):
    """充值记录"""
    __tablename__ = "recharge_logs"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, index=True)
    api_key = Column(String(64), index=True)
    amount = Column(Float, default=0.0)                # 充值金额
    bonus = Column(Float, default=0.0)                 # 赠送金额
    method = Column(String(32), default="manual")      # 充值方式
    created_at = Column(DateTime, default=datetime.utcnow)

# ══════════════════════════════════════════════
# 用量日志（通用，包月和按量共用）
# ══════════════════════════════════════════════
class UsageLog(Base):
    """API 调用日志"""
    __tablename__ = "usage_logs"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, index=True)
    billing_type = Column(String(8), default="sub")    # "sub"=包月  "paygo"=按量
    api_key = Column(String(64), index=True)
    model = Column(String(64))
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    cost = Column(Float, default=0.0)                  # 扣费金额（仅按量计费模式）
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db():
    """初始化数据库，创建所有表"""
    Base.metadata.create_all(bind=engine)

def get_db():
    """获取数据库会话（FastAPI 依赖注入用）"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ══════════════════════════════════════════════
# 注册用户表（邮箱+密码自注册）
# ══════════════════════════════════════════════
class RegisteredUser(Base):
    """自注册用户 — 邮箱+密码登录"""
    __tablename__ = "registered_users"
    id = Column(Integer, primary_key=True)
    email = Column(String(128), unique=True, index=True, nullable=False)
    username = Column(String(64), default="")
    password_hash = Column(String(256), nullable=False)
    api_key = Column(String(64), unique=True, index=True, nullable=False)
    balance = Column(Float, default=0.0)
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
        last_login_at = Column(DateTime, nullable=True)
    referral_code = Column(String(32), unique=True, index=True, nullable=True)  # 邀请码
    referred_by = Column(String(32), nullable=True)  # 谁邀请的（存邀请码）
    referral_earnings = Column(Float, default=0.0)   # 邀请累计收益


# ══════════════════════════════════════════════
# 邀请记录表
# ══════════════════════════════════════════════
class ReferralLog(Base):
    """邀请记录"""
    __tablename__ = "referral_logs"
    id = Column(Integer, primary_key=True)
    referrer_id = Column(Integer, index=True)          # 邀请人
    referee_id = Column(Integer, index=True)           # 被邀请人
    referrer_code = Column(String(32))                 # 邀请码
    referee_email = Column(String(128))                # 被邀请人邮箱
    reward = Column(Float, default=0.0)                # 奖励金额
    created_at = Column(DateTime, default=datetime.utcnow)