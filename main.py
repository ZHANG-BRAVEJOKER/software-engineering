# -*- coding: utf-8 -*-
"""校园二手集市 — 桌面应用入口。

运行：python main.py
"""
import os
import sys
import tkinter as tk
from tkinter import messagebox

# 确保可以从 code/ 目录导入
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db import init_db
from ui.widgets import setup_style, PRIMARY, BG, TEXT_DARK, TEXT_GREY
from ui.login_window import LoginWindow
from ui.item_list import ItemListPage
from ui.item_detail import ItemDetailPage
from ui.publish_item import PublishItemPage
from ui.my_items import MyItemsPage
from ui.my_orders import MyOrdersPage
from ui.admin_panel import AdminPanel
from models import User, Role


class App(tk.Tk):
    """主应用：登录后切换底部导航页面。"""

    def __init__(self):
        super().__init__()
        self.title("校园二手集市")
        self.geometry("900x700")
        self.minsize(800, 600)
        self.configure(bg=BG)
        setup_style()

        self.current_user: User | None = None
        self.container = None
        self.nav_bar = None

        self._show_login()

    # ---------- 页面切换 ----------
    def _clear(self):
        if self.container:
            self.container.destroy()
        if self.nav_bar:
            self.nav_bar.destroy()
        self.container = tk.Frame(self, bg=BG)
        self.container.pack(fill="both", expand=True)

    def _show_login(self):
        self._clear()
        LoginWindow(self.container, on_login=self._after_login).pack(
            fill="both", expand=True)

    def _after_login(self, user: User):
        self.current_user = user
        self.title(f"校园二手集市 — {user.nickname}（{user.student_no}）")
        self._show_main()

    def _show_main(self):
        self._clear()
        # 内容区
        content = tk.Frame(self.container, bg=BG)
        content.pack(fill="both", expand=True)
        self.content = content

        # 底部导航
        self.nav_bar = tk.Frame(self.container, bg="white", height=50)
        self.nav_bar.pack(fill="x", side="bottom")
        self.nav_bar.pack_propagate(False)

        tabs = [("大厅", self._tab_hall)]
        if self.current_user.role == Role.ADMIN:
            tabs.append(("管理后台", self._tab_admin))
        else:
            tabs.append(("发布", self._tab_publish))
            tabs.append(("我的商品", self._tab_my_items))
            tabs.append(("我的订单", self._tab_my_orders))
        tabs.append(("退出", self._logout))

        for text, cmd in tabs:
            tk.Button(self.nav_bar, text=text, bg="white", fg=TEXT_DARK,
                      font=("Microsoft YaHei UI", 10), relief="flat",
                      padx=20, pady=10, command=cmd).pack(side="left", padx=4)

        self._tab_hall()

    def _show_page(self, page_factory):
        for w in self.content.winfo_children():
            w.destroy()
        page_factory(self.content)

    # ---------- 各 tab ----------
    def _tab_hall(self):
        self._show_page(
            lambda parent: ItemListPage(
                parent, self.current_user,
                on_open_item=lambda item: self._open_detail(item)).pack(
                    fill="both", expand=True))

    def _open_detail(self, item):
        for w in self.content.winfo_children():
            w.destroy()
        ItemDetailPage(
            self.content, self.current_user, item,
            on_back=self._tab_hall).pack(fill="both", expand=True)

    def _tab_publish(self):
        self._show_page(
            lambda parent: PublishItemPage(
                parent, self.current_user,
                on_done=lambda: (messagebox.showinfo("成功", "商品已提交审核"),
                                  self._tab_hall())).pack(
                    fill="both", expand=True))

    def _tab_my_items(self):
        self._show_page(
            lambda parent: MyItemsPage(
                parent, self.current_user,
                refresh_parent=self._tab_hall).pack(fill="both", expand=True))

    def _tab_my_orders(self):
        self._show_page(
            lambda parent: MyOrdersPage(
                parent, self.current_user,
                refresh_parent=self._tab_hall).pack(fill="both", expand=True))

    def _tab_admin(self):
        self._show_page(
            lambda parent: AdminPanel(
                parent, self.current_user,
                on_refresh_hall=self._tab_hall).pack(fill="both", expand=True))

    def _logout(self):
        self.current_user = None
        self._show_login()


def main():
    init_db()
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
