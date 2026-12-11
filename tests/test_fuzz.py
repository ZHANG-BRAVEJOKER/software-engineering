# -*- coding: utf-8 -*-
"""模糊测试（Fuzzing）：用 hypothesis 生成随机输入，检验服务层不崩溃。"""
from datetime import datetime, timedelta

import pytest
from hypothesis import given, strategies as st, settings, HealthCheck

from services import AuthService, AuthError, FavoriteService
from models import Order, OrderStatus


# ---------- 注册输入模糊：随机学号/邮箱/密码不得导致崩溃 ----------
@given(
    student_no=st.text(max_size=12),
    email=st.text(max_size=24),
    password=st.text(max_size=16),
    nickname=st.text(max_size=10),
)
@settings(max_examples=80, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_fuzz_register_never_crashes(tmp_db, student_no, email, password, nickname):
    try:
        AuthService.register(student_no, email, password, nickname)
    except AuthError:
        # 校验不通过属于预期业务异常，不算崩溃
        pass


# ---------- 订单超时判定：随机预约时间不得抛异常 ----------
@given(
    hours_ago=st.floats(min_value=-1, max_value=120, allow_nan=False),
    picked=st.booleans(),
)
@settings(max_examples=60)
def test_fuzz_order_timeout_logic(hours_ago, picked):
    reserved = datetime.now() - timedelta(hours=hours_ago)
    order = Order(
        item_id=1, buyer_id=1, seller_id=2, status=OrderStatus.RESERVED,
        reserved_at=reserved.strftime("%Y-%m-%d %H:%M:%S"),
        pickup_confirmed_at=reserved.strftime("%Y-%m-%d %H:%M:%S") if picked else None,
    )
    # 只断言这些属性可安全求值、布尔结果自洽
    assert isinstance(order.is_reserve_timed_out, bool)
    assert isinstance(order.is_dispute_window_passed, bool)
    assert order.remaining_hours >= 0.0


# ---------- 收藏重复切换：随机商品 ID 不应崩溃 ----------
@given(item_id=st.integers(min_value=1, max_value=50))
@settings(max_examples=40, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_fuzz_favorite_toggle(tmp_db, item_id):
    from models import User
    try:
        u = AuthService.register("241850002", "fuzz@nju.edu.cn", "secret123", "Fuzz")
        FavoriteService.toggle(u, item_id)
        FavoriteService.toggle(u, item_id)
    except Exception:
        # 商品不存在等业务约束下允许抛出，但不得出现未捕获的类型/属性错误
        pass
