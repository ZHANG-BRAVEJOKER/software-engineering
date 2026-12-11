# -*- coding: utf-8 -*-
"""我的预约（买家）+ 我的卖出（卖家）。"""
import tkinter as tk
from tkinter import ttk, messagebox
from .widgets import BG, CARD_BG, TEXT_DARK, TEXT_GREY, PRIMARY, GREEN, RED
from services import OrderService, ItemService, OrderError
from models import User, OrderStatus, CancelType


STATUS_TEXT = {
    "RESERVED": "进行中",
    "COMPLETED": "已完成",
    "CANCELLED": "已取消",
}


class MyOrdersPage(tk.Frame):
    """买家视角的预约列表。"""

    def __init__(self, master, current_user: User, refresh_parent):
        super().__init__(master, bg=BG)
        self.user = current_user
        self.refresh_parent = refresh_parent
        self._build()
        self.refresh()

    def _build(self):
        tk.Label(self, text="我的预约", bg=BG, fg=TEXT_DARK,
                  font=("Microsoft YaHei UI", 14, "bold")).pack(anchor="w", padx=16, pady=(12, 8))
        self.container = tk.Frame(self, bg=BG)
        self.container.pack(fill="both", expand=True, padx=12, pady=4)

    def refresh(self):
        for w in self.container.winfo_children():
            w.destroy()
        orders = OrderService.list_by_user(self.user.user_id, as_buyer=True)
        if not orders:
            tk.Label(self.container, text="暂无预约记录", bg=BG, fg=TEXT_GREY,
                      font=("Microsoft YaHei UI", 11)).pack(pady=40)
            return
        for order in orders:
            self._card(order)

    def _card(self, order):
        item = ItemService.get(order.item_id)
        card = tk.Frame(self.container, bg=CARD_BG, relief="solid", bd=1)
        card.pack(fill="x", pady=4)

        left = tk.Frame(card, bg=CARD_BG)
        left.pack(side="left", fill="x", expand=True, padx=10, pady=8)
        title = item.title if item else f"商品#{order.item_id}"
        tk.Label(left, text=title, bg=CARD_BG, fg=TEXT_DARK,
                  font=("Microsoft YaHei UI", 11, "bold")).pack(anchor="w")
        tk.Label(left, text=f"预约时间：{order.reserved_at}", bg=CARD_BG,
                  fg=TEXT_GREY, font=("Microsoft YaHei UI", 9)).pack(anchor="w")
        if order.status == OrderStatus.RESERVED:
            remain = order.remaining_hours
            if order.pickup_confirmed_at:
                hint = f"已提货，等待卖家确认（剩余 {remain:.1f}h）"
                color = GREEN
            else:
                hint = f"锁单倒计时：{remain:.1f}h"
                color = PRIMARY
            tk.Label(left, text=hint, bg=CARD_BG, fg=color,
                      font=("Microsoft YaHei UI", 9)).pack(anchor="w")
        else:
            tk.Label(left, text=STATUS_TEXT[order.status.value], bg=CARD_BG,
                      fg=TEXT_GREY, font=("Microsoft YaHei UI", 9)).pack(anchor="w")

        right = tk.Frame(card, bg=CARD_BG)
        right.pack(side="right", padx=10, pady=8)
        if order.status == OrderStatus.RESERVED:
            if not order.pickup_confirmed_at:
                tk.Button(right, text="我已提货", bg=GREEN, fg="white", relief="flat",
                           padx=8, pady=4, font=("Microsoft YaHei UI", 9),
                           command=lambda o=order: self._pickup(o)).pack(side="left", padx=4)
            tk.Button(right, text="取消预约", bg=RED, fg="white", relief="flat",
                       padx=8, pady=4, font=("Microsoft YaHei UI", 9),
                       command=lambda o=order: self._cancel(o)).pack(side="left", padx=4)

    def _pickup(self, order):
        if not messagebox.askyesno("确认提货", "确认已线下拿到商品？\n确认后进入24h卖家异议期。"):
            return
        try:
            OrderService.confirm_pickup(order, self.user)
            self.refresh()
        except OrderError as e:
            messagebox.showerror("失败", str(e))

    def _cancel(self, order):
        reason = tk.simpledialog.askstring("取消原因", "请输入取消原因：", parent=self)
        if reason is None:
            return
        try:
            OrderService.cancel(order, self.user, reason or "")
            self.refresh()
        except OrderError as e:
            messagebox.showerror("失败", str(e))


class MySalesPage(tk.Frame):
    """卖家视角的订单列表（别人预约我的商品）。"""

    def __init__(self, master, current_user: User):
        super().__init__(master, bg=BG)
        self.user = current_user
        self._build()
        self.refresh()

    def _build(self):
        tk.Label(self, text="我的卖出（买家预约记录）", bg=BG, fg=TEXT_DARK,
                  font=("Microsoft YaHei UI", 14, "bold")).pack(anchor="w", padx=16, pady=(12, 8))
        self.container = tk.Frame(self, bg=BG)
        self.container.pack(fill="both", expand=True, padx=12, pady=4)

    def refresh(self):
        for w in self.container.winfo_children():
            w.destroy()
        orders = OrderService.list_by_user(self.user.user_id, as_buyer=False)
        if not orders:
            tk.Label(self.container, text="暂无卖出记录", bg=BG, fg=TEXT_GREY,
                      font=("Microsoft YaHei UI", 11)).pack(pady=40)
            return
        for order in orders:
            item = ItemService.get(order.item_id)
            card = tk.Frame(self.container, bg=CARD_BG, relief="solid", bd=1)
            card.pack(fill="x", pady=4)
            tk.Label(card, text=item.title if item else f"#{order.item_id}",
                      bg=CARD_BG, fg=TEXT_DARK,
                      font=("Microsoft YaHei UI", 11, "bold")).pack(anchor="w", padx=10, pady=(8, 0))
            tk.Label(card, text=f"状态：{STATUS_TEXT[order.status.value]}    时间：{order.reserved_at}",
                      bg=CARD_BG, fg=TEXT_GREY, font=("Microsoft YaHei UI", 9)).pack(anchor="w", padx=10, pady=(0, 8))
