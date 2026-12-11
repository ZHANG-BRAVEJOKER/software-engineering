# -*- coding: utf-8 -*-
"""认证服务：注册、登录、实名认证、联系方式补全。"""
import hashlib
import re
import secrets
from typing import Optional
from db import get_conn
from models import User, Role, AuthStatus, AccountStatus, LogAction
from .log_service import LogService


class AuthError(Exception):
    """认证相关错误。"""


def _hash_password(password: str, salt: Optional[str] = None) -> str:
    """口令摘要：PBKDF2-HMAC-SHA256（20 万次迭代），返回 salt$hash。"""
    if salt is None:
        salt = secrets.token_hex(8)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000).hex()
    return f"{salt}${digest}"


def _verify_password(password: str, stored: str) -> bool:
    if "$" not in stored:
        return False
    salt, expected = stored.split("$", 1)
    actual = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000).hex()
    return secrets.compare_digest(actual, expected)


class AuthService:
    """用户认证与账号管理。"""

    @staticmethod
    def register(student_no: str, email: str, password: str,
                 nickname: str) -> User:
        """注册新账号。

        注册后默认角色 GUEST、认证状态 UNVERIFIED；必须提交认证后才能买卖。
        """
        student_no = (student_no or "").strip()
        email = (email or "").strip()
        nickname = (nickname or "").strip()
        if len(student_no) < 5 or not student_no.isdigit():
            raise AuthError("学号格式不正确")
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            raise AuthError("邮箱格式不正确")
        if len(password) < 6:
            raise AuthError("密码至少 6 位")

        conn = get_conn()
        try:
            # 唯一性检查
            exist = conn.execute(
                "SELECT user_id FROM users WHERE student_no=? OR email=?",
                (student_no, email)).fetchone()
            if exist:
                raise AuthError("学号或邮箱已注册")

            pw_hash = _hash_password(password)
            cur = conn.execute(
                """INSERT INTO users
                   (student_no, email, password_hash, nickname, role, auth_status, account_status, created_at)
                   VALUES (?,?,?,?,?,?,?,datetime('now','localtime'))""",
                (student_no, email, pw_hash, nickname,
                 Role.GUEST.value, AuthStatus.UNVERIFIED.value,
                 AccountStatus.ACTIVE.value),
            )
            conn.commit()
            user = User(
                user_id=cur.lastrowid, student_no=student_no, email=email,
                nickname=nickname, role=Role.GUEST,
                auth_status=AuthStatus.UNVERIFIED,
                account_status=AccountStatus.ACTIVE,
            )
            return user
        finally:
            conn.close()

    @staticmethod
    def login(student_no: str, password: str) -> User:
        """登录，返回 User 对象。"""
        conn = get_conn()
        try:
            row = conn.execute(
                "SELECT * FROM users WHERE student_no=?", (student_no,)).fetchone()
            if not row:
                raise AuthError("学号不存在")
            user = User.from_row(tuple(row))
            if not _verify_password(password, user.password_hash):
                raise AuthError("密码错误")
            if user.is_banned:
                raise AuthError("账号已被封禁，请联系管理员")
            return user
        finally:
            conn.close()

    @staticmethod
    def get_user(user_id: int) -> Optional[User]:
        conn = get_conn()
        try:
            row = conn.execute(
                "SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()
            return User.from_row(tuple(row)) if row else None
        finally:
            conn.close()

    @staticmethod
    def submit_verification(user: User, phone: str = "",
                            wechat: str = "", dorm: str = "") -> None:
        """提交实名认证（同时补全联系方式）。"""
        if not phone and not wechat:
            raise AuthError("手机号和微信号至少填一项")
        if not dorm:
            raise AuthError("请填写宿舍地址")
        conn = get_conn()
        try:
            conn.execute(
                """UPDATE users SET phone=?, wechat=?, dorm=?, auth_status=?
                   WHERE user_id=?""",
                (phone, wechat, dorm, AuthStatus.PENDING.value, user.user_id),
            )
            conn.commit()
        finally:
            conn.close()
        LogService.record(
            LogAction.AUTH_SUBMIT, "user", user.user_id, operator=user,
            after={"phone": phone, "wechat": wechat, "auth": "PENDING"},
            note="提交实名认证",
        )

    @staticmethod
    def approve_verification(user_id: int, admin: User) -> None:
        """管理员通过实名认证：角色升为 STUDENT，认证状态 VERIFIED。"""
        conn = get_conn()
        try:
            conn.execute(
                """UPDATE users SET role=?, auth_status=? WHERE user_id=?""",
                (Role.STUDENT.value, AuthStatus.VERIFIED.value, user_id),
            )
            conn.commit()
        finally:
            conn.close()
        target = AuthService.get_user(user_id)
        LogService.record(
            LogAction.AUTH_APPROVE, "user", user_id, operator=admin,
            after={"role": "STUDENT", "auth": "VERIFIED"},
            note=f"管理员 {admin.nickname} 通过 {target.nickname if target else ''} 的实名认证",
        )

    @staticmethod
    def reject_verification(user_id: int, admin: User, reason: str) -> None:
        conn = get_conn()
        try:
            conn.execute(
                "UPDATE users SET auth_status=? WHERE user_id=?",
                (AuthStatus.REJECTED.value, user_id),
            )
            conn.commit()
        finally:
            conn.close()
        LogService.record(
            LogAction.AUTH_REJECT, "user", user_id, operator=admin,
            after={"auth": "REJECTED"}, note=reason,
        )

    @staticmethod
    def ban_user(user_id: int, admin: User, reason: str) -> None:
        """封禁用户：账号状态 BANNED，名下商品由 admin_service 熔断。"""
        conn = get_conn()
        try:
            conn.execute(
                "UPDATE users SET account_status=? WHERE user_id=?",
                (AccountStatus.BANNED.value, user_id),
            )
            conn.commit()
        finally:
            conn.close()
        LogService.record(
            LogAction.USER_BAN, "user", user_id, operator=admin,
            after={"account": "BANNED"}, note=reason,
        )

    @staticmethod
    def unban_user(user_id: int, admin: User) -> None:
        conn = get_conn()
        try:
            conn.execute(
                "UPDATE users SET account_status=? WHERE user_id=?",
                (AccountStatus.ACTIVE.value, user_id),
            )
            conn.commit()
        finally:
            conn.close()
        LogService.record(
            LogAction.USER_UNBAN, "user", user_id, operator=admin,
            after={"account": "ACTIVE"},
        )
