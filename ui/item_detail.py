# -*- coding: utf-8 -*-
"""商品详情页。"""
import tkinter as tk
from tkinter import messagebox
from .widgets import (BG, CARD_BG, TEXT_DARK, TEXT_GREY, PRIMARY,
                        PRIMARY_DARK, GREEN, StatusBadge)
from services import (ItemService, OrderService, FavoriteService,
                          AuthService, OrderError, FavoriteError)
from models import Item, User, ItemStatus


class ItemDetailPage(tk.Frame):
    """商品详情。"""

    def __init__(self, master, current_user: User, item: Item, on_back):
        super().__init__(master, bg=BG)
        self.user = current_user
        self.item = item
        self.on_back = on_back
        self._build()

    def _build(self):
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=12, pady=8)
        tk.Button(top, text="← 返回", bg=BG, fg=TEXT_DARK, relief="flat",
                    font=("Microsoft YaHei UI", 10),
                    command=self.on_back).pack(side="left")

        # 主卡片
        card = tk.Frame(self, bg=CARD_BG, relief="solid", bd=1)
        card.pack(fill="x", padx=12, pady=6)

        # 占位大图
        banner = tk.Frame(card, bg="#E8ECF1", height=160)
        banner.pack(fill="x")
        banner.pack_propagate(False)
        tk.Label(banner, text=self.item.category.value, bg="#E8ECF1",
                  fg=TEXT_GREY, font=("Microsoft YaHei UI", 20, "bold")).pack(expand=True)

        body = tk.Frame(card, bg=CARD_BG)
        body.pack(fill="x", padx=16, pady=12)

        tk.Label(body, text=self.item.title, bg=CARD_BG, fg=TEXT_DARK,
                  font=("Microsoft YaHei UI", 14, "bold")).pack(anchor="w")

        price_row = tk.Frame(body, bg=CARD_BG)
        price_row.pack(fill="x", pady=6)
        tk.Label(price_row, text=f"¥{self.item.price:.0f}", bg=CARD_BG,
                  fg=PRIMARY, font=("Microsoft YaHei UI", 18, "bold")).pack(side="left")
        if self.item.negotiable:
            tk.Label(price_row, text="  可议价", bg=CARD_BG, fg=TEXT_GREY,
                      font=("Microsoft YaHei UI", 10)).pack(side="left", pady=6)

        meta = f"成色：{self.item.condition.value}    位置：{self.item.campus.value}"
        tk.Label(body, text=meta, bg=CARD_BG, fg=TEXT_GREY,
                  font=("Microsoft YaHei UI", 10)).pack(anchor="w")

        seller = AuthService.get_user(self.item.seller_id)
        seller_text = f"卖家：{seller.nickname if seller else '?'}（已认证）" if seller and seller.is_verified else "卖家：未认证"
        tk.Label(body, text=seller_text, bg=CARD_BG, fg=TEXT_GREY,
                  font=("Microsoft YaHei UI", 9)).pack(anchor="w", pady=(2, 8))

        tk.Label(body, text="描述：", bg=CARD_BG, fg=TEXT_DARK,
                  font=("Microsoft YaHei UI", 10, "bold")).pack(anchor="w")
        tk.Label(body, text=self.item.detail or "（无描述）", bg=CARD_BG,
                  fg=TEXT_DARK, font=("Microsoft YaHei UI", 10),
                  wraplength=420, justify="left").pack(anchor="w", pady=(0, 10))

        # 联系方式提示
        tk.Label(body, text="联系方式（预约成功后可见）", bg=CARD_BG, fg=TEXT_GREY,
                  font=("Microsoft YaHei UI", 9)).pack(anchor="w")

        # 底部按钮
        btns = tk.Frame(self, bg=BG)
        btns.pack(fill="x", padx=12, pady=12)
        self.fav_var = tk.StringVar()
        self._refresh_fav()
        tk.Button(btns, textvariable=self.fav_var, bg="white", fg=TEXT_DARK,
                   relief="solid", bd=1, font=("Microsoft YaHei UI", 10),
                   padx=16, pady=8, command=self._toggle_fav).pack(side="left")
        tk.Button(btns, text="立即预约（锁单48h）", bg=PRIMARY, fg="white",
                   relief="flat", font=("Microsoft YaHei UI", 11, "bold"),
                   padx=24, pady=8, command=self._reserve).pack(side="right")

    def _refresh_fav(self):
        if FavoriteService.is_favorited(self.user.user_id, self.item.item_id):
            self.fav_var.set("★ 已收藏")
        else:
            self.fav_var.set("☆ 收藏")

    def _toggle_fav(self):
        try:
            is_fav = FavoriteService.toggle(self.user, self.item.item_id)
            self.fav_var.set("★ 已收藏" if is_fav else "☆ 收藏")
        except FavoriteError as e:
            messagebox.showwarning("收藏失败", str(e))

    def _reserve(self):
        if not self.user.is_verified:
            messagebox.showinfo("需要认证", "请先完成实名认证再预约")
            return
        if self.item.status != ItemStatus.ON_SALE:
            messagebox.showinfo("提示", "该商品当前不可预约")
            return
        if not messagebox.askyesno("确认预约",
                                      f"确定预约《{self.item.title}》？\n预约后48h内完成线下交接。"):
            return
        try:
            OrderService.reserve(self.user, self.item)
            messagebox.showinfo("预约成功",
                                  f"已锁单！\n请在48h内联系卖家（{self.item.campus.value}）线下交接。")
            self.on_back()
        except OrderError as e:
            messagebox.showerror("预约失败", str(e))
