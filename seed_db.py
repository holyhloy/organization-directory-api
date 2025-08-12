import asyncio

from src.db.base import BaseModel
from src.db.session import Session, engine
from src.models.activity import Activity
from src.models.building import Building
from src.models.organization import Organization
from src.models.phone import Phone


async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(BaseModel.metadata.drop_all)
        await conn.run_sync(BaseModel.metadata.create_all)

    async with Session() as session:
        # здания
        b1 = Building(address="г. Москва, ул. Ленина 1, офис 3", latitude=55.7558, longitude=37.6176)
        b2 = Building(address="г. Москва, ул. Блюхера 32/1", latitude=55.75, longitude=37.6)
        session.add_all([b1, b2])
        await session.commit()

        # дерево деятельностей
        food = Activity(name="Еда")
        meat = Activity(name="Мясная продукция", parent=food)
        dairy = Activity(name="Молочная продукция", parent=food)
        cars = Activity(name="Автомобили")
        trucks = Activity(name="Грузовые", parent=cars)
        passenger = Activity(name="Легковые")
        parts = Activity(name="Запчасти", parent=passenger)
        access = Activity(name="Аксессуары", parent=passenger)

        session.add_all([food, meat, dairy, cars, trucks, passenger, parts, access])
        await session.commit()

        # организации
        o1 = Organization(name='ООО "Рога и Копыта"', building=b2, activities=[meat, dairy])
        o1.phones = [Phone(number="2-222-222"), Phone(number="8-923-666-13-13")]
        o2 = Organization(name="Молочная ферма", building=b1, activities=[dairy])
        o2.phones = [Phone(number="3-333-333")]
        session.add_all([o1, o2])
        await session.commit()
        print("Seed done")


asyncio.run(seed())
