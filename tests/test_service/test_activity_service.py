import pytest
from src.services.activity_service import (
    get_activity_parent_chain_length,
    create_activity,
    get_activity_subtree_ids,
    MAX_ACTIVITY_DEPTH
)
from src.models.activity import Activity


@pytest.mark.asyncio
async def test_get_activity_parent_chain_length_root(async_session):
    root = Activity(name="Root")
    async_session.add(root)
    await async_session.commit()

    depth = await get_activity_parent_chain_length(async_session, root.id)
    assert depth == 1


@pytest.mark.asyncio
async def test_get_activity_parent_chain_length_with_parents(async_session):
    root = Activity(name="Root")
    child = Activity(name="Child", parent=root)
    grandchild = Activity(name="GrandChild", parent=child)
    async_session.add_all([root, child, grandchild])
    await async_session.commit()

    depth = await get_activity_parent_chain_length(async_session, grandchild.id)
    assert depth == 3


@pytest.mark.asyncio
async def test_create_activity_success(async_session):
    root = Activity(name="Root")
    async_session.add(root)
    await async_session.commit()

    new_act = await create_activity(async_session, name="Child", parent_id=root.id)
    assert new_act.id is not None
    assert new_act.parent_id == root.id
    assert new_act.name == "Child"


@pytest.mark.asyncio
async def test_create_activity_parent_not_found(async_session):
    with pytest.raises(ValueError, match="Parent activity not found"):
        await create_activity(async_session, name="Orphan", parent_id=999)


@pytest.mark.asyncio
async def test_create_activity_exceeds_max_depth(async_session):
    # создаем цепочку максимальной глубины
    root = Activity(name="Root")
    child1 = Activity(name="Child1", parent=root)
    child2 = Activity(name="Child2", parent=child1)
    async_session.add_all([root, child1, child2])
    await async_session.commit()

    # Пытаемся добавить четвёртый уровень
    with pytest.raises(ValueError, match=f"Cannot create activity: depth would exceed {MAX_ACTIVITY_DEPTH}"):
        await create_activity(async_session, name="TooDeep", parent_id=child2.id)


@pytest.mark.asyncio
async def test_get_activity_subtree_ids(async_session):
    # Строим дерево
    root = Activity(name="Root")
    child1 = Activity(name="Child1", parent=root)
    child2 = Activity(name="Child2", parent=root)
    grandchild = Activity(name="GrandChild", parent=child1)
    async_session.add_all([root, child1, child2, grandchild])
    await async_session.commit()

    ids = await get_activity_subtree_ids(async_session, root.id, max_depth=3)

    # Должны получить root + всех потомков
    expected_ids = {root.id, child1.id, child2.id, grandchild.id}
    assert set(ids) == expected_ids
