# -*- coding: utf-8 -*-
"""管理后台：待审核商品、统计面板、用户封禁。"""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from .widgets import (BG, CARD_BG, TEXT_DARK, TEXT_GREY, PRIMARY,
                        GREEN, RED, StatusBadge)
from services import AdminService, ItemService, AuthService, AuthError, ItemError
from models import User, Item, ItemStatus


class AdminPanel(tk.Frame):
    """管理员后台主面板。"""

    def __init__(self, master, current_user: User, on_refresh_hall=None):
        super().__init__(master, bg=BG)
        self.user = current_user
        self.on_refresh_hall = on_refresh_hall
        self._build()
        self.refresh()

    def _build(self):
        # 统计卡片行
        stats = tk.Frame(self, bg=BG)
        stats.pack(fill="x", padx=16, pady=(12, 8))
        self.stat_labels = {}
        for i, key in enumerate(["users_total", "items_on_sale",
                                  "items_pending", "orders_active", "gmv"]):
            card = tk.Frame(stats, bg=CARD_BG, relief="solid", bd=1)
            card.grid(row=0, column=i, padx=4, sticky="ew")
            stats.grid_columnconfigure(i, weight=1)
            name = {"users_total": "总用户", "items_on_sale": "在售商品",
                    "items_pending": "待审核", "orders_active": "进行中订单",
                    "gmv": "成交总额"}[key]
            tk.Label(card, text=name, bg=CARD_BG, fg=TEXT_GREY,
                     font=("Microsoft YaHei UI", 9)).pack(pady=(8, 0))
            val = tk.Label(card, text="-", bg=CARD_BG, fg=PRIMARY,
                           font=("Microsoft YaHei UI", 16, "bold"))
            val.pack(pady=(0, 8))
            self.stat_labels[key] = val

        # 选项卡：待审核商品 / 待认证用户
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=16, pady=8)

        self.tab_items = tk.Frame(nb, bg=CARD_BG)
        self.tab_users = tk.Frame(nb, bg=CARD_BG)
        nb.add(self.tab_items, text="  待审核商品  ")
        nb.add(self.tab_users, text="  待认证用户  ")

        self._build_items_tab()
        self._build_users_tab()

    def _build_items_tab(self):
        top = tk.Frame(self.tab_items, bg=CARD_BG)
        top.pack(fill="x", padx=8, pady=6)
        tk.Label(top, text="待审核商品列表（通过后自动上架）", bg=CARD_BG,
                 fg=TEXT_DARK, font=("Microsoft YaHei UI", 10, "bold")).pack(side="left")
        tk.Button(top, text="刷新", bg="white", fg=TEXT_DARK, relief="solid",
                  bd=1, font=("Microsoft YaHei UI", 9), padx=8,
                  command=self.refresh).pack(side="right")

        container = tk.Frame(self.tab_items, bg=CARD_BG)
        container.pack(fill="both", expand=True, padx=8, pady=4)
        self.canvas_i = tk.Canvas(container, bg=CARD_BG, highlightthickness=0)
        sb = ttk.Scrollbar(container, orient="vertical",
                            command=self.canvas_i.yview)
        self.items_frame = tk.Frame(self.canvas_i, bg=CARD_BG)
        self.items_frame.bind("<Configure>",
                              lambda e: self.canvas_i.configure(
                                  scrollregion=self.canvas_i.bbox("all")))
        self.canvas_i.create_window((0, 0), window=self.items_frame, anchor="nw")
        self.canvas_i.configure(yscrollcommand=sb.set)
        self.canvas_i.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _build_users_tab(self):
        top = tk.Frame(self.tab_users, bg=CARD_BG)
        top.pack(fill="x", padx=8, pady=6)
        tk.Label(top, text="待实名认证用户", bg=CARD_BG,
                 fg=TEXT_DARK, font=("Microsoft YaHei UI", 10, "bold")).pack(side="left")
        tk.Button(top, text="刷新", bg="white", fg=TEXT_DARK, relief="solid",
                  bd=1, font=("Microsoft YaHei UI", 9), padx=8,
                  command=self.refresh).pack(side="right")

        container = tk.Frame(self.tab_users, bg=CARD_BG)
        container.pack(fill="both", expand=True, padx=8, pady=4)
        self.canvas_u = tk.Canvas(container, bg=CARD_BG, highlightthickness=0)
        sb = ttk.Scrollbar(container, orient="vertical",
                            command=self.canvas_u.yview)
        self.users_frame = tk.Frame(self.canvas_u, bg=CARD_BG)
        self.users_frame.bind("<Configure>",
                              lambda e: self.canvas_u.configure(
                                  scrollregion=self.canvas_u.bbox("all")))
        self.canvas_u.create_window((0, 0), window=self.users_frame, anchor="nw")
        self.canvas_u.configure(yscrollcommand=sb.set)
        self.canvas_u.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def refresh(self):
        self._refresh_stats()
        self._refresh_items()
        self._refresh_users()

    def _refresh_stats(self):
        s = AdminService.dashboard_stats()
        for k, lbl in self.stat_labels.items():
            v = s.get(k, 0)
            if k == "gmv":
                lbl.config(text=f"¥{v:.0f}")
            else:
                lbl.config(text=str(v))

    def _refresh_items(self):
        for w in self.items_frame.winfo_children():
            w.destroy()
        items = ItemService.list_pending_review()
        if not items:
            tk.Label(self.items_frame, text="暂无待审核商品", bg=CARD_BG,
                     fg=TEXT_GREY, font=("Microsoft YaHei UI", 11)).pack(pady=40)
            return
        for item in items:
            self._item_row(item)

    def _item_row(self, item: Item):
        row = tk.Frame(self.items_frame, bg=CARD_BG, relief="solid", bd=1)
        row.pack(fill="x", pady=4, padx=2)

        info = tk.Frame(row, bg=CARD_BG)
        info.pack(side="left", fill="x", expand=True, padx=10, pady=8)
        tk.Label(info, text=item.title, bg=CARD_BG, fg=TEXT_DARK,
                 font=("Microsoft YaHei UI", 11, "bold")).pack(anchor="w")
        sub = f"{item.category.value} · {item.condition.value} · ¥{item.price:.0f} · {item.campus.value}"
        tk.Label(info, text=sub, bg=CARD_BG, fg=TEXT_GREY,
                 font=("Microsoft YaHei UI", 9)).pack(anchor="w", pady=2)
        if item.detail:
            tk.Label(info, text=item.detail[:60], bg=CARD_BG, fg=TEXT_GREY,
                     font=("Microsoft YaHei UI", 8), wraplength=400,
                     justify="left").pack(anchor="w")

        btns = tk.Frame(row, bg=CARD_BG)
        btns.pack(side="right", padx=10, pady=8)
        tk.Button(btns, text="通过", bg=GREEN, fg="white", relief="flat",
                  font=("Microsoft YaHei UI", 9), padx=10,
                  command=lambda i=item: self._approve(i)).pack(side="left", padx=4)
        tk.Button(btns, text="驳回", bg=RED, fg="white", relief="flat",
                  font=("Microsoft YaHei UI", 9), padx=10,
                  command=lambda i=item: self._reject(i)).pack(side="left", padx=4)

    def _refresh_users(self):
        for w in self.users_frame.winfo_children():
            w.destroy()
        users = AdminService.pending_users()
        if not users:
            tk.Label(self.users_frame, text="暂无待认证用户", bg=CARD_BG,
                     fg=TEXT_GREY, font=("Microsoft YaHei UI", 11)).pack(pady=40)
            return
        for u in users:
            self._user_row(u)

    def _user_row(self, u: User):
        row = tk.Frame(self.users_frame, bg=CARD_BG, relief="solid", bd=1)
        row.pack(fill="x", pady=4, padx=2)
        info = tk.Frame(row, bg=CARD_BG)
        info.pack(side="left", fill="x", expand=True, padx=10, pady=8)
        tk.Label(info, text=u.nickname, bg=CARD_BG, fg=TEXT_DARK,
                 font=("Microsoft YaHei UI", 11, "bold")).pack(anchor="w")
        sub = f"学号 {u.student_no} · {u.email}"
        tk.Label(info, text=sub, bg=CARD_BG, fg=TEXT_GREY,
                 font=("Microsoft YaHei UI", 9)).pack(anchor="w", pady=2)

        btns = tk.Frame(row, bg=CARD_BG)
        btns.pack(side="right", padx=10, pady=8)
        tk.Button(btns, text="通过认证", bg=GREEN, fg="white", relief="flat",
                  font=("Microsoft YaHei UI", 9), padx=10,
                  command=lambda us=u: self._approve_user(us)).pack(side="left", padx=4)
        tk.Button(btns, text="封禁", bg=RED, fg="white", relief="flat",
                  font=("Microsoft YaHei UI", 9), padx=10,
                  command=lambda us=u: self._ban_user(us)).pack(side="left", padx=4)

    def _approve(self, item: Item):
        try:
            ItemService.approve(item, self.user)
            messagebox.showinfo("成功", f"已通过：{item.title}")
            self.refresh()
            if self.on_refresh_hall:
                self.on_refresh_hall()
        except (ItemError, AuthError) as e:
            messagebox.showerror("错误", str(e))

    def _reject(self, item: Item):
        reason = tk.simpledialog.askstring("驳回", "驳回原因：", parent=self)
        if reason is None:
            return
        try:
            ItemService.reject(item, self.user, reason or "不符合规定")
            messagebox.showinfo("已驳回", item.title)
            self.refresh()
        except (ItemError, AuthError) as e:
            messagebox.showerror("错误", str(e))

    def _approve_user(self, u: User):
        try:
            AuthService.approve_verification(u.user_id, self.user)
            messagebox.showinfo("成功", f"已认证：{u.nickname}")
            self.refresh()
        except (ItemError, AuthError) as e:
            messagebox.showerror("错误", str(e))

    def _ban_user(self, u: User):
        reason = tk.simpledialog.askstring("封禁", "封禁原因：", parent=self)
        if reason is None:
            return
        if not messagebox.askyesno("确认", f"确定封禁 {u.nickname}？\n其名下商品和订单将被熔断。"):
            return
        try:
            result = AdminService.ban_user_with_fuse(u.user_id, self.user,
                                                       reason or "违规")
            messagebox.showinfo("已封禁",
                                f"熔断商品 {result['fused_items']} 个，订单 {result['fused_orders']} 个")
            self.refresh()
        except (ItemError, AuthError) as e:
            messagebox.showerror("错误", str(e))
