# -*- coding: utf-8 -*-
"""商品服务：状态机 + CRUD。

状态转换规则（对应实验二状态图）：
- DRAFT / REVIEW_REJECTED / OFF_SHELF / VIOLATION → PENDING_REVIEW（提交审核）
- PENDING_REVIEW → ON_SALE（通过）/ REVIEW_REJECTED（驳回）
- ON_SALE → RESERVED（买家预约锁单）
- ON_SALE → OFF_SHELF（卖家主动下架）
- RESERVED → ON_SALE（预约取消，商品回售）
- RESERVED → SOLD（订单完成）
- ON_SALE / RESERVED → VIOLATION（管理员强制下架）
- ON_SALE 下修改价格/议价方式：不回 PENDING_REVIEW，直接生效 + 写日志
- ON_SALE 下修改标题/图片/详情：自动回 PENDING_REVIEW，大厅隐身
"""
from datetime import datetime
from typing import Optional
from db import get_conn
from models import Item, User, ItemStatus, LogAction
from .log_service import LogService


class ItemError(Exception):
    """商品相关错误。"""


class ItemService:
    """商品领域服务。"""

    # ---------- 查询 ----------
    @staticmethod
    def get(item_id: int) -> Optional[Item]:
        conn = get_conn()
        try:
            row = conn.execute("SELECT * FROM items WHERE item_id=?",
                               (item_id,)).fetchone()
            return Item.from_row(tuple(row)) if row else None
        finally:
            conn.close()

    @staticmethod
    def list_on_sale(keyword: str = "",
                     category: Optional[str] = None,
                     min_price: float = 0,
                     max_price: float = 99999,
                     campus: Optional[str] = None,
                     limit: int = 100) -> list[Item]:
        """大厅搜索：只返回 ON_SALE 状态的商品。"""
        sql = "SELECT * FROM items WHERE status=? AND price>=? AND price<=?"
        args: list = [ItemStatus.ON_SALE.value, min_price, max_price]
        if keyword:
            sql += " AND (title LIKE ? OR detail LIKE ?)"
            like = f"%{keyword}%"
            args += [like, like]
        if category:
            sql += " AND category=?"
            args.append(category)
        if campus:
            sql += " AND campus=?"
            args.append(campus)
        sql += " ORDER BY created_at DESC LIMIT ?"
        args.append(limit)
        conn = get_conn()
        try:
            rows = conn.execute(sql, args).fetchall()
            return [Item.from_row(tuple(r)) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def list_by_seller(seller_id: int,
                       status: Optional[ItemStatus] = None) -> list[Item]:
        conn = get_conn()
        try:
            if status:
                rows = conn.execute(
                    "SELECT * FROM items WHERE seller_id=? AND status=? ORDER BY created_at DESC",
                    (seller_id, status.value)).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM items WHERE seller_id=? ORDER BY created_at DESC",
                    (seller_id,)).fetchall()
            return [Item.from_row(tuple(r)) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def list_pending_review(older_than_hours: float = 0) -> list[Item]:
        """待审核列表，可按等待时长筛选（用于 SLA 预警）。"""
        conn = get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM items WHERE status=? ORDER BY created_at ASC",
                (ItemStatus.PENDING_REVIEW.value,)).fetchall()
            items = [Item.from_row(tuple(r)) for r in rows]
            if older_than_hours > 0:
                now = datetime.now()
                items = [i for i in items
                         if (now - datetime.strptime(i.created_at, "%Y-%m-%d %H:%M:%S")).total_seconds() / 3600 >= older_than_hours]
            return items
        finally:
            conn.close()

    # ---------- 写入 ----------
    @staticmethod
    def create_draft(seller: User, title: str, category, condition_,
                     price: float, negotiable: bool, campus,
                     detail: str = "", image_path: str = "") -> Item:
        """新建草稿。"""
        if not seller.is_verified:
            raise ItemError("请先完成实名认证再发布商品")
        if not title.strip():
            raise ItemError("标题不能为空")
        if price < 0:
            raise ItemError("价格不能为负")
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = get_conn()
        try:
            cur = conn.execute(
                """INSERT INTO items
                   (seller_id, title, category, condition, price, negotiable,
                    campus, detail, image_path, status, created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (seller.user_id, title.strip(), category.value, condition_.value,
                 price, 1 if negotiable else 0, campus.value, detail,
                 image_path, ItemStatus.DRAFT.value, now, now),
            )
            conn.commit()
            return Item(
                item_id=cur.lastrowid, seller_id=seller.user_id,
                title=title, category=category, condition=condition_,
                price=price, negotiable=negotiable, campus=campus,
                detail=detail, image_path=image_path,
                status=ItemStatus.DRAFT, created_at=now, updated_at=now,
            )
        finally:
            conn.close()

    @staticmethod
    def submit_for_review(item: Item) -> None:
        """提交审核：DRAFT / REVIEW_REJECTED / OFF_SHELF / VIOLATION → PENDING_REVIEW。"""
        if item.status not in (ItemStatus.DRAFT, ItemStatus.REVIEW_REJECTED,
                               ItemStatus.OFF_SHELF, ItemStatus.VIOLATION):
            raise ItemError(f"当前状态 {item.status.value} 不能提交审核")
        ItemService._update_status(item.item_id, ItemStatus.PENDING_REVIEW)

    @staticmethod
    def update_price(item: Item, new_price: float, negotiable: bool) -> None:
        """改价：ON_SALE / RESERVED 下直接生效，不重审。"""
        if not item.can_change_price:
            raise ItemError("当前状态不能改价")
        if new_price < 0:
            raise ItemError("价格不能为负")
        before = {"price": item.price, "negotiable": item.negotiable}
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = get_conn()
        try:
            conn.execute(
                "UPDATE items SET price=?, negotiable=?, updated_at=? WHERE item_id=?",
                (new_price, 1 if negotiable else 0, now, item.item_id),
            )
            conn.commit()
        finally:
            conn.close()
        LogService.record(
            LogAction.ITEM_PRICE_CHANGE, "item", item.item_id,
            operator=User(user_id=item.seller_id),
            before=before, after={"price": new_price, "negotiable": negotiable},
            note=f"卖家改价为 {new_price}",
        )

    @staticmethod
    def update_info(item: Item, title: str, category, condition_,
                    detail: str, image_path: str) -> None:
        """修改标题/分类/详情/图片：ON_SALE 状态下自动回 PENDING_REVIEW。"""
        if item.status not in (ItemStatus.DRAFT, ItemStatus.REVIEW_REJECTED,
                               ItemStatus.OFF_SHELF, ItemStatus.ON_SALE):
            raise ItemError("当前状态不能编辑")
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        new_status = ItemStatus.PENDING_REVIEW if item.status == ItemStatus.ON_SALE else item.status
        conn = get_conn()
        try:
            conn.execute(
                """UPDATE items SET title=?, category=?, condition=?, detail=?,
                   image_path=?, status=?, updated_at=? WHERE item_id=?""",
                (title.strip(), category.value, condition_.value, detail,
                 image_path, new_status.value, now, item.item_id),
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def off_shelf(item: Item) -> None:
        """卖家主动下架：ON_SALE / RESERVED → OFF_SHELF。"""
        if item.status not in (ItemStatus.ON_SALE, ItemStatus.RESERVED):
            raise ItemError("只有在售或已预订的商品可以主动下架")
        ItemService._update_status(item.item_id, ItemStatus.OFF_SHELF,
                                   log_action=LogAction.ITEM_OFF_SHELF,
                                   operator=User(user_id=item.seller_id))

    @staticmethod
    def approve(item: Item, admin: User) -> None:
        """管理员审核通过：PENDING_REVIEW → ON_SALE。"""
        if item.status != ItemStatus.PENDING_REVIEW:
            raise ItemError("只有待审核商品可以通过")
        ItemService._update_status(item.item_id, ItemStatus.ON_SALE,
                                   log_action=LogAction.ITEM_REVIEW_PASS,
                                   operator=admin)

    @staticmethod
    def reject(item: Item, admin: User, reason: str) -> None:
        """管理员驳回：PENDING_REVIEW → REVIEW_REJECTED。"""
        if item.status != ItemStatus.PENDING_REVIEW:
            raise ItemError("只有待审核商品可以驳回")
        conn = get_conn()
        try:
            conn.execute(
                "UPDATE items SET status=?, review_note=? WHERE item_id=?",
                (ItemStatus.REVIEW_REJECTED.value, reason, item.item_id),
            )
            conn.commit()
        finally:
            conn.close()
        LogService.record(
            LogAction.ITEM_REVIEW_REJECT, "item", item.item_id,
            operator=admin, after={"status": "REVIEW_REJECTED"}, note=reason,
        )

    @staticmethod
    def mark_violation(item: Item, admin: User, reason: str) -> None:
        """违规下架：任意在售状态 → VIOLATION。"""
        if item.status not in (ItemStatus.ON_SALE, ItemStatus.RESERVED,
                               ItemStatus.PENDING_REVIEW):
            raise ItemError("只有在售/待审核商品可被强制违规下架")
        conn = get_conn()
        try:
            conn.execute(
                "UPDATE items SET status=?, review_note=? WHERE item_id=?",
                (ItemStatus.VIOLATION.value, reason, item.item_id),
            )
            conn.commit()
        finally:
            conn.close()
        LogService.record(
            LogAction.ITEM_VIOLATION, "item", item.item_id,
            operator=admin, after={"status": "VIOLATION"}, note=reason,
        )

    # ---------- 内部工具 ----------
    @staticmethod
    def _update_status(item_id: int, new_status: ItemStatus,
                       log_action: Optional[LogAction] = None,
                       operator: Optional[User] = None) -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = get_conn()
        try:
            conn.execute(
                "UPDATE items SET status=?, updated_at=? WHERE item_id=?",
                (new_status.value, now, item_id),
            )
            conn.commit()
        finally:
            conn.close()
        if log_action:
            LogService.record(
                log_action, "item", item_id, operator=operator,
                after={"status": new_status.value},
            )
