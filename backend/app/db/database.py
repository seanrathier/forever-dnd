"""Database connection and session management using SQLAlchemy async."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, String, Text, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./game.db")

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class GameSessionRow(Base):
    """SQLAlchemy model for game sessions."""

    __tablename__ = "game_sessions"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    status = Column(String, default="lobby")
    config_json = Column(Text, default="{}")
    current_turn = Column(Integer, default=0)
    player_ids_json = Column(Text, default="[]")
    npc_ids_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class CharacterRow(Base):
    """SQLAlchemy model for characters (PCs and NPCs)."""

    __tablename__ = "characters"

    id = Column(String, primary_key=True)
    game_session_id = Column(String, nullable=False)
    data_json = Column(Text, nullable=False)  # Full Character model as JSON


class WorldStateRow(Base):
    """SQLAlchemy model for world state."""

    __tablename__ = "world_states"

    game_session_id = Column(String, primary_key=True)
    data_json = Column(Text, nullable=False)  # Full WorldState model as JSON


class TurnRecordRow(Base):
    """SQLAlchemy model for turn history."""

    __tablename__ = "turn_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    game_session_id = Column(String, nullable=False)
    turn_number = Column(Integer, nullable=False)
    data_json = Column(Text, nullable=False)  # Full TurnRecord model as JSON


async def init_db() -> None:
    """Create all tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncSession:
    """Get a database session."""
    async with async_session() as session:
        return session


# ---- CRUD helpers ----

async def save_game_session_row(session: AsyncSession, game_id: str, data: dict) -> None:
    """Upsert a game session row."""
    existing = await session.get(GameSessionRow, game_id)
    if existing:
        existing.name = data.get("name", existing.name)
        existing.status = data.get("status", existing.status)
        existing.config_json = json.dumps(data.get("config", {}))
        existing.current_turn = data.get("current_turn", existing.current_turn)
        existing.player_ids_json = json.dumps(data.get("player_ids", []))
        existing.npc_ids_json = json.dumps(data.get("npc_ids", []))
        existing.updated_at = datetime.now(timezone.utc)
    else:
        row = GameSessionRow(
            id=game_id,
            name=data.get("name", ""),
            status=data.get("status", "lobby"),
            config_json=json.dumps(data.get("config", {})),
            current_turn=data.get("current_turn", 0),
            player_ids_json=json.dumps(data.get("player_ids", [])),
            npc_ids_json=json.dumps(data.get("npc_ids", [])),
        )
        session.add(row)
    await session.commit()


async def load_game_session_row(session: AsyncSession, game_id: str) -> dict | None:
    """Load a game session row as a dict."""
    row = await session.get(GameSessionRow, game_id)
    if not row:
        return None
    return {
        "id": row.id,
        "name": row.name,
        "status": row.status,
        "config": json.loads(row.config_json or "{}"),
        "current_turn": row.current_turn,
        "player_ids": json.loads(row.player_ids_json or "[]"),
        "npc_ids": json.loads(row.npc_ids_json or "[]"),
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


async def save_character_row(
    session: AsyncSession, game_id: str, char_id: str, data_json: str
) -> None:
    """Upsert a character row."""
    existing = await session.get(CharacterRow, char_id)
    if existing:
        existing.data_json = data_json
    else:
        session.add(CharacterRow(id=char_id, game_session_id=game_id, data_json=data_json))
    await session.commit()


async def load_characters_for_game(session: AsyncSession, game_id: str) -> list[str]:
    """Load all character JSON blobs for a game session."""
    result = await session.execute(
        select(CharacterRow.data_json).where(CharacterRow.game_session_id == game_id)
    )
    return [row[0] for row in result.fetchall()]


async def save_world_state_row(
    session: AsyncSession, game_id: str, data_json: str
) -> None:
    """Upsert world state."""
    existing = await session.get(WorldStateRow, game_id)
    if existing:
        existing.data_json = data_json
    else:
        session.add(WorldStateRow(game_session_id=game_id, data_json=data_json))
    await session.commit()


async def load_world_state_row(session: AsyncSession, game_id: str) -> str | None:
    """Load world state JSON for a game."""
    row = await session.get(WorldStateRow, game_id)
    return row.data_json if row else None


async def save_turn_record_row(
    session: AsyncSession, game_id: str, turn_number: int, data_json: str
) -> None:
    """Insert a turn record."""
    session.add(
        TurnRecordRow(game_session_id=game_id, turn_number=turn_number, data_json=data_json)
    )
    await session.commit()


async def load_turn_records(
    session: AsyncSession, game_id: str, last_n: int = 5
) -> list[str]:
    """Load the last N turn records for a game."""
    result = await session.execute(
        select(TurnRecordRow.data_json)
        .where(TurnRecordRow.game_session_id == game_id)
        .order_by(TurnRecordRow.turn_number.desc())
        .limit(last_n)
    )
    rows = [row[0] for row in result.fetchall()]
    rows.reverse()  # Return in chronological order
    return rows
