# -*- coding: utf-8 -*-
"""收藏服务。"""
from typing import Optional
from db import get_conn
from models import Favorite, Item, User, ItemStatus
from .item_service import ItemService


class FavoriteError(Exception):
    """收藏相关错误。"""


class FavoriteService:
    """收藏：不修改商品状态，仅记录用户偏好。"""

    MAX_FAV = 100  # 每个用户收藏上限

    @staticmethod
    def toggle(user: User, item_id: int) -> bool:
        """切换收藏状态。返回切换后是否已收藏。"""
        conn = get_conn()
        try:
            row = conn.execute(
                "SELECT fav_id FROM favorites WHERE user_id=? AND item_id=?",
                (user.user_id, item_id)).fetchone()
            if row:
                conn.execute("DELETE FROM favorites WHERE fav_id=?", (row["fav_id"],))
                conn.commit()
                return False
            # 检查上限
            cnt = conn.execute(
                "SELECT COUNT(*) AS c FROM favorites WHERE user_id=?",
                (user.user_id,)).fetchone()["c"]
            if cnt >= FavoriteService.MAX_FAV:
                raise FavoriteError(f"收藏已达上限 {FavoriteService.MAX_FAV} 件")
            conn.execute(
                "INSERT INTO favorites (user_id, item_id, created_at) VALUES (?,?,datetime('now','localtime'))",
                (user.user_id, item_id),
            )
            conn.commit()
            return True
        finally:
            conn.close()

    @staticmethod
    def is_favorited(user_id: int, item_id: int) -> bool:
        conn = get_conn()
        try:
            row = conn.execute(
                "SELECT fav_id FROM favorites WHERE user_id=? AND item_id=?",
                (user_id, item_id)).fetchone()
            return row is not None
        finally:
            conn.close()

    @staticmethod
    def list_mine(user_id: int) -> list[tuple[Item, str]]:
        """返回 (商品, 失效标签) 列表。"""
        conn = get_conn()
        try:
            rows = conn.execute(
                """SELECT i.* FROM items i
                   JOIN favorites f ON f.item_id = i.item_id
                   WHERE f.user_id=? ORDER BY f.created_at DESC""",
                (user_id,)).fetchall()
            result = []
            for r in rows:
                item = Item.from_row(tuple(r))
                tag = ""
                if item.status == ItemStatus.SOLD:
                    tag = "已售出"
                elif item.status in (ItemStatus.OFF_SHELF, ItemStatus.VIOLATION,
                                     ItemStatus.REVIEW_REJECTED):
                    tag = "已失效"
                result.append((item, tag))
            return result
        finally:
            conn.close()
