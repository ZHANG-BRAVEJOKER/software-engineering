# -*- coding: utf-8 -*-
"""实验四植入缺陷样例（仅用于静态分析工具检出能力对比，不属于生产功能）。

每条缺陷标注 CWE 与缺陷类型，便于在 true_positive.json / false_positive.json
中核对各工具是否正确检出。本文件中的函数不作为系统可运行功能调用。
"""
import hashlib
import sqlite3
from typing import Optional

from models import User, Item  # noqa: F401


# D1 [CWE-476] 空指针解引用：get_user 可能返回 None，未判空即访问属性
def get_user_nickname(uid: int) -> str:
    from services.auth_service import AuthService
    user: Optional[User] = AuthService.get_user(uid)
    return user.nickname  # 未判空，user 为 None 时抛 AttributeError


# D2 [CWE-772] 资源泄漏：文件句柄未关闭（对应内存/句柄泄漏）
def read_config_leak(path: str) -> str:
    f = open(path, encoding="utf-8")  # 未使用 with，也未 close
    return f.read()


# D3 [CWE-674 关联] 可变默认参数：默认列表在函数定义时创建一次，跨调用共享
def add_item(lst: list, item: list = []):  # noqa: B006
    lst.append(item)
    return lst


# D4 [CWE-327] 使用已被破解的弱哈希算法 md5 做口令摘要
def weak_hash(password: str) -> str:
    return hashlib.md5(password.encode()).hexdigest()


# D5 [CWE-89] SQL 注入：f-string 拼接外部关键字到查询语句
def search_items(keyword: str):
    conn = sqlite3.connect(":memory:")
    sql = f"SELECT * FROM items WHERE title LIKE '%{keyword}%'"
    return conn.execute(sql).fetchall()


# D6 [CWE-95] eval 直接执行外部输入字符串
def unsafe_eval(expr: str):
    return eval(expr)  # noqa: P103


# D7 [CWE-396] 过宽异常捕获：裸 except Exception 吞掉所有异常
def blind_exception():
    try:
        return 1 / 0
    except Exception:
        return None


# D8 [CWE-476] 链式解引用：item 可能为 None，detail 可能为 None
def item_title(item: Optional[Item]) -> str:
    return item.detail.title
