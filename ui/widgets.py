# -*- coding: utf-8 -*-
"""tkinter 通用组件与主题常量。"""
import tkinter as tk
from tkinter import ttk

# 主题色（与实验二 UI 原型一致）
PRIMARY = "#FF6B35"
PRIMARY_DARK = "#E55A25"
BG = "#F5F6F8"
CARD_BG = "#FFFFFF"
TEXT_DARK = "#1A1A1A"
TEXT_GREY = "#888888"
GREEN = "#2E9E5B"
ORANGE = "#F08C00"
RED = "#E53935"
BORDER = "#E4E6EB"


def setup_style() -> ttk.Style:
    """全局 ttk 样式。"""
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=CARD_BG, relief="solid",
                     borderwidth=1)
    style.configure("TLabel", background=BG, foreground=TEXT_DARK,
                     font=("Microsoft YaHei UI", 10))
    style.configure("Card.TLabel", background=CARD_BG, foreground=TEXT_DARK,
                     font=("Microsoft YaHei UI", 10))
    style.configure("Title.TLabel", background=BG, foreground=TEXT_DARK,
                     font=("Microsoft YaHei UI", 16, "bold"))
    style.configure("Heading.TLabel", background=BG, foreground=TEXT_DARK,
                     font=("Microsoft YaHei UI", 12, "bold"))
    style.configure("Muted.TLabel", background=BG, foreground=TEXT_GREY,
                     font=("Microsoft YaHei UI", 9))
    style.configure("Price.TLabel", background=CARD_BG, foreground=PRIMARY,
                     font=("Microsoft YaHei UI", 13, "bold"))
    style.configure("Accent.TButton", font=("Microsoft YaHei UI", 10),
                     foreground="white", background=PRIMARY, padding=(12, 6))
    style.map("Accent.TButton", background=[("active", PRIMARY_DARK)])
    style.configure("Treeview", font=("Microsoft YaHei UI", 9), rowheight=28)
    return style


class StatusBadge(tk.Label):
    """商品状态彩色标签。"""

    COLORS = {
        "在售": (GREEN, "#E6F4EC"),
        "已预订": (ORANGE, "#FFF3E0"),
        "已售出": (TEXT_GREY, "#F0F0F0"),
        "待审核": (ORANGE, "#FFF8E1"),
        "已驳回": (RED, "#FFEBEE"),
        "违规下架": (RED, "#FFEBEE"),
        "已下架": (TEXT_GREY, "#F0F0F0"),
        "草稿": (TEXT_GREY, "#F5F5F5"),
    }

    def __init__(self, master, text: str, **kw):
        fg, bg = self.COLORS.get(text, (TEXT_GREY, "#F0F0F0"))
        super().__init__(master, text=text, fg=fg, bg=bg,
                          font=("Microsoft YaHei UI", 8),
                          padx=6, pady=2, **kw)
