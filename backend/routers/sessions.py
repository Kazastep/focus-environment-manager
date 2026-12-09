""" Файл sessions с временной логикой и роутем, 
позже переедет в v1/и файлы моделей и роута и логики.
"""
from fastapi import APIRouter, status, Response, HTTPException
from fastapi.responses import JSONResponse

from datetime import datetime, timezone

from backend.pydantic.models import Session, SessionCreate, SessionResponse
from sqlalchemy import insert, update
from backend.storage import sessions_db # Временное хранилище

from database.models import sessions_table
from database.database import async_session_factory

# Роутер сущности
router = APIRouter(prefix="/sessions")

@router.get("", status_code= status.HTTP_200_OK)
async def get_sessions():
    """ Возвращение базу данных сессий. """
    return sessions_db


@router.get("/{session_id}", status_code= status.HTTP_200_OK)
async def get_session(session_id:int):
    """
    Получение сессии по айдишнику.
    С проверкой на существование.
    С конфликтом поднимает 404.
    """
    if session_id not in sessions_db:
        return JSONResponse({}, status_code= status.HTTP_404_NOT_FOUND)
    return sessions_db[session_id]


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
    Завершение сессии, по ID, если нет то 404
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


@router.put("/{session_id}", status_code= status.HTTP_200_OK)
async def put_session(session_id:int, session:Session):
    """ 
    Изменение сущности по айди с проверкой на существование.
    При ошибке, поднимится 404.
    """
    if session_id not in sessions_db:
        return JSONResponse({}, status_code=status.HTTP_404_NOT_FOUND)
    
    session.session_id = session_id
    sessions_db[session_id] = session
    return session


@router.delete("/{session_id}", status_code= status.HTTP_204_NO_CONTENT)
async def delete_session(session_id:int):
    """ 
    Удаление сессии по айди с проверкой на существование с поднятием 404.
    При успешном удалении вернется 204.
    """
    if session_id not in sessions_db:
        return JSONResponse({}, status_code= status.HTTP_404_NOT_FOUND)
    
    sessions_db.pop(session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)