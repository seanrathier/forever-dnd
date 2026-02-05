"""API routes -- REST endpoints and WebSocket for the game server."""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from app.core.state_manager import StateManager
from app.core.turn_manager import TurnManager
from app.models.character import AbilityScores, Character
from app.models.game import GameConfig

logger = logging.getLogger(__name__)

router = APIRouter()

# Shared state -- initialized in main.py
state_manager: StateManager | None = None
turn_managers: dict[str, TurnManager] = {}


def get_state() -> StateManager:
    if state_manager is None:
        raise HTTPException(500, "State manager not initialized")
    return state_manager


def get_turn_manager(session_id: str) -> TurnManager:
    if session_id not in turn_managers:
        raise HTTPException(404, f"No active game for session {session_id}")
    return turn_managers[session_id]


# ---- Request/Response schemas ----

class CreateSessionRequest(BaseModel):
    name: str
    world_theme: str = "classic fantasy"
    max_players: int = 6
    turn_timeout_seconds: int = 60


class CreateCharacterRequest(BaseModel):
    name: str
    race: str = "human"
    character_class: str = "fighter"
    level: int = 1
    strength: int = 10
    dexterity: int = 10
    constitution: int = 10
    intelligence: int = 10
    wisdom: int = 10
    charisma: int = 10
    is_human_controlled: bool = True


class SubmitActionRequest(BaseModel):
    player_id: str
    action_text: str


class SessionResponse(BaseModel):
    id: str
    name: str
    status: str
    current_turn: int
    player_count: int
    max_players: int


# ---- Session endpoints ----

@router.post("/sessions", response_model=SessionResponse)
async def create_session(req: CreateSessionRequest) -> dict:
    state = get_state()
    config = GameConfig(
        max_players=req.max_players,
        turn_timeout_seconds=req.turn_timeout_seconds,
        world_theme=req.world_theme,
    )
    game = await state.create_session(name=req.name, config=config)
    return {
        "id": game.id,
        "name": game.name,
        "status": game.status.value,
        "current_turn": game.current_turn,
        "player_count": len(game.player_ids),
        "max_players": game.config.max_players,
    }


@router.get("/sessions", response_model=list[SessionResponse])
async def list_sessions() -> list[dict]:
    state = get_state()
    sessions = await state.list_sessions()
    return [
        {
            "id": g.id,
            "name": g.name,
            "status": g.status.value if hasattr(g.status, "value") else g.status,
            "current_turn": g.current_turn,
            "player_count": len(g.player_ids),
            "max_players": g.config.max_players,
        }
        for g in sessions
    ]


@router.get("/sessions/{session_id}")
async def get_session(session_id: str) -> dict:
    state = get_state()
    game = await state.get_session(session_id)
    if not game:
        raise HTTPException(404, "Session not found")
    characters = await state.get_characters(session_id)
    world = await state.get_world(session_id)
    return {
        "id": game.id,
        "name": game.name,
        "status": game.status.value if hasattr(game.status, "value") else game.status,
        "current_turn": game.current_turn,
        "config": game.config.model_dump(),
        "player_ids": game.player_ids,
        "characters": [c.model_dump(mode="json") for c in characters],
        "world": world.model_dump(mode="json"),
        "recent_narrative": game.dm_narrative_history[-3:] if game.dm_narrative_history else [],
    }


# ---- Character endpoints ----

@router.post("/sessions/{session_id}/characters")
async def create_character(session_id: str, req: CreateCharacterRequest) -> dict:
    state = get_state()
    game = await state.get_session(session_id)
    if not game:
        raise HTTPException(404, "Session not found")

    char_id = str(uuid.uuid4())[:8]
    ability_scores = AbilityScores(
        strength=req.strength,
        dexterity=req.dexterity,
        constitution=req.constitution,
        intelligence=req.intelligence,
        wisdom=req.wisdom,
        charisma=req.charisma,
    )

    # Calculate starting HP based on class and CON
    con_mod = ability_scores.modifier("constitution")
    base_hp_by_class = {
        "barbarian": 12, "fighter": 10, "paladin": 10, "ranger": 10,
        "bard": 8, "cleric": 8, "druid": 8, "monk": 8, "rogue": 8, "warlock": 8,
        "sorcerer": 6, "wizard": 6,
    }
    base_hp = base_hp_by_class.get(req.character_class, 8)
    starting_hp = base_hp + con_mod

    character = Character(
        id=char_id,
        name=req.name,
        race=req.race,
        character_class=req.character_class,
        level=req.level,
        ability_scores=ability_scores,
        hp_current=starting_hp,
        hp_max=starting_hp,
        armor_class=10 + ability_scores.modifier("dexterity"),
        speed=30,
        is_human_controlled=req.is_human_controlled,
    )

    await state.add_character(session_id, character)
    game.add_player(char_id)
    await state.update_session(game)

    return character.model_dump(mode="json")


