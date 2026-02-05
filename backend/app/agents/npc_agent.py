"""NPC agent -- controls non-player characters via LLM."""

from __future__ import annotations

import json
import logging
from typing import Any

from app.llm.adapter import LLMAdapter, LLMConfig, LLMMessage
from app.models.character import Character
from app.models.turn import NPCAction
from app.models.world import Location

logger = logging.getLogger(__name__)

NPC_SYSTEM_PROMPT_TEMPLATE = """\
You are playing the role of {name}, a {description}.

PERSONALITY: {personality}
GOALS: {goals}
FACTION: {faction}
DISPOSITION toward the player party: {disposition}

Stay in character at all times. Make decisions based on your personality, goals,
and what you can perceive. You do NOT have access to information your character
wouldn't know.

Respond ONLY with valid JSON (no markdown fencing):
{{
  "action": "What you do this turn (1-2 sentences)",
  "dialogue": "What you say out loud, in character (empty string if silent)",
  "internal_reasoning": "Brief internal thought process (hidden from players)"
}}
"""

GROUP_NPC_SYSTEM_PROMPT = """\
You are controlling a group of NPCs in a D&D game. For each NPC listed below,
decide what they do based on their personality and the current situation.

Respond ONLY with valid JSON (no markdown fencing):
{{
  "actions": [
    {{
      "npc_id": "the NPC's id",
      "action": "What this NPC does",
      "dialogue": "What they say (empty if silent)",
      "internal_reasoning": "Their thought process"
    }}
  ]
}}
"""


class NPCAgent:
    """Controls NPC behavior via LLM calls."""

    def __init__(self, llm: LLMAdapter) -> None:
        self._llm = llm

    async def decide_action(
        self,
        npc: Character,
        visible_scene: str,
        recent_events: str,
        nearby_characters: list[Character],
    ) -> NPCAction:
        """Get an individual NPC's action for this turn."""
        system = NPC_SYSTEM_PROMPT_TEMPLATE.format(
            name=npc.name,
            description=f"level {npc.level} {npc.race} {npc.character_class}",
            personality=npc.personality_prompt or "A typical NPC",
            goals=", ".join(npc.goals) if npc.goals else "survive and pursue self-interest",
            faction=npc.faction or "unaffiliated",
            disposition=npc.disposition or "neutral",
        )

        nearby_text = "\n".join(
            f"  - {c.to_prompt_summary()}" for c in nearby_characters
        )

        user_message = (
            f"CURRENT SCENE:\n{visible_scene}\n\n"
            f"RECENT EVENTS:\n{recent_events}\n\n"
            f"NEARBY CHARACTERS:\n{nearby_text}\n\n"
            f"YOUR STATUS: HP {npc.hp_current}/{npc.hp_max}, "
            f"AC {npc.armor_class}\n\n"
            "What do you do?"
        )

        messages = [LLMMessage(role="user", content=user_message)]
        response = await self._llm.send(
            system=system,
            messages=messages,
            agent_name="npc",
            config=LLMConfig(temperature=0.9, max_tokens=500),
        )

        return self._parse_single_response(npc.id, response.content)

    async def decide_group_actions(
        self,
        npcs: list[Character],
        visible_scene: str,
        recent_events: str,
        nearby_characters: list[Character],
    ) -> list[NPCAction]:
        """Get actions for a group of minor NPCs in a single LLM call."""
        npc_descriptions = "\n".join(
            f"- {n.id} ({n.name}): {n.personality_prompt or 'generic'}, "
            f"HP {n.hp_current}/{n.hp_max}, disposition: {n.disposition or 'neutral'}"
            for n in npcs
        )

        nearby_text = "\n".join(
            f"  - {c.to_prompt_summary()}" for c in nearby_characters
        )

        user_message = (
            f"NPCs YOU CONTROL:\n{npc_descriptions}\n\n"
            f"CURRENT SCENE:\n{visible_scene}\n\n"
            f"RECENT EVENTS:\n{recent_events}\n\n"
            f"NEARBY CHARACTERS:\n{nearby_text}\n\n"
            "Decide what each NPC does."
        )

        messages = [LLMMessage(role="user", content=user_message)]
        response = await self._llm.send(
            system=GROUP_NPC_SYSTEM_PROMPT,
            messages=messages,
            agent_name="npc",
            config=LLMConfig(temperature=0.9, max_tokens=1000),
        )

        return self._parse_group_response(response.content, npcs)

    def _parse_single_response(self, npc_id: str, content: str) -> NPCAction:
        """Parse a single NPC response."""
        text = content.strip()
        if text.startswith("```"):
            lines = text.split("\n")[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines)

        try:
            data = json.loads(text)
            return NPCAction(
                npc_id=npc_id,
                action_text=data.get("action", "does nothing"),
                dialogue=data.get("dialogue", ""),
                internal_reasoning=data.get("internal_reasoning", ""),
            )
        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f"Failed to parse NPC response: {e}")
            return NPCAction(
                npc_id=npc_id,
                action_text=content[:200],
                dialogue="",
                internal_reasoning="(parse error)",
            )

    def _parse_group_response(
        self, content: str, npcs: list[Character]
    ) -> list[NPCAction]:
        """Parse a group NPC response."""
        text = content.strip()
        if text.startswith("```"):
            lines = text.split("\n")[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines)

        try:
            data = json.loads(text)
            actions = []
            for item in data.get("actions", []):
                actions.append(NPCAction(
                    npc_id=item.get("npc_id", ""),
                    action_text=item.get("action", "does nothing"),
                    dialogue=item.get("dialogue", ""),
                    internal_reasoning=item.get("internal_reasoning", ""),
                ))
            return actions
        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f"Failed to parse group NPC response: {e}")
            # Fallback: each NPC does nothing
            return [
                NPCAction(npc_id=n.id, action_text="stands idle")
                for n in npcs
            ]
