# -*- coding: utf-8 -*-
"""pytest 公共 fixture：每个用例使用独立临时 SQLite 数据库。"""
import os
import sys

# 先把项目根目录加入 sys.path，再导入业务模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import db.database as database


@pytest.fixture()
def tmp_db(monkeypatch, tmp_path):
    """把数据库路径指向临时目录并初始化表结构。"""
    db_file = str(tmp_path / "test.db")
    monkeypatch.setattr(database, "DB_PATH", db_file)
    database.init_db(db_file)
    yield db_file
