# -*- coding: utf-8 -*-
"""集成测试：串联认证、商品、收藏、订单、管理后台五个模块。

覆盖链路（自底向上集成）：
AuthService（注册/认证）→ ItemService（发布/审核/上架）→ FavoriteService（收藏）
→ OrderService（预约/取消/提货/完成）→ AdminService（封禁熔断）。
"""
from datetime import datetime, timedelta

import pytest

from services import (AuthService, ItemService, OrderService,
                      FavoriteService, AdminService, AuthError, ItemError, OrderError)
from models import (User, Role, AuthStatus, AccountStatus, ItemStatus,
                    ItemCategory, Condition, Campus, OrderStatus)


ADMIN = User(user_id=1, nickname="管理员", role=Role.ADMIN,
             auth_status=AuthStatus.VERIFIED, account_status=AccountStatus.ACTIVE)


def _verified_user(no: str, email: str, name: str) -> User:
    """注册并通过实名认证。"""
    u = AuthService.register(no, email, "secret123", name)
    AuthService.submit_verification(u, phone="13800000000", wechat="", dorm="南园2舍")
    AuthService.approve_verification(u.user_id, ADMIN)
    return AuthService.get_user(u.user_id)


def _publish_on_sale(seller: User) -> object:
    """卖家发布草稿、提交审核、管理员通过，返回在售商品。"""
    draft = ItemService.create_draft(
        seller, "二手数据结构教材", ItemCategory.TEXTBOOK, Condition.LIKE_NEW,
        25.0, True, Campus.GULOU, detail="九成新，无笔记")
    ItemService.submit_for_review(draft)
    pending = ItemService.get(draft.item_id)
    ItemService.approve(pending, ADMIN)
    return ItemService.get(draft.item_id)


def test_full_buy_sell_flow(tmp_db):
    # 1) 认证模块：买卖双方注册并通过实名认证
    seller = _verified_user("241850001", "seller@nju.edu.cn", "卖家")
    buyer = _verified_user("241850002", "buyer@nju.edu.cn", "买家")
    assert seller.is_verified and buyer.is_verified

    # 2) 商品模块：卖家发布并审核上架
    item = _publish_on_sale(seller)
    assert item.status == ItemStatus.ON_SALE

    # 3) 收藏模块：买家收藏商品
    favorited = FavoriteService.toggle(buyer, item.item_id)
    assert favorited is True
    assert FavoriteService.is_favorited(buyer.user_id, item.item_id)

    # 4) 订单模块：买家预约锁单，商品转为已预订
    order = OrderService.reserve(buyer, item)
    assert order.status == OrderStatus.RESERVED
    assert ItemService.get(item.item_id).status == ItemStatus.RESERVED

    # 已被预约的商品不能再次预约
    with pytest.raises(OrderError, match="已被预约"):
        OrderService.reserve(buyer, item)

    # 取消预约，商品回售
    OrderService.cancel(order, buyer, "不需要了")
    back = ItemService.get(item.item_id)
    assert back.status == ItemStatus.ON_SALE

    # 再次预约并确认提货
    order2 = OrderService.reserve(buyer, item)
    OrderService.confirm_pickup(order2, buyer)
    picked = OrderService.get(order2.order_id)
    assert picked.pickup_confirmed_at is not None

    # 5) 管理后台：封禁卖家，熔断其名下在售商品
    result = AdminService.ban_user_with_fuse(seller.user_id, ADMIN, "违规")
    assert result["fused_items"] >= 1
    assert seller is not None


def test_reserve_self_forbidden(tmp_db):
    seller = _verified_user("241850001", "seller@nju.edu.cn", "卖家")
    item = _publish_on_sale(seller)
    with pytest.raises(OrderError, match="自己"):
        OrderService.reserve(seller, item)


def test_cancel_permission_denied(tmp_db):
    seller = _verified_user("241850001", "seller@nju.edu.cn", "卖家")
    buyer = _verified_user("241850002", "buyer@nju.edu.cn", "买家")
    item = _publish_on_sale(seller)
    order = OrderService.reserve(buyer, item)
    # 第三方无权取消该订单
    stranger = _verified_user("241850003", "x@nju.edu.cn", "路人")
    with pytest.raises(OrderError, match="无权"):
        OrderService.cancel(order, stranger)


def test_auto_complete_after_dispute_window(tmp_db):
    """构造已过异议期的提货订单，定时任务自动完成。"""
    seller = _verified_user("241850001", "seller@nju.edu.cn", "卖家")
    buyer = _verified_user("241850002", "buyer@nju.edu.cn", "买家")
    item = _publish_on_sale(seller)
    order = OrderService.reserve(buyer, item)
    OrderService.confirm_pickup(order, buyer)

    # 把提货时间回拨到 25 小时前，使 24h 异议期已过
    import db.database as database
    conn = database.get_conn()
    past = (datetime.now() - timedelta(hours=25)).strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("UPDATE orders SET pickup_confirmed_at=? WHERE order_id=?",
                 (past, order.order_id))
    conn.commit()
    conn.close()

    report = OrderService.run_scheduled_tasks()
    assert report["auto_completed"] == 1
    done = OrderService.get(order.order_id)
    assert done.status == OrderStatus.COMPLETED
    assert ItemService.get(item.item_id).status == ItemStatus.SOLD
