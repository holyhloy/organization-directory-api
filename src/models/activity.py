from typing import List, Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.base import BaseModel


class Activity(BaseModel):
    __tablename__ = "activities"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    parent_id: Mapped[Optional[int]] = mapped_column(ForeignKey("activities.id"), nullable=True)

    parent = relationship("Activity", remote_side=[id], back_populates="children")
    children: Mapped[List["Activity"]] = relationship("Activity", back_populates="parent",
                                                      cascade="all, delete-orphan")

    # организации через ассоциативную таблицу (определена в association.py)
