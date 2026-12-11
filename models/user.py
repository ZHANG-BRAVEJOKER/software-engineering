# -*- coding: utf-8 -*-
"""User 实体类：对应 UML 类图中的 User。"""
from dataclasses import dataclass, field
from datetime import datetime
from .enums import Role, AuthStatus, AccountStatus


@dataclass
class User:
    """系统用户。

    Attributes:
        user_id: 主键，自增。
        student_no: 学号，唯一。
        email: 校园邮箱，唯一。
        password_hash: 密码哈希（不存明文）。
        nickname: 昵称。
        phone: 手机号（预约成功后对双方可见）。
        wechat: 微信号（与 phone 至少填一项）。
        dorm: 宿舍地址（仅卖家信息，预约后可见）。
        role: 角色枚举。
        auth_status: 实名认证状态。
        account_status: 账号状态。
        avatar_path: 头像图片路径（可选）。
        created_at: 注册时间。
    """

    user_id: int | None = None
    student_no: str = ""
    email: str = ""
    password_hash: str = ""
    nickname: str = ""
    phone: str = ""
    wechat: str = ""
    dorm: str = ""
    role: Role = Role.GUEST
    auth_status: AuthStatus = AuthStatus.UNVERIFIED
    account_status: AccountStatus = AccountStatus.ACTIVE
    avatar_path: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    @property
    def is_verified(self) -> bool:
        return self.auth_status == AuthStatus.VERIFIED and self.role == Role.STUDENT

    @property
    def is_banned(self) -> bool:
        return self.account_status == AccountStatus.BANNED

    @property
    def is_admin(self) -> bool:
        return self.role == Role.ADMIN

    @property
    def has_contact(self) -> bool:
        """是否已补全联系方式。"""
        return bool(self.phone or self.wechat)

    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "student_no": self.student_no,
            "email": self.email,
            "nickname": self.nickname,
            "phone": self.phone,
            "wechat": self.wechat,
            "dorm": self.dorm,
            "role": self.role.value,
            "auth_status": self.auth_status.value,
            "account_status": self.account_status.value,
            "avatar_path": self.avatar_path,
            "created_at": self.created_at,
        }

    @classmethod
    def from_row(cls, row) -> "User":
        return cls(
            user_id=row[0],
            student_no=row[1],
            email=row[2],
            password_hash=row[3],
            nickname=row[4],
            phone=row[5],
            wechat=row[6],
            dorm=row[7],
            role=Role.from_str(row[8]),
            auth_status=AuthStatus(row[9]),
            account_status=AccountStatus(row[10]),
            avatar_path=row[11] or "",
            created_at=row[12],
        )
