"""API安全模块 - 增强版"""
from fastapi import Request, HTTPException, Depends, Header
from fastapi.security import APIKeyHeader
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from datetime import datetime, timedelta
from collections import defaultdict
import hashlib
import secrets
import os
from typing import Optional

from .logger import logger

# API密钥配置
API_KEY = os.getenv("API_KEY", "")  # 空字符串表示不启用API密钥验证
API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)

# 管理员密钥（用于敏感操作）
ADMIN_KEY = os.getenv("ADMIN_KEY", "lottery-admin-2024")

# 速率限制配置
RATE_LIMIT_REQUESTS = int(os.getenv("RATE_LIMIT_REQUESTS", "100"))  # 每分钟最大请求数
RATE_LIMIT_WINDOW = 60  # 秒
RATE_LIMIT_BURST = int(os.getenv("RATE_LIMIT_BURST", "20"))  # 突发请求限制

# 请求记录
request_counts: dict = defaultdict(list)
blocked_ips: dict = {}  # IP黑名单

# 敏感操作路径
SENSITIVE_PATHS = ["/api/data", "/api/restore", "/api/import-700"]


class RateLimitMiddleware(BaseHTTPMiddleware):
    """速率限制中间件 - 增强版"""
    
    async def dispatch(self, request: Request, call_next):
        # 获取客户端IP
        client_ip = self._get_client_ip(request)
        
        # 检查IP是否被封禁
        if client_ip in blocked_ips:
            block_until = blocked_ips[client_ip]
            if datetime.now() < block_until:
                logger.warning(f"被封禁IP尝试访问: {client_ip}")
                return JSONResponse(
                    status_code=403,
                    content={"detail": "IP已被临时封禁，请稍后再试"}
                )
            else:
                del blocked_ips[client_ip]
        
        # 检查速率限制
        now = datetime.now()
        window_start = now - timedelta(seconds=RATE_LIMIT_WINDOW)
        
        # 清理过期记录
        request_counts[client_ip] = [
            t for t in request_counts[client_ip] if t > window_start
        ]
        
        # 检查突发请求（最近5秒内）
        burst_window = now - timedelta(seconds=5)
        recent_requests = [t for t in request_counts[client_ip] if t > burst_window]
        
        if len(recent_requests) >= RATE_LIMIT_BURST:
            logger.warning(f"突发请求限制触发: {client_ip}")
            # 临时封禁5分钟
            blocked_ips[client_ip] = now + timedelta(minutes=5)
            return JSONResponse(
                status_code=429,
                content={"detail": "请求过于频繁，IP已被临时封禁5分钟"}
            )
        
        # 检查是否超限
        if len(request_counts[client_ip]) >= RATE_LIMIT_REQUESTS:
            logger.warning(f"速率限制触发: {client_ip}")
            return JSONResponse(
                status_code=429,
                content={"detail": f"请求过于频繁，请稍后再试（限制: {RATE_LIMIT_REQUESTS}次/分钟）"}
            )
        
        # 记录请求
        request_counts[client_ip].append(now)
        
        # 添加安全响应头
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        return response
    
    def _get_client_ip(self, request: Request) -> str:
        """获取客户端真实IP"""
        # 检查代理头
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip.strip()
        
        return request.client.host if request.client else "unknown"


async def verify_api_key(api_key: Optional[str] = Depends(API_KEY_HEADER)) -> bool:
    """验证API密钥"""
    if not API_KEY:  # 未配置API密钥，跳过验证
        return True
    
    if not api_key:
        raise HTTPException(status_code=401, detail="缺少API密钥")
    
    if not secrets.compare_digest(api_key, API_KEY):
        raise HTTPException(status_code=401, detail="API密钥无效")
    
    return True


async def verify_admin_key(x_admin_key: Optional[str] = Header(None)) -> bool:
    """验证管理员密钥（用于敏感操作）"""
    if not x_admin_key:
        raise HTTPException(status_code=401, detail="缺少管理员密钥")
    
    if not secrets.compare_digest(x_admin_key, ADMIN_KEY):
        raise HTTPException(status_code=403, detail="管理员密钥无效")
    
    return True


def get_client_fingerprint(request: Request) -> str:
    """获取客户端指纹"""
    components = [
        request.client.host if request.client else "",
        request.headers.get("User-Agent", ""),
        request.headers.get("Accept-Language", ""),
        request.headers.get("Accept-Encoding", ""),
    ]
    fingerprint = hashlib.sha256("|".join(components).encode()).hexdigest()[:32]
    return fingerprint


def generate_session_token() -> str:
    """生成会话令牌"""
    return secrets.token_urlsafe(32)


def sanitize_input(value: str, max_length: int = 1000) -> str:
    """清理输入数据"""
    if not value:
        return ""
    
    # 截断过长输入
    value = value[:max_length]
    
    # 移除潜在危险字符
    dangerous_chars = ["<", ">", "&", '"', "'", "\\", "\x00", "\n", "\r"]
    for char in dangerous_chars:
        value = value.replace(char, "")
    
    return value.strip()


def validate_period(period: int) -> bool:
    """验证期号有效性"""
    if not isinstance(period, int):
        return False
    if period < 1 or period > 9999999:
        return False
    return True


def validate_ball_numbers(red_balls: list, blue_ball: int) -> tuple:
    """验证号码有效性"""
    errors = []
    
    # 红球验证
    if not isinstance(red_balls, list):
        errors.append("红球必须是数组")
    elif len(red_balls) != 6:
        errors.append("红球数量必须为6个")
    elif len(set(red_balls)) != 6:
        errors.append("红球不能重复")
    elif not all(isinstance(b, int) and 1 <= b <= 33 for b in red_balls):
        errors.append("红球必须是1-33之间的整数")
    
    # 蓝球验证
    if not isinstance(blue_ball, int):
        errors.append("蓝球必须是整数")
    elif not 1 <= blue_ball <= 16:
        errors.append("蓝球必须在1-16之间")
    
    return len(errors) == 0, errors


def hash_password(password: str) -> str:
    """密码哈希"""
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return f"{salt}:{hashed.hex()}"


def verify_password(password: str, hashed: str) -> bool:
    """验证密码"""
    try:
        salt, stored_hash = hashed.split(":")
        computed_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return secrets.compare_digest(computed_hash.hex(), stored_hash)
    except Exception:
        return False


class SecurityAudit:
    """安全审计日志"""
    
    @staticmethod
    def log_access(request: Request, action: str, success: bool, details: str = ""):
        """记录访问日志"""
        client_ip = request.client.host if request.client else "unknown"
        user_agent = request.headers.get("User-Agent", "unknown")[:100]
        
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "ip": client_ip,
            "action": action,
            "path": str(request.url.path),
            "method": request.method,
            "success": success,
            "user_agent": user_agent,
            "details": details
        }
        
        if success:
            logger.info(f"安全审计: {action} - {client_ip} - 成功")
        else:
            logger.warning(f"安全审计: {action} - {client_ip} - 失败 - {details}")
