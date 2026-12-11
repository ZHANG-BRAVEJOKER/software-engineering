# -*- coding: utf-8 -*-
"""我发布的商品列表（卖家视角）。"""
import tkinter as tk
from tkinter import messagebox
from .widgets import BG, CARD_BG, TEXT_DARK, TEXT_GREY, PRIMARY, StatusBadge
from services import ItemService, ItemError
from models import User, ItemStatus


STATUS_MAP = {
    "DRAFT": "草稿",
    "PENDING_REVIEW": "待审核",
    "ON_SALE": "在售",
    "RESERVED": "已预订",
    "SOLD": "已售出",
    "OFF_SHELF": "已下架",
    "REVIEW_REJECTED": "已驳回",
    "VIOLATION": "违规下架",
}


class MyItemsPage(tk.Frame):
    def __init__(self, master, current_user: User, refresh_parent):
        super().__init__(master, bg=BG)
        self.user = current_user
        self.refresh_parent = refresh_parent
        self._build()
        self.refresh()

    def _build(self):
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=16, pady=(12, 4))
        tk.Label(top, text="我发布的", bg=BG, fg=TEXT_DARK,
                  font=("Microsoft YaHei UI", 14, "bold")).pack(side="left")
        tk.Button(top, text="刷新", bg="white", fg=TEXT_DARK, relief="solid",
                   bd=1, font=("Microsoft YaHei UI", 9), padx=8,
                   command=self.refresh).pack(side="right")
        self.container = tk.Frame(self, bg=BG)
        self.container.pack(fill="both", expand=True, padx=12, pady=4)

    def refresh(self):
        for w in self.container.winfo_children():
            w.destroy()
        items = ItemService.list_by_seller(self.user.user_id)
        if not items:
            tk.Label(self.container, text="还没有发布过商品", bg=BG, fg=TEXT_GREY,
                      font=("Microsoft YaHei UI", 11)).pack(pady=40)
            return
        for item in items:
            self._card(item)

    def _card(self, item):
        card = tk.Frame(self.container, bg=CARD_BG, relief="solid", bd=1)
        card.pack(fill="x", pady=4)
        top = tk.Frame(card, bg=CARD_BG)
        top.pack(fill="x", padx=10, pady=(8, 0))
        tk.Label(top, text=item.title, bg=CARD_BG, fg=TEXT_DARK,
                  font=("Microsoft YaHei UI", 11, "bold")).pack(side="left")
        StatusBadge(top, STATUS_MAP[item.status.value]).pack(side="right")

        info = f"¥{item.price:.0f} · {item.condition.value} · {item.campus.value} · {item.created_at}"
        tk.Label(card, text=info, bg=CARD_BG, fg=TEXT_GREY,
                  font=("Microsoft YaHei UI", 9)).pack(anchor="w", padx=10)

        if item.review_note:
            tk.Label(card, text=f"备注：{item.review_note}", bg=CARD_BG,
                      fg="#C62828", font=("Microsoft YaHei UI", 9)).pack(anchor="w", padx=10, pady=2)

        btns = tk.Frame(card, bg=CARD_BG)
        btns.pack(fill="x", padx=10, pady=8)
        # 操作按钮按状态决定
        if item.status in (ItemStatus.DRAFT, ItemStatus.REVIEW_REJECTED,
                            ItemStatus.OFF_SHELF, ItemStatus.VIOLATION):
            tk.Button(btns, text="提交审核", bg=PRIMARY, fg="white", relief="flat",
                       padx=8, pady=2, font=("Microsoft YaHei UI", 9),
                       command=lambda i=item: self._submit(i)).pack(side="left", padx=2)
        if item.status in (ItemStatus.ON_SALE, ItemStatus.RESERVED):
            tk.Button(btns, text="下架", bg="white", fg=TEXT_DARK, relief="solid",
                       bd=1, padx=8, pady=2, font=("Microsoft YaHei UI", 9),
                       command=lambda i=item: self._off_shelf(i)).pack(side="left", padx=2)
            tk.Button(btns, text="改价", bg="white", fg=TEXT_DARK, relief="solid",
                       bd=1, padx=8, pady=2, font=("Microsoft YaHei UI", 9),
                       command=lambda i=item: self._price(i)).pack(side="left", padx=2)

    def _submit(self, item):
        try:
            ItemService.submit_for_review(item)
            messagebox.showinfo("已提交", "等待管理员审核")
            self.refresh()
        except ItemError as e:
            messagebox.showerror("失败", str(e))

    def _off_shelf(self, item):
        if not messagebox.askyesno("确认", "确定下架该商品？"):
            return
        try:
            ItemService.off_shelf(item)
            self.refresh()
        except ItemError as e:
            messagebox.showerror("失败", str(e))

    def _price(self, item):
        new_price = tk.simpledialog.askfloat("改价", f"当前 ¥{item.price:.0f}，新价格：",
                                               minvalue=0, parent=self)
        if new_price is None:
            return
        try:
            ItemService.update_price(item, new_price, item.negotiable)
            self.refresh()
        except ItemError as e:
            messagebox.showerror("失败", str(e))
