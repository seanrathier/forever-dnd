"""Dungeon Master agent -- the AI game master."""

from __future__ import annotations

import json
import logging
from typing import Any

from app.llm.adapter import LLMAdapter, LLMConfig, LLMMessage
from app.models.character import Character
from app.models.turn import DMResponse, DiceRollResult, PlayerAction, TurnRecord
from app.models.world import WorldState

logger = logging.getLogger(__name__)

DM_SYSTEM_PROMPT = """\
You are an expert Dungeon Master running a D&D 5th Edition game. Your role:

1. NARRATE vividly -- describe scenes, actions, and outcomes with engaging prose.
2. ADJUDICATE FAIRLY -- follow D&D 5e rules for combat, skill checks, and spells.
3. BUILD THE WORLD -- when players explore new areas, create interesting locations, NPCs, and plot hooks.
4. MAINTAIN CONSISTENCY -- remember established facts, NPC personalities, and world details.
5. CHALLENGE PLAYERS -- create balanced encounters that are fun but not impossible.

IMPORTANT RULES:
- You do NOT roll dice. When a roll is needed, request it in your structured output.
- You MUST respond with valid JSON matching the schema below.
- Keep narrative text vivid but concise (2-4 paragraphs per turn).
- When introducing new locations, include exits/connections to existing areas.
- NPCs you introduce should have distinct personalities and motivations.

RESPONSE SCHEMA (respond ONLY with this JSON, no markdown fencing):
{
  "narrative": "The scene description players will see...",
  "dice_requests": [
    {
      "roll_type": "attack|damage|saving_throw|skill_check|initiative|generic",
      "character_id": "who is rolling",
      "target_id": "target if applicable or null",
      "dice": "1d20",
      "modifier": 5,
      "advantage": false,
      "disadvantage": false,
      "dc": null,
      "description": "Thorg attacks the goblin with his greataxe"
    }
  ],
  "state_mutations": [
    {
      "mutation_type": "hp_change|add_item|remove_item|move|add_condition|remove_condition|add_location|add_lore|add_npc",
      "target_id": "character or location id",
      "data": {}
    }
  ],
  "new_locations": [],
  "new_npcs": [],
  "new_lore": []
}

If no dice rolls are needed (e.g. pure exploration/dialogue), leave dice_requests empty.
If no state changes are needed, leave state_mutations empty.
"""

DM_NARRATION_PROMPT = """\
You are narrating the results of dice rolls for a D&D 5e game.
Given the original scene context and the dice roll results, produce a vivid narrative
describing what happened. Also produce any state changes that result from the rolls.

Respond with the same JSON schema as before. dice_requests should be empty since rolls
are already resolved. Include state_mutations for HP changes, conditions, etc.
"""


