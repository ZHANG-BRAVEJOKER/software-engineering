# -*- coding: utf-8 -*-
"""登录 / 注册窗口。"""
import tkinter as tk
from tkinter import messagebox
from .widgets import PRIMARY, BG, TEXT_DARK, TEXT_GREY
from services import AuthService, AuthError
from models import User


class LoginWindow(tk.Frame):
    """登录与注册选项卡窗口。"""

    def __init__(self, master, on_login):
        super().__init__(master, bg=BG)
        self.master = master
        self.on_login = on_login
        self._build()

    def _build(self):
        # 标题
        tk.Label(self, text="校园二手集市", bg=BG, fg=TEXT_DARK,
                  font=("Microsoft YaHei UI", 22, "bold")).pack(pady=(50, 4))
        tk.Label(self, text="Campus Second-Hand Market", bg=BG, fg=TEXT_GREY,
                  font=("Microsoft YaHei UI", 10)).pack(pady=(0, 30))

        # 选项卡
        nb = tk.ttk.Notebook(self)
        nb.pack(padx=40, pady=10, fill="x")

        self.login_tab = tk.Frame(nb, bg="white")
        self.reg_tab = tk.Frame(nb, bg="white")
        nb.add(self.login_tab, text="  登录  ")
        nb.add(self.reg_tab, text="  注册  ")
        self._build_login()
        self._build_register()

    def _build_login(self):
        f = self.login_tab
        self.lg_no = self._entry(f, "学号", 0)
        self.lg_pw = self._entry(f, "密码", 1, show="*")
        tk.Button(f, text="登 录", bg=PRIMARY, fg="white",
                   font=("Microsoft YaHei UI", 11, "bold"),
                   relief="flat", padx=10, pady=6,
                   command=self._do_login).grid(row=2, column=0, columnspan=2,
                                                  pady=(20, 20), sticky="ew")

    def _build_register(self):
        f = self.reg_tab
        self.rg_no = self._entry(f, "学号（如 241850002）", 0)
        self.rg_email = self._entry(f, "校园邮箱", 1)
        self.rg_name = self._entry(f, "昵称", 2)
        self.rg_pw = self._entry(f, "密码（至少6位）", 3, show="*")
        self.rg_pw2 = self._entry(f, "确认密码", 4, show="*")
        tk.Button(f, text="注 册", bg=PRIMARY, fg="white",
                   font=("Microsoft YaHei UI", 11, "bold"),
                   relief="flat", padx=10, pady=6,
                   command=self._do_register).grid(row=5, column=0, columnspan=2,
                                                    pady=(20, 20), sticky="ew")

    def _entry(self, parent, label, row, show=""):
        tk.Label(parent, text=label, bg="white", fg=TEXT_DARK,
                  font=("Microsoft YaHei UI", 10)).grid(row=row * 2, column=0,
                                                          sticky="w", padx=10, pady=(10, 0))
        var = tk.StringVar()
        tk.Entry(parent, textvariable=var, show=show, width=32,
                  font=("Microsoft YaHei UI", 10), relief="solid", bd=1
                  ).grid(row=row * 2 + 1, column=0, columnspan=2,
                          padx=10, pady=(2, 10), ipady=4)
        return var

    def _do_login(self):
        no = self.lg_no.get().strip()
        pw = self.lg_pw.get()
        if not no or not pw:
            messagebox.showwarning("提示", "请输入学号和密码")
            return
        try:
            user = AuthService.login(no, pw)
            self.on_login(user)
        except AuthError as e:
            messagebox.showerror("登录失败", str(e))

    def _do_register(self):
        no = self.rg_no.get().strip()
        email = self.rg_email.get().strip()
        name = self.rg_name.get().strip()
        pw = self.rg_pw.get()
        pw2 = self.rg_pw2.get()
        if not all([no, email, name, pw]):
            messagebox.showwarning("提示", "请填写完整信息")
            return
        if pw != pw2:
            messagebox.showerror("错误", "两次密码不一致")
            return
        try:
            AuthService.register(no, email, pw, name)
            messagebox.showinfo("注册成功",
                                  f"欢迎 {name}！\n请在登录后提交实名认证。")
            self.lg_no.set(no)
        except AuthError as e:
            messagebox.showerror("注册失败", str(e))
