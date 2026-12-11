# -*- coding: utf-8 -*-
"""管理后台服务：统计面板、待审核列表、用户管理。"""
from typing import Optional
from db import get_conn
from models import User, Item, Order, ItemStatus, OrderStatus, LogAction, AuthStatus, AccountStatus
from .auth_service import AuthService
from .item_service import ItemService
from .order_service import OrderService
from .log_service import LogService


class AdminService:
    """管理员后台聚合服务。"""

    @staticmethod
    def pending_users() -> list[User]:
        """待实名认证用户。"""
        conn = get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM users WHERE auth_status=? ORDER BY created_at DESC",
                (AuthStatus.PENDING.value,)).fetchall()
            return [User.from_row(tuple(r)) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def banned_users() -> list[User]:
        conn = get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM users WHERE account_status=? ORDER BY created_at DESC",
                (AccountStatus.BANNED.value,)).fetchall()
            return [User.from_row(tuple(r)) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def dashboard_stats() -> dict:
        """管理员面板统计数字。"""
        conn = get_conn()
        try:
            def one(sql, args=()):
                return conn.execute(sql, args).fetchone()[0]

            return {
                "users_total": one("SELECT COUNT(*) FROM users"),
                "users_verified": one("SELECT COUNT(*) FROM users WHERE auth_status='VERIFIED'"),
                "items_on_sale": one("SELECT COUNT(*) FROM items WHERE status='ON_SALE'"),
                "items_pending": one("SELECT COUNT(*) FROM items WHERE status='PENDING_REVIEW'"),
                "items_sold": one("SELECT COUNT(*) FROM items WHERE status='SOLD'"),
                "orders_active": one("SELECT COUNT(*) FROM orders WHERE status='RESERVED'"),
                "orders_completed": one("SELECT COUNT(*) FROM orders WHERE status='COMPLETED'"),
                "gmv": one("SELECT COALESCE(SUM(i.price),0) FROM items i WHERE i.status='SOLD'"),
            }
        finally:
            conn.close()

    @staticmethod
    def ban_user_with_fuse(target_user_id: int, admin: User, reason: str) -> dict:
        """封禁用户并熔断其名下商品和订单。"""
        AuthService.ban_user(target_user_id, admin, reason)

        # 熔断该用户作为卖家的所有商品
        conn = get_conn()
        try:
            seller_items = conn.execute(
                "SELECT * FROM items WHERE seller_id=? AND status IN ('ON_SALE','RESERVED','PENDING_REVIEW')",
                (target_user_id,)).fetchall()
        finally:
            conn.close()
        fused_items = 0
        for r in seller_items:
            item = Item.from_row(tuple(r))
            ItemService.mark_violation(item, admin, f"因卖家账号被封禁：{reason}")
            fused_items += 1

        # 熔断该用户名下所有未完成订单（无论作为买家还是卖家）
        fused_orders = OrderService.fuse_orders_for_banned_user(target_user_id)

        LogService.record(
            LogAction.USER_BAN, "user", target_user_id, operator=admin,
            after={"fused_items": fused_items, "fused_orders": fused_orders},
            note=f"封禁并熔断：{reason}",
        )
        return {"fused_items": fused_items, "fused_orders": fused_orders}