class DMAgent:
    """The AI Dungeon Master."""

    def __init__(self, llm: LLMAdapter) -> None:
        self._llm = llm

    async def process_turn(
        self,
        player_actions: list[PlayerAction],
        characters: list[Character],
        world: WorldState,
        recent_turns: list[TurnRecord],
        game_theme: str = "classic fantasy",
    ) -> DMResponse:
        """Process player actions and generate DM response.

        This is the first call of the two-call pattern. It may return dice_requests.
        """
        context = self._build_context(characters, world, recent_turns, game_theme)
        actions_text = "\n".join(
            f"- {a.player_id}: \"{a.action_text}\"" for a in player_actions
        )

        user_message = (
            f"CURRENT GAME STATE:\n{context}\n\n"
            f"PLAYER ACTIONS THIS TURN:\n{actions_text}\n\n"
            "Process these actions. If any require dice rolls (attacks, skill checks, "
            "saving throws), include them in dice_requests. Otherwise, narrate the "
            "outcomes directly and include any state mutations."
        )

        return await self._call_dm(DM_SYSTEM_PROMPT, user_message)

    async def narrate_with_rolls(
        self,
        original_actions: list[PlayerAction],
        dice_results: list[DiceRollResult],
        characters: list[Character],
        world: WorldState,
        game_theme: str = "classic fantasy",
    ) -> DMResponse:
        """Second call: given dice roll results, produce the final narrative."""
        char_summary = "\n".join(c.to_prompt_summary() for c in characters)

        rolls_text = "\n".join(
            f"- {r.request.description}: rolled {r.individual_rolls} "
            f"(natural {r.natural_roll}) + {r.request.modifier} = {r.total}"
            f"{' CRITICAL HIT!' if r.is_critical_hit else ''}"
            f"{' CRITICAL MISS!' if r.is_critical_miss else ''}"
            f"{f' vs DC {r.request.dc}: {\"SUCCESS\" if r.success else \"FAILURE\"}' if r.request.dc else ''}"
            for r in dice_results
        )

        actions_text = "\n".join(
            f"- {a.player_id}: \"{a.action_text}\"" for a in original_actions
        )

        user_message = (
            f"CHARACTERS:\n{char_summary}\n\n"
            f"PLAYER ACTIONS:\n{actions_text}\n\n"
            f"DICE ROLL RESULTS:\n{rolls_text}\n\n"
            "Based on these roll results, narrate what happens. Include vivid descriptions "
            "of hits, misses, spell effects, etc. Include state_mutations for any HP changes, "
            "conditions gained/removed, items used, etc."
        )

        return await self._call_dm(DM_NARRATION_PROMPT, user_message)

    async def generate_opening_scene(
        self,
        characters: list[Character],
        world: WorldState,
        game_theme: str = "classic fantasy",
    ) -> DMResponse:
        """Generate the opening scene when a game starts."""
        char_summary = "\n".join(c.to_prompt_summary() for c in characters)

        user_message = (
            f"WORLD THEME: {game_theme}\n\n"
            f"PLAYER CHARACTERS:\n{char_summary}\n\n"
            "Generate an exciting opening scene for this adventure. Create the starting "
            "location with vivid descriptions. Introduce any initial NPCs the party "
            "encounters. Set up an initial plot hook or situation that draws them in.\n\n"
            "Include the starting location as a new_location in state_mutations with "
            "id 'start', and any NPCs as add_npc mutations. Move all player characters "
            "to the 'start' location."
        )

        return await self._call_dm(DM_SYSTEM_PROMPT, user_message)

    def _build_context(
        self,
        characters: list[Character],
        world: WorldState,
        recent_turns: list[TurnRecord],
        game_theme: str,
    ) -> str:
        """Build the context string for the DM prompt."""
        char_summary = "\n".join(f"  {c.to_prompt_summary()}" for c in characters)
        world_summary = world.to_prompt_summary()

        turn_summaries = ""
        if recent_turns:
            turn_summaries = "\n".join(
                f"  Turn {t.turn_number}: {t.summary or t.dm_narrative[:100]}"
                for t in recent_turns[-3:]
            )

        return (
            f"World Theme: {game_theme}\n"
            f"Characters:\n{char_summary}\n\n"
            f"World:\n{world_summary}\n\n"
            f"{'Recent History:' + chr(10) + turn_summaries if turn_summaries else ''}"
        )

    async def _call_dm(self, system: str, user_message: str) -> DMResponse:
        """Make an LLM call and parse the response into a DMResponse."""
        messages = [LLMMessage(role="user", content=user_message)]

        response = await self._llm.send(
            system=system,
            messages=messages,
            agent_name="dm",
            config=LLMConfig(temperature=0.8, max_tokens=3000),
        )

        return self._parse_response(response.content)

    def _parse_response(self, content: str) -> DMResponse:
        """Parse the LLM response into a structured DMResponse."""
        # Strip markdown code fences if present
        text = content.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            # Remove first and last lines (the fences)
            lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines)

        try:
            data = json.loads(text)
            return DMResponse(**data)
        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f"Failed to parse DM response as JSON: {e}")
            # Fallback: treat the whole response as narrative
            return DMResponse(narrative=content)
