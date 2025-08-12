from typing import List
from pydantic import BaseModel, ConfigDict
from src.schemas.building import BuildingOut
from src.schemas.activity import ActivityOut

class PhoneOut(BaseModel):
    id: int
    number: str

    model_config = ConfigDict(from_attributes=True)

class OrganizationOut(BaseModel):
    id: int
    name: str
    building: BuildingOut
    phones: List[PhoneOut] = []
    activities: List[ActivityOut] = []

    model_config = ConfigDict(from_attributes=True)

class OrganizationWithDistance(BaseModel):
    organization: OrganizationOut
    distance_m: float
