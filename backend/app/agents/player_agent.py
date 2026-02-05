"""LLM player agent -- AI-controlled player characters."""

from __future__ import annotations

import json
import logging

from app.llm.adapter import LLMAdapter, LLMConfig, LLMMessage
from app.models.character import Character
from app.models.turn import PlayerAction, TurnRecord

logger = logging.getLogger(__name__)

PLAYER_AGENT_SYSTEM_PROMPT = """\
You are playing a character in a D&D 5th Edition game. You are:

{character_summary}

Play this character authentically based on their class, race, and abilities.
Make tactical decisions in combat and interesting roleplay choices in
social/exploration situations.

IMPORTANT:
- Stay in character.
- Describe your action clearly and concisely (1-2 sentences).
- Reference specific abilities, spells, or items when appropriate.
- Consider the tactical situation (your HP, nearby enemies, allies).

Respond ONLY with valid JSON (no markdown fencing):
{{
  "action": "What you do this turn",
  "reasoning": "Brief reasoning for this decision"
}}
"""


class PlayerAgent:
    """AI-controlled player character."""

    def __init__(self, llm: LLMAdapter) -> None:
        self._llm = llm

    async def decide_action(
        self,
        character: Character,
        scene_narrative: str,
        recent_turns: list[TurnRecord],
        allies: list[Character],
        visible_npcs: list[Character],
    ) -> PlayerAction:
        """Decide what action this AI player takes."""
        system = PLAYER_AGENT_SYSTEM_PROMPT.format(
            character_summary=character.to_prompt_summary()
        )

        # Build context
        allies_text = "\n".join(
            f"  - {a.to_prompt_summary()}" for a in allies if a.id != character.id
        )
        npcs_text = "\n".join(
            f"  - {n.to_prompt_summary()}" for n in visible_npcs
        )
        history_text = "\n".join(
            f"  Turn {t.turn_number}: {t.summary or t.dm_narrative[:80]}"
            for t in recent_turns[-3:]
        )

        # Include inventory for tactical decisions
        inventory_text = ", ".join(
            f"{i.name}{' (equipped)' if i.equipped else ''}"
            for i in character.inventory[:10]
        ) or "empty"

        user_message = (
            f"CURRENT SCENE:\n{scene_narrative}\n\n"
            f"{'ALLIES:' + chr(10) + allies_text if allies_text else 'No allies nearby.'}\n\n"
            f"{'VISIBLE NPCs/ENEMIES:' + chr(10) + npcs_text if npcs_text else 'No NPCs visible.'}\n\n"
            f"YOUR INVENTORY: {inventory_text}\n\n"
            f"{'RECENT HISTORY:' + chr(10) + history_text if history_text else ''}\n\n"
            f"YOUR HP: {character.hp_current}/{character.hp_max}\n\n"
            "What do you do?"
        )

        messages = [LLMMessage(role="user", content=user_message)]
        response = await self._llm.send(
            system=system,
            messages=messages,
            agent_name="player_agent",
            config=LLMConfig(temperature=0.7, max_tokens=300),
        )

        return self._parse_response(character.id, response.content)

    def _parse_response(self, character_id: str, content: str) -> PlayerAction:
        """Parse the LLM response into a PlayerAction."""
        text = content.strip()
        if text.startswith("```"):
            lines = text.split("\n")[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines)

        try:
            data = json.loads(text)
            return PlayerAction(
                player_id=character_id,
                action_text=data.get("action", "does nothing"),
            )
        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f"Failed to parse player agent response: {e}")
            return PlayerAction(
                player_id=character_id,
                action_text=content[:200],
            )
