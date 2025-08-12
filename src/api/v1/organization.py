from typing import List
from fastapi import APIRouter, Depends, Query, HTTPException

from src.api.v1.dependencies import SessionDep, verify_api_key
from src.services.organization_service import (
    list_buildings,
    get_organizations_in_building,
    get_organizations_by_activity_exact,
    get_organizations_by_activity_with_subtree,
    get_organizations_in_bbox,
    get_organizations_in_radius,
    get_organization_by_id,
    search_organizations_by_name,
)
from src.schemas.organization import OrganizationOut, OrganizationWithDistance
from src.schemas.building import BuildingOut

router = APIRouter(prefix="/api/v1", dependencies=[Depends(verify_api_key)])


# --- Список зданий
@router.get("/buildings", response_model=list[BuildingOut])
async def api_list_buildings(
        session: SessionDep,
        limit: int = Query(100, ge=1, le=1000),
        offset: int = Query(0, ge=0)
):
    buildings = await list_buildings(session, limit=limit, offset=offset)
    return [
        BuildingOut.model_validate(building, from_attributes=True)
        for building in buildings
    ]


# --- Список организаций в здании
@router.get("/buildings/{building_id}/organizations", response_model=List[OrganizationOut])
async def api_orgs_in_building(session: SessionDep,
                               building_id: int,
                               limit: int = Query(100, ge=1, le=1000),
                               offset: int = Query(0, ge=0)):
    orgs = await get_organizations_in_building(session, building_id, limit=limit, offset=offset)
    return orgs


# --- Список организаций по activity id (точно по виду)
@router.get("/activities/{activity_id}/organizations", response_model=List[OrganizationOut])
async def api_orgs_by_activity(activity_id: int,
                               session: SessionDep,
                               include_subtree: bool = Query(True),
                               limit: int = Query(100, ge=1, le=1000),
                               offset: int = Query(0, ge=0)):
    if include_subtree:
        orgs = await get_organizations_by_activity_with_subtree(session, activity_id, max_depth=3, limit=limit,
                                                                offset=offset)
    else:
        orgs = await get_organizations_by_activity_exact(session, activity_id, limit=limit, offset=offset)
    return orgs


# --- Поиск организаций по названию
@router.get("/organizations/search", response_model=List[OrganizationOut])
async def api_search_organizations(
        session: SessionDep,
        q: str = Query(..., min_length=1),
        limit: int = Query(100, ge=1, le=1000),
        offset: int = Query(0, ge=0)):
    orgs = await search_organizations_by_name(session, q, limit=limit, offset=offset)
    return orgs


# --- Организации в bbox
@router.get("/organizations/in_bbox", response_model=List[OrganizationOut])
async def api_organizations_in_bbox(
        session: SessionDep,
        min_lat: float = Query(...),
        min_lng: float = Query(...),
        max_lat: float = Query(...),
        max_lng: float = Query(...),
        limit: int = Query(100, ge=1, le=1000),
        offset: int = Query(0, ge=0)):
    orgs = await get_organizations_in_bbox(session, min_lat, min_lng, max_lat, max_lng, limit=limit, offset=offset)
    return orgs


# --- Организации в радиусе
@router.get("/organizations/nearby", response_model=List[OrganizationWithDistance])
async def api_organizations_nearby(
        session: SessionDep,
        lat: float = Query(...), lng: float = Query(...),
        radius_m: float = Query(..., gt=0),
        limit: int = Query(100, ge=1, le=1000),
        offset: int = Query(0, ge=0)):
    found = await get_organizations_in_radius(session, lat, lng, radius_m, limit=limit, offset=offset)
    # found: list[ (org, distance_m) ]
    response = []
    for org, dist in found:
        response.append({
            "organization": org,
            "distance_m": float(dist),
        })
    # Pydantic модель OrganizationWithDistance ожидает {"organization": OrganizationOut, "distance_m": float}
    return response


# --- Получить организацию по ID
@router.get("/organizations/{org_id}", response_model=OrganizationOut)
async def api_get_organization(org_id: int, session: SessionDep):
    org = await get_organization_by_id(session, org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organization not found")
    return org
