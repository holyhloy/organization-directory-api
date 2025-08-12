import pytest
import pytest_asyncio

from src.models.organization import Organization
from src.models.building import Building
from src.models.activity import Activity
from src.models.phone import Phone
from src.services.organization_service import (
    list_buildings,
    get_organizations_in_building,
    get_organizations_by_activity_exact,
    get_organizations_by_activity_with_subtree,
    search_organizations_by_name,
    get_organization_by_id,
    get_organizations_in_bbox,
    get_organizations_in_radius,
)
from src.services.activity_service import get_activity_subtree_ids
from src.utils.geo import haversine_m

@pytest_asyncio.fixture(autouse=True)
async def db_filling(async_session):
    b1 = Building(address="г. Москва, ул. Ленина 1, офис 3", latitude=55.7558, longitude=37.6176)
    b2 = Building(address="г. Москва, ул. Блюхера 32/1", latitude=55.75, longitude=37.6)
    async_session.add_all([b1, b2])
    await async_session.commit()

    # дерево деятельностей
    food = Activity(name="Еда")
    meat = Activity(name="Мясная продукция", parent=food)
    dairy = Activity(name="Молочная продукция", parent=food)
    cars = Activity(name="Автомобили")
    trucks = Activity(name="Грузовые", parent=cars)
    passenger = Activity(name="Легковые")
    parts = Activity(name="Запчасти", parent=passenger)
    access = Activity(name="Аксессуары", parent=passenger)

    async_session.add_all([food, meat, dairy, cars, trucks, passenger, parts, access])
    await async_session.commit()

    # организации
    o1 = Organization(name='ООО "Рога и Копыта"', building=b2, activities=[meat, dairy])
    o1.phones = [Phone(number="2-222-222"), Phone(number="8-923-666-13-13")]
    o2 = Organization(name="Молочная ферма", building=b1, activities=[dairy])
    o2.phones = [Phone(number="3-333-333")]
    async_session.add_all([o1, o2])
    await async_session.commit()


@pytest.mark.asyncio
async def test_list_buildings(async_session):
    buildings = await list_buildings(async_session, limit=10, offset=0)
    assert isinstance(buildings, list)
    for b in buildings:
        assert isinstance(b, Building)
        assert hasattr(b, 'address')
        assert hasattr(b, 'latitude')
        assert hasattr(b, 'longitude')

@pytest.mark.asyncio
async def test_get_organizations_in_building(async_session):
    # Возьмём первый building из базы для теста
    buildings = await list_buildings(async_session, limit=1)
    assert buildings
    building_id = buildings[0].id
    orgs = await get_organizations_in_building(async_session, building_id, limit=5)
    assert isinstance(orgs, list)
    for org in orgs:
        assert isinstance(org, Organization)
        assert org.building.id == building_id
        assert isinstance(org.phones, list)
        assert isinstance(org.activities, list)

@pytest.mark.asyncio
async def test_get_organizations_by_activity_exact(async_session):
    # Получим первый activity из БД
    stmt = await async_session.execute(Activity.__table__.select().limit(1))
    activity_row = stmt.first()
    if not activity_row:
        pytest.skip("No activity in DB")
    activity_id = activity_row[0]

    orgs = await get_organizations_by_activity_exact(async_session, activity_id, limit=5)
    assert isinstance(orgs, list)
    for org in orgs:
        assert isinstance(org, Organization)
        # Проверим, что среди activities у организации есть искомая активность
        activity_ids = [act.id for act in org.activities]
        assert activity_id in activity_ids

@pytest.mark.asyncio
async def test_get_organizations_by_activity_with_subtree(async_session):
    # Получим первый activity
    stmt = await async_session.execute(Activity.__table__.select().limit(1))
    activity_row = stmt.first()
    if not activity_row:
        pytest.skip("No activity in DB")
    activity_id = activity_row[0]

    orgs = await get_organizations_by_activity_with_subtree(async_session, activity_id, max_depth=3, limit=5)
    assert isinstance(orgs, list)
    for org in orgs:
        assert isinstance(org, Organization)
        # Проверка на наличие хотя бы одной активности из поддерева
        subtree_ids = await get_activity_subtree_ids(async_session, activity_id)
        org_activity_ids = [act.id for act in org.activities]
        assert any(aid in subtree_ids for aid in org_activity_ids)

@pytest.mark.asyncio
async def test_search_organizations_by_name(async_session):
    # Добавим уникальное название или выберем существующее
    search_term = "ООО"  # или более специфичное, если есть в тестовых данных
    orgs = await search_organizations_by_name(async_session, search_term, limit=5)
    assert isinstance(orgs, list)
    for org in orgs:
        assert isinstance(org, Organization)
        assert search_term.lower() in org.name.lower()

@pytest.mark.asyncio
async def test_get_organization_by_id(async_session):
    # Получим существующую организацию из БД
    stmt = await async_session.execute(Organization.__table__.select().limit(1))
    org_row = stmt.first()
    if not org_row:
        pytest.skip("No organization in DB")
    org_id = org_row[0]

    org = await get_organization_by_id(async_session, org_id)
    assert org is not None
    assert isinstance(org, Organization)
    assert org.id == org_id
    assert hasattr(org, 'building')
    assert hasattr(org, 'phones')
    assert hasattr(org, 'activities')

@pytest.mark.asyncio
async def test_get_organizations_in_bbox(async_session):
    # Используем координаты из существующего здания
    buildings = await list_buildings(async_session, limit=1)
    if not buildings:
        pytest.skip("No buildings in DB")
    b = buildings[0]
    min_lat = b.latitude - 0.01
    max_lat = b.latitude + 0.01
    min_lng = b.longitude - 0.01
    max_lng = b.longitude + 0.01

    orgs = await get_organizations_in_bbox(async_session, min_lat, min_lng, max_lat, max_lng, limit=5)
    assert isinstance(orgs, list)
    for org in orgs:
        assert isinstance(org, Organization)
        lat = org.building.latitude
        lng = org.building.longitude
        assert min_lat <= lat <= max_lat
        assert min_lng <= lng <= max_lng

@pytest.mark.asyncio
async def test_get_organizations_in_radius(async_session):
    buildings = await list_buildings(async_session, limit=1)
    if not buildings:
        pytest.skip("No buildings in DB")
    b = buildings[0]
    lat = b.latitude
    lng = b.longitude
    radius_m = 5000  # 5 км

    results = await get_organizations_in_radius(async_session, lat, lng, radius_m, limit=5)
    assert isinstance(results, list)
    for org, dist in results:
        assert isinstance(org, Organization)
        assert isinstance(dist, float)
        # расстояние не должен превышать radius
        assert dist <= radius_m
        # расстояние соответствует геометрии
        calc_dist = haversine_m(lat, lng, org.building.latitude, org.building.longitude)
        assert abs(calc_dist - dist) < 1e-2

