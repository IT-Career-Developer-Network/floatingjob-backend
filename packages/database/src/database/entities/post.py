from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database.base import BaseEntity


class Post(BaseEntity):
    __tablename__ = "posts"

    title: Mapped[str] = mapped_column("title", String(200), nullable=False)
    content: Mapped[str] = mapped_column("content", Text(), nullable=False)
