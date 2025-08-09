from sqlalchemy import Column, ForeignKey, Integer, Table

from src.db.base import BaseModel

organization_activity = Table(
    "organization_activity",
    BaseModel.metadata,
    Column("organization_id", ForeignKey("organizations.id"), primary_key=True),
    Column("activity_id", ForeignKey("activities.id"), primary_key=True),
)
