# -*- coding: utf-8 -*-
"""发布商品 / 编辑商品。"""
import tkinter as tk
from tkinter import ttk, messagebox
from .widgets import BG, CARD_BG, TEXT_DARK, TEXT_GREY, PRIMARY
from services import ItemService, ItemError
from models import User, Item, ItemCategory, Condition, Campus


class PublishItemPage(tk.Frame):
    """发布新商品表单。"""

    def __init__(self, master, current_user: User, on_done):
        super().__init__(master, bg=BG)
        self.user = current_user
        self.on_done = on_done
        self._build()

    def _build(self):
        tk.Label(self, text="发布新商品", bg=BG, fg=TEXT_DARK,
                  font=("Microsoft YaHei UI", 14, "bold")).pack(anchor="w", padx=16, pady=(12, 8))

        form = tk.Frame(self, bg=CARD_BG, relief="solid", bd=1)
        form.pack(fill="x", padx=16, pady=4)

        self.title_var = self._row(form, "标题 *", 0)
        self.cat_var = tk.StringVar(value=ItemCategory.TEXTBOOK.value)
        self._combo(form, "分类 *", 1, self.cat_var,
                     [c.value for c in ItemCategory])
        self.cond_var = tk.StringVar(value=Condition.LIKE_NEW.value)
        self._combo(form, "成色", 2, self.cond_var, [c.value for c in Condition])
        self.price_var = self._row(form, "价格（元，>=0）", 3)
        self.nego_var = tk.BooleanVar(value=False)
        tk.Checkbutton(form, text="可议价", variable=self.nego_var,
                         bg=CARD_BG, font=("Microsoft YaHei UI", 9)
                         ).grid(row=4, column=0, columnspan=2, sticky="w", padx=10, pady=4)
        self.camp_var = tk.StringVar(value=Campus.GULOU.value)
        self._combo(form, "自提校区", 5, self.camp_var, [c.value for c in Campus])

        tk.Label(form, text="详细描述", bg=CARD_BG, fg=TEXT_DARK,
                  font=("Microsoft YaHei UI", 10)).grid(row=6, column=0, sticky="w", padx=10, pady=(8, 0))
        self.detail_txt = tk.Text(form, width=50, height=4, font=("Microsoft YaHei UI", 9),
                                    relief="solid", bd=1)
        self.detail_txt.grid(row=7, column=0, columnspan=2, padx=10, pady=(2, 10))

        btns = tk.Frame(form, bg=CARD_BG)
        btns.grid(row=8, column=0, columnspan=2, pady=10)
        tk.Button(btns, text="存草稿", bg="white", fg=TEXT_DARK, relief="solid",
                    bd=1, padx=16, pady=6,
                    command=lambda: self._submit(save_draft=True)).pack(side="left", padx=6)
        tk.Button(btns, text="提交审核", bg=PRIMARY, fg="white", relief="flat",
                    padx=16, pady=6, font=("Microsoft YaHei UI", 10, "bold"),
                    command=lambda: self._submit(save_draft=False)).pack(side="left", padx=6)

        tk.Label(self, text="提交后进入管理员审核，24h 内完成", bg=BG, fg=TEXT_GREY,
                  font=("Microsoft YaHei UI", 9)).pack(anchor="w", padx=16, pady=6)

    def _row(self, parent, label, row):
        tk.Label(parent, text=label, bg=CARD_BG, fg=TEXT_DARK,
                  font=("Microsoft YaHei UI", 10)).grid(row=row * 2, column=0, sticky="w", padx=10, pady=(8, 0))
        var = tk.StringVar()
        tk.Entry(parent, textvariable=var, width=40, font=("Microsoft YaHei UI", 10),
                   relief="solid", bd=1).grid(row=row * 2 + 1, column=0, columnspan=2,
                                                padx=10, pady=(2, 8), ipady=3)
        return var

    def _combo(self, parent, label, row, var, values):
        tk.Label(parent, text=label, bg=CARD_BG, fg=TEXT_DARK,
                  font=("Microsoft YaHei UI", 10)).grid(row=row * 2, column=0, sticky="w", padx=10, pady=(8, 0))
        ttk.Combobox(parent, textvariable=var, values=values, state="readonly",
                       width=18).grid(row=row * 2 + 1, column=0, columnspan=2,
                                        padx=10, sticky="w", pady=(2, 8))

    def _submit(self, save_draft: bool):
        try:
            price = float(self.price_var.get())
        except ValueError:
            messagebox.showerror("错误", "价格必须是数字")
            return
        try:
            item = ItemService.create_draft(
                self.user,
                title=self.title_var.get().strip(),
                category=ItemCategory(self.cat_var.get()),
                condition_=Condition(self.cond_var.get()),
                price=price,
                negotiable=self.nego_var.get(),
                campus=Campus(self.camp_var.get()),
                detail=self.detail_txt.get("1.0", "end").strip(),
            )
            if not save_draft:
                ItemService.submit_for_review(item)
                messagebox.showinfo("已提交", "商品已提交审核，24h 内完成")
            else:
                messagebox.showinfo("已存草稿", "可在「我发布的」中继续编辑")
            self.on_done()
        except ItemError as e:
            messagebox.showerror("发布失败", str(e))
