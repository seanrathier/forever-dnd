"""World state models for the open-world sandbox."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class Location(BaseModel):
    id: str
    name: str
    description: str = ""
    connections: list[str] = Field(default_factory=list)  # connected location IDs
    npc_ids: list[str] = Field(default_factory=list)
    item_ids: list[str] = Field(default_factory=list)
    environment: dict[str, Any] = Field(default_factory=dict)
    # e.g. {"lighting": "dim", "hazards": ["pit trap"], "terrain": "stone"}
    visited: bool = False

    def to_prompt_summary(self) -> str:
        """Generate a concise summary for LLM prompts."""
        env_desc = ", ".join(f"{k}: {v}" for k, v in self.environment.items())
        connections = ", ".join(self.connections) if self.connections else "none known"
        return (
            f"[{self.name}] {self.description} "
            f"(Exits: {connections})"
            f"{f' Environment: {env_desc}' if env_desc else ''}"
        )


class Quest(BaseModel):
    id: str
    name: str
    description: str
    status: str = "active"  # active, completed, failed
    objectives: list[str] = Field(default_factory=list)
    rewards: list[str] = Field(default_factory=list)
    giver_npc_id: str | None = None


class Encounter(BaseModel):
    id: str
    encounter_type: str = "combat"  # combat, social, exploration
    participant_ids: list[str] = Field(default_factory=list)
    initiative_order: list[str] = Field(default_factory=list)
    current_turn_index: int = 0
    is_active: bool = True
    round_number: int = 1


class WorldState(BaseModel):
    locations: dict[str, Location] = Field(default_factory=dict)
    lore: list[str] = Field(default_factory=list)
    active_quests: list[Quest] = Field(default_factory=list)
    active_encounter: Encounter | None = None
    world_theme: str = "classic fantasy"

    def get_location(self, location_id: str) -> Location | None:
        return self.locations.get(location_id)

    def add_location(self, location: Location) -> None:
        self.locations[location.id] = location

    def get_connected_locations(self, location_id: str) -> list[Location]:
        loc = self.locations.get(location_id)
        if not loc:
            return []
        return [
            self.locations[conn_id]
            for conn_id in loc.connections
            if conn_id in self.locations
        ]

    def to_prompt_summary(self) -> str:
        """Generate a concise world summary for LLM prompts."""
        loc_summaries = "\n".join(
            f"  - {loc.to_prompt_summary()}"
            for loc in self.locations.values()
        )
        lore_text = "\n".join(f"  - {l}" for l in self.lore[-5:])  # last 5 lore entries
        quest_text = "\n".join(
            f"  - {q.name}: {q.description} ({q.status})"
            for q in self.active_quests
        )
        return (
            f"World Theme: {self.world_theme}\n"
            f"Locations:\n{loc_summaries}\n"
            f"{'Lore:' + chr(10) + lore_text if lore_text else ''}\n"
            f"{'Active Quests:' + chr(10) + quest_text if quest_text else ''}"
        )