@router.get("/sessions/{session_id}/characters")
async def list_characters(session_id: str) -> list[dict]:
    state = get_state()
    chars = await state.get_characters(session_id)
    return [c.model_dump(mode="json") for c in chars]


@router.get("/sessions/{session_id}/characters/{character_id}")
async def get_character(session_id: str, character_id: str) -> dict:
    state = get_state()
    char = await state.get_character(session_id, character_id)
    if not char:
        raise HTTPException(404, "Character not found")
    return char.model_dump(mode="json")


# ---- Game flow endpoints ----

@router.post("/sessions/{session_id}/start")
async def start_game(session_id: str) -> dict:
    """Start the game -- generates the opening scene."""
    state = get_state()
    game = await state.get_session(session_id)
    if not game:
        raise HTTPException(404, "Session not found")
    if not game.player_ids:
        raise HTTPException(400, "No players in session")

    # Create turn manager (requires DM agent -- imported from main)
    from app.main import create_turn_manager

    tm = await create_turn_manager(session_id)
    turn_managers[session_id] = tm

    narrative = await tm.start_game()
    return {"status": "started", "narrative": narrative, "turn": 0}


@router.post("/sessions/{session_id}/turns/begin")
async def begin_turn(session_id: str) -> dict:
    """Begin a new turn -- starts collecting player actions."""
    tm = get_turn_manager(session_id)
    turn_number = await tm.begin_turn()
    return {"turn": turn_number, "phase": "collecting_actions"}


@router.post("/sessions/{session_id}/turns/action")
async def submit_action(session_id: str, req: SubmitActionRequest) -> dict:
    """Submit a player action for the current turn."""
    tm = get_turn_manager(session_id)
    success = await tm.submit_action(req.player_id, req.action_text)
    if not success:
        raise HTTPException(400, "Cannot submit action in current phase")
    return {
        "status": "submitted",
        "action_count": tm.collected_action_count,
    }


@router.post("/sessions/{session_id}/turns/process")
async def process_turn(session_id: str) -> dict:
    """Process the current turn (DM evaluation + dice + narration)."""
    tm = get_turn_manager(session_id)
    turn = await tm.process_turn()
    return {
        "turn": turn.turn_number,
        "narrative": turn.dm_narrative,
        "dice_rolls": [r.model_dump(mode="json") for r in turn.dice_rolls],
        "phase": turn.phase.value,
    }


@router.get("/sessions/{session_id}/turns/status")
async def turn_status(session_id: str) -> dict:
    """Get current turn status."""
    tm = get_turn_manager(session_id)
    turn = tm.current_turn
    return {
        "phase": tm.phase.value,
        "turn": turn.turn_number if turn else None,
        "actions_submitted": tm.collected_action_count,
        "narrative": turn.dm_narrative if turn and turn.dm_narrative else None,
    }


@router.get("/sessions/{session_id}/history")
async def get_history(session_id: str, count: int = 5) -> list[dict]:
    """Get recent turn history."""
    state = get_state()
    turns = await state.get_recent_turns(session_id, count)
    return [
        {
            "turn": t.turn_number,
            "narrative": t.dm_narrative,
            "player_actions": [a.model_dump(mode="json") for a in t.player_actions],
            "dice_rolls": [r.model_dump(mode="json") for r in t.dice_rolls],
            "summary": t.summary,
        }
        for t in turns
    ]


# ---- WebSocket for real-time updates ----

@router.websocket("/sessions/{session_id}/ws")
async def websocket_endpoint(websocket: WebSocket, session_id: str) -> None:
    """WebSocket connection for real-time game updates."""
    await websocket.accept()

    if session_id not in turn_managers:
        await websocket.send_json({"error": "No active game for this session"})
        await websocket.close()
        return

    tm = turn_managers[session_id]
    event_queue = tm.subscribe()

    try:
        # Run two tasks: forward events to client, and receive client messages
        async def forward_events() -> None:
            while True:
                event = await event_queue.get()
                await websocket.send_json(event)

        async def receive_messages() -> None:
            while True:
                data = await websocket.receive_json()
                # Handle incoming actions via WebSocket
                if data.get("type") == "action":
                    await tm.submit_action(
                        data["player_id"], data["action_text"]
                    )

        await asyncio.gather(forward_events(), receive_messages())
    except WebSocketDisconnect:
        tm.unsubscribe(event_queue)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        tm.unsubscribe(event_queue)
