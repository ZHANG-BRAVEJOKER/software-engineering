# -*- coding: utf-8 -*-
"""订单服务：预约锁单、取消、提货、超时、违规熔断。

核心规则（对应实验一时序图）：
- 买家点击预约即刻锁单，商品 ON_SALE → RESERVED，不需要卖家确认。
- 48h 内双方均可主动取消；取消后商品 RESERVED → ON_SALE。
- 同一买家对同一商品最多取消 2 次，超过禁止再次预约。
- 买家点"我已线下提货"：停止 48h 倒计时，启动 24h 卖家异议期。
- 24h 内卖家未异议：订单 COMPLETED，商品 RESERVED → SOLD。
- 48h 内无提货动作：系统自动取消，商品回 ON_SALE。
- 卖家或买家被封禁：名下未完成订单全部自动取消（熔断）。
"""
from datetime import datetime
from typing import Optional
from db import get_conn
from models import (Order, Item, User, ItemStatus, OrderStatus,
                      CancelType, LogAction)
from .log_service import LogService
from .item_service import ItemService


class OrderError(Exception):
    """订单相关错误。"""


# 取消次数限制
MAX_CANCEL_PER_ITEM = 2


class OrderService:
    """预约订单领域服务。"""

    # ---------- 查询 ----------
    @staticmethod
    def get(order_id: int) -> Optional[Order]:
        conn = get_conn()
        try:
            row = conn.execute("SELECT * FROM orders WHERE order_id=?",
                               (order_id,)).fetchone()
            return Order.from_row(tuple(row)) if row else None
        finally:
            conn.close()

    @staticmethod
    def get_active_order_for_item(item_id: int) -> Optional[Order]:
        """查某商品当前是否有未完成订单。"""
        conn = get_conn()
        try:
            row = conn.execute(
                "SELECT * FROM orders WHERE item_id=? AND status=?",
                (item_id, OrderStatus.RESERVED.value)).fetchone()
            return Order.from_row(tuple(row)) if row else None
        finally:
            conn.close()

    @staticmethod
    def list_by_user(user_id: int, as_buyer: bool = True) -> list[Order]:
        conn = get_conn()
        try:
            if as_buyer:
                sql = "SELECT * FROM orders WHERE buyer_id=? ORDER BY reserved_at DESC"
            else:
                sql = "SELECT * FROM orders WHERE seller_id=? ORDER BY reserved_at DESC"
            rows = conn.execute(sql, (user_id,)).fetchall()
            return [Order.from_row(tuple(r)) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def count_cancel_by_buyer(buyer_id: int, item_id: int) -> int:
        """统计某买家对某商品已取消的次数。"""
        conn = get_conn()
        try:
            row = conn.execute(
                """SELECT COUNT(*) AS c FROM orders
                   WHERE buyer_id=? AND item_id=? AND status=?""",
                (buyer_id, item_id, OrderStatus.CANCELLED.value)).fetchone()
            return row["c"] if row else 0
        finally:
            conn.close()

    # ---------- 核心动作 ----------
    @staticmethod
    def reserve(buyer: User, item: Item) -> Order:
        """买家预约：即刻锁单。"""
        if not buyer.is_verified:
            raise OrderError("请先完成实名认证")
        if buyer.user_id == item.seller_id:
            raise OrderError("不能预约自己发布的商品")
        if item.status != ItemStatus.ON_SALE:
            raise OrderError("该商品当前不可预约")
        if OrderService.get_active_order_for_item(item.item_id):
            raise OrderError("该商品已被预约")
        # 防恶意重复预约：取消次数超限
        if OrderService.count_cancel_by_buyer(buyer.user_id, item.item_id) >= MAX_CANCEL_PER_ITEM:
            raise OrderError(f"您已取消过 {MAX_CANCEL_PER_ITEM} 次预约，不能再预约该商品")

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = get_conn()
        try:
            cur = conn.execute(
                """INSERT INTO orders
                   (item_id, buyer_id, seller_id, status, reserved_at)
                   VALUES (?,?,?,?,?)""",
                (item.item_id, buyer.user_id, item.seller_id,
                 OrderStatus.RESERVED.value, now),
            )
            conn.commit()
            order_id = cur.lastrowid
        finally:
            conn.close()

        # 商品状态机：ON_SALE → RESERVED
        ItemService._update_status(item.item_id, ItemStatus.RESERVED)
        LogService.record(
            LogAction.ORDER_RESERVE, "order", order_id, operator=buyer,
            after={"item": item.item_id, "status": "RESERVED"},
            note=f"{buyer.nickname} 预约了《{item.title}》",
        )
        return OrderService.get(order_id)

    @staticmethod
    def cancel(order: Order, operator: User, reason: str = "") -> None:
        """主动取消预约（买卖双方均可）。"""
        if order.status != OrderStatus.RESERVED:
            raise OrderError("只有进行中的订单可以取消")
        is_buyer = operator.user_id == order.buyer_id
        is_seller = operator.user_id == order.seller_id
        if not (is_buyer or is_seller):
            raise OrderError("无权取消该订单")
        cancel_type = CancelType.BUYER_CANCEL if is_buyer else CancelType.SELLER_CANCEL
        OrderService._do_cancel(order, cancel_type, reason, operator=operator)

    @staticmethod
    def confirm_pickup(order: Order, buyer: User) -> None:
        """买家确认已线下提货：停止 48h 倒计时，启动 24h 异议期。"""
        if order.status != OrderStatus.RESERVED:
            raise OrderError("只有进行中的订单可以确认提货")
        if buyer.user_id != order.buyer_id:
            raise OrderError("只有买家可以确认提货")
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = get_conn()
        try:
            conn.execute(
                "UPDATE orders SET pickup_confirmed_at=? WHERE order_id=?",
                (now, order.order_id),
            )
            conn.commit()
        finally:
            conn.close()
        LogService.record(
            LogAction.ORDER_CONFIRM_PICKUP, "order", order.order_id,
            operator=buyer, after={"pickup_confirmed_at": now},
            note="买家已线下提货，进入 24h 卖家异议期",
        )

    @staticmethod
    def _do_cancel(order: Order, cancel_type: CancelType, reason: str,
                   operator: Optional[User] = None) -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = get_conn()
        try:
            conn.execute(
                """UPDATE orders SET status=?, cancelled_at=?, cancel_type=?,
                   cancel_reason=? WHERE order_id=?""",
                (OrderStatus.CANCELLED.value, now, cancel_type.value, reason,
                 order.order_id),
            )
            conn.commit()
        finally:
            conn.close()
        # 商品回售
        item = ItemService.get(order.item_id)
        if item and item.status == ItemStatus.RESERVED:
            ItemService._update_status(item.item_id, ItemStatus.ON_SALE)
        LogService.record(
            LogAction.ORDER_CANCEL, "order", order.order_id, operator=operator,
            after={"status": "CANCELLED", "cancel_type": cancel_type.value},
            note=reason or cancel_type.value,
        )

    @staticmethod
    def _do_complete(order: Order, operator: Optional[User] = None) -> None:
        """订单完成：商品 RESERVED → SOLD。"""
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = get_conn()
        try:
            conn.execute(
                "UPDATE orders SET status=?, completed_at=? WHERE order_id=?",
                (OrderStatus.COMPLETED.value, now, order.order_id),
            )
            conn.commit()
        finally:
            conn.close()
        item = ItemService.get(order.item_id)
        if item:
            ItemService._update_status(item.item_id, ItemStatus.SOLD)
        LogService.record(
            LogAction.ORDER_COMPLETE, "order", order.order_id, operator=operator,
            after={"status": "COMPLETED"},
        )

    # ---------- 定时任务 ----------
    @staticmethod
    def run_scheduled_tasks() -> dict:
        """由定时任务调用：处理超时取消和异议期结算。

        Returns:
            {"timeout_cancelled": n, "auto_completed": m}
        """
        cancelled = 0
        completed = 0
        conn = get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM orders WHERE status=?",
                (OrderStatus.RESERVED.value,)).fetchall()
        finally:
            conn.close()

        for r in rows:
            order = Order.from_row(tuple(r))
            if order.pickup_confirmed_at is None and order.is_reserve_timed_out:
                OrderService._do_cancel(
                    order, CancelType.TIMEOUT, "48h 未提货，系统自动取消")
                cancelled += 1
            elif order.pickup_confirmed_at and order.is_dispute_window_passed:
                OrderService._do_complete(order)
                completed += 1
        return {"timeout_cancelled": cancelled, "auto_completed": completed}

    @staticmethod
    def fuse_orders_for_banned_user(user_id: int) -> int:
        """用户被封禁时熔断其名下所有未完成订单。

        卖家被封：买家侧订单被取消并通知风险。
        买家被封：其锁定的商品全部释放。
        """
        conn = get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM orders WHERE status=? AND (buyer_id=? OR seller_id=?)",
                (OrderStatus.RESERVED.value, user_id, user_id)).fetchall()
        finally:
            conn.close()
        n = 0
        for r in rows:
            order = Order.from_row(tuple(r))
            OrderService._do_cancel(
                order, CancelType.VIOLATION_FUSE,
                "因账号违规被封禁，系统熔断该订单",
            )
            n += 1
        return n
