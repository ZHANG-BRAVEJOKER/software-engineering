# -*- coding: utf-8 -*-
"""Favorite 实体类：对应 UML 类图中的 Favorite（收藏）。"""
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Favorite:
    """用户对商品的收藏。

    收藏本身不修改商品状态；即使商品已售出/下架，收藏记录仍保留，
    UI 层通过联表查询商品当前状态并打"已失效"标签。
    """

    fav_id: int | None = None
    user_id: int = 0
    item_id: int = 0
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def to_dict(self) -> dict:
        return {
            "fav_id": self.fav_id,
            "user_id": self.user_id,
            "item_id": self.item_id,
            "created_at": self.created_at,
        }

    @classmethod
    def from_row(cls, row) -> "Favorite":
        return cls(
            fav_id=row[0],
            user_id=row[1],
            item_id=row[2],
            created_at=row[3],
        )
