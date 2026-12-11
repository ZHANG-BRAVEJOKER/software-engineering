# -*- coding: utf-8 -*-
"""Item 实体类：对应 UML 类图中的 Item（商品）。"""
from dataclasses import dataclass, field
from datetime import datetime
from .enums import ItemStatus, ItemCategory, Condition, Campus


@dataclass
class Item:
    """二手商品。

    Attributes:
        item_id: 主键。
        seller_id: 卖家 user_id。
        title: 标题。
        category: 分类枚举。
        condition: 成色枚举。
        price: 价格（元，>=0）。
        negotiable: 是否可议价。
        campus: 自提校区。
        detail: 详细描述。
        image_path: 主图路径。
        status: 商品状态枚举。
        created_at: 发布时间。
        updated_at: 最近修改时间。
        review_note: 审核备注（驳回原因/违规说明）。
    """

    item_id: int | None = None
    seller_id: int = 0
    title: str = ""
    category: ItemCategory = ItemCategory.OTHER
    condition: Condition = Condition.GOOD
    price: float = 0.0
    negotiable: bool = False
    campus: Campus = Campus.GULOU
    detail: str = ""
    image_path: str = ""
    status: ItemStatus = ItemStatus.DRAFT
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    updated_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    review_note: str = ""

    @property
    def is_on_sale(self) -> bool:
        return self.status == ItemStatus.ON_SALE

    @property
    def is_reserved(self) -> bool:
        return self.status == ItemStatus.RESERVED

    @property
    def is_visible(self) -> bool:
        return self.status.visible_in_hall

    @property
    def can_change_price(self) -> bool:
        """价格修改不触发重审的状态。"""
        return self.status in (ItemStatus.ON_SALE, ItemStatus.RESERVED)

    def to_dict(self) -> dict:
        return {
            "item_id": self.item_id,
            "seller_id": self.seller_id,
            "title": self.title,
            "category": self.category.value,
            "condition": self.condition.value,
            "price": self.price,
            "negotiable": 1 if self.negotiable else 0,
            "campus": self.campus.value,
            "detail": self.detail,
            "image_path": self.image_path,
            "status": self.status.value,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "review_note": self.review_note,
        }

    @classmethod
    def from_row(cls, row) -> "Item":
        return cls(
            item_id=row[0],
            seller_id=row[1],
            title=row[2],
            category=ItemCategory(row[3]),
            condition=Condition(row[4]),
            price=row[5],
            negotiable=bool(row[6]),
            campus=Campus(row[7]),
            detail=row[8],
            image_path=row[9] or "",
            status=ItemStatus(row[10]),
            created_at=row[11],
            updated_at=row[12],
            review_note=row[13] or "",
        )
