"""Turn and action models."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class TurnPhase(str, Enum):
    WAITING = "waiting_for_actions"
    COLLECTING = "collecting_actions"
    DM_PROCESSING = "dm_processing"
    DICE_RESOLUTION = "dice_resolution"
    DM_NARRATION = "dm_narration"
    NPC_PHASE = "npc_phase"
    COMPLETE = "complete"


class PlayerAction(BaseModel):
    player_id: str
    action_text: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class DiceRollType(str, Enum):
    ATTACK = "attack"
    DAMAGE = "damage"
    SAVING_THROW = "saving_throw"
    SKILL_CHECK = "skill_check"
    INITIATIVE = "initiative"
    GENERIC = "generic"


class DiceRollRequest(BaseModel):
    roll_type: DiceRollType = DiceRollType.GENERIC
    character_id: str = ""
    target_id: str | None = None
    dice: str = "1d20"  # e.g. "1d20", "2d6", "1d20+1d6"
    modifier: int = 0
    advantage: bool = False
    disadvantage: bool = False
    dc: int | None = None  # difficulty class for saves/checks
    description: str = ""  # e.g. "Thorg attacks Goblin_1 with greataxe"


class DiceRollResult(BaseModel):
    request: DiceRollRequest
    individual_rolls: list[int] = Field(default_factory=list)
    natural_roll: int = 0  # the unmodified d20 roll (for crit detection)
    total: int = 0
    success: bool | None = None  # None if no DC to check against
    is_critical_hit: bool = False
    is_critical_miss: bool = False


class StateMutation(BaseModel):
    """A single state change produced by the DM agent."""
    mutation_type: str  # hp_change, add_item, remove_item, move, add_npc, add_location, etc.
    target_id: str
    data: dict[str, Any] = Field(default_factory=dict)


class DMResponse(BaseModel):
    """Structured response from the DM agent."""
    narrative: str = ""
    dice_requests: list[DiceRollRequest] = Field(default_factory=list)
    state_mutations: list[StateMutation] = Field(default_factory=list)
    new_locations: list[dict[str, Any]] = Field(default_factory=list)
    new_npcs: list[dict[str, Any]] = Field(default_factory=list)
    new_lore: list[str] = Field(default_factory=list)


class NPCAction(BaseModel):
    npc_id: str
    action_text: str
    dialogue: str = ""
    internal_reasoning: str = ""


class TurnRecord(BaseModel):
    turn_number: int
    phase: TurnPhase = TurnPhase.WAITING
    player_actions: list[PlayerAction] = Field(default_factory=list)
    dice_rolls: list[DiceRollResult] = Field(default_factory=list)
    npc_actions: list[NPCAction] = Field(default_factory=list)
    dm_narrative: str = ""
    state_mutations: list[StateMutation] = Field(default_factory=list)
    summary: str = ""
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None
