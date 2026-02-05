"""Game session models."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class GameStatus(str, Enum):
    LOBBY = "lobby"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETE = "complete"


class GameConfig(BaseModel):
    max_players: int = 6
    turn_timeout_seconds: int = 60
    world_theme: str = "classic fantasy"
    difficulty: str = "normal"  # easy, normal, hard


class GameSession(BaseModel):
    id: str
    name: str
    status: GameStatus = GameStatus.LOBBY
    config: GameConfig = Field(default_factory=GameConfig)
    current_turn: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    player_ids: list[str] = Field(default_factory=list)
    npc_ids: list[str] = Field(default_factory=list)
    dm_narrative_history: list[str] = Field(default_factory=list)

    def add_player(self, player_id: str) -> bool:
        """Add a player to the session. Returns False if full."""
        if len(self.player_ids) >= self.config.max_players:
            return False
        if player_id not in self.player_ids:
            self.player_ids.append(player_id)
        return True

    def remove_player(self, player_id: str) -> None:
        if player_id in self.player_ids:
            self.player_ids.remove(player_id)
