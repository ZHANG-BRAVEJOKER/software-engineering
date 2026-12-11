# -*- coding: utf-8 -*-
"""枚举类定义：对应实验二 UML 类图中的所有枚举类型。

每个枚举都显式列出所有合法取值，禁止用裸字符串写入数据库，
从类型层面约束状态机的合法转换。
"""
from enum import Enum


class Role(str, Enum):
    """用户角色。"""
    GUEST = "GUEST"            # 未认证访客
    STUDENT = "STUDENT"        # 已认证本校学生
    ADMIN = "ADMIN"            # 系统管理员

    @classmethod
    def from_str(cls, s: str) -> "Role":
        try:
            return cls(s)
        except ValueError:
            return cls.GUEST


class AuthStatus(str, Enum):
    """实名认证状态。"""
    UNVERIFIED = "UNVERIFIED"      # 未提交认证
    PENDING = "PENDING"            # 审核中
    VERIFIED = "VERIFIED"          # 已通过
    REJECTED = "REJECTED"          # 被驳回


class AccountStatus(str, Enum):
    """账号状态。"""
    ACTIVE = "ACTIVE"              # 正常
    BANNED = "BANNED"              # 被封禁
    APPEALING = "APPEALING"        # 申诉中


class ItemStatus(str, Enum):
    """商品 8 状态（对应实验二状态图）。"""
    DRAFT = "DRAFT"                    # 草稿
    PENDING_REVIEW = "PENDING_REVIEW"  # 待审核
    ON_SALE = "ON_SALE"                # 在售
    RESERVED = "RESERVED"              # 已预订
    SOLD = "SOLD"                      # 已售出
    OFF_SHELF = "OFF_SHELF"            # 卖家主动下架
    REVIEW_REJECTED = "REVIEW_REJECTED"  # 审核驳回
    VIOLATION = "VIOLATION"            # 违规下架（管理员强制）

    @property
    def can_edit_info(self) -> bool:
        """标题/图片/详情修改是否允许。"""
        return self in (ItemStatus.DRAFT, ItemStatus.REVIEW_REJECTED,
                       ItemStatus.OFF_SHELF, ItemStatus.PENDING_REVIEW)

    @property
    def visible_in_hall(self) -> bool:
        """是否在大厅可见。"""
        return self == ItemStatus.ON_SALE

    @property
    def can_publish_review(self) -> bool:
        """是否可提交审核。"""
        return self in (ItemStatus.DRAFT, ItemStatus.REVIEW_REJECTED,
                       ItemStatus.OFF_SHELF, ItemStatus.VIOLATION)


class OrderStatus(str, Enum):
    """预约订单 3 状态。"""
    RESERVED = "RESERVED"      # 已预约（锁单中）
    COMPLETED = "COMPLETED"    # 已完成（线下提货 + 24h 无异议）
    CANCELLED = "CANCELLED"    # 已取消（超时/双方主动/违规熔断）


class CancelType(str, Enum):
    """取消原因 4 子类。"""
    BUYER_CANCEL = "BUYER_CANCEL"          # 买家主动取消
    SELLER_CANCEL = "SELLER_CANCEL"        # 卖家主动取消
    TIMEOUT = "TIMEOUT"                    # 48h 超时自动取消
    VIOLATION_FUSE = "VIOLATION_FUSE"      # 违规熔断


class ItemCategory(str, Enum):
    """商品分类。"""
    TEXTBOOK = "教材"
    ELECTRONIC = "电子"
    BICYCLE = "自行车"
    DAILY = "生活用品"
    OTHER = "其他"


class Condition(str, Enum):
    """成色。"""
    NEW = "全新未拆"
    LIKE_NEW = "九成新"
    GOOD = "八成新"
    FAIR = "有使用痕迹"


class Campus(str, Enum):
    """校区。"""
    GULOU = "鼓楼校区"
    XIANGLIN = "仙林校区"
    PUKOU = "浦口校区"


class LogAction(str, Enum):
    """操作日志动作类型。"""
    AUTH_SUBMIT = "AUTH_SUBMIT"
    AUTH_APPROVE = "AUTH_APPROVE"
    AUTH_REJECT = "AUTH_REJECT"
    ITEM_REVIEW_PASS = "ITEM_REVIEW_PASS"
    ITEM_REVIEW_REJECT = "ITEM_REVIEW_REJECT"
    ITEM_PRICE_CHANGE = "ITEM_PRICE_CHANGE"
    ITEM_VIOLATION = "ITEM_VIOLATION"
    ITEM_OFF_SHELF = "ITEM_OFF_SHELF"
    ORDER_RESERVE = "ORDER_RESERVE"
    ORDER_CANCEL = "ORDER_CANCEL"
    ORDER_CONFIRM_PICKUP = "ORDER_CONFIRM_PICKUP"
    ORDER_COMPLETE = "ORDER_COMPLETE"
    USER_BAN = "USER_BAN"
    USER_UNBAN = "USER_UNBAN"
    APPEAL_SUBMIT = "APPEAL_SUBMIT"
    APPEAL_RESOLVE = "APPEAL_RESOLVE"
