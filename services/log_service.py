# -*- coding: utf-8 -*-
"""操作日志服务：横切关注点，所有关键动作统一留痕。"""
import json
from typing import Optional
from db import get_conn
from models import OperationLog, LogAction, User


class LogService:
    """操作日志的写入与查询。"""

    @staticmethod
    def record(action: LogAction, target_type: str, target_id: int,
               operator: Optional[User] = None,
               before: Optional[dict] = None,
               after: Optional[dict] = None,
               note: str = "") -> int:
        """写一条日志。

        Args:
            action: 动作枚举。
            target_type: "user"/"item"/"order"/"appeal"。
            target_id: 目标对象主键。
            operator: 操作人；None 表示系统（定时任务）。
            before/after: 修改前后的值 dict，自动 JSON 序列化。
            note: 备注。

        Returns:
            新插入的 log_id。
        """
        op_id = operator.user_id if operator else 0
        op_name = operator.nickname if operator else "SYSTEM"
        log = OperationLog(
            operator_id=op_id,
            operator_name=op_name,
            action=action,
            target_type=target_type,
            target_id=target_id,
            before_value=json.dumps(before, ensure_ascii=False) if before else "",
            after_value=json.dumps(after, ensure_ascii=False) if after else "",
            note=note,
        )
        conn = get_conn()
        try:
            cur = conn.execute(
                """INSERT INTO operation_logs
                   (operator_id, operator_name, action, target_type, target_id,
                    before_value, after_value, note, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (log.operator_id, log.operator_name, log.action.value,
                 log.target_type, log.target_id, log.before_value,
                 log.after_value, log.note, log.created_at),
            )
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()

    @staticmethod
    def query(action: Optional[LogAction] = None,
              target_type: Optional[str] = None,
              target_id: Optional[int] = None,
              operator_id: Optional[int] = None,
              limit: int = 200) -> list[OperationLog]:
        """多条件检索日志。"""
        sql = "SELECT * FROM operation_logs WHERE 1=1"
        args: list = []
        if action:
            sql += " AND action = ?"
            args.append(action.value)
        if target_type:
            sql += " AND target_type = ?"
            args.append(target_type)
        if target_id is not None:
            sql += " AND target_id = ?"
            args.append(target_id)
        if operator_id is not None:
            sql += " AND operator_id = ?"
            args.append(operator_id)
        sql += " ORDER BY created_at DESC LIMIT ?"
        args.append(limit)
        conn = get_conn()
        try:
            rows = conn.execute(sql, args).fetchall()
            return [OperationLog.from_row(tuple(r)) for r in rows]
        finally:
            conn.close()
