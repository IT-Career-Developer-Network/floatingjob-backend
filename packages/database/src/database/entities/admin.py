from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from database.base import BaseEntity


class Admin(BaseEntity):
    __tablename__ = "admins"

    email: Mapped[str] = mapped_column("email", String(255), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column("password_hash", String(255), nullable=False)
