"""Character models for PCs and NPCs."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class CharacterClass(str, Enum):
    BARBARIAN = "barbarian"
    BARD = "bard"
    CLERIC = "cleric"
    DRUID = "druid"
    FIGHTER = "fighter"
    MONK = "monk"
    PALADIN = "paladin"
    RANGER = "ranger"
    ROGUE = "rogue"
    SORCERER = "sorcerer"
    WARLOCK = "warlock"
    WIZARD = "wizard"


class Race(str, Enum):
    HUMAN = "human"
    ELF = "elf"
    DWARF = "dwarf"
    HALFLING = "halfling"
    GNOME = "gnome"
    HALF_ELF = "half-elf"
    HALF_ORC = "half-orc"
    TIEFLING = "tiefling"
    DRAGONBORN = "dragonborn"


class Condition(str, Enum):
    BLINDED = "blinded"
    CHARMED = "charmed"
    DEAFENED = "deafened"
    FRIGHTENED = "frightened"
    GRAPPLED = "grappled"
    INCAPACITATED = "incapacitated"
    INVISIBLE = "invisible"
    PARALYZED = "paralyzed"
    PETRIFIED = "petrified"
    POISONED = "poisoned"
    PRONE = "prone"
    RESTRAINED = "restrained"
    STUNNED = "stunned"
    UNCONSCIOUS = "unconscious"


class AbilityScores(BaseModel):
    strength: int = 10
    dexterity: int = 10
    constitution: int = 10
    intelligence: int = 10
    wisdom: int = 10
    charisma: int = 10

    def modifier(self, ability: str) -> int:
        """Calculate the modifier for a given ability score."""
        score = getattr(self, ability)
        return (score - 10) // 2


class Item(BaseModel):
    id: str
    name: str
    description: str = ""
    item_type: str = "misc"  # weapon, armor, potion, misc, etc.
    properties: dict[str, Any] = Field(default_factory=dict)
    equipped: bool = False


class SpellSlots(BaseModel):
    current: int = 0
    maximum: int = 0


class ActiveCondition(BaseModel):
    condition: Condition
    duration_turns: int | None = None  # None = until removed
    source: str = ""


class Character(BaseModel):
    id: str
    name: str
    race: str = "human"
    character_class: str = "fighter"
    level: int = 1
    ability_scores: AbilityScores = Field(default_factory=AbilityScores)
    hp_current: int = 10
    hp_max: int = 10
    armor_class: int = 10
    speed: int = 30
    inventory: list[Item] = Field(default_factory=list)
    spell_slots: dict[int, SpellSlots] = Field(default_factory=dict)
    conditions: list[ActiveCondition] = Field(default_factory=list)
    location_id: str = ""
    is_human_controlled: bool = True
    is_npc: bool = False

    # NPC-specific fields
    personality_prompt: str | None = None
    goals: list[str] = Field(default_factory=list)
    faction: str | None = None
    disposition: str | None = None  # friendly, neutral, hostile

    @property
    def is_alive(self) -> bool:
        return self.hp_current > 0

    @property
    def proficiency_bonus(self) -> int:
        """Calculate proficiency bonus based on level."""
        return (self.level - 1) // 4 + 2

    def to_prompt_summary(self) -> str:
        """Generate a concise summary for LLM prompts."""
        conds = ", ".join(c.condition.value for c in self.conditions)
        items = ", ".join(i.name for i in self.inventory[:5])
        return (
            f"{self.name} (Lvl {self.level} {self.race} {self.character_class}) "
            f"HP: {self.hp_current}/{self.hp_max}, AC: {self.armor_class}, "
            f"STR:{self.ability_scores.strength} DEX:{self.ability_scores.dexterity} "
            f"CON:{self.ability_scores.constitution} INT:{self.ability_scores.intelligence} "
            f"WIS:{self.ability_scores.wisdom} CHA:{self.ability_scores.charisma}"
            f"{f', Conditions: {conds}' if conds else ''}"
            f"{f', Items: {items}' if items else ''}"
        )
