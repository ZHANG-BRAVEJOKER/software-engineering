# -*- coding: utf-8 -*-
"""Order 实体类：对应 UML 类图中的 Order（预约订单）。"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from .enums import OrderStatus, CancelType


RESERVE_TIMEOUT_HOURS = 48   # 预约锁单 48h
DISPUTE_WINDOW_HOURS = 24    # 提货后 24h 异议期


@dataclass
class Order:
    """预约订单。

    Attributes:
        order_id: 主键。
        item_id: 关联商品。
        buyer_id: 买家 user_id。
        seller_id: 卖家 user_id（冗余字段，便于查询）。
        status: 订单状态。
        reserved_at: 预约时间（48h 倒计时起点）。
        pickup_confirmed_at: 买家确认提货时间（24h 异议期起点）。
        completed_at: 完成时间。
        cancelled_at: 取消时间。
        cancel_type: 取消原因。
        cancel_reason: 取消备注。
    """

    order_id: int | None = None
    item_id: int = 0
    buyer_id: int = 0
    seller_id: int = 0
    status: OrderStatus = OrderStatus.RESERVED
    reserved_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    pickup_confirmed_at: str | None = None
    completed_at: str | None = None
    cancelled_at: str | None = None
    cancel_type: CancelType | None = None
    cancel_reason: str = ""

    @property
    def is_active(self) -> bool:
        return self.status == OrderStatus.RESERVED

    @property
    def reserve_deadline(self) -> datetime:
        return self._parse(self.reserved_at) + timedelta(hours=RESERVE_TIMEOUT_HOURS)

    @property
    def dispute_deadline(self) -> datetime | None:
        if not self.pickup_confirmed_at:
            return None
        return self._parse(self.pickup_confirmed_at) + timedelta(hours=DISPUTE_WINDOW_HOURS)

    @property
    def is_reserve_timed_out(self) -> bool:
        """48h 是否超时（且未提货）。"""
        if self.pickup_confirmed_at is not None:
            return False
        return datetime.now() > self.reserve_deadline

    @property
    def is_dispute_window_passed(self) -> bool:
        """24h 异议期是否已过（可自动完成）。"""
        if not self.pickup_confirmed_at:
            return False
        return datetime.now() > self.dispute_deadline

    @staticmethod
    def _parse(s: str) -> datetime:
        return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")

    @property
    def remaining_hours(self) -> float:
        """距离锁单截止的剩余小时数（用于 UI 倒计时显示）。"""
        if self.pickup_confirmed_at:
            delta = self.dispute_deadline - datetime.now()
            return max(0.0, delta.total_seconds() / 3600)
        delta = self.reserve_deadline - datetime.now()
        return max(0.0, delta.total_seconds() / 3600)

    def to_dict(self) -> dict:
        return {
            "order_id": self.order_id,
            "item_id": self.item_id,
            "buyer_id": self.buyer_id,
            "seller_id": self.seller_id,
            "status": self.status.value,
            "reserved_at": self.reserved_at,
            "pickup_confirmed_at": self.pickup_confirmed_at,
            "completed_at": self.completed_at,
            "cancelled_at": self.cancelled_at,
            "cancel_type": self.cancel_type.value if self.cancel_type else "",
            "cancel_reason": self.cancel_reason,
        }

    @classmethod
    def from_row(cls, row) -> "Order":
        ct = row[9] if row[9] else None
        return cls(
            order_id=row[0],
            item_id=row[1],
            buyer_id=row[2],
            seller_id=row[3],
            status=OrderStatus(row[4]),
            reserved_at=row[5],
            pickup_confirmed_at=row[6],
            completed_at=row[7],
            cancelled_at=row[8],
            cancel_type=CancelType(ct) if ct else None,
            cancel_reason=row[10] or "",
        )
