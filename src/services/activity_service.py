from typing import List, Optional
from sqlalchemy import select, literal
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.activity import Activity

MAX_ACTIVITY_DEPTH = 3  # ограничение максимальной глубины

async def get_activity_parent_chain_length(session: AsyncSession, activity_id: int) -> int:
    """
    Возвращает глубину (количество узлов) вверх от given activity_id до корня (включая саму ноду).
    Если activity_id не найден — возбуждает NoneError (или возвращает 0).
    """
    depth = 0
    cur_id = activity_id
    while cur_id is not None:
        row = await session.get(Activity, cur_id)
        if row is None:
            break
        depth += 1
        cur_id = row.parent_id
        # safety guard
        if depth > 1000:
            break
    return depth


async def create_activity(session: AsyncSession, name: str, parent_id: Optional[int] = None) -> Activity:
    """
    Создать активность с проверкой глубины (максимум MAX_ACTIVITY_DEPTH).
    """
    if parent_id:
        parent = await session.get(Activity, parent_id)
        if parent is None:
            raise ValueError("Parent activity not found")
        # посчитаем глубину вверх
        depth = 1
        cur_parent = parent
        while cur_parent and cur_parent.parent_id is not None:
            depth += 1
            cur_parent = await session.get(Activity, cur_parent.parent_id)
            if depth >= MAX_ACTIVITY_DEPTH:
                break
        if depth + 1 > MAX_ACTIVITY_DEPTH:
            raise ValueError(f"Cannot create activity: depth would exceed {MAX_ACTIVITY_DEPTH}")
    new = Activity(name=name, parent_id=parent_id)
    session.add(new)
    await session.commit()
    await session.refresh(new)
    return new


async def get_activity_subtree_ids(session: AsyncSession, root_id: int, max_depth: int = MAX_ACTIVITY_DEPTH) -> List[int]:
    """
    Возвращает список id активностей: root + все дочерние активности до уровня max_depth.
    Использует рекурсивный CTE и возвращает список int.
    """
    activities_tbl = Activity.__table__

    # базовый уровень: корень (depth = 1)
    base = select(
        activities_tbl.c.id,
        activities_tbl.c.parent_id,
        literal(1).label("depth"),
    ).where(activities_tbl.c.id == root_id)

    rec = base.cte(name="activity_tree", recursive=True)

    child = select(
        activities_tbl.c.id,
        activities_tbl.c.parent_id,
        (rec.c.depth + 1).label("depth"),
    ).where(activities_tbl.c.parent_id == rec.c.id).where(rec.c.depth < max_depth)

    # Объединяем
    rec = rec.union_all(child)

    q = select(rec.c.id).select_from(rec)
    result = await session.execute(q)
    ids = result.scalars().all()
    # возвращаем уникальные id (на всякий случай)
    return list(dict.fromkeys(ids))
