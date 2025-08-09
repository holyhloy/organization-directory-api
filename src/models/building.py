from sqlalchemy import Float, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.base import BaseModel


class Building(BaseModel):
    __tablename__ = "buildings"
    id: Mapped[int] = mapped_column(primary_key=True)
    address: Mapped[str] = mapped_column(String(512), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)

    organizations = relationship("Organization", back_populates="building")
