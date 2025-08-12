import pytest
import pytest_asyncio
from httpx import AsyncClient

from src.models.building import Building
from src.models.organization import Organization
from src.models.activity import Activity
from src.models.phone import Phone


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
async def test_api_list_buildings(async_client: AsyncClient, async_session, api_key_header):
    response = await async_client.get("/api/v1/buildings", headers=api_key_header)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    if data:
        item = data[0]
        assert "id" in item and "address" in item and "latitude" in item and "longitude" in item


@pytest.mark.asyncio
async def test_api_orgs_in_building(async_client: AsyncClient, async_session, api_key_header):
    building = (await async_session.execute(Building.__table__.select().limit(1))).first()
    if not building:
        pytest.skip("No buildings in DB")
    building_id = building[0]

    response = await async_client.get(f"/api/v1/buildings/{building_id}/organizations", headers=api_key_header)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    for org in data:
        assert "id" in org and "name" in org


@pytest.mark.asyncio
async def test_api_orgs_by_activity(async_client: AsyncClient, async_session, api_key_header):
    activity = (await async_session.execute(Activity.__table__.select().limit(1))).first()
    if not activity:
        pytest.skip("No activities in DB")
    activity_id = activity[0]

    response = await async_client.get(f"/api/v1/activities/{activity_id}/organizations?include_subtree=true",
                                      headers=api_key_header)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)

    response2 = await async_client.get(f"/api/v1/activities/{activity_id}/organizations?include_subtree=false",
                                       headers=api_key_header)
    assert response2.status_code == 200
    data2 = response2.json()
    assert isinstance(data2, list)


@pytest.mark.asyncio
async def test_api_search_organizations(async_client: AsyncClient, async_session, api_key_header):
    q = "Test"
    response = await async_client.get(f"/api/v1/organizations/search?q={q}", headers=api_key_header)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    for org in data:
        assert "id" in org and "name" in org
        assert q.lower() in org["name"].lower()


@pytest.mark.asyncio
async def test_api_organizations_in_bbox(async_client: AsyncClient, async_session, api_key_header):
    building = (await async_session.execute(Building.__table__.select().limit(1))).first()
    if not building:
        pytest.skip("No buildings in DB")
    b = building
    min_lat = b.latitude - 0.01
    max_lat = b.latitude + 0.01
    min_lng = b.longitude - 0.01
    max_lng = b.longitude + 0.01

    url = f"/api/v1/organizations/in_bbox?min_lat={min_lat}&min_lng={min_lng}&max_lat={max_lat}&max_lng={max_lng}"
    response = await async_client.get(url, headers=api_key_header)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_api_organizations_nearby(async_client: AsyncClient, async_session, api_key_header):
    building = (await async_session.execute(Building.__table__.select().limit(1))).first()
    if not building:
        pytest.skip("No buildings in DB")
    b = building
    lat = b.latitude
    lng = b.longitude
    radius_m = 1000

    url = f"/api/v1/organizations/nearby?lat={lat}&lng={lng}&radius_m={radius_m}"
    response = await async_client.get(url, headers=api_key_header)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    for item in data:
        assert "organization" in item
        assert "distance_m" in item
        assert isinstance(item["distance_m"], float)


@pytest.mark.asyncio
async def test_api_get_organization(async_client: AsyncClient, async_session, api_key_header):
    org = (await async_session.execute(Organization.__table__.select().limit(1))).first()
    if not org:
        pytest.skip("No organizations in DB")
    org_id = org[0]

    response = await async_client.get(f"/api/v1/organizations/{org_id}", headers=api_key_header)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == org_id
    assert "name" in data

    response_404 = await async_client.get("/api/v1/organizations/99999999", headers=api_key_header)
    assert response_404.status_code == 404
