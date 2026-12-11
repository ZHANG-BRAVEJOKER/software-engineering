# -*- coding: utf-8 -*-
"""OperationLog 实体类：横切关注点，所有关键操作的审计日志。"""
from dataclasses import dataclass, field
from datetime import datetime
from .enums import LogAction


@dataclass
class OperationLog:
    """操作日志。

    通用目标设计：targetType + targetId，避免为每种实体单独建表。
    管理员后台支持按操作人/时间/动作类型/对象类型检索。
    """

    log_id: int | None = None
    operator_id: int = 0          # 操作人 user_id（0 表示系统定时任务）
    operator_name: str = ""       # 冗余记录操作人昵称，便于直接展示
    action: LogAction = LogAction.ITEM_PRICE_CHANGE
    target_type: str = ""         # "user" / "item" / "order" / "appeal"
    target_id: int = 0
    before_value: str = ""         # 修改前值（JSON 字符串）
    after_value: str = ""         # 修改后值
    note: str = ""                # 备注（驳回原因/封禁理由等）
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def to_dict(self) -> dict:
        return {
            "log_id": self.log_id,
            "operator_id": self.operator_id,
            "operator_name": self.operator_name,
            "action": self.action.value,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "before_value": self.before_value,
            "after_value": self.after_value,
            "note": self.note,
            "created_at": self.created_at,
        }

    @classmethod
    def from_row(cls, row) -> "OperationLog":
        return cls(
            log_id=row[0],
            operator_id=row[1],
            operator_name=row[2] or "",
            action=LogAction(row[3]),
            target_type=row[4] or "",
            target_id=row[5],
            before_value=row[6] or "",
            after_value=row[7] or "",
            note=row[8] or "",
            created_at=row[9],
        )
