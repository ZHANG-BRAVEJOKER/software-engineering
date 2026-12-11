# -*- coding: utf-8 -*-
"""AuthService 单元测试：注册、登录、实名认证、封禁。

覆盖目标：services/auth_service.py 语句/分支覆盖率 >= 80%。
"""
import pytest

from services import AuthService, AuthError
from models import User, Role, AuthStatus, AccountStatus


def _admin() -> User:
    return User(user_id=1, nickname="管理员", role=Role.ADMIN,
                auth_status=AuthStatus.VERIFIED,
                account_status=AccountStatus.ACTIVE)


# ---------- 注册 ----------
def test_register_success(tmp_db):
    u = AuthService.register("241850002", "zs@nju.edu.cn", "secret123", "张三")
    assert u.user_id is not None
    assert u.student_no == "241850002"
    assert u.role == Role.GUEST
    assert u.auth_status == AuthStatus.UNVERIFIED


def test_register_short_student_no(tmp_db):
    with pytest.raises(AuthError, match="学号"):
        AuthService.register("123", "a@nju.edu.cn", "secret123", "张三")


def test_register_bad_email(tmp_db):
    with pytest.raises(AuthError, match="邮箱"):
        AuthService.register("241850002", "no-at-sign", "secret123", "张三")


def test_register_short_password(tmp_db):
    with pytest.raises(AuthError, match="密码"):
        AuthService.register("241850002", "a@nju.edu.cn", "123", "张三")


def test_register_duplicate(tmp_db):
    AuthService.register("241850002", "a@nju.edu.cn", "secret123", "张三")
    with pytest.raises(AuthError, match="已注册"):
        AuthService.register("241850003", "a@nju.edu.cn", "secret123", "李四")


# ---------- 登录 ----------
def test_login_success(tmp_db):
    AuthService.register("241850002", "zs@nju.edu.cn", "secret123", "张三")
    u = AuthService.login("241850002", "secret123")
    assert u.nickname == "张三"


def test_login_not_exist(tmp_db):
    with pytest.raises(AuthError, match="不存在"):
        AuthService.login("999999999", "secret123")


def test_login_wrong_password(tmp_db):
    AuthService.register("241850002", "zs@nju.edu.cn", "secret123", "张三")
    with pytest.raises(AuthError, match="密码错误"):
        AuthService.login("241850002", "wrongpass")


def test_login_banned(tmp_db):
    u = AuthService.register("241850002", "zs@nju.edu.cn", "secret123", "张三")
    AuthService.ban_user(u.user_id, _admin(), "违规")
    with pytest.raises(AuthError, match="封禁"):
        AuthService.login("241850002", "secret123")


# ---------- 查询 ----------
def test_get_user(tmp_db):
    u = AuthService.register("241850002", "zs@nju.edu.cn", "secret123", "张三")
    fetched = AuthService.get_user(u.user_id)
    assert fetched is not None and fetched.student_no == "241850002"
    assert AuthService.get_user(999999) is None


# ---------- 实名认证 ----------
def test_submit_verification_missing_contact(tmp_db):
    u = AuthService.register("241850002", "zs@nju.edu.cn", "secret123", "张三")
    with pytest.raises(AuthError, match="微信号"):
        AuthService.submit_verification(u, phone="", wechat="", dorm="南园")


def test_submit_verification_missing_dorm(tmp_db):
    u = AuthService.register("241850002", "zs@nju.edu.cn", "secret123", "张三")
    with pytest.raises(AuthError, match="宿舍"):
        AuthService.submit_verification(u, phone="13800000000", wechat="", dorm="")


def test_submit_and_approve(tmp_db):
    u = AuthService.register("241850002", "zs@nju.edu.cn", "secret123", "张三")
    AuthService.submit_verification(u, phone="13800000000", wechat="", dorm="南园2舍")
    pending = AuthService.get_user(u.user_id)
    assert pending.auth_status == AuthStatus.PENDING
    AuthService.approve_verification(u.user_id, _admin())
    approved = AuthService.get_user(u.user_id)
    assert approved.role == Role.STUDENT
    assert approved.auth_status == AuthStatus.VERIFIED
    assert approved.is_verified


def test_reject_verification(tmp_db):
    u = AuthService.register("241850002", "zs@nju.edu.cn", "secret123", "张三")
    AuthService.submit_verification(u, phone="13800000000", wechat="", dorm="南园2舍")
    AuthService.reject_verification(u.user_id, _admin(), "照片不清")
    assert AuthService.get_user(u.user_id).auth_status == AuthStatus.REJECTED


# ---------- 封禁 / 解封 ----------
def test_ban_and_unban(tmp_db):
    u = AuthService.register("241850002", "zs@nju.edu.cn", "secret123", "张三")
    AuthService.ban_user(u.user_id, _admin(), "违规")
    assert AuthService.get_user(u.user_id).is_banned
    AuthService.unban_user(u.user_id, _admin())
    assert not AuthService.get_user(u.user_id).is_banned
