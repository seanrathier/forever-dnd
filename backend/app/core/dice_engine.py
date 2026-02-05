"""D&D 5e dice engine -- server-side dice rolling."""

from __future__ import annotations

import random
import re

from app.models.turn import DiceRollRequest, DiceRollResult, DiceRollType


def parse_dice_notation(notation: str) -> list[tuple[int, int]]:
    """Parse dice notation like '2d6', '1d20+1d6', '3d8'.

    Returns a list of (count, sides) tuples.
    """
    dice_groups: list[tuple[int, int]] = []
    parts = notation.lower().replace(" ", "").split("+")
    for part in parts:
        match = re.match(r"^(\d+)d(\d+)$", part)
        if match:
            count = int(match.group(1))
            sides = int(match.group(2))
            dice_groups.append((count, sides))
        else:
            raise ValueError(f"Invalid dice notation: {part}")
    return dice_groups


def roll_dice(count: int, sides: int) -> list[int]:
    """Roll `count` dice with `sides` sides each."""
    return [random.randint(1, sides) for _ in range(count)]


def roll_notation(notation: str) -> tuple[list[int], int]:
    """Roll dice from notation string. Returns (individual_rolls, total)."""
    dice_groups = parse_dice_notation(notation)
    all_rolls: list[int] = []
    for count, sides in dice_groups:
        all_rolls.extend(roll_dice(count, sides))
    return all_rolls, sum(all_rolls)


def resolve_roll(request: DiceRollRequest) -> DiceRollResult:
    """Resolve a single dice roll request according to D&D 5e rules."""
    result = DiceRollResult(request=request)

    # Handle advantage/disadvantage on d20 rolls
    is_d20_roll = request.roll_type in (
        DiceRollType.ATTACK,
        DiceRollType.SAVING_THROW,
        DiceRollType.SKILL_CHECK,
        DiceRollType.INITIATIVE,
    )

    if is_d20_roll and (request.advantage or request.disadvantage):
        # Roll 2d20 and take the higher (advantage) or lower (disadvantage)
        two_rolls = roll_dice(2, 20)
        result.individual_rolls = two_rolls
        if request.advantage:
            result.natural_roll = max(two_rolls)
        else:
            result.natural_roll = min(two_rolls)
        result.total = result.natural_roll + request.modifier
    elif is_d20_roll:
        # Standard d20 roll
        d20_roll = roll_dice(1, 20)[0]
        result.individual_rolls = [d20_roll]
        result.natural_roll = d20_roll
        result.total = d20_roll + request.modifier
    else:
        # Non-d20 rolls (damage, generic)
        rolls, total = roll_notation(request.dice)
        result.individual_rolls = rolls
        result.natural_roll = total
        result.total = total + request.modifier

    # Critical hit/miss detection (only on attack rolls)
    if request.roll_type == DiceRollType.ATTACK:
        result.is_critical_hit = result.natural_roll == 20
        result.is_critical_miss = result.natural_roll == 1

    # Success/failure check against DC
    if request.dc is not None:
        result.success = result.total >= request.dc

    return result


def resolve_attack(
    attacker_modifier: int,
    target_ac: int,
    damage_dice: str,
    damage_modifier: int,
    advantage: bool = False,
    disadvantage: bool = False,
) -> tuple[DiceRollResult, DiceRollResult | None]:
    """Resolve a full attack: attack roll + damage if hit.

    Returns (attack_result, damage_result_or_None).
    """
    attack_request = DiceRollRequest(
        roll_type=DiceRollType.ATTACK,
        dice="1d20",
        modifier=attacker_modifier,
        dc=target_ac,
        advantage=advantage,
        disadvantage=disadvantage,
    )
    attack_result = resolve_roll(attack_request)

    if attack_result.is_critical_miss:
        return attack_result, None

    if attack_result.success or attack_result.is_critical_hit:
        # Roll damage
        damage_request = DiceRollRequest(
            roll_type=DiceRollType.DAMAGE,
            dice=damage_dice,
            modifier=damage_modifier,
        )
        damage_result = resolve_roll(damage_request)

        # Double dice on critical hit
        if attack_result.is_critical_hit:
            crit_rolls, crit_total = roll_notation(damage_dice)
            damage_result.individual_rolls.extend(crit_rolls)
            damage_result.total += crit_total

        return attack_result, damage_result

    return attack_result, None


def roll_initiative(dex_modifier: int) -> DiceRollResult:
    """Roll initiative for a character."""
    request = DiceRollRequest(
        roll_type=DiceRollType.INITIATIVE,
        dice="1d20",
        modifier=dex_modifier,
        description="Initiative roll",
    )
    return resolve_roll(request)


def roll_saving_throw(
    save_modifier: int,
    dc: int,
    advantage: bool = False,
    disadvantage: bool = False,
) -> DiceRollResult:
    """Roll a saving throw against a DC."""
    request = DiceRollRequest(
        roll_type=DiceRollType.SAVING_THROW,
        dice="1d20",
        modifier=save_modifier,
        dc=dc,
        advantage=advantage,
        disadvantage=disadvantage,
    )
    return resolve_roll(request)


def roll_skill_check(
    skill_modifier: int,
    dc: int,
    advantage: bool = False,
    disadvantage: bool = False,
) -> DiceRollResult:
    """Roll a skill check against a DC."""
    request = DiceRollRequest(
        roll_type=DiceRollType.SKILL_CHECK,
        dice="1d20",
        modifier=skill_modifier,
        dc=dc,
        advantage=advantage,
        disadvantage=disadvantage,
    )
    return resolve_roll(request)
