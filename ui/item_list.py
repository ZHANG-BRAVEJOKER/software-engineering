# -*- coding: utf-8 -*-
"""商品大厅：搜索、筛选、商品卡片列表。"""
import tkinter as tk
from tkinter import ttk
from .widgets import (BG, CARD_BG, TEXT_DARK, TEXT_GREY, PRIMARY,
                        StatusBadge)
from services import ItemService, FavoriteService
from models import Item, User, ItemCategory, Condition, Campus


CATEGORY_MAP = {c.value: c for c in ItemCategory}
CAMPUS_MAP = {c.value: c for c in Campus}


class ItemListPage(tk.Frame):
    """商品大厅页面。"""

    def __init__(self, master, current_user: User, on_open_item):
        super().__init__(master, bg=BG)
        self.user = current_user
        self.on_open_item = on_open_item
        self._build()
        self.refresh()

    def _build(self):
        # 搜索栏
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=16, pady=(12, 6))
        self.kw = tk.StringVar()
        tk.Entry(top, textvariable=self.kw, font=("Microsoft YaHei UI", 10),
                  relief="solid", bd=1).pack(side="left", fill="x",
                                               expand=True, ipady=4, padx=(0, 6))
        tk.Button(top, text="搜索", bg=PRIMARY, fg="white", relief="flat",
                   font=("Microsoft YaHei UI", 9), padx=12,
                   command=self.refresh).pack(side="left")

        # 筛选栏
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=16, pady=4)
        tk.Label(bar, text="分类:", bg=BG, fg=TEXT_GREY,
                  font=("Microsoft YaHei UI", 9)).pack(side="left")
        self.cat_var = tk.StringVar(value="全部")
        ttk.Combobox(bar, textvariable=self.cat_var, state="readonly",
                       values=["全部"] + [c.value for c in ItemCategory],
                       width=8).pack(side="left", padx=(2, 12))
        tk.Label(bar, text="价格:", bg=BG, fg=TEXT_GREY,
                  font=("Microsoft YaHei UI", 9)).pack(side="left")
        self.price_var = tk.StringVar(value="不限")
        ttk.Combobox(bar, textvariable=self.price_var, state="readonly",
                       values=["不限", "0-20", "20-50", "50-100", "100-500", "500+"],
                       width=8).pack(side="left", padx=(2, 12))
        tk.Label(bar, text="校区:", bg=BG, fg=TEXT_GREY,
                  font=("Microsoft YaHei UI", 9)).pack(side="left")
        self.campus_var = tk.StringVar(value="全部")
        ttk.Combobox(bar, textvariable=self.campus_var, state="readonly",
                       values=["全部"] + [c.value for c in Campus],
                       width=10).pack(side="left", padx=(2, 0))
        tk.Button(bar, text="筛选", bg="white", fg=TEXT_DARK, relief="solid",
                   bd=1, font=("Microsoft YaHei UI", 9), padx=8,
                   command=self.refresh).pack(side="left", padx=8)

        # 商品列表（可滚动）
        container = tk.Frame(self, bg=BG)
        container.pack(fill="both", expand=True, padx=12, pady=8)
        self.canvas = tk.Canvas(container, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(container, orient="vertical",
                             command=self.canvas.yview)
        self.list_frame = tk.Frame(self.canvas, bg=BG)
        self.list_frame.bind("<Configure>",
                               lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _parse_price(self):
        v = self.price_var.get()
        if v == "不限":
            return 0, 99999
        if v == "0-20":
            return 0, 20
        if v == "20-50":
            return 20, 50
        if v == "50-100":
            return 50, 100
        if v == "100-500":
            return 100, 500
        if v == "500+":
            return 500, 99999
        return 0, 99999

    def refresh(self):
        for w in self.list_frame.winfo_children():
            w.destroy()
        min_p, max_p = self._parse_price()
        cat = None if self.cat_var.get() == "全部" else self.cat_var.get()
        campus = None if self.campus_var.get() == "全部" else self.campus_var.get()
        items = ItemService.list_on_sale(
            keyword=self.kw.get().strip(), category=cat,
            min_price=min_p, max_price=max_p, campus=campus)
        if not items:
            tk.Label(self.list_frame, text="暂无商品", bg=BG, fg=TEXT_GREY,
                      font=("Microsoft YaHei UI", 11)).pack(pady=60)
            return
        for item in items:
            self._card(item)

    def _card(self, item: Item):
        card = tk.Frame(self.list_frame, bg=CARD_BG, relief="solid", bd=1)
        card.pack(fill="x", pady=4, padx=4)

        # 左：占位图（用色块代替）
        ph = tk.Frame(card, bg="#E8ECF1", width=80, height=80)
        ph.pack(side="left", padx=10, pady=10)
        ph.pack_propagate(False)
        tk.Label(ph, text=item.category.value[:2], bg="#E8ECF1", fg=TEXT_GREY,
                  font=("Microsoft YaHei UI", 14, "bold")).pack(expand=True)

        # 中：信息
        mid = tk.Frame(card, bg=CARD_BG)
        mid.pack(side="left", fill="x", expand=True, pady=8)
        tk.Label(mid, text=item.title, bg=CARD_BG, fg=TEXT_DARK,
                  font=("Microsoft YaHei UI", 11, "bold")).pack(anchor="w")
        info = f"{item.condition.value} · {item.campus.value}"
        tk.Label(mid, text=info, bg=CARD_BG, fg=TEXT_GREY,
                  font=("Microsoft YaHei UI", 9)).pack(anchor="w", pady=2)
        tk.Label(mid, text=f"¥{item.price:.0f}", bg=CARD_BG, fg=PRIMARY,
                  font=("Microsoft YaHei UI", 13, "bold")).pack(anchor="w")

        # 右：状态 + 打开按钮
        right = tk.Frame(card, bg=CARD_BG)
        right.pack(side="right", padx=10, pady=10)
        status_text = {"ON_SALE": "在售", "RESERVED": "已预订",
                      "SOLD": "已售出"}.get(item.status.value, item.status.value)
        StatusBadge(right, status_text).pack()
        tk.Button(right, text="查看", bg=PRIMARY, fg="white", relief="flat",
                   font=("Microsoft YaHei UI", 9), padx=8,
                   command=lambda i=item: self.on_open_item(i)).pack(pady=4)
