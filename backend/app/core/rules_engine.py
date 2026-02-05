"""D&D 5e rules engine -- validates actions and enforces game rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.models.character import Character, Condition


@dataclass
class ValidationResult:
    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


# ---- Spell slot tables by class and level ----

SPELL_SLOTS_TABLE: dict[str, dict[int, dict[int, int]]] = {
    # class -> {level -> {slot_level -> count}}
    "wizard": {
        1: {1: 2}, 2: {1: 3}, 3: {1: 4, 2: 2}, 4: {1: 4, 2: 3},
        5: {1: 4, 2: 3, 3: 2}, 6: {1: 4, 2: 3, 3: 3},
    },
    "sorcerer": {
        1: {1: 2}, 2: {1: 3}, 3: {1: 4, 2: 2}, 4: {1: 4, 2: 3},
        5: {1: 4, 2: 3, 3: 2}, 6: {1: 4, 2: 3, 3: 3},
    },
    "cleric": {
        1: {1: 2}, 2: {1: 3}, 3: {1: 4, 2: 2}, 4: {1: 4, 2: 3},
        5: {1: 4, 2: 3, 3: 2}, 6: {1: 4, 2: 3, 3: 3},
    },
    "bard": {
        1: {1: 2}, 2: {1: 3}, 3: {1: 4, 2: 2}, 4: {1: 4, 2: 3},
        5: {1: 4, 2: 3, 3: 2}, 6: {1: 4, 2: 3, 3: 3},
    },
    "druid": {
        1: {1: 2}, 2: {1: 3}, 3: {1: 4, 2: 2}, 4: {1: 4, 2: 3},
        5: {1: 4, 2: 3, 3: 2}, 6: {1: 4, 2: 3, 3: 3},
    },
    "warlock": {
        1: {1: 1}, 2: {1: 2}, 3: {2: 2}, 4: {2: 2}, 5: {3: 2}, 6: {3: 2},
    },
    "paladin": {
        2: {1: 2}, 3: {1: 3}, 4: {1: 3}, 5: {1: 4, 2: 2}, 6: {1: 4, 2: 2},
    },
    "ranger": {
        2: {1: 2}, 3: {1: 3}, 4: {1: 3}, 5: {1: 4, 2: 2}, 6: {1: 4, 2: 2},
    },
}

# Classes that don't cast spells (or only at higher levels)
NON_CASTER_CLASSES = {"barbarian", "fighter", "monk", "rogue"}

# Speed by race
RACE_SPEED: dict[str, int] = {
    "human": 30, "elf": 30, "dwarf": 25, "halfling": 25,
    "gnome": 25, "half-elf": 30, "half-orc": 30,
    "tiefling": 30, "dragonborn": 30,
}

# Hit dice by class
HIT_DICE: dict[str, int] = {
    "barbarian": 12, "fighter": 10, "paladin": 10, "ranger": 10,
    "bard": 8, "cleric": 8, "druid": 8, "monk": 8, "rogue": 8, "warlock": 8,
    "sorcerer": 6, "wizard": 6,
}


class RulesEngine:
    """Validates character actions and state changes against D&D 5e rules."""

    def validate_character(self, character: Character) -> ValidationResult:
        """Validate a character's stats and configuration."""
        result = ValidationResult(valid=True)

        # Check ability scores (standard array: 15, 14, 13, 12, 10, 8 or point buy 8-15)
        for ability in ["strength", "dexterity", "constitution", "intelligence", "wisdom", "charisma"]:
            score = getattr(character.ability_scores, ability)
            if score < 1 or score > 30:
                result.valid = False
                result.errors.append(f"{ability} score {score} out of range (1-30)")

        # Check HP
        if character.hp_max <= 0:
            result.valid = False
            result.errors.append("Max HP must be positive")

        if character.hp_current > character.hp_max:
            result.warnings.append("Current HP exceeds max HP")

        # Check level
        if character.level < 1 or character.level > 20:
            result.valid = False
            result.errors.append(f"Level {character.level} out of range (1-20)")

        # Check AC (reasonable range)
        if character.armor_class < 1 or character.armor_class > 30:
            result.warnings.append(f"AC {character.armor_class} seems unusual")

        return result

    def validate_attack(
        self,
        attacker: Character,
        target: Character,
        weapon_range: int = 5,
    ) -> ValidationResult:
        """Validate whether an attack is possible."""
        result = ValidationResult(valid=True)

        if not attacker.is_alive:
            result.valid = False
            result.errors.append(f"{attacker.name} is dead and cannot attack")

        if not target.is_alive:
            result.warnings.append(f"{target.name} is already dead")

        # Check conditions that prevent attacks
        preventing_conditions = {
            Condition.INCAPACITATED, Condition.PARALYZED,
            Condition.PETRIFIED, Condition.STUNNED, Condition.UNCONSCIOUS,
        }
        for cond in attacker.conditions:
            if cond.condition in preventing_conditions:
                result.valid = False
                result.errors.append(
                    f"{attacker.name} is {cond.condition.value} and cannot attack"
                )

        return result

    def validate_spell_cast(
        self,
        caster: Character,
        spell_level: int,
    ) -> ValidationResult:
        """Validate whether a character can cast a spell of the given level."""
        result = ValidationResult(valid=True)

        if not caster.is_alive:
            result.valid = False
            result.errors.append(f"{caster.name} is dead and cannot cast spells")
            return result

        # Check if class can cast
        if caster.character_class in NON_CASTER_CLASSES:
            result.valid = False
            result.errors.append(
                f"{caster.character_class}s cannot cast spells"
            )
            return result

        # Cantrips (level 0) are always available
        if spell_level == 0:
            return result

        # Check spell slots
        slots = caster.spell_slots.get(spell_level)
        if not slots or slots.current <= 0:
            result.valid = False
            result.errors.append(
                f"{caster.name} has no level {spell_level} spell slots remaining"
            )

        # Check conditions preventing casting
        preventing = {
            Condition.INCAPACITATED, Condition.PARALYZED,
            Condition.PETRIFIED, Condition.STUNNED, Condition.UNCONSCIOUS,
        }
        for cond in caster.conditions:
            if cond.condition in preventing:
                result.valid = False
                result.errors.append(
                    f"{caster.name} is {cond.condition.value} and cannot cast spells"
                )

        return result

    def validate_movement(
        self,
        character: Character,
        distance: int,
    ) -> ValidationResult:
        """Validate whether a character can move the given distance."""
        result = ValidationResult(valid=True)

        if not character.is_alive:
            result.valid = False
            result.errors.append(f"{character.name} is dead and cannot move")
            return result

        # Check speed
        effective_speed = character.speed

        # Conditions that affect movement
        for cond in character.conditions:
            if cond.condition == Condition.GRAPPLED:
                effective_speed = 0
                result.valid = False
                result.errors.append(f"{character.name} is grappled (speed 0)")
            elif cond.condition == Condition.RESTRAINED:
                effective_speed = 0
                result.valid = False
                result.errors.append(f"{character.name} is restrained (speed 0)")
            elif cond.condition == Condition.PRONE:
                # Moving while prone costs double
                effective_speed = character.speed // 2
                result.warnings.append("Moving while prone costs double movement")
            elif cond.condition in (
                Condition.PARALYZED, Condition.PETRIFIED,
                Condition.STUNNED, Condition.UNCONSCIOUS,
            ):
                effective_speed = 0
                result.valid = False
                result.errors.append(
                    f"{character.name} is {cond.condition.value} and cannot move"
                )

        if distance > effective_speed and result.valid:
            result.valid = False
            result.errors.append(
                f"Distance {distance}ft exceeds speed {effective_speed}ft"
            )

        return result

    def calculate_hp_for_level(
        self, character_class: str, level: int, con_modifier: int
    ) -> int:
        """Calculate total HP for a character at a given level."""
        hit_die = HIT_DICE.get(character_class, 8)
        # Level 1: max hit die + CON
        hp = hit_die + con_modifier
        # Subsequent levels: average hit die + CON per level
        average_roll = hit_die // 2 + 1
        for _ in range(1, level):
            hp += average_roll + con_modifier
        return max(1, hp)

    def get_spell_slots(self, character_class: str, level: int) -> dict[int, int]:
        """Get available spell slots for a class at a given level."""
        class_table = SPELL_SLOTS_TABLE.get(character_class, {})
        return class_table.get(level, {})

    def get_proficiency_bonus(self, level: int) -> int:
        """Calculate proficiency bonus for a given level."""
        return (level - 1) // 4 + 2

    def apply_condition_effects(self, character: Character) -> dict[str, Any]:
        """Determine mechanical effects of active conditions on a character."""
        effects: dict[str, Any] = {
            "has_advantage_on_attacks": False,
            "has_disadvantage_on_attacks": False,
            "grants_advantage_to_attackers": False,
            "speed_multiplier": 1.0,
            "can_act": True,
            "can_move": True,
            "auto_fail_str_dex_saves": False,
        }

        for cond in character.conditions:
            c = cond.condition
            if c == Condition.BLINDED:
                effects["has_disadvantage_on_attacks"] = True
                effects["grants_advantage_to_attackers"] = True
            elif c == Condition.FRIGHTENED:
                effects["has_disadvantage_on_attacks"] = True
            elif c in (Condition.INCAPACITATED, Condition.STUNNED):
                effects["can_act"] = False
                if c == Condition.STUNNED:
                    effects["auto_fail_str_dex_saves"] = True
                    effects["grants_advantage_to_attackers"] = True
            elif c == Condition.INVISIBLE:
                effects["has_advantage_on_attacks"] = True
            elif c in (Condition.PARALYZED, Condition.UNCONSCIOUS):
                effects["can_act"] = False
                effects["can_move"] = False
                effects["auto_fail_str_dex_saves"] = True
                effects["grants_advantage_to_attackers"] = True
            elif c == Condition.PETRIFIED:
                effects["can_act"] = False
                effects["can_move"] = False
            elif c == Condition.PRONE:
                effects["has_disadvantage_on_attacks"] = True
            elif c in (Condition.GRAPPLED, Condition.RESTRAINED):
                effects["speed_multiplier"] = 0.0
                if c == Condition.RESTRAINED:
                    effects["has_disadvantage_on_attacks"] = True
                    effects["grants_advantage_to_attackers"] = True

        return effects

    def tick_conditions(self, character: Character) -> list[str]:
        """Advance condition durations by one turn. Returns removed condition names."""
        removed: list[str] = []
        remaining: list = []

        for cond in character.conditions:
            if cond.duration_turns is not None:
                cond.duration_turns -= 1
                if cond.duration_turns <= 0:
                    removed.append(cond.condition.value)
                    continue
            remaining.append(cond)

        character.conditions = remaining
        return removed
