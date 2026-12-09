"""
API для управления рабочими сессиями.
Использует FastAPI, SQLAlchemy Core и PostgreSQL.
"""
from fastapi import APIRouter, status, Response, HTTPException

from datetime import datetime, timezone

from backend.pydantic.models import     SessionCreate, SessionResponse, SessionUpdate
from sqlalchemy import insert, update, select, delete

from database.models import sessions_table
from database.database import async_session_factory

# Роутер сущности
router = APIRouter(prefix="/sessions")

@router.get("", response_model=list[SessionResponse], status_code= status.HTTP_200_OK)
async def get_sessions() -> list[SessionResponse]:
    """ Возвращение базу данных сессий. """
    stmt = select(sessions_table)

    async with async_session_factory() as db:
        res = await db.execute(stmt)
        sessions = res.mappings().all()
    return [SessionResponse(**row) for row in sessions]


@router.get("/{session_id}", response_model=SessionResponse, status_code= status.HTTP_200_OK)
async def get_session(session_id:int) -> SessionResponse:
    """
    Получение сессии по айдишнику.
    С проверкой на существование.
    С конфликтом поднимает 404.
    """
    stmt = (select(sessions_table)
            .where(sessions_table.c.session_id == session_id)
            )

    async with async_session_factory() as db:
        res = await db.execute(stmt)
        session = res.mappings().one_or_none()

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Сессия не найдена"
        )

    return SessionResponse(**session)


@router.post("", response_model=SessionResponse, status_code= status.HTTP_201_CREATED)
async def post_session(session:SessionCreate) -> SessionResponse:
    """ 
    Создаёт рабочую сессию в PostgreSQL.
    ID генерируется автоматически, время начала устанавливает backend.
    """
    started_at = datetime.now(timezone.utc).replace(tzinfo=None)

    stmt = (insert(sessions_table).values(
            user_id = session.user_id,
            name = session.name,
            started_at = started_at
        )
        .returning(sessions_table)
    )

    async with async_session_factory.begin() as db:
        res= await db.execute(stmt)
        created_session = res.mappings().one()

    return SessionResponse(**created_session)


@router.post("/{session_id}/stop", response_model=SessionResponse, status_code= status.HTTP_200_OK)
async def stop_session(session_id:int) -> SessionResponse:
    """
    Завершение сессии, по ID, если нет то 404.
    """
    ended_at = datetime.now(timezone.utc).replace(tzinfo=None)
    stmt = (update(sessions_table).values(
            ended_at = ended_at
        )
        .where(
            sessions_table.c.session_id == session_id,
            sessions_table.c.ended_at.is_(None)
        )
        .returning(sessions_table)
    )

    async with async_session_factory.begin() as db:
        res = await db.execute(stmt)
        updated_session = res.mappings().one_or_none()

    if updated_session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Активная сессия не найдена"
        )

    return SessionResponse(**updated_session)



@router.put("/{session_id}", response_model=SessionResponse, status_code=status.HTTP_200_OK)
async def put_session(session_id: int, session: SessionUpdate) -> SessionResponse:
    """
    Обновляет название рабочей сессии по ID.
    Если сессия отсутствует, возвращает 404.
    """

    stmt = (
        update(sessions_table)
        .where(sessions_table.c.session_id == session_id)
        .values(name=session.name)
        .returning(sessions_table)
    )

    async with async_session_factory.begin() as db:
        res = await db.execute(stmt)
        updated_session = res.mappings().one_or_none()

    if updated_session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Сессия не найдена"
        )

    return SessionResponse(**updated_session)


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(session_id: int) -> Response:
    """
    Удаляет рабочую сессию из PostgreSQL.
    Если сессия отсутствует, возвращает 404.
    """

    stmt = (
        delete(sessions_table)
        .where(sessions_table.c.session_id == session_id)
        .returning(sessions_table.c.session_id)
    )

    async with async_session_factory.begin() as db:
        res = await db.execute(stmt)
        deleted_session_id = res.scalar_one_or_none()

    if deleted_session_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Сессия не найдена"
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
