from typing import Optional
from pydantic import BaseModel, ConfigDict


class ActivityOut(BaseModel):
    id: int
    name: str
    parent_id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)
