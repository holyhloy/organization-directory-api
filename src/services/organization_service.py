from typing import List, Optional, Tuple
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.organization import Organization, organization_activity
from src.models.building import Building
from src.models.activity import Activity
from src.models.phone import Phone
from src.services.activity_service import get_activity_subtree_ids
from src.utils.geo import bbox_for_radius, haversine_m

# --- 1) список зданий
async def list_buildings(session: AsyncSession, limit: int = 100, offset: int = 0) -> List[Building]:
    stmt = select(Building).limit(limit).offset(offset)
    res = await session.execute(stmt)
    return res.scalars().all()

# --- 2) организации в конкретном здании
async def get_organizations_in_building(session: AsyncSession, building_id: int,
                                        limit: int = 100, offset: int = 0) -> List[Organization]:
    stmt = (
        select(Organization)
        .where(Organization.building_id == building_id)
        .options(
            selectinload(Organization.phones),
            selectinload(Organization.activities),
            selectinload(Organization.building),
        )
        .limit(limit)
        .offset(offset)
    )
    res = await session.execute(stmt)
    return res.scalars().all()

# --- 3) организации по виду деятельности (только указанный вид)
async def get_organizations_by_activity_exact(session: AsyncSession, activity_id: int,
                                              limit: int = 100, offset: int = 0) -> List[Organization]:
    stmt = (
        select(Organization)
        .join(organization_activity, Organization.id == organization_activity.c.organization_id)
        .where(organization_activity.c.activity_id == activity_id)
        .options(
            selectinload(Organization.phones),
            selectinload(Organization.activities),
            selectinload(Organization.building),
        )
        .distinct()
        .limit(limit)
        .offset(offset)
    )
    res = await session.execute(stmt)
    return res.scalars().all()

# --- 4) организации по виду деятельности с учётом вложенности (поддерево)
async def get_organizations_by_activity_with_subtree(session: AsyncSession, activity_id: int,
                                                     max_depth: int = 3, limit: int = 100, offset: int = 0) -> List[Organization]:
    # получаем список id активностей: корень + дети до max_depth
    activity_ids = await get_activity_subtree_ids(session, activity_id, max_depth=max_depth)
    if not activity_ids:
        return []
    stmt = (
        select(Organization)
        .join(organization_activity, Organization.id == organization_activity.c.organization_id)
        .where(organization_activity.c.activity_id.in_(activity_ids))
        .options(
            selectinload(Organization.phones),
            selectinload(Organization.activities),
            selectinload(Organization.building),
        )
        .distinct()
        .limit(limit)
        .offset(offset)
    )
    res = await session.execute(stmt)
    return res.scalars().all()

# --- 5) поиск организаций по названию (ILIKE)
async def search_organizations_by_name(session: AsyncSession, q: str, limit: int = 100, offset: int = 0) -> List[Organization]:
    if not q:
        return []
    stmt = (
        select(Organization)
        .where(Organization.name.ilike(f"%{q}%"))
        .options(
            selectinload(Organization.building),
            selectinload(Organization.phones),
            selectinload(Organization.activities),
        )
        .limit(limit)
        .offset(offset)
    )
    res = await session.execute(stmt)
    return res.scalars().all()

# --- 6) детали организации по ID (включая phones, building, activities)
async def get_organization_by_id(session: AsyncSession, org_id: int) -> Optional[Organization]:
    stmt = (
        select(Organization)
        .where(Organization.id == org_id)
        .options(
            selectinload(Organization.building),
            selectinload(Organization.phones),
            selectinload(Organization.activities),
        )
    )
    res = await session.execute(stmt)
    return res.scalar_one_or_none()

# --- 7) организации в квадрате/прямоугольнике (bbox)
async def get_organizations_in_bbox(session: AsyncSession,
                                    min_lat: float, min_lng: float,
                                    max_lat: float, max_lng: float,
                                    limit: int = 100, offset: int = 0) -> List[Organization]:
    # JOIN Building + WHERE bounding box
    stmt = (
        select(Organization)
        .join(Building, Organization.building_id == Building.id)
        .where(
            and_(
                Building.latitude >= min_lat,
                Building.latitude <= max_lat,
                Building.longitude >= min_lng,
                Building.longitude <= max_lng,
            )
        )
        .options(
            selectinload(Organization.building),
            selectinload(Organization.phones),
            selectinload(Organization.activities),
        )
        .limit(limit)
        .offset(offset)
    )
    res = await session.execute(stmt)
    return res.scalars().all()

# --- 8) организации в радиусе (метры) — bbox + точный haversine
async def get_organizations_in_radius(session: AsyncSession,
                                      lat: float, lng: float,
                                      radius_m: float,
                                      limit: int = 100, offset: int = 0) -> List[Tuple[Organization, float]]:
    """
    Возвращает список (Organization, distance_m) — расстояние в метрах от точки.
    Алгоритм:
      1) получаем bbox для radius (функция bbox_for_radius)
      2) делаем SQL выборку по bbox (быстрая)
      3) в Python считаем точное расстояние haversine и фильтруем по radius
    """
    min_lat, min_lng, max_lat, max_lng = bbox_for_radius(lat, lng, radius_m)

    # предварительная фильтрация по bbox (JOIN Building нужен для доступа к координатам)
    stmt = (
        select(Organization)
        .join(Building, Organization.building_id == Building.id)
        .where(
            and_(
                Building.latitude >= min_lat,
                Building.latitude <= max_lat,
                Building.longitude >= min_lng,
                Building.longitude <= max_lng,
            )
        )
        .options(
            selectinload(Organization.building),
            selectinload(Organization.phones),
            selectinload(Organization.activities),
        )
        .limit(1000)  # safety cap; затем применим limit/offset after filtering
    )
    res = await session.execute(stmt)
    candidates = res.scalars().all()

    results: List[Tuple[Organization, float]] = []
    for org in candidates:
        b = org.building
        if b is None:
            continue
        dist = haversine_m(lat, lng, b.latitude, b.longitude)
        if dist <= radius_m:
            results.append((org, dist))

    # Сортируем по расстоянию
    results.sort(key=lambda x: x[1])

    # применим limit/offset
    sliced = results[offset: offset + limit]
    return sliced
