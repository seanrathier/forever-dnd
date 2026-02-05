"""Game state manager -- CRUD operations for game state."""

from __future__ import annotations

import json
import uuid
from typing import Any

from app.db.database import (
    async_session,
    load_characters_for_game,
    load_game_session_row,
    load_turn_records,
    load_world_state_row,
    save_character_row,
    save_game_session_row,
    save_turn_record_row,
    save_world_state_row,
)
from app.models.character import Character
from app.models.game import GameConfig, GameSession, GameStatus
from app.models.turn import StateMutation, TurnRecord
from app.models.world import Location, WorldState


class StateManager:
    """Manages all game state: sessions, characters, world, turns."""

    def __init__(self) -> None:
        # In-memory cache for active sessions
        self._sessions: dict[str, GameSession] = {}
        self._characters: dict[str, dict[str, Character]] = {}  # session_id -> {char_id -> Character}
        self._worlds: dict[str, WorldState] = {}  # session_id -> WorldState
        self._turn_history: dict[str, list[TurnRecord]] = {}  # session_id -> turns

    # ---- Session management ----

    async def create_session(
        self, name: str, config: GameConfig | None = None
    ) -> GameSession:
        session_id = str(uuid.uuid4())[:8]
        game = GameSession(
            id=session_id,
            name=name,
            config=config or GameConfig(),
        )
        self._sessions[session_id] = game
        self._characters[session_id] = {}
        self._worlds[session_id] = WorldState(world_theme=game.config.world_theme)
        self._turn_history[session_id] = []

        # Persist
        async with async_session() as db:
            await save_game_session_row(db, session_id, game.model_dump(mode="json"))
            await save_world_state_row(
                db, session_id, self._worlds[session_id].model_dump_json()
            )

        return game

    async def get_session(self, session_id: str) -> GameSession | None:
        if session_id in self._sessions:
            return self._sessions[session_id]
        # Try loading from DB
        async with async_session() as db:
            data = await load_game_session_row(db, session_id)
            if data:
                game = GameSession(**data)
                self._sessions[session_id] = game
                return game
        return None

    async def update_session(self, game: GameSession) -> None:
        self._sessions[game.id] = game
        async with async_session() as db:
            await save_game_session_row(db, game.id, game.model_dump(mode="json"))

    async def list_sessions(self) -> list[GameSession]:
        return list(self._sessions.values())

    # ---- Character management ----

    async def add_character(self, session_id: str, character: Character) -> None:
        if session_id not in self._characters:
            self._characters[session_id] = {}
        self._characters[session_id][character.id] = character
        async with async_session() as db:
            await save_character_row(
                db, session_id, character.id, character.model_dump_json()
            )

    async def get_character(
        self, session_id: str, character_id: str
    ) -> Character | None:
        chars = self._characters.get(session_id, {})
        return chars.get(character_id)

    async def get_characters(self, session_id: str) -> list[Character]:
        if session_id in self._characters:
            return list(self._characters[session_id].values())
        # Load from DB
        async with async_session() as db:
            json_blobs = await load_characters_for_game(db, session_id)
            chars = [Character(**json.loads(blob)) for blob in json_blobs]
            self._characters[session_id] = {c.id: c for c in chars}
            return chars

    async def update_character(self, session_id: str, character: Character) -> None:
        if session_id not in self._characters:
            self._characters[session_id] = {}
        self._characters[session_id][character.id] = character
        async with async_session() as db:
            await save_character_row(
                db, session_id, character.id, character.model_dump_json()
            )

    async def get_players(self, session_id: str) -> list[Character]:
        chars = await self.get_characters(session_id)
        return [c for c in chars if not c.is_npc]

    async def get_npcs(self, session_id: str) -> list[Character]:
        chars = await self.get_characters(session_id)
        return [c for c in chars if c.is_npc]

    # ---- World management ----

    async def get_world(self, session_id: str) -> WorldState:
        if session_id in self._worlds:
            return self._worlds[session_id]
        async with async_session() as db:
            blob = await load_world_state_row(db, session_id)
            if blob:
                world = WorldState(**json.loads(blob))
                self._worlds[session_id] = world
                return world
        world = WorldState()
        self._worlds[session_id] = world
        return world

    async def update_world(self, session_id: str, world: WorldState) -> None:
        self._worlds[session_id] = world
        async with async_session() as db:
            await save_world_state_row(db, session_id, world.model_dump_json())

    # ---- Turn management ----

    async def save_turn(self, session_id: str, turn: TurnRecord) -> None:
        if session_id not in self._turn_history:
            self._turn_history[session_id] = []
        self._turn_history[session_id].append(turn)
        async with async_session() as db:
            await save_turn_record_row(
                db, session_id, turn.turn_number, turn.model_dump_json()
            )

    async def get_recent_turns(
        self, session_id: str, count: int = 5
    ) -> list[TurnRecord]:
        if session_id in self._turn_history:
            return self._turn_history[session_id][-count:]
        async with async_session() as db:
            blobs = await load_turn_records(db, session_id, count)
            turns = [TurnRecord(**json.loads(b)) for b in blobs]
            self._turn_history[session_id] = turns
            return turns

    # ---- State mutation application ----

    async def apply_mutations(
        self, session_id: str, mutations: list[StateMutation]
    ) -> list[str]:
        """Apply a list of state mutations. Returns descriptions of what changed."""
        changes: list[str] = []
        world = await self.get_world(session_id)

        for m in mutations:
            result = await self._apply_single_mutation(session_id, world, m)
            if result:
                changes.append(result)

        await self.update_world(session_id, world)
        return changes

    async def _apply_single_mutation(
        self, session_id: str, world: WorldState, mutation: StateMutation
    ) -> str | None:
        mt = mutation.mutation_type
        data = mutation.data
        target = mutation.target_id

        if mt == "hp_change":
            char = await self.get_character(session_id, target)
            if char:
                amount = data.get("amount", 0)
                char.hp_current = max(0, min(char.hp_max, char.hp_current + amount))
                await self.update_character(session_id, char)
                return f"{char.name} HP changed by {amount} (now {char.hp_current}/{char.hp_max})"

        elif mt == "add_item":
            char = await self.get_character(session_id, target)
            if char:
                from app.models.character import Item
                item = Item(**data)
                char.inventory.append(item)
                await self.update_character(session_id, char)
                return f"{char.name} received {item.name}"

        elif mt == "remove_item":
            char = await self.get_character(session_id, target)
            if char:
                item_id = data.get("item_id", "")
                char.inventory = [i for i in char.inventory if i.id != item_id]
                await self.update_character(session_id, char)
                return f"{char.name} lost item {item_id}"

        elif mt == "move":
            char = await self.get_character(session_id, target)
            if char:
                new_loc = data.get("location_id", "")
                old_loc = char.location_id
                char.location_id = new_loc
                await self.update_character(session_id, char)
                return f"{char.name} moved from {old_loc} to {new_loc}"

        elif mt == "add_condition":
            char = await self.get_character(session_id, target)
            if char:
                from app.models.character import ActiveCondition, Condition
                cond = ActiveCondition(
                    condition=Condition(data.get("condition", "poisoned")),
                    duration_turns=data.get("duration"),
                    source=data.get("source", ""),
                )
                char.conditions.append(cond)
                await self.update_character(session_id, char)
                return f"{char.name} is now {cond.condition.value}"

        elif mt == "remove_condition":
            char = await self.get_character(session_id, target)
            if char:
                cond_name = data.get("condition", "")
                char.conditions = [
                    c for c in char.conditions if c.condition.value != cond_name
                ]
                await self.update_character(session_id, char)
                return f"{char.name} is no longer {cond_name}"

        elif mt == "add_location":
            loc = Location(id=target, **data)
            world.add_location(loc)
            return f"New location discovered: {loc.name}"

        elif mt == "add_lore":
            lore_text = data.get("text", "")
            if lore_text:
                world.lore.append(lore_text)
                return f"New lore: {lore_text[:50]}..."

        elif mt == "add_npc":
            char_data: dict[str, Any] = {"id": target, "is_npc": True, **data}
            npc = Character(**char_data)
            await self.add_character(session_id, npc)
            return f"New NPC appeared: {npc.name}"

        return None
